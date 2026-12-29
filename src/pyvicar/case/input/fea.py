from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class Fea(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    iflux = DefField(0)
    jflux = DefField(0)
    kflux = DefField(0)

    def write(self):
        self._formatter += self._children.iflux
        self._formatter += self._children.jflux
        self._formatter += self._children.kflux
        self._formatter.write()
