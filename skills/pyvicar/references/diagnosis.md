# Diagnose a ViCar3D attempt

Find the **first abnormal phase and step** before proposing a fix. A final Poisson failure, Fortran abort or Python `CalledProcessError` can be downstream of an earlier problem. Preserve the failing inputs and logs and avoid retrying directly over the only checkpoints.

## Reconstruct the timeline

1. Match the case, executable, input files, timestamps and, where applicable, allocation and step IDs to one attempt. Separate appended runs. Record scheme, dt, nominal and minimum cell spacing, reference and maximum speeds, processor layout, formulation, preconditioner, tolerances, motion phase and restart time.
2. Read stdout and stderr. The bundled [log scanner](../scripts/scan_log.py) takes one file at a time. Run these commands from the skill directory with absolute log paths. Use a fresh destination for the CSV.

```bash
python scripts/scan_log.py /path/to/log.out
python scripts/scan_log.py /path/to/log.out --csv > steps.csv
python scripts/scan_log.py /path/to/log.err
```

The scanner extracts observations from the common solver's English log format. Inspect raw lines around reported events. CSV rows start at `NTIME`. A missing value means the corresponding message was absent or unreadable. A step header announces an attempted step. Compare it with the last monitored step, stop confirmation, footer, solver exit and any outer wrapper status. These can differ. Monitoring can also be sparse or disabled.

The Poisson peaks summarize the **last printed** iteration and residual of each attempted step. Inspect the corresponding lines for a fallback or interrupted solve before comparing to a tolerance.

The pressure and velocity columns (e.g. `p_max`, `u_min`) come from the cell extrema lines. Face velocities and bounds including ghost layers are separate. Inspect the first departure from the expected flow, such as a growing reversal at the ends of a straight pressure-driven slot. Low divergence can coexist with a severe velocity instability. Compare consecutive steps and probe traces. Saving every even step can hide alternating flow directions. Verify the location in a field before interpreting a sign change as physical.

The phase column is the last recognized phase. `last_fresh_cells` is the last printed count in each step, possibly for only one group. `pre_fallback_*` records the row before a backup solve. `last_poisson_*` gives the last row printed, and `prior_same_iter_residual` captures an immediately preceding repeated iteration label. Check earlier steps, other ranks and unsampled intervals too. The scanner cannot assign a cause or certify convergence.

3. Compare actual `Max CFL`, `Max Divergence`, velocity and pressure residuals, iteration counts, nonfinite values, fresh/ghost cells and dump or restart messages across steps. Distinguish a diagnostic `Max. acceptable error` setting from an actual error. Inspect extrema positions and the first bad field if available. Fortran may print `D` exponents or omit `E` for large exponents. A zero CFL after overflow or NaNs does not indicate recovery.
4. Compare the last complete report time, dump steps and valid restart with the requested target. Account for output intervals. **Search for `Aborting` even after a zero exit code and a timing footer.** Read the text summary as well as CSV. Pre-step messages have no CSV row. The order of output from different ranks can vary.

## Choose a discriminating check

| First reliable evidence | What to check next |
| --- | --- |
| No solver banner or NTIME | Verify interpreter, generated job path, module environment, binary dependencies, MPI ranks and permissions. After loading the job’s modules check `command -v mpirun` and use `ldd` on a trusted Linux executable to look for unresolved libraries. Hydra socket failures precede CFD. A termination signal alone does not say who sent it or why. |
| Failure while reading input or starting a restart | Verify correct add-on, grid counts, active optional files and matching restart packs. Check all rank files, geometry, solver build, decomposition and selected slot. |
| Divergence during body motion, rasterization, Iblank, ghost or fresh cell setup | Locate the body and mesh at the first failing time. Check the full swept envelope and surface quality as below. |
| Sustained or accelerating rise in measured CFL, velocity extrema or velocity residuals **before** pressure trouble | Prioritize timestep stability. Repeat from a known clean state with smaller dt at the same physical horizon. |
| Pressure residual stalls, oscillates or grows at modest CFL, especially on step 1 | Inspect preconditioning, pressure RHS, BCs, grid and immersed boundary. A first-step failure may have no previous measured CFL. |
| 2D run reports excessive outlet area or poor mass balance | Check the archived `input.dat`. For `n_dim=2`, both `bcz1` and `bcz2` should be symmetry (4). Neumann velocity (2) counts those faces as outlets. The pressure fields `pbcz1` and `pbcz2` normally remain Neumann (2). Regenerate corrected inputs in a fresh directory. |
| Finite solution through target, missing analysis products | Check report interval, output selection, field format, frame alignment, file integrity, rendering and encoding separately. See [dumps](dumps.md). |
| Abrupt log end, time limit, node loss, cancellation, memory kill or apparent stall | Match live state, stderr, allocation and individual step accounting. Distinguish infrastructure from numerical failure. Compare recent step durations and log growth with elapsed time. MaxRSS for a task is not the simultaneous memory use of all ranks. Missing queue entries or accounting alone leave status unresolved. |

### CFL and advection

Use the run's **measured history**. The estimate `dt * Umax / dx` depends on supplied scales. Check actual minimum spacing after grid resampling and allow for local acceleration, translation, rotation (angular speed × distance to pivot), deformation and transient peaks. A single high value is weak evidence. Compare runs through the same motion phase.

On local common the default advection scheme is CN2 and `set_tstep` defaults to `cfl_max=0.4`. This is usually a reasonable starting point for CN2. AB2 has less stability margin. Try `0.1` as a conservative AB2 starting point, especially for moving bodies. Neither estimate guarantees stability. Keep the requested scheme unless testing a deliberate comparison.

```python
c.input.time_step.advec_scheme = "ab2"
c.set_tstep(velocity=max_velocity, dx=dx_min, time_scale=time_scale, n_periods=2, nsteps_unit=100,
            dumps_per_period=20, cfl_max=0.1)
```

Recheck the actual dt, step count, output cadence and pressure tolerance. `set_tstep` recomputes them. Compare to a clean run with one change. Do not resume from a point already contaminated by growing velocity or pressure.

When adapting a Common example to GPU, check the advection scheme before reusing its timestep. In the Re 200 cylinder example with nominal spacing D/50, GPU AB2 at `dt=0.004` crossed CFL 1 on step 11 while maximum divergence stayed below 1e-6 through step 17. Halving only `dt` kept CFL below 0.28 for 50 steps. Check the actual history for each mesh and motion.

Compare a smaller timestep and a corrected peak speed estimate independently. Check for other warnings even at low CFL.

### Poisson and preconditioning

Confirm which equation printed the divergent residual. Compare initial and final residuals, `c.input.poisson.solver_type`, `itermax`, `resmax`, fallback use and actual divergence. For the common preconditioned BiCGSTAB solver inspect `c.input.misc.bicg_precond.vmap`. If using Jacobi, compare `c.input.misc.bicg_precond = "ilu"` with the same grid, dt, RHS, tolerances and iteration budget. Local common already defaults to ILU. Other builds can differ.

Use the [local production convention](run.md) of at least 2,000 for the iteration limit, retaining larger settings where appropriate. Compare ILU and Jacobi at the same iteration budget. If ILU is already active or both fail, inspect pressure boundary compatibility, net flux and RHS, extreme grid growth, disconnected fluid pockets, fresh cells and body placement. A larger iteration budget can help a decaying residual. Repeatedly raising the cap or loosening the tolerance can hide divergence.

- Compare the monitored `Max Divergence` against the [requested target](run.md#flow-and-time). A lower pressure tolerance can expose a stalled or unstable iteration. Check the resulting field and the requested measurement instead of treating the tolerance itself as evidence.
- For local common BiCGSTAB the warning prints **the configured iteration cap**. Read the actual iteration labels. Check the last residual after boundary updates against the tolerance, even if an earlier row at the same iteration passed.
- Separate primary failure, `Call SRJ for back-up solution`, recovery and final nonconvergence. Inspect pressure extrema even in unwarned neighbors. Check reference pressure and fluid pressure differences. An all-Neumann pressure problem permits a constant offset. A small global RHS sum alone cannot establish compatibility of each disconnected region.
- For a controlled solver comparison where supported, try `c.input.poisson.solver_type = "srj"` on a copy and retain the same tolerances. Check final divergence and loads too. Changing outlet pressure or loosening tolerance changes the test. If tightening the pressure solve reduces its residual but leaves high divergence, inspect the boundary choices. At a physically open downstream x2 face with Neumann velocity, compare a copy with `c.input.pbc.x2.pbcx2 = "dirichlet"` and `c.input.pbc.x2.pppx2 = 0.0`. Keep grid, dt and tolerance fixed. This prescribes outlet pressure. Check the resulting flow, end effects and sensitivity of the requested measurement.
- Establish whether pressure divergence preceded a Fortran error. If the job stopped before the first monitored step, repeat a short copy with `c.input.time_step.n_monitor = 1`, verifying the same dt. Preserve the traceback. “Already allocated” alone does not establish an out-of-memory kill.

For a stationary, grid-aligned obstruction, compare the internal boundary treatment at the same grid and dt. On the tested Common build `c.input.ib.form = "gcm"` with `c.input.ib.i_ssmp = True` changes the **pressure equation only**. Setting `form = "ssm"` and clearing `i_ssmp` selects SSM throughout. Verify the mask and [flow balance through openings](fields.md#measure-flow-through-an-opening). A case can finish with low divergence and still miss the total through narrow slots. Check the solver implementation before using these alternatives on other shapes or moving bodies.

**Check pressure precision in saved fields.** For local common, `BL` is the solid blanking mask and `GC` the ghost-cell flag. Verify their meanings on the selected build. On a [CGNS snapshot](dumps.md) inspect the original data type before upcasting or plotting.

```python
import numpy as np

p = np.asarray(mesh.cell_data["P"])
fluid = p[(mesh.cell_data["BL"] == 0) & (mesh.cell_data["GC"] == 0)]
assert len(fluid) and np.isfinite(fluid).all()
mid = np.median(fluid)
print(p.dtype, mid, abs(np.spacing(p.dtype.type(mid))), np.unique(fluid).size)
```

A reference subtraction after reading cannot restore lost precision. Check the actual stored field separately from the solver's force CSV. Retain suitable frames around the problem and compare with a clean control.

### Iblank and moving geometry

- Identify the last successful body transform, blanking stage, offending rank, cell or element, and motion phase. Compare marker bounds with the predicted motion. Sparse dumps can miss the maximum excursion. Check initial position, both extrema and intermediate rotations, including tips, deformation, and relative motion of multiple bodies.
- For a GridModel compute `lo = gm.center - gm.l0[:,0]*gm.refl[:,0]` and `hi = gm.center + gm.l0[:,1]*gm.refl[:,1]`. Compare each axis of the **entire swept body** against those bounds with room for neighboring cells. Respect intended symmetry planes and the special 2D extrusion. Inspect actual cell widths and aspect ratios near the surface. Extend the appropriate `gm.refl[axis, side]` before `apply_grid_model`, adjust domain or growth if needed, then recheck cell count, dt and partition.
- Look for long thin or degenerate triangles, uneven curve spacing, duplicate endpoints, gaps, self-intersections, inconsistent normals and an incorrect solid/open/closed choice. Prefer approximately isotropic elements with edge lengths comparable to local spacing. Check the first row of fluid and ghost cells where a solid meets a wall. An end cap coinciding with the wall can give a corner cell an ambiguous intercept. Inspect the intended contact and actual mask before trying another representation. Keep physical geometry changes explicit.
- For zero-based faces, inspect `v = xyz[faces]`, `edges = np.linalg.norm(v - np.roll(v, 1, axis=1), axis=2)` and `area = .5*np.linalg.norm(np.cross(v[:,1]-v[:,0], v[:,2]-v[:,0]), axis=1)`. Reject zero area. Map quality `4*np.sqrt(3)*area/(edges**2).sum(axis=1)` back to face IDs. Equilateral triangles score 1. A nearly collinear face can score near zero even with a longest/shortest edge ratio near 2. For a `search_vertex_dotNorm` neighbor count error inspect the number of faces incident on the indicated vertex. Keep an explicit memory allocation failure distinct from a bad surface.
- For `Normal intercept might not be correct`, `Intercept is too long` or a failed image point search, inspect the printed cell, surface intercept and image coordinates. Check [self-intersections](prepare.md#check-a-closed-2d-outline), gaps, active side and partition boundaries before changing blanking settings. A run can stall after one rank prints an abort.
- Test a static pose at the problematic phase and a moving case with wider refinement independently. Check for topology or discretization effects before attributing the failure to a particular corner.

**2D normals.** For `2D Body Element has normal in the z-direction` locate `Body:Element` and `triElemNormx,y,z`. Inspect the unnormalized triangle cross product. At initialization check that matching x,y points repeat at each z level. During motion check `ampangx`, `ampangy`, initial angular velocities and transforms. A 2D plate should pitch about z. Check the first normal warning, even if the run later fails in a different phase. A normal failure can precede the blanking stage.

Report evidence, confidence, unresolved alternatives, a minimal change and a verification criterion. Check the revised case past the original failure time with bounded CFL, converged solves and fresh outputs. A change of formulation such as GCM to SSM changes the numerical model. Treat it as a separate experiment.
