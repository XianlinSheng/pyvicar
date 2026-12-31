import json
import subprocess
from pathlib import Path
from copy import deepcopy

from pyvicar._tree import Group
from pyvicar.config import ConfiguredGroup, DefComponent, DefExtension, DefGroup
from pyvicar.file import Readable, Writable
from .canonical_body import CanonicalBody
from .definitions import DefRestart, DefReport
from .drag_lift import DragLiftList
from .dump import Dump
from .input import Input
from .job import Job
from .nonuniform_grid import NonuniformGrid
from .om2_edge import Om2Edge
from .post import Post
from .probe import Probe
from .srj import Srj
from .unstruc_surface import UnstrucSurface


class CasePathError(Exception):
    pass


class Case(ConfiguredGroup, Writable, Readable):
    from .case_setter import (
        set_inlet,
        set_re,
        set_tstep,
        set_partition_total,
        set_partition,
        stat_tstep,
        stat_viscosity,
        stat_partition,
    )
    from pyvicar.geometry.case_setter import (
        append_solid,
        append_solid_2d,
        append_membrane,
        append_membrane_2d,
        append_sphere,
        append_cyl_2d,
        append_plane,
        append_plane_2d,
        append_stl_solid,
        append_npz_solid_2d,
        append_csv_solid_2d,
        append_stl_membrane,
        append_npz_membrane_2d,
        append_csv_membrane_2d,
    )
    from pyvicar.grid.case_setter import (
        refine_grid,
        uniform_grid_n,
        uniform_grid_dx,
        grid_2d,
        apply_grid_model,
        create_grid,
    )
    from pyvicar.grid.previewer import (
        show_grid,
        stat_grid,
    )
    from pyvicar.tools.post.case_setter import (
        create_matplotlib_fig,
        create_json_dict,
        create_csv_dataframe,
    )

    input = DefGroup(Input, argument=lambda c: c.path / "input.dat")
    probe = DefGroup(Probe, argument=lambda c: c.path / "probe_in.dat")
    canonical_body = DefGroup(
        CanonicalBody,
        allowed=("modify_group", "new_group"),
        argument=lambda c: c.path / "canonical_body_in.dat",
    )
    unstruc_surface = DefGroup(
        UnstrucSurface, argument=lambda c: c.path / "unstruc_surface_in.dat"
    )
    srj = DefGroup(Srj, argument=lambda c: c.path / "SRJ_params_in.dat")
    om2edge = DefGroup(Om2Edge, argument=lambda c: c.path / "open_membrane_edge_in.dat")
    xgrid = DefGroup(NonuniformGrid, argument=lambda c: c.path / "xgrid.dat")
    ygrid = DefGroup(NonuniformGrid, argument=lambda c: c.path / "ygrid.dat")
    zgrid = DefGroup(NonuniformGrid, argument=lambda c: c.path / "zgrid.dat")
    job = DefGroup(Job, argument=lambda c: c)
    draglift = DefComponent(DragLiftList)
    dump = DefComponent(Dump)
    restart = DefRestart()
    report = DefReport()
    post = DefGroup(Post, argument=lambda c: c)
    misc = DefExtension(argument=lambda c: c)
    _profile = {}
    _case_definition = None

    def __init__(self, path="."):
        Group.__init__(self)
        self._path = Path(path)
        self._config = deepcopy(self._profile)
        self._build_children(type(self)._case_definition)

    @property
    def path(self):
        return self._path

    @property
    def name(self):
        return self.path.name

    @property
    def nproc(self):
        return self.input.parallel.npx.value * self.input.parallel.npy.value

    @property
    def config(self):
        return self._config

    @property
    def config_json(self):
        return json.dumps(self.config, indent=2, default=str)

    def mkdir_all(self):
        self.path.mkdir(exist_ok=True)
        for name in ("ProcLog", "Restart", "FieldsFiles", "MarkerFiles"):
            (self.path / name).mkdir(exist_ok=True)

    def write(self):
        self.input._validate_2d_bc()
        self.mkdir_all()
        self.input.write()
        self.probe.write()
        self.canonical_body.write()
        for component in (
            self.unstruc_surface,
            self.srj,
            self.om2edge,
            self.xgrid,
            self.ygrid,
            self.zgrid,
            self.job,
        ):
            if component:
                component.write()
        if self.misc and hasattr(self.misc, "write"):
            self.misc.write()

    def read(self):
        if not self.path.exists():
            raise CasePathError(
                f"Attempted to read a case whose path does not exist: {self.path}"
            )
        for component in (
            self.draglift,
            self.dump,
            self.restart,
            self.report,
            self.post,
        ):
            component.read()
        if self.misc and hasattr(self.misc, "read"):
            self.misc.read()

    def mpirun(self, np=None, outfile=None):
        count = self.nproc if np is None else np
        command = ["mpirun", "-np", str(count), self.runpath]
        if outfile is None:
            subprocess.run(command, cwd=self.path, check=True)
        else:
            with (self.path / outfile).open("w") as stream:
                subprocess.run(command, cwd=self.path, stdout=stream, check=True)

    def bash(self):
        subprocess.run(["bash", "job"], cwd=self.path, check=True)

    def sbatch(self):
        subprocess.run(["sbatch", "job"], cwd=self.path, check=True)


Case._case_definition = DefGroup(Case)
