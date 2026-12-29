from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class Position(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    radiusx = DefField(0.0)
    radiusy = DefField(0.0)
    radiusz = DefField(0.0)
    centx = DefField(0.0)
    centy = DefField(0.0)
    centz = DefField(0.0)
    alpha = DefField(0.0)

    def write(self):
        self._formatter += self._children.radiusx
        self._formatter += self._children.radiusy
        self._formatter += self._children.radiusz
        self._formatter.splittext = "|-position"
        self._formatter.write()
        self._formatter.splittext = " |-"

        self._formatter += self._children.centx
        self._formatter += self._children.centy
        self._formatter += self._children.centz
        self._formatter.write()

        self._formatter += self._children.alpha
        self._formatter.write()
