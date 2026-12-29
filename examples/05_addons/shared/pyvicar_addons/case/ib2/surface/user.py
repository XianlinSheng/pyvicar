from .surface import Surface


class SurfTypeUser(Surface):
    def __init__(self, f):
        Surface.__init__(self, f)

        self._finalize_init()

        self.type = "user"

    def write(self):

        Surface.write(self)
