from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class InternalBoundary(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    i_ib = DefField(
        False, {False: 0, True: 1}, description="whether there is an internal boundary"
    )
    iblank = DefField(
        "fast",
        {"slow": 0, "fast": 1},
        description="the iblanking (rasterization) algorithm of internal boundary",
    )
    i_cc = DefField(
        False,
        {False: 0, True: 1},
        description="whether to use Cut Cell method for internal boundary",
    )
    i_ssmp = DefField(
        False,
        {False: 0, True: 1},
        description="whether to use SSM method for internal boundary but only for pressure equation",
    )
    i_merge_type = DefField("none", {"none": 0, "vol": 1, "area": 2})
    body_type = DefField("canonical", {"general": 1, "canonical": 2})
    memb_corona_size = DefField(1)
    n_check_bi = DefField(3)
    n_check_i_blank = DefField(3)
    form = DefField(
        "gcm",
        {"ssm": 1, "gcm": 2},
        description="the algorithm to deal with bc of the internal boundary",
    )
    ext_outflow = DefField(False, {False: 0, True: 1})
    xext = DefField(0.0)
    damp_factor = DefField(0.0)
    probe_len = DefField(2.0)

    def write(self):
        self._formatter += self._children.i_ib
        self._formatter += self._children.iblank
        self._formatter += self._children.i_cc
        self._formatter += self._children.i_ssmp
        self._formatter += self._children.i_merge_type
        self._formatter.write()

        self._formatter += self._children.body_type
        self._formatter += self._children.memb_corona_size
        self._formatter += self._children.n_check_bi
        self._formatter += self._children.n_check_i_blank
        self._formatter.write()

        self._formatter += self._children.form
        self._formatter += self._children.ext_outflow
        self._formatter += self._children.xext
        self._formatter += self._children.damp_factor
        self._formatter.write()

        self._formatter += self._children.probe_len
        self._formatter.write()
