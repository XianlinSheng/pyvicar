import pyvicar

# 1. sphere
# this script generates the case file for a flow past sphere at Re=200

# if using certain features in the script, assert pyvicar version first
pyvicar.assert_api_version("2.0.0", "3.0.0")

# change this to the install position
Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
dx = d / 20
time_scale = d / velocity
max_velocity = 2 * velocity

# this defines a case directory ./tut_sphere,
# one can also manually create folders and place this .py inside with Case(".")
c = Case("tut_sphere")

# one can simply set every single entry manually like
# c.input.parallel.npx = npx, c.xgrid...., c.canonical_body....
# but it is complex, coupled, prone to errors, and difficult to make a minimal starting test example,
# so it is recommended to use the following pyvicar tools. inside each tool function,
# pyvicar api simply first auto calculates and then does the same c.xxx.yyy.... settings

# return a GridModel, containing domain, refinement buffer sizes, and growth rates, check by print(gm)
# see 02_motion/01_sph_sine.py for more details on GridModel
gm = c.create_grid(l0=d, dx=dx)
#                        ^ finest grid spacing, forced dx=dy=dz in refinement region in create_grid method
#                  ^ length scale, default refine region will be relative to this scale

# body is body motion/dynamics/... settings, surf is triangular geometry settings
# "append" means append to body list
body, surf = c.append_sphere(d / 2, dx, gm.center)

# note that body is defined after grid because the solver domain always starts at 0,0,0
# and the position to place the body depends on how we define the domain and refine the grid

c.set_inlet("x1", [velocity, 0, 0])

c.set_re(re, velocity=velocity, length=d)  # velocity and length set the scale for 1/nu

# velocity and dx are used to calculate cfl constraints
# time_scale can be an oscillation period or a characteristic flow time
# n_periods counts intervals of time_scale
# other default values are
# cfl_max=0.4, nsteps_unit=2000, max_restart_interval=100, dumps_per_period=50, divu_tol=1e-6, step_test=False
# set step_test=True to run for only one step and dump to test
# for an oscillation case using the period as time_scale, one can typically leave args after n_periods default
c.set_tstep(
    velocity=max_velocity, dx=dx, time_scale=time_scale,
    n_periods=10, nsteps_unit=10, dumps_per_period=10,
    step_test=False,
)

# partition is defined after grid because auto setter needs to read grid number to calc npx/npy
# when calling without arguments c.set_partition(), default values are
# ranks_per_node=48, cells_per_rank=100e3, max_nodes=16
c.set_partition(ranks_per_node=16, max_nodes=1)

# set_partition enables the job and sets the node and task counts.
c.job.account = "account"
c.job.partition = "partition"

# write the case input files
c.write()

# # show grid preview
# c.show_grid(gm.center)

# print statistics,
# some need variables not stored in input file so are passed thru args
# it is legal to remove the arg of a stat var and it will be skipped
# c.stat_tstep() is legal, but all stat prints are in 'N/A'
c.stat_grid()
c.stat_tstep(
    cfl={"velocity": max_velocity, "dx": dx},
    tdt={"time_scale": time_scale},
    ndmp={"time_scale": time_scale},
)
c.stat_viscosity(
    re={"velocity": velocity, "length": d},
    yplus={"y": dx, "tau": {"velocity": velocity, "length": d}},
)
c.stat_partition()

# # c.bash() starts the job script by bash, c.sbatch() sends slurm batch job
# c.bash()
# c.sbatch()
