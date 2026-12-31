import pyvicar
from pyvicar.geometry.presets import create_plane
import numpy as np

# 8. stl memb
# this script generate the case file for a flow past stl plane membrane at Re=200

pyvicar.assert_api_version("2.0.0", "3.0.0")

Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
dx = d / 20
time_scale = d / velocity
max_velocity = 2 * velocity
alpha = 5
alpha_rad = np.radians(alpha)

# this creates a plane stl file at origin, in real uses one should already have the file somewhere
uxyz = np.array([0, -d, 0])
vxyz = np.array([d * np.cos(alpha_rad), 0, -d * np.sin(alpha_rad)])
create_plane(uxyz, vxyz, dx, [0, 0, 0], file="tut_stl_plane.stl")

c = Case("tut_stl_memb")

gm = c.create_grid(l0=d, dx=dx)

body, surf = c.append_stl_membrane("tut_stl_plane.stl", gm.center)
#                        ^~~~~~~~~ different from example 5 append_stl_solid

# stl is considered only for 3D body in 3D case because 2D body should simply be a point list.
# even though 2D body is stored as an extruded 3D triangular surface in the solver,
# using stl to store its 2D shape yourself introduces redundant info and dynamic dependencies like dz,
# so recommend storing it using npz numpy array or csv in example 6/7, and let pyvicar handle the conversion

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
