from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class TimeStepControl(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    n_steps = DefField(1)
    n_monitor = DefField(1)
    n_dump = DefField(1)
    n_restart = DefField(1)
    n_stat = DefField(0)
    n_probe = DefField(1)
    n_init = DefField(0)
    n_dump_init = DefField(0)
    i_restart_stat = DefField(False, {False: 0, True: 1})
    i_draglift = DefField(True, {False: 0, True: 1})
    re = DefField(100.0)
    dt = DefField(0.001)
    frac_step = DefField("nonvankan", {"nonvankan": 0, "vankan": 1})
    advec_scheme = DefField("cn2", {"ab2": 1, "cn1": 2, "cn2": 3})
    i_momentum_cc = DefField(False, {False: 0, True: 1})

    def write(self):
        self._formatter += self._children.n_steps
        self._formatter += self._children.n_monitor
        self._formatter += self._children.n_dump
        self._formatter += self._children.n_restart
        self._formatter += self._children.n_stat
        self._formatter += self._children.n_probe
        self._formatter += self._children.n_init
        self._formatter += self._children.n_dump_init
        self._formatter.write()

        self._formatter += self._children.i_restart_stat
        self._formatter += self._children.i_draglift
        self._formatter.write()

        self._formatter += self._children.re
        self._formatter += self._children.dt
        self._formatter.write()

        self._formatter += self._children.frac_step
        self._formatter += self._children.advec_scheme
        self._formatter += self._children.i_momentum_cc
        self._formatter.write()
