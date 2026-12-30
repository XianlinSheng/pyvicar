import numpy as np
from pyvicar._tree import Field

from .surface import Surface


class SurfTypeWing(Surface):
    # input dof positions
    dofs = [
        "shdr_flap",
        "shdr_aoa",
        "shdr_sweep",
        "elbw_flex",
        "wrst_sweep",
        "wrst_flex",
        "wrst_twist",
    ]

    # output keypoint positions
    joints = ["shdr", "elbw", "wrst", "wtip", "ftip"]

    def __init__(self, f):
        Surface.__init__(self, f)

        self._children.x0 = Field("x0", 0.0)
        self._children.y0 = Field("y0", 0.0)
        self._children.z0 = Field("z0", 0.0)

        self._children.ux = Field("ux", 1.0)
        self._children.uy = Field("uy", 0.0)
        self._children.uz = Field("uz", 0.0)

        self._children.vx = Field("vx", 0.0)
        self._children.vy = Field("vy", 1.0)
        self._children.vz = Field("vz", 0.0)

        self._children.shdr_u = Field("shdr_u", 0.0, "shoulder joint position u")
        self._children.shdr_v = Field("shdr_v", 0.0, "shoulder joint position v")

        self._children.hmrs_l = Field("hmrs_l", 0.0)
        self._children.ulna_l = Field("ulna_l", 0.0)
        self._children.hand_l = Field("hand_l", 0.0)

        # feathers keyframing at joints
        self._children.hmrs_fth_n = Field("hmrs_fth_n", 0)
        self._children.ulna_fth_n = Field("ulna_fth_n", 0)
        self._children.hand_fth_n = Field("hand_fth_n", 0)

        self._children.shdr_fth_l = Field("shdr_fth_l", 0.0)
        self._children.elbw_fth_l = Field("elbw_fth_l", 0.0)
        self._children.wrst_fth_l = Field("wrst_fth_l", 0.0)
        self._children.wtip_fth_l = Field("wtip_fth_l", 0.0)

        self._children.shdr_fth_w = Field("shdr_fth_w", 0.0)
        self._children.elbw_fth_w = Field("elbw_fth_w", 0.0)
        self._children.wrst_fth_w = Field("wrst_fth_w", 0.0)
        self._children.wtip_fth_w = Field("wtip_fth_w", 0.0)

        self._children.f = Field("f", 0.0)

        for name in self.dofs:
            self._children.def_field(f"{name}_fourier_n", 1)
            self._children.def_field(f"{name}_fourier_ab", np.zeros((2, 1)))
            self._children.def_field(f"{name}_fourier_c", 0.0)

        for name in self.joints[:4]:
            self._children.def_field(f"{name}_fth_fourier_n", 1)
            self._children.def_field(f"{name}_fth_fourier_ab", np.zeros((2, 1)))
            self._children.def_field(f"{name}_fth_fourier_c", 0.0)

        self._children.def_field("camber_max", 0.0)
        self._children.twist_mode = Field(
            "twist_mode", "ulna", "", {"ulna": 1, "atan": 2}
        )
        self._children.def_field("twist_atan_coeff", 0.5)

        self._children.fth_shape_n_points = Field("fth_shape_n_points", 4)
        self._children.fth_shape_uv = Field(
            "fth_shape_uv",
            np.array(
                [
                    [0, -0.1],
                    [1, -0.1],
                    [1, 0.1],
                    [0, 0.1],
                ]
            ),
        )

        self._finalize_init()

        self.type = "wing"

    def set_fth_kf(self, param, arr):
        for pos, val in zip(self.joints[:4], arr):
            name = f"{pos}_fth_{param}"
            setattr(self, name, val)

    def set_dof_fourier(self, name, obj):
        setattr(self, f"{name}_fourier_n", obj.n)
        setattr(self, f"{name}_fourier_ab", obj.ab)
        setattr(self, f"{name}_fourier_c", obj.c)

    def set_fth_joint_fourier(self, name, obj):
        setattr(self, f"{name}_fth_fourier_n", obj.n)
        setattr(self, f"{name}_fth_fourier_ab", obj.ab)
        setattr(self, f"{name}_fth_fourier_c", obj.c)

    def write(self):

        Surface.write(self)

        self._header_formatter += self._children.x0
        self._header_formatter += self._children.y0
        self._header_formatter += self._children.z0
        self._header_formatter.write()

        self._header_formatter += self._children.ux
        self._header_formatter += self._children.uy
        self._header_formatter += self._children.uz
        self._header_formatter.write()

        self._header_formatter += self._children.vx
        self._header_formatter += self._children.vy
        self._header_formatter += self._children.vz
        self._header_formatter.write()

        self._header_formatter += self._children.shdr_u
        self._header_formatter += self._children.shdr_v
        self._header_formatter.write()

        self._header_formatter += self._children.hmrs_l
        self._header_formatter += self._children.ulna_l
        self._header_formatter += self._children.hand_l
        self._header_formatter.write()

        self._header_formatter += self._children.hmrs_fth_n
        self._header_formatter += self._children.ulna_fth_n
        self._header_formatter += self._children.hand_fth_n
        self._header_formatter.write()

        self._header_formatter += self._children.shdr_fth_l
        self._header_formatter += self._children.elbw_fth_l
        self._header_formatter += self._children.wrst_fth_l
        self._header_formatter += self._children.wtip_fth_l
        self._header_formatter.write()

        self._header_formatter += self._children.shdr_fth_w
        self._header_formatter += self._children.elbw_fth_w
        self._header_formatter += self._children.wrst_fth_w
        self._header_formatter += self._children.wtip_fth_w
        self._header_formatter.write()

        self._header_formatter += self._children.f
        self._header_formatter.write()

        for name in self.dofs:
            self._header_formatter += getattr(self._children, f"{name}_fourier_n")
            self._header_formatter.write()

            self._array_formatter += getattr(self._children, f"{name}_fourier_ab")
            self._array_formatter.write()

            self._header_formatter += getattr(self._children, f"{name}_fourier_c")
            self._header_formatter.write()

        for name in self.joints[:4]:
            self._header_formatter += getattr(self._children, f"{name}_fth_fourier_n")
            self._header_formatter.write()

            self._array_formatter += getattr(self._children, f"{name}_fth_fourier_ab")
            self._array_formatter.write()

            self._header_formatter += getattr(self._children, f"{name}_fth_fourier_c")
            self._header_formatter.write()

        self._header_formatter += self._children.camber_max
        self._header_formatter.write()

        self._header_formatter += self._children.twist_mode
        self._header_formatter += self._children.twist_atan_coeff
        self._header_formatter.write()

        self._header_formatter += self._children.fth_shape_n_points
        self._header_formatter.write()

        self._array_formatter += self._children.fth_shape_uv
        self._array_formatter.write()
