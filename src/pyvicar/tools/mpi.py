import os
from collections.abc import Iterable, Sequence
from itertools import product
from enum import Enum
from datetime import timedelta
from pyvicar.tools.miscellaneous import split_into_n


class MpiEnvError(RuntimeError):
    def __init__(self, msg):
        self.msg = msg

    def __bool__(self):
        return False

    def __str__(self):
        return self.msg


if any(
    k in os.environ
    for k in (
        "PMI_RANK",
        "PMIX_RANK",
        "OMPI_COMM_WORLD_RANK",
        "MV2_COMM_WORLD_RANK",
    )
):
    _is_mpi_env = True
else:
    _is_mpi_env = MpiEnvError(
        "MPI Env not present, run python using mpirun -np x python script.py"
    )


def is_mpi_env():
    return _is_mpi_env


def check_mpi_env():
    if not _is_mpi_env:
        raise _is_mpi_env


if _is_mpi_env:
    from mpi4py import MPI as _mpi

    _comm = _mpi.COMM_WORLD
    _rank = _comm.Get_rank()
    _size = _comm.Get_size()
    _is_host = _rank == 0
else:
    _rank = 0
    _size = 1
    _is_host = True


def wtime():
    if _is_mpi_env:
        return _mpi.Wtime()
    else:
        import time

        return time.time()


def rss_mib():
    """Current process resident memory in MiB, or NaN without Linux procfs."""
    try:
        with open("/proc/self/statm") as status:
            pages = int(status.read().split()[1])
        return pages * os.sysconf("SC_PAGE_SIZE") / 1024**2
    except OSError:
        return float("nan")


_start_time = wtime()


def barrier():
    if _is_mpi_env:
        return _comm.Barrier()


class ParallelMode(Enum):
    sync = 0
    async_ = 1


_parallel_mode = ParallelMode.sync


def comm():
    check_mpi_env()
    return _comm


def get_mpi():
    check_mpi_env()
    return _mpi


def rank():
    return _rank


def size():
    return _size


def is_host():
    return _is_host


def parallel_mode():
    return _parallel_mode


def set_sync():
    global _parallel_mode
    _parallel_mode = ParallelMode.sync
    barrier()


def set_async():
    global _parallel_mode
    barrier()
    _parallel_mode = ParallelMode.async_


def is_sync():
    return _parallel_mode == ParallelMode.sync


def is_async():
    return _parallel_mode == ParallelMode.async_


def is_synchost_or_async():
    return (
        _parallel_mode == ParallelMode.sync
        and _rank == 0
        or _parallel_mode == ParallelMode.async_
    )


def barrier_or_async():
    if _parallel_mode == ParallelMode.sync:
        barrier()


def dispatch_sequence(list_obj: Sequence, start_idx=0):
    # calculate the elements and dispatch views to each processor
    if _rank == 0:
        nelems = split_into_n(len(list_obj), _size)
        # reverse is used to relieve proc 0
        nelems.reverse()

        views = []
        ptr = start_idx
        for nelem in nelems:
            view = MpiView(ptr, ptr + nelem, start_idx)
            views.append(view)
            ptr += nelem

        # dispatch views
        for i in range(_size):
            if i == 0:
                view = views[0]
                view.set_parent(list_obj)
            else:
                _comm.send(views[i], dest=i, tag=i)
    else:
        view = _comm.recv(source=0, tag=_rank)
        view.set_parent(list_obj)

    return view


# dispatch an Iterable, first create indexed list as its parent
def dispatch(list_obj: Iterable):
    # refer to a list, so start_idx must = 0
    return dispatch_sequence(list(list_obj), 0)


def prod_and_dispatch(*args):
    return dispatch(product(*args))


class MpiView(Iterable):
    # start stop are based on VTKList offsetted index
    def __init__(self, start, stop, start_idx=1):
        self._parent = None
        self._start = start
        self._stop = stop
        self._start_idx = start_idx

    @property
    def parent(self):
        return self._parent

    @property
    def start(self):
        return self._start

    @property
    def stop(self):
        return self._stop

    @property
    def n_frames(self):
        """Number of frames assigned to this rank."""
        return self._stop - self._start

    @property
    def start_idx(self):
        return self._start_idx

    def set_parent(self, parent):
        self._parent = parent

    def __iter__(self):
        return iter(self._parent[self._start : self._stop])

    def __repr__(self):
        return f"MpiView({self._parent.__class__.__name__}[{self._start} : {self._stop}] @ Proc {_rank})"


def elapsed_time():
    barrier()
    end_time = wtime()
    return end_time - _start_time


def print_elapsed_time(banner="-"):
    etime = elapsed_time()
    if is_host():
        msg = f"Total elapsed time: {str(timedelta(seconds=etime))}"
        banner = "".join([banner] * len(msg))
        print(f"\n{banner}\n{msg}\n{banner}\n")


def print_host(*args, **kwargs):
    if is_host():
        print(*args, **kwargs)
