from pyvicar.config import ConfiguredGroup, DefField, DefGroup
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter, write_banner
from .formats import Formats


class Misc(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    stop_time = DefField(9e99)
    restart_autodetect = DefField(False, {False: 0, True: 1})
    restart_autocopy = DefField(False, {False: 0, True: 1})
    bicg_precond = DefField("ilu", {"jacobi": 0, "ilu": 1})
    formats = DefGroup(Formats)

    def write(self):
        self._formatter += self.stop_time
        self._formatter += self.restart_autodetect
        self._formatter += self.restart_autocopy
        self._formatter.write()
        self._formatter += self.bicg_precond
        self._formatter.write()
        write_banner(self._f, "Misc-Formats (misc.formats)")
        self.formats.write()
