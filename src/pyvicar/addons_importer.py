import sys
import importlib
from pathlib import Path
from dataclasses import dataclass
from packaging.version import Version


def api_version():
    return Version("1.0.3")


def assert_api_version(ver_min, ver_max):
    if isinstance(ver_min, str):
        ver_min = Version(ver_min)
    if isinstance(ver_max, str):
        ver_max = Version(ver_max)
    ver_self = api_version()
    if ver_self < ver_min:
        raise RuntimeError(
            f"API version not compatible, requiring higher pyvicar version >= v{ver_min}, but using v{ver_self}"
        )

    if ver_self >= ver_max:
        raise RuntimeError(
            f"API version not compatible, requiring lower pyvicar version < v{ver_max}, but using v{ver_self}"
        )


@dataclass
class AddonsPaths:
    root: Path
    bin: Path
    lib: Path
    etc: Path
    exe: Path
    pva: Path
    pva_src: Path
    pva_examples: Path
    modulefiles: Path
    module_vicar3d: Path
    version: str


def import_addons(install_prefix):
    root = Path(install_prefix).expanduser().resolve()
    bin = root / "bin"
    lib = root / "lib"
    etc = root / "etc"
    exe = bin / "ViCar3D"
    pva = lib / "pyvicar_addons"
    pva_src = pva / "src"
    pva_examples = pva / "examples"
    modulefiles = etc / "modulefiles"
    modulefiles_vicar3d = modulefiles / "vicar3d"

    if not root.is_dir():
        raise RuntimeError(f"Specified import path {root} does not exist")

    if not exe.is_file():
        raise RuntimeError(
            f"Target path is not a correctly installed ViCar3D distribution: {install_prefix}, expecting a bin/ViCar3D executable"
        )

    if not pva_src.is_dir():
        raise RuntimeError(
            f"Target path is not a correctly installed ViCar3D distribution: {install_prefix}, expecting a lib/pyvicar_addons/src/ pyvicar support impl folder"
        )

    if not modulefiles_vicar3d.is_dir():
        raise RuntimeError(f"Missing ViCar3D module directory: {modulefiles_vicar3d}")

    module_files = list(modulefiles_vicar3d.iterdir())
    if len(module_files) != 1 or not module_files[0].is_file():
        raise RuntimeError(
            f"Expected exactly one version-named module file in {modulefiles_vicar3d}"
        )
    version = module_files[0].name.removesuffix(".lua")
    if not version or version.startswith("."):
        raise RuntimeError(f"Invalid ViCar3D module name: {module_files[0].name}")

    sys.path.insert(0, str(pva_src))
    try:
        addons_mod = importlib.import_module("pyvicar_addons")
    except AttributeError:
        raise RuntimeError(
            "Target not correctly installed, expecting an importable module at lib/pyvicar_addons/src/pyvicar_addons"
        )
    finally:
        sys.path.pop(0)

    try:
        ver_min = addons_mod.min_api_version()
    except AttributeError:
        raise RuntimeError(
            "Corrupted addons, expecting a min_api_version function in lib/pyvicar_addons/src/pyvicar_addons module root"
        )

    try:
        ver_max = addons_mod.max_api_version()
    except AttributeError:
        raise RuntimeError(
            "Corrupted addons, expecting a max_api_version function in lib/pyvicar_addons module root"
        )

    assert_api_version(ver_min, ver_max)

    return addons_mod, AddonsPaths(
        root,
        bin,
        lib,
        etc,
        exe,
        pva,
        pva_src,
        pva_examples,
        modulefiles,
        modulefiles_vicar3d,
        version,
    )
