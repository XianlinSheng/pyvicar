"""Check Python names defined by this repository, including example add-ons."""

import ast
from pathlib import Path
import re
import unittest


def bindings(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            yield node, node.name, True
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node, node.name, False
        elif isinstance(node, ast.arg):
            yield node, node.arg, False
        elif isinstance(node, ast.alias) and node.asname:
            yield node, node.asname, False
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
            yield node, node.attr, False
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            yield node, node.id, False


class NamingTests(unittest.TestCase):
    def test_python_names(self):
        root = Path(__file__).resolve().parents[1]
        errors = []
        for folder in ("src", "examples", "tests"):
            for path in sorted((root / folder).rglob("*.py")):
                relative = path.relative_to(root)
                if not re.fullmatch(r"[a-z0-9_]+", path.stem):
                    errors.append(str(relative))
                tree = ast.parse(path.read_text(), filename=str(relative))
                for node, name, is_class in bindings(tree):
                    # unittest discovers these hooks by their exact names.
                    if (
                        folder == "tests"
                        and isinstance(node, ast.FunctionDef)
                        and name in {"setUp", "tearDown", "setUpClass", "tearDownClass"}
                    ):
                        continue
                    # import_case returns a class bound to the selected solver.
                    if name == "Case" and isinstance(node, ast.Name):
                        continue
                    if is_class:
                        valid = re.fullmatch(
                            r"_?[A-Z][A-Za-z0-9]*", name
                        ) and not re.search(r"[A-Z]{3}|[A-Z]{2}(?![a-z])", name)
                    else:
                        valid = re.fullmatch(r"[a-z_][a-z_0-9]*", name)
                    if not valid:
                        errors.append(f"{relative}:{node.lineno} {name}")
        self.assertFalse(errors, "\n".join(errors))

    def test_geometry_names_and_index_base(self):
        import numpy as np
        from pyvicar.geometry import CSplineTri, TriSurface
        from pyvicar.grid import Segment

        mesh = TriSurface.from_xyz_conn(
            np.eye(3), np.array([[0, 1, 2]]), from_start_idx=0, to_start_idx=1
        )
        self.assertEqual((mesh.n_points, mesh.n_elements, mesh.start_idx), (3, 1, 1))
        _, conn = mesh.to_numpy(to_start_idx=0)
        np.testing.assert_array_equal(conn, [[0, 1, 2]])
        times = np.linspace(0, 1, 5)
        motion = CSplineTri.from_periodic_tri([mesh] * 4, time=1, frame_times=times)
        self.assertEqual((motion.n_frames, motion.n_segments), (5, 4))
        np.testing.assert_array_equal(motion.frame_times_np, times)
        np.testing.assert_allclose(motion.at_time(0.5).xyz.arr, mesh.xyz.arr)
        segment = Segment.uniform_n(0, 1, n=4)
        self.assertEqual(
            (segment.n_points, segment.start_dx, segment.end_dx), (5, 0.25, 0.25)
        )

    def test_mpi_view_frame_count(self):
        from pyvicar.tools.mpi import MpiView

        view = MpiView(2, 5, start_idx=0)
        view.set_parent(range(8))
        self.assertEqual(view.n_frames, 3)
        self.assertEqual(list(view), [2, 3, 4])
        self.assertEqual(MpiView(2, 2).n_frames, 0)

    def test_loop_total_and_local_frames(self):
        from importlib.util import find_spec
        from unittest.mock import patch

        if find_spec("pyvista") is None:
            self.skipTest("Requires the post extra")
        from pyvicar.tools import mpi
        from pyvicar.tools.post.dump.jobs import FullStatus, Loop, Status

        loop = Loop(5)
        st = FullStatus(Status(), Status())
        view = mpi.MpiView(3, 5, start_idx=0)
        view.set_parent(range(5))
        with patch.object(mpi, "dispatch", return_value=view), patch.object(
            mpi, "set_async"
        ):
            loop.global_begin(st)
        self.assertEqual(loop.n_frames_total, 5)
        self.assertEqual(st.g.loop["nframes"], 5)
        self.assertEqual(st.g.loop["nframes_local"], view.n_frames)
        self.assertEqual(st.g.loop["iframes_local"], [3, 4])

    def test_vector_names_preserve_data_labels(self):
        from importlib.util import find_spec

        if find_spec("pyvista") is None:
            self.skipTest("Requires the post extra")
        from pyvicar.tools.post.dump.labels import Field, VecComp

        self.assertEqual(Field.vector("VEL", "X").component, VecComp.x)
        self.assertEqual(Field.vector("VEL", "mag").full_name(), "VEL(MAG)")
        self.assertEqual(Field.vor_from_vel("VEL").full_name(), "VOR(Z)")
