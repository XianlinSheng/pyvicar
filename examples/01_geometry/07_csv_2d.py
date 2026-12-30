import pyvicar
from pyvicar.geometry.presets import create_cyl_2d

# 7. csv
# this script generate the case file for a flow past 2D cylinder from csv coord columns at Re=200

pyvicar.assert_api_version("2.0.0", "3.0.0")

Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
# note: 2D clean dz
dx = d / 50
time_scale = d / velocity
max_velocity = 2 * velocity

# this creates a 2D cylinder csv file at origin, in real uses one should already have the file somewhere
# simply change the filename extension and program auto detects and decides the format
# in csv it has two columns with header x and y, representing [x1, x2, ..., xn] [y1, y2, ..., yn]
# the cylinder is the closed curve point1-p2-p3-...-pn-p1
# to create one from np arrays, using: pandas.DataFrame({"x": x, "y": y}).to_csv(filename, index=False)
create_cyl_2d(d / 2, dx, [0, 0], file="tut_csv_cyl.csv")

c = Case("tut_csv")

# note: 2D mesh parameters
gm = c.create_grid(
    l0=d,
    dx=dx,
    dim2=True,
    doml=[[10, 8], 10],
    refl=1.5,
    grow=[[1.05, 1.02], 1.03],
)

# this read the csv and emplace at gm.center
body, surf = c.append_csv_solid_2d("tut_csv_cyl.csv", gm.center)
#                    ^~~~ different from example 6

c.set_inlet("x1", [velocity, 0, 0])

c.set_re(re, velocity=velocity, length=d)

# note: 2D poisson tol
c.set_tstep(
    velocity=max_velocity, dx=dx, time_scale=time_scale,
    n_periods=10, nsteps_unit=10, dumps_per_period=10,
    step_test=False, divu_tol=1e-4,
)

c.set_partition(ranks_per_node=16, max_nodes=1)

# note: 2D upwind
c.input.hybridization.upwind_weight = 0.1

# note: 2D poisson iter
c.input.poisson.itermax = 3000

c.job.account = "account"
c.job.partition = "partition"

c.write()

# c.show_grid(gm.center)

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

# c.bash()
# c.sbatch()
