import pyvicar.tools.log as log
import pyvicar.tools.mpi as mpi
import pyvicar.tools.post.dump.labels as lb
from pyvicar._format import Table
from pyvicar.tools.miscellaneous import Args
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

# PYVISTA REQUIRED


class Plot(PostJob):
    def __init__(self, case, *configs, **kwargs):
        for config in configs:
            Args.add_default(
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
        self.kwargs = Args.add_default(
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
                    comp_name = field.full_name()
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
        self.kwargs = Args.add_default(
            kwargs,
            {
                "create_video": True,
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
        if self.kwargs["create_video"]:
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
        self.kwargs = Args.add_default(
            kwargs,
            {
                "create_video": True,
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
        if self.kwargs["create_video"]:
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
    def __init__(self, case, anim, probe, **kwargs):
        self.case = case
        self.anim = anim
        self.probe = probe
        self.kwargs = Args.add_default(
            kwargs,
            {
                "suffix_f": lambda probedict: f"_{probedict['label']}",
            },
            inplace=True,
            throw_unused=True,
        )

    def name(self) -> str:
        return f"snapshot({self.anim}@{self.probe})"

    def global_begin(self, st: FullStatus):
        self.case.post.enable()
        self.case.post.animations.read()
        self.case.post.reports.enable()
        a = self.case.post.animations.get_or_create(self.anim)
        if self.probe not in st.g.jobs():
            raise RuntimeError(
                f"The specified probe job {self.probe} does not exist "
                f"when this job is called, has {st.g.jobs()}"
            )
        st.g.set_outputs(self.name(), {"anim": a})

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        probe = st.f[self.probe, "probe"]
        if not probe:
            return

        a = st.g[self.name(), "anim"]
        iframe = st.f.loop["iframe"]
        suffix = self.kwargs["suffix_f"](probe)
        # use direct path to avoid .read mpi sync issues
        path = a.frames.path / f"{self.anim}.{iframe}.png"
        out_name = f"{self.anim}{suffix}.png"
        out_path = self.case.post.reports.path / out_name
        shutil.copy(path, out_path)

    def frame_end(self, st: FullStatus):
        pass
