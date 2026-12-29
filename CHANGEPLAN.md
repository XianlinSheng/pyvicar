# pyvicar development plan for 2.0.0

These are proposed changes on `dev-major-post`. Check off work after testing it and
record the resulting user-visible changes in [DEVNOTE.md](DEVNOTE.md). Compare
compatibility against v1.0.2. Use snake_case throughout Python and YAML, including
solver-facing attributes, internal names, arguments and add-ons. Keep PascalCase
for classes. Preserve exact solver file keys and formats at the serialization boundary.

- [ ] Migrate the case tree, scripts, tests, docs and add-ons together. Use the same
  child names in Python and YAML. For example, `c.input.timeStep.ntStep` could
  become `c.input.time_step.n_steps` while its writer still emits `ntSteps`.
  Check dynamically constructed names and collisions. Publish a migration table
  and check for remaining lower camel case without retaining old Python aliases.

## 1. Decide how solvers extend pyvicar

**Design investigation before 2.0.0.** Revisit the deferred linker redesign before
publishing a new linker API. Keep `Case = pyvicar.import_case(prefix)` and
`c = Case(path)`. The installed solver should supply its capabilities and defaults.
Individual case scripts should not need a new configuration file.

- [ ] **Fix installation isolation independently of the design choice.** Today a
  second import can reuse the first installation's cached `pyvicar_addons` module
  and overwrite its `Case.runpath` and `Case.installs`. Bind each class to one
  resolved installation. Test Common → GPU and GPU → Common in the same process,
  repeat an import, and verify the first case still writes the correct job.
  If isolation is incomplete, reject the second installation before changing state.
- [ ] **Implement the YAML selection convention.** The root file supplies the
  config of an implicit `modify_group`. Each selection has `type` and `config`.
  Accept an inline mapping or a YAML file containing just that mapping. Resolve
  nested references relative to their containing file and reject cycles.
  Builders interpret their own arguments and request child builders as needed.
  Keep the schema version separate from the supported pyvicar version range.
- [ ] **Enforce restrictions at each child.** Use a dictionary for `children`.
  A `modify_group` requires a default definition and can target only declared
  children. Reject unknown names and unauthorized builders. For example, `input`
  accepts only `modify_group`, and `restart` only `modify_restart`. Reserve an
  explicit `misc` position for extensions such as `c.misc.append_ib2_membrane`.
  Keep `c.input.misc` for solver-specific input settings. For `modify_field`,
  inherit omitted values, extend or override via `modify_vmap`, or replace via
  `new_vmap`. Reject using both together.
- [ ] **Restart packs.** Accept a list of pack names in `modify_packs`. Decide
  whether to extend the built-in `[flow, body]` or specify the entire ordered
  list. Test both solver profiles, invalid names, duplicates and name conflicts
  with existing restart methods. Preserve the two time slots per pack.
- [ ] **Compare construction designs.** Start with constructors accepting a
  builder-supplied `modify` argument. Compare passing a validated child builder
  with binding modifications to reusable default factories before instantiation.
  Check typo detection, per-child permissions, lazy job fields, repeated body
  creation, independent case state and identical serialized output. Keep writer
  order independent of the order in which YAML overrides are listed.
- [ ] **Define how settings combine.** Apply built-in defaults, solver overrides,
  then explicit case settings. Specify where maps extend defaults and ordered
  lists replace them. Validate keys, types, enum codes, required components and
  version bounds before constructing the case. Report the file and offending key.
  Make the effective configuration inspectable through `c.config` and
  `c.config_json`, including stable identifiers for extension components.

Use these differences as acceptance cases for the prototype.

| Setting | Common | GPU |
|---|---|---|
| IB2 motion code | 15 | 14 |
| Blanking option | `faster = 10` | `gpu = 4`, selected by default |
| Restart prefixes | flow, body, scalar, ib2 | flow, body, fsi, ib2 |
| Job defaults | Inherited | a100 partition, 4 tasks per node |
| SRJ initialization | Standard parameters | Standard plus Jacobi for AD |

- [ ] **Separate data from behavior.** Express enum maps, defaults, report and
  restart lists, filenames and enabled components as data. Prototype named
  components for custom body types, IB2 input and `append_ib2_membrane`, and
  GPU's extra `SRJ_params_in_AD.dat`. Keep algorithms and custom readers and
  writers in Python. Resolve names through a registry with explicit initialization,
  read and write order. Avoid Python expressions in the configuration.
- [ ] **Choose the extension interface.** Compare a shared case factory plus
  registered components with today's decorators and per-solver `Case` classes.
  Measure how much solver-specific Python is still required. Expose the minimum
  supported interface through `pyvicar.addons` so extensions can stop importing
  `_tree`, `_format`, `_utilities` and deeply nested linkers. If linkers remain,
  distinguish `CaseLinker`, `InputLinker`, `CanonicalBodyLinker` and `BodyLinker`
  and flatten single-file `linker/basics.py` packages while preserving exports.
- [ ] **Decide whether to adopt the prototype for 2.0.0.** Generate equivalent
  Common and GPU cases through both paths and compare input files, jobs, reports,
  restarts and IB2 behavior. Test missing and malformed configurations and the
  standalone `pyvicar.case.Case`. Keep existing installations usable during the
  transition. Gather required utils, Common and GPU changes for the coordinated
  follow-up patch. Remove compatibility imports only after checking those consumers.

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
  `recv_pipe_f` and `zip_f` for removal or documented behavior. The receiver
  currently reads `v` before assignment. Test empty pipelines, argument forwarding,
  return values and lazy evaluation.
- [ ] Review `preprocesses` → `preprocessing`, `renderings` → `rendering` and
  `resamplings` → `resampling`. Consider `CalcVorticity`, `IsoSurface`,
  `TimeAverage`, `VolumeToSurface` and `SaveCaseAnimation` for the abbreviated
  job names. Update the compact post example and sphere project together.

## 3. Geometry and indexing

- [ ] Unify `startIdx` and `startidx` as `start_idx`, with keyword-only
  `from_start_idx` and `to_start_idx` for conversions. Apply consistently to
  datasets, surfaces and motion. Reject legacy positional STL tolerances.
  Ensure `from_xyz_conn` leaves the caller's array unchanged and rejects the
  first index beyond the last vertex. Test zero- and one-based round trips.
- [ ] Rename Python properties `nPoint`, `nElem`, `nFrame`, `nSeg` and `tFrame`
  to `n_points`, `n_elements`, `n_frames`, `n_segments` and `frame_times`.
  Apply the same rule to solver attributes such as `body.general.n_points`.
- [ ] Replace format-specific append helpers with `append_solid_from_file` and
  `append_membrane_from_file` for STL/OBJ and the corresponding
  `append_solid_2d_from_file` and `append_membrane_2d_from_file` for CSV/NPZ.
  Preserve offsets, return values and open-curve edge handling. Expand
  `create_cyl_2d` and `append_cyl_2d` to use `cylinder`. Check whether `cycled`
  and `closed` represent the same geometry before unifying them.

## 4. Review remaining public names before freezing the API

| Area | Proposed migration |
|---|---|
| Time and physics | `set_tstep` and `stat_tstep` → `set_time_step` and `stat_time_step`. Expand `tdt`, `ndmp` and `divu` to steps per period, dumps per period and divergence tolerance where those meanings apply. Use `estimate_wall_shear` and `estimate_y_plus` for estimates. Expose matching case getters for Reynolds number and CFL. |
| Partitioning | `set_partition_total` → `set_partition_by_nproc`, `throw_exceed` → `raise_on_exceed`. |
| Grid | Review `l0`, `doml`, `refl`, `grow`, `dim2`, `refine_kwargs` and `uniform_N` as `length_scale`, `domain`, `refinement`, `growth`, `is_2d`, `refinement_options` and `uniform_n`. Preserve broadcasting, directional inputs and defaults. |
| Collections | Replace `appendnew()` with `append_new()` returning one item and `appendnew(n)` with `extend_new(n)` returning a list. Use `reset_new(n)` for replacement. Keep named `add_new` and `get_or_create`. Coordinate with add-on callers. |
| Tools | Move helpers out of `miscellaneous.py` by responsibility. Review `struct` → `Struct` and `args` → `Args`. Leave the evolving study and project management conventions alone. |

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
