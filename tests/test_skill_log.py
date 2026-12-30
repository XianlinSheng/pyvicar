"""Regression tests for observations made by the pyvicar skill's log scanner."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


class SkillLogTests(unittest.TestCase):
    @staticmethod
    def read_log(*lines):
        root = Path(__file__).resolve().parents[1]
        scan = runpy.run_path(root / "skills/pyvicar/scripts/scan_log.py")["scan"]
        events = []

        def observe(key, line, row, phase, message):
            events.append((key, line, row["step"] if row else None))

        return list(scan(lines, observe)), events

    def test_process_error_before_solver_start(self):
        rows, events = self.read_log(
            "ViCar3D: error while loading shared libraries: libmkl_intel_lp64.so.3"
        )
        self.assertEqual(rows, [])
        self.assertEqual(events, [("process", 1, None)])

    def test_termination_during_step(self):
        rows, events = self.read_log(
            "Max. acceptable error: 1.0D-06",
            "NTIME = 221, Time = 1.105",
            "Max CFL = 0.3",
            "NTIME = 222, Time = 1.110",
            "Solving the Poisson equation",
            "forrtl: error (78): process killed (SIGTERM)",
            "forrtl: error (78): process killed (SIGTERM)",
        )
        self.assertEqual(events, [("process", 6, 222), ("process", 7, 222)])
        self.assertEqual(rows[0]["signals"], "")
        self.assertEqual(rows[0]["cfl"], 0.3)
        self.assertEqual(rows[1]["signals"], "process")
        self.assertEqual(rows[1]["phase"], "poisson")
        self.assertNotIn("cfl", rows[1])

    def test_ghost_cell_interpolation_fails_before_first_step(self):
        rows, events = self.read_log(
            "Body Intercept Weight : 0.2E+1",
            "Number of blank cells = 2286",
            "Normal intercept might not be correct",
            "Failed to Find four nodes surrounding an image point",
            "Aborting Run",
            "Intercept is too long",
        )
        self.assertEqual(rows, [])
        self.assertEqual(events, [
            ("geometry", 3, None), ("geometry", 4, None),
            ("aborting", 5, None), ("geometry", 6, None),
        ])

    def test_abort_survives_footer_and_wrapper_success(self):
        rows, events = self.read_log(
            "Aborting...", "Total simulation time: 0.01", "rc=0"
        )
        self.assertEqual(rows, [])
        self.assertEqual([key for key, _, _ in events], ["aborting", "footer", "wrapper"])

    def test_velocity_extrema_do_not_mix_in_face_or_boundary_values(self):
        rows, _ = self.read_log(
            "NTIME = 5, Time = 0.1",
            "Min-Max of P    = -1.5D+00, 0.27E+02",
            "Min-Max of U    = -0.43E-01, 0.15E+01",
            "Min-Max of V    = -1.1-102, 0.5E-01",
            "Min-Max of W    = 0.0, 0.0",
            "Min-Max of Uw   = -2.3E+03, 3.0",
            "Min-Max of Vn   = -1.1, 2.1",
            "Min-Max of U(0:)= -99, 99",
            "NTIME = 6, Time = 0.12",
        )
        self.assertEqual((rows[0]["u_min"], rows[0]["u_max"]), (-.043, 1.5))
        self.assertEqual((rows[0]["v_min"], rows[0]["v_max"]), (-1.1e-102, .05))
        self.assertEqual(rows[0]["w_max"], 0.)
        self.assertEqual((rows[0]["p_min"], rows[0]["p_max"]), (-1.5, 27.))
        self.assertNotIn("u_max", rows[1])

    def test_poisson_fallback_and_repeated_iteration(self):
        rows, _ = self.read_log(
            "NTIME = 35, Time = 0.35",
            "Solving the Poisson equation",
            " 1000 0.03",
            "Back-up solution",
            " 0010 0.02",
            " 0010 0.001",
            "Updating the velocity",
            " 0020 0.7",
        )
        row = rows[0]
        self.assertEqual(row["pre_fallback_iter"], 1000)
        self.assertEqual(row["pre_fallback_residual"], .03)
        self.assertEqual(row["prior_same_iter_residual"], .02)
        self.assertEqual(row["last_poisson_iter"], 10)
        self.assertEqual(row["last_poisson_residual"], .001)

    def test_summary_reports_peak_last_printed_values_per_step(self):
        script = Path(__file__).resolve().parents[1] / "skills/pyvicar/scripts/scan_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "solver.log"
            log.write_text(
                "NTIME = 2, Time = 0.2\nSolving the Poisson equation\n"
                " 1000 0.6\nBack-up solution\n 0020 0.03\n 0020 0.001\n"
                "NTIME = 3, Time = 0.3\nSolving the Poisson equation\n 0010 0.002\n"
            )
            result = subprocess.check_output([sys.executable, script, log], text=True)
        self.assertIn("Peak finite last_poisson_iter 20 at step 2", result)
        self.assertIn("Peak finite last_poisson_residual 0.002 at step 3", result)
        self.assertIn("No total simulation time footer", result)
