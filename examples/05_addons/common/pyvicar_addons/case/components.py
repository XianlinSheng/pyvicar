from pyvicar.case.canonical_body import CanonicalBody
from pyvicar.config import DefField


class FrameBody(CanonicalBody):
    axes = {"aligned": 0, "x": 1, "y": 2, "z": 3}
    i_body_frame_x = DefField("aligned", axes)
    i_body_frame_y = DefField("aligned", axes)
    i_body_frame_z = DefField("aligned", axes)

    def write(self):
        super().write()
        self._header_formatter += [
            self.i_body_frame_x,
            self.i_body_frame_y,
            self.i_body_frame_z,
        ]
        self._header_formatter.write()
        self._f.flush()
