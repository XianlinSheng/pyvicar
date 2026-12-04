import pyvicar.tools.log as log
from pyvicar.tools.miscellaneous import args
from .basics import ObjPath, FullStatus, PostJob, bcast_if_multiblock, filter_fields


class PrintFields(PostJob):
    def __init__(self, header, **kwargs):
        self.header = header
        self.kwargs = args.add_default(
            kwargs,
            {
                "mesh": ObjPath("read", "mesh"),
                "points": True,
                "cells": True,
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self):
        return f"print_fields({self.header})"

    def global_begin(self, st):
        pass

    def global_end(self, st):
        pass

    def frame_begin(self, st):
        pass

    def frame_proc(self, st):
        meshobj = st.f[self.kwargs["mesh"]]

        def proc(meshin, path):
            name = self.kwargs["mesh"].to_str()
            idxes = [f"[{idx}]" for idx in path]
            name += "".join(idxes)
            log.log(f"Post: {self.header}: {name} cells  {meshin.cell_data.keys()}")
            log.log(f"Post: {self.header}: {name} points {meshin.point_data.keys()}")

        bcast_if_multiblock(meshobj, proc)

    def frame_end(self, st):
        pass


class ObjCleared:
    def __bool__(self):
        return False


# if a job has no status outputs, jobname is never used
class Clear(PostJob):
    def __init__(self, *jobs):
        self.jobs = jobs

    def name(self) -> str:
        return "clear"

    def global_begin(self, st: FullStatus):
        pass

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        for jobpath in self.jobs:
            if isinstance(jobpath, str):
                st.f.clear_outputs(jobpath)
            elif isinstance(jobpath, ObjPath):
                st.f[jobpath] = ObjCleared()
            else:
                raise TypeError(
                    f"Unrecognized jobpath type, support str as jobname and ObjPath, got {type(jobpath)} '{jobpath}'"
                )

    def frame_end(self, st: FullStatus):
        pass


class Keep(PostJob):
    def __init__(self, **kwargs):
        self.kwargs = args.add_default(
            kwargs,
            {
                "mesh": ObjPath("read", "mesh"),
                "points": [],
                "cells": [],
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return "keep"

    def global_begin(self, st: FullStatus):
        pass

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        meshobj = st.f[self.kwargs["mesh"]]

        def proc(mesh, path):
            filter_fields(
                mesh,
                keep_points=self.kwargs["points"],
                keep_cells=self.kwargs["cells"],
            )

        bcast_if_multiblock(meshobj, proc)

    def frame_end(self, st: FullStatus):
        pass
