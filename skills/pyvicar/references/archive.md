# Inspect existing cases and continue a run

## Read an existing case

Separate **configured inputs**, **execution history** and **available results**. With no generator, use the read-only [input scanner](../scripts/scan_inputs.py) from the skill directory. It needs only standard Python.

```sh
python scripts/scan_inputs.py /path/to/case
python scripts/scan_inputs.py --json /path/to/one /path/to/two/input.dat
```

It reports selected numeric settings and source lines from 2.x Common and GPU `input.dat` files. Check both velocity and pressure on the same face, e.g. `bc.x2.bcx2`, `pbc.x2.pbcx2` and `pbc.x2.pppx2`. Interpret numeric codes with the selected solver. A [user slot](channels.md#feed-a-2d-slot) can put lengths in velocity fields. A repeated section, missing required row or malformed value can prevent a summary. Check the original lines and printed choice maps. It does not read the job, grid files or geometry. Compare the following by hand or in your audit script.

- Match `parallel.npx * parallel.npy` with the literal MPI command and allocated ranks. Confirm the requested machine and solver profile.
- Distinguish grid cells `(nx-1)*(ny-1)*(nz-1)`, centers geometrically outside solids, and solver-classified fluid cells. Use [actual masks](dumps.md) for the last count. For a 2D extrusion also report the in-plane count.
- For one-based cell index i on a uniform axis, the center is `(i - 0.5) * xout / (nx - 1)`. On a stretched axis average nodes i and i+1, i.e. `(x[i-1]+x[i])/2` in NumPy. Measure distances from the requested face or center using the written geometry.
- `probe_in.dat` gives **counts and locations**. `time_step.n_probe` is a **step interval**. For regular schedules starting at zero, direct samples at every dump need positive intervals and `n_dump % n_probe == 0`. With unit length and velocity scales, physical step duration is `dt * L / U` seconds for L in meters and U in m/s. Check restart offsets, initial output rules and absolute stop time before predicting counts.
- Verify actual steps in [logs](diagnosis.md), [reports](post.md) and [field files](dumps.md). For a partial archive, use only the corresponding component readers on a fresh Case. Save new products elsewhere.

## Restart a compatible case

For [passive dye](dye.md#continue-an-existing-dye-front), check the separate scalar restart switch and pack. For a [body released from rest](cases.md#let-the-flow-turn-a-pinned-body), check which position and motion values come from the checkpoint.

Retain the originals. Match solver build, geometry, grid, dt and decomposition. Check each required pack across **all** ranks for one complete step. Directory presence, timestamps or the last printed step alone cannot establish that. If a newer slot is partial, use the last verified complete slot. Do not relaunch a case already at its target.

- For common builds exposing both fields, set `c.input.misc.restart_autodetect = True` and `c.input.misc.restart_autocopy = True` before writing. The solver starts cold if it finds no restart output, so verify its detection message and the first resumed step. In this Common build `n_steps` counts **additional** steps. For a checkpoint at 200 and target 600 choose 400 and check the absolute stop time.
- For explicit staging, call `c.restart.read()`, then inspect active pools such as `c.restart.flow.latest.path`, `c.restart.body.latest.tidx` and any IB2 or scalar state. Check completeness and consistency first. `c.restart.to_restart_in(tidx=1)` or `tidx=2` **replaces** each active pool's `in` directory. The default picks by modification time per pool. Set `c.input.domain.i_restart = True` and verify any additional module-specific options on the selected installation.
- On the tested Linux Common build, flow starts with a Fortran record of three local grid counts, followed by a clock record. Body starts with that clock. Verify the build's reader first. Here a clock payload is `struct.unpack("<i3d", payload)` for step, time, dt and Re, with a 4-byte length marker on either side. Check both markers and remaining records for truncation. Identical file sizes can hide a stale rank. Only require packs used by the case.
- Check the first resumed step and time. Save each segment separately. Compare any overlap before joining. Keep samples through the selected checkpoint from the first segment and later samples from its continuation. Check for gaps, duplicate times, missing probes and discontinuities in poses and loads.
