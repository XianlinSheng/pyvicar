from dataclasses import dataclass
from enum import Enum
from abc import abstractmethod
from collections.abc import Callable


# name is the base name for the field, but without possible suffix like vec components
# full_name is promised full access name for the field that field prep needs to obey
# and other dependant settings can rely on without touching prep details
@dataclass
class FieldBase:
    name: str

    @abstractmethod
    def full_name(self):
        pass


class FieldScalar(FieldBase):
    def full_name(self):
        return self.name


@dataclass
class FieldRenameScalar(FieldScalar):
    orig: str


@dataclass
class FieldComputeScalar(FieldScalar):
    src: list[str]
    f: Callable


class VecComp(Enum):
    x = 0
    y = 1
    z = 2
    mag = 3


@dataclass
class FieldVector(FieldBase):
    component: VecComp

    def full_name(self):
        return f"{self.name}({self.component.name.upper()})"


@dataclass
class FieldVectorVorFromVel(FieldVector):
    vel_name: str


class Field:
    @staticmethod
    def scalar(name):
        return FieldScalar(name)

    @staticmethod
    def rename_scalar(name, orig):
        return FieldRenameScalar(name, orig)

    @staticmethod
    def compute_scalar(name, src, f):
        return FieldComputeScalar(name, src, f)

    @staticmethod
    def vector(name, component="mag"):
        return FieldVector(name, VecComp[component.lower()])

    @staticmethod
    def vor_from_vel(vel_name, component="z"):
        return FieldVectorVorFromVel(
            "VOR", component=VecComp[component.lower()], vel_name=vel_name
        )
