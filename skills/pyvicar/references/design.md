# From a scene to a testable flow question

## Decide what would satisfy the user

- **“I want to see flow past …”** Choose a recognizable outline, orientation, fluid and view that reveal a specific effect. A fixed rigid object in a stream is often a useful start. Use a 2D section when spanwise flow is secondary. Keep 3D for a finite rim, wingtip, oblique wake or flow around the sides. Choose a view of the requested feature and plan the outputs needed to render it.
- **“Simulate what happens here.”** Inspect the evidence first. For [video](video.md), check camera motion and the clock. Identify the moving object, fluid, camera and time interval. Separate observed motion that drives the model from behavior the solver should predict. Replaying an observed path can show its wake. It cannot explain why the object followed that path.
- **“Would this change help?”** Define a measurable comparison in the region the user cares about. Include the current state or an unobstructed control. If there are observations, reserve an [independent measurement](post.md#compare-to-a-measurement) for checking the model. Hold the other inputs and observation windows fixed. Expose a tradeoff that could reverse the answer, such as reduced mean speed but stronger fluctuations.

Start with the **one or two uncertainties** that most change the answer. Use everyday observations, a photo or a label on the bottle. For example, ask whether a line on the glass should show what a speck at that point does or how much water passes the line altogether. A long setup questionnaire can stall a good first test. Use what the user supplies, derive what you can and choose reasonable display settings yourself. If they don’t know a key value, bracket it or give a labeled illustration.

## Check the mechanism before building

Inspect the [selected profile and live fields](../SKILL.md) and relevant solver behavior. A name in a map, a restart pack or a Python helper alone does not establish end-to-end support. If the requested mechanism is missing, identify a narrower question the available data or physics can answer. Say which conclusion remains open. Avoid producing an unrelated input deck merely to use pyvicar.

Check that the measurement answers the question. Fluid can speed up in a small patch behind a moving body while the body exerts a net force upstream. For a local effect use a probe or an area average. For total push use the [body force](post.md#process-forces) with the correct sign. For pumping measure [signed volume flow](fields.md#measure-flow-through-an-opening).

Agree on what counts as success in practical terms. If every opening must work at once, score all of them **together** at each sampled time. If a recess must rinse clean, check the stubborn corners as well as the overall average. Report how often and where the target was missed.

When time is limited, start with the current design and one alternative that isolates the proposed effect. Measure pilot time and output size before promising a sweep. Spend the remaining budget on the check most likely to change the decision. Test the ranking and any pass threshold separately. Two grids can agree that a change helps and disagree on whether it helps enough. If the ranking flips or the difference is below the observed uncertainty, report that the evidence does not separate the options.

For instance, in a fog-filled passage a prescribed draft can test travel time under that draft. It cannot determine how a fan changes the draft or how much fog remains visible. For a mesh windbreak, setting downstream speed to half the inlet assumes the result. Compare explicitly resolved slats with solid and clear controls, or obtain a pressure-loss curve and a verified resistance model. Open area and transmitted flow are different quantities. Common’s `wall_type = "slip_porous"` exposes wall velocity settings, not a calibrated pressure-drop law.

## Translate decisions into a case

Keep measured values, choices and derived quantities distinct. Use one set of scales in the geometry, solver input and display. Follow only the rows relevant to the request.

| Work the agent owns | Where pyvicar enters |
| --- | --- |
| Establish fluid, reference length L, relative speed U and kinematic viscosity ν. Compute Re = UL/ν with consistent units. If the scale is unknown, choose a labeled illustrative regime and explain what it makes affordable or visible. | [Set viscosity](run.md) with `c.set_re(re, velocity=U, length=L)` in **solver units**. For nondimensional inputs with L = U = 1 pass the intended Re. Keep a conversion for lengths, time and output quantities. |
| Decide which features change the flow. Generate or clean the curve or triangulation, transform units and axes, choose solid versus thin surface. Check thickness, gaps and edge sizes against achievable resolution. | [Create the grid and append geometry](cases.md). Use NumPy or mesh tools for custom shapes. Verify the actual serialized surface. |
| Select the frame, walls, open boundaries, initial flow and sufficient wake room. A moving object in still fluid and a fixed one in a stream may require different wall velocities and output coordinates. | Inspect `c.input.bc`, `c.input.pbc` and `c.input.domain`. [Set the inlet](run.md) before overriding initial conditions. |
| Fit or design an attainable path, initial pose and pivot. Bound translational and rotational tip speeds. Check clearance through the whole sweep. | Distinguish [flow-driven rotation](cases.md#let-the-flow-turn-a-pinned-body), [sliding on a rail](cases.md#release-a-sliding-body), [forced rigid motion](cases.md#set-forced-rigid-motion) and a supported [IB2 wing](wing.md). Inspect actual marker poses before interpreting loads. |
| Protect the body, wake, gaps and measurement locations with sufficient resolution. Choose a run length covering startup, travel to the target and the observation interval. Budget memory, snapshots and runtime. | Check actual node spacings, [set timestep, outputs and partition](run.md), place probes and write. Use a short pilot to check logs, markers and output cadence before scaling up. |
| Decide what would support or contradict the claim. Define units, view, sampling, reference area and comparison time before launch. | Use [reports](post.md), probes and [saved fields](dumps.md). For concentrations check [dye transport](dye.md). Supply the analysis and rendering needed for the question. Check [solver health](diagnosis.md) first. |

For example, a tabletop wake display can use a 5 mm post in a 30 mm/s current. With an assumed ν of 1 mm²/s that gives Re 150. Setting both scales to one in the case makes each unit of solver time 1/6 s. A 40 mm sensor offset from the rear face becomes eight widths **from that face**. This slow, small model makes the motion easy to observe. Use the user's actual scale for a prediction.

When a simple calculation can test the setup, do it first. A pressure-driven gap with a moving wall has a reference velocity profile. Compare the [Common channel](channels.md) with it before interpreting a more complicated shape.

For a quantitative claim, check sensitivity to the choices that could change it, including grid, timestep, domain, inflow or assumed material properties. For a design recommendation, compare attainable settings and test the tolerance around the proposed one. If the user reports that a particular outlet flows fastest, check that the baseline reproduces even that ordering. When it fails, offer a reversible test and tell them which observation would change your recommendation. If the real regime is beyond the budget, explain what a simplified example loses. Do not silently lower Re, flatten a 3D flow or extrapolate from startup.

## Hand back something usable

Lead with what the user can see or decide. Provide the actual artifact, the assumptions that matter and the simplest way to change the design. For a generated case include an editable generator, a checked input folder and the commands to obtain the requested output. Label previews, estimated trajectories and simulated fields separately. State which steps ran and which results still require data or computation.
