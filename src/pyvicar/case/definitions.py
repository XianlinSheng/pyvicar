"""Case-specific definitions for the two named collections."""

from dataclasses import dataclass, replace
from keyword import iskeyword
import re

from pyvicar.config import Definition
from .restart import Restart
from .report import Report


@dataclass(frozen=True)
class DefRestart(Definition):
    packs: tuple = ("flow", "body")
    allowed = ("modify_restart",)

    def build(self, parent, name):
        return Restart(parent, [{"prefix": key} for key in self.packs])


@dataclass(frozen=True)
class DefReport(Definition):
    lists: tuple = ()
    allowed = ("modify_report",)

    def build(self, parent, name):
        return Report(parent, [{"prefix": key, "list": True} for key in self.lists])


def _extend(owner, current, cfg, option):
    if cfg.keys() != {option} or not isinstance(cfg[option], list):
        raise ValueError(f"Expected {option} as a list")
    keys = list(current)
    for key in cfg[option]:
        if (
            not isinstance(key, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]*", key)
            or iskeyword(key)
            or key in keys
            or hasattr(owner, key)
        ):
            raise ValueError(f"Invalid or duplicate {option} name {key!r}")
        keys.append(key)
    return tuple(keys)


def modify_restart(builders, base, cfg, where):
    return replace(base, packs=_extend(Restart, base.packs, cfg, "add_packs"))


def modify_report(builders, base, cfg, where):
    return replace(base, lists=_extend(Report, base.lists, cfg, "add_lists"))
