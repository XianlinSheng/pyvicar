from pyvicar.config import ConfiguredGroup, DefField, DefGroup
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter, write_banner
from .formats import Formats


class LaplaceSolver(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    ivdv = DefField(False, {False: 0, True: 1})
    n_visual = DefField(1)
    itermax = DefField(1000)
    restol = DefField(0.0005)
    idirection = DefField("x", {"x": 1, "y": 2, "z": 3})
    fx1 = DefField(0.0)
    fx2 = DefField(15.0)
    fy1 = DefField(0.0)
    fy2 = DefField(10.0)
    fz1 = DefField(0.0)
    fz2 = DefField(5.0)
    solver_type = DefField("mg", {"linesor": 1, "mg": 2})
    f_q_compute_type = DefField(1)

    def write(self):
        self._formatter += self.ivdv
        self._formatter += self.n_visual
        self._formatter += self.itermax
        self._formatter += self.restol
        self._formatter += self.idirection
        self._formatter.write()
        self._formatter += self.fx1
        self._formatter += self.fx2
        self._formatter += self.fy1
        self._formatter += self.fy2
        self._formatter += self.fz1
        self._formatter += self.fz2
        self._formatter.write()
        self._formatter += self.solver_type
        self._formatter += self.f_q_compute_type
        self._formatter.write()


class Fsi(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    coupling = DefField("explicit", {"explicit": 0, "implicit": 1})
    impl_maxres = DefField(1e-06)
    impl_maxiter = DefField(10)
    i_a_mass = DefField(False, {False: 0, True: 1})
    alp_opt = DefField("no", {"no": 1, "v": 2, "am": 3})
    alpha_underrelax = DefField(1)
    alpha_underrelax2 = DefField(10)
    time_impl1 = DefField(1)
    time_impl2 = DefField(2)
    struc_solver_maxiter = DefField(2500)
    struc_solver_maxres = DefField(1e-06)
    overrelax = DefField(1)
    substep_iter = DefField(10)
    force_weight = DefField(1)
    ssm_force_probe_l = DefField(0.5)
    bending_model = DefField("fedkiw", {"fedkiw": 1, "marco": 2})
    youngs_modulus_opt = DefField("const", {"const": 1, "variable": 2})
    fibres = DefField(0, description="not available now")

    def write(self):
        self._formatter += self.coupling
        self._formatter += self.impl_maxres
        self._formatter += self.impl_maxiter
        self._formatter += self.i_a_mass
        self._formatter.write()
        self._formatter += self.alp_opt
        self._formatter += self.alpha_underrelax
        self._formatter += self.alpha_underrelax2
        self._formatter += self.time_impl1
        self._formatter += self.time_impl2
        self._formatter.write()
        self._formatter += self.struc_solver_maxiter
        self._formatter += self.struc_solver_maxres
        self._formatter += self.overrelax
        self._formatter += self.substep_iter
        self._formatter.write()
        self._formatter += self.force_weight
        self._formatter += self.ssm_force_probe_l
        self._formatter += self.bending_model
        self._formatter.write()
        self._formatter += self.youngs_modulus_opt
        self._formatter += self.fibres
        self._formatter.write()


class Misc(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    i_comm = DefField("nccl", {"mpi": 0, "nccl": 1})
    solver_type_ad = DefField("srj", {"lsor": 1, "srj": 4})
    fr = DefField(1.0)
    stop_time = DefField(9e99)
    non_inertial = DefField(False, {False: 0, True: 1})
    i_verbose = DefField(False, {False: 0, True: 1})
    id_memb = DefField(False, {False: 0, True: 1})
    laplace = DefGroup(LaplaceSolver)
    fsi = DefGroup(Fsi)
    formats = DefGroup(Formats)

    def write(self):
        self._formatter += self.i_comm
        self._formatter += self.solver_type_ad
        self._formatter.write()
        self._formatter += self.fr
        self._formatter += self.stop_time
        self._formatter.write()
        self._formatter += self.non_inertial
        self._formatter += self.i_verbose
        self._formatter.write()
        self._formatter += self.id_memb
        self._formatter.write()
        write_banner(self._f, "Misc-Laplace Solver (misc.laplace)")
        self.laplace.write()
        write_banner(self._f, "Misc-FSI (misc.fsi)")
        self.fsi.write()
        write_banner(self._f, "Misc-Formats (misc.formats)")
        self.formats.write()
