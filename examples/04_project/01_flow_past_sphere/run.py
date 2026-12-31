import sys
import projmgr as mgr

# usage  : python run.py <job> ...
# example: python run.py re1000devr120LC

code = sys.argv[1]
# code = "re1000devr120LC"

p = mgr.studies.to_params(code)

print(p)

c = mgr.runlib.make_case(p)

c.stat_tstep(
    cfl={"velocity": p.max_velocity, "dx": p.dx},
    tdt={"time_scale": p.time_scale},
    ndmp={"time_scale": p.time_scale},
)

c.write()

# c.show_grid(gm.center)

c.stat_grid()
c.stat_viscosity(
    re={"velocity": p.velocity, "length": p.d},
    yplus={"y": p.dx, "tau": {"velocity": p.velocity, "length": p.d}},
)
c.stat_partition()

# c.bash()
# c.sbatch()
