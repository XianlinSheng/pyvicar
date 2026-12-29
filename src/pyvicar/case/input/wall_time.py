from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class WallTime(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    system_wall_time = DefField(100.0)
    exit_safe_time = DefField(99.9)
    i_safe_time = DefField(False, {False: 0, True: 1})
    i_scalar = DefField(False, {False: 0, True: 1})
    i_full_q = DefField(False, {False: 0, True: 1})
    n_dim_full_q = DefField(3)
    stack_size = DefField(100)
    stack_start = DefField(0)
    marker_full_q = DefField(False, {False: 0, True: 1})
    i_part = DefField(False, {False: 0, True: 1})
    i_fpm = DefField("off", {"off": 0, "x": 1, "y": 2, "z": 3, "power": 4})
    i_body_fpm = DefField(0)
    res_max_phi = DefField(0.0001)
    i_vor = DefField(
        1,
        {
            "-adv dot grad(phi)": 0,
            "-2*rho*vorq": 1,
            "div(adv)*phi neumann bc": 2,
            "div(adv)*phi neumann bc 1st upwind": 3,
        },
    )

    def write(self):
        self._formatter += self._children.system_wall_time
        self._formatter += self._children.exit_safe_time
        self._formatter += self._children.i_safe_time
        self._formatter.write()

        self._formatter += self._children.i_scalar
        self._formatter.write()

        self._formatter += self._children.i_full_q
        self._formatter += self._children.n_dim_full_q
        self._formatter += self._children.stack_size
        self._formatter += self._children.stack_start
        self._formatter += self._children.marker_full_q
        self._formatter.write()

        self._formatter += self._children.i_part
        self._formatter += self._children.i_fpm
        self._formatter += self._children.i_body_fpm
        self._formatter += self._children.res_max_phi
        self._formatter += self._children.i_vor
        self._formatter.write()
