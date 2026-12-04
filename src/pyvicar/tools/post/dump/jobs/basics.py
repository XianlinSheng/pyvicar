import pyvicar.tools.log as log
import pyvicar.tools.mpi as mpi
import pyvicar.tools.post.dump.labels as lb
from pyvicar.tools.miscellaneous import args
from pyvicar.tools.post.dump.preprocesses.conversions import resolution_to_size
from pyvicar._format.tools import Table
import pyvista as pv
import shutil
import numpy as np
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


# guaranteed any other jobs inside any frame_xxx call,
# st.f["loop"]["iframe"] is the iframe for this iteration
class Loop(PostJob):
    def __init__(self, nframes):
        self.nframes_tot = nframes
        self._ielem = 0

    def name(self) -> str:
        return "loop"

    def global_begin(self, st: FullStatus):
        iframes_local = list(mpi.dispatch(range(self.nframes_tot)))
        nframes_local = len(iframes_local)
        if self.nframes_tot == 0:
            raise ValueError(
                f"No inputs are given, dump file length 0, check dump output or case path"
            )
        st.g.set_outputs(
            self.name(),
            {
                "nframes": self.nframes_tot,
                "iframes_local": iframes_local,
                "nframes_local": nframes_local,
                "continue": nframes_local > 0,
                "progress": 0,
                "jobs_frameproc_time": [],
            },
        )
        mpi.set_async()

    def global_end(self, st: FullStatus):
        times = st.g.loop["jobs_frameproc_time"]
        if mpi.is_mpi_env():
            comm = mpi.comm()
            MPI = mpi.MPI()
            comm.Allreduce(MPI.IN_PLACE, times, op=MPI.SUM)
        if st.g.loop["nframes"] > 0:
            times /= st.g.loop["nframes"]

    def frame_begin(self, st: FullStatus):
        iframes = st.g.loop["iframes_local"]
        st.g.loop["progress"] = self._ielem / st.g.loop["nframes_local"]
        st.f.set_outputs(
            self.name(),
            {
                "iframe": iframes[self._ielem],
                "ielem": self._ielem,
                "skip": False,
            },
        )

    def frame_proc(self, st: FullStatus):
        pass

    def frame_end(self, st: FullStatus):
        self._ielem += 1
        st.g.loop["continue"] = self._ielem < st.g.loop["nframes_local"]
        st.g.loop["progress"] = self._ielem / st.g.loop["nframes_local"]
        log.log(f"Post: Progress {st.g.loop["progress"]*100:5.01f}%")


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


class Read(PostJob):
    def __init__(self, fields=None, markers=None, **kwargs):
        self.fields = fields
        self.markers = markers
        self.kwargs = args.add_default(
            kwargs,
            {
                "read_fields_data": True,
                "read_markers_data": True,
                "time": None,
                "tmin": None,
                "tmax": None,
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return "read"

    def global_begin(self, st: FullStatus):
        if self.fields is None and self.markers is None:
            raise ValueError(
                f"Expected at least one among fields and markers to be speicifed"
            )

        if self.kwargs["tmin"] is not None or self.kwargs["tmax"] is not None:
            self.tclamp = True
        else:
            self.tclamp = False

        if self.tclamp and self.kwargs["time"] is None:
            raise ValueError(
                f"Expected a nparray time=... argument as the simulation time at tstep"
            )

        nframes = [len(src) for src in [self.fields, self.markers] if src is not None]
        if len(set(nframes)) != 1:
            raise ValueError(
                f"Fields/Marker length should match, got {nframes} respectively"
            )

        nframes = nframes[0]
        if st.g.has_outputs("loop") and st.g.loop["nframes"] != nframes:
            raise ValueError(
                f"Fields/Marker length {nframes} not match with existing loop length {st.g.loop["nframes"]}"
            )

        # construct frame-tstep-time relations
        frames = []
        for i in range(nframes):
            tstep = []
            if self.fields is not None:
                fields = self.fields[i + 1]
                tstep.append(fields.tstep)
            if self.markers is not None:
                marker = self.markers[i + 1]
                tstep.append(marker.tstep)
            if len(set(tstep)) != 1:
                raise ValueError(
                    f"Fields/Marker tstep should match, got {tstep} respectively for local frame {i}"
                )
            d = {"iframe": i, "tstep": tstep[0]}
            if self.kwargs["time"] is not None:
                d["t"] = self.kwargs["time"][tstep[0] - 1]
            frames.append(d)

        st.g.set_outputs(self.name(), {"nframes": nframes, "frames": frames})

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        i = st.f.loop["iframe"]
        msg = f"Post: Frame {i}"
        d = {}
        if self.fields is not None:
            fields = self.fields[i + 1]
            msg += f" {fields}"
            d["fields"] = fields
        if self.markers is not None:
            marker = self.markers[i + 1]
            msg += f" {marker}"
            d["marker"] = marker
        log.log(msg)
        d["tstep"] = st.g[self.name(), "frames", i, "tstep"]

        if self.kwargs["time"] is not None:
            t = st.g[self.name(), "frames", i, "t"]
            d["t"] = t

        d["frame"] = d.copy()

        st.f.set_outputs(self.name(), d)

        if self.tclamp:
            tmin = self.kwargs["tmin"]
            tmax = self.kwargs["tmax"]
            if (tmin is not None and t < tmin) or (tmax is not None and t > tmax):
                st.f.loop.skip = True

    def frame_proc(self, st: FullStatus):
        out = st.f.read
        if self.fields is not None and self.kwargs["read_fields_data"]:
            out["mesh"] = out["fields"].to_pyvista()
        if self.markers is not None and self.kwargs["read_markers_data"]:
            out["bodies"] = out["marker"].to_pyvista_multiblocks()

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())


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


class Plot(PostJob):
    def __init__(self, case, *configs, **kwargs):
        for config in configs:
            args.add_default(
                config,
                {
                    "mesh": ObjPath("read", "fields"),
                    "opacity": 1,
                    "color": lb.Color.uniform("white"),
                    "texture": lb.Texture.specular(),
                    "kwargs": {},
                },
                inplace=True,
                throw_unused=True,
            )
        self.case = case
        self.configs = configs
        self.kwargs = args.add_default(
            kwargs,
            {
                "add_axes": True,
                "show_grid": True,
                "enable_anti_aliasing": False,
                "plotter_f": lambda p, c, i, v, m: p,
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return "plot"

    def global_begin(self, st: FullStatus):
        pass

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        plotter = pv.Plotter(off_screen=True)
        for config in self.configs:
            mesh = st.f[config["mesh"]]

            if isinstance(config["color"], lb.ColorField):
                field = config["color"].field
                if isinstance(field, lb.FieldVector):
                    vec = mesh[field.name]
                    match field.component:
                        case lb.VecComp.X:
                            comp = vec[:, 0]
                        case lb.VecComp.Y:
                            comp = vec[:, 1]
                        case lb.VecComp.Z:
                            comp = vec[:, 2]
                        case lb.VecComp.MAG:
                            comp = np.linalg.norm(vec, axis=1)
                    comp_name = field.fullname()
                    mesh[comp_name] = comp

            out = {"is_empty": True}

            def is_empty(mesh1, path):
                out["is_empty"] = out["is_empty"] and (
                    mesh1.n_points == 0 or mesh1.n_cells == 0
                )

            bcast_if_multiblock(mesh, is_empty)

            if out["is_empty"]:
                log.log(f"Post: Plot Warning: Empty mesh {config} at frame")
                continue

            plotter.add_mesh(
                mesh,
                opacity=config["opacity"],
                smooth_shading=True,
                **config["color"].add_mesh_kwargs(),
                **config["texture"].add_mesh_kwargs(),
                **config["kwargs"],
            )

        if self.kwargs["add_axes"]:
            plotter.add_axes()
        if self.kwargs["show_grid"]:
            plotter.show_grid()
        if self.kwargs["enable_anti_aliasing"]:
            plotter.enable_anti_aliasing()

        plotter = self.kwargs["plotter_f"](
            plotter,
            self.case,
            st.f.loop["iframe"],
            st.f.read["fields"] if "fields" in st.f.read else None,
            st.f.read["marker"] if "marker" in st.f.read else None,
        )

        st.f.set_outputs(self.name(), {"plotter": plotter})

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())


class SaveCaseAnim(PostJob):
    def __init__(self, case, out_name, **kwargs):
        self.case = case
        self.out_name = out_name
        self.kwargs = args.add_default(
            kwargs,
            {
                "keep_frames": True,
                "resolution": "4k",
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return f"save_case_anim({self.out_name})"

    def global_begin(self, st: FullStatus):
        self.case.post.enable()
        self.case.post.animations.enable()
        a = self.case.post.animations.get_or_create(self.out_name)
        a.frames.enable()
        st.g.set_outputs(self.name(), {"anim": a})

    def global_end(self, st: FullStatus):
        a = st.g[self.name()]["anim"]

        mpi.set_sync()
        a.read()
        mpi.barrier()
        a.frames.to_video(outformat="mp4")
        if not self.kwargs["keep_frames"]:
            del a.frames
        mpi.barrier()
        a.read()  # update the new video

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        a = st.g[self.name()]["anim"]
        a.frames.frame_by_pyvista(
            st.f.loop["iframe"],
            st.f.plot["plotter"],
            window_size=resolution_to_size(self.kwargs["resolution"]),
        )

    def frame_end(self, st: FullStatus):
        pass


class Matplotlib(PostJob):
    def __init__(self, case, out_name, plot_f, **kwargs):
        self.case = case
        self.out_name = out_name
        self.plot_f = plot_f
        self.kwargs = args.add_default(
            kwargs,
            {
                "keep_frames": True,
                "dpi": 300,
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return f"matplotlib({self.out_name})"

    def global_begin(self, st: FullStatus):
        self.case.post.enable()
        self.case.post.animations.enable()
        a = self.case.post.animations.get_or_create(self.out_name)
        a.frames.enable()
        st.g.set_outputs(self.name(), {"anim": a})

    def global_end(self, st: FullStatus):
        a = st.g[self.name()]["anim"]

        mpi.set_sync()
        a.read()
        mpi.barrier()
        a.frames.to_video(outformat="mp4")
        if not self.kwargs["keep_frames"]:
            del a.frames
        mpi.barrier()
        a.read()  # update the new video

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        a = st.g[self.name()]["anim"]
        a.frames.frame_by_matplotlib(
            st.f.loop["iframe"],
            self.plot_f(st),
            dpi=self.kwargs["dpi"],
        )

    def frame_end(self, st: FullStatus):
        pass


class Snapshot(PostJob):
    def __init__(self, case, anim, *frames, **kwargs):
        self.case = case
        self.anim = anim
        self.frames = [
            args.add_default(
                frame,
                {
                    "suffix": None,
                    "tstep": None,
                    "t": None,  # snapshot time
                },
                inplace=False,
            )
            for frame in frames
        ]
        self.kwargs = args.add_default(
            kwargs,
            {},
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return f"snapshot({self.anim})"

    def global_begin(self, st: FullStatus):
        self.case.post.enable()
        self.case.post.animations.read()
        self.case.post.reports.enable()
        a = self.case.post.animations.get_or_create(self.anim)
        for frame in self.frames:
            if frame["suffix"] is None:
                raise ValueError(f"Must specify a name suffix= for a frame snapshot")

            if frame["tstep"] is None and frame["t"] is None:
                raise ValueError(f"Must specify either tstep= or t= to locate a frame")

            if frame["t"] is not None:
                if frame["tstep"] is not None:
                    raise ValueError(
                        f"Must specify only one among tstep= and t=, got tstep={frame["tstep"]} and t={frame["t"]}"
                    )

                # find the nearest available tstep if locating using time
                try:
                    ts = np.array(
                        [frame_read["t"] for frame_read in st.g.read["frames"]]
                    )
                except Exception as e:
                    raise ValueError(
                        f"Locating frame using t= requires job Read to pass a time= argument to retrieve the simulation time at frames"
                    )
                i = np.argmin(np.abs(ts - frame["t"]))
                frame["tstep"] = st.g["read", "frames", i, "tstep"]

        st.g.set_outputs(self.name(), {"anim": a, "triggered_frames": []})

    def global_end(self, st: FullStatus):
        log.log_host()
        log.log_host(f"Post: snapshot({self.anim}) statistics")
        frames = st.g[self.name(), "triggered_frames"]
        if mpi.is_mpi_env():
            frames = mpi.comm().allgather(frames)
            frames = [item for rank_data in frames for item in rank_data]
        frames.sort(key=lambda d: d["iframe"])

        table = Table.create()
        table.add(["iframe", "suffix", "tstep", "t", "tsnap"])
        for frame in frames:
            row = [f"{frame['iframe']}", f"{frame['suffix']}", f"{frame['tstep']}"]
            if frame["t"] is not None:
                row += [f"{frame['t']}", f"{frame['tsnap']}"]
            else:
                row += ["", ""]
            table.add(row)
        table.format().log_host()

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        a = st.g[self.name(), "anim"]
        iframe = st.f.loop["iframe"]
        tstep = st.f.read["tstep"]
        d = {"triggered": False}
        for frame_snap in self.frames:
            # find and copy the tstep frame
            if frame_snap["tstep"] != tstep:
                continue
            # use direct path to avoid .read mpi sync issues
            path = a.frames.path / f"{self.anim}.{iframe}.png"
            out_name = f"{self.anim}{frame_snap["suffix"]}.png"
            out_path = self.case.post.reports.path / out_name
            shutil.copy(path, out_path)
            d["triggered"] = True
            dg = {"suffix": frame_snap["suffix"], "iframe": iframe, "tstep": tstep}
            if frame_snap["t"] is not None:
                dg.update({"tsnap": frame_snap["t"], "t": st.f.read["t"]})
            st.g[self.name(), "triggered_frames"].append(dg)

        st.f.set_outputs(self.name(), d)

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())


class TimeProbe(PostJob):
    def __init__(self, header, *probes, **kwargs):
        self.header = header
        self.probes = [
            args.add_default(
                probe,
                {
                    "t": None,
                    "tstep": None,
                    "iframe": None,
                    "label": None,
                },
                inplace=False,
            )
            for probe in probes
        ]
        self.kwargs = args.add_default(
            kwargs,
            {},
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return f"time_probe({self.header})"

    def global_begin(self, st: FullStatus):
        for probe in self.probes:
            count = sum(probe[k] is not None for k in ["t", "tstep", "iframe"])
            if count != 1:
                raise ValueError(
                    f"Must specify one among t=, tstep=, iframe= to locate a probe"
                )

            # find the nearest available tstep if locating using time
            def frames_minimize(k, v):
                vs = np.array([frame_read[k] for frame_read in st.g.read["frames"]])
                i = np.argmin(np.abs(vs - v))
                return st.g["read", "frames", i]

            if probe["tstep"] is not None:
                frame = frames_minimize("tstep", probe["tstep"])
                probe["iframe"] = frame["iframe"]

            if probe["t"] is not None:
                try:
                    frame = frames_minimize("t", probe["t"])
                    probe["iframe"] = frame["iframe"]
                except Exception as e:
                    raise ValueError(
                        f"Locating frame using t= requires job Read to pass a time= argument to retrieve the simulation time at frames {e}"
                    )

            probe["triggered"] = False

        st.g.set_outputs(self.name(), {"probes": self.probes})

    def global_end(self, st: FullStatus):
        log.log_host()
        log.log_host(f"Post: time_probe({self.header}) statistics")
        probes = st.g[self.name(), "probes"]
        if mpi.is_mpi_env():
            triggered = np.array([probe["triggered"] for probe in probes], dtype=bool)
            tmp = np.empty_like(triggered)
            mpi.comm().Allreduce(triggered, tmp, op=mpi.MPI().LOR)
            for probe, triggered1 in zip(probes, tmp):
                probe["triggered"] = triggered1

        table = Table.create()
        table.add(["", "", "", "frame", "", "probe", ""])
        table.add(["", "label", "iframe", "tstep", "t", "tstep", "t"])
        frames = st.g["read", "frames"]
        for probe in probes:
            row = []

            if probe["triggered"]:
                row += ["+"]
            else:
                row += ["-"]

            if probe["label"] is not None:
                row += [f"{probe['label']}"]
            else:
                row += [""]

            frame = frames[probe["iframe"]]
            row += [f"{frame['iframe']}", f"{frame['tstep']}"]
            if "t" in frame:
                row += [f"{frame['t']}"]
            else:
                row += [""]

            if probe["tstep"] is not None:
                row += [f"{probe['tstep']}"]
            else:
                row += [""]

            if probe["t"] is not None:
                row += [f"{probe['t']}"]
            else:
                row += [""]

            table.add(row)
        table.format().log_host()

    def frame_begin(self, st: FullStatus):
        iframe = st.f.loop["iframe"]
        for probe in self.probes:
            if probe["iframe"] != iframe:
                continue
            st.f.set_outputs(self.name(), {"probe": probe})
            return

        st.f.set_outputs(self.name(), {"probe": None})

    def frame_proc(self, st: FullStatus):
        probe = st.f[self.name(), "probe"]
        if probe:
            probe["triggered"] = True

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())
