import pyvicar
from pyvicar.tools.collections import Struct
from pyvicar.grid import GridModel

pyvicar.assert_api_version("2.0.0", "3.0.0")


def make_params(
    platform="local",
    version="common",
    name="test",
    allow_restart=True,
    re=200,  # using inlet U and sphere d
    d_by_dx=40,  # d/dx, grid resolution
    gcss="gcm",
    stage="dev",  # see studies.py
    step_test=False,  # run for only one time step
    body_test=False,  # very lightweight job runnable locally
):
    p = Struct()

    p.platform = platform
    p.version = version
    p.name = name
    p.allow_restart = allow_restart
    p.re = re
    p.d_by_dx = d_by_dx
    p.stage = stage
    p.gcss = gcss
    p.step_test = step_test
    p.body_test = body_test

    p.case_cls = pyvicar.import_case(f"~/opt/ViCar3D/versions/{version}")

    p.d = 1

    # prefer a grid model with explicit parameters in formal projects
    # Note: use 1.5d as downstream length scale as vortex spacing scale
    # Note: 1.02,2.5,5 gives acceptable aspect ratio at outlet and practical grid number.
    #       this parameter set (except l0) is also the pyvicar default.
    #       high aspect ratio gives instability in high-shear region (vortex)
    p.gm = GridModel.create(
        l0=[[p.d, 1.5 * p.d], p.d, p.d],
        doml=[[20, 5], 20, 20],
        refl=[[1, 2.5], 1, 1],
        grow=[[1.4, 1.02], 1.4, 1.4],
    )

    p.velocity = 1  # inlet velocity
    p.time_scale = p.d / p.velocity
    p.f = 1 / p.time_scale

    p.dx = p.d / p.d_by_dx

    p.max_velocity = 2 * p.velocity

    return p
