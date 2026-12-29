from pyvicar.config import ConfiguredGroup, DefField, DefGroup
from pyvicar._format import Kv2Formatter, write_banner


class Face(ConfiguredGroup):
    formatter = Kv2Formatter

    def write(self):
        for field in self.values():
            self._formatter += field
        self._formatter.write()


def face(pos):
    # The face suffix is part of the public field name, e.g. x1.bcx1.
    fields = {
        "bc" + pos: DefField("neumann", {"dirichlet": 1, "neumann": 2, "symmetry": 4})
    }
    for prefix in ("u", "v", "w", "frequ", "freqv", "freqw", "beta"):
        fields[prefix + pos] = DefField(0.0)
    return DefGroup(type("Face" + pos, (Face,), fields))


class BoundaryConditions(ConfiguredGroup):
    x1 = face("x1")
    x2 = face("x2")
    y1 = face("y1")
    y2 = face("y2")
    z1 = face("z1")
    z2 = face("z2")

    def write(self):
        f = self._f

        write_banner(f, "Left Boundary (x1)", length=48, filler="-")
        self._children.x1.write()

        write_banner(f, "Right Boundary (x2)", length=48, filler="-")
        self._children.x2.write()

        write_banner(f, "Bottom Boundary (y1)", length=48, filler="-")
        self._children.y1.write()

        write_banner(f, "Top Boundary (y2)", length=48, filler="-")
        self._children.y2.write()

        write_banner(f, "Front Boundary (z1)", length=48, filler="-")
        self._children.z1.write()

        write_banner(f, "Back Boundary (z2)", length=48, filler="-")
        self._children.z2.write()
