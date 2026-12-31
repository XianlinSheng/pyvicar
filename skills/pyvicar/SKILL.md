---
name: pyvicar
description: Design and run flow simulations with pyvicar 2.x and ViCar3D. Use for open requests to see flow past an object, compare designs, turn sketches, video or measurements into CFD cases, configure IB2 wings, diagnose or restart runs, or extract measurements, plots and movies from CGNS fields and force reports. For package development follow the repository guide.
---

# Use pyvicar

Maintained in [XianlinSheng/pyvicar](https://github.com/XianlinSheng/pyvicar) under `skills/pyvicar/`. Make changes in that repository and refresh installed copies from it.

Start with the user's desired view, measurement or decision. If they describe a scene or an effect, [design the workflow](references/design.md) yourself. Choose and explain a useful first model, then map each part to supported operations. For an illustration, choose editable defaults and proceed. For a prediction, ask only for missing facts or preferences that would change the conclusion. Take responsibility for solver settings.

Deliver a runnable Python script when asked for code. Treat a study identifier as a separate request. In a pyvicar checkout, follow `AGENTS.md`. Paths below are relative to that checkout unless marked otherwise. Adapt the closest script in `examples/` to the target workspace and look up features the examples omit.

| Task | Read when needed |
| --- | --- |
| See a wake, reproduce a scene, test an idea or compare options | [Design the simulation](references/design.md) |
| Simulate a video, estimate a path or compare footage with a run | [Motion from footage](references/video.md) |
| Case from an image, digitized foil, pivot or grid preview | [Preprocessing](references/prepare.md) |
| Grid, solid, membrane, imported mesh or forced motion | [Cases](references/cases.md) and examples 01–02 |
| A freely turning vane, a sliding body or a release | [Flow-driven motion](references/cases.md#let-the-flow-turn-a-pinned-body) |
| Pressure-driven channel, slot, angled jet, round puff or moving wall | [Channel boundaries](references/channels.md) |
| Dye concentration, dilution or rinse time | [Dye transport](references/dye.md) |
| BCs, Reynolds number, time, SRJ weights, probes, resources or local launch | [Solver inputs and execution](references/run.md) |
| Inherited folders, missing generator, grid counts, checkpoints or resuming | [Case archives and restart](references/archive.md) |
| Unstable flow, divergence, rasterization, failed or incomplete run | [Diagnosis](references/diagnosis.md) |
| Articulated wing, Fourier inputs, kinematics and feather outlines | [IB2](references/wing.md) |
| Compare sensor records, inspect forces, filter signals, synchronize plots | [Reports](references/post.md) and examples 03 |
| Show results in a browser, including from a headless cluster | [Present selected results](references/post.md#present-selected-results) and the standalone `$web-present` skill |
| Wake measurements, flow through a gap, streamlines, drip trails or particle paths | [Field measurements](references/fields.md) |
| CGNS, VTM, slices, Q, compact jobs, keyframes, figures or MPI averages | [Dumps and rendering](references/dumps.md) |
| Multi-angle movies, synchronized panels, display loops or an orbit | [Camera and composition examples](references/views.md) |
| Surface pressure jumps, spanwise integrals or wing kinematics | [Surface jobs](references/wing.md) and [compact jobs](references/dumps.md) |
| Encode or decode parameters and compare runs | [Study APIs](references/studies.md) |

For a visual request, render a checked field when execution is authorized and feasible. If a suitable simulation can be prepared but cannot run here, supply a labeled setup preview, inputs, a renderer and their verification status. If the required physics is unavailable, offer a useful measurement or comparison and explain what remains unknown. For generation alone keep launch calls commented. Check the job, destination and budget before execution. Read existing results in place and save new products separately.

## Load the correct implementation

Before writing or running pyvicar code, check the interpreter the user will actually use. Run this in the target environment and working directory.

```sh
python -c 'import pyvicar as pv; print(pv.__file__, pv.api_version()); pv.assert_api_version("2.0.0", "3.0.0")'
```

This skill targets pyvicar **>=2.0.0 and <3.0.0**. Check that the import path is the intended installation and that the selected solver add-on accepts this version. If either check fails, report the loaded path, version and required range. Use a compatible environment or the skill for the installed release. For unreleased code, verify against an isolated matching build and disclose its version.

Include the following `pyvicar.assert_api_version` call immediately after importing pyvicar in **every standalone script using pyvicar**, including postprocessing and study scripts. Raise the minimum if a feature requires a later release. Keep this guard even when the environment check passed. Reference snippets assume this preamble. Only import a solver when needed.

```python
from pathlib import Path
import pyvicar

pyvicar.assert_api_version("2.0.0", "3.0.0")
prefix = Path.home() / "opt/ViCar3D/versions/common"  # substitute the requested installation
Case = pyvicar.import_case(prefix)
c = Case("sphere")
```

- Check the selected prefix for `bin/ViCar3D`, one version file under `etc/modulefiles/vicar3d/`, and the required `lib/pyvicar_addons/src/pyvicar_addons/case/case.yaml`. Use trusted installations. A Python-only add-on needs migration. Report missing profiles and version errors with the actual prefix. See `examples/05_addons/` for Common and GPU migration examples.
- `import_case` resolves nested YAML files and compiles solver defaults internally. The script gets a class bound to that installation. Several returned classes can coexist. Create a fresh instance per case. `c.config` and `c.config_json` show expanded overrides. Read instantiated fields for values on the case you are **building**. A fresh `Case(path).read()` loads results and leaves input settings at their defaults. Inspect the [saved files](references/archive.md#read-an-existing-case) for an inherited run.
- For inputs or results without a solver, use `from pyvicar.case import Case`. See [portable examples](references/run.md#hand-off-a-case) before configuring a job. Case paths are relative to the process working directory. Create missing parent directories. Use `Case(".")` only inside the intended case.
- Use `docs/faq/INDEX.md`, `docs/faq/python-names.md` and `docs/faq/case-names.md` to translate older scripts. Check the profile and implementation when the local solver differs from an example.

## Discover the active API

```python
import inspect

print(inspect.getfile(pyvicar), list(c.keys()), list(c.input.keys()))
print(inspect.signature(c.create_grid), inspect.signature(c.set_tstep))
print(inspect.signature(c.set_partition))
scheme = c.input.time_step.advec_scheme
print(scheme.value, scheme.vmap)
print(list(c.input.misc.keys()))
append_wing = getattr(c.misc, "append_ib2_membrane", None)
if callable(append_wing):
    print(inspect.signature(append_wing))
```

Check `src/pyvicar/case/case.py` for built-in methods imported from case setters and the grid previewer. Check selected add-on modules for solver tools under `c.misc` and input settings under `c.input.misc`. Assign symbolic choices directly, inspect `.value` and `.vmap`, use Python integers for counts, and enable optional groups before accessing their children. Case lists and datasets usually start at one. NumPy and PyVista start at zero.

Before writing, [check the estimated CFL](references/run.md#flow-and-time) with `c.stat_tstep(cfl=...)` for the selected advection scheme. Verify generated files or inspect actual result timesteps, sample counts and finite values. Report the command, working directory, outputs and limitations. Distinguish input generation, solver execution, convergence and scientific adequacy.
