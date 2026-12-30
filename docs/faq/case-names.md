# Case names for pyvicar 2.0

Use the same names in Python and in YAML `children`. For example,
`c.input.timeStep.ntStep = 100` becomes `c.input.time_step.n_steps = 100`.
The readable labels in solver inputs follow the new names. The numeric
values retain their original order. These changes apply to pyvicar fields.
Check the installed add-on for names owned by solver-specific extensions.

| Previous name | New name |
|---|---|
| `advecScheme` | `advec_scheme` |
| `ampVelX` | `amp_vel_x` |
| `ampVelY` | `amp_vel_y` |
| `ampVelZ` | `amp_vel_z` |
| `bodyDim` | `body_dim` |
| `bodyType` | `body_type` |
| `canonicalBody` | `canonical_body` |
| `condaDeactivate` | `conda_deactivate` |
| `cSmagFix` | `c_smag_fix` |
| `dampFactor` | `damp_factor` |
| `densityFluid` | `density_fluid` |
| `densitySolid` | `density_solid` |
| `edgePoints` | `edge_points` |
| `exitSafeTime` | `exit_safe_time` |
| `extOutflow` | `ext_outflow` |
| `flowType` | `flow_type` |
| `fluidPoint` | `fluid_point` |
| `fracStep` | `frac_step` |
| `freqVelX` | `freq_vel_x` |
| `freqVelY` | `freq_vel_y` |
| `freqVelZ` | `freq_vel_z` |
| `fullyDevelopedProfile` | `fully_developed_profile` |
| `iAcou` | `i_acou` |
| `iAcouRest` | `i_restart_acou` |
| `iib` | `i_ib` |
| `iBlank` | `iblank` |
| `iBody` | `i_body` |
| `iBodyFPM` | `i_body_fpm` |
| `iCC` | `i_cc` |
| `ICIn` | `ic_in` |
| `iDirectForcing` | `i_direct_forcing` |
| `iDragLift` | `i_draglift` |
| `iFlow` | `i_flow` |
| `iFPM` | `i_fpm` |
| `iFullQ` | `i_full_q` |
| `iMergeType` | `i_merge_type` |
| `iMisc` | `i_misc` |
| `iMomentumCC` | `i_momentum_cc` |
| `iPart` | `i_part` |
| `iReport` | `i_report` |
| `iRestart` | `i_restart` |
| `iRestartStat` | `i_restart_stat` |
| `iSafeTime` | `i_safe_time` |
| `iScalar` | `i_scalar` |
| `iSSMP` | `i_ssmp` |
| `iterCoarse` | `iter_coarse` |
| `iterFinest` | `iter_finest` |
| `iterInterInc` | `iter_inter_inc` |
| `itermaxPoisson` | `itermax` |
| `iterresPoisson` | `check_interval` |
| `itSolverType` | `solver_type` |
| `iUser` | `i_user` |
| `iVor` | `i_vor` |
| `markerFullQ` | `marker_full_q` |
| `membCoronaSize` | `memb_corona_size` |
| `membraneType` | `membrane_type` |
| `mMaxWallVelocity` | `m_max_wall_velocity` |
| `mMinWallVelocity` | `m_min_wall_velocity` |
| `motionCheck` | `motion_check` |
| `motionType` | `motion_type` |
| `nBody` | `n_body` |
| `nBodyMembrane` | `n_body_membrane` |
| `nBodySolid` | `n_body_solid` |
| `nCellCoarse` | `n_cell_coarse` |
| `nCheckBI` | `n_check_bi` |
| `nCheckIBlank` | `n_check_i_blank` |
| `nDim` | `n_dim` |
| `nDimFullQ` | `n_dim_full_q` |
| `nDump` | `n_dump` |
| `nDumpInit` | `n_dump_init` |
| `nEdgePoint` | `n_edge_point` |
| `nElem` | `n_elements` |
| `nInit` | `n_init` |
| `nMonitor` | `n_monitor` |
| `nomega` | `n_omega` |
| `nPoint` | `n_points` |
| `nProbe` | `n_probe` |
| `nProbeMarker` | `n_probe_marker` |
| `nRestart` | `n_restart` |
| `nStat` | `n_stat` |
| `ntasksPerNode` | `ntasks_per_node` |
| `ntStep` | `n_steps` |
| `omegaAdv` | `omega_adv` |
| `outputConvergence` | `output_convergence` |
| `phaseVelX` | `phase_vel_x` |
| `phaseVelY` | `phase_vel_y` |
| `phaseVelZ` | `phase_vel_z` |
| `probeLen` | `probe_len` |
| `redblack` | `red_black` |
| `resMaxPhi` | `res_max_phi` |
| `resmaxPoisson` | `resmax` |
| `restrForce` | `restr_force` |
| `stackSize` | `stack_size` |
| `stackStart` | `stack_start` |
| `systemWallTime` | `system_wall_time` |
| `timeStep` | `time_step` |
| `turbActive` | `turb_active` |
| `turbModel` | `turb_model` |
| `turbulentChannel` | `turbulent_channel` |
| `unstrucSurface` | `unstruc_surface` |
| `upwindWeight` | `upwind_weight` |
| `userWallVel` | `user_wall_vel` |
| `vxCentTrans` | `vx_cent_trans` |
| `vyCentTrans` | `vy_cent_trans` |
| `vzCentTrans` | `vz_cent_trans` |
| `wallTime` | `wall_time` |
| `wallType` | `wall_type` |
| `xcentConstR` | `xcent_const_r` |
| `xChangeGridLevelN` | `x_change_grid_level_n` |
| `xCycleType` | `x_cycle_type` |
| `xFilterWidthRatio` | `x_filter_width_ratio` |
| `xgridUnif` | `xgrid_unif` |
| `xTestFilter` | `x_test_filter` |
| `ycentConstR` | `ycent_const_r` |
| `yChangeGridLevelN` | `y_change_grid_level_n` |
| `yCycleType` | `y_cycle_type` |
| `yFilterWidthRatio` | `y_filter_width_ratio` |
| `ygridUnif` | `ygrid_unif` |
| `yTestFilter` | `y_test_filter` |
| `zcentConstR` | `zcent_const_r` |
| `zChangeGridLevelN` | `z_change_grid_level_n` |
| `zCycleType` | `z_cycle_type` |
| `zFilterWidthRatio` | `z_filter_width_ratio` |
| `zgridUnif` | `zgrid_unif` |
| `zTestFilter` | `z_test_filter` |

## Common and GPU example add-ons

The [IB2 examples](../../examples/05_addons/README.md#ib2-point-counts) use
the same count names in Python and in the labels of `ib2_in.dat`.

| Previous name | New name |
|---|---|
| `c.misc.ib2.nib2` | `c.misc.ib2.n_ib2` |
| `wing.nu`, `wing.nv` | `wing.n_u`, `wing.n_v` |
| `wing.fth_shape_npoint` | `wing.fth_shape_n_points` |
| `nuv` in `append_ib2_membrane` | `n_uv` |

In the GPU profile, `body.fsi.nu` still denotes Poisson's ratio.
