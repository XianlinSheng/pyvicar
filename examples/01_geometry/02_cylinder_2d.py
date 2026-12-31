import pyvicar

# 2. cylinder 2d
# this script generate the case file for a flow past 2D cylinder at Re=200

pyvicar.assert_api_version("2.0.0", "3.0.0")

Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
dx = d / 50
time_scale = d / velocity
max_velocity = 2 * velocity

c = Case("tut_cyl2d")

# Each axis accepts a [minus, plus] pair or one value for both sides.
# From the center, the domain extends 10d upstream, 8d downstream and 10d
# in either y direction. The fine region extends 1.5d each way. Outside it,
# target 5% cell growth upstream, 2% downstream and 3% in y before smoothing.
gm = c.create_grid(
    l0=d,
    dx=dx,
    dim2=True,
    doml=[[10, 8], 10],
    refl=1.5,
    grow=[[1.05, 1.02], 1.03],
)
# dim2=True sets three z nodes and symmetry on both z velocity faces.
# The z pressure conditions keep their Neumann defaults.

body, surf = c.append_cyl_2d(d / 2, dx, gm.center)
#                     ^~~~~~ different from example 1
# same, 2D body is a 3D surface, extruded along z and aligned with z layer, check in show_grid() output
# to see only the geometry in detail, using surf.to_trisurf().show(),
# to_trisurf() extracts and rearranges needed info in the config and create a TriSurface geometry object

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
