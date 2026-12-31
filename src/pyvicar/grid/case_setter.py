import numpy as np
import math
from pyvicar.grid.segment import Segment, connect_segs
import pyvicar.tools.log as log
from pyvicar.grid.grid_model import GridModel


def refine_grid(
    case,
    dir,
    keypoints,
    dx,
    lgrow=1.05,
    rgrow=1.05,
    smooth_iter=10,
    resample_n="prime_comb",
    prime_comb=[2, 3],
):
    dir = dir.lower()
    if len(keypoints) != 3:
        raise Exception(
            f"Expected keys have 3 elements: [x1, x2, xout], but encountered {keypoints}"
        )
    k1, k2, l = keypoints

    x2 = Segment.uniform_dx(k1, k2, dx)
    segs = [x2]
    if k1 > 0:
        x1 = x2.grow_toward_left(0, lgrow)
        x1.smooth(lslope=x1.lslope(), rslope=x2.lslope(), iter=smooth_iter)
        segs = [x1] + segs
    if k2 < l:
        x3 = x2.grow_toward_right(l, rgrow)
        x3.smooth(lslope=x2.rslope(), rslope=x3.rslope(), iter=smooth_iter)
        segs = segs + [x3]
    x = connect_segs(segs)

    if isinstance(resample_n, str):
        match resample_n.lower():
            case "none":
                pass
            case "prime_comb":
                x.resample(prime_comb=prime_comb)
    elif isinstance(resample_n, int):
        x.resample(resample_n)
    else:
        raise Exception(
            f"Expect resample_n to be either int or string in ['none', 'prime_comb'], but encountered {type(resample_n)} {resample_n}"
        )

    grid = getattr(case, f"{dir}grid")
    if not grid:
        grid.enable()
    grid.nodes = x.grid[:, np.newaxis]

    setattr(case.input.domain, f"{dir}grid_unif", "nonuniform")
    setattr(case.input.domain, f"n{dir}", x.n_points)
    setattr(case.input.domain, f"{dir}out", x.end)


def uniform_grid_n(case, dir, l, n):
    dir = dir.lower()
    setattr(case.input.domain, f"{dir}grid_unif", "uniform")
    setattr(case.input.domain, f"n{dir}", n)
    setattr(case.input.domain, f"{dir}out", l)


def uniform_grid_dx(case, dir, l, dx):
    uniform_grid_n(case, dir, l, l // dx + 1)


def grid_2d(case, dz):
    """Set the planar grid and reset both z velocity faces to symmetry."""
    dz = clean_number(dz, sig_digits=2)
    case.input.domain.n_dim = 2
    case.input.domain.zgrid_unif = "uniform"
    case.input.domain.nz = 3
    case.input.domain.zout = dz * 2
    case.input.bc.z1.bcz1 = "symmetry"
    case.input.bc.z2.bcz2 = "symmetry"


def apply_grid_model(c, gm, dx):
    log.log(f"Apply Grid Model: {gm}")
    log.log(f"Apply Grid Model: Emplacement center: {gm.center}")
    log.log(f"Apply Grid Model: Spacing dx = {dx}, L0 / dx = {gm.l0 / dx}")

    doml = gm.l0 * gm.doml
    refl = gm.l0 * gm.refl
    cent = doml[:, 0]
    front = cent - refl[:, 0]
    back = cent + refl[:, 1]
    out = cent + doml[:, 1]

    def kp(i):
        return [front[i], back[i], out[i]]

    refine_grid(c, "x", kp(0), dx, gm.grow[0, 0], gm.grow[0, 1], **gm.refine_kwargs)
    refine_grid(c, "y", kp(1), dx, gm.grow[1, 0], gm.grow[1, 1], **gm.refine_kwargs)
    if gm.dim2:
        grid_2d(c, dx)
    else:
        refine_grid(c, "z", kp(2), dx, gm.grow[2, 0], gm.grow[2, 1], **gm.refine_kwargs)


def create_grid(
    c, l0=None, doml=None, refl=None, grow=None, dx=None, dim2=False, **kwargs
):
    """
    create grid model
    """
    if l0 is None:
        l0 = 1
    if dx is None:
        dx = l0 / 20
    gm = GridModel.create(
        l0=l0, doml=doml, refl=refl, grow=grow, dim2=dim2, refine_kwargs=kwargs
    )
    apply_grid_model(c, gm, dx)
    return gm


def clean_number(x, sig_digits=4):
    if x == 0:
        return 0

    decimals = sig_digits - 1 - math.floor(math.log10(abs(x)))
    y = round(x, decimals)
    tol = 10 ** (math.floor(math.log10(abs(x))) - sig_digits - 9)

    if abs(x - y) > tol:
        raise ValueError(
            f"{x} is not a clean number (nearest {sig_digits}-digit value is {y}). 2D dz needs accurate alignment with body mesh and one must not use number with more than {sig_digits} significant digits to prevent accuracy issue."
        )

    return y
