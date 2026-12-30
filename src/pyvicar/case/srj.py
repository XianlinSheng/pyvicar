from pyvicar.config import ConfiguredGroup, DefField
import numpy as np
from pathlib import Path
from pyvicar._utilities.optional import Optional
from pyvicar._tree import Group
from pyvicar.file import Writable, lazy_open
from pyvicar._format import Kv1Formatter, DatasetFormatter
import pyvicar.tools.srj as srj
import pyvicar.tools.log as log


class Srj(ConfiguredGroup, Writable, Optional):
    n_omega = DefField(0)
    omegas = DefField(np.zeros((0, 1), dtype=float))

    def __init__(self, path, *, definition=None):
        self._definition = definition
        Group.__init__(self)
        Writable.__init__(self)
        Optional.__init__(self)
        self._path = Path(path)
        if self:
            self._init()

    def _init(self):
        self._f = lazy_open(self._path, "w")
        self._header_formatter = Kv1Formatter(self._f)
        self._array_formatter = DatasetFormatter(self._f)
        self._array_formatter.print_idx = False

        self._build_children(self._definition)

    def enable(self):
        if self:
            return
        Optional.enable(self)
        self._init()

    def write(self):
        if not self:
            raise Exception(f"SRJ is not active, call .enable() to enable it")

        self._header_formatter += self._children.n_omega
        self._header_formatter.write()

        self._array_formatter += self._children.omegas
        self._array_formatter.write()

        self._f.flush()

    def set_params(self, key=None, grid_n=None, db="./srj_db.h5", rdb="srj_rdb.h5"):
        if not self:
            raise Exception(f"SRJ is not active, call .enable() to enable it")

        if key is None:
            p = srj.preset36()
        else:
            p = read_params(key, grid_n, db, rdb)

        self.n_omega = p.n_omega
        self.omegas = p.omegas

    def set_chebyshev(self, n, kmin, kmax):
        if not self:
            raise Exception(f"SRJ is not active, call .enable() to enable it")

        self.n_omega = n
        i = np.arange(n)
        omegas = 2 / (
            (kmax + kmin) - (kmax - kmin) * np.cos(np.pi * (2 * i + 1) / (2 * n))
        )
        omegas = srj.rearrange_omegas(omegas, np.ones(n, dtype=int), n)
        self.omegas = omegas[:, np.newaxis]

    def set_jacobi(self):
        self.n_omega = 1
        self.omegas = np.array([[1]], dtype=float)


def read_params(key, grid_n, db, rdb):
    if not Path(rdb).exists():
        if not Path(db).exists():
            log.log_host("Generating Original SRJ DB")
            srj.generate_database(db)

        log.log_host("Generating Rearranged SRJ DB")
        srj.generate_rearranged_database(db, rdb, grid_n)

    return srj.read_rearranged_omegas(key, rdb)
