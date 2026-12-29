from importlib import import_module

from pyvicar.addons_importer import import_addons
from pyvicar.config import Builders, ProfileError, read_config
from .case import Case
from .definitions import modify_report, modify_restart


def _resolve(package, path):
    parts = path.split(".") if isinstance(path, str) else []
    if (
        len(parts) < 3
        or parts[0] != "addon"
        or not all(s.isidentifier() for s in parts)
    ):
        raise ValueError(f"Expected addon.module.Class, got {path!r}")
    try:
        module = import_module("." + ".".join(parts[1:-1]), package.__name__)
        return getattr(module, parts[-1])
    except (ImportError, AttributeError) as exc:
        raise ValueError(f"Cannot resolve {path}: {exc}") from exc


def import_case(install_prefix):
    """Return a Case class bound to one solver installation and its compiled profile."""
    addon, paths = import_addons(install_prefix)
    path = paths.case_yaml
    attrs = {"runpath": paths.exe, "installs": paths, "__module__": addon.case.__name__}
    config = read_config(path)
    registry = Builders(lambda key: _resolve(addon, key))
    registry.register("modify_restart", modify_restart)
    registry.register("modify_report", modify_report)
    try:
        definition = registry.compile(Case, config)
    except ProfileError as exc:
        raise ProfileError(f"{path}: {exc}") from exc
    attrs.update(_case_definition=definition, _profile=config)
    return type("Case", (Case,), attrs)
