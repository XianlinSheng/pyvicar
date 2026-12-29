import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

from pyvicar import import_case
from pyvicar.case import Case
from pyvicar.config import Builders, ProfileError, read_config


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
