from pyvicar.config import ConfiguredGroup, DefField
import numpy as np
from pyvicar._tree import Group
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter, DatasetFormatter


class Markers(ConfiguredGroup, Writable):
    n_probe_marker = DefField(0)
    bimi = DefField(np.zeros((0, 2)), description="bodyi markeri")

    def __init__(self, f, *, definition=None):
        Group.__init__(self)
        Writable.__init__(self)
        self._header_formatter = Kv1Formatter(f)
        self._array_formatter = DatasetFormatter(f)

        self._build_children(definition)

    def write(self, **kwargs):
        self._header_formatter += self._children.n_probe_marker
        self._header_formatter.write()
        self._array_formatter += self._children.bimi
        self._array_formatter.write()
