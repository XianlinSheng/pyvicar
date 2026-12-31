# Configure and run a case

Start with the [2.x API guard and solver import](../SKILL.md). Use the [case guide](cases.md) to build the grid and geometry. For a one-step test in a fresh directory adapt `examples/01_geometry/01_sphere.py` with `step_test=True`. Run only when requested.

## Check the selected profile

Inspect the installed YAML and live fields. The repository profiles provide these defaults.

| Profile | Advection | Available options |
|---|---|---|
| Common | CN2 | `c.input.misc.bicg_precond`, `restart_autodetect`, `restart_autocopy`, `c.input.ib.iblank = "faster"` |
| GPU | AB2 | `c.input.misc.i_comm`, GPU blanking, `a100` and four tasks per node in the example job |

Both profiles include `c.input.misc.stop_time` and `c.input.misc.formats`. For a new solver check the actual version, boundary maps and resource requirements.

### Check SRJ weights

Common and GPU initialize `c.srj` with 36 weights. Select SRJ for pressure with `c.input.poisson.solver_type = "srj"` when requested. GPU also initializes `c.misc.srjad` with one Jacobi weight for advection–diffusion. The built-in case requires `c.srj.enable()` and `c.srj.set_params()` to generate the weights and has no `"srj"` pressure option by default.

For each schedule, compare `schedule.n_omega.value` with `schedule.omegas.value.arr.shape[0]`. Check the first line of `SRJ_params_in.dat` for the count followed by `n_omega`, then compare the weights in order. Repeat for GPU's `SRJ_params_in_AD.dat`. The preset and database readers in `pyvicar.tools.srj` return `SrjParams` with a plain integer `n_omega` and a NumPy array `omegas`.

## Flow and time

Distinguish inlet velocity, positive characteristic speed for Re, and the speed bound for the timestep. For an object towed through still water in the lab frame, prescribe the tow and start the fluid at rest. In a frame translating with the object, subtract the frame velocity from fluid and walls. Include the time to reach the observation point and check arrival in saved fields. A wake eight diameters downstream can take considerably longer than two diameter travel times.

```python
c.set_inlet("x1", [inlet_speed, 0., 0.])  # when imposing flow at x1
c.set_re(re, velocity=reference_speed, length=d)
c.set_tstep(velocity=max_velocity, dx=dx_min, time_scale=time_scale, n_periods=2,
            nsteps_unit=100, dumps_per_period=10, max_restart_interval=100,
            cfl_max=0.2 if c.input.time_step.advec_scheme == "ab2" else 0.4,
            step_test=False)
```

- `set_inlet` sets Dirichlet velocity and initializes the domain. For additional faces use the supported fields directly, e.g. `c.input.bc.y1.bcy1 = "symmetry"`. Pressure settings live in `c.input.pbc`. Inspect `.keys()` and `.vmap`. A symmetry face at y=0 does not move or halve the geometry automatically.
- In 2D use an x or y inlet. The [2D grid helpers](cases.md#build-the-grid-before-the-surface) set symmetry on both z velocity faces. Both write methods reject conflicting 2D values before changing files.
- A symmetric start can delay an alternating wake. When testing the onset, compare undisturbed initial flow with a small, documented transverse initial velocity (e.g. `c.input.domain.vinit` after `set_inlet`). Keep the inlet unchanged. Check later independent windows and the opposite perturbation. Treat a triggered wake as a sensitivity test.
- `set_re` stores inverse viscosity `re/(U*L)`. Use consistent characteristic scales. Keep them separate from the speed bound and smallest spacing used for timestep stability.
- Before writing, call `c.stat_tstep(cfl={"velocity": max_velocity, "dx": dx_min})` with the final settings. It raises `ValueError` for estimated CFL above 0.2 on AB2 or 0.4 on CN2. Equality passes. Omitting `cfl` skips this check. Reduce the timestep if the limit is exceeded. For a deliberately high-CFL comparison, pass `force_high_cfl=True` to `stat_tstep` to keep the estimate and emit a `RuntimeWarning` without changing the case. Check measured CFL separately in the solver log.
- Choose positive integers with `nsteps_unit % dumps_per_period == 0`. The helper rounds CFL-limited steps per period up to a multiple of `nsteps_unit`, then sets dt = T / steps per period and rounds `divu_tol/dt` down to one significant digit for `resmax`.
- Check `n_steps // n_dump == n_periods * dumps_per_period` for a full run. Both `n_dump` and `n_restart` are intervals in steps. The helper sets `n_restart = min(n_dump, max_restart_interval)` with a default cap of 100 steps.
- `step_test=True` keeps dt and sets `n_steps`, `n_dump` and `n_restart` to 1. It configures one step. `stat_tstep` can still print a hypothetical 100 dumps per T. Check the actual fields before launch.
- For a fractional duration such as 3.5 periods use an integral step count and verify the time it represents, or configure enough steps and set `c.input.misc.stop_time = 3.5*T` if supported. Common checks absolute simulated time after each step with a tolerance of 1% of dt. Align the target to desired outputs. Never assume a final checkpoint.
- Apply requested overrides **after** helpers, e.g. `c.input.time_step.n_restart = 50`, `c.input.poisson.itermax = 10000`, `c.input.ad.resmax = 1e-6`. Confirm the requested values on disk. For AB2, pressure preconditioning and stability see [diagnosis](diagnosis.md).
- The local convention is **at least 2,000 Poisson iterations allowed**, especially for large production grids. Keep higher profile defaults such as 10,000 on Common. Check `c.input.poisson.itermax.value` after all overrides. The limit is a maximum. A successful solve can converge much earlier. Preserve an explicitly requested comparison budget and identify any deliberately lower diagnostic cap.
- On local common inspect `c.input.misc.formats`. Defaults include `fields="cgns"`, `marker="vtm"`, `report="csv"`. Set `c.input.misc.formats.fields = "vtm"` only if needed and verify the index and pieces. See [dump checks](dumps.md). Verify dump availability before relying on `flow_type="motion_check"`.

For a slot, a translating or oscillating wall or a pressure-driven flow see [channel boundaries](channels.md).

## Instrument the case

For flow across a whole section see [the flux trace](fields.md#a-low-storage-cross-section-trace). For a requested point inside the domain, find the nearest cell center. Verify actual coordinates and that the point stays in fluid. The following uses a 3D target. In 2D choose a valid z layer explicitly.

```python
import numpy as np
from pyvicar.grid.previewer import get_grid

def nearest_cell(axis, target):
    nodes = get_grid(c, axis)
    if not nodes[0] <= target <= nodes[-1]:
        raise ValueError("Probe outside domain")
    centers = (nodes[1:] + nodes[:-1]) / 2
    return int(np.argmin(abs(centers - target))) + 1

ijk = [nearest_cell(a, x) for a, x in zip("xyz", gm.center + [d, 0., 0.])]
c.probe.nodes.ijk = np.array([ijk], dtype=int)
c.probe.nodes.n_probe = 1
c.probe.markers.bimi = np.array([[1, 1]], dtype=int)
c.probe.markers.n_probe_marker = 1
c.input.time_step.n_probe = 2
```

The two counts match the rows of the N×3 global cell indices and M×2 body/marker pairs. Omit the marker settings unless wanted and verify the indices exist. `time_step.n_probe` is the report interval. On Common check both probe and drag/lift cadence against this interval and `i_draglift`. A zero interval can leave header-only files. Compare `probe_in.dat`, `probe_out.00001.dat` and `probe_Marker_out.00001.dat`. The node probe header reports lower grid nodes. Compare values with the selected cell's CGNS velocity and pressure.

Common writes one `probe_out.00001.dat`-style file per node probe, numbered by input row. Check the header indices and columns. Normally these are time, u, v, w and pressure, with another column for the [single passive dye](dye.md) example. Some Fortran output drops the E for three-digit exponents. For these numeric probe reports with NumPy 1.23 or later use the following reader.

```python
import re
import numpy as np

def probe_number(s):
    s = s.upper().replace("D", "E")
    return float(re.sub(r"(?<=\d)([+-]\d{3})$", r"E\1", s))

data = np.loadtxt(probe_path, encoding="ascii", converters=probe_number, ndmin=2)
assert data.size and np.isfinite(data).all() and np.all(np.diff(data[:, 0]) > 0)
```

Check time gaps against the requested cadence. At a matching dump time, compare to `VEL` and `P` at the actual cell center. For shelter or recirculation, report speed magnitude separately from the signed streamwise component.

## Partition and write

Set `cell_limit` and `rank_limit` from the requested resources. Adjust the example rank count before generating the job.

```python
from pyvicar.case.case_setter import get_ncell

c.set_partition(ranks_per_node=4, cells_per_rank=100_000, max_nodes=1)
j = c.job
j.output, j.error = "log.out", "log.err"
nx, ny, nz, cells = get_ncell(c)
if cells > cell_limit or c.nproc > rank_limit:
    raise ValueError("Resource ceiling exceeded")
if j.nodes.value*j.ntasks_per_node.value != c.nproc:
    raise ValueError("Check MPI and job allocation")
c.stat_grid()
c.stat_tstep(cfl={"velocity": max_velocity, "dx": dx_min}, tdt={"time_scale": time_scale}, ndmp={"time_scale": time_scale})
c.stat_viscosity(re={"velocity": reference_speed, "length": d}, yplus={"y": dx_min, "tau": {"velocity": reference_speed, "length": d}})
c.stat_partition()
c.write()
# c.bash()
# c.sbatch()
```

On Common, estimate cells as `(nx - 1)*(ny - 1)*(nz - 1)`, including the two z cells for 2D. The helper rounds `cells / cells_per_rank / ranks_per_node` to whole nodes, then limits the result to 1 through `max_nodes`. Use `throw_exceed=True` to reject estimates above that cap. Set `ranks_per_node` explicitly because the helper writes it to `job.ntasks_per_node`, overriding the profile default.

For fixed decomposition, `c.set_partition_total(n)` or direct `c.input.parallel.npx, c.input.parallel.npy = nxp, nyp` only sets solver fields. Enable the job and set `nodes` and `ntasks_per_node` to match the allocation. Recheck `npx*npy` against `mpirun -np` and the allocation.

For Slurm use actual `j.account`, `j.partition`, `j.time`, `j.qos`, `j.gres` and `j.flags` as appropriate. The last two take lists of strings. For example, `j.gres = ["gpu:1"]` writes a request for one GPU per node. Check defaults even if the script omitted them. Local Bash ignores scheduler directives. A job configured for multiple nodes or GPUs requires a matching environment.

The job writer always includes account and partition lines. Replace example values for submission. Conda deactivation defaults to enabled. Set `j.conda_deactivate = False` to skip it. Module purge, use and load run automatically. Check `bash -n job`, module paths, executable and resource limits before execution. Local `c.bash()` runs the job directly. Capture stdout and stderr separately if needed.

Check `input.dat`, `probe_in.dat`, enabled body and surface files, nonuniform axis files, common's `SRJ_params_in.dat`, optional edge/IB2 files and `job`. A new `Case(path).read()` reads results, **not** the saved input configuration. Retain the generation script. Apply all overrides before one `c.write()`. Rewriting from the same object can append a second input block and leave old values first. Regenerate with a fresh configured object in a new directory. Verify a single `Parallel Configuration` header and the actual settings.

Read the saved files independently. In local common `input.dat` has field labels followed by a value row. `canonical_body_in.dat` and `ib2_in.dat` put numeric values before labels. In `unstruc_surface_in.dat` consume the declared numbers of indexed vertices and elements per body. Each surface ends with a separate copy of the [shared fluid point](cases.md#fluid-inside-an-enclosure). Check symbolic choices against the printed integer maps. Nonuniform axis files have a one-based index then the coordinate, e.g. `np.loadtxt(c.path/"xgrid.dat", usecols=1)`. Compare lengths, endpoints, widths and cell centers with the generator. Even without resampling, floating-point segment construction can add an extra interval near a requested boundary.

Use the [input scanner and archive checks](archive.md) for an independent read of the generated settings or to plan a restart.

## Hand off a case

If the recipient has the solver, keep the installation root an argument. Write a preview on the first machine. Regenerate a complete case on the recipient's machine. Use the same scene parameters and different fresh destinations.

```python
from pyvicar.case import Case as BaseCase

Case = BaseCase if prefix is None else pyvicar.import_case(prefix)
c = Case(destination)
# Build the geometry, grid, flow and outputs here.
if prefix is None:
    c.set_partition_total(ranks)
else:
    c.set_partition(ranks_per_node=ranks, max_nodes=1)
c.write()
```

With a generic Case, `set_partition` enables a job that fails during writing and can leave partial inputs. Label the base inputs for inspection only. Include a preview and instructions for a short test, then verify that the generator works after unpacking elsewhere. Readers such as `BaseCase(path).dump.cgns.read()` work on returned fields without a solver. Check that the expected frames exist before encoding.

## Run locally when requested

Use a Bash environment where `conda` and `module` are available to child shells. The example job leaves Conda, purges modules, adds the selected installation's module directory and loads `vicar3d/common` with Intel MPI. To capture both streams of a script with an enabled local launch, use a fresh log, for example `python -u run.py > run.log 2>&1`. Limit threaded libraries alongside MPI ranks. `c.bash()` runs the generated job synchronously. `c.sbatch()` requires Slurm and submission alone says nothing about completion.

For a one-step sphere with all outputs enabled, verify a force sample, field, marker manifest and pieces, and complete restart packs. Inspect warnings, actual output and target time independently of the exit code.

Check both streams for `Aborting`, wrong 2D normals and earlier convergence messages. A timing footer and zero exit status can accompany an abort. Use the [diagnosis guide](diagnosis.md) when expected steps or outputs are missing.

### Check a pilot before scaling up

Estimate the cell count, steps, expected dump count, disk use and wall time. Inspect the measured peak CFL and its position, especially in narrow gaps and near moving tips. If it exceeds the intended range, reduce dt and retest through the same physical time. As a starting estimate use `dt_new = dt * target_cfl / observed_peak` with a margin. Increase the step count and output intervals proportionally to preserve physical coverage and sampling. Recheck convergence, elapsed time and available space. Compare measured `Max Divergence` with the target independently of the pressure residual. Passing `resmax` does not guarantee the requested divergence. A startup check cannot establish a developed wake.
