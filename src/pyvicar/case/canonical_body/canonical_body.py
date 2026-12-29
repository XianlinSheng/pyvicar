from pyvicar.config import ConfiguredGroup, DefGroup, DefList, DefField
from pyvicar.file import Writable
from pathlib import Path
from pyvicar._format import Kv1Formatter
from pyvicar.file import lazy_open
from .bodies import Bodies
from .body import Body


class CanonicalBody(ConfiguredGroup, Writable):
    n_body = DefField(0)
    n_body_solid = DefField(0)
    n_body_membrane = DefField(0)
    bodies = DefList(DefGroup(Body, allowed=("modify_group", "new_group")), Bodies)

    def __init__(self, path, *, definition=None):
        self._path = Path(path)
        stream = lazy_open(self._path, "w")
        self._header_formatter = Kv1Formatter(stream)
        super().__init__(stream, definition=definition)

    def write(self):
        self._header_formatter += [self.n_body, self.n_body_solid, self.n_body_membrane]
        self._header_formatter.write()
        self._f.write("\n")
        self.bodies.write()
        self._f.flush()
