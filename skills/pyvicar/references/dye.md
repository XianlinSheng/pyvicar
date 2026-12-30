# Follow a passive dye front in Common

Choose the observation first. For a visible route use [paths from saved velocity](fields.md#follow-a-speck-through-the-flow). For concentration, dilution or rinse time, solve transport and check diffusion. An inert scalar can represent color carried by one fluid. It cannot predict a liquid surface, bubbles, settling, heating that drives the flow, or how a camera converts concentration to brightness.

## One step change at the inlet

Use the [2.x guard and Common import](../SKILL.md) and a [straight channel](channels.md). The tested case has no bodies, one passive dye, positive x flow, initially clear liquid and a sudden switch to unit concentration held at x1. Choose the physical kinematic viscosity `nu` and dye diffusivity `diffusivity` in the same units. Disclose any assumed effective diffusivity.

Common reads a **separate** `scalar_in.dat`. Check the installed solver against `read_scalar_in` in `UTIL_DIFFUSIVE_TRANSPORT.PAR.F90`. The example YAML provides a restart pack but no scalar input writer. The agent supplies this companion file. Do not set the initial concentration equal to the inlet for this test.

```python
from math import isfinite

assert all(isfinite(x) and x > 0 for x in (nu, diffusivity))
schmidt = nu / diffusivity
# Complete grid, flow, sampling and partition first. Use a fresh destination.
c.input.wall_time.i_scalar = True
c.write()
rows = ["count form upwind max min solver restart reaction plt fibrin substeps",
        "1 1 0.1 1.0 0.0 1 0 0 0 0 1", "Passive dye"]
for face in ("x1", "x2", "y1", "y2", "z1", "z2"):
    rows.extend([face, "1 1.0" if face == "x1" else "2 0.0"])
rows.extend(["Schmidt number", str(schmidt), "Initial", "0 0.0",
             "Inner boundary and user source", "1 0.0 0"])
with (c.path / "scalar_in.dat").open("x") as f:
    f.write("\n".join(rows) + "\n")
```

Keep the label lines. The solver consumes them in order. This setup has a fixed inlet, zero normal derivatives on the other faces and no internal surface. Revisit the inner boundary if adding an object. Check the solver’s explicit scalar stability limits as well as the flow CFL. The solver clips concentrations to the specified bounds, so values between zero and one alone cannot establish stability.

For rinsing, reverse the concentration values in the x1 and initial rows. A uniformly blue channel starts at one and receives clear liquid at zero. Confirm the actual [initial velocity profile](channels.md). Switching between supplies at constant flow differs from starting the pump and switching dye together.

## Continue an existing dye front

On a [Common restart](archive.md#restart-a-compatible-case), dye has its own switch. Stage matching `Restart/scalar/in/restart_scalar.<rank>.dat` files for **all ranks** and set `restart_scalar` (seventh value in the first numeric row above) to `1`. With `0` the flow can resume while the dye starts over. This is useful only for an intentional initialization. This build's scalar pack lacks a clock. Verify the original slot and provenance alongside the flow checkpoint. Compare inventory and a concentration profile across the join. To check an unclocked file directly, inspect `write_restart_scalar`. Here each rank writes a Fortran record per cell with x fastest, then the previous solid mask in the same order. Match the first block against the saved `T1` for a single dye.

## Start with tint in one pocket

For a single rectangular region initially full of old water surrounded by clear water, set the inlet to `1 0.0` and the initial row to `1 1.0` in the companion file above. On the tested Common build add a **one-line** `user_scalar_in.dat` in the case directory containing `xmin xmax ymin ymax zmin zmax` in solver coordinates. This selects cell centers inside those bounds. Cover the whole z thickness in 2D. Confirm initialization in `init_diff_trans_arrays` and the impermeable internal condition (`ADIABATIC`, 1 here). Check the initial inventory against the intended filled volume, masks and first saved concentrations.

A user asking “is five seconds enough?” may care most about a corner. First compare delivered volume with the filled volume. Report the remaining fraction in the whole pocket, the hard-to-reach subregion and any local concentrations still above the requested limit. A global inventory includes dye already in the bath. Quantify return through open boundaries and try a larger bath if contaminated water reenters. Check sensitivity to numerical spreading, especially at small diffusivity. [Passive trajectories](fields.md#follow-a-speck-through-the-flow) can test transport without diffusion.

## Check what reaches the mark

- Place [probes](run.md#instrument-the-case) at the requested section. Inspect `probe_out.*.dat` headers. Use the linked probe reader even for very small concentrations such as `4.9652054-103`. The sixth column here is dye. Check against `frame.to_pyvista().cell_data["T1"]` at matching steps and cells. Check initial and final values, direction, and whether fluid actually reaches the mark.
- In a clear channel, compare the volume-weighted mean of T1 with scalar inventory divided by volume in `Total_Scalar.dat` (columns 3 and 2 here). For a section mean use physical area weights. For color collected in the outflow weight by outward volume flux, `sum(c_i * u_i * A_i) / sum(u_i * A_i)`, using the outward normal velocity at each exiting cell. Count only positive outward velocity in that ratio and report backflow separately. With no outward flow the sample is undefined. Leave a gap and avoid interpolating a threshold through it. A centerline probe can respond much earlier. Integrate the actual throughput over time for water use. Check dye leaving against the change in inventory, allowing for diffusion through boundaries.
- For a switch from clear to blue, find sustained crossings of 0.1 and 0.9, bracket each in time, and state the rise time and observation window. If a threshold was not reached, say so. Compare grid and timestep refinements, actual mean velocity and a simple transport calculation before claiming a sharp front or a quantitative rinse time.
