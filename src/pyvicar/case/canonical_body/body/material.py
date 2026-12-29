from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class Material(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    density_fluid = DefField(1.0)
    density_solid = DefField(100.0)

    def write(self):
        self._formatter += self._children.density_fluid
        self._formatter += self._children.density_solid
        self._formatter.splittext = "|-material"
        self._formatter.write()
        self._formatter.splittext = " |-"
