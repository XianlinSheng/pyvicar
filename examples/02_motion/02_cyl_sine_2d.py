import pyvicar
from pyvicar.grid import GridModel
import numpy as np

# 2. cylinder sine 2d
# this script generates the case file for a flow past sine-oscillating 2d cylinder
# Re=U*L/nu=200, St=2*A*f/U=0.2, T=5, A is amp so 2*A is peak-to-peak length
# effective flow pitch at max vel = atan(2*pi*f*A/U) = atan(pi*St)

pyvicar.assert_api_version("2.0.0", "3.0.0")

Case = pyvicar.import_case("~/opt/ViCar3D/versions/common")

d = 1
velocity = 1
re = 200
st = 0.2
amplitude = d / 2
f = st * velocity / amplitude / 2
time_scale = 1 / f
vamp = 2 * np.pi * f * amplitude
max_velocity = np.sqrt((2 * velocity) ** 2 + vamp**2)
# note: 2D clean dz
dx = d / 50

c = Case("tut_cyl_sine_2d")

# note: 2D mesh parameters
gm = GridModel.create(
    l0=d,
    doml=[[10, 8], 10],
    refl=1.5,
    grow=[[1.05, 1.02], 1.03],
    dim2=True,
)
# note: 2d up-down is y direction
gm.refl[1, :] += amplitude / d

# Applying the 2D model sets both z velocity faces to symmetry.
c.apply_grid_model(gm, dx=dx)

body, surf = c.append_cyl_2d(d / 2, dx, gm.center - [0, amplitude])
body.general.motion_type = "forced"
body.motion.ampy = vamp
body.motion.freqy = f

c.set_inlet("x1", [velocity, 0, 0])

c.set_re(re, velocity=velocity, length=d)  # velocity and length set the scale for 1/nu

# note: 2D poisson tol
c.set_tstep(
    velocity=max_velocity, dx=dx, time_scale=time_scale,
    n_periods=3, nsteps_unit=100, dumps_per_period=50,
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
