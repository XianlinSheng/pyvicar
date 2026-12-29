"""Class descriptors declare defaults. Profiles share unmodified definitions."""

from copy import deepcopy
from dataclasses import dataclass, field
from types import MappingProxyType

from pyvicar._tree import Group, Field


class Definition:
    allowed = ()

    def __set_name__(self, owner, name):
        object.__setattr__(self, "name", name)

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance._children, self.name)

    def __set__(self, instance, value):
        raise AttributeError(f"Cannot replace {self.name}")


@dataclass(frozen=True)
class DefField(Definition):
    default: object
    vmap: dict = field(default_factory=dict)
    description: str = ""
    positive: bool = False
    allowed = ("modify_field",)

    def __post_init__(self):
        object.__setattr__(self, "default", deepcopy(self.default))
        object.__setattr__(self, "vmap", MappingProxyType(dict(self.vmap)))
        if len(set(self.vmap.values())) != len(self.vmap):
            raise ValueError("Duplicate codes in vmap")
        if self.positive and self.default <= 0:
            raise ValueError("Expected a positive default")

    def build(self, parent, name):
        return Field(name, deepcopy(self.default), self.description, dict(self.vmap))

    def __set__(self, instance, value):
        self.__get__(instance).value = value


@dataclass(frozen=True)
class DefGroup(Definition):
    cls: type
    children: dict = None
    allowed: tuple = ("modify_group",)
    # Select the runtime argument (case, path or open stream) at the owning slot.
    argument: object = None

    def __post_init__(self):
        children = self.children
        if children is None:
            children = {
                k: v
                for cls in reversed(self.cls.__mro__)
                for k, v in vars(cls).items()
                if not k.startswith("_") and isinstance(v, Definition)
            }
        object.__setattr__(self, "children", MappingProxyType(dict(children)))

    def build(self, parent, name):
        arg = self.argument(parent) if self.argument else parent._f
        if issubclass(self.cls, ConfiguredGroup):
            return self.cls(arg, definition=self)
        return self.cls(arg)


@dataclass(frozen=True)
class DefComponent(Definition):
    """A fixed runtime object with its own constructor and lifecycle."""

    factory: object

    def build(self, parent, name):
        return self.factory(parent)


@dataclass(frozen=True)
class DefExtension(Definition):
    argument: object = None
    allowed = ("new_group",)

    def build(self, parent, name):
        return None


@dataclass(frozen=True)
class DefList(Definition):
    element: DefGroup
    collection: type
    allowed = ("modify_list",)

    def build(self, parent, name):
        return self.collection(parent._f, element=self.element)


@dataclass(frozen=True)
class DefDict(Definition):
    """Named objects whose runtime collection owns discovery and file operations."""

    collection: type

    def build(self, parent, name):
        return self.collection(parent)


class ConfiguredGroup(Group):
    """An add-on may override write/read and use self.context for its parent or stream."""

    formatter = None

    def __init__(self, context, *, definition=None):
        super().__init__()
        self.context = context
        self._f = context
        if self.formatter:
            self._formatter = self.formatter(context)
        self._build_children(definition)

    def _build_children(self, definition=None):
        self._definition = definition or DefGroup(type(self))
        for name, child in self._definition.children.items():
            setattr(self._children, name, child.build(self, name))
        self._frozen = True
