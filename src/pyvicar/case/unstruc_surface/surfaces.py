from pyvicar.config import DefGroup
from pyvicar._tree import List
from pyvicar.file import Writable
from .surface import Surface


class Surfaces(List, Writable):
    def __init__(self, f, *, element=None):
        self._element = element or DefGroup(Surface)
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

    def append_new(self, n=1):
        newobjs = [self._element.build(self, str(len(self))) for _ in range(n)]
        self._childrenlist += newobjs
        if n == 1:
            return newobjs[0]
        else:
            return newobjs

    def reset_new(self, n=1):
        self._childrenlist = [
            self._element.build(self, str(len(self))) for _ in range(n)
        ]
