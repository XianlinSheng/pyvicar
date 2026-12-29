from pyvicar.config import ConfiguredGroup, DefField, DefList, DefGroup
from pyvicar._tree import Group, List
from pyvicar._utilities.optional import Optional
from pyvicar._format import Kv1Formatter, DatasetFormatter
from pyvicar.file import Writable, lazy_open
from pathlib import Path
import numpy as np


class Om2Body(ConfiguredGroup, Writable):
    n_edge_point = DefField(0)
    edge_points = DefField(np.zeros((0, 1)))

    def __init__(self, f, *, definition=None):
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)
        self._f = f
        self._header_formatter = Kv1Formatter(self._f)
        self._array_formatter = DatasetFormatter(self._f)
        self._array_formatter.print_idx = False

        self._build_children(definition)

    def write(self):
        self._header_formatter += self._children.n_edge_point
        self._header_formatter.write()

        self._array_formatter += self._children.edge_points
        self._array_formatter.write()


class Om2Bodies(List, Writable):
    def __init__(self, f, *, element=None):
        self._element = element or DefGroup(Om2Body)
        List.__init__(self)
        Writable.__init__(self)

        self._f = f

    def _elemcheck(self, new):
        if not isinstance(new, Om2Body):
            raise TypeError(f"Expected an OM2Body object, got {repr(new)}")

    def write(self):
        f = self._f

        for body in self:
            body.write()
            f.write("\n")

    def append_new(self, n=1):
        newobjs = [self._element.build(self, str(len(self))) for _ in range(n)]
        self._childrenlist += newobjs
        if n == 1:
            return newobjs[0]
        else:
            return newobjs

    def reset_new(self, n=1):
        self._childrenlist = [
            self._element.build(self, str(len(self))) for _ in range(n)
        ]


# open membrane 2d edge
class Om2Edge(ConfiguredGroup, Writable, Optional):
    om2s = DefList(DefGroup(Om2Body), Om2Bodies)

    def __init__(self, path, *, definition=None):
        self._definition = definition
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)
        self._path = Path(path)
        self._f = lazy_open(self._path, "w")
        self._header_formatter = Kv1Formatter(self._f)
        self._array_formatter = DatasetFormatter(self._f)
        self._array_formatter.print_idx = False

        if self:
            self._init()

    def _init(self):

        self._build_children(self._definition)

    def enable(self):
        if self:
            return
        Optional.enable(self)
        self._init()

    def write(self):
        self._children.om2s.write()

        self._f.flush()
