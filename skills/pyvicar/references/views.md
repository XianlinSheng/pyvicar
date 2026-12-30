# Make a multi-angle movie

Start with [the dump inventory](dumps.md). Establish whether the user wants several simultaneous views, separate camera files or an orbit. For a loose request, a useful default is a synchronized panel with two or three distinct fixed cameras, step or time labels, and shared scales. State the choice. For a body-only request use marker frames. For flow structure verify suitable 3D fields first. A 2D extrusion is best viewed normal to the plane.

## Compare runs with different clocks

Construct a separate step-to-time map per run from its log, complete force clock or verified dt and restart origin. Convert to the same physical units or state the shared nondimensional scale. Match within timestamp precision and check for duplicate times and gaps. Never pair by file position alone. Report the actual times and IDs on both sides.

If few snapshots coincide, show the exact pairs as labeled stills or holds. An optional interpolated preview needs bracketing snapshots, compatible coordinates and explicit labels. Preserve masks from both endpoints and do not interpolate across discontinuities or outside the common interval. For moving boundaries inspect whether interpolation creates a false path. Use actual samples for numerical comparisons. Match the view, units, color limits and sampling region. Keep playback rate separate from elapsed solver time.

## Make a display loop

Check the encoded transition from the last frame to the first, including speed and direction. Periodic forcing alone does not guarantee a repeating wake. For a physical replay, compare fields and motion a period apart before dropping a duplicate endpoint. If the user wants looping artwork, repeating and fading a recorded trajectory can work. Label that choice in the handoff and show the actual sequence separately when it changes the interpretation.

## Two cameras with one read per step

Read the results in place with a verified field and marker pair per step. Write to a fresh destination. This example targets the 3D sphere at (20,20,20), U=D=1. Substitute the actual center and units. Choose the saved Q level by inspecting data on the requested interval. To recompute Q from velocity, insert `j.CalcQ("Q")` after point conversion. Inspect empty contours before encoding. Check that every chosen step survives.

```python
import pyvicar.tools.ffmpeg as pvff
import pyvicar.tools.post.dump.labels as lb
import pyvicar.tools.post.dump.plotter_fs as pf

c = Case(path)
c.dump.read()
out = Path("comparison")
out.mkdir()
writer = Case(out)
flow, markers = c.dump.cgns, c.dump.marker
steps = [f.tstep for f in flow]
assert steps and steps == sorted(set(steps)) == [m.tstep for m in markers]

def camera(title, hour, pitch):
    view = pf.set_cam_compass([20., 20., 20.], l0=1., r=5.,
                              oclock=hour, pitch=pitch, downstream_shift=.25)
    def draw(plotter, case, i, vtk, marker):
        plotter.set_background("white")
        plotter.add_text(f"{title}    step {vtk.tstep}", position="upper_left",
                         color="#19374a", font_size=10)
        return view(plotter, case, i, vtk, marker)
    return draw

from pyvicar.tools.post import compact_post
from pyvicar.tools.post.dump import jobs as j

ops = [j.Read(fields=flow, markers=markers),
       j.ToPoints(j.ObjPath("read", "mesh"), keep=False),
       j.IsoSurf("iso", iso_field="Q", iso_value=.1)]
for name, hour, pitch in [("side", 3, 0), ("oblique", 1, 32)]:
    ops.extend([
        j.Plot(c, dict(mesh=j.ObjPath("read", "bodies"), color=lb.Color.uniform("#173a58")),
               dict(mesh=j.ObjPath("iso", "mesh"), opacity=.55, color=lb.Color.uniform("#0da794")),
               plotter_f=camera(name, hour, pitch), show_grid=False, add_axes=False),
        j.SaveCaseAnim(writer, name, resolution=(640, 360), keep_frames=True),
    ])
compact_post(*ops)
clips = [writer.post.animations[name].formats["mp4"] for name in ("side", "oblique")]
panel = pvff.Array(row_height=360).append_row(clips)
movie = writer.post.animations.get_or_create("views")
movie.video_by_ffmpeg(panel.to_ffmpeg(), outformat="mp4")
movie.read()
print(movie.formats["mp4"].path)
```

- `oclock` is the camera position relative to the target. 12 looks from +x, 3 from −y, 6 from −x and 9 from +y. Pitch is in degrees. Positive pitch looks down from above. At 90° the hour controls orientation. `downstream_shift` moves the target along x in units of `l0`. In this implementation the vertical camera offset is `r*sin(pitch_in_radians)` while the horizontal radius also includes `l0`. Preview framing with the actual coordinates.
- For an orbit pass `oclock_f=lambda case, i, vtk, marker: 3 + 12*i/len(steps)` instead of a fixed hour. For a steady comparison keep a fixed camera in each panel. Do not interpret moving-camera displacement as body motion. Use the same scale limits and legends across frames. If showing a time label, map `vtk.tstep` to a verified clock.
- For a marker-only clip use `j.Read(markers=markers)` and a bodies-only `j.Plot` followed by `j.SaveCaseAnim` with one camera callback per name. A callback receiving no field uses `marker.tstep`. For 3D slices or pressure coloring see [quick movies](dumps.md). For a separate force trace see [recorder](post.md).
- For a 2×2 arrangement, append two rows of two videos before `to_ffmpeg()`. Pass actual `clip.formats["mp4"]` or file paths. A list of independent clips needs consistent frame IDs, playback rate and duration before stacking. Run combination once after all writers finish.
- Verify the composite with ffprobe and inspect start, middle and end. Check geometry visibility, finite fields, labels, color range, clipping, camera orientation, and that every panel advances. At the example resolution expect 1280×360, same frame count as each camera. Report physical time range separately from playback duration.

For more control, load each CGNS grid and marker set once per step, compute the scalar or isosurface once, and render several views via PyVista subplots or [compact jobs](dumps.md). This also lets you keep a labeled body frame when a threshold produces no visible surface.
