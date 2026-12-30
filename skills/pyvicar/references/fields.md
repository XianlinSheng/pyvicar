# Measure flow in saved fields

Use the [API guard](../SKILL.md) and [read the actual field and marker times](dumps.md#find-real-snapshots) first.

## Measure a 2D wake

For a quantitative slice on a Cartesian Common grid, verify dimensions and cell order against `mesh.cell_centers().points` before reshaping. With cell counts nx, ny, nz and x fastest, use `vel = np.asarray(mesh.cell_data["VEL"], float).reshape(nz, ny, nx, 3)`. Pick a z layer or average agreeing layers. For arrays `u, v` of shape (ny, nx) and actual **cell centers** xc, yc, use `np.gradient(v, xc, axis=1) - np.gradient(u, yc, axis=0)` for positive counterclockwise rotation on x-right, y-up axes. Divide by the physical seconds per solver time unit to get s⁻¹.

Confirm the [blank and ghost flags](diagnosis.md) first. Exclude nonfluid cells and any derivative stencils that touch them. For centered differences, mask the flagged cells plus one neighbor on each side. Use actual node edges when plotting cell values with `pcolormesh`. For spatial means weight by physical area on a stretched grid. Keep a shared scale across frames and cases and identify clipped values.

For arrows or reverse flow, use the signed velocity projected on the reference direction. Interpolate vector components on valid cells before computing direction. Check near-zero speeds and stability over neighboring times. On a page with y increasing downwards, invert the vertical component. Equal-length arrows encode direction only.

For a quiet spot large enough to fit an object, test the **whole footprint** at each candidate center in every frame. Require all cells touched by it to be fluid and below the chosen speed threshold. Count the fraction of times each center qualifies. Narrow slivers and alternating currents can look quiet in a mean vector plot. Check the number of cells across the footprint, sensitivity to the threshold and duration, and whether isolated patches persist.

## Measure flow through an opening

A side view explains the geometry. Measure volume flux on a **cross-section normal to the passage**. Use signed normal velocity, integrate over the actual fluid aperture with physical area weights, and check nearby sections. A small whole-channel imbalance can overwhelm a small opening's flow. Measure directly instead of subtracting two large totals. Inspect the blank and ghost masks and partial cells along the rim. For a 2D slot see [unit and width scaling](channels.md).

For a pump, distinguish local stirring from net throughflow. A sealed tank can circulate fluid, with return flow elsewhere. An open passage between equal-pressure reservoirs tests pumping at zero imposed pressure difference. Check two unobstructed sections on opposite sides, with a common positive direction. Report their disagreement even if the solver reports low divergence. Compare tangential and axial speeds in the same volume when the question is how the liquid moves.

Report how much aperture area is omitted by masking or uncertain along the rim. For example, if only 85% is sampled, integrate that part and bound or mark the missing 15% separately. Define the denominator before reporting a percentage. The full inlet depends on arbitrary box size. Flux divided by inlet speed times aperture area measures speedup through that opening. A fraction of captured flow needs a defined upstream region and accounting for flow crossing its sides. Check backflow and explain whether the result is net or one-way.

### A low-storage cross-section trace

On the tested Common build, set **one** of `c.input.fea.iflux`, `jflux` or `kflux` to a one-based cell index before writing. Use i for a whole x-normal plane, j for y, or k for z in 3D. For example, on a 3D grid with at least 76 z cells, `c.input.fea.kflux = 76` selects the plane at `(z[75] + z[76]) / 2` using the written z nodes. Leave the other two zero. `flux_out.dat` reports solver time and signed flow at the `n_monitor` cadence. All zeros in these settings produce zero readings. Multiple enabled planes add into one number.

Check `calculate_flux` in `UTIL_GENERAL` on the selected solver. Here it sums cell velocity times area, with no blanking check. Use a section clear of all bodies throughout the run. With reference length and speed set to one, convert 3D flow by multiplying by U × L². In 2D the solver integrates the first layer across the in-plane width. Multiply by U × L and then the physical span for volume per second. Compare several readings with direct integration at the same plane in saved fields. To measure flow through only part of a section, use the field instead.

### Check a narrow slot against face velocities

If sums through narrow passages disagree with the imposed flow, check the **face** velocities used by the solver before interpreting the difference as leakage. Common’s `flux_out.dat` is a cell-based check. Compare both sides of a face. Check the entrance and exit as well as the middle. For a stationary solid, sum signed normal flux on its fluid side by boundary segment. Check whether the net outward flux across **all** fluid boundaries matches the volume integral of the discrete divergence. A numerical flux through an impermeable wall can explain an apparent imbalance even when the interior sections agree.

One verified special case is the Common non-Van-Kan projection (`frac_step = 0`) on a uniform grid without cut cells. Take four consecutive ordinary fluid cells in y at fixed x,z, with solver pressures `p0, p1, p2, p3` in increasing y. The reconstructed velocity between the middle two is `(v1 + v2)/2 + dt*(p3 - 3*p2 + 3*p1 - p0)/(4*dy)`. This undoes the cell pressure correction before applying the face correction. Use matching solver units, full-precision arithmetic and adequately resolved pressure. Verify `CORE_FRAC_STEP_ROUTINES` and compare with actual face velocities from matching checkpoints. Other schemes, stretched grids, walls and ghost stencils need their own derivation.

For a checkpoint comparison, inspect `read_restart_flow` in Common’s `UTIL_ADMIN`. Here center records have halos, `face_*` arrays omit them and x varies fastest. Verify record markers, precision, step and partition. Match each rank’s interior to the corresponding saved field before assembling faces.

## Show routes around an object

For a wind-tunnel view of one instant, trace streamlines from upstream seeds in the full velocity field. Color by the route actually taken. For trilinear interpolation reject any cell-center stencil with a blank or ghost corner. Check surface clearance and compare segment tangents with the local velocity. If advancing by x, stop before streamwise velocity vanishes or reverses. Show the 3D surface from an angle that separates the routes and label decorative texture, camera movement or direction cues. An animated pulse on a frozen streamline need not travel at fluid speed.

## Follow a speck through the flow

A streamline uses a single field. For the path of a passive tracer, integrate the saved velocity over **time**. Check successive field and marker times, interpolate on physical cell centers and between bracketing frames, and reject stencils touching blank or ghost cells in either frame. Track clearance from moving solids. Stop and flag a path that leaves valid data. Do not carry it through a missing interval. A 2D slice of a 3D field generally loses out-of-plane motion.

To ask whether a visible structure carries the **same fluid**, define its outline at each time. Seed by volume inside the initial outline, follow parcels forward and distinguish staying inside from leaving and returning. Sample the final region backward to ask where its contents came from. These percentages have different denominators. Compare a moving, fixed-shape outline with a threshold that grows or shrinks. A changing contour can sweep over a parcel. Check sensitivity to interpolation, sampling, threshold and any apparent volume imbalance.

For a **continuous drip** at a fixed point, release new tracers throughout the run. At each display time connect them in release order to form a streakline. Split the curve where any released tracer was lost. Check release spacing as well as integration step. Show the delayed arrival before the trail reaches the object. For dye intensity or dilution, see [scalar transport](dye.md).

To **design a starting pattern**, integrate target points backward through the recorded velocities to release time, with signed negative time steps and the clock running backward. Exclude seeds with missing history or poor clearance and try another size or position. Round to usable coordinates, then replay **forward** including any coasting time. Test placement error, practical minimum separation and sensitivity to field spacing. A printed guide needs orientation marks and a measured scale bar. This estimates where passive specks go. It cannot reverse diffusion or predict how pigment transfers to paper.

Halve the integration step and compare positions. Test sensitivity to snapshot spacing separately. Validate on uniform flow if implementing an integrator. Label the interpolated paths and show actual time and playback speed. Buoyant, settling or colliding objects need more than passive advection.
