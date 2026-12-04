import pyvicar.tools.log as log
import pyvicar.tools.mpi as mpi
import pyvicar.tools.post.dump.labels as lb
from pyvicar._format import Table
from pyvicar.tools.miscellaneous import args
from pyvicar.tools.post.dump.preprocesses.conversions import resolution_to_size
from .basics import (
    ObjPath,
    FullStatus,
    PostJob,
    bcast_if_multiblock,
)
import shutil
import numpy as np
import pyvista as pv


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
