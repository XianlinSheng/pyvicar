from io import StringIO
from math import ceil
from pathlib import Path
from shlex import quote

from pyvicar._utilities.optional import Optional
from pyvicar.config import ConfiguredGroup, DefField, DefGroup
from pyvicar._tree import Group
from pyvicar.file import Writable


class Job(ConfiguredGroup, Writable, Optional):
    partition = DefField("parallel")
    time = DefField("2-00:00:00")
    ntasks_per_node = DefField(48, positive=True)
    nodes = DefField(1, positive=True)
    gres = DefField([])
    qos = DefField("")
    account = DefField("jsmith01")
    output = DefField("log.out")
    error = DefField("log.err")
    flags = DefField([])
    conda_deactivate = DefField(True)

    def __init__(self, case, path=None, *, definition=None):
        Group.__init__(self)
        Optional.__init__(self)
        self._case = case
        self._path = Path(path) if path else case.path / "job"
        self._definition = definition or DefGroup(type(self))

    def _init(self):
        self._build_children(self._definition)
        if self._definition.children["nodes"] is Job.nodes:
            self.nodes = max(1, ceil(self.case.nproc / self.ntasks_per_node.value))

    @property
    def case(self):
        return self._case

    def enable(self):
        if self:
            return
        Optional.enable(self)
        self._init()

    def write(self):
        if not self:
            raise Exception(f"The object is not active, call .enable() to enable it")

        if not self.output.value.strip() or not self.error.value.strip():
            raise ValueError("Both job.output and job.error require a log path")
        if self.ntasks_per_node.value <= 0 or self.nodes.value <= 0:
            raise ValueError("nodes and ntasks_per_node must be positive")
        if not hasattr(self.case, "runpath"):
            raise RuntimeError("Use pyvicar.import_case() to write a solver job")

        name = self.case.name or self.case.path.resolve().name
        f = StringIO()

        f.write(f"#!/bin/bash\n")
        f.write(f"#SBATCH --job-name='{name}'\n")
        f.write(f"#SBATCH --partition={self._children.partition}\n")
        f.write(f"#SBATCH --time={self._children.time}\n")
        f.write(f"#SBATCH --nodes={self._children.nodes}\n")
        f.write(f"#SBATCH --ntasks-per-node={self._children.ntasks_per_node}\n")
        if self._children.gres.value:
            f.write(f"#SBATCH --gres={','.join(self._children.gres)}\n")
        if self._children.qos.value:
            f.write(f"#SBATCH --qos={self._children.qos}\n")
        f.write(f"#SBATCH --account={self._children.account}\n")
        f.write(f"#SBATCH --output={self.output}\n")
        f.write(f"#SBATCH --error={self.error}\n")
        if self._children.flags.value:
            for flag in self._children.flags.value:
                f.write(f"#SBATCH {flag}\n")
        f.write(f"\n")
        f.write(f"# Here starts script\n")
        if self._children.conda_deactivate.value:
            f.write(f'source "$(conda info --base)/etc/profile.d/conda.sh"\n')
            f.write(f'while [[ -n "$CONDA_SHLVL" && "$CONDA_SHLVL" -gt 0 ]]; do\n')
            f.write(f"    conda deactivate\n")
            f.write(f"done\n")
        f.write("module purge\n")
        f.write(f"module use {quote(str(self.case.installs.modulefiles))}\n")
        f.write(f"module load {quote('vicar3d/' + self.case.installs.version)}\n")
        f.write(f"\nmpirun -np {self.case.nproc} {quote(str(self.case.runpath))}\n")
        self._path.write_text(f.getvalue())
