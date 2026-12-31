import pyvicar
import numpy as np

# 4. plane 2d
# this script generate the case file for a flow past 2D planar membrane at Re=200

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

c = Case("tut_plane_2d")

gm = c.create_grid(
    l0=d,
    dx=dx,
    dim2=True,
    doml=[[10, 8], 10],
    refl=1.5,
    grow=[[1.05, 1.02], 1.03],
)

vec = d * np.array([np.cos(alpha_rad), -np.sin(alpha_rad)])
body, surf, om2e = c.append_plane_2d(vec, dx, gm.center - vec / 2)
#                                ^~~ different from example 3
#           ^~~~ 2d membrane returns an extra open_membrane_edge_in.dat block object,
#                it refers to a new item c.om2edge.om2s[i] storing the edge point indexes (start from 1).
#                this is only valid when appending an open membrane, which is always true for this func
#                when appending a closed membrane, no new item will be created in om2edge
#                and this return object will be None (also see 09)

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
