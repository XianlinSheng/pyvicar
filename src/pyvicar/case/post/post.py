from pyvicar._utilities import Optional
from pyvicar.config import ConfiguredGroup, DefDict
from pyvicar._tree import Group
from pyvicar.file import Readable
from .animations import AnimationDict
from .reports import ReportDict


class Post(ConfiguredGroup, Readable, Optional):
    animations = DefDict(AnimationDict)
    reports = DefDict(ReportDict)

    def __init__(self, case, *, definition=None):
        self._definition = definition
        Group.__init__(self)
        Readable.__init__(self)
        Optional.__init__(self)
        self._case = case
        self._path = self._case.path / "Post"

    def _init(self):
        self._path.mkdir(exist_ok=True)

        self._build_children(self._definition)

    def enable(self):
        if self:
            return
        super().enable()
        self._init()

    def _disable(self):
        return super().disable()

    def read(self):
        if not self._path.exists():
            return

        self.enable()
        self._children.animations.read()
        self._children.reports.read()

    @property
    def path(self):
        return self._path
