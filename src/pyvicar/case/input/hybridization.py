from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class Hybridization(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    upwind_weight = DefField("upwind", {"central": 0.0, "upwind": 1.0, "quick": 0.875})
    i_direct_forcing = DefField(False, {False: 0, True: 1})

    def write(self):
        self._formatter += self._children.upwind_weight
        self._formatter += self._children.i_direct_forcing
        self._formatter.write()
