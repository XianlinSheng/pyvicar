from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class AdvectionDiffusionSolver(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    itermax = DefField(1000)
    resmax = DefField(1e-10)
    omega_adv = DefField(1.0)

    def write(self):
        self._formatter += self._children.itermax
        self._formatter += self._children.resmax
        self._formatter += self._children.omega_adv
        self._formatter.write()
