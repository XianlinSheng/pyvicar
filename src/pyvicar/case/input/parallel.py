from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class ParallelConfiguration(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    npx = DefField(4, description="n processes in x")
    npy = DefField(4, description="n processes in y")
    ngl = DefField(2, description="ghost layer thickness")

    def write(self):
        self._formatter += self._children.npx
        self._formatter += self._children.npy
        self._formatter.write()

        self._formatter += self._children.ngl
        self._formatter.write()
