from io import StringIO
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings

import h5py
import numpy as np
import yaml

from pyvicar import import_case
from pyvicar.case import Case
from pyvicar.config import Builders, ProfileError, read_config
from pyvicar.tools import srj


class CaseConfigurationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def install(self, name, config=None):
        prefix = self.root / name
        module = prefix / "etc/modulefiles/vicar3d"
        module.mkdir(parents=True)
        (module / name).touch()
        (prefix / "bin").mkdir()
        (prefix / "bin/ViCar3D").touch()
        package = prefix / "lib/pyvicar_addons/src/pyvicar_addons"
        folder = package / "case"
        folder.mkdir(parents=True)
        (package / "__init__.py").write_text(
            "from . import case\ndef min_api_version(): return '1.0.2'\n"
            "def max_api_version(): return '3.0.0'\n"
        )
        (folder / "__init__.py").write_text("from .case import Case\n")
        (folder / "case.py").write_text(
            "raise AssertionError('YAML must take precedence')\n"
            if config is not None
            else "from pyvicar.case import Case\n"
        )
        if config is not None:
            (folder / "case.yaml").write_text(yaml.safe_dump(config))
        return prefix, folder

    def test_import_and_instantiate(self):
        config = {
            "children": {
                "input": {"type": "modify_group", "config": "nested/input.yaml"},
                "restart": {
                    "type": "modify_restart",
                    "config": {"add_packs": ["scalar", "ib2"]},
                },
                "job": {
                    "type": "modify_group",
                    "config": {
                        "children": {
                            "ntasks_per_node": {
                                "type": "modify_field",
                                "config": {"default": 4},
                            }
                        }
                    },
                },
                "misc": {
                    "type": "new_group",
                    "config": {"path": "addon.case.misc.Misc"},
                },
            }
        }
        prefix, folder = self.install("solver", config)
        (folder / "nested").mkdir()
        (folder / "nested/input.yaml").write_text(
            "children: {poisson: {type: modify_group, config: poisson.yaml}}"
        )
        (folder / "nested/poisson.yaml").write_text(
            "children: {solver_type: {type: modify_field, config: {modify_vmap: {srj: 4}}}}"
        )
        (folder / "misc.py").write_text(
            "from pyvicar.config import ConfiguredGroup, DefField\n"
            "class Misc(ConfiguredGroup):\n"
            "    count = DefField(1)\n"
            "    def increment(self): self.count = self.count.value + 1\n"
        )
        cls = import_case(prefix)
        self.assertTrue(issubclass(cls, Case))
        with patch.object(
            Path, "read_text", side_effect=AssertionError("late YAML read")
        ):
            a, b = cls(self.root / "a"), cls(self.root / "b")
            a.misc.increment()
            self.assertEqual(a.misc.count.value, 2)
            self.assertEqual(b.misc.count.value, 1)
            self.assertIs(a.misc.context, a)
            self.assertFalse(a.job)
            a.job.enable()
            self.assertEqual(a.job.nodes.value, 4)
            self.assertFalse(b.job)
            self.assertEqual(list(a.restart.keys()), ["flow", "body", "scalar", "ib2"])
            self.assertFalse(hasattr(Case().restart, "scalar"))
            a.input.poisson.solver_type = "srj"
            self.assertEqual(a.input.poisson.solver_type.value, 4)
            self.assertEqual(b.input.poisson.solver_type.value, 3)
            self.assertNotIn("srj", Case().input.poisson.solver_type.vmap)
            self.assertIsInstance(
                json.loads(a.config_json)["children"]["input"]["config"], dict
            )
            a.write()
        self.assertIn("solver_type[", (a.path / "input.dat").read_text())
        self.assertIn(str(prefix / "bin/ViCar3D"), (a.path / "job").read_text())

    def test_profile_required_even_with_python_case(self):
        prefix, folder = self.install("python_only")
        with self.assertRaises(FileNotFoundError) as error:
            import_case(prefix)
        self.assertIn(str(folder / "case.yaml"), str(error.exception))

    def test_installations_isolated(self):
        classes = []
        for idx in (1, 2):
            cfg = {
                "children": {
                    "misc": {
                        "type": "new_group",
                        "config": {"path": "addon.case.misc.Misc"},
                    }
                }
            }
            prefix, folder = self.install(f"solver_{idx}", cfg)
            (folder / "misc.py").write_text(
                "from pyvicar.config import ConfiguredGroup\n"
                f"class Misc(ConfiguredGroup): version = {idx}\n"
            )
            classes.append(import_case(prefix))
        for idx, cls in enumerate(classes, 1):
            c = cls()
            self.assertEqual(c.installs.version, f"solver_{idx}")
            self.assertEqual(c.runpath, c.installs.root / "bin/ViCar3D")
            self.assertEqual(c.misc.version, idx)
        self.assertFalse(hasattr(Case, "runpath"))

    def test_repeated_body_construction(self):
        def group(name, child):
            return {"type": "modify_group", "config": {"children": {name: child}}}

        motion = {"type": "modify_field", "config": {"modify_vmap": {"ib2": 15}}}
        bodies = {
            "type": "modify_list",
            "config": {"element": group("general", group("motion_type", motion))},
        }
        prefix, _ = self.install(
            "body", group("canonical_body", group("bodies", bodies))["config"]
        )
        c = import_case(prefix)()
        a = c.canonical_body.bodies.append_new()
        b = c.canonical_body.bodies.append_new()
        a.general.motion_type = "ib2"
        self.assertEqual(a.general.motion_type.value, 15)
        self.assertEqual(b.general.motion_type.value, 0)
        self.assertIs(c.canonical_body.bodies[1], a)
        self.assertEqual(b.general.motion_type.vmap["ib2"], 15)

    def test_dump_and_restart_intervals(self):
        case = Case(self.root)
        options = dict(velocity=1, dx=0.25, time_scale=1, n_periods=3, nsteps_unit=20)
        case.set_tstep(**options, dumps_per_period=4, max_restart_interval=3)
        step = case.input.time_step
        self.assertEqual(step.n_steps.value, 60)
        self.assertAlmostEqual(step.dt.value, 0.05)
        self.assertEqual((step.n_dump.value, step.n_restart.value), (5, 3))

        case.set_tstep(**options, dumps_per_period=4)
        self.assertEqual(step.n_restart.value, 5)
        with self.assertRaisesRegex(ValueError, "nsteps_unit.*dumps_per_period"):
            case.set_tstep(**options, dumps_per_period=3)

    def test_partition_target_and_node_limit(self):
        case = Case(self.root)
        domain = case.input.domain
        domain.nx = domain.ny = domain.nz = 11  # 1,000 cells
        options = dict(ranks_per_node=2, cells_per_rank=125)
        case.set_partition(**options)
        self.assertEqual((case.job.nodes.value, case.nproc), (4, 8))
        with self.assertRaisesRegex(ValueError, "max_nodes.*cells_per_rank"):
            case.set_partition(**options, max_nodes=3, throw_exceed=True)
        case.set_partition(**options, max_nodes=3)
        self.assertEqual((case.job.nodes.value, case.nproc), (3, 6))
        self.assertEqual(case.job.ntasks_per_node.value, 2)

    def test_srj_weight_count(self):
        schedule = Case(self.root).srj
        schedule.enable()
        schedule.set_params()
        preset = srj.preset36()
        self.assertEqual(preset.n_omega, 36)
        self.assertEqual(schedule.n_omega.value, preset.n_omega)
        np.testing.assert_array_equal(schedule.omegas.value.arr, preset.omegas)

        schedule.set_chebyshev(4, 0.1, 2.0)
        self.assertEqual(schedule.n_omega.value, 4)
        self.assertEqual(schedule.omegas.value.arr.shape, (4, 1))
        schedule.set_jacobi()
        self.assertEqual(schedule.n_omega.value, 1)
        with StringIO() as stream, patch("pyvicar.file.io.open", return_value=stream):
            schedule.write()
            self.assertEqual(stream.getvalue().split(), ["1", "n_omega", "1.0"])

    def test_srj_database_counts_repeated_weights(self):
        db = self.root / "weights.h5"
        rdb = self.root / "rearranged.h5"
        with h5py.File(db, "w") as f:
            group = f.create_group("P2/N4")
            group["omegas"] = [1.0, 0.5]
            group["Ms"] = [1, 3]
        params = srj.read_omegas("P2N4", file=db)
        self.assertEqual(params.n_omega, 4)
        schedule = Case(self.root).srj
        schedule.enable()
        schedule.set_params("P2N4", db=db, rdb=rdb)
        self.assertEqual(schedule.n_omega.value, params.n_omega)
        np.testing.assert_array_equal(schedule.omegas.value.arr, params.omegas)

    def example_case(self, solver):
        examples = Path(__file__).resolve().parents[1] / "examples/05_addons"
        prefix, folder = self.install(solver)
        for layer in ("shared", solver):
            copytree(
                examples / layer / "pyvicar_addons/case",
                folder,
                dirs_exist_ok=True,
            )
        return import_case(prefix)

    def test_cfl_limits_follow_advection_scheme(self):
        estimate = {"velocity": 2.0, "dx": 0.02}
        for solver, scheme, limit in (("common", "CN2", 0.4), ("gpu", "AB2", 0.2)):
            with self.subTest(solver=solver):
                c = self.example_case(solver)(self.root / f"{solver}_cfl")
                time_step = c.input.time_step
                dt = limit * estimate["dx"] / estimate["velocity"]
                with warnings.catch_warnings(), patch("pyvicar.tools.log.log"):
                    warnings.simplefilter("error")
                    for value in (dt / 2, dt):
                        time_step.dt = value
                        c.stat_tstep(cfl=estimate)
                    time_step.dt = np.nextafter(dt, np.inf)
                    c.stat_tstep()
                with self.assertRaisesRegex(ValueError, f"{scheme} limit of {limit}"):
                    c.stat_tstep(cfl=estimate)

                time_step.dt = 2 * dt
                with patch("pyvicar.tools.log.log") as emit:
                    with self.assertWarnsRegex(RuntimeWarning, scheme):
                        c.stat_tstep(cfl=estimate, force_high_cfl=True)
                self.assertIn("CFL", emit.call_args_list[0].args[0])
                self.assertEqual(time_step.dt, 2 * dt)
                with self.assertRaises(ValueError):
                    c.stat_tstep(cfl=estimate)

    def test_cfl_uses_final_scheme_and_leaves_cn1_unrestricted(self):
        c = Case(self.root / "scheme")
        c.input.time_step.dt = 0.003
        estimate = {"velocity": 2.0, "dx": 0.02}
        with warnings.catch_warnings(), patch("pyvicar.tools.log.log"):
            warnings.simplefilter("error")
            c.stat_tstep(cfl=estimate)
            c.input.time_step.advec_scheme = 1
            with self.assertRaisesRegex(ValueError, "AB2"):
                c.stat_tstep(cfl=estimate)
            c.input.time_step.advec_scheme = "cn1"
            c.input.time_step.dt = 0.01
            c.stat_tstep(cfl=estimate)

    def written_z_codes(self, case):
        with StringIO() as stream, patch("pyvicar.file.io.open", return_value=stream):
            case.input.write()
            rows = stream.getvalue().splitlines()
        return {
            line.split("[")[0]: int(rows[i + 1].split()[0])
            for i, line in enumerate(rows)
            if line.startswith(("bcz", "pbcz"))
        }

    def test_grid_2d_sets_velocity_symmetry(self):
        for solver in ("builtin", "common", "gpu"):
            with self.subTest(solver=solver):
                cls = Case if solver == "builtin" else self.example_case(solver)
                c = cls(self.root / f"{solver}_planar")
                c.set_inlet("x1", [1, 0, 0])
                c.input.bc.y2.bcy2 = "symmetry"
                c.input.bc.z1.bcz1 = "dirichlet"
                c.grid_2d(0.01)
                self.assertEqual(c.input.bc.z1.bcz1, "symmetry")
                self.assertEqual(c.input.bc.z2.bcz2, "symmetry")
                self.assertEqual(c.input.bc.x1.bcx1, "dirichlet")
                self.assertEqual(c.input.bc.y2.bcy2, "symmetry")

                self.assertEqual(
                    self.written_z_codes(c),
                    {"bcz1": 4, "bcz2": 4, "pbcz1": 2, "pbcz2": 2},
                )

                other = cls(self.root / f"{solver}_3d")
                self.assertEqual(other.input.domain.n_dim, 3)
                self.assertEqual(other.input.bc.z1.bcz1, "neumann")
                self.assertEqual(other.input.bc.z2.bcz2, "neumann")
                if solver != "builtin":
                    c.input.bc.z2.bcz2 = "user"
                    with self.assertRaisesRegex(ValueError, "bcz2='user'"):
                        c.write()
                    self.assertFalse(c.path.exists())

    def test_planar_grid_preserves_fractional_spacing(self):
        c = Case(self.root / "planar")
        dz = 0.2 / 60
        c.grid_2d(dz)
        self.assertEqual(c.input.domain.zout.value, 2 * dz)

        dx = 1 / 31
        gm = c.create_grid(dx=dx, dim2=True)
        _, surface = c.append_cyl_2d(0.5, dx, gm.center)
        np.testing.assert_array_equal(
            np.unique(surface.xyz.value.arr[:, 2]), [0, dx, 2 * dx]
        )
        with StringIO() as stream, patch("pyvicar.file.io.open", return_value=stream):
            c.input.write()
            rows = stream.getvalue().splitlines()
        index = next(i for i, row in enumerate(rows) if row.startswith("zgrid_unif"))
        self.assertEqual(float(rows[index + 1].split()[1]), 2 * dx)

        volume = Case(self.root / "volume")
        volume.create_grid(dx=dx)
        for axis in ("xgrid", "ygrid"):
            np.testing.assert_array_equal(
                getattr(c, axis).nodes.value.arr, getattr(volume, axis).nodes.value.arr
            )

    def test_manual_2d_boundaries_checked_before_writing(self):
        c = Case(self.root / "manual")
        c.input.domain.nz = 3
        c.input.domain.zout = 0.03
        c.input.domain.n_dim = 2
        with self.assertRaisesRegex(ValueError, "bcz1='neumann', bcz2='neumann'"):
            c.write()
        self.assertFalse(c.path.exists())

        c.path.mkdir()
        path = c.path / "input.dat"
        path.write_text("original")
        c.input.bc.z2.bcz2 = 4
        for write in (c.write, c.input.write):
            with self.assertRaisesRegex(ValueError, "bcz1='neumann'"):
                write()
            self.assertEqual(list(c.path.iterdir()), [path])
            self.assertEqual(path.read_text(), "original")

        c.input.bc.z1.bcz1 = "symmetry"
        c.input.pbc.z2.pbcz2 = "dirichlet"
        self.assertEqual(
            self.written_z_codes(c),
            {"bcz1": 4, "bcz2": 4, "pbcz1": 2, "pbcz2": 1},
        )
        self.assertEqual(c.input.domain.zout, 0.03)

    def test_final_boundary_overrides(self):
        c = Case(self.root / "overrides")
        c.create_grid(dim2=True, dx=0.05)
        c.set_inlet("z1", [0, 0, 1])
        c.input.bc.z2.bcz2.value = 2
        with self.assertRaisesRegex(ValueError, "bcz1='dirichlet', bcz2='neumann'"):
            c.write()
        self.assertFalse(c.path.exists())
        c.input.domain.n_dim = 3
        self.assertEqual(
            self.written_z_codes(c),
            {"bcz1": 1, "bcz2": 2, "pbcz1": 2, "pbcz2": 2},
        )

    def test_ib2_surface_and_grid_counts(self):
        for solver in ("common", "gpu"):
            with self.subTest(solver=solver):
                case = self.example_case(solver)(self.root / f"{solver}_wings")
                for n_u, n_v in ((5, 3), (7, 4)):
                    body, _, wing = case.misc.append_ib2_membrane(
                        "wing", n_uv=(n_u, n_v), xyz0=(0, 0, 0)
                    )
                    wing.du, wing.dv = 0.25, 0.5
                    self.assertEqual((wing.n_u.value, wing.n_v.value), (n_u, n_v))
                    cells = (n_u - 1) * (n_v - 1)
                    self.assertEqual(body.general.n_points.value, n_u * n_v + cells)
                    self.assertEqual(body.general.n_elements.value, 4 * cells)
                self.assertEqual(case.misc.ib2.n_ib2.value, 2)
                # Only the second wing has a repeated closing point.
                outline = np.array(
                    [[0, -0.1], [1, -0.1], [1, 0.1], [0, 0.1], [0, -0.1]]
                )
                wing.fth_shape_n_points = len(outline)
                wing.fth_shape_uv = outline
                with StringIO() as stream, patch(
                    "pyvicar.file.io.open", return_value=stream
                ):
                    case.misc.ib2.write()
                    rows = [line.split() for line in stream.getvalue().splitlines()]
                header = ["2", "0", "n_ib2"] if solver == "gpu" else ["2", "n_ib2"]
                self.assertEqual(rows[0][: len(header)], header)
                self.assertEqual(
                    [row for row in rows if "n_u" in row],
                    [
                        "5 3 0.25 0.5 n_u n_v du dv".split(),
                        "7 4 0.25 0.5 n_u n_v du dv".split(),
                    ],
                )
                self.assertEqual(
                    [row for row in rows if "fth_shape_n_points" in row],
                    [["4", "fth_shape_n_points"], ["5", "fth_shape_n_points"]],
                )
                start = rows.index(["5", "fth_shape_n_points"]) + 1
                np.testing.assert_array_equal(
                    np.array(rows[start : start + len(outline)], dtype=float), outline
                )

    def test_rejected_profiles(self):
        bad = [
            ("input", "new_group", {}),
            ("restart", "modify_group", {}),
            ("restart", "modify_restart", {"add_packs": ["flow"]}),
            ("restart", "modify_restart", {"add_packs": ["read"]}),
            ("restart", "modify_restart", {"add_packs": ["foo", "foo"]}),
            ("restart", "modify_restart", {"add_packs": ["../escape"]}),
            ("restart", "modify_restart", {"modify_packs": ["fsi"]}),
            ("unknown", "modify_group", {}),
            (
                "job",
                "modify_group",
                {
                    "children": {
                        "ntasks_per_node": {
                            "type": "modify_field",
                            "config": {"default": 0},
                        }
                    }
                },
            ),
            ("misc", "new_group", {"path": "os.system"}),
        ]
        for i, (name, kind, cfg) in enumerate(bad):
            with self.subTest(name=name, cfg=cfg):
                prefix, _ = self.install(
                    f"bad{i}", {"children": {name: {"type": kind, "config": cfg}}}
                )
                with self.assertRaisesRegex(ProfileError, "case.yaml"):
                    import_case(prefix)

    def test_load_before_dispatch(self):
        prefix, folder = self.install(
            "broken",
            {"children": {"input": {"type": "modify_group", "config": "a.yaml"}}},
        )
        path = folder / "a.yaml"
        path.write_text("parts: [{type: nested, config: case.yaml}]")
        with patch.object(
            Builders, "apply", side_effect=AssertionError("early dispatch")
        ):
            with self.assertRaisesRegex(ProfileError, "Circular reference"):
                import_case(prefix)
        path.write_text("children: {}\nchildren: {}")
        with self.assertRaisesRegex(ProfileError, "Duplicate YAML"):
            read_config(path)
        path.write_text("file: literal.yaml\nconfig: ordinary.yaml")
        self.assertEqual(read_config(path)["config"], "ordinary.yaml")

    def test_compile_plain_data(self):
        def compile_options(options):
            cfg = {
                "children": {
                    "input": {
                        "type": "modify_group",
                        "config": {
                            "children": {
                                "poisson": {
                                    "type": "modify_group",
                                    "config": {
                                        "children": {
                                            "solver_type": {
                                                "type": "modify_field",
                                                "config": options,
                                            }
                                        }
                                    },
                                }
                            }
                        },
                    }
                }
            }
            return (
                Builders()
                .compile(Case, cfg)
                .children["input"]
                .children["poisson"]
                .children["solver_type"]
            )

        field = compile_options({"default": "srj", "new_vmap": {"srj": 4}})
        self.assertEqual(field.vmap, {"srj": 4})
        for bad in [
            {"modify_vmap": {"srj": 3}},
            {"new_vmap": {}, "modify_vmap": {}},
            {"new_vmap": {"srj": 4}},
        ]:
            with self.assertRaises(ProfileError):
                compile_options(bad)

    def test_formats(self):
        c = Case(self.root)
        c.post.enable()
        for collection, name, ext in [
            (c.post.reports, "data", "csv"),
            (c.post.animations, "wing", "mp4"),
        ]:
            collection.enable()
            path = collection.path / (name + "." + ext)
            path.touch()
            collection.read()
            self.assertEqual(collection[name].formats[ext].path, path)
