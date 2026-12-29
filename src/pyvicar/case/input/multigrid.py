from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class MultigridMethod(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    x_cycle_type = DefField("vcycle", {"vcycle": 1, "wcycle": 2, "fcycle": 3})
    y_cycle_type = DefField("vcycle", {"vcycle": 1, "wcycle": 2, "fcycle": 3})
    z_cycle_type = DefField("vcycle", {"vcycle": 1, "wcycle": 2, "fcycle": 3})
    iter_finest = DefField(1)
    iter_inter_inc = DefField(0, description="0 when linear increase")
    iter_coarse = DefField(1)
    x_change_grid_level_n = DefField(False, {False: 0, True: 1})
    y_change_grid_level_n = DefField(False, {False: 0, True: 1})
    z_change_grid_level_n = DefField(False, {False: 0, True: 1})
    output_convergence = DefField(False, {False: 0, True: 1})
    n_cell_coarse = DefField(2)

    def write(self):
        self._formatter += self._children.x_cycle_type
        self._formatter += self._children.y_cycle_type
        self._formatter += self._children.z_cycle_type
        self._formatter.write()

        self._formatter += self._children.iter_finest
        self._formatter += self._children.iter_inter_inc
        self._formatter += self._children.iter_coarse
        self._formatter.write()

        self._formatter += self._children.x_change_grid_level_n
        self._formatter += self._children.y_change_grid_level_n
        self._formatter += self._children.z_change_grid_level_n
        self._formatter.write()

        self._formatter += self._children.output_convergence
        self._formatter += self._children.n_cell_coarse
        self._formatter.write()
