from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class Motion(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    vx_cent_trans = DefField(0.0)
    vy_cent_trans = DefField(0.0)
    vz_cent_trans = DefField(0.0)
    ampx = DefField(0.0)
    ampy = DefField(0.0)
    ampz = DefField(0.0)
    freqx = DefField(0.0)
    freqy = DefField(0.0)
    freqz = DefField(0.0)
    angvx = DefField(0.0)
    angvy = DefField(0.0)
    angvz = DefField(0.0)
    phase = DefField(0.0)
    ampangx = DefField(0.0)
    ampangy = DefField(0.0)
    ampangz = DefField(0.0)
    freqangx = DefField(0.0)
    freqangy = DefField(0.0)
    freqangz = DefField(0.0)

    def write(self):
        self._formatter += self._children.vx_cent_trans
        self._formatter += self._children.vy_cent_trans
        self._formatter += self._children.vz_cent_trans
        self._formatter.splittext = "|-motion"
        self._formatter.write()
        self._formatter.splittext = " |-"

        self._formatter += self._children.ampx
        self._formatter += self._children.ampy
        self._formatter += self._children.ampz
        self._formatter.write()

        self._formatter += self._children.freqx
        self._formatter += self._children.freqy
        self._formatter += self._children.freqz
        self._formatter.write()

        self._formatter += self._children.angvx
        self._formatter += self._children.angvy
        self._formatter += self._children.angvz
        self._formatter.write()

        self._formatter += self._children.phase
        self._formatter.write()

        self._formatter += self._children.ampangx
        self._formatter += self._children.ampangy
        self._formatter += self._children.ampangz
        self._formatter.write()

        self._formatter += self._children.freqangx
        self._formatter += self._children.freqangy
        self._formatter += self._children.freqangz
        self._formatter.write()
