from pyvicar.config import ConfiguredGroup, DefField
from pyvicar.file import Writable
from pyvicar._format import Kv1Formatter


class WallPorousVelocity(ConfiguredGroup, Writable):
    formatter = Kv1Formatter
    m_min_wall_velocity = DefField(0)
    m_max_wall_velocity = DefField(0)
    amp_vel_x = DefField(0.0)
    amp_vel_y = DefField(0.0)
    amp_vel_z = DefField(0.0)
    freq_vel_x = DefField(0.0)
    freq_vel_y = DefField(0.0)
    freq_vel_z = DefField(0.0)
    phase_vel_x = DefField(0.0)
    phase_vel_y = DefField(0.0)
    phase_vel_z = DefField(0.0)

    def write(self):
        self._formatter += self._children.m_min_wall_velocity
        self._formatter += self._children.m_max_wall_velocity
        self._formatter.splittext = "|-porous"
        self._formatter.write()
        self._formatter.splittext = " |-"

        self._formatter += self._children.amp_vel_x
        self._formatter += self._children.amp_vel_y
        self._formatter += self._children.amp_vel_z
        self._formatter.write()

        self._formatter += self._children.freq_vel_x
        self._formatter += self._children.freq_vel_y
        self._formatter += self._children.freq_vel_z
        self._formatter.write()

        self._formatter += self._children.phase_vel_x
        self._formatter += self._children.phase_vel_y
        self._formatter += self._children.phase_vel_z
        self._formatter.write()
