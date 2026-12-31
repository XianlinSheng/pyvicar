# Generate a single case

Use an example for the call sequence. Choose a consistent frame for the fluid, body, walls and observer. Recompute the geometry, kinematics, grid and scales for the actual scene.

## Choose geometry

Under `01_geometry/`, choose a solid for an excluded interior or a membrane for a surface wetted on both sides. To **predict** bending or flutter, verify a structural model, material properties, supports and coupling to the fluid separately. A membrane alone only defines a flow boundary. All append methods below belong to `c`.

| Input | Solid | Membrane |
| --- | --- | --- |
| 3D preset | `01_sphere.py` → `append_sphere` | `03_plane.py` → `append_plane` |
| 2D preset | `02_cylinder_2d.py` → `append_cyl_2d` | `04_plane_2d.py` → `append_plane_2d` |
| STL | `05_stl.py` → `append_stl_solid` | `08_stl_memb.py` → `append_stl_membrane` |
| NPZ | `06_npz_2d.py` → `append_npz_solid_2d` | `09_npz_memb_2d.py` → `append_npz_membrane_2d` |
| CSV | `07_csv_2d.py` → `append_csv_solid_2d` | `10_csv_memb_2d.py` → `append_csv_membrane_2d` |
| TriSurface | `11_trisurf.py` → `append_solid` | Same script → `append_membrane` |
| NumPy curve | `12_curve_2d.py` → `append_solid_2d` | Same script → `append_membrane_2d` |

## Build the grid before the surface

Locate the farthest feature the user wants to see. Choose `doml` for the whole sweep, measurement region and outlet clearance, and `refl` for the resolution needed there. A stationary case can start with `gm = c.create_grid(l0=d, dx=dx)` if the default extents suffice. For moving bodies adjust the model before applying it. For example, these settings center a unit chord in x and allow a vertical stroke. Increase the base refined lengths if needed for pitch, deformation and nearby stencils.

```python
import numpy as np
from pyvicar.grid import GridModel
from pyvicar.grid.previewer import get_grid

d, dx, amplitude = 1., .025, .25
gm = GridModel.create(l0=d, dim2=True, doml=[[5., 7.], 5.],
                      refl=[[1.5, 2.5], 1.5], grow=[[1.1, 1.06], 1.1],
                      refine_kwargs={"resample_n": "none"})
gm.refl[1, :] += amplitude / gm.l0[1, :]
c.apply_grid_model(gm, dx=dx)
widths = [np.diff(get_grid(c, axis)) for axis in "xyz"]
assert all(np.isfinite(w).all() and np.all(w > 0) for w in widths)
dx_min = min(float(w.min()) for w in widths)
```

- Domain axes start at zero. `doml`, `refl`, `grow` and `l0` take scalars, per-axis values or per-axis pairs ordered lower, upper. The reference position `gm.center` equals `(gm.l0 * gm.doml)[:, 0]`. Multiply `refl` by `l0` to get physical half-lengths about this point. Keep the refined region inside the domain. Check the [full swept body](diagnosis.md) and actual widths.
- `c.create_grid(..., resample_n="none")` passes options straight to the refinement routine. Default `"prime_comb"` resamples counts for convenient factors. It can change the minimum spacing. Use measured spacing in the CFL estimate and recheck cell counts and load balance.
- For direct axis control use `c.refine_grid("x", [start, end, xout], dx, lgrow=1.2, rgrow=1.1)` or `c.uniform_grid_n("x", length, int(ncells) + 1)`. The latter takes the **node** count. In this build `uniform_grid_dx` with float arguments can pass a float count and raise TypeError. Only nonuniform axes require separate grid files.
- For `refine_grid` give each nonempty stretched band and the central uniform segment at least three intervals for the slope stencil. At a wall, take the fine region all the way to the boundary instead of leaving a one-cell stretched strip. Inspect actual widths afterwards.
- For 2D use `dim2=True`. The planar examples set `dx=d/50`, `doml=[[10, 8], 10]`, `refl=1.5` and `grow=[[1.05, 1.02], 1.03]` explicitly. Omitting the last three uses the same x/y defaults as 3D. Keep the normal solver settings and check convergence when changing the mesh. The grid model uses two uniform z cells of width `dx`. For custom x/y grids pass the desired spacing directly to `c.grid_2d(dz)`, with `nz=3` and `zout=2*dz`. Keep full precision.
- The 2D grid helpers reset both z velocity faces to symmetry. Direct assignments change only the named field. If setting `c.input.domain.n_dim = 2` manually, also set `c.input.bc.z1.bcz1 = c.input.bc.z2.bcz2 = "symmetry"`. Keep these values through the final write. Leave z pressure at its Neumann defaults.
- For a custom grid see [the foil example](prepare.md#from-a-digitized-foil). Preview using copied axes and points. `show_grid` can modify surface connectivity in place.

## Add one or more bodies

Append **all solids first**, then membranes. Keep each return value for its own motion settings. Verify `c.canonical_body.n_body.value`, the solid and membrane counts, point and element counts, and initial bounds before writing.

For a mesh returned as `surf`, inspect copies of `surf.xyz.value.arr` and `surf.conn.value.arr`. Check the connectivity base before NumPy indexing. When checking logs, use the body counts, ordering and actual blanking. The optional membrane type alone cannot classify a body.

- `body, surf = c.append_sphere(d/2, dx, gm.center)` and `c.append_cyl_2d(d/2, dx, gm.center)` use a radius. A plane takes edge vectors, spacing and its initial corner or endpoint. Subtract half the sum of the vectors from the desired center.
- For ordered N×2 curves use float arrays, NPZ key `xy` or CSV headers `x,y`. Skip the repeated final point of a closed loop. [Check for crossings](prepare.md#check-a-closed-2d-outline) and inspect the actual outline before launch. Translation of integer arrays by fractional offsets can fail. File offsets **add** to the original coordinates. Remove example code that creates tutorial fixtures when loading real data.
- Solids and 3D membranes return `body, surf`. An open 2D membrane returns `body, surf, edge` and adds `open_membrane_edge_in.dat`. With `cycled=True`, a closed 2D membrane returns `body, surf, None`. In 3D use `closed=True` for closed membranes. A closed membrane still differs physically from an excluded solid.
- For 3D triangles require finite floating N×3 coordinates, integer M×3 faces and strict bounds. Conversion can mutate connectivity and share vertex memory. Use independent copies, including when translating multiple instances.

```python
from pyvicar.geometry import TriSurface

assert xyz.ndim == 2 and xyz.shape[1] == 3 and np.isfinite(xyz).all()
assert faces.ndim == 2 and faces.shape[1] == 3
assert np.issubdtype(faces.dtype, np.integer) and 0 <= faces.min() and faces.max() < len(xyz)
mesh = TriSurface.from_xyz_conn(xyz.astype(float, copy=True), faces.copy(),
                                from_start_idx=0, to_start_idx=1)
solid = mesh.to_trimesh()
assert solid.is_watertight and solid.is_winding_consistent and solid.is_volume
body, surf = c.append_solid(mesh.copy().translate(gm.center))
```

The last line assumes a mesh centered at the origin and a 3D grid. Check element shapes, winding and connectivity independently. `TriSurface.from_npz(path, from_start_idx=0, to_start_idx=1)` expects `xyz` and `conn`. Also see `from_obj`, `from_stl`, `from_file`, `to_numpy(to_start_idx=0)`, `to_pyvista()`. `to_obj("body")` and `to_stl("body")` add the extension.

For imported solids verify the units, center, bounds and face indexing before changing coordinates. Check duplicate triangles independent of vertex order. Inspect both the raw triangles and the mesh after welding coincident vertices at a stated tolerance. For each undirected edge of a consistently oriented closed manifold, the two incident faces traverse it in opposite directions. Check for reversed and degenerate faces even on a watertight mesh with positive signed volume. Measure [triangle quality](diagnosis.md) too. For one-based connectivity check `1 <= faces.min()` and `faces.max() <= len(xyz)` before subtracting one.

For a long constant-section part, compare cross-sections at both ends and between them before taking a 2D approximation. Preserve corners when resampling the perimeter. Describe the excluded end flow and use [per-span loads](post.md#process-forces).

### Fluid inside an enclosure

For a 2D rotor in a round cup on Common, append both closed contours with `c.append_solid_2d`. After appending, set `c.unstruc_surface.fluid_point = [x, y, dz/2]` to a point in the liquid between the swept rotor and cup wall. The writer repeats this **same point for every surface**. A reference outside the cup can select the wrong side. Check `unstruc_surface_in.dat` and compare [saved cell masks](dumps.md) with both moving and stationary contours. A closed membrane could leave fluid and a separate pressure region outside the cup. Verify the treatment on a short pilot.

## Let the flow turn a pinned body

If the question is which way a body will turn, a forced trajectory assumes the answer. For a first check, measure [the moment about the pin](post.md#compare-mounting-points) while holding it still. This alone cannot predict the released path.

On the tested Common build a closed, uniform 2D solid pinned through its mass center can rotate freely about z. Use a nondimensional model with unit length and speed scales. Apply the following settings after appending the body and setting the timestep.

```python
body.general.motion_type = "flow_induced"
body.position.centx, body.position.centy = pivot
body.material.density_fluid = 1.0
body.material.density_solid = rho_s / rho_f
body.restr_force.xcent_const_r = 0.0
body.restr_force.ycent_const_r = 0.0
body.restr_force.zcent_const_r = 0.0
c.input.time_step.i_draglift = True
c.input.time_step.n_probe = 1
```

Here zero locks translation. Common updates the driving moment in the report routine, so keep reports at **every step** even if fields are sparse. For release into an established flow, set the intended pivot and report loads every step **while held**, then [restart](archive.md#restart-a-compatible-case) with the motion type changed. Common restores the center, loads and angular velocity from the body pack. Changing the input center at release alone can leave the original pivot in effect. Verify the restored pose and center. Verify the build accepts the change. Check the fixed center, angle history, inertia and [load filtering](post.md#process-forces). Vary release time if the initial wake matters. A short swing does not establish the eventual resting angle.

For this Common build, body k can write `fort.(264+k)` at monitor times. The columns are step, time, center xyz, center velocity xyz, alpha (degrees) and angular velocity z (rad per solver time unit). With alpha initially zero it records accumulated rotation relative to the input pose. Its end-step sum differs slightly from the marker update using old and new angular speeds. Measure turns from actual markers when checking clearance or sub-degree motion.

## Release a sliding body

For a 2D uniform cylinder on a frictionless rail along x, start from the [flow-induced setup](#let-the-flow-turn-a-pinned-body). Set `body.restr_force.xcent_const_r = 1.0` and keep y and z at zero. These are velocity multipliers in Common’s `flow_induced_motion`. They do not specify spring stiffness. Rotation about z remains free.

For translational inertia use the moving mass divided by the mass of displaced fluid, `m / (rho_f * section_area * physical_span)`, as the density ratio. The numerical extrusion thickness is unrelated to physical span. An equivalent uniform body may give the wrong rotational inertia for a hollow shape or carriage. Check spin, friction, clearance and which loads the real guide carries.

For a fair race, stage the same held checkpoint into separate cases, then change the constraints and material. Measure displacement from release, compare marker centers with `fort.265` and check velocity increments against the forces in `fort.1002` on this build. The latter has no body ID. Verify ordering before using it for multiple bodies. Compare the initial driving force with plausible breakaway friction before predicting travel.

## Set forced rigid motion

On Common, `body.general.motion_type = "forced"` selects mean plus sinusoidal velocity. For steady translation use `body.motion.vx_cent_trans` and its y/z counterparts. For steady spin use `body.motion.angvz` (rad per solver time) or the corresponding axis. Set the pivot explicitly in initial mesh coordinates. Check markers at several known times for direction and distance. The tested Common runs skipped the first update from a fresh start, including forced spin. [Compare measured poses and frame times](video.md#check-the-result-against-the-clip).

For mixed heave and pitch, compare measured tip and pivot positions against the intended pose each cycle. If a persistent angular offset appears, check the initial rotation, first update and time integration rule, then retest at smaller dt before compensating the start angle.

Do not select `"prescribed"` for an arbitrary track. In Common that expects separate marker velocity files. The geometry utility `CSplineTri` does not connect the example profile to the solver's separate spline reader. Use an explicit supported approximation only when it preserves the user's question.

For a rigid body that spins and then stops in place, the tested Common build accepts two stages. [Restart](archive.md#restart-a-compatible-case) the same forced body with the angular rate set to zero. Verify the last spinning pose, the first stopped pose and near-zero marker speeds. Follow the liquid through the pause. Removing the body from the liquid would be a different experiment.

Use the kinematics and phase convention of the corresponding script under `02_motion/`.

| Example | Translation fields on body.motion | Pitch fields and phase |
| --- | --- | --- |
| `01_sph_sine.py` | z, `ampz`, `freqz` | None |
| `02_cyl_sine_2d.py` | y, `ampy`, `freqy` | None |
| `03_plane_heavepitch.py` | z, `ampz`, `freqz` | `ampangy`, `freqangy`, `phase = 90` |
| `04_plane_heavepitch_2d.py` | y, `ampy`, `freqy` | `ampangz`, `freqangz`, `phase = -90` |

For the examples' peak-to-peak Strouhal convention, `f = St*U/(2*A)` and `T = 1/f`. Start the translating body one amplitude below the mean. **Forced amplitudes are peak velocities.** Convert pitch to radians before multiplying by angular frequency. Phase is in degrees. For the 2D grid above and a CSV chord running from (0,0) to (d,0), use a leading-edge pivot as follows.

```python
velocity, strouhal, pitch_deg = 1., .2, 15.
f = strouhal*velocity/(2*amplitude)
time_scale = 1/f
pivot = gm.center - [d/2, amplitude]
body, surf, edge = c.append_csv_membrane_2d("chord.csv", pivot)
body.general.motion_type = "forced"
body.motion.ampy, body.motion.freqy = 2*np.pi*f*amplitude, f
body.motion.ampangz, body.motion.freqangz = 2*np.pi*f*np.deg2rad(pitch_deg), f
body.motion.phase = -90
body.position.centx, body.position.centy = pivot
max_velocity = 2*velocity + 2*np.pi*f*(amplitude + d*np.deg2rad(pitch_deg))
```

Set `centz` too in 3D. The pivot translates with the body. For a different file origin translate its own pivot to the desired initial location. Keep 2D rotation about z. Nonzero x or y angular velocity can break the extrusion during motion. The speed bound here includes a tip-speed allowance. Confirm actual CFL and extrema on a short run. Finish with [flow, time, partition and writing](run.md).
