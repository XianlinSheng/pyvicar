from pyvicar.config import ConfiguredGroup, DefField, DefList, DefGroup
from pathlib import Path
from pyvicar._utilities import Optional
from pyvicar._tree import Group
from pyvicar.file import Writable, lazy_open
from pyvicar._format import DatasetFormatter
from pyvicar._datatype import Point3D
from .surfaces import Surfaces
from .surface import Surface


class UnstrucSurface(ConfiguredGroup, Writable, Optional):
    fluid_point = DefField(Point3D([0, 0, 0]))
    surfaces = DefList(DefGroup(Surface), Surfaces)

    def __init__(self, path, *, definition=None):
        self._definition = definition
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)
        self._path = Path(path)
        if self:
            self._init()

    def _init(self):
        self._f = lazy_open(self._path, "w")
        self._formatter = DatasetFormatter(self._f)

        self._build_children(self._definition)

    def enable(self):
        if self:
            return
        Optional.enable(self)
        self._init()

    def write(self):
        if not self:
            raise Exception(f"The object is not active, call .enable() to enable it")

        f = self._f

        f.write("\n")

        for surface in self._children.surfaces:
            surface.write()
            # This is the requirement of the input format
            self._formatter += self._children.fluid_point
            self._formatter.write()

        f.flush()
