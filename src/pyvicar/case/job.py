from io import StringIO
from math import ceil
from pathlib import Path
from shlex import quote

from pyvicar._utilities.optional import Optional
from pyvicar._tree import Group, Field
from pyvicar.file import Writable
from pyvicar.tools.miscellaneous import args


class Job(Group, Writable, Optional):
    def __init__(self, case, path, config={}):
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)

        config = args.add_default(
            config,
            {
                "ntasks": {"default": 48},
                "partition": {"default": "parallel"},
                "gres": {"default": []},
                "qos": {"default": ""},
            },
            recursive=True,
        )
        self._config = config

        self._case = case
        self._path = Path(path)
        if self:
            self._init()

    def _init(self):
        self._children.partition = Field(
            "partition", self._config["partition"]["default"]
        )
        self._children.time = Field("time", "2-00:00:00")
        tasks = self._config["ntasks"]["default"]
        if tasks <= 0:
            raise ValueError("Default tasks per node must be positive")
        self._children.nodes = Field("nodes", max(1, ceil(self.case.nproc / tasks)))
        self._children.ntasksPerNode = Field("ntasksPerNode", tasks)
        self._children.gres = Field("gres", self._config["gres"]["default"])
        self._children.qos = Field("qos", self._config["qos"]["default"])
        self._children.account = Field("account", "jsmith01")

        self._children.output = Field("output", "log.out")
        self._children.error = Field("error", "log.err")
        self._children.flags = Field("flags", [])

        self._children.condaDeactivate = Field(
            "condaDeactivate",
            True,
            "add conda deactivate block in job file before mpirun",
        )

        self._finalize_init()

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
        if self.ntasksPerNode.value <= 0 or self.nodes.value <= 0:
            raise ValueError("nodes and ntasksPerNode must be positive")
        if not hasattr(self.case, "runpath"):
            raise RuntimeError("Use pyvicar.import_case() to write a solver job")

        name = self.case.name or self.case.path.resolve().name
        f = StringIO()

        f.write(f"#!/bin/bash\n")
        f.write(f"#SBATCH --job-name='{name}'\n")
        f.write(f"#SBATCH --partition={self._children.partition}\n")
        f.write(f"#SBATCH --time={self._children.time}\n")
        f.write(f"#SBATCH --nodes={self._children.nodes}\n")
        f.write(f"#SBATCH --ntasks-per-node={self._children.ntasksPerNode}\n")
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
        if self._children.condaDeactivate.value:
            f.write(f'source "$(conda info --base)/etc/profile.d/conda.sh"\n')
            f.write(f'while [[ -n "$CONDA_SHLVL" && "$CONDA_SHLVL" -gt 0 ]]; do\n')
            f.write(f"    conda deactivate\n")
            f.write(f"done\n")
        f.write("module purge\n")
        f.write(f"module use {quote(str(self.case.installs.modulefiles))}\n")
        f.write(f"module load {quote('vicar3d/' + self.case.installs.version)}\n")
        f.write(f"\nmpirun -np {self.case.nproc} {quote(str(self.case.runpath))}\n")
        self._path.write_text(f.getvalue())
