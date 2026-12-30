import json
import subprocess
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import matplotlib.pyplot as plt

from pyvicar import import_addons
from pyvicar.case import Case
from pyvicar.case.job import Job
from pyvicar.tools.post import compact_post


class MajorPostTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_install_requires_a_single_version_file(self):
        (self.root / "bin").mkdir()
        (self.root / "bin/ViCar3D").touch()
        (self.root / "lib/pyvicar_addons/src").mkdir(parents=True)
        modules = self.root / "etc/modulefiles/vicar3d"
        with self.assertRaisesRegex(RuntimeError, "module directory"):
            import_addons(self.root)
        modules.mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError, "exactly one"):
            import_addons(self.root)
        (modules / "subdir").mkdir()
        with self.assertRaisesRegex(RuntimeError, "exactly one"):
            import_addons(self.root)
        (modules / "subdir").rmdir()
        (modules / "1.2.3.lua").touch()
        folder = self.root / "lib/pyvicar_addons/src/pyvicar_addons/case"
        folder.mkdir(parents=True)
        (folder / "case.yaml").write_text("{}")
        addon = Mock()
        addon.min_api_version.return_value = "1.0.0"
        addon.max_api_version.return_value = "3.0.0"
        with patch("pyvicar.addons_importer._load_package", return_value=addon):
            _, paths = import_addons(self.root)
        self.assertEqual(paths.version, "1.2.3")
        (modules / "other").touch()
        with self.assertRaisesRegex(RuntimeError, "exactly one"):
            import_addons(self.root)

    def test_job_uses_current_case_on_each_write(self):
        case = SimpleNamespace(
            name="first", nproc=1, runpath="/old",
            installs=SimpleNamespace(modulefiles="/my modules", version="common"),
        )
        path = self.root / "job"
        job = Job(case, path)
        job.enable()
        for key in (
            "jobName", "runpath", "mpinp", "logfile", "autofill",
            "modulePurge", "moduleUse", "moduleLoad",
        ):
            self.assertFalse(hasattr(job, key))
        job.write()
        script = path.read_text()
        self.assertIn("#SBATCH --output=log.out", script)
        self.assertIn("#SBATCH --error=log.err", script)
        self.assertTrue(job.conda_deactivate.value)
        self.assertIn("conda deactivate", script)
        modules = "module purge\nmodule use '/my modules'\nmodule load vicar3d/common\n"
        self.assertEqual(script.count(modules), 1)
        self.assertLess(script.index("conda deactivate"), script.index(modules))
        self.assertLess(script.index(modules), script.index("mpirun"))
        case.name, case.nproc, case.runpath = "new", 8, "/new path/solver"
        job.output, job.error = "stdout", "stderr"
        job.conda_deactivate = False
        job.write()
        script = path.read_text()
        self.assertEqual(script.count("#!/bin/bash"), 1)
        self.assertIn("--job-name='new'", script)
        self.assertIn("--output=stdout", script)
        self.assertIn("--error=stderr", script)
        self.assertNotIn("conda", script)
        self.assertEqual(script.count(modules), 1)
        self.assertEqual(script.splitlines()[-1], "mpirun -np 8 '/new path/solver'")
        subprocess.run(["bash", "-n", path], check=True)
        for field in ("output", "error"):
            setattr(job, field, "")
            with self.assertRaises(ValueError):
                job.write()
            setattr(job, field, "restored")
            self.assertEqual(path.read_text(), script)

    def test_local_bash_runs_job_in_case_directory(self):
        case = Case(self.root / "case with spaces")
        with patch("pyvicar.case.case.subprocess.run") as run:
            case.bash()
        run.assert_called_once_with(["bash", "job"], cwd=case.path, check=True)

    def test_reports_and_animation(self):
        case = Case(self.root)
        case.create_matplotlib_fig(plt.figure(), "plot")
        reports = case.post.reports
        self.assertTrue((reports.path / "plot.png").read_bytes().startswith(b"\x89PNG"))
        report = reports.get_or_create("data")
        self.assertTrue(callable(report.plot_by_matplotlib))
        self.assertFalse(hasattr(report, "png_by_matplotlib"))
        self.assertFalse(hasattr(report, "table_visual_by_matplotlib"))
        self.assertFalse(hasattr(report, "table_by_dict"))
        report.json_by_dict({"values": [1, 2]})
        self.assertEqual(json.loads((reports.path / "data.json").read_text()), {"values": [1, 2]})
        case.post.animations.enable()
        animation = case.post.animations.get_or_create("video")
        video = Mock()
        animation.video_by_ffmpeg(video)
        self.assertTrue(video.output.call_args.args[0].endswith("/video.mp4"))
        animation.video_by_ffmpeg(video, outformat="gif")
        self.assertTrue(video.output.call_args.args[0].endswith("/video.gif"))

    def test_removed_video_helpers(self):

        for name in ("isoq", "bodyanim", "slicecontour", "recorder"):
            self.assertFalse(hasattr(Case, f"create_{name}_video"))
        if find_spec("pyvista"):
            from pyvicar.tools.post import dump

            for name in ("isoq", "bodyanim", "slicecontour", "recorder"):
                self.assertFalse(hasattr(dump, f"create_{name}_video"))

    @unittest.skipUnless(find_spec("pyvista"), "requires the post extra")
    def test_plot_vector_components(self):
        import numpy as np
        import pyvista as pv
        from pyvicar.tools.post.dump import Color, Field, jobs

        mesh = pv.Plane(i_resolution=1, j_resolution=1)
        mesh["VEL"] = np.tile([2.0, 3.0, 6.0], (mesh.n_points, 1))
        status = jobs.FullStatus(jobs.Status(), jobs.Status())
        status.f.set_outputs("loop", {"iframe": 0})
        status.f.set_outputs("read", {"mesh": mesh})
        with patch("pyvicar.tools.post.dump.jobs.renderings.pv.Plotter"):
            for component, expected in (("x", 2), ("y", 3), ("z", 6), ("mag", 7)):
                with self.subTest(component=component):
                    field = Field.vector("VEL", component)
                    layer = {"mesh": jobs.ObjPath("read", "mesh"), "color": Color.field(field)}
                    jobs.Plot(Case(self.root), layer).frame_proc(status)
                    np.testing.assert_allclose(mesh[f"VEL({component.upper()})"], expected)

    @unittest.skipUnless(find_spec("pyvista"), "requires the post extra")
    def test_compact_post_with_one_frame(self):
        from pyvicar.tools import mpi
        from pyvicar.tools.post.dump import jobs

        self.addCleanup(mpi.set_sync)
        frame = Mock(tstep=1)
        reader = jobs.Read(fields={1: frame})
        with patch.object(reader, "global_begin", wraps=reader.global_begin) as begin:
            status = compact_post(reader)
        self.assertEqual(status.g.loop["frameproc_count"], 1)
        frame.to_pyvista.assert_called_once()
        begin.assert_called_once()


if __name__ == "__main__":
    unittest.main()
