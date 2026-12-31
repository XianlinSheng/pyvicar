# pyvicar development plan for 2.0.0

These are proposed changes on `dev-major-post`. Check off work after testing it and
record the resulting user-visible changes in [DEVNOTE.md](DEVNOTE.md). Compare
compatibility against v1.0.2. Use snake_case throughout Python and YAML, including
solver-facing attributes, internal names, arguments and add-ons. Keep PascalCase
for classes. Preserve numeric order and file formats.
Human-readable solver labels follow Python names.

- [x] Migrate built-in case settings, scripts and examples and publish the
  [name changes](docs/faq/case-names.md).
- [x] Migrate Common and GPU example inputs, IB2 and GPU FSI to snake_case.
- [ ] Coordinate the solver-owned fields and helper names with the external add-on patch.
  Migrate IB2 writers and callers together using the [count names](docs/faq/case-names.md#common-and-gpu-example-add-ons),
  including the feather outline in the shared wing example.

## 1. Solver configuration

- [x] Keep `Case = pyvicar.import_case(prefix)` and `c = Case(path)`. Bind each
  returned class to one installation and isolate add-on imports.
- [x] Require `case/case.yaml` for solver imports. Expand relative references
  into Python dictionaries and lists before dispatch. Reject duplicate keys,
  cycles, unknown children and unauthorized builders.
- [x] Transform reusable definitions at import time and instantiate independent
  case fields, lazy job settings and repeated bodies in declaration order.
  Expose expanded overrides through `c.config` and `c.config_json`.
- [x] Restrict `input` to `modify_group` and `restart` to `modify_restart`.
  Extend flow and body with `add_packs`. Support `modify_vmap` and `new_vmap`.
  Use separate `misc` and `input.misc` extension points.
- [x] Compare numeric sphere inputs and jobs across old and new loaders and
  exercise IB2 in [temporary installations](examples/05_addons/README.md).
- [ ] Verify report and restart reads against existing solver output before release.
  Consider a separate schema version and a snapshot of all effective defaults.

| Setting | Common | GPU |
|---|---|---|
| IB2 motion code | 15 | 14 |
| Blanking option | `faster = 10` | `gpu = 4`, selected by default |
| Restart prefixes | flow, body, scalar, ib2 | flow, body, fsi, ib2 |
| Job defaults | Inherited | a100 partition, 4 tasks per node |
| SRJ initialization | Standard parameters | Standard plus Jacobi for AD |

- [x] Keep solver-specific algorithms and custom writers in Python. The
  Common and GPU examples use named components selected by `new_group`.
- [x] Remove the linker decorators, Python case loader and compatibility
  adapters. Define case behavior directly on the corresponding classes.
- [ ] Review the public extension API so solver components can avoid importing
  `_tree`, `_format` and `_utilities`.
- [ ] Gather utils, Common and GPU changes for the coordinated external patch.
  Install YAML profiles for both solvers before deploying pyvicar 2.0.

## 2. Refactor postprocessing, plotter_fs and tools.fp before 2.0.0

- [ ] Promote `pyvicar.tools.post` to `pyvicar.post`. Expose `compact_post`,
  `jobs`, `Color`, `Field` and `Texture` without the extra `dump` import level.
  Move `time` and `line_calculus` with it. Keep `c.post` for case outputs,
  `compact_post` for processing and `dumpjobs` for the project command.
  Preserve lazy imports so case generation works without the post extra.
- [ ] Move `plotter_fs` to `pyvicar.post.plotting`. Give camera and geometry
  factories a consistent callback signature and return contract. Replace paired
  arguments such as `target` and `target_f` with one argument accepting a value
  or a per-frame callable. Apply the same rule to position, normal, opacity,
  size and camera parameters. Document callback inputs and evaluation order.
  Test static and moving cameras, non-unit length scales and geometry overlays.
- [ ] Refactor `tools.fp` alongside plotting. Audit callers before choosing which
  functions belong in `tools.functional` and which can stay private to plotting.
  Replace `uniform_f` and `f_or_uniform_f` with one way to resolve values or
  callbacks. Distinguish running callbacks for side effects (`compose_f`) from
  passing results along a pipeline (`pipeline_f`). Review `send_pipe_f`,
  `recv_pipe_f` and `zip_f` for removal or documented behavior.
  Test empty pipelines, argument forwarding,
  return values and lazy evaluation.
- [ ] Review `preprocesses` → `preprocessing`, `renderings` → `rendering` and
  `resamplings` → `resampling`. Consider `CalcVorticity`, `IsoSurface`,
  `TimeAverage`, `VolumeToSurface` and `SaveCaseAnimation` for the abbreviated
  job names. Update the compact post example and sphere project together.

### Undefined names to resolve before 2.0.0

- [ ] Fix `Slice.frame_proc` in `tools/post/dump/jobs/extractions.py`. Pass
  `self.kwargs["clip"]` to `Args.none_to_default` before using the local
  `clip`. Test omitted, partial and fully specified clipping bounds.
- [ ] Resolve the uninitialized `v` in `tools/fp.py` during the pipeline
  review. If retaining `recv_pipe_f`, define how it receives the initial
  value and test delivery to the final callback with zero and multiple stages.
- [ ] Review `broadcast_ops` and `broadcast_arith_ops` in
  `tools/miscellaneous.py`. If retained, import `operator` and test fieldwise
  arithmetic on dataclasses. Otherwise remove both and document the removal.

## 3. Geometry and indexing

- [x] Unify `startIdx` and `startidx` as `start_idx` across datasets, surfaces
  and motion. Use `from_start_idx` and `to_start_idx` for conversions.
- [ ] Make conversion index arguments keyword-only. Reject legacy positional STL tolerances.
  Ensure `from_xyz_conn` leaves the caller's array unchanged and rejects the
  first index beyond the last vertex. Test zero- and one-based round trips.
- [x] Rename Python properties `nPoint`, `nElem`, `nFrame`, `nSeg` and `tFrame`
  to `n_points`, `n_elements`, `n_frames`, `n_segments` and `frame_times`.
  Apply the same rule to solver attributes such as `body.general.n_points`.
- [ ] Replace format-specific append helpers with `append_solid_from_file` and
  `append_membrane_from_file` for STL/OBJ and the corresponding
  `append_solid_2d_from_file` and `append_membrane_2d_from_file` for CSV/NPZ.
  Preserve offsets, return values and open-curve edge handling. Expand
  `create_cyl_2d` and `append_cyl_2d` to use `cylinder`. Check whether `cycled`
  and `closed` represent the same geometry before unifying them.

## 4. Review remaining public names before freezing the API

- [x] Apply snake_case and UpperCamelCase across the repository and add
  automated checks. See the [migration guide](docs/faq/python-names.md).

| Area | Proposed migration |
|---|---|
| Time and physics | `set_tstep` and `stat_tstep` → `set_time_step` and `stat_time_step`. Expand `tdt`, `ndmp` and `divu` to steps per period, dumps per period and divergence tolerance where those meanings apply. Use `estimate_wall_shear` and `estimate_y_plus` for estimates. Expose matching case getters for Reynolds number and CFL. |
| Partitioning | `set_partition_total` → `set_partition_by_nproc`, `throw_exceed` → `raise_on_exceed`. |
| Grid | Review `l0`, `doml`, `refl`, `grow`, `dim2` and `refine_kwargs` as `length_scale`, `domain`, `refinement`, `growth`, `is_2d` and `refinement_options`. Preserve broadcasting, directional inputs and defaults. |
| Collections | Consider separating `append_new(n)` into `append_new()` returning one item and `extend_new(n)` returning a list. Keep named `add_new` and `get_or_create`. Coordinate with add-on callers. |
| Tools | Move helpers out of `miscellaneous.py` by responsibility. Leave the evolving study and project management conventions alone. |

## 5. Packaging, execution and verification

- [ ] Align the declared Python minimum with pattern matching in the source
  (at least 3.10). Test the supported range, remove duplicate `trimesh`, declare
  `packaging` directly and give package metadata and `api_version()` one source.
- [ ] Use checked subprocess calls with argument lists and `cwd` for `mpirun`
  and `sbatch`. Test paths with spaces, output redirection and failure handling
  with stub executables. Audit mutable argument defaults and public exports.
- [ ] For each accepted change, migrate internal callers, examples and the FAQ.
  Add old-to-new usage to the development notes. Run unit tests, case generation
  with both solver add-ons, postprocessing examples and the sphere project
  `dumpjobs` workflow. Check a minimal install separately from post and MPI extras.
- [x] Bring both skills into `skills/`. Update the [pyvicar skill](skills/pyvicar/SKILL.md)
  for YAML profiles, multiple installations, snake_case, job writing and
  compact postprocessing. Exercise Common and GPU in an isolated 2.0 build.
- [ ] Recheck skill examples after any remaining 2.0 API changes, especially
  the planned postprocessing and plotting refactors.

## 6. Follow up on issues found while testing the pyvicar skill

Recheck on 2.0 before closing each item. IDs match the original 1.0.3 bug
register. Add regression tests for confirmed defects.

### Reproduced on 1.0.3

- [ ] B10. Make `show_grid` copy connectivity before rebasing. Previewing
  must leave surface indices and subsequent case output unchanged.
- [ ] B01. Include intervals crossing MPI partitions in `TimeAvg`. Match
  serial duration and means even with empty or single-frame ranks.
- [ ] B02. Keep out-of-range time windows empty in `slice_by_t` and
  preserve half-open bounds.
- [ ] B03. Preserve original vertex IDs in `point_spacing`. Compare Gaussian
  sampling widths with the source triangle adjacency.
- [ ] B04. Sum body forces in a separate accumulator. Support read-only arrays
  and preserve each source series.
- [ ] B05. Refresh drag/lift records without duplicating bodies on reread.
- [ ] B06. Reject the first out-of-range triangle index for both index bases.
- [ ] B07. Make `uniform_grid_dx` pass an integer node count, handle roundoff
  at exact ratios and define behavior for nonintegral lengths.
- [ ] B08. Recover the supplied pose at every periodic spline knot and wrap.
- [ ] B09. Prevent floating-point endpoint rounding from adding a uniform cell.

### Findings from code review requiring targeted tests

- [ ] B11. Honor the requested Butterworth filter order and compare with SciPy.
- [ ] B12. Include nonzero `phi_min` in `SweepDensity` bin centers.
- [ ] B13. Call the first compact reader's `global_begin` exactly once.
- [ ] B14. Read optional `Slice` clipping bounds before use and check both paths.

### Reproduced on the 2.0 development build

- [ ] B15. Handle short bands in `refine_grid`. A segment with fewer than
  three intervals can raise `IndexError` in the four-point slope calculation.
  Support short segments or reject them with an actionable error. Cover both
  outer bands, a narrow fine region and refinement that reaches the wall.

- [ ] B16. Make repeated writes replace each complete input file. Writing
  twice from one Case currently appends another section to `input.dat`,
  leaving the first solver settings in effect. Close and reopen the lazy
  streams for each complete write. The input, probe and body files can
  trigger `ResourceWarning` on collection. Test full and input-only rewrites,
  file closure and the other case writers.

### Examples and solver integration

- [ ] Investigate first-step pressure divergence on Common for the Re 200
  cylinder with `dx = d / 20`, default `doml`, `refl` and `grow`, and symmetric
  z faces. Reproduced on 2 and 16 ranks. At the same spacing the cylinder
  example's explicit x/y mesh parameters passed 50 steps on 2 ranks.
  Isolate domain extent, grid growth and pressure boundary effects.
- [ ] Match the sphere Reynolds plot label to its projected area πd²/4.
  Check the companion drag plot's reference area and averaging window.
- [ ] Follow up with Common on invalid field VTM piece names, zero exit
  status on explicit aborts and misleading membrane labels for solids.
- [ ] Investigate probe history loss and IB2 load differences after restart.
  Check saved pressure precision when a large offset masks fluctuations.
