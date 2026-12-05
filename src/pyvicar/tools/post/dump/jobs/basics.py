import pyvista as pv
from abc import ABC, abstractmethod
from dataclasses import dataclass

# PYVISTA REQUIRED


def bcast_if_multiblock(mesh, f, path=tuple()):
    if isinstance(mesh, pv.MultiBlock):
        for i, mesh1 in enumerate(mesh):
            bcast_if_multiblock(mesh1, f, path + (i,))
    else:
        f(mesh, path)


def filter_fields(mesh, keep_points=[], keep_cells=[]):
    for name in list(mesh.point_data.keys()):
        if name not in keep_points:
            del mesh.point_data[name]

    for name in list(mesh.cell_data.keys()):
        if name not in keep_cells:
            del mesh.cell_data[name]


def shcopy_mesh(mesh, keep_points=[], keep_cells=[]):
    mesh = mesh.copy(deep=False)
    filter_fields(mesh, keep_points=keep_points, keep_cells=keep_cells)
    return mesh


def comps_castup(x):
    if x.ndim == 1:
        return x[:, None], 1
    else:
        return x, x.shape[1]


def comps_castdown(x):
    if x.shape[1] == 1:
        return x[:, 0]
    else:
        return x


class JobOutputError(Exception):
    pass


class ObjPath:
    tup: tuple

    def __init__(self, *paths):
        self.tup = tuple(paths)

    @property
    def jobname(self):
        return self.tup[0]

    @property
    def objname(self):
        return self.tup[1]

    @property
    def objname(self):
        return self.tup[1]

    def __getitem__(self, key):
        return self.tup[key]

    def __iter__(self):
        return iter(self.tup)

    def to_str(self):
        return "/".join(str(key) for key in self.tup)

    def __str__(self):
        return self.to_str()


# this manages the outputs of jobs
class Status:
    def __init__(self):
        self._outputs = {}

    def jobs(self):
        return self._outputs.keys()

    def has_outputs(self, job_name: str):
        return job_name in self._outputs

    def set_outputs(self, job_name: str, outputs: dict):
        self._outputs[job_name] = outputs
        return self._outputs[job_name]

    def clear_outputs(self, job_name: str):
        self._outputs[job_name] = {}

    def __getitem__(self, job_name: str | ObjPath):
        if isinstance(job_name, str):
            try:
                return self._outputs[job_name]
            except KeyError:
                raise JobOutputError(
                    f"Requested PostJob '{job_name}' "
                    + f"but either it was not called or it did not set an output in Status. "
                    + f"Add the PostJob before this request or check the implementation. "
                    + f"Existing job outputs at this point: {self._outputs.keys()}"
                )
        elif isinstance(job_name, (ObjPath, tuple)):
            path = job_name
            obj = self._outputs
            try:
                finished = []
                for key in path:
                    obj = obj[key]
                    finished.append(key)
                return obj
            except KeyError:
                if finished:
                    finished_str = "/".join(str(key) for key in finished)
                else:
                    finished_str = "/"
                raise JobOutputError(
                    f"Requested PostJob output object {'/'.join(str(key) for key in path)} "
                    + f"but key {key} is not found in path {finished_str}. "
                    + f"Existing sub objects in this path: {obj.keys()} "
                )
        else:
            raise TypeError(
                f"Expected a str for job_name or an ObjPath|tuple(jobname, objname, subobjnames...) as quick access of [jobname][objname][...], got {type(job_name)} '{job_name}'"
            )

    def __setitem__(self, job_name: str | ObjPath, v):
        if isinstance(job_name, str) and isinstance(v, dict):
            try:
                self._outputs[job_name] = v

            except KeyError:
                raise JobOutputError(
                    f"Requested PostJob '{job_name}' but either it was not called or it did not set an output in Status. Add the PostJob before this request or check the implementation"
                )
        elif isinstance(job_name, (ObjPath, tuple)):
            path = job_name
            obj = self._outputs
            try:
                finished = []
                for key in path[:-1]:
                    obj = obj[key]
                    finished.append(key)
                key = path[-1]
                obj[key] = v
            except KeyError:
                if finished:
                    finished_str = "/".join(str(key) for key in finished)
                else:
                    finished_str = "/"
                raise JobOutputError(
                    f"Requested PostJob output object {'/'.join(str(key) for key in path)} "
                    + f"but key {key} is not found in path {finished_str}. "
                    + f"Existing sub objects in this path: {obj.keys()} "
                )
        else:
            raise TypeError(
                f"Expected st[str] = dict or st[ObjPath|tuple] (eqv) st[ObjPath.jobname][ObjPath.objname][...] = v, got st[{type(job_name)}'{job_name}'] = {type(v)}'{v}'"
            )

    def __getattr__(self, job_name: str):
        return self[job_name]

    def del_outputs(self, job_name: str):
        del self._outputs[job_name]


@dataclass
class FullStatus:
    g: Status  # global
    f: Status  # frame


class PostJob(ABC):
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def global_begin(self, st: FullStatus):
        pass

    @abstractmethod
    def global_end(self, st: FullStatus):
        pass

    @abstractmethod
    def frame_begin(self, st: FullStatus):
        pass

    @abstractmethod
    def frame_proc(self, st: FullStatus):
        pass

    @abstractmethod
    def frame_end(self, st: FullStatus):
        pass
