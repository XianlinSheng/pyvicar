from pyvicar._tree import Group, Field
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter, DatasetFormatter


class Surface(Group, Writable):
    def __init__(self, f):
        Group.__init__(self)
        Writable.__init__(self)
        self._f = f
        self._header_formatter = Kv1Formatter(f)
        self._array_formatter = DatasetFormatter(f)
        self._header_formatter.kv_tab_width = self._array_formatter.tab_width
        self._array_formatter.blank_lines = 0

        self._children.i_body = Field("i_body", 0)
        self._children.type = Field("type", 0, "", {"user": 1, "wing": 2})
        self._children.n_u = Field("n_u", 0)
        self._children.n_v = Field("n_v", 0)
        self._children.du = Field("du", 0.0)
        self._children.dv = Field("dv", 0.0)

    def write(self):

        self._header_formatter += self._children.i_body
        self._header_formatter.write()

        self._header_formatter += self._children.n_u
        self._header_formatter += self._children.n_v
        self._header_formatter += self._children.du
        self._header_formatter += self._children.dv
        self._header_formatter.write()

        self._header_formatter += self._children.type
        self._header_formatter.write()
