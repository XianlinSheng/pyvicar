from pathlib import Path
from pyvicar._utilities import Optional
from pyvicar._tree import Group, Field, List
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter
from pyvicar.file import lazy_open
from .surface import Surface, SurfTypeUser, SurfTypeWing


class Ib2(Group, Writable, Optional):
    has_restart = False

    def __init__(self, path):
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)
        self._path = Path(path)
        if self:
            self._init()

    def _init(self):
        self._f = lazy_open(self._path, "w")
        self._formatter = Kv1Formatter(self._f)

        self._children.n_ib2 = Field("n_ib2", 0)

        if self.has_restart:
            self._children.i_restart = Field(
                "i_restart", False, "", {False: 0, True: 1}
            )
        self._children.ib2s = Surfaces(self._f)

        self._finalize_init()

    def enable(self):
        Optional.enable(self)
        self._init()

    def write(self):
        if not self:
            raise Exception(f"The object is not active, call .enable() to enable it")

        f = self._f

        self._formatter += self._children.n_ib2
        if self.has_restart:
            self._formatter += self.i_restart
        self._formatter.write()

        f.write("\n")

        self._children.ib2s.write()

        f.flush()


class Surfaces(List, Writable):
    def __init__(self, f):
        List.__init__(self)
        Writable.__init__(self)
        self._f = f

    def _elemcheck(self, new):
        if not isinstance(new, Surface):
            raise TypeError(f"Expected a Surface object, but encountered {repr(new)}")

    def write(self):
        f = self._f

        for surface in self:
            surface.write()
            f.write("\n")

    def append_new(self, surf_type="user", n=1):
        clsobj = Surfaces.surface_class(surf_type)
        newobjs = [clsobj(self._f) for _ in range(n)]
        self._childrenlist += newobjs
        if n == 1:
            return newobjs[0]
        else:
            return newobjs

    def reset_new(self, surf_type="user", n=1):
        clsobj = Surfaces.surface_class(surf_type)
        self._childrenlist = [clsobj(self._f) for _ in range(n)]

    @staticmethod
    def surface_class(surf_type):
        match surf_type:
            case "user":
                clsobj = SurfTypeUser
            case "wing":
                clsobj = SurfTypeWing
            case _:
                raise Exception(f"unrecognized type {surf_type}")

        return clsobj
