# Configure and inspect an IB2 wing

Check `inspect.signature(c.misc.append_ib2_membrane)` and the selected add-on's wing implementation. The Common and GPU examples take `n_uv=(n_u, n_v)`, the point counts along the patch axes including both endpoints. Their IB2 motion codes are 15 and 14 respectively. Check the signature and symbolic map for other builds.

## Set geometry and motion

This is a short common SSM input test. Use the [main imports](../SKILL.md) and a fresh case name. The mesh of the wing patch and the fluid grid have independent spacings.

```python
import numpy as np
from pyvicar.grid import GridModel
from pyvicar.tools.fourier import Fourier

c = Case("wing")
dx = .1
gm = GridModel.create(l0=[1., 3., 1.], doml=[[10., 5.], [0., 4.], 8.],
                      refl=[[.8, 2.5], [0., 1.2], 1.], grow=[[1.25, 1.08], 1.25, 1.25])
c.apply_grid_model(gm, dx=dx)
c.input.bc.y1.bcy1 = "symmetry"
c.set_inlet("x1", [1., 0., 0.])
c.set_re(200, velocity=1., length=1.)
lu, lv, n_u, n_v = 2.5, 3., 126, 151
u0, v0 = .3, .08
body, surf, w = c.misc.append_ib2_membrane(type="wing", n_uv=(n_u, n_v),
    xyz0=gm.center-[u0, v0, 0.], uxyz=[lu, 0., 0.], vxyz=[0., lv, 0.])
assert c.misc.ib2.n_ib2.value == 1
assert (w.n_u.value, w.n_v.value) == (n_u, n_v)
w.du, w.dv = lu/(n_u-1), lv/(n_v-1)
w.shdr_u, w.shdr_v = u0, v0
w.hmrs_l, w.ulna_l, w.hand_l = .4, .98, .9
w.hmrs_fth_n, w.ulna_fth_n, w.hand_fth_n = 4, 16, 11
w.set_fth_kf("l", [1., .6, 1., 1.])
w.set_fth_kf("w", [.8]*4)
w.f = .1
motion = {k: Fourier.make_constant(0.) for k in w.dofs}
motion.update(shdr_flap=Fourier.make_sine_minmax(-5., 5., np.pi/2),
              shdr_aoa=Fourier.make_constant(4.), elbw_flex=Fourier.make_constant(67.))
for name in w.dofs:
    w.set_dof_fourier(name, motion[name])
for name, angle in zip(w.joints[:4], [0., 0., 30., 90.]):
    w.set_fth_joint_fourier(name, Fourier.make_constant(angle))
w.camber_max = .05
w.twist_mode, w.twist_atan_coeff = "ulna", .5
theta = np.linspace(np.pi/2, -np.pi/2, 10)
uv = np.vstack(([0., .1], np.column_stack((.5+.5*np.cos(theta), .1*np.sin(theta))),
                [0., -.1], [0., .1]))
w.fth_shape_n_points, w.fth_shape_uv = len(uv), uv
c.input.ib.form = "ssm"
c.input.poisson.itermax = 10000
c.input.ad.resmax = 1.e-6
c.set_tstep(velocity=2.2, dx=dx, time_scale=10., n_periods=1, nsteps_unit=1000, dumps_per_period=100)
c.input.time_step.n_steps = c.input.time_step.n_restart = 3
c.input.time_step.n_dump = 1
```

- Check that `fth_shape_n_points` matches the number of UV rows in the feather outline, including any repeated closing point. The patch counts `n_u` and `n_v` are independent of this outline.
- Finish with [partition, statistics and writing](run.md). Check the surface count `n_ib2`, each `n_u n_v du dv` row and body IDs in `ib2_in.dat`. In `canonical_body_in.dat` check motion type `"ib2"`, `n_points = n_u*n_v + (n_u-1)*(n_v-1)` and `n_elements = 4*(n_u-1)*(n_v-1)`. The patch starts below y=0 to place the shoulder on an intended symmetry plane. Inspect the actual rasterized wing, tip sweep and refinement throughout the cycle. This three-step test verifies initial behavior only.
- Set all seven DOFs using `w.dofs`. Joint positions are in degrees. `Fourier.make_sine_minmax(lo, hi, phase0)` uses a phase in **radians** and a negative cosine convention. Phase 0 starts at the minimum, π/2 gives a positive-going sine. `Fourier(n, ab, c)` accepts a 2×n array of cosine and sine coefficients plus a constant term.
- Estimate peak angular speed in rad/time with `np.deg2rad(motion["shdr_flap"].diff(2*np.pi*w.f.value).absmax())`. Extrema use sampled phases. Include all moving segments and transient speeds for dt. Set four values for each feather keyframe array. The setter iterates via zip, so validate lengths first. Inspect `w.twist_mode.vmap` for `"ulna"` and `"atan"`.
- For [restarts](archive.md#restart-a-compatible-case) check flow and body files on every rank plus a populated `restart_ib2.dat`. Common supports `c.input.misc.restart_autodetect` and `restart_autocopy`, or explicit staging with `c.input.domain.i_restart`. The GPU example exposes `c.misc.ib2.i_restart` after enabling IB2. Common omits that field. Compare loads and kinematics against continuous controls at matched times and report the tolerance.

For a longer stroke, estimate the greatest shoulder distance across all moving points. For the dimensions above, the far patch corner is `np.hypot(lu-u0, lv-v0)` from the shoulder. Compare with fully extended bones plus feather reach. Allow for camber and any translation or deformation. Recheck contiguous small cells in each serialized axis across the entire sweep.

For a flap from −12° to +18° starting at the minimum, use `Fourier.make_sine_minmax(-12., 18., 0.)`. In common's `ib2_in.dat` look for `shdr_flap_fourier_n` followed by the unlabelled cosine row, sine row and then the labelled constant. Expect 1 harmonic, −15, 0, 3. At f=.2 verify −12°, 3°, 18° at t=0, 1.25, 2.5.

## Check kinematics and outlines

On a fresh result use `c.report.read()` then `k = c.report.ib2_wing_kin[1]`. Inspect `k.keys()`. Compare `k.shdr_flap_deg.ravel()` against `5*np.sin(2*np.pi*.1*k.time.ravel())` for this example. Check `shdr_aoa_deg`, wrist angles and joint coordinates. For example, `np.column_stack([getattr(k, "wtip_lead_"+a).ravel() for a in "xyz"])` reconstructs leading-edge positions. Check sample clocks before differentiating or combining with forces.

For a folding wing, `elbw_flex_deg` is the included elbow angle. Reducing it from 116° to 80° draws the wrist toward the shoulder. Compare at the same phase, using the 3D distance from `shdr` to `ftip` for feather reach. `wtip` is the end of the hand bone. A shorter projection alone can result from flapping.

```python
def joint(name):
    return np.column_stack([getattr(k, name + "_" + a).ravel() for a in "xyz"])

reach = np.linalg.norm(joint("ftip") - joint("shdr"), axis=1)
```

Load `m = c.dump.marker.latest` after `c.dump.read()` and compare `m.to_pyvista_multiblocks()` to `pyvista.read(c.path/"IB2Files"/"surface.1"/f"feather.{m.tstep}.vtm")` for this surface. The tested Common feather writer projects outlines onto the moving patch plane. A twist can move the membrane while leaving these outlines identical. Check the joint history and actual marker coordinates for twist, wrist flex or camber. Inspect actual files and block counts. Compare marker coordinates point by point only after checking matching connectivity and point order. Otherwise compare corresponding physical sections. When every face record is `[2, i, j]`, use `pyvista.PolyData(poly.points.copy(), lines=poly.faces)` to draw edges. Keep any projection for a plan view separate from measurements on the original mesh.

When comparing two motions, match phase and inspect the entire interval. Check joint angles, reported tip position, actual marker coordinates **and velocities**. Earlier motion can leave different wakes at identical later poses. Compare velocity vectors on the intersection of valid fluid cells in a fixed downstream region with the same grid and time. Include a region average and the location of any reported maximum. A single startup cycle cannot establish a repeated effect.

## Sample pressure jumps and span distributions

Use the [compact workflow](dumps.md) with matching CGNS and marker files and unit reference velocity.

```python
import numpy as np
from pyvicar.tools.post import compact_post
from pyvicar.tools.post.dump import jobs as j

b = j.ObjPath("read", "bodies")
surface_jobs = [
    j.Keep(cells=["P", "VEL"]), j.CalcNondimP("CP", vel0=1.),
    j.CalcNormal(mesh=b, point=True, cell=True, out_name="NORM"),
    j.VolToSurf(dict(cell_fields=["CP"], neg=True, pos=True, normal="NORM"),
                mesh_surf=b, kernel="gaussian"),
    j.CalcFunc("dCP", ["CP(SURF_NEG)", "CP(SURF_POS)"], lambda neg, pos: neg-pos,
               mesh=b, topo="point"),
    j.PrintFields("surface", mesh=b)]
sweep = j.SweepDensity(lambda xyz, st: xyz[:, 1]/3., mesh=b, point_field="dCP", phi_n=12)
```

1. Insert between `j.Read(...)` and any `j.ToPoints(..., keep=False)`. Use a structured volume for this Gaussian sampler. Check which side normals point toward. The wing example uses negative minus positive. Example 07 takes the opposite sign. For continuous quantities `double=True` produces `NAME(SURF)`. For Cp use the actual `vel0`, `rho0` and `p0` or `p0_xyz`. A nonzero reference matters for individual side pressures.
2. The fixed coordinate η=y/3 assigns a whole triangle to the bin containing its centroid. Use a moving local span if requested. Within [0,1) there are 12 equal bands here. The outer bins collect η<0 and η≥1. For nonzero `phi_min` recompute centers explicitly. In this build the reported centers assume a zero lower bound.
3. Follow `*surface_jobs, sweep` with a consumer like the one below. Use a fresh `c = Case(path)` followed by `c.read()`. Import `compact_post` as in [dumps](dumps.md). Verify the step clock is complete and the frames align.

```python
class Bands(j.PostJob):
    def name(self):
        return "bands"

    def global_begin(self, st): pass
    def frame_begin(self, st): pass
    def frame_end(self, st): pass
    def global_end(self, st): pass

    def frame_proc(self, st):
        data = st.f[sweep.name(), (0,)]  # first body
        width = 1. / len(data["phi"])
        area = data["measure"] * width
        total = data["integral"] * width
        np.testing.assert_allclose(area.sum(), st.f.read["bodies"][0].area, rtol=1e-5)
        print(st.f.read["tstep"], "excluded areas", area[[0, -1]])
        if np.any(area[1:-1] <= 0):
            raise ValueError("Empty band. Review coverage before averaging.")
        means = total[1:-1] / area[1:-1]
        st.f.set_outputs(self.name(), dict(values=means.copy()))

avg = j.TimeAvg(Case(path), "span", j.ObjPath("bands", "values"))
st = compact_post(j.Read(fields=c.dump.cgns, markers=c.dump.marker, time=c.draglift.time1),
                  *surface_jobs, sweep, Bands(), avg)
mean_jump = st.g[avg.name(), "v_avg"]
```

- This serial example averages the band means over the dump times. `TimeAvg` reads drag/lift independently and indexes by step minus one. Require at least two distinct selected times and check `t_acc`. Compare with direct trapezoidal integration. **For MPI use [the gathered calculation](dumps.md#average-frames-across-ranks)**. A pressure jump alone cannot establish total lift. Integrate oriented tractions, including shear, to obtain a force.
- For quantitative work inspect `jobs/resamplings.py`. Named normals use cell normals interpolated to points. Check the sampled cell flags and kernel. PyVista can reorder points in `extract_all_edges()` used by `point_spacing`. Compare the widths with incident edges from original face IDs or `extract_all_edges(use_all_points=True)` after checking point order.
