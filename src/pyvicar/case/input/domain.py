from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class ComputationalDomainConfiguration(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    i_restart = DefField(False, {False: 0, True: 1})
    i_acou = DefField(False, {False: 0, True: 1})
    nsa = DefField(4)
    i_restart_acou = DefField(False, {False: 0, True: 1})
    i_flow = DefField(True, {False: 0, True: 1})
    user_wall_vel = DefField(False, {False: 0, True: 1})
    n_dim = DefField(3)
    flow_type = DefField(1, {"viscous": 1, "potential": 2, "motion_check": 3})
    nx = DefField(151)
    ny = DefField(101)
    nz = DefField(51)
    xgrid_unif = DefField("uniform", {"uniform": 1, "nonuniform": 2})
    xout = DefField(15.0)
    ygrid_unif = DefField("uniform", {"uniform": 1, "nonuniform": 2})
    yout = DefField(10.0)
    zgrid_unif = DefField("uniform", {"uniform": 1, "nonuniform": 2})
    zout = DefField(5.0)
    uinit = DefField(0.0)
    vinit = DefField(0.0)
    winit = DefField(0.0)
    perturbation = DefField(0.0)
    fully_developed_profile = DefField("uniform", {"uniform": 0})
    ic_in = DefField(False, {False: 0, True: 1})

    def write(self):
        self._formatter += self._children.i_restart
        self._formatter += self._children.i_acou
        self._formatter += self._children.nsa
        self._formatter += self._children.i_restart_acou
        self._formatter += self._children.i_flow
        self._formatter += self._children.user_wall_vel
        self._formatter.write()

        self._formatter += self._children.n_dim
        self._formatter += self._children.flow_type
        self._formatter.write()

        self._formatter += self._children.nx
        self._formatter += self._children.ny
        self._formatter += self._children.nz
        self._formatter.write()

        self._formatter += self._children.xgrid_unif
        self._formatter += self._children.xout
        self._formatter.write()

        self._formatter += self._children.ygrid_unif
        self._formatter += self._children.yout
        self._formatter.write()

        self._formatter += self._children.zgrid_unif
        self._formatter += self._children.zout
        self._formatter.write()

        self._formatter += self._children.uinit
        self._formatter += self._children.vinit
        self._formatter += self._children.winit
        self._formatter += self._children.perturbation
        self._formatter += self._children.fully_developed_profile
        self._formatter += self._children.ic_in
        self._formatter.write()
