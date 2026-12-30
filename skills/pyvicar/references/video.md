# Use a clip to set up a simulation

Decide what to match. For an observed body, a feasible goal is often “drive the body with the measured motion and predict the nearby flow.” Establish whether the user instead wants the motion explained, a flow measurement from particles, or a visual resemblance. Use the [design guide](design.md) to choose a meaningful model. If a referenced clip is absent, ask for it or a few timed frames. Do not invent observations.

## Extract evidence

1. Inspect frames across the clip. Identify the moving object, fixed references, camera cuts, occlusions, scale and flow clues. Check orientation and presentation times. For example, use `ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time -of csv=p=0 clip.mp4`. Check for nonuniform intervals, skipped frames, edits or slow motion. Playback may differ from acquisition time.
2. Register frames against fixed landmarks on the apparatus. Subtract camera translation before measuring displacement. For zoom, roll or perspective use a suitable calibration or limit the claim to what is visible. Convert distances using a reference in the same plane. With image y down, also reverse vertical velocities and correct angle signs. See [sketch calibration](prepare.md).
3. Track enough points to distinguish drift, rotation and actual shape change. A circle center alone cannot reveal spin. Fit a rigid transform to at least two distinct visible features for planar rotation, unwrap the angle, and check a candidate pivot across frames. Verify residuals, tracked distances and overlays at extrema and intermediate times. Separate a moving camera from a stationary object. Treat motion below tracking uncertainty as unresolved.
4. For a repeating stroke estimate the period from like-phase events. Fit using the timestamps, check direction and residuals against the measured trace and reserve part of a longer clip to verify the fit. A single excursion rarely identifies a period. If there is no physical scale, use ratios such as amplitude over diameter. Choose and label any illustrative speed or Re. A body track alone does not measure incoming fluid velocity.

### Check whether the motion can be identified

A rotor with N identical arms looks the same after 360/N degrees. Between frames, try every angular increment `observed + k*360/N` consistent with the speed limit and elapsed time. Even the direction can be ambiguous. Retain plausible alternatives and compare predictions separately. A single distinctive mark or faster capture can resolve the ambiguity. Do not assume that the nearest arm in the next image is the same physical arm.

For an oblique view of a flat measurement plane, use four or more known landmarks spanning the scene to fit a planar homography. Hold out extra marks to check errors in physical units. Refit each frame if the camera moves. Map both endpoints of each displacement to that plane before computing velocity. A fixed pixel scale can introduce apparent acceleration or reversal. This calibration does not recover depth.

## Estimate speed from visible tracers

Match decoded frames one-for-one with the presentation timestamps. With FFmpeg use `-fps_mode passthrough` on the raw frame output to avoid duplicated or discarded frames. Check the count. For a stationary post, estimate incoming velocity a few diameters upstream, away from the walls. Register the camera, convert the tracked positions to physical coordinates and fit them versus elapsed time. Reject ambiguous matches, skip empty frames and split tracks at gaps. Count track segments separately from distinct particles. Compare independent tracers, time windows and distances from the body. Report scatter and calibration error.

A local bead speed is an estimate of local flow under a tracer assumption. Distinguish it from a known inlet setting. A wave crest, moving highlight, floating object or spreading dye edge can move differently. State which parts of the scene were never visible. Compare simultaneous displacements in different parts of the view. A returning float near a bank can coexist with downstream motion farther out. Inferring net discharge requires a cross-section and velocities through depth.

For synchronized orthogonal views, pair a distinctive point by **time and shared coordinate** after calibrating each view. Verify camera signs, one-to-one identities and common depth. Track its unwrapped angle about the measured centerline. Specify the viewing direction and distinguish rocking from sustained winding. A changing width or twisting silhouette alone cannot establish rotation. Check whether a one-pixel change affects the result, especially near the axis. Following a few tracers need not reveal the rotation of a whole cross-section.

## Map to supported motion

For nondimensional length L and speed U in physical units, one solver time unit represents L/U seconds. Convert a measured frequency f to `f_solver = f*L/U`, and displacement A to `a = A/L`. In SI solver coordinates use SI values throughout. Build the surface at its **starting pose**.

- For a steady tow, fit the displacement **relative to a stationary landmark**. With length scale D and speed scale U, set `body.motion.vx_cent_trans = vx/U` on a forced body. In the lab frame set still fluid initially, choose [compatible far boundaries](run.md#flow-and-time) and place a fixed probe at the landmark’s physical location. Compare its [cell center](run.md#instrument-the-case) with the target. In a translating frame the same observer moves. Sample at the observer’s transformed position at each time and add frame velocity back before interpreting flow direction.
- Common's [forced motion](cases.md) integrates velocities. For solver time t and ω = 2π f_solver, choose t = 0 at the low turning point for `y = mean - a cos(ωt)`. Set `ampy = ω*a`, `freqy = f_solver`. Translate the **time origin** to align with an arbitrary first video frame. The body’s `phase` field does not shift translation.
- For planar pitch `θ = mean - b cos(ωt + φ)`, with b and φ in radians, set `ampangz = ω*b`, `freqangz = f_solver` and `phase = degrees(φ)`. Rotate the initial contour about its pivot by θ(0) relative to its reference orientation. For simultaneous heave and pitch, express both fits relative to the same time origin. Use a steady angular velocity for constant spin.
- If a rigid fit is poor or the geometry deforms, report the mismatch. Use a supported mechanism only if it captures the requested effect. A single camera view cannot establish an arbitrary 3D surface trajectory.

## Check the result against the clip

For constant-rate footage, aim for an integer number of timesteps per source frame. A 96-frame clip at 30 fps samples 0 through 95/30 seconds. A dump at 96/30 covers the next interval endpoint. Select actual matching stamps after any warmup. Plan enough pre-roll for the flow to develop. Match saved steps to clip times using the solver clock, scale, offset and chosen phase. Check timing error relative to a frame and marker position error relative to grid spacing and measurement uncertainty. Use saved markers for overlays. Common can skip the first motion update on a fresh start and integrates at discrete timesteps. For a pivoting strip, check the pivot and compare tip positions as well as angles. Repeat with a smaller dt if the error matters. Verify actual poses instead of silently shifting all field times.

Give the user the fitted motion and an overlay or trace to inspect, then the generated case or [rendered flow](dumps.md) requested. Keep a kinematic preview distinct from a simulated field. State when only the motion was validated.
