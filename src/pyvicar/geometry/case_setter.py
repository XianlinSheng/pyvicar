import sys

import numpy as np
import pandas as pd
from pyvicar.geometry.presets import (
    create_sphere,
    create_cyl_2d,
    create_plane,
    create_plane_2d,
)
from pyvicar.geometry.spanned_2dcurve import Spanned2DCurve
from pyvicar.geometry.trisurface import TriSurface


# Released ViCar3D add-ons import append_membrane from the former submodule.
sys.modules[__name__ + ".common"] = sys.modules[__name__]


# pass mesh=None if no surf data is needed (no example for solid, but possible for the memb below)
def append_solid(case, mesh=None):
    case.input.ib.i_ib = True

    if mesh is None:
        n_points = 0
        n_elements = 0
    else:
        n_points = mesh.xyz.shape[0]
        n_elements = mesh.conn.shape[0]

    nmemb = case.canonical_body.n_body_membrane.value
    if nmemb > 0:
        raise RuntimeError(
            f"Solid needs to be placed before all membranes, got existing {nmemb} membrane(s) already"
        )

    case.canonical_body.n_body = case.canonical_body.n_body.value + 1
    case.canonical_body.n_body_solid = case.canonical_body.n_body_solid.value + 1
    body = case.canonical_body.bodies.append_new()
    body.general.body_type = "unstruc"
    body.general.n_points = n_points
    body.general.n_elements = n_elements

    if not case.unstruc_surface:
        case.unstruc_surface.enable()

    surf = case.unstruc_surface.surfaces.append_new()
    surf.n_points = n_points
    surf.n_elements = n_elements
    if mesh is not None:
        surf.xyz = mesh.xyz
        surf.conn = mesh.conn

    return body, surf


# solid is a closed loop, so default cycled
def append_solid_2d(case, curv, cycled=True):
    nz = case.input.domain.nz.value
    zout = case.input.domain.zout.value
    dz = zout / (nz - 1)

    mesh = Spanned2DCurve.from_2d_xy(curv, nz, dz, cycled=cycled)

    body, surf = append_solid(case, mesh)
    body.general.body_dim = 2

    return body, surf


# pass mesh=None if no surf data is needed, like IB2 type membrane
def append_membrane(case, mesh=None, closed=False):
    case.input.ib.i_ib = True

    if mesh is None:
        n_points = 0
        n_elements = 0
    else:
        n_points = mesh.xyz.shape[0]
        n_elements = mesh.conn.shape[0]

    case.canonical_body.n_body = case.canonical_body.n_body.value + 1
    case.canonical_body.n_body_membrane = case.canonical_body.n_body_membrane.value + 1
    body = case.canonical_body.bodies.append_new()
    body.general.body_type = "unstruc"
    body.general.membrane_type = "closed" if closed else "open"
    body.general.n_points = n_points
    body.general.n_elements = n_elements

    if not case.unstruc_surface:
        case.unstruc_surface.enable()

    surf = case.unstruc_surface.surfaces.append_new()
    surf.n_points = n_points
    surf.n_elements = n_elements
    if mesh is not None:
        surf.xyz = mesh.xyz
        surf.conn = mesh.conn

    return body, surf


# membrane is generally open, so default non-cycled
def append_membrane_2d(case, curv, cycled=False):
    nz = case.input.domain.nz.value
    zout = case.input.domain.zout.value
    dz = zout / (nz - 1)

    mesh = Spanned2DCurve.from_2d_xy(curv, nz, dz, cycled=cycled)

    body, surf = append_membrane(case, mesh, closed=cycled)
    body.general.body_dim = 2

    if not cycled:
        if not case.om2edge:
            case.om2edge.enable()

        om2e = case.om2edge.om2s.append_new()
        om2e.n_edge_point = nz * 2
        iz = np.arange(nz)
        ns = mesh.n_points_2d
        idx1 = iz * ns
        idx2 = (iz + 1) * ns - 1
        om2e.edge_points = np.stack([idx1, idx2]).T.reshape((nz * 2, 1)) + 1

        return body, surf, om2e
    else:
        return body, surf, None


def append_sphere(case, r, dx, xyz):
    """
    add a sphere as solid 3d body
    """
    mesh = create_sphere(r, dx, xyz)
    return append_solid(case, mesh)


def append_cyl_2d(case, r, dx, xy):
    curv = create_cyl_2d(r, dx, xy)
    return append_solid_2d(case, curv)


def append_plane(c, uxyz, vxyz, dx, xyz0=None):
    mesh = create_plane(uxyz, vxyz, dx, xyz0)
    return append_membrane(c, mesh)


def append_plane_2d(c, vec, dx, xy0=None):
    mesh = create_plane_2d(vec, dx, xy0)
    return append_membrane_2d(c, mesh)


def append_stl_solid(case, file, xyz=None):
    mesh = TriSurface.from_stl(file)
    if xyz is not None:
        mesh.xyz.arr += np.array(xyz)
    return append_solid(case, mesh)


def append_csv_solid_2d(case, file, xy=None):
    csv = pd.read_csv(file)

    x = csv["x"].to_numpy()
    y = csv["y"].to_numpy()
    curv = np.hstack((x[:, np.newaxis], y[:, np.newaxis]))

    if xy is not None:
        curv += np.array(xy)[np.newaxis, :]
    return append_solid_2d(case, curv)


def append_npz_solid_2d(case, file, xy=None):
    curv = np.load(file)["xy"]
    if xy is not None:
        curv += np.array(xy)[np.newaxis, :]
    return append_solid_2d(case, curv)


def append_stl_membrane(case, file, xyz=None, closed=False):
    mesh = TriSurface.from_stl(file)
    if xyz is not None:
        mesh.xyz.arr += np.array(xyz)
    return append_membrane(case, mesh, closed=closed)


def append_csv_membrane_2d(case, file, xy=None, cycled=False):
    csv = pd.read_csv(file)

    x = csv["x"].to_numpy()
    y = csv["y"].to_numpy()
    curv = np.hstack((x[:, np.newaxis], y[:, np.newaxis]))

    if xy is not None:
        curv += np.array(xy)[np.newaxis, :]
    return append_membrane_2d(case, curv, cycled=cycled)


def append_npz_membrane_2d(case, file, xy=None, cycled=False):
    curv = np.load(file)["xy"]
    if xy is not None:
        curv += np.array(xy)[np.newaxis, :]
    return append_membrane_2d(case, curv, cycled=cycled)
