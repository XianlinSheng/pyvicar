from pyvicar.config import DefGroup, ConfiguredGroup
from pathlib import Path
from pyvicar._tree import Group
from pyvicar.file import Writable, lazy_open
from .nodes import Nodes
from .markers import Markers


class Probe(ConfiguredGroup, Writable):
    nodes = DefGroup(Nodes)
    markers = DefGroup(Markers)

    def __init__(self, path, *, definition=None):
        Group.__init__(self)
        Writable.__init__(self)
        self._path = Path(path)
        self._f = lazy_open(self._path, "w")

        self._build_children(definition)

    def write(self):
        f = self._f

        self._children.nodes.write()

        f.write("\n")

        self._children.markers.write()

        f.flush()
