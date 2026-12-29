from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class PoissonSolver(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    solver_type = DefField("pbicgstab", {"linesor": 1, "mg": 2, "pbicgstab": 3})
    red_black = DefField(False, {False: 0, True: 1})
    omega = DefField(1.0)
    itermax = DefField(10000)
    resmax = DefField(0.0001)
    check_interval = DefField(5)

    def write(self):
        self._formatter += self._children.solver_type
        self._formatter += self._children.red_black
        self._formatter.write()

        self._formatter += self._children.omega
        self._formatter.write()

        self._formatter += self._children.itermax
        self._formatter += self._children.resmax
        self._formatter += self._children.check_interval
        self._formatter.write()
