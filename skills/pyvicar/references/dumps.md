# Read and render field and marker dumps

Use `examples/03_postprocess/`. Keep the [API guard](../SKILL.md) and a matching Case. Use Python 3.12 for the nested f-strings in 07 as written. Check PyVista and a usable rendering backend for plots, FFmpeg and ffprobe for movies, and mpi4py if running parallel postprocessing. Test one small frame first. For headless rendering check EGL and use `MPLBACKEND=Agg` for Matplotlib.

## Find real snapshots

The example below assumes both output directories exist. On partial copies use `c.dump.cgns.read()` for CGNS alone, `c.dump.vtm.read()` for VTM fields, or `c.dump.marker.read()` for markers alone. A full `c.dump.read()` or `c.read()` can raise FileNotFoundError for a missing sibling directory. For a report-only copy use `c.draglift.read()` or `c.report.read()`. Prefer targeted readers to adding empty directories.

```python
import numpy as np

c = Case(path)
c.dump.read()
for kind in ("cgns", "vtm", "vtr", "vtk", "marker"):
    series = getattr(c.dump, kind)
    if series:
        print(kind, [frame.tstep for frame in series])
fields, markers = c.dump.cgns, c.dump.marker  # adapt to the inventory
assert len(fields) and [f.tstep for f in fields] == [m.tstep for m in markers]
mesh = fields.latest.to_pyvista()
blocks = markers.latest.to_pyvista_multiblocks()
assert mesh.n_cells and len(blocks) and all(b.n_points for b in blocks)
print(mesh.bounds, list(mesh.cell_data), list(mesh.point_data), blocks[0].bounds)
for key in ("P", "VEL"):
    assert np.isfinite(mesh.cell_data[key]).all()
```

- Common usually writes CGNS fields and VTM markers. Check for CGNS cell arrays `P, VEL, Q, BL, GC` and marker point arrays `P, VEL` in each case. `fields[1]` indexes the first file, `.tstep` is its solver step, and `blocks[0]` is the first PyVista body. Omit the marker-dependent checks for field-only requests. Check [finite but poorly resolved pressures](diagnosis.md) before plotting pressure-derived quantities.
- Check time order, alignment and completeness. One available timestep supports a snapshot. A simple slice is `mesh.cell_data_to_point_data().slice(normal="z", origin=target)`. Use `pyvista.Plotter(off_screen=True)`, inspect scalar range, add meshes and set a camera, save with `screenshot`, then `close()`.
- To contour saved Q on a 3D snapshot use `from pyvicar.tools.post.dump.isoq import Q, create_isoq` then `iso = create_isoq(mesh, q=Q.use_exist("Q"), iso_value=.1)`. Check `iso.n_cells`. Choose an isovalue inside the actual range after point conversion. Inspect the intended region and times, excluding nonfluid cells. Large positive Q near the body can coexist with no positive Q downstream. If the target is empty, show the measured velocity or vorticity and explain why the requested structure is unresolved. If Q is uniformly zero in 2D, consider velocity or spanwise vorticity.

For velocity gradients, quiet regions, throughflow, streamlines or moving tracers, see [measurements in saved fields](fields.md).

### Read a structured field without PyVista

Use the case reader for filenames and steps. Inspect the file layout first. In the tested single-zone Common HDF5 files, the dataset name `" data"` starts with a space. Start with a fresh `c`.

```python
import h5py
import numpy as np

c.dump.cgns.read()
frame = c.dump.cgns.latest
with h5py.File(frame.path, "r") as h:
    zone = h["Base/Zone"]
    x = zone["GridCoordinates/CoordinateX/ data"][0, 0, :]
    y = zone["GridCoordinates/CoordinateY/ data"][0, :, 0]
    z = zone["GridCoordinates/CoordinateZ/ data"][:, 0, 0]
    sol = zone["Solution"]
    u, v, bl, gc = [sol[name + "/ data"][...] for name in ("VEL(X)", "VEL(Y)", "BL", "GC")]
    for a in (u, v, bl, gc):
        assert a.shape == (len(z)-1, len(y)-1, len(x)-1) and np.isfinite(a).all()
```

Verify Cartesian nodes against the written grid, mask meanings and z-layer agreement for 2D. Time comes from `frame.tstep` and the verified clock. For a small animation, Pillow can encode a GIF without FFmpeg. Check frame count and delays on reopening.

For matching **ASCII** marker VTP files, use `c.dump.marker.read()` and inspect the corresponding VTM with `xml.etree.ElementTree`. Resolve each `DataSet` file relative to its manifest. Verify that the listed pieces stay within the expected marker directory. In each piece read `.//Points/DataArray` and `.//PointData/DataArray[@Name='VEL']`. Require `format="ascii"`, three components and finite `np.fromstring(node.text, sep=" ").reshape(-1, 3)` matching the declared point count. Use a VTK reader for binary, compressed or appended data. For planar rigid motion about a known axis, subtract pivot velocity and estimate spin as `(rx*vy - ry*vx)/(rx**2 + ry**2)` away from the axis. Compare several points and check against pose changes.

## Quick movies

Use `compact_post` for marker animation, slices and isosurfaces. With the verified fields and markers above, choose a slice origin and a matching camera. This 2D example assumes unit reference speed, a center at (5, 5, .05) and the [Common masks](diagnosis.md). Save products in a separate destination. If combining with [force reports](post.md), reuse the same `out` and `writer` instead of creating them again.

```python
from pyvicar.tools.post import compact_post
from pyvicar.tools.post.dump import jobs as j, labels as lb, plotter_fs as pf

out = Path("comparison")
out.mkdir()
writer = Case(out)
target = (5., 5., .05)
cam = pf.set_cam_compass(target, l0=1., r=7., oclock=3, pitch=90, downstream_shift=1.4)
bar = dict(title="Speed / U", vertical=False, n_labels=4, fmt="%.1f",
           position_x=.30, position_y=.04, width=.40, height=.16,
           title_font_size=14, label_font_size=12, color="black")
speed = lb.Color.field(lb.Field.scalar("speed"), cmap="viridis",
                       clim=[0., 1.8], scalar_bar_args=bar)

def fluid_speed(v, blank, ghost):
    return np.where((blank == 0) & (ghost == 0), np.linalg.norm(v, axis=1), np.nan)

compact_post(
    j.Read(fields=fields, markers=markers),
    j.CalcFunc("speed", ["VEL", "BL", "GC"], fluid_speed),
    j.ToPoints(j.ObjPath("read", "mesh"), keep=False),
    j.Slice("mid", normal="z", origin=target),
    j.Plot(c, dict(mesh=j.ObjPath("mid", "mesh"), color=speed,
                   kwargs=dict(nan_color="#e3e9ef", lighting=False)),
           dict(mesh=j.ObjPath("read", "bodies"), color=lb.Color.uniform("navy")),
           plotter_f=cam, add_axes=False, show_grid=False),
    j.SaveCaseAnim(writer, "speed", resolution=(640, 360), keep_frames=True),
)
print(writer.post.animations["speed"].formats["mp4"].path)
```

For marker-only animation use `j.Read(markers=markers)` and only the bodies layer in `j.Plot`. Omit `CalcFunc`, `ToPoints` and `Slice` in that case. The plot masks blank and ghost cells before point conversion, so a narrow rim may be hidden too. For 3D Q see [multiple views](views.md). Use a fresh name or copy to avoid mixing old frames. Check encoding with `ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames -of json FILE.mp4`. See [recorder](post.md) to combine traces.

## Compact jobs and selected frames

Adapt `07_compact_post.py` for several products sharing the same reads. This block targets two actual frames from a unit-period 240-step plate with four dumps. Reuse `lb`, `bar`, `cam` and the separate destination `writer = Case(out)` above.

```python
import pyvicar.tools.post.dump.jobs as j
from pyvicar.tools.post import compact_post

c = Case(path)
c.dump.read()
c.draglift.read()
m, b = j.ObjPath("read", "mesh"), j.ObjPath("read", "bodies")
probe = j.TimeProbe("keys", dict(t=.25, label="up"), dict(tstep=180, label="down"))
reader = j.Read(fields=c.dump.cgns, markers=c.dump.marker,
                time=c.draglift.time1, at_probes=[probe.name()])
ops = [reader, probe, j.Keep(mesh=m, cells=["P", "VEL"]),
       j.CalcNondimP("CP", vel0=1.), j.ToPoints(m, keep=False),
       j.CalcNabla(field="VEL", curl="VOR", q="Q_calc"),
       j.CalcFunc("omega_z", ["VOR"], lambda v: v[:, 2], topo="point"),
       j.PrintFields("derived"), j.Slice("mid", normal="z", origin=[5., 5., .05])]
for key, limit in (("omega_z", 16.), ("CP", 6.)):
    color = lb.Color.field(lb.Field.scalar(key), clim=[-limit, limit],
                           scalar_bar_args={**bar, "title": key, "n_labels": 5})
    ops.extend([j.Plot(c, dict(mesh=j.ObjPath("mid", "mesh"), color=color),
                       dict(mesh=b, color=lb.Color.uniform("black")),
                       show_grid=False, add_axes=False, plotter_f=cam),
                j.SaveCaseAnim(writer, key, create_video=False, keep_frames=True,
                               resolution=(800, 400)),
                j.Snapshot(writer, key, probe.name())])
st = compact_post(*ops)
selected = [st.g.read["frames"][q["iframe"]] for q in st.g[probe.name(), "probes"]]
assert [f["tstep"] for f in selected] == [60, 180]
```

- `Read(time=...)` indexes `time[tstep-1]`. Pass a complete step clock starting at 1. For sparse reports or resumed segments reconstruct from actual step times or omit `time` and use step IDs. `Read(tmin=..., tmax=...)` includes both ends. For selected frames supply a **list** of probe names in `at_probes`. A bare string accesses a missing key here. A probe has a label and one of nearest `t`, nearest `tstep`, or zero-based `iframe`. Check selected frames, including ties and duplicate hits. Multiple labels for the same frame may only trigger the first.
- Use `j.PrintFields` to check topology. `ToPoints(..., keep=False)` discards cell arrays. Do [volume-to-surface sampling](wing.md) first. For derived point arrays set `topo="point"` explicitly in `CalcFunc`. Its default is cell, including in calls copied from 07. Use `j.CalcNondimVec("CVEL", vec_name="VEL", mag0=U)` for scaled velocity and `j.IsoSurf("isoq", iso_field="Q_calc", iso_value=level)` for a 3D contour. Confirm reference pressure in `CalcNondimP`.
- Use `j.Translate(vector, mesh=b, copy=True, out_name="offset")`, `j.Reflect(center, normal, ...)` or `j.Rotate(center, axis, degrees, ...)` for extra views. Reference the result as `j.ObjPath("offset", "mesh")`. Use `j.Clear("offset")` only after its last consumer. Set scalar bar styling through `lb.Color.field`. Duplicating `show_scalar_bar` in mesh kwargs caused a TypeError.
- For a cropped plane with this build use PyVista `plane = mesh.slice(normal=normal, origin=origin)` then `plane.clip_box(bounds, invert=False)`. The installed compact `Slice` source uses an uninitialized local variable in the optional `clip` branch.
- For all frames remove probe restrictions and snapshots, and enable video generation. For a sparse selection keep `create_video=False` and use named snapshots in `writer.post.reports.path`. To compose a comparison import `figure_grid, PlaceableText, PlaceablePath` from `pyvicar.tools.figure_grid`. Call `figure_grid([24, 240], [[PlaceableText("Upstroke")], [PlaceablePath(png)]], output=output, padding=10)`. The first argument gives row heights.

## Validate and convert VTM

For `06_compress.py` check VTM XML and **every** referenced piece with `xml.etree.ElementTree.parse(path).iter("DataSet")`, `path.parent / item.attrib["file"]` and a reader. Require nonempty meshes, expected cell count, bounds and finite arrays. Check for invalid bytes in piece filenames even when marker VTM is readable. Prefer verified CGNS output when possible. Preserve originals and repair only a copy with an independently checked rank-to-piece mapping.

For conversion, work on a **copy** of the VTM files and their referenced pieces. Use `c.dump.vtm.read()` on the copy. Default `to_binary()` replaces pieces in place. `c.dump.vtm.to_binary(inplace=False)` creates `.bin.vtr` siblings and leaves original manifest references intact. Check for earlier conversion outputs first. For a verified 2×2 partition use `c.dump.vtm.to_vtrs(npx=2, npy=2, keep_vtms=True)` or `c.dump.vtm.to_vtks(keep_vtms=True)`. Verify against the originals by timestep, cell count, bounds and arrays.

## Extend a compact pass

For custom processing subclass `j.PostJob` and implement `name()` plus `global_begin(st)`, `frame_begin(st)`, `frame_proc(st)`, `frame_end(st)` and `global_end(st)` as instance methods. Keep outputs small and names unique. Prefer `j.Read` as the first job. On each rank, `compact_post` calls the first reader's `global_begin` once and uses its `"nframes"` output to create the loop before initializing the other jobs.

- For marker-only work use `j.Read(markers=c.dump.marker, time=clock)`. Access `st.f.read["tstep"]`, `st.f.loop["iframe"]`, `st.f.read["bodies"]` and `st.f.read["t"]` when a clock is available. Set `read_fields_data=False` or `read_markers_data=False` if you need the file metadata only.
- A job named `"joints"` can publish `st.f.set_outputs(self.name(), dict(xyz=xyz, elbow=xyz[1], size=[.095]*3))` for an ordered N×3 array. Follow it with `j.Curve(("joints","xyz"), out_name="line")` and `j.Cube(("joints","elbow"), ("joints","size"), out_name="joint")`. Plot the resulting mesh paths together with the wing block. Check that the camera shows the entire span.
- A `plotter_f(plotter, case, iframe, field_file, marker_file)` callback must return the plotter for compact jobs. Compose returning callbacks via `pyvicar.tools.fp.pipeline_f(background, camera)`. A missing file argument can be `None`. For a trace add `j.Matplotlib(writer, "distances", draw, create_video=False, keep_frames=True, dpi=120)` with `draw(st)` returning a Matplotlib figure. A following `j.Snapshot` can capture it.
- Specify `j.ToPoints(m, keep=False)` when deriving a scaled vector before `CalcNabla`. The installed default retains cells. Ambiguous point and cell names led `CalcNondimVec` to create a cell field, then VTK reported a missing input array in the gradient filter.

## Average frames across ranks

For independent work, `view = pyvicar.tools.mpi.dispatch(iterable)` assigns `view.n_frames` items to the current rank. A `jobs.Loop` object's `n_frames_total` counts all input frames across ranks. `compact_post` distributes frames internally. Inspect `st.g.loop["nframes"]` and `st.g.loop["nframes_local"]` for total and local assignments before filtering. After the pass, `st.g.loop["frameproc_count"]` counts frames that completed processing across all ranks.

Have participating ranks enter collectives together. Avoid concurrent writes to the same report. Check an identical serial calculation first.

Validate `j.TimeAvg` against serial integration. Check for missing intervals at MPI partition boundaries. Check `st.g[avg.name(), "t_acc"]` as well as `"v_avg"`. For a short vector per frame collect `(step, time, values.copy())` in a rank-local list `local`. After the pass, combine and validate the samples once as below. For large datasets gather only reduced records.

```python
import numpy as np
import pyvicar.tools.mpi as mpi

groups = mpi.comm().allgather(local) if mpi.is_mpi_env() else [local]
ordered = sorted((row for group in groups for row in group), key=lambda row: row[0])
steps, times, samples = zip(*ordered)
assert list(steps) == expected_steps
assert len(times) > 1 and np.all(np.diff(times) > 0)
values = np.stack(samples)
assert np.isfinite(values).all()
integrate = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
mean = integrate(values, x=times, axis=0) / (times[-1]-times[0])
```

Use sorted, distinct `expected_steps` from the requested selection. Check coverage and missing intervals before interpreting a mean.
