"""Render the sphere and its pressure-colored Q isosurface in one pass."""

import pyvicar

pyvicar.assert_api_version("2.0.0", "3.0.0")

from pyvicar.tools.post import compact_post
from pyvicar.tools.post.dump import Color, Field, jobs, set_cam_compass

mpi_async = False


def post_dumpjobs(p):
    c = p.case_cls(p.name)
    c.dump.read()
    fields = c.dump.cgns or c.dump.vtm
    return compact_post(
        jobs.Read(fields=fields, markers=c.dump.marker),
        jobs.ToPoints(jobs.ObjPath("read", "mesh"), keep=False),
        jobs.CalcQ("Q"),
        jobs.IsoSurf("isoq", iso_value=0.1),
        jobs.Plot(
            c,
            {"mesh": jobs.ObjPath("read", "bodies")},
            {
                "mesh": jobs.ObjPath("isoq", "mesh"),
                "color": Color.field(Field.scalar("P"), clim=[-0.5, 0.5]),
            },
            plotter_f=set_cam_compass(p.gm.center, l0=p.d, r=10, oclock=2),
            add_axes=False,
            show_grid=False,
        ),
        jobs.SaveCaseAnim(c, "q_p", keep_frames=False),
    )
