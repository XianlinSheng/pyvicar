from .jobs import FullStatus, Status, JobOutputError, Loop
import pyvicar.tools.mpi as mpi
import pyvicar.tools.log as log
from pyvicar._format.tools import Table
import numpy as np


def try_run(job, stage, st):
    f = getattr(job, stage)
    try:
        f(st)
    except Exception as e:
        raise type(e)(f"Post Error during {job.name()}.{stage}: {e}")


# need at least one read job on either vtk/marker, or otherwise theres nothing to do
def compact_post(job_read, *jobs):
    st = FullStatus(Status(), Status())

    job_read.global_begin(st)
    try_run(job_read, "global_begin", st)

    outputs = st.g[job_read.name()]

    try:
        nframes = outputs["nframes"]
    except KeyError:
        raise JobOutputError(
            f"Expected the first job to be a read job, and a read job should set a 'nframes' variable as the number of frames in its global outputs st.g[name]"
        )

    # an implicit Loop control job, in principle job list should be [loop, read0, *jobs],
    # but since loop can be derived from read0, it is created internally
    job_loop = Loop(nframes)

    try_run(job_loop, "global_begin", st)

    for job in jobs:
        try_run(job, "global_begin", st)

    # from this point, all jobs can be treated in the same way
    jobs = [job_loop, job_read, *jobs]
    st.g.loop["jobs_frameproc_time"] = np.zeros(len(jobs))
    st.g.loop["jobs_frameproc_dmib"] = np.zeros(len(jobs))
    rss = np.empty(len(jobs) + 1)

    while st.g.loop["continue"]:
        for job in jobs:
            try_run(job, "frame_begin", st)
            if st.f.loop["skip"]:
                break

        if st.f.loop["skip"]:
            try_run(job_loop, "frame_end", st)
            continue

        rss[0] = mpi.rss_mib()
        for ijob, job in enumerate(jobs):
            t0 = mpi.wtime()
            try_run(job, "frame_proc", st)
            dt = mpi.wtime() - t0
            rss[ijob + 1] = mpi.rss_mib()
            st.g.loop["jobs_frameproc_time"][ijob] += dt
            if st.f.loop["skip"]:
                break

        if st.f.loop["skip"]:
            try_run(job_loop, "frame_end", st)
            continue

        # Only complete passes have a sample at every job boundary.
        st.g.loop["frameproc_count"] += 1
        st.g.loop["frameproc_init_mib"] += rss[0]
        st.g.loop["jobs_frameproc_dmib"] += np.diff(rss)

        for job in jobs:
            try_run(job, "frame_end", st)
            if st.f.loop["skip"]:
                break

    for job in jobs:
        try_run(job, "global_end", st)

    log.log_host()
    log.log_host(f"Post: frame process avg time")
    table = Table.create()
    table.add(["No.", "Job Name", "Avg Frame Proc (s)", "% Total"])
    times = st.g.loop["jobs_frameproc_time"]
    tot_time = np.sum(times)
    for ijob, (job, time) in enumerate(zip(jobs, times)):
        table.add([f"{ijob}", job.name(), f"{time:.2f}", f"{time/tot_time*100:6.2f}%"])
    table.add(["", "Total", f"{tot_time:.2f}"])
    table.format().log_host()

    current = st.g.loop["frameproc_init_mib"]
    if st.g.loop["frameproc_count"] and np.isfinite(current):
        log.log_host()
        log.log_host("Post: frame process avg memory")
        table = Table.create()
        table.add(["No.", "Job Name", "Avg Frame Proc (+MiB)", "Current (MiB)"])
        table.add(["", "", "", f"{current:.2f}"])
        for ijob, (job, delta) in enumerate(zip(jobs, st.g.loop["jobs_frameproc_dmib"])):
            current += delta
            table.add([str(ijob), job.name(), f"{delta:+.2f}", f"{current:.2f}"])
        table.format().log_host()

    return st
