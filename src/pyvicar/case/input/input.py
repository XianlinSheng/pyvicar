from pyvicar.case.input.parallel import ParallelConfiguration
from pyvicar.case.input.domain import ComputationalDomainConfiguration
from pyvicar.case.input.bc import BoundaryConditions
from pyvicar.case.input.pbc import PressureBoundaryConditions
from pyvicar.case.input.time_step import TimeStepControl
from pyvicar.case.input.hybridization import Hybridization
from pyvicar.case.input.internal_boundary import InternalBoundary
from pyvicar.case.input.ad import AdvectionDiffusionSolver
from pyvicar.case.input.poisson import PoissonSolver
from pyvicar.case.input.multigrid import MultigridMethod
from pyvicar.case.input.les import Les
from pyvicar.case.input.fea import Fea
from pyvicar.case.input.wall_time import WallTime
from pyvicar.case.input.misc import Misc
from pyvicar.config import ConfiguredGroup, DefGroup
from pyvicar.file import Writable
from pyvicar._format import write_banner
from pyvicar.file import lazy_open
from .mg_comments import write_mg_comment


class Input(ConfiguredGroup, Writable):
    parallel = DefGroup(ParallelConfiguration)
    domain = DefGroup(ComputationalDomainConfiguration)
    bc = DefGroup(BoundaryConditions)
    pbc = DefGroup(PressureBoundaryConditions)
    time_step = DefGroup(TimeStepControl)
    hybridization = DefGroup(Hybridization)
    ib = DefGroup(InternalBoundary)
    ad = DefGroup(AdvectionDiffusionSolver)
    poisson = DefGroup(PoissonSolver)
    multigrid = DefGroup(MultigridMethod)
    les = DefGroup(Les)
    fea = DefGroup(Fea)
    wall_time = DefGroup(WallTime)
    misc = DefGroup(Misc, allowed=("modify_group", "new_group"))

    def __init__(self, path, *, definition=None):
        self._path = path
        super().__init__(lazy_open(path, "w"), definition=definition)

    def _validate_2d_bc(self):
        if self.domain.n_dim != 2:
            return

        # Neumann z faces would count as outlets in the solver's mass correction.
        conflicts = [
            f"{field.key}={field.rmap.get(field.value, field.value)!r}"
            for field in (self.bc.z1.bcz1, self.bc.z2.bcz2)
            if field != "symmetry"
        ]
        if conflicts:
            raise ValueError(
                "2D cases require symmetry on both z velocity faces. "
                f"Got {', '.join(conflicts)}. "
                "Set c.input.bc.z1.bcz1 and c.input.bc.z2.bcz2 to 'symmetry'."
            )

    def write(self):
        self._validate_2d_bc()
        f = self._f

        write_banner(f, "Parallel Configuration (parallel)")
        self.parallel.write()

        write_banner(f, "Computational Domain Configuration (domain)")
        self.domain.write()

        write_banner(f, "Boundary Conditions (bc)")
        self.bc.write()

        write_banner(f, "Pressure Boundary Conditions (pbc)")
        self.pbc.write()

        write_banner(f, "Time Step Control (time_step)")
        self.time_step.write()

        write_banner(f, "Hybridization (hybridization)")
        self.hybridization.write()

        write_banner(f, "Internal Boundary (ib)")
        self.ib.write()

        write_banner(f, "Advection Diffusion Solver (ad)")
        self.ad.write()

        write_banner(f, "Poisson Solver (poisson)")
        self.poisson.write()

        write_banner(f, "Multigrid Method (multigrid)")
        self.multigrid.write()

        write_banner(f, "LES (les)")
        self.les.write()

        write_banner(f, "FEA (fea)")
        self.fea.write()

        write_banner(f, "Wall Time (wall_time)")
        self.wall_time.write()

        write_banner(f, "Version Specific Miscellaneous (misc)")
        self.misc.write()

        write_mg_comment(f)

        f.flush()
