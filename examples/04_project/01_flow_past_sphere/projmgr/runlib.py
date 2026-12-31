def make_case(p):
    c = p.case_cls(p.name)

    c.apply_grid_model(p.gm, dx=p.dx)

    body, surf = c.append_sphere(p.d / 2, p.dx, p.gm.center)

    c.set_inlet("x1", [p.velocity, 0, 0])

    c.set_re(p.re, velocity=p.velocity, length=p.d)

    match p.stage:
        case "dev":
            # start from 100T y/z starts to become anisotropic
            # one can change it to 80T to record the transition process
            # for an unknown case, this number is concluded before making a batch project lke this
            # or concluded from an existing study and decide to make a new branch of params space to analyze
            # like here, to further study the transition process,
            # one can choose to add another study seg .add_optional_int("start", "s", off_value=100)
            # so as to change the starting position of recording to run new study batches
            # and also backward compatible with existing cases
            # there are add_optional_int, ..._choice, ..._branch available for further compatible extensions
            # but remember open a new project once the existing features become irrelevent and messy
            time_scale = 100 * p.time_scale
            n_periods = 1
            dumps_per_period = 1
        case "rec":
            # 10 T is approx. a cycle of vortex
            # one can analyze it by posting draglift of dev. sim.
            time_scale = p.time_scale
            n_periods = 5 * 10
            dumps_per_period = 1

    c.set_tstep(
        velocity=p.max_velocity,
        dx=p.dx,
        time_scale=time_scale,
        n_periods=n_periods,
        nsteps_unit=10,
        dumps_per_period=dumps_per_period,
        cfl_max=0.2 if c.input.time_step.advec_scheme == "ab2" else 0.4,
        step_test=p.step_test,
    )

    # partition and job are coupled so are configured together
    match f"{p.platform}&{p.version}":
        case "local&common":
            c.set_partition(ranks_per_node=16, max_nodes=1)
        case "local&gpu":
            c.set_partition(ranks_per_node=1, max_nodes=1)
        case "remote&common":
            c.set_partition(ranks_per_node=48, max_nodes=16, cells_per_rank=100e3)
            c.job.partition = "partition"
            c.job.account = "jsmith01"
        case "remote&gpu":
            c.set_partition(ranks_per_node=4, max_nodes=4, cells_per_rank=5e6)
            c.job.partition = "partition"
            c.job.account = "jsmith01"
        case _:
            raise Exception(f"Unrecognized platform&version {p.platform}&{p.version}")

    c.input.ib.form = p.gcss

    if p.allow_restart:
        c.restart.read()
        if c.restart:
            c.restart.to_restart_in()
            c.input.domain.i_restart = True

    return c
