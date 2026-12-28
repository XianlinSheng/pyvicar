import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from pyvicar.case import Case, case_setter
from pyvicar.geometry import case_setter as geometry
from pyvicar.grid import case_setter as grid, previewer
from pyvicar.tools import vtk_test
from pyvicar.tools.post import case_setter as post


class ModuleLayoutTests(unittest.TestCase):
    def test_case_methods(self):
        self.assertIs(Case.set_partition, case_setter.set_partition)
        self.assertIs(Case.append_sphere, geometry.append_sphere)
        self.assertIs(Case.create_grid, grid.create_grid)
        self.assertIs(Case.stat_grid, previewer.stat_grid)
        self.assertIs(Case.create_matplotlib_fig, post.create_matplotlib_fig)

    def test_released_solver_addon_import(self):
        from pyvicar.geometry.case_setter.common import append_membrane

        self.assertIs(append_membrane, geometry.append_membrane)

    @unittest.skipUnless(find_spec("pyvista"), "requires the post extra")
    def test_vtk_sample_readers(self):
        with TemporaryDirectory() as folder:
            case = Case(folder)
            case.mkdir_all()
            vtk_test.set_test()
            self.addCleanup(vtk_test.unset_test)
            for ext in ("vtm", "vtk", "vtr"):
                (Path(folder) / "FieldsFiles" / f"fields.1.{ext}").touch()
                getattr(case.dump, ext).read()
            blocks = case.dump.vtm.latest.to_pyvista_multiblocks()
            combined = case.dump.vtm.latest.to_pyvista()
            self.assertEqual(combined.n_cells, sum(b.n_cells for b in blocks))
            self.assertIs(case.dump.vtk.latest.to_pyvista(), combined)
            self.assertIs(case.dump.vtr.latest.to_pyvista(), blocks[0])


if __name__ == "__main__":
    unittest.main()
