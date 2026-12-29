from pyvicar.config import ConfiguredGroup, DefField
import numpy as np
from pathlib import Path
from pyvicar._utilities.optional import Optional
from pyvicar._tree import Group
from pyvicar.file import Writable, lazy_open
from pyvicar._format import DatasetFormatter


class NonuniformGrid(ConfiguredGroup, Writable, Optional):
    nodes = DefField(np.zeros((0, 1), dtype=float))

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
        self._formatter.print_idx = True

        self._build_children(self._definition)

    def enable(self):
        if self:
            return
        Optional.enable(self)
        self._init()

    def write(self):
        if not self:
            raise Exception(f"The object is not active, call .enable() to enable it")

        self._formatter += self._children.nodes
        self._formatter.write()

        self._f.flush()
