# Channel and jet boundaries

Use the [API guard](../SKILL.md), a [grid](cases.md) of the indicated dimension and the [flow and time conventions](run.md#flow-and-time).

## Feed a 2D slot

On the tested Common build, a left inlet can drive a parabolic jet through a subinterval of the face. Verify `BC_TYPE_USER_SPECIFIED` on **x1** in `CORE_SET_BC`. The two transverse entries here specify y **limits** in solver coordinates. Transverse velocity is zero. Changing the limits moves the slot without turning the jet. The 3D branch uses a circular profile and a different time dependence. Zero frequency there gives no flow.

```python
inlet = c.input.bc.x1
inlet.bcx1 = "user"
inlet.ux1 = mean_speed
inlet.vx1, inlet.wx1 = y_low, y_high  # 0 <= y_low < y_high <= yout
inlet.frequx1 = 0.0
```

For this steady slot expect zero inflow outside, peak speed `1.5 * mean_speed` and 2D flow `mean_speed * (y_high - y_low)`. Set initial conditions separately. Check the [cross-section trace](fields.md#a-low-storage-cross-section-trace) against a discrete integral on the actual grid. If an obstruction raises the pressure needed to maintain flow, try a reduced throughput too. The imposed jet alone cannot predict the fan operating point.

When comparing the effort of driving a steady flow, use a common pressure reference. Account for kinetic energy flux as well as pressure work. In SI units the incoming mechanical power through a one-way inlet is the integral of `(p + 0.5*rho*speed**2) * inward_speed` over its area, ignoring height changes. Compare like sections and include downstream terms for a loss estimate. A percentage change in static gauge pressure near zero can badly misstate the effort. The resulting fluid power alone cannot predict handle force or motor power.

## Send one round puff through x1

In the same Common source, **3D** `"user"` on x1 uses a disk of radius 0.5 centered at `(yout/2, zout/2)`. Scale the opening diameter to one. The slot limits no longer set the opening. At radius r inside the disk the speed is `ux1 * (1 - 4*r**2) * (1 - cos(2π * frequx1 * t))`, with zero transverse flow and zero speed outside. For a positive frequency, budget for peak center speed `2 * ux1`. The section mean at peak is `ux1`.

Start at rest. For exactly one puff set `frequx1 = 1 / period` and end at a checkpoint after one full period. For the drift phase [resume](archive.md#restart-a-compatible-case) in a separate case, preserving state and clock with the intentional change `ux1 = 0.0`. Otherwise another pulse begins. Check full-section flow during the puff, and motion **after** shutoff. A small residual cell-centered flux near the inlet can differ from the imposed boundary flow. To verify a vortex ring, look for a closed [Q surface](dumps.md) away from walls and opposite signs of [vorticity](fields.md#measure-a-2d-wake) on a cut through its axis. Test neighboring thresholds and track its travel.

## A steady shaped or angled jet in 3D

For a **fixed opening on x1** with one direction and a spatial magnitude, the tested Common build accepts a table. Verify numeric code 9 (`BC_TYPE_USER_PROFILE`), `INIT_profile2D` and `Calc_Profile2D` in `UTIL_USER`, and the x1 multiplier in `CORE_SET_BC`. This option is absent from the add-on's name map. Use the ordinary [flow setup](run.md), then override the inlet before writing.

```python
import numpy as np

# y and z are increasing 1D sample coordinates in solver units.
assert len(y) >= 2 and len(z) >= 2
Y, Z = np.meshgrid(y, z, indexing="xy")
assert magnitude.shape == Y.shape and np.isfinite(magnitude).all()
assert np.all(np.diff(y) > 0) and np.all(np.diff(z) > 0)
c.input.bc.x1.bcx1 = 9
c.input.bc.x1.ux1 = 0.5
c.write()
with (c.path / "profile2D.dat").open("x") as f:  # fresh case directory
    print(1, 0.4, 0, file=f)
    print(len(y), len(z), file=f)
    for table in (Y, Z, magnitude):
        np.savetxt(f, table, fmt="%.12g")
```

The first line gives direction components, with no normalization. The solver multiplies them by `2 * ux1` and the bilinearly interpolated magnitude at face centers. Outside the table the magnitude is zero. Here `(u,v,w) = magnitude * (1,0.4,0)`, so changing 0.4 keeps **normal throughput** fixed while changing total speed. To fix speed instead, normalize the direction and account for the new inflow. A purely tangential setting supplies no incoming volume. This boundary cannot rotate a submerged nozzle at a fixed interior point. Check the integrated profile, matching checkpoint boundary values and the downstream deflection. Represent separate openings with nonzero islands in one table. They share one direction. Looking upstream from +x with +z up, positive y is to the viewer’s right. Include the companion file in any handoff.

## Pressure-driven flow and moving walls

For a pressure-driven channel, first decide whether the known quantity is throughput or a pressure difference. Prescribing the same flow in two designs cannot tell you how much faster one will fill a container at fixed pressure. A pump at a fixed dial setting may deliver neither a fixed pressure nor a fixed flow. Check whether equal reservoir levels are maintained as liquid moves.

For an illustrative straight 2D channel in Common, take x along the belt, y across the gap and the lower wall moving at reference speed U. With constant density `rho`, pressure rise `dp = p_right - p_left` in Pa and nondimensional coordinates and velocities, this setup lets the flow respond to both drives.

```python
bc, pbc = c.input.bc, c.input.pbc
bc.y1.bcy1, bc.y1.uy1 = "dirichlet", 1.0
bc.y2.bcy2, bc.y2.uy2 = "dirichlet", 0.0
bc.x1.bcx1, bc.x2.bcx2 = "neumann", "neumann"
pbc.x1.pbcx1, pbc.x1.pppx1 = "dirichlet", 0.0
pbc.x2.pbcx2, pbc.x2.pppx2 = "dirichlet", dp / (rho * U**2)
c.input.domain.uinit = 0.0
```

Check the signed pressure gradient at two interior probes and the velocity profile at actual cell centers. Estimate flux by integrating normal velocity times face area. For a planar slot, sum axial speeds times transverse cell widths in SI units and multiply by the physical slot width once. Compare several sections, including one well away from the ends. A cell-centered estimate need not equal the solver’s conservative face flux. Compare with a developed-flow solution when applicable. Check time evolution and refine spacing and timestep separately before trusting a reversal position. This example treats the taps as the ends of a straight test section.

For already flowing liquid between two **stationary** walls, set both wall speeds to zero. On the tested Common build, `c.input.domain.fully_developed_profile = 1` initializes the 2D parabola in x, with centerline speed `1.5 * c.input.domain.uinit.value`. Set `uinit` to the desired mean in solver units and apply a matching pressure gradient. Verify the `FDprof` branch of `UTIL_ADMIN` and the initial profile. The example symbolic map lists only uniform. A short domain or a large timestep can distort even an initially developed flow. Measure actual throughput.

For a sinusoidal tangential drive on this lower wall, the tested Common build accepts `bc.y1.bcy1 = 3`, `bc.y1.uy1 = amplitude` and `bc.y1.frequy1 = frequency`, with the other components zero. This specifies **velocity** as `amplitude * sin(2π * frequency * time)` in solver units. Use cycles per solver time unit. Code 3 is absent from the example’s symbolic map. Verify `BC_TYPE_PULSATILE_INFLOW` in the selected solver, the actual face in `CORE_SET_BC`, the written row and a near-wall probe before using it. This drives a fixed boundary. Test a longer channel at the same resolution. Even with equal end pressures, a nearly repeating flow and low divergence, the ends can change the interior amplitude and phase. For reversal timing, compare the signed [section flow](fields.md#a-low-storage-cross-section-trace) with the drive over later whole periods. Fluid right by the wall can reverse much earlier.
