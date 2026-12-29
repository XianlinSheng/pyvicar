import numpy as np
from .trisurface import TriSurface
from pyvicar._datatype import Dataset2D


class CSplineTri:
    def __init__(self, frame_times, conn, coeff, n_segments, time, periodic, start_idx=1):
        self._frame_times = frame_times
        self._conn = conn
        # coeff[itrinode, ixyz, iseg, abcd]
        self._coeff = coeff
        self._n_segments = n_segments
        self._n_frames = n_segments + 1
        self._time = time
        self._periodic = periodic
        self._start_idx = start_idx

    @property
    def frame_times(self):
        return Dataset2D(self._frame_times.reshape((-1, 1)), self._start_idx)

    @property
    def conn(self):
        return Dataset2D(self._conn, self._start_idx)

    # used for formattable 2d table, order: last axis increases first
    # for ixyz in 3 {for itrinode in ntrinode {for iedge in nedge { [ixyz,itrinode,iedge] }}}
    @property
    def coeff(self):
        return Dataset2D(self._coeff.reshape((-1, 4)), self._start_idx)

    @property
    def frame_times_np(self):
        return self._frame_times

    @property
    def conn_np(self):
        return self._conn

    @property
    def coeff_np(self):
        return self._coeff

    @property
    def n_frames(self):
        return self._n_frames

    @property
    def n_segments(self):
        return self._n_segments

    @property
    def time(self):
        return self._time

    @property
    def periodic(self):
        return self._periodic

    @property
    def start_idx(self):
        return self._start_idx

    def at_time(self, t, start_idx=1):
        t = t % self._time
        iseg = np.searchsorted(self._frame_times, t, side="left") - 1
        dt = self._frame_times[iseg + 1] - self._frame_times[iseg]
        rel_t = (t % dt) / dt
        xyz = np.einsum(
            "ijk,k->ij",
            self._coeff[:, :, iseg, :],
            np.array([1, rel_t, rel_t**2, rel_t**3]),
        )

        return TriSurface(Dataset2D(xyz, start_idx), Dataset2D(self._conn, start_idx))

    # https://mathworld.wolfram.com/CubicSpline.html
    def from_periodic_tri(surfs, time, frame_times=None):
        start_idx = surfs[0].xyz.start_idx
        conn = surfs[0].conn.arr
        start_idx_check = [surf.xyz.start_idx == start_idx for surf in surfs]
        conn_start_idx_check = [surf.conn.start_idx == start_idx for surf in surfs]
        conn_check = [np.array_equal(surf.conn.arr, conn) for surf in surfs]

        if not all(start_idx_check):
            raise Exception(f"vertex start_idx not the same for all frames")

        if not all(conn_start_idx_check):
            raise Exception(f"connectivity array start_idx not eq vertex start_idx")

        if not all(conn_check):
            raise Exception(f"connectivity not the same for all frames")

        n_segments = len(surfs)

        if frame_times is None:
            frame_times = [time * frame_idx / n_segments for frame_idx in range(n_segments + 1)]

        if len(surfs) != len(frame_times) - 1:
            raise Exception(
                f"len of surfs {len(surfs)} should match with frame_times-1 {len(frame_times)}"
            )

        if frame_times[-1] != time:
            raise Exception(
                f"time of last frame {frame_times[-1]} should match duration {time}"
            )

        diag_l = np.diag(np.ones(n_segments - 1), k=-1)
        diag_d = np.diag(np.ones(n_segments))
        diag_u = np.diag(np.ones(n_segments - 1), k=-1)

        matrix = diag_l + diag_d + diag_u
        matrix[0, -1] = 1
        matrix[-1, 0] = 1

        looped_list = surfs[-1:] + surfs + surfs[0:1]
        looped_list = np.array([surf.xyz for surf in looped_list])

        def solve_one(itrinode, ixyz):
            # [nseg], start frame of the seg, include y0 at next cycle
            y = looped_list[1:-1, itrinode, ixyz]
            yp1 = looped_list[2:, itrinode, ixyz]
            ym1 = looped_list[:-2, itrinode, ixyz]

            # nnode eq
            b = 3 * (yp1 - ym1)
            derivatives = np.linalg.solve(matrix, b)

            derivatives = np.concatenate((derivatives, derivatives[0:1]), axis=0)

            # [nseg]
            # ai = yi, node yi is the start of edge ai
            a = y
            # bi = Di
            b = derivatives[:-1]
            # ci = 3*(y[i+1]-yi)-2Di-D[i+1]
            c = 3 * (yp1 - y) - 2 * derivatives[:-1] - derivatives[1:]
            # di = 2*(yi-y[i+1])+Di+D[i+1]
            d = 2 * (y - yp1) + derivatives[:-1] + derivatives[1:]

            return np.stack((a, b, c, d)).T

        ntrinode = surfs[0].n_points
        coeff = np.zeros((ntrinode, 3, n_segments, 4))

        for itrinode in range(ntrinode):
            for ixyz in range(3):
                coeff[itrinode, ixyz, :, :] = solve_one(itrinode, ixyz)

        return CSplineTri(np.array(frame_times), conn, coeff, n_segments, time, True, start_idx)
