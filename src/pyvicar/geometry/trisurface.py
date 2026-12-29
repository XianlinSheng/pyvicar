import numpy as np
import trimesh
from pyvicar._datatype import Dataset2D

# PYVISTA OPTIONALLY INVOLVED


class TriSurface:
    def __init__(self, xyz: Dataset2D, conn: Dataset2D):
        self._xyz = xyz
        self._conn = conn
        self._n_points = xyz.shape[0]
        self._n_elements = conn.shape[0]

    @property
    def xyz(self):
        return self._xyz

    @property
    def conn(self):
        return self._conn

    @property
    def n_points(self):
        return self._n_points

    @property
    def n_elements(self):
        return self._n_elements

    @property
    def start_idx(self):
        return self._xyz.start_idx

    def copy(self):
        return TriSurface(self._xyz.copy(), self._conn.copy())

    def translate(self, dxyz):
        self._xyz.arr += np.array(dxyz)
        return self

    def show(self):
        self.to_pyvista().plot(show_edges=True, color="lightblue")

    def to_pyvista(self):
        points = self._xyz.arr
        faces = self._conn.arr - self._conn.start_idx

        # pyvista takes: [3, i0, i1, i2, 3, i0, i1, i2, ...]
        faces_pv = np.hstack([np.full((faces.shape[0], 1), 3), faces]).ravel()

        import pyvista as pv

        return pv.PolyData(points, faces_pv)

    def to_trimesh(self):
        return trimesh.Trimesh(
            vertices=self._xyz.arr, faces=(self._conn.arr - self._xyz.start_idx)
        )

    def to_numpy(self, to_start_idx: int = 0):
        return self._xyz.arr, self._conn.arr + (to_start_idx - self._xyz.start_idx)

    def to_stl(self, filename):
        self.to_trimesh().export(f"{filename}.stl")

    def to_obj(self, filename):
        self.to_trimesh().export(f"{filename}.obj")

    def from_xyz_conn(
        xyz: np.ndarray, conn: np.ndarray, from_start_idx: int = 0, to_start_idx: int = 1
    ):
        if np.issubdtype(xyz.dtype, np.integer):
            xyz = np.array(xyz, dtype=float)

        if not np.issubdtype(xyz.dtype, np.floating):
            raise TypeError(
                f"Expected floatable (int/float) dtype for xyz list, but encountered {repr(xyz)}"
            )

        if not np.issubdtype(conn.dtype, np.integer):
            raise TypeError(
                f"Expected integer for conn list, but encountered {repr(conn)}"
            )

        if len(xyz.shape) != 2 or xyz.shape[1] != 3:
            raise ValueError(
                f"Expected n*3 shape for xyz list, but encountered {xyz.shape}"
            )

        if len(conn.shape) != 2 or conn.shape[1] != 3:
            raise ValueError(
                f"Expected n*3 shape for conn list, but encountered {conn.shape}"
            )

        pimin = np.min(conn)
        pimax = np.max(conn)
        if pimin < from_start_idx or pimax > from_start_idx + xyz.shape[0]:
            raise ValueError(
                f"Referred to a point out of index: xyz defines indexes [{from_start_idx}, {from_start_idx + xyz.shape[0] - 1}], but referred range is [{pimin}, {pimax}]"
            )

        conn += to_start_idx - from_start_idx

        return TriSurface(
            xyz=Dataset2D(xyz, start_idx=to_start_idx),
            conn=Dataset2D(conn, start_idx=to_start_idx),
        )

    @classmethod
    def from_stl(cls, path, start_idx=1):
        return cls.from_file(path, start_idx=start_idx)

    @classmethod
    def from_obj(cls, path, start_idx=1):
        return cls.from_file(path, start_idx=start_idx)

    @classmethod
    def from_file(cls, path, start_idx=1):
        mesh = trimesh.load(path)
        mesh.merge_vertices()
        return TriSurface(
            Dataset2D(mesh.vertices, start_idx=start_idx),
            Dataset2D(mesh.faces + start_idx, start_idx=start_idx),
        )

    def from_npz(path, from_start_idx=0, to_start_idx=1):
        data = np.load(path)
        return TriSurface.from_xyz_conn(
            data["xyz"], data["conn"], from_start_idx, to_start_idx
        )

    def from_unstruc(surf):
        return TriSurface.from_xyz_conn(
            surf.xyz.value.arr,
            surf.conn.value.arr,
            surf.xyz.value.start_idx,
            surf.xyz.value.start_idx,
        )
