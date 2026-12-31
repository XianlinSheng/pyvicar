# Inspect outputs, compute forces and record time series

Use the [version guard and Case import](../SKILL.md) first, then follow `examples/03_postprocess/01_draglift.py`. Point a fresh Case at the existing result. Do not call `write()` on it. Work on a copy when output names could collide. For field and marker work see [dumps](dumps.md).

## Present selected results

When the user wants to see results in a browser, use [`$web-present`](../../web-present/SKILL.md) if available. It can show arbitrary arranged HTML, logs and media alongside simulation products. Check units, time coverage and the interpretation first. Choose a private session outside the input case. Follow the skill's handoff guidance for the private link, SSH forwarding and automatic shutdown.

To locate already generated products, use the guarded imports above and a fresh case. Select only names and formats found on disk.

```python
c = Case(path)
c.post.read()
plot = c.post.reports["forces"].formats["png"].path
movie = c.post.animations["speed"].formats["mp4"].path
```

Pass the selected paths to `present.py show`. Republish completed outputs with `put` under stable IDs. A single coordinator publishes after all ranks finish writing. Keep solver and viewer lifetimes independent. If the skill or a permitted viewer host is unavailable, deliver the plots, movies or offline page directly.

## Inventory first

- Use `c = Case(path)` and the reader for the files present, such as `c.draglift.read()`, `c.report.read()`, `c.dump.cgns.read()` or `c.post.read()`. Reserve `c.read()` for complete case folders. Repeated reads on one object can duplicate bodies.
- Check `drag_lift_body_*.csv`, expected body IDs, nonempty rows, timestamps, finite values, duplicate or missing records across restarts, and the requested time range. Header-only files can occur with `time_step.n_probe=0` or `domain.flow_type="motion_check"`. Compare with solver logs and sampling settings before inferring failure.
- Confirm the physical scale before using seconds, hertz or newtons. A file column named `time` can be in solver units. If the scale is unknown, report in model units and identify the conversion needed.
- A single sample supports instantaneous values and a point plot. It cannot establish a mean cycle, frequency, trend or statistically converged load. For a periodic mean verify whole periods and state any transient discarded.

## Process forces

Assume `path`, `velocity` and reference area `area` have been established. Use positive, consistent scales. This block reads the first reported body and checks alignment before any aggregation.

```python
import numpy as np
import matplotlib.pyplot as plt
from pyvicar.tools.post.time import stat

c = Case(path)
c.draglift.read()
if not c.draglift or not c.draglift.n_series:
    raise ValueError("No force samples")
t = c.draglift.time1
assert np.isfinite(t).all() and np.all(np.diff(t) > 0)
for body in c.draglift:
    np.testing.assert_array_equal(body.time.ravel(), t)
d = c.draglift.proc()
cx, cy, cz = [series[0] / (velocity**2*area) for series in (d.cx, d.cy, d.cz)]
assert np.isfinite([cx, cy, cz]).all()
out = Path("comparison")  # fresh destination outside the source
out.mkdir()
writer = Case(out)
writer.create_csv_dataframe(dict(t=t, cx=cx, cy=cy, cz=cz), "forces")
writer.create_json_dict(dict(area=float(area), speed=float(velocity), cx=stat(cx)), "forces")
fig, ax = plt.subplots(layout="constrained")
ax.plot(t, cx, marker="o" if len(t) == 1 else None)
ax.set(xlabel="Time", ylabel="Cx")
writer.create_matplotlib_fig(fig, "forces")
plt.close(fig)
```

- `len(c.draglift)` counts body records. `c.draglift.n_series` counts timestamps in the first record, `c.draglift[1]`. Check `body.i_body.value` for the solver body number. Processed lists such as `d.cx[0]` start at zero. `d.time` and `c.draglift.time1` are 1D. The latter always refers to the full first-body clock.
- The common solver already accounts for the factor of ½. Use the requested area. Example 01 uses d². The sphere Reynolds sweep uses πd²/4. For `body_dim=2`, common divides in-plane forces, z moment and power by extrusion thickness. Use a unit span there. State the axis and sign. One wing convention takes +x as drag, +z as lift and input power as `-d.cpw[0]/(U**3*A)`. Confirm these before adopting them. Distinguish the fluid force on a towed object from the opposing force a holder applies to keep it on track. State who feels the reported force and mark left and right in their frame.
- For oblique flow, use relative velocity for the inflow. Transform geometry, offsets and reference directions into the same coordinates. Project the chosen body’s total vector onto the requested axis before interpreting its sign. For example, the force opposing travel in a crosswind is the component along the backward travel axis. In a wind-aligned grid it can involve both x and y. Use travel speed for propulsive power and state the speed used to normalize coefficients.
- Inspect `d.cxp` and `d.cxs` for pressure and shear components. `proc` offers `sum_force`, `sum_moment`, `sum_power`, `sum_area` with e.g. `cx_sum`. With pandas 3, `sum_force=True` can fail on read-only arrays. Prefer `np.stack(d.cx).sum(axis=0)` on aligned bodies. Normalize the total once by the appropriate reference area.
- Verify saved products via `fresh = Case(out)`, `fresh.post.read()` and `fresh.post.reports["forces"].formats["csv"].to_pandas()`. `post.reports.read()` alone can miss the enclosing directory activation. Generated reports are in `Post/Reports`. Raw solver reports use `c.report`, e.g. [wing kinematics](wing.md).

If normalization or orientation is missing, preserve signed solver channels and time. Do not infer a projected reference area from the instantaneous `area` column or label axes as drag and lift without the directions. Use the same separate `writer` after checking the clock and raw channels.

```python
raw = {"time": c.draglift.time1, "cx_raw": d.cx[0], "cy_raw": d.cy[0]}
writer.create_csv_dataframe(raw, "body1")
fresh = Case(str(out))
fresh.post.read()
saved = fresh.post.reports["body1"].formats["csv"].to_pandas()
np.testing.assert_allclose(saved.cy_raw, raw["cy_raw"])
```

When the user asks about **push**, name the recipient. The fluid’s force on a body and the body’s force on the fluid point in opposite directions. For power, distinguish signed work on the fluid from what a motor draws. For separate drives without energy recovery, add each drive’s positive power before averaging. Label any assumed efficiency or omitted mechanical losses.

For a meeting figure show the actual time window, axes and body IDs. Keep startup transients visible. An inset can show smaller later variations without changing the statistics. Use a shared time axis for aligned records. Send the underlying CSV or summary with any plot.

On the tested Common build, `i_draglift = True` writes 1. In both GCM and SSM the solver then smooths the reported forces and moments after step 1, weighting the new sample and previous report equally. This happens **before** Python filtering. Peak timing and amplitude can differ from the loads driving body motion. In this build `cpw` skips that smoothing. For rigid motion, check power using the dot products of force with pivot velocity and moment about that pivot with angular velocity, all at matching times. A smoothed torque times instantaneous speed can miss a sharp power peak. Verify `UTIL_DRAG_LIFT` and the actual sampling interval before reconstructing any values. Check startup and restart steps separately. For the tested [forced heave and pitch](cases.md#set-forced-rigid-motion), `CORE_TIME_STEP` skips the first boundary update from rest. Use the mean of the previous and current angular rates for the rotational work check, as in Common’s `BOUNDARY_MOVE`. Compare against the reported `cpw` before splitting power by axis.

For the Common 3D case using unit reference speed and length, physical input power to the fluid in watts is `-cpw * 0.5 * rho * U**3 * L**2` with SI values. For a 2D extrusion, replace L² with L times the represented physical span. Verify the assumed spanwise uniformity. Multiply time increments by L/U before integrating work. Account for startup, missing first intervals and any returned power. Check whether drive losses or the available torque could change a feasibility claim. A prescribed speed models the load at that speed. It cannot predict how fast the drive will turn. Check [flux plane settings](fields.md#a-low-storage-cross-section-trace) before interpreting a zero flow trace.

## Compare mounting points

If a rigid shape and its **held pose** stay fixed, use one load history to compare moments about candidate supports. On the tested Common solid, the origin O is `body.position.centx, centy`. Confirm the written coordinates. For a new point P use the reported total channels at each time, with both points in solver coordinates.

```python
cx, cy, cmz = d.cx[0], d.cy[0], d.cmz[0]
moment_p = cmz + (ox - px) * cy - (oy - py) * cx
```

Positive z is counterclockwise on an x-right, y-up drawing. For a 2D Common model with unit reference speed and length, multiply the shifted moment by `0.5*rho*U**2*L**2*span` for N·m under a uniform physical span assumption. Check a short second run with a different reference center. Compare signed mean, RMS and absolute peak over matched windows. A small mean can hide severe alternating loads. If a support changes flow or motion, simulate each alternative.

## Time windows and filters

For a repeating drive, compare consecutive blocks of complete cycles at the same phases. Plot the per-cycle quantity as well as the aggregate. The motion can repeat long before the wake settles. If an early advantage vanishes later, distinguish startup performance from sustained operation. Check the boundary and resolution sensitivity of the remaining difference.

Check a mask like `(t >= start) & (t < end)` for nonempty data and adequate coverage **before** `d = c.draglift.proc(cut=[start, end], filter_cutoff_period=period)`. Omit filtering unless needed. Either bound may be `None`. The lower bound is inclusive, the upper exclusive. A start past the last sample can silently select the full record. Validate `d.time` against the mask.

- Cutting precedes filtering. Require increasing, nearly uniform samples and a cutoff period longer than two sampling intervals. The current Butterworth path needs more than 15 samples for padding and enough physical signal for a meaningful result. Check edge effects. The direct equivalent is `TFilter.butter(times, period).filt(values)` from `pyvicar.tools.post.time`. The local implementation forces order 4 even when an order argument is supplied.
- `stat(series)` computes sample statistics. For irregular samples use time-weighted integration over the chosen interval. `amp, freq = tfourier(values, dt)` returns amplitude first. Check normalization with a sine at a resolved positive bin. Check conventions before doubling any bins.
- For two aligned 1D records use `k = correct_k(x, target)` for a least-squares scale or `k, b = correct_kb(x, target)` for an affine fit `k*x+b`. Exclude missing values and avoid constant regressors. Keep original and reconstructed quantities separate.
- `prepend_fill(series, c.draglift.n_series, 0)` right-aligns a series with a discarded prefix. When an end was cut too, align on time explicitly. Exclude all padding from statistics.

## Compare to a measurement

Convert clocks, units, location and direction before comparing. For example, use the upstream meter to set the inlet, then hold out a second meter for validation. Match its position, sensing area, averaging interval and reference frame in the simulated data. Test the effect of its position uncertainty. A fitted input cannot independently confirm the model.

For a moving source passing several sensors, align each record with the local passage of the same landmark. Compare equal time windows relative to that event. Separate the first response from the trailing wake. The peak of speed can differ from the peak along a sensor axis.

Check time increments against the sampling interval. An increasing clock may have gaps. Split into contiguous records for a regular FFT or fit at the actual sample times. Report window length, cycles and frequency resolution (about 1/window duration). Finer frequency plotting alone does not improve resolution. Compare peaks across windows and with a matched control.

Use the signed component the sensor sees. A wake can produce a transverse force cycle and two streamwise peaks in that cycle. Check harmonics against a [probe](run.md#instrument-the-case) before attributing a vibration. Fixed-body forces suggest possible forcing frequencies. They cannot establish structural response or sound level.

## Synchronize a recorder

Use the `forces` CSV above and the [speed animation](dumps.md#quick-movies) saved under the same `out`. Use exactly the same field steps for each panel. The example assumes continuous step numbering from one and a force sample at every step. For sparse or restarted records, build a verified step-to-sample mapping instead.

```python
import numpy as np
import matplotlib.pyplot as plt
from pyvicar.tools.post import compact_post
from pyvicar.tools.post.dump import jobs

c = Case(path)
c.draglift.read()
c.dump.cgns.read()
writer = Case(out)
writer.post.read()
df = writer.post.reports["forces"].formats["csv"].to_pandas()
t, cy = df.t.to_numpy(), df.cy.to_numpy()
np.testing.assert_allclose(c.draglift.time1, t)
frames = c.dump.cgns
assert len(frames) and all(1 <= f.tstep <= len(t) for f in frames)

def draw(st):
    stop = st.f.read["tstep"]
    fig, ax = plt.subplots(figsize=(6.4, 2.4), dpi=100, layout="constrained")
    ax.plot(t[:stop], cy[:stop])
    ax.scatter(t[stop-1], cy[stop-1])
    ax.set(xlim=(0., t[-1]), ylim=(cy.min()-1, cy.max()+1), xlabel="Time", ylabel="Cy")
    plt.close(fig)
    return fig

compact_post(jobs.Read(fields=frames, read_fields_data=False),
             jobs.Matplotlib(writer, "force_trace", draw, dpi=100))
movie = writer.post.animations["speed"].formats["mp4"]
trace = writer.post.animations["force_trace"].formats["mp4"]
stream = movie.to_canvas(row_height=.4).append_row([trace]).to_ffmpeg()
combined = writer.post.animations.get_or_create("speed_with_forces")
combined.video_by_ffmpeg(stream, outformat="mp4")
combined.read()
```

Check frame times, count, order, rate and duration in both inputs and the combined video. Use stable axes and inspect representative frames. Run composition once after all ranks finish writing.
