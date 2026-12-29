from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv2Formatter


class Formats(ConfiguredGroup, Writable):
    formatter = Kv2Formatter
    fields = DefField("cgns", {"vtm": 102, "cgns": 103})
    marker = DefField("vtm", {"tecplot": 201, "vtm": 202})
    spline = DefField("vtm", {"tecplot": 301, "vtm": 302})
    report = DefField("csv", {"tecplot": 401, "csv": 402})
    compress = DefField(True, {False: 0, True: 1})

    def write(self):
        self._formatter += self.fields
        self._formatter += self.marker
        self._formatter += self.spline
        self._formatter += self.report
        self._formatter.write()
        self._formatter += self.compress
        self._formatter.write()
