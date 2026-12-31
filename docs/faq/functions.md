# Functions FAQ

## What is a high-level helper function?

A high-level helper performs common calculations or conversions, then sets several lower-level Case fields for you. Use one when it covers the requested operation; use direct settings for options without a matching helper. The helpers are attached to the `Case` interface, so scripts usually call them as methods such as `c.create_grid(...)` or `c.set_re(...)`.

## What does `c.set_re()` do?

`c.set_re(re, velocity, length)` converts the requested Reynolds number to the solver's stored inverse kinematic viscosity value by setting:

```python
c.input.time_step.re = re / (velocity * length)
```

Pass the characteristic velocity and length used to define the Reynolds number. Related `c.stat_viscosity(...)` diagnostics can calculate and print Reynolds-number or wall-unit estimates using the supplied scales.

## Which helpers configure flow, time stepping, grids, and geometry?

### Flow, timestep, and partition

- `c.set_inlet(inlet, velocity)` sets a Dirichlet velocity condition at the named inlet and initializes the domain velocity from that vector.
- `c.set_tstep(velocity, dx, time_scale, ...)` chooses the timestep, step count, dump and restart intervals, and Poisson residual tolerance. Choose `dumps_per_period` to divide `nsteps_unit` evenly. The restart interval is the smaller of the dump interval and `max_restart_interval`, both in steps.
- `c.set_partition(ranks_per_node=48, cells_per_rank=100e3, max_nodes=16)` estimates whole nodes from the grid and target cells per rank. It sets the solver decomposition, `job.nodes` and `job.ntasks_per_node`. Pass `throw_exceed=True` to reject estimates above the limit.
- `c.set_partition_total(nproc)` sets the parallel decomposition for a specified total process count.

### Grid and geometry

- `c.create_grid(...)` creates and applies a `GridModel`; it returns that model, which includes the grid center and dimensions. `c.apply_grid_model(...)` applies an existing model.
- Grid helpers such as `c.refine_grid(...)`, `c.uniform_grid_n(...)`, `c.uniform_grid_dx(...)`, and `c.grid_2d(...)` configure grid spacing and dimensionality. See the geometry and motion examples for 2D/3D differences.
- Geometry helpers such as `c.append_sphere(...)`, `c.append_cyl_2d(...)`, `c.append_plane(...)`, and the STL/CSV/NPZ helpers create or load geometry and attach a solid or membrane body. For example, `c.append_sphere(radius, dx, gm.center)` returns body and surface objects.

Body helpers are usually sufficient for typical cases and avoid manual edits to the nested canonical-body tree. Use low-level body settings only when a requested option is not covered by a helper.

Choose parameters from the user's case and the nearest example; the helper call signatures and appropriate geometry differ by dimension and object type.

## How do I set the z boundaries in 2D?

Use `c.grid_2d(dz)` after configuring x and y, or use `c.create_grid(..., dim2=True)` or `c.apply_grid_model(...)` with a 2D model. Each call sets both z velocity faces to symmetry (4), replacing any earlier velocity BC types on those faces. This keeps the solver from counting the two spanwise faces as outlets. The z pressure defaults stay Neumann (2). Use an x or y face for `c.set_inlet()`.

Direct assignments change only the named fields. If you configure the grid manually, include these settings alongside the grid dimensions and spacing.

```python
c.input.domain.n_dim = 2
c.input.bc.z1.bcz1 = "symmetry"
c.input.bc.z2.bcz2 = "symmetry"
```

Both `c.write()` and `c.input.write()` check the final values before writing. Correct any reported conflicts, including overrides made after grid setup. Changing `n_dim` back to 3 directly also leaves the boundary settings in place.

## How do I check the estimated CFL?

Call `c.stat_tstep` before `c.write()`. The estimate is `dt * velocity / dx`.
Use a speed bound and the smallest relevant spacing. Omitting `cfl` skips
the check. AB2 accepts up to 0.2 and CN2 up to 0.4. CN1 has no limit here.

```python
estimate = {"velocity": 2.0, "dx": 0.02}
c.stat_tstep(cfl=estimate)
```

A higher estimate raises `ValueError`. Reduce `dt` or pass a suitable
`cfl_max` to `c.set_tstep()`. For a deliberate comparison,
`c.stat_tstep(cfl=estimate, force_high_cfl=True)` emits a `RuntimeWarning`
and prints the statistics without changing `dt`. Check the measured CFL in
the solver log as the flow develops.

## How do I write a case and leave job submission to the user?

Call `c.write()` after configuring the case. It creates the case directory structure and writes solver input, grid, body, and enabled job files. Keep SLURM settings in the script when needed; do not remove them just because execution is disabled.

A typical ending, adapted from the selected example, retains job configuration, writing, relevant diagnostics, and commented run/submission hooks:

```python
# Job settings adapted to the user's cluster and task
# c.job.enable()  # Only needed if you skipped c.set_partition(...).
c.job.account = "account"
c.job.partition = "partition"

# Keep applicable diagnostics from the example, using this script's values.
c.stat_grid()
c.stat_tstep(
    cfl={"velocity": max_velocity, "dx": dx},
    tdt={"time_scale": time_scale},
    ndmp={"time_scale": time_scale},
)
c.stat_viscosity(
    re={"velocity": velocity, "length": d},
    yplus={"y": dx, "tau": {"velocity": velocity, "length": d}},
)
c.stat_partition()
c.write()

# Optional grid preview
# c.show_grid(gm.center)

# The user can uncomment one when ready:
# c.bash()
# c.sbatch()
```

The diagnostic values `max_velocity`, `dx`, `time_scale`, `velocity`, and `d` are from an example workflow. Define or substitute them using the new script's physical parameters; do not copy example variable names blindly. `c.bash()` runs the generated job script locally, while `c.sbatch()` submits it to SLURM. Keep both commented by default and do not execute either hook unless the user explicitly asks you to run or submit the job.

## How do I inspect a case and its configuration?

- `c.stat_grid()`, `c.stat_tstep(...)`, `c.stat_viscosity(...)`, and `c.stat_partition()` print setup diagnostics. Some diagnostics need physical values not stored in the case, so pass the relevant values from the script. Keep only diagnostics useful for the requested case.
- `c.show_grid(...)` can preview the grid when supported by the environment; examples commonly leave this call commented.
- Read the generated input files to review the actual settings and defaults used by the selected installation.

## How do I read and postprocess solver results?

For an existing case, use the `Case` class corresponding to that case and verify that required solver outputs exist. For example, `c.draglift.read()` loads force data and `c.draglift.proc()` processes force series. The postprocessing examples also cover plots, JSON/CSV reports, isosurfaces, slice contours, body animation, recording, compression, and compact datasets. Managed postprocessing artifacts are written under the case's `Post` directory.

Import `compact_post` from `pyvicar.tools.post` and `jobs` from `pyvicar.tools.post.dump` to process frames. For example, pass `jobs.Read(fields=c.dump.cgns, markers=c.dump.marker)` first, followed by processing and rendering jobs. Use `jobs.Plot` and `jobs.SaveCaseAnim` to render a video. See [the compact example](../../examples/03_postprocess/07_compact_post.py).

Use `report.plot_by_matplotlib(fig)` for PNG figures, `report.json_by_dict(data)` for JSON, and `report.csv_by_dataframe([data])` for a flat CSV row. `animation.video_by_ffmpeg(video)` produces MP4 by default. Pass `outformat="gif"` for GIF output.

For a parameterized collection of cases, `examples/04_project/` demonstrates an external project manager that converts parameter codes to settings, creates and runs cases, performs per-case post jobs, transfers selected files, and computes cross-case statistics. This study-specific orchestration is not a built-in `pyvicar` function.
