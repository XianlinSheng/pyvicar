"""Postprocessing entry points. Keep optional renderers out of case generation."""


def compact_post(job_read, *jobs):
    """Run a reader and processing jobs together, returning their shared status."""
    from .dump.compact_post import compact_post as run

    return run(job_read, *jobs)
