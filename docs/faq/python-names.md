# Python names in 2.0

Use `snake_case` for modules, functions, arguments, variables, attributes and
enum members. Use `UpperCamelCase` for classes, including classes returned by
`import_case`. Capitalize acronyms like words in class names, as in `VtkList`
and `SrjParams`. Keep dimensional suffixes such as `2D` and `3D`.

Use `n_` for descriptive counts such as `n_points`, `n_frames` and
`n_omega`. Keep established grid and MPI notation such as `nx`, `npx` and
`nproc`. Name rates and limits by what they measure, as in
`dumps_per_period` and `max_nodes`.

External identifiers retain their required spelling. Examples include
NumPy's `.T`, MPI's `COMM_WORLD`, HDF5 dataset keys, solver filenames and
project study codes. The [case field table](case-names.md) covers input
settings. The following changes affect Python callers and add-on authors.

## Flow, time and partitioning

```python
c.set_re(200, velocity=1, length=1)
c.set_tstep(velocity=2, dx=0.05, time_scale=1, n_periods=10,
            dumps_per_period=50, max_restart_interval=100)
c.set_partition(ranks_per_node=4, cells_per_rank=100_000, max_nodes=2)
c.stat_tstep(cfl={"velocity": 2, "dx": 0.05}, tdt={"time_scale": 1})
c.stat_viscosity(re={"velocity": 1, "length": 1})
```

Replace `U` (or `vel` for `set_inlet`), `L`, `T` and `nT` with `velocity`, `length`, `time_scale` and
`n_periods`. The reference velocity used for Reynolds number and the maximum
speed used for CFL can differ. The simulated duration is `n_periods * time_scale`.

| Previous keyword | Current keyword | Meaning |
|---|---|---|
| `ndumps` | `dumps_per_period` | Number of field dumps in one `time_scale` |
| `nrestart_max` | `max_restart_interval` | Maximum steps between checkpoint writes |
| `nproc_node` | `ranks_per_node` | MPI ranks on each node, written to `job.ntasks_per_node` |
| `ncell_proc` | `cells_per_rank` | Target cell count per MPI rank |
| `nnode_max` | `max_nodes` | Upper limit on `job.nodes` |

The defaults and positional order are unchanged. The solver fields
`time_step.n_dump` and `time_step.n_restart` both store intervals in steps.

## Geometry, collections and helpers

| Previous | Current |
|---|---|
| `startIdx`, `startidx` | `start_idx` |
| `fromStartIdx`, `toStartIdx` | `from_start_idx`, `to_start_idx` |
| `nPoint`, `npoint`, `nElem` | `n_points`, `n_elements` |
| `nFrame`, `nSeg`, `tFrame`, `tFrame_np` | `n_frames`, `n_segments`, `frame_times`, `frame_times_np` |
| `MPIView.nframe` | `MpiView.n_frames` on the current rank |
| `Loop.nframes_tot` | `Loop.n_frames_total` across all ranks |
| `n2dpoint`, `n2dseg`, `nlayertri`, `nlayer` | `n_points_2d`, `n_segments_2d`, `n_triangles_per_layer`, `n_layers` |
| `uniform_N`, `startdx`, `enddx`, `gridN` | `uniform_n`, `start_dx`, `end_dx`, `grid_n` |
| `appendnew`, `resetnew` | `append_new`, `reset_new` |
| `valueType`, `vmapPresets` | `value_type`, `vmap_presets` |
| `nseries`, `seriesi`, `seriesi_col`, `seriesi_label` | `n_series`, `series_idx`, `series_idx_col`, `series_idx_label` |
| `jobname`, `objname`, `fullname`, `nameformat` | `job_name`, `obj_name`, `full_name`, `name_format` |
| `mpi.MPI()`, `ParallelMode.Sync`, `ParallelMode.Async` | `mpi.get_mpi()`, `ParallelMode.sync`, `ParallelMode.async_` |
| `VecComp.X`, `VecComp.Y`, `VecComp.Z`, `VecComp.MAG` | `VecComp.x`, `VecComp.y`, `VecComp.z`, `VecComp.mag` |

## Class imports

| Previous | Current |
|---|---|
| `struct`, `args`, `sample_option` | `Struct`, `Args`, `SampleOption` |
| `KV1Formatter`, `KV2Formatter` | `Kv1Formatter`, `Kv2Formatter` |
| `SRJ`, `SRJParams`, `FEA`, `LES` | `Srj`, `SrjParams`, `Fea`, `Les` |
| `OM2Body`, `OM2Bodies`, `OM2Edge` | `Om2Body`, `Om2Bodies`, `Om2Edge` |
| `MPIEnvError`, `MPIView` | `MpiEnvError`, `MpiView` |
| `CGNS`, `VTK`, `VTM`, `VTR` and related list and sample classes | `Cgns`, `Vtk`, `Vtm`, `Vtr`, e.g. `CgnsList`, `SampleVtm` |
| `TexturePBR`, `TFilterBA`, `FieldVectorVORFromVEL` | `TexturePbr`, `TFilterBa`, `FieldVectorVorFromVel` |
| Add-on `IB2`, `GpuIB2`, `FSI` | `Ib2`, `GpuIb2`, `Fsi` |
