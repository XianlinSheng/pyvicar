from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class Les(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    turb_active = DefField(False, {False: 0, True: 1})
    turb_model = DefField(3, {"dynsmag": 1, "dynlagr": 2})
    c_smag_fix = DefField(
        "turbulent", {"laminar": 0.0, "turbulent": 0.1}, description="for dynlagr init"
    )
    x_test_filter = DefField(True, {False: 0, True: 1})
    y_test_filter = DefField(True, {False: 0, True: 1})
    z_test_filter = DefField(True, {False: 0, True: 1})
    x_filter_width_ratio = DefField(2.0)
    y_filter_width_ratio = DefField(2.0)
    z_filter_width_ratio = DefField(2.0)
    turbulent_channel = DefField(False, {False: 0, True: 1})
    fnx = DefField(32)
    fnz = DefField(32)
    noise = DefField(5.0)

    def write(self):
        self._formatter += self._children.turb_active
        self._formatter.write()

        self._formatter += self._children.turb_model
        self._formatter.write()

        self._formatter += self._children.c_smag_fix
        self._formatter.write()

        self._formatter += self._children.x_test_filter
        self._formatter += self._children.y_test_filter
        self._formatter += self._children.z_test_filter
        self._formatter.write()

        self._formatter += self._children.x_filter_width_ratio
        self._formatter += self._children.y_filter_width_ratio
        self._formatter += self._children.z_filter_width_ratio
        self._formatter.write()

        self._formatter += self._children.turbulent_channel
        self._formatter += self._children.fnx
        self._formatter += self._children.fnz
        self._formatter += self._children.noise
        self._formatter.write()
