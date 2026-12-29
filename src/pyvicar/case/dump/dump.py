from pyvicar._tree import Group
from pyvicar.file import Readable
from .vtk import VtmList, VtkList, VtrList
from .cgns import CgnsList
from .marker import MarkerList


class Dump(Group, Readable):
    def __init__(self, case):
        Group.__init__(self)
        Readable.__init__(self)
        self._case = case

        self._children.vtm = VtmList(case)
        self._children.vtk = VtkList(case)
        self._children.vtr = VtrList(case)
        self._children.cgns = CgnsList(case)
        self._children.marker = MarkerList(case)

        self._finalize_init()

    def read(self):
        self._children.vtm.read()
        self._children.vtk.read()
        self._children.vtr.read()
        self._children.cgns.read()
        self._children.marker.read()
