from pyvicar._utilities import Optional
from pyvicar._tree import Group, Field
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class Fsi(Group, Writable, Optional):
    def __init__(self, f, defaulton=False):
        Optional.__init__(self, defaulton)
        Group.__init__(self)
        Writable.__init__(self)
        self._formatter = Kv1Formatter(f)

        self._children.youngs_mod = Field("youngs_mod", 1000.0)
        self._children.thickness = Field("thickness", 0.01)
        self._children.damping = Field("damping", 0.0)
        self._children.nu = Field("nu", 0.4)
        self._children.vmass = Field("vmass", 0.0)
        self._children.g_mod = Field("g_mod", 4.032e-3)

        self._children.force_opt = Field("force_opt", 1)
        self._children.dirichlet_bc_opt = Field("dirichlet_bc_opt", 0)

        self._children.force_x = Field("force_x", 0)
        self._children.force_y = Field("force_y", 0)
        self._children.force_z = Field("force_z", 0)

        self._finalize_init()

    def write(self):
        self._formatter += self._children.youngs_mod
        self._formatter += self._children.thickness
        self._formatter += self._children.damping
        self._formatter += self._children.nu
        self._formatter += self._children.vmass
        self._formatter += self._children.g_mod
        self._formatter.splittext = "|-fsi"
        self._formatter.write()
        self._formatter.splittext = " |-"

        self._formatter += self._children.force_opt
        self._formatter += self._children.dirichlet_bc_opt
        self._formatter.write()

        self._formatter += self._children.force_x
        self._formatter += self._children.force_y
        self._formatter += self._children.force_z
        self._formatter.write()
