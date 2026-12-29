import pyvicar
import pyvicar.tools.matplotlib as pvmpl
import matplotlib.pyplot as plt
from pyvicar.tools.post.time import stat, prepend_fill

pyvicar.assert_api_version("2.0.0", "3.0.0")

pvmpl.set_default(pvmpl.font_sizes_l())

mpi_async = True


def post_draglift(p):
    c = p.case_cls(p.name)
    c.draglift.read()

    # CASE CHECK: series processings
    # dl = c.draglift.proc()

    dl = c.draglift.proc(
        cut=[p.time_scale, None],
        sum_force=True,
        sum_moment=False,
        sum_power=False,
        sum_area=False,
        filter_cutoff_period=0.1,
    )

    fig = plt.figure()
    ax = fig.add_subplot()

    # CASE CHECK: what curves to plot and configs
    # cx has already 1/2 divided in the solver
    area = p.d**2
    cx = dl.cx[0] / area
    cy = dl.cy[0] / area
    cz = dl.cz[0] / area
    tau = dl.time / p.time_scale
    ax.plot(tau, cx, label="CX")
    ax.plot(tau, cy, label="CY")
    ax.plot(tau, cz, label="CZ")

    ax.axis([None, None, None, None])
    ax.grid(True)
    ax.legend()
    ax.set_xlabel("Time / T")
    ax.set_ylabel("F / (1/2*rho*U^2*d^2)")
    ax.set_title("Forces")
    fig.tight_layout()

    c.create_matplotlib_fig(fig, "dl")

    c.create_json_dict(
        {
            "cx": stat(cx),
            "cy": stat(cy),
            "cz": stat(cz),
        },
        "dl",
    )

    c.create_csv_dataframe(
        {
            "cx": prepend_fill(cx, c.draglift.n_series, 0),
            "cy": prepend_fill(cy, c.draglift.n_series, 0),
            "cz": prepend_fill(cz, c.draglift.n_series, 0),
        },
        "dl",
    )
