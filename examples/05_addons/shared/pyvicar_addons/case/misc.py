"""Example migration of the shared wing helper. The selected profile supplies the IB2 writer."""

from pyvicar.config import ConfiguredGroup, DefComponent
from .ib2 import Ib2


class Misc(ConfiguredGroup):
    ib2_class = Ib2
    ib2 = DefComponent(lambda misc: misc.ib2_class(misc.context.path / "ib2_in.dat"))

    def __init__(self, case, *, definition):
        super().__init__(case, definition=definition)
        case.srj.enable()
        case.srj.set_params()

    def append_ib2_membrane(self, type, n_uv, xyz0, uxyz=(1, 0, 0), vxyz=(0, 1, 0)):
        if not self.ib2:
            self.ib2.enable()
        body, surf = self.context.append_membrane(None)
        n_u, n_v = n_uv
        body.general.n_points = n_u * n_v + (n_u - 1) * (n_v - 1)
        body.general.n_elements = 4 * (n_u - 1) * (n_v - 1)
        body.general.motion_type = "ib2"
        self.ib2.n_ib2 = self.ib2.n_ib2.value + 1
        wing = self.ib2.ib2s.append_new(type)
        wing.i_body = self.context.canonical_body.n_body.value
        wing.n_u, wing.n_v = n_u, n_v
        wing.x0, wing.y0, wing.z0 = xyz0
        wing.ux, wing.uy, wing.uz = uxyz
        wing.vx, wing.vy, wing.vz = vxyz
        return body, surf, wing

    def write(self):
        if self.ib2:
            self.ib2.write()
