import pyvicar.tools.log as log
import pyvicar.tools.mpi as mpi
from pyvicar.tools.miscellaneous import Args
from pyvicar._format import Table
from .basics import FullStatus, PostJob
import numpy as np


# guaranteed any other jobs inside any frame_xxx call,
# st.f["loop"]["iframe"] is the iframe for this iteration
class Loop(PostJob):
    def __init__(self, nframes):
        self.n_frames_total = nframes
        self._ielem = 0

    def name(self) -> str:
        return "loop"

    def global_begin(self, st: FullStatus):
        iframes_local = list(mpi.dispatch(range(self.n_frames_total)))
        nframes_local = len(iframes_local)
        if self.n_frames_total == 0:
            raise ValueError(
                f"No inputs are given, dump file length 0, check dump output or case path"
            )
        st.g.set_outputs(
            self.name(),
            {
                "nframes": self.n_frames_total,
                "iframes_local": iframes_local,
                "nframes_local": nframes_local,
                "continue": nframes_local > 0,
                "progress": 0,
                "jobs_frameproc_time": [],
                "jobs_frameproc_dmib": [],
                "frameproc_init_mib": 0.0,
                "frameproc_count": 0,
            },
        )
        mpi.set_async()

    def global_end(self, st: FullStatus):
        loop = st.g.loop
        times = loop["jobs_frameproc_time"]
        deltas = loop["jobs_frameproc_dmib"]
        if mpi.is_mpi_env():
            comm = mpi.comm()
            mpi_api = mpi.get_mpi()
            comm.Allreduce(mpi_api.IN_PLACE, times, op=mpi_api.SUM)
            comm.Allreduce(mpi_api.IN_PLACE, deltas, op=mpi_api.SUM)
            for key in ("frameproc_init_mib", "frameproc_count"):
                loop[key] = comm.allreduce(loop[key], op=mpi_api.SUM)
        times /= loop["nframes"]
        if loop["frameproc_count"]:
            deltas /= loop["frameproc_count"]
            loop["frameproc_init_mib"] /= loop["frameproc_count"]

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


class Read(PostJob):
    def __init__(self, fields=None, markers=None, **kwargs):
        self.fields = fields
        self.markers = markers
        self.kwargs = Args.add_default(
            kwargs,
            {
                "read_fields_data": True,
                "read_markers_data": True,
                "time": None,
                "tmin": None,
                "tmax": None,
                "at_probes": [],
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

        if isinstance(self.kwargs["at_probes"], str):
            self.kwargs["at_probes"] = [self.kwargs["only_probes"]]

        if not isinstance(self.kwargs["at_probes"], list):
            raise TypeError(
                f"Expected a single or a list of probe job names in only_probes= argument, "
                f"got {self.kwargs['at_probes']}"
            )

        if self.kwargs["at_probes"]:
            self.atprobes = True
        else:
            self.atprobes = False

        if self.tclamp and self.kwargs["time"] is None:
            raise ValueError(
                f"Expected a nparray time= argument as the simulation time at tstep"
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

    def frame_proc(self, st: FullStatus):
        if self.tclamp:
            tmin = self.kwargs["tmin"]
            tmax = self.kwargs["tmax"]
            t = st.f[self.name(), "frame", "t"]
            if (tmin is not None and t < tmin) or (tmax is not None and t > tmax):
                st.f["loop", "skip"] = True
                return

        if self.atprobes:
            skip = True
            for probe_job in self.kwargs["at_probes"]:
                if st.f[probe_job, "probe"]:
                    skip = False
            if skip:
                st.f["loop", "skip"] = True
                return

        out = st.f.read
        if self.fields is not None and self.kwargs["read_fields_data"]:
            out["mesh"] = out["fields"].to_pyvista()
        if self.markers is not None and self.kwargs["read_markers_data"]:
            out["bodies"] = out["marker"].to_pyvista_multiblocks()

    def frame_end(self, st: FullStatus):
        st.f.clear_outputs(self.name())


class TimeProbe(PostJob):
    def __init__(self, header, *probes, **kwargs):
        self.header = header
        self.probes = [
            Args.add_default(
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
        self.kwargs = Args.add_default(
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
            mpi.comm().Allreduce(triggered, tmp, op=mpi.get_mpi().LOR)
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
