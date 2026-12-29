import numpy as np
from pyvicar._datatype import Dataset2D
from .trisurface import TriSurface


class Spanned2DCurve(TriSurface):
    def __init__(
        self,
        xyz: Dataset2D,
        conn: Dataset2D,  # point idx starts from 0
        n_points_2d: int,  # n points as a curve
        n_segments_2d: int,  # n segments as a curve
        n_triangles_per_layer: int,  # n triangles in one spanned layer
        n_layers: int,
        nz: int,  # nz = n layers + 1 (one layer is between two z levels)
        cycled: bool,
    ):

        TriSurface.__init__(self, xyz, conn)
        self._n_points_2d = n_points_2d
        self._n_segments_2d = n_segments_2d
        self._n_triangles_per_layer = n_triangles_per_layer
        self._n_layers = n_layers
        self._nz = nz
        self._cycled = cycled

    @property
    def n_points_2d(self):
        return self._n_points_2d

    @property
    def n_segments_2d(self):
        return self._n_segments_2d

    @property
    def n_triangles_per_layer(self):
        return self._n_triangles_per_layer

    @property
    def n_layers(self):
        return self._n_layers

    @property
    def nz(self):
        return self._nz

    @property
    def cycled(self):
        return self._cycled

    def from_2d_xy(
        xy: np.ndarray, nz: int, dz: float, cycled: bool = False, start_idx: int = 1
    ):
        if np.issubdtype(xy.dtype, np.integer):
            xy = np.array(xy, dtype=float)

        if not np.issubdtype(xy.dtype, np.floating):
            raise TypeError(
                f"Expected floatable (int/float) dtype for xy list, but encountered {repr(xy)}"
            )

        if len(xy.shape) != 2 or xy.shape[1] != 2:
            raise ValueError(
                f"Expected n*2 shape for xy2 list, but encountered {xy.shape}"
            )

        n_points = xy.shape[0]
        nseg = n_points if cycled else n_points - 1

        zs = []
        for zi in range(nz):
            z = zi * dz
            zs.append(np.ones(xy.shape[0]) * z)
        zs = np.concatenate(zs)
        # repeat xy for nz times
        xys = np.tile(xy, (nz, 1))
        xyzs = np.concatenate((xys, zs[:, np.newaxis]), axis=1)

        n_layers = nz - 1
        n_triangles_per_layer = nseg * 2

        # construct one layer first
        conn = np.zeros((n_triangles_per_layer, 3), dtype=int)

        #  ...  ... + zi * n_points
        #   v    v
        # D +----+ C
        #   |\   |
        #   | \  |
        #   |  \ |
        #   |   \|
        # A +----+ B
        #   ^    ^
        #   i   i+1

        lower_start = np.arange(n_points - 1, dtype=int)
        lower_end = np.arange(1, n_points, dtype=int)
        if cycled:
            lower_start = np.concatenate([lower_start, np.array([n_points - 1])], dtype=int)
            lower_end = np.concatenate([lower_end, np.array([0])], dtype=int)

        upper_end = lower_end + n_points
        upper_start = lower_start + n_points

        # first node for tris
        conn[0::2, 0] = lower_start
        conn[1::2, 0] = lower_end

        # second node for tris
        conn[0::2, 1] = lower_end
        conn[1::2, 1] = upper_end

        # third node for tris
        conn[0::2, 2] = upper_start
        conn[1::2, 2] = upper_start

        # repeat and offset for the remaining layers
        conns = []
        for zi in range(nz - 1):
            conns.append(conn + n_points * zi)

        conns = np.vstack(conns)

        conns += start_idx

        return Spanned2DCurve(
            xyz=Dataset2D(xyzs, start_idx=start_idx),
            conn=Dataset2D(conns, start_idx=start_idx),
            n_points_2d=n_points,
            n_segments_2d=nseg,
            n_triangles_per_layer=n_triangles_per_layer,
            n_layers=n_layers,
            nz=nz,
            cycled=cycled,
        )
