from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class RestoringForce(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    xcent_const_r = DefField(0.0)
    ycent_const_r = DefField(0.0)
    zcent_const_r = DefField(0.0)

    def write(self):
        self._formatter += self._children.xcent_const_r
        self._formatter += self._children.ycent_const_r
        self._formatter += self._children.zcent_const_r
        self._formatter.splittext = "|-restr_force"
        self._formatter.write()
        self._formatter.splittext = " |-"
