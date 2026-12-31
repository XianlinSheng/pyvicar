import pyvicar
import numpy as np

# 3. plane
# this script generates the case file for a flow past planar membrane at Re=200

pyvicar.assert_api_version("2.0.0", "3.0.0")

# change this to the install position
Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
dx = d / 20
time_scale = d / velocity
max_velocity = 2 * velocity
alpha = 5  # angle of attack
alpha_rad = np.radians(alpha)

c = Case("tut_plane")

gm = c.create_grid(l0=d, dx=dx)

# append_plane(uxyz, vxyz, dx, xyz0=None)
# defined by an origin xyz0, and uv vectors uxyz, vxyz (magnitude is the edge length)
# 4 vertices are xyz0, xyz0 + uxyz, xyz0 + vxyz, xyz0 + uxyz + vxyz, xyz0=None for [0, 0, 0]
# generated trisurf normal is cross(u, v) direction
uxyz = np.array([0, -d, 0])
vxyz = np.array([d * np.cos(alpha_rad), 0, -d * np.sin(alpha_rad)])
cxyz = (uxyz + vxyz) / 2  # center
body, surf = c.append_plane(uxyz, vxyz, dx, gm.center - cxyz)
# note gm.center - [a, b, c] is valid since gm.center is np.array and it can operate with pylist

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
