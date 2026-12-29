from pyvicar._tree import List
from pyvicar.file import Writable


class Bodies(List, Writable):
    def __init__(self, f, *, element):
        List.__init__(self)
        Writable.__init__(self)

        self._f = f
        self._element = element

    def _elemcheck(self, new):
        if not isinstance(new, self._element.cls):
            raise TypeError(
                f"Expected a {self._element.cls.__name__} object, but encountered {repr(new)}"
            )

    def write(self):
        f = self._f

        for body in self:
            body.write()
            f.write("\n")

    def _new_body(self):
        return self._element.build(self, str(len(self)))

    def append_new(self, n=1):
        newobjs = [self._new_body() for _ in range(n)]
        self._childrenlist += newobjs
        if n == 1:
            return newobjs[0]
        else:
            return newobjs

    def reset_new(self, n=1):
        self._childrenlist = [self._new_body() for _ in range(n)]
