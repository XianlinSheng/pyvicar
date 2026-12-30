# Common and GPU case profiles

The user API stays the same. The solver installation supplies the profile.

```python
from pathlib import Path
from pyvicar import import_case

Case = import_case(Path.home() / "opt/ViCar3D/versions/common")
c = Case("sphere")
c.input.time_step.n_steps = 100
```

## Compare the generated sphere cases

The [Common sphere](example_outputs/common/sphere/) and
[GPU sphere](example_outputs/gpu/sphere/) folders show what `c.write()` generates
for flow past a stationary sphere at Re = 200. Both use a unit diameter,
a unit inlet speed, a finest grid spacing of 0.05, and 1,000 steps at
`dt = 0.01`. Both select the SRJ Poisson solver.

| File | Common | GPU |
|---|---|---|
| Solver settings | [input.dat](example_outputs/common/sphere/input.dat) | [input.dat](example_outputs/gpu/sphere/input.dat) |
| Body settings | [canonical_body_in.dat](example_outputs/common/sphere/canonical_body_in.dat) | [canonical_body_in.dat](example_outputs/gpu/sphere/canonical_body_in.dat) |
| Slurm job | [48 tasks on parallel](example_outputs/common/sphere/job) | [4 tasks on a100](example_outputs/gpu/sphere/job) |

Both profiles write 36 relaxation weights to `SRJ_params_in.dat`. Read the
count from `c.srj.n_omega.value`. GPU also writes one Jacobi weight to
[SRJ_params_in_AD.dat](example_outputs/gpu/sphere/SRJ_params_in_AD.dat)
for advection–diffusion, with the count in `c.misc.srjad.n_omega.value`.

The jobs use example installation paths under
`/opt/ViCar3D/versions` and a placeholder account. Generate a fresh case with
your installation and cluster settings before running. Git omits the empty
output directories that `c.write()` creates.

## Try both profiles without modifying an installation

Run `PYTHONPATH=src python examples/05_addons/check.py` from the repository root
with pyvicar's dependencies installed. The check expects Common and GPU under
`~/opt/ViCar3D/versions`. Their API ranges must include the pyvicar version
under test. For 2.0 use add-ons with the updated upper bound of 3.0.0.

The script copies each installed add-on source tree to a temporary directory,
overlays `shared/` followed by `common/` or `gpu/`, and links the installation's
`bin` and `etc`. The examples supply their own snake_case input, IB2 and FSI writers.
Both profiles expose `c.input.misc.stop_time` and `wing.i_body`. Common provides
`c.input.misc.restart_autodetect` and GPU provides `c.input.misc.i_comm` and
`body.fsi.youngs_mod`.
The check imports both solvers in both orders, repeats the first import, writes
wing cases and checks their jobs, restart packs, IB2 codes and GPU-specific SRJ
file. It never launches ViCar3D or submits jobs.

## IB2 point counts

Pass the numbers of points along the u and v axes as `n_uv`. Both endpoints
count, so a unit patch with five points along u has four intervals of 0.25.
For a fresh case, the first call creates one IB2 surface.

```python
body, _, wing = c.misc.append_ib2_membrane("wing", n_uv=(5, 3), xyz0=(0, 0, 0))
wing.du, wing.dv = 0.25, 0.5
assert c.misc.ib2.n_ib2.value == 1
assert (wing.n_u.value, wing.n_v.value) == (5, 3)
```

In `ib2_in.dat`, `n_ib2` counts surfaces and each surface has a row labeled
`n_u n_v du dv`. A wing also has a separate feather outline. For a custom
outline, set `wing.fth_shape_n_points = len(uv)` and `wing.fth_shape_uv = uv`
from the same two-column array. Count a repeated closing point if present.
The GPU material property `body.fsi.nu` is Poisson's ratio.

## Install a profile

Place [Common's case.yaml](common/pyvicar_addons/case/case.yaml) or
[GPU's case.yaml](gpu/pyvicar_addons/case/case.yaml) and its supporting files in
`<prefix>/lib/pyvicar_addons/src/pyvicar_addons/case/`, replacing the old
Python case definition. A missing `case.yaml` raises `FileNotFoundError`
with the expected path, even if `case.py` is present. The loader skips
`case/__init__.py`. Move custom behavior into modules selected by the profile.
Use `{}` for a solver that accepts every built-in default. The add-on's
version checks still apply. Only use trusted installations because
their Python components run during import and case construction.

The root mapping supplies the arguments of an implicit `modify_group`.
For example, a small profile can extend the Poisson solver options and
restart packs while inheriting all other defaults.

```yaml
children:
  input:
    type: modify_group
    config:
      children:
        poisson: {type: modify_group, config: poisson.yaml}
  restart:
    type: modify_restart
    config: {add_packs: [scalar, ib2]}
```

The referenced [poisson.yaml](shared/pyvicar_addons/case/poisson.yaml) contains
only the arguments of that builder.

```yaml
children:
  solver_type:
    type: modify_field
    config: {modify_vmap: {srj: 4}}
```

Each `config` can be inline or a filename relative to the file containing it.
Quote literal names such as `"off"` that YAML would interpret as booleans.
The loader expands nested references into Python dictionaries and lists
before any builder runs. `c.config` and `c.config_json` show the expanded
overrides. Inspect the instantiated fields for effective values.

## How definitions and builders interact

The built-in [PoissonSolver](../../src/pyvicar/case/input/poisson.py) declares
`solver_type = DefField("pbicgstab", {"linesor": 1, "mg": 2, "pbicgstab": 3})`.
At import time the group builder follows the named children to this field.
The field builder copies its definition and adds `srj` to the map. Each call to
`Case(path)` creates fresh fields. Assigning `c.input.poisson.solver_type = "srj"`
then stores 4 in this case. The built-in definition stays unchanged.

| Builder | Arguments and scope |
|---|---|
| `modify_group` | `children` maps existing names to selections. Each definition limits its permitted builders. `input` accepts only this builder. |
| `modify_field` | Omitted options are inherited. `default` sets the initial value. Use `modify_vmap` to extend or override codes or `new_vmap` to replace the map. |
| `modify_list` | `element` selects the definition for each newly appended item. |
| `modify_restart` | `add_packs` appends unique names after `flow` and `body`. This is the only builder for `restart`. |
| `modify_report` | `add_lists` appends named lists of reports such as `ib2_wing_kin`. |
| `new_group` | `path` selects a Python group in the installed package. Optional `children` configure its definitions. Only designated extension points accept it. |

Use relative imports in Python components. `addon.case.misc.Misc` resolves
inside the selected installation. [Case-level Misc](shared/pyvicar_addons/case/misc.py)
gets the owning case as `self.context`, so it can provide
`c.misc.append_ib2_membrane(...)`. The separate `c.input.misc` gets the input
stream. Common extends [CanonicalBody](common/pyvicar_addons/case/components.py)
with frame fields. GPU extends the [body element](gpu/pyvicar_addons/case/components.py)
with an FSI writer and adds a second SRJ file through case-level `misc`.
