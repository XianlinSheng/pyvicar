from abc import ABC, abstractmethod
from pyvicar._tree import List
from pyvicar.file import Readable, Series
from pyvicar._utilities import Optional
from pyvicar.tools.vtk_test import is_test, SampleVtm, SampleVtk, SampleVtr
import pyvicar.tools.log as log

# PYVISTA OPTIONALLY INVOLVED


class VtkListBase(List, Readable, Optional):
    def __init__(self, case):
        List.__init__(self)
        Readable.__init__(self)
        Optional.__init__(self)
        self._case = case

    def _enable(self):
        return super().enable()

    def _disable(self):
        return super().disable()

    @abstractmethod
    def _elemcheck(self, new):
        pass

    def _append(self, *args, **kwargs):
        return super().append(*args, **kwargs)

    def _insert(self, *args, **kwargs):
        return super().insert(*args, **kwargs)

    @property
    def case(self):
        return self._case

    @property
    def latest(self):
        if not self:
            raise Exception(f"VTK dump list is not active now")

        return self._childrenlist[-1]

    def _read_impl(self, ext, cls, samplecls):
        self.clear()
        series = Series.from_format(
            self._case.path / "FieldsFiles", (r"fields\.(\d+)\." + ext)
        )
        for i, file in enumerate(series):
            if not is_test():
                vtk = cls(file.path, file.idxes[0], i + self._start_idx)
            else:
                vtk = samplecls(file.path, file.idxes[0], i + self._start_idx)
            self._append(vtk)

        if series:
            self._enable()

        return series

    @abstractmethod
    def read(self):
        pass


class VtmList(VtkListBase):
    def __init__(self, case):
        VtkListBase.__init__(self, case)

    def _elemcheck(self, new):
        if not isinstance(new, (Vtm, SampleVtm)):
            raise TypeError(
                f"Expected a VTM object inside VTMList, but encountered {repr(new)}"
            )

    def read(self):
        self._read_impl("vtm", Vtm, SampleVtm)

    def to_vtks(self, **kwargs):
        log.log_host(
            "Warning: VTK might be 130% space of the original multiblocked VTR if the output is still a full structured rectangular domain. Use to_vtrs(npx, npy) to compress down to 25%"
        )
        if is_test():
            log.log_host(
                "VTM Debug: test still converts real fields, but will not delete vtms. keep_vtms has been forced to True"
            )
            kwargs["keep_vtms"] = True

        from pyvicar.tools.vtk import compress_to_vtk

        compress_to_vtk(self, **kwargs)
        self.read()
        self._case.dump.vtk.read()

    def to_vtrs(self, npx, npy, **kwargs):
        if is_test():
            log.log_host(
                "VTM Debug: test still converts real fields, but will not delete vtms. keep_vtms has been forced to True"
            )
            kwargs["keep_vtms"] = True

        from pyvicar.tools.vtk import compress_to_vtr, create_ijs_from_forxy

        compress_to_vtr(self, create_ijs_from_forxy(npx, npy), **kwargs)
        self.read()
        self._case.dump.vtr.read()

    def to_binary(self, **kwargs):
        if is_test():
            log.log_host(
                "VTM Debug: test still converts real fields, but will not overwrite sub vtrs. inplace has been forced to False"
            )
            kwargs["inplace"] = False

        from pyvicar.tools.vtk import compress_to_binary

        compress_to_binary(self, **kwargs)
        # still the same vtm file, simply modifying sub vtrs it points to, so no read refresh


class VtkList(VtkListBase):
    def __init__(self, case):
        VtkListBase.__init__(self, case)

    def _elemcheck(self, new):
        if not isinstance(new, (Vtk, SampleVtk)):
            raise TypeError(
                f"Expected a VTK object inside VTKList, but encountered {repr(new)}"
            )

    def read(self):
        self._read_impl("vtk", Vtk, SampleVtk)


class VtrList(VtkListBase):
    def __init__(self, case):
        VtkListBase.__init__(self, case)

    def _elemcheck(self, new):
        if not isinstance(new, (Vtr, SampleVtr)):
            raise TypeError(
                f"Expected a VTR object inside VTRList, but encountered {repr(new)}"
            )

    def read(self):
        self._read_impl("vtr", Vtr, SampleVtr)


class VtkBase(ABC):
    def __init__(self, path, tstep, series_idx):
        self._path = path
        self._tstep = tstep
        self._series_idx = series_idx

    @property
    def path(self):
        return self._path

    @property
    def tstep(self):
        return self._tstep

    @property
    def series_idx(self):
        return self._series_idx

    @abstractmethod
    def to_pyvista(self):
        pass

    @abstractmethod
    def __repr__(self):
        pass


class Vtm(VtkBase):
    def __init__(self, path, tstep, series_idx):
        VtkBase.__init__(self, path, tstep, series_idx)

    def to_pyvista(self):
        import pyvista as pv

        return pv.read(self._path).combine().clean(tolerance=1e-6)

    def to_pyvista_multiblock(self):
        import pyvista as pv

        return pv.read(self._path)

    def __repr__(self):
        return f"Vtm(tstep = {self._tstep})"


class Vtk(VtkBase):
    def __init__(self, path, tstep, series_idx):
        VtkBase.__init__(self, path, tstep, series_idx)

    def to_pyvista(self):
        import pyvista as pv

        return pv.read(self._path)

    def __repr__(self):
        return f"Vtk(tstep = {self._tstep})"


class Vtr(VtkBase):
    def __init__(self, path, tstep, series_idx):
        VtkBase.__init__(self, path, tstep, series_idx)

    def to_pyvista(self):
        import pyvista as pv

        return pv.read(self._path)

    def __repr__(self):
        return f"Vtr(tstep = {self._tstep})"
