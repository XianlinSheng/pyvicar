"""Compile a profile once. Builders never receive a live case."""

from dataclasses import replace
from .definitions import DefGroup
from pyvicar._tree import Group


class Builders:
    def __init__(self, resolve=None):
        self.resolve = resolve
        self.handlers = {}
        for handler in (modify_group, modify_field, modify_list, new_group):
            self.register(handler.__name__, handler)

    def register(self, name, handler):
        if name in self.handlers:
            raise ValueError(f"Duplicate builder {name}")
        self.handlers[name] = handler

    def compile(self, cls, config):
        return self.apply(
            DefGroup(cls), {"type": "modify_group", "config": config}, "case"
        )

    def apply(self, base, selection, where):
        try:
            if not isinstance(selection, dict) or selection.keys() != {
                "type",
                "config",
            }:
                raise ValueError("Expected type and config")
            kind, cfg = selection["type"], selection["config"]
            if kind not in base.allowed:
                raise ValueError(f"Cannot use {kind}. Allowed: {base.allowed}")
            if not isinstance(cfg, dict):
                raise ValueError("Expected a config mapping")
            return self.handlers[kind](self, base, cfg, where)
        except (KeyError, TypeError, ValueError) as exc:
            if isinstance(exc, ProfileError):
                raise
            raise ProfileError(f"[{where}] {exc}") from exc


class ProfileError(ValueError):
    pass


def modify_group(builders, base, cfg, where):
    if cfg.keys() - {"children"} or not isinstance(cfg.get("children", {}), dict):
        raise ValueError("Expected a children mapping")
    children = dict(base.children)
    for name, spec in cfg.get("children", {}).items():
        if name not in children:
            raise ValueError(f"Unknown child {name!r}")
        children[name] = builders.apply(children[name], spec, f"{where}.{name}")
    return replace(base, children=children)


def new_group(builders, base, cfg, where):
    if builders.resolve is None:
        raise ValueError("No add-on configured")
    cls = builders.resolve(cfg["path"])
    if not isinstance(cls, type) or not issubclass(cls, Group):
        raise ValueError("Expected a Group subclass")
    group = DefGroup(cls, argument=base.argument)
    return modify_group(
        builders, group, {k: v for k, v in cfg.items() if k != "path"}, where
    )


def modify_list(builders, base, cfg, where):
    if cfg.keys() != {"element"}:
        raise ValueError("Expected element")
    element = builders.apply(base.element, cfg["element"], where + "[]")
    return replace(base, element=element)


def modify_field(builders, base, cfg, where):
    if cfg.keys() - {"default", "modify_vmap", "new_vmap"}:
        raise ValueError(f"Unknown field options {list(cfg)}")
    if "modify_vmap" in cfg and "new_vmap" in cfg:
        raise ValueError("Choose either modify_vmap or new_vmap")
    default = cfg.get("default", base.default)
    codes = cfg.get("new_vmap", cfg.get("modify_vmap", {}))
    if not isinstance(codes, dict):
        raise ValueError("Expected a mapping of names to codes")
    if "new_vmap" not in cfg:
        codes = dict(base.vmap) | codes
    if codes and not isinstance(default, (str, int, float)):
        raise ValueError("Expected a scalar enum default")
    if (
        codes
        and ("new_vmap" in cfg or "default" in cfg)
        and default not in codes
        and default not in codes.values()
    ):
        raise ValueError(f"Default {default!r} missing from vmap")
    expected = type(next(iter(base.vmap.values()))) if base.vmap else type(base.default)
    if any(type(code) is not expected for code in codes.values()):
        raise ValueError(f"Expected {expected.__name__} codes")
    if not codes and type(default) is not expected:
        raise ValueError(f"Expected {expected.__name__} default")
    return replace(base, default=default, vmap=codes)
