from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class General(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    body_type = DefField("unstruc", {"unstruc": 4})
    body_dim = DefField(3)
    motion_type = DefField(
        "stationary", {"stationary": 0, "forced": 1, "flow_induced": 2, "prescribed": 3}
    )
    membrane_type = DefField("open", {"open": 1, "closed": 2, "diff": 3})
    wall_type = DefField("noslip_nonporous", {"noslip_nonporous": 0, "slip_porous": 1})
    n_points = DefField(0)
    n_elements = DefField(0)

    def write(self):
        self._formatter += self._children.body_type
        self._formatter += self._children.body_dim
        self._formatter += self._children.motion_type
        self._formatter += self._children.membrane_type
        self._formatter.splittext = "|-general"
        self._formatter.write()
        self._formatter.splittext = " |-"

        self._formatter += self._children.wall_type
        self._formatter.write()

        self._formatter += self._children.n_points
        self._formatter += self._children.n_elements
        self._formatter.write()
