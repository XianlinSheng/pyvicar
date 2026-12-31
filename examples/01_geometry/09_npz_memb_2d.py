import pyvicar
from pyvicar.geometry.presets import create_plane_2d
import numpy as np

# 9. npz memb
# this script generate the case file for a flow past 2D plane membrane from npz coord array at Re=200

pyvicar.assert_api_version("2.0.0", "3.0.0")

Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
dx = d / 50
time_scale = d / velocity
max_velocity = 2 * velocity
alpha = 5
alpha_rad = np.radians(alpha)

# this creates a 2D plane (2d straight line) npz file at origin,
# in real uses one should already have the file somewhere
vec = d * np.array([np.cos(alpha_rad), -np.sin(alpha_rad)])
create_plane_2d(vec, dx, [0, 0], file="tut_npz_plane.npz")

c = Case("tut_npz_memb")

gm = c.create_grid(
    l0=d,
    dx=dx,
    dim2=True,
    doml=[[10, 8], 10],
    refl=1.5,
    grow=[[1.05, 1.02], 1.03],
)

body, surf, om2e = c.append_npz_membrane_2d("tut_npz_plane.npz", gm.center)
#         ^~~~~~ remember this when creating 2d membrane
# specify cycled=False (default) when the curve is not closed, no segments between [xn, yn] and [x0, y0]
# this is an open membrane and will append a new c.om2edge.om2s[inew] item and also return here
# specify cycled=True if it is closed, and for a closed membrane no new om2edge item will be created
# the 3rd return object here will be None

c.set_inlet("x1", [velocity, 0, 0])

c.set_re(re, velocity=velocity, length=d)

c.set_tstep(
    velocity=max_velocity, dx=dx, time_scale=time_scale,
    n_periods=10, nsteps_unit=10, dumps_per_period=10,
    cfl_max=0.2 if c.input.time_step.advec_scheme == "ab2" else 0.4,
    step_test=False,
)

c.set_partition(ranks_per_node=16, max_nodes=1)

c.job.account = "account"
c.job.partition = "partition"

c.stat_tstep(
    cfl={"velocity": max_velocity, "dx": dx},
    tdt={"time_scale": time_scale},
    ndmp={"time_scale": time_scale},
)

c.write()

# c.show_grid(gm.center)

c.stat_grid()
c.stat_viscosity(
    re={"velocity": velocity, "length": d},
    yplus={"y": dx, "tau": {"velocity": velocity, "length": d}},
)
c.stat_partition()

# c.bash()
# c.sbatch()
