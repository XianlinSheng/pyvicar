"""Regression coverage for archived pyvicar input summaries."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


repo_root = Path(__file__).resolve().parents[1]
example_outputs = repo_root / "examples/05_addons/example_outputs"
scanner_path = repo_root / "skills/pyvicar/scripts/scan_inputs.py"
scan = runpy.run_path(scanner_path)["scan"]


def lines(profile="common"):
    return (example_outputs / profile / "sphere/input.dat").read_text().splitlines()


class SkillInputTests(unittest.TestCase):
    def test_section_qualified_values_and_source_lines(self):
        for profile in ("common", "gpu"):
            with self.subTest(profile=profile):
                rows = lines(profile)
                result = scan(rows)
                values = result["values"]
                self.assertEqual(values["domain.n_dim"], 3)
                self.assertEqual(values["domain.fully_developed_profile"], 0)
                self.assertEqual(values["domain.ic_in"], 0)
                self.assertEqual(values["ib.i_ib"], 1)
                self.assertIn("ib.iblank", values)
                self.assertEqual(values["ib.i_ssmp"], 0)
                self.assertEqual(values["ib.form"], 2)
                self.assertEqual(values["hybridization.upwind_weight"], 1.0)
                self.assertEqual(values["misc.stop_time"], 9e99)
                self.assertEqual(values["time_step.n_dump"], 10)
                self.assertEqual(values["wall_time.i_scalar"], 0)
                self.assertEqual([values[f"fea.{axis}flux"] for axis in "ijk"], [0, 0, 0])
                self.assertEqual(values["poisson.check_interval"], 5)
                self.assertEqual(values["misc.formats.compress"], 1)
                if profile == "gpu":
                    self.assertEqual(values["misc.laplace.ivdv"], 0)
                    self.assertEqual(values["misc.solver_type_ad"], 4)
                else:
                    self.assertNotIn("misc.solver_type_ad", values)
                for section in ("ad", "poisson"):
                    key = section + ".itermax"
                    line = result["lines"][key]
                    self.assertEqual(values[key], int(rows[line - 1].split()[0]))
                self.assertNotEqual(result["lines"]["ad.itermax"], result["lines"]["poisson.itermax"])
                self.assertEqual("misc.laplace.itermax" in values, profile == "gpu")

    def test_boundary_components_and_repeated_pressure_flag(self):
        for profile in ("common", "gpu"):
            with self.subTest(profile=profile):
                rows = lines(profile)
                numbers = scan(rows)["lines"]
                rows[numbers["bc.x1.bcx1"] - 1] = "6 0.375 7.5 15.5 0 0 0 0"
                rows[numbers["pbc.x2.pbcx2"] - 1] = "1 -1.5D-2 1"
                values = scan(rows)["values"]
                self.assertEqual(values["bc.x1.bcx1"], 6)
                self.assertEqual(values["bc.x1.wx1"], 15.5)
                self.assertEqual(values["bc.x1.frequx1"], 0)
                self.assertEqual(values["pbc.x2.pppx2"], -0.015)
                for face in ("x1", "x2", "y1", "y2", "z1", "z2"):
                    self.assertEqual(values[f"pbc.{face}.i_user"], int(face == "x2"))
                i = numbers["bc.x1.bcx1"] - 2
                rows[i] = rows[i].replace("bcx1", "bcx2")
                with self.assertRaisesRegex(ValueError, "inconsistent labels under bc.x1"):
                    scan(rows)

    def test_numeric_initial_profile_outside_displayed_map(self):
        rows = lines()
        i = scan(rows)["lines"]["domain.fully_developed_profile"] - 1
        rows[i] = "1.0 0.0 0.0 0.0 1 0"
        values = scan(rows)["values"]
        self.assertEqual(values["domain.uinit"], 1.0)
        self.assertEqual(values["domain.fully_developed_profile"], 1)
        self.assertEqual(values["domain.ic_in"], 0)

    def test_missing_invalid_and_truncated_rows(self):
        rows = lines()
        i = scan(rows)["lines"]["time_step.dt"] - 1
        rows[i] = "2.0D+02 1.25d-02"
        self.assertEqual(scan(rows)["values"]["time_step.dt"], 0.0125)
        for token in ("NaN", "Inf", "***"):
            rows[i] = "200 " + token
            with self.assertRaisesRegex(ValueError, "time_step.dt"):
                scan(rows)
        with self.assertRaisesRegex(ValueError, "expects"):
            scan(rows[:i])
        with self.assertRaisesRegex(ValueError, "missing core fields"):
            scan(rows[:i - 1])

    def test_repeated_write_and_duplicate_label_are_ambiguous(self):
        rows = lines()
        with self.assertRaisesRegex(ValueError, "repeated parallel section"):
            scan(rows + rows)
        i = scan(rows)["lines"]["time_step.dt"]
        with self.assertRaisesRegex(ValueError, "repeated time_step.re"):
            scan(rows[:i] + rows[i - 2:])

    def test_batch_reports_other_files_and_leaves_inputs_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "input.dat"
            original = "\n".join(lines() * 2).encode()
            p.write_bytes(original)
            other = example_outputs / "gpu/sphere/input.dat"
            proc = subprocess.run(
                [sys.executable, str(scanner_path), "--json", str(root), str(other)],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr)
            first, second = json.loads(proc.stdout)
            self.assertIn("repeated", first["error"])
            self.assertIn("poisson.itermax", second["values"])
            self.assertEqual(p.read_bytes(), original)
            self.assertEqual(list(root.iterdir()), [p])
