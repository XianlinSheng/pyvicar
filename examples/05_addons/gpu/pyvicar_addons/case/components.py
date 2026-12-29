from pyvicar.case.canonical_body.body import Body
from pyvicar.case.srj import Srj
from pyvicar.config import DefComponent
from .canonical_body.body.fsi import Fsi
from .misc import Misc
from .ib2 import Ib2


class FsiBody(Body):
    fsi = DefComponent(lambda body: Fsi(body.context))

    def write(self):
        super().write()
        if self.fsi:
            self.fsi.write()


class GpuIb2(Ib2):
    has_restart = True


class GpuMisc(Misc):
    ib2_class = GpuIb2
    srjad = DefComponent(lambda misc: Srj(misc.context.path / "SRJ_params_in_AD.dat"))

    def __init__(self, case, *, definition):
        super().__init__(case, definition=definition)
        self.srjad.enable()
        self.srjad.set_jacobi()

    def write(self):
        super().write()
        self.srjad.write()
