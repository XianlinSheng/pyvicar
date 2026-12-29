import numpy as np
from collections.abc import Iterable, Hashable
from pyvicar.grid import Segment
from pyvicar._datatype import Point3D, Dataset2D


class Struct:
    pass


class Field:
    _frozen = False
    vmap_presets = Struct()

    class Verbose:
        def __init__(self, dscrp=False, vmap=False, vorig=False):
            # key(dscrp) mapped_value
            self.dscrp = dscrp
            # key{original_value: mapped_value} mapped_value
            self.vmap = vmap
            # key original_value.
            # Warning: original_value is only for easy inspection, it is not valid in the files
            self.vorig = vorig

        def __or__(self, other):
            return Field.Verbose(
                self.dscrp or other.dscrp,
                self.vmap or other.vmap,
                self.vorig or other.vorig,
            )

    def __init__(self, key, value, dscrp="", vmap={}):
        self.key = key
        self.dscrp = dscrp

        # infer the storing type
        # default, input is what is stored
        self._value_type = type(value)

        # input is a verbose name, and should store its mapped true value
        if isinstance(value, Hashable) and value in vmap:
            self._value_type = type(vmap[value])

        # input a dataset, and should store a wrapped-up Dataset2D object
        if isinstance(value, np.ndarray):
            self._value_type = Dataset2D

        # e.g. {'invalid': 0, 'valid': 1}, input 'valid' will be auto converted to 1
        self._vmap = vmap
        self._rmap = {v: k for k, v in vmap.items()}

        # set it at last because this method needs all other parameters
        self.value = value

        self._frozen = True

    @property
    def value(self):
        return self._value

    @property
    def value_type(self):
        return self._value_type

    @value.setter
    def value(self, new):
        # implicit extract value from another Field
        if isinstance(new, Field):
            self.value = new.value
            return

        # implicit convert value based on preset map
        if isinstance(new, Hashable) and new in self._vmap:
            new = self._vmap[new]

        # implicit int -> float conversion
        if self._value_type is float and isinstance(new, (int, np.integer, np.floating)):
            new = float(new)

        # implicit np.ndarray -> Dataset2D
        if self._value_type is Dataset2D and isinstance(new, np.ndarray):
            new = Dataset2D(new)

        # implicit Grid Segment -> Dataset2D
        if self._value_type is Dataset2D and isinstance(new, Segment):
            new = Dataset2D(new.grid[:, np.newaxis])

        # implicit Iterable -> Point3D
        if self._value_type is Point3D and isinstance(new, Iterable):
            new = Point3D(new)

        if not type(new) is self._value_type:
            raise TypeError(
                f"Attempted to set {type(new)} type value {new} to a Field for {self._value_type}"
            )

        self._value = new

    def key_str(self, verbose=Verbose()):
        key = self.key

        if verbose.dscrp and self.dscrp:
            dscrp = f"({self.dscrp})"
        else:
            dscrp = ""

        if verbose.vmap and self._vmap:
            vmap = f"[{self.rmap_str()}]"
        else:
            vmap = ""

        return f"{key}{dscrp}{vmap}"

    def value_str(self, verbose=Verbose()):
        value = self.value
        if verbose.vorig and value in self._rmap:
            value = self._rmap[value]
        elif not verbose.vorig and value in self._vmap:
            value = self._vmap[value]

        return str(value)

    @property
    def vmap(self):
        return self._vmap

    @property
    def rmap(self):
        return self._rmap

    def vmap_str(self):
        kvstrs = [f"{k}: {v}" for k, v in self._vmap.items()]
        return ", ".join(kvstrs)

    def rmap_str(self):
        kvstrs = [f"{k}: {self._rmap[k]}" for k in sorted(self._rmap.keys())]
        return ", ".join(kvstrs)

    def key_len(self, verbose=Verbose()):
        return len(self.key_str(verbose))

    def value_len(self, verbose=Verbose()):
        return len(self.value_str(verbose))

    def align_len(self, verbose=Verbose()):
        return max(self.key_len(verbose), self.value_len(verbose))

    def __str__(self):
        return str(self.value)

    def __repr__(self):
        return f"Field[{self._value_type.__name__}]({self.key_str(verbose=Field.Verbose.all)}: {self.value_str(verbose=Field.Verbose.all)})"

    def __getitem__(self, idx):
        return self._value[idx]

    def __setitem__(self, idx, value):
        self._value[idx] = value

    def __getattr__(self, key):
        return getattr(self._value, key)

    def __setattr__(self, key, value):
        if not self._frozen or key in dir(self):
            object.__setattr__(self, key, value)
        else:
            if not hasattr(self._value, key):
                raise AttributeError(
                    f'Key "{key}" not found in either the Field itself or its stored value {repr(self._value)}'
                )
            setattr(self._value, key, value)

    def __eq__(self, b):
        # implicit unwrap value from Field
        if isinstance(b, Field):
            b = b.value

        # implicit convert value based on preset map
        if isinstance(b, Hashable) and b in self._vmap:
            b = self._vmap[b]

        return self.value == b

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
            "dscrp": self.dscrp,
            "vmap": self.vmap,
        }


Field.vmap_presets.bool2int = {False: 0, True: 1}
Field.vmap_presets.xyz2int = {"x": 1, "y": 2, "z": 3}

Field.Verbose.dscrp = Field.Verbose(dscrp=True)
Field.Verbose.vmap = Field.Verbose(vmap=True)
Field.Verbose.keyall = Field.Verbose(dscrp=True, vmap=True)
Field.Verbose.vorig = Field.Verbose(vorig=True)
Field.Verbose.all = Field.Verbose(dscrp=True, vmap=True, vorig=True)
