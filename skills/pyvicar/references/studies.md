# Study parameters and cross-case analysis

For the repository project see `examples/04_project/01_flow_past_sphere/`. Its postprocessing command is `python post.py dumpjobs <code>`. The solver class is `p.case_cls`.

Use `pyvicar.tools.study.StudyType` for an existing case-code convention. Read the study definition first. The following is the simple flow-past-sphere example's parameter API. Other studies assign different meanings to the same letters.

```python
from pyvicar.tools.study import StudyType

schema = (StudyType()
          .add_int("re", "re")
          .add_choice("stage", "", ("dev", "rec"))
          .add_optional_int("resolution", "r", off_value=20)
          .add_switch("step_test", "t")
          .add_choice("platform", "", ("L", "R"))
          .add_choice("version", "", ("C", "G")))
code = "re1000devr20tLC"
v = schema.decode(code)
assert v.encode() == code
print(v.re.value, v.stage.choice, v.resolution.on, v.resolution.value,
      v.step_test.on, v.platform.choice, v.version.choice)
```

- Decode in declaration order. Check the full code. An unmatched suffix raises an error. Compare the canonical encoding with the requested identifier before deriving paths. `re200devLC` and `re200devr20LC` share a numeric default but differ in `.resolution.on`. The example also uses that flag for body testing and SSM versus GCM.
- For motion-dependent segments use `.add_branch("motion", "", {"rs": StudyType().add_int("aoa", "a"), "osc": StudyType().add_int("st", "st")})`. For `oscst25`, read `v.motion.branch` and `v.motion.substudy.st.value`. Check scale conversions such as integer codes to physical St in the caller.
- For optional segments append `.add_optional_choice("scheme", "v", ("A", "B"), off_choice="A")` and `.add_optional_branch("motion", "m", {"rs": StudyType().add_int("aoa", "a")})`. An empty suffix gives `v.scheme.choice == "A"` and both `.on` flags false. With `vBmrsa2`, both are on and `v.motion.substudy.aoa.value == 2`. Check `v.motion.on` before reading branch-specific values.
- Study decoding supplies parameters. Use `Case`, `GridModel`, body helpers and timestep setters to build the case. A recording-stage identifier alone does not supply a developed flow. Check actual checkpoints before continuing.
- For a sweep, construct a fresh Case per set of outputs. Record code, grid, scales, sign conventions, completion, sampling interval and actual averaging window. Apply the same definition of force coefficients and matched physical times or phases. Flag inadequate records instead of silently averaging a shorter interval. In the Reynolds curve example the last 25T is a study-specific choice. Use [report APIs](post.md) to compute each series and aggregate the results into a table.

For a small Reynolds comparison hold diameter, inlet speed, geometry, grid, dt, initialization and output cadence fixed. Vary `c.set_re(re, velocity=velocity, length=d)`. Confirm the mesh files match and only inverse viscosity differs among the intended physical settings. Record the expected number of force samples and dump IDs, then compare the actual histories at the same tU/D. For a sphere with +x inlet, divide the x channel by `U**2 * np.pi*d**2/4` for projected-area Cd. Check the pressure and shear contributions separately. For a short startup run state whether the comparison is instantaneous, interval-averaged or long-time. Preserve the initial transient in any figure.

Check the formula and caption independently. For sphere drag distinguish projected area πd²/4 from d². Check that the cutoff leaves enough samples to average.
