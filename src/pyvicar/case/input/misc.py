from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class Misc(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    i_misc = DefField(
        False,
        {False: 0, True: 1},
        description="when seeing this it means the Misc is a default built-in dummy group not specialized by any distribution",
    )

    def write(self):
        self._formatter += self._children.i_misc
        self._formatter.write()
