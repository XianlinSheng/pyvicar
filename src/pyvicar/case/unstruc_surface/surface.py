from pyvicar.config import ConfiguredGroup, DefField
import numpy as np
from pyvicar._tree import Group
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter, DatasetFormatter
from pyvicar.geometry import TriSurface


class Surface(ConfiguredGroup, Writable):
    n_points = DefField(0)
    n_elements = DefField(0)
    xyz = DefField(np.zeros((0, 3), dtype=float))
    conn = DefField(np.zeros((0, 3), dtype=int))

    def __init__(self, f, *, definition=None):
        Group.__init__(self)
        Writable.__init__(self)
        self._f = f
        self._header_formatter = Kv1Formatter(f)
        self._array_formatter = DatasetFormatter(f)
        self._array_formatter.print_idx = True
        self._header_formatter.kv_tab_width = self._array_formatter.tab_width

        self._build_children(definition)

    def write(self):
        f = self._f

        self._header_formatter += self._children.n_points
        self._header_formatter += self._children.n_elements
        self._header_formatter.write()

        f.write("\n")

        self._array_formatter += self._children.xyz
        self._array_formatter += self._children.conn
        self._array_formatter.write()


Surface.to_trisurf = TriSurface.from_unstruc
