from pyvicar.case.canonical_body.body.general import General
from pyvicar.case.canonical_body.body.position import Position
from pyvicar.case.canonical_body.body.motion import Motion
from pyvicar.case.canonical_body.body.wall_porous import WallPorousVelocity
from pyvicar.case.canonical_body.body.material import Material
from pyvicar.case.canonical_body.body.restoring_force import RestoringForce
from pyvicar.config import ConfiguredGroup, DefGroup
from pyvicar.file import Writable


class Body(ConfiguredGroup, Writable):
    general = DefGroup(General)
    position = DefGroup(Position)
    motion = DefGroup(Motion)
    porous = DefGroup(WallPorousVelocity)
    material = DefGroup(Material)
    restr_force = DefGroup(RestoringForce)

    def write(self):
        self.general.write()
        self.position.write()
        self.motion.write()
        self.porous.write()
        self.material.write()
        self.restr_force.write()
