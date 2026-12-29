from pyvicar.tools.miscellaneous import Args
from .basics import ObjPath, FullStatus, PostJob


class IsoSurf(PostJob):
    def __init__(self, job_name, **kwargs):
        self.kwargs = Args.add_default(
            kwargs,
            {
                "mesh": ObjPath("read", "mesh"),
                "iso_field": "Q",
                "iso_value": 0.1,
                "cell_to_point": {"run": False, "inplace": True, "keep": True},
                "iso_kwargs": {},
            },
            recursive=True,
            inplace=True,
            throw_unused=True,
        )
        self.job_name = job_name

    def name(self) -> str:
        return self.job_name

    def global_begin(self, st: FullStatus):
        pass

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        mesh = st.f[self.kwargs["mesh"]]
        if self.kwargs["cell_to_point"]["run"]:
            mesh = mesh.cell_data_to_point_data(
                pass_cell_data=self.kwargs["cell_to_point"]["keep"]
            )
            if self.kwargs["cell_to_point"]["inplace"]:
                st.f[self.kwargs["mesh"]] = mesh

        iso = mesh.contour(
            isosurfaces=[self.kwargs["iso_value"]],
            scalars=self.kwargs["iso_field"],
            **self.kwargs["iso_kwargs"],
        )
        st.f.set_outputs(self.name(), {"mesh": iso})

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())


class Slice(PostJob):
    def __init__(self, job_name, **kwargs):
        self.kwargs = Args.add_default(
            kwargs,
            {
                "mesh": ObjPath("read", "mesh"),
                "origin": [None, None, None],
                "origin_f": None,
                "normal": "z",
                "clip": None,
                "slice_kwargs": {},
            },
            inplace=True,
            throw_unused=True,
        )
        self.job_name = job_name

    def name(self) -> str:
        return self.job_name

    def global_begin(self, st: FullStatus):
        if self.kwargs["origin_f"] is None:
            self.kwargs["origin_f"] = lambda *args: self.kwargs["origin"]

    def global_end(self, st: FullStatus):
        pass

    def frame_begin(self, st: FullStatus):
        pass

    def frame_proc(self, st: FullStatus):
        mesh = st.f[self.kwargs["mesh"]]

        origin = self.kwargs["origin_f"](
            None,
            st.f.loop["iframe"],
            st.f.read["fields"] if "fields" in st.f.read else None,
            st.f.read["marker"] if "marker" in st.f.read else None,
        )

        x1, x2, y1, y2, z1, z2 = mesh.bounds
        origin = Args.none_to_default(
            origin, [(x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2]
        )
        slice = mesh.slice(origin=origin, normal=self.kwargs["normal"])
        if self.kwargs["clip"] is not None:
            clip = Args.none_to_default(clip, [x1, x2, y1, y2, z1, z2])
            slice = slice.clip_box(clip, invert=False)
        st.f.set_outputs(self.name(), {"mesh": slice})

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())
