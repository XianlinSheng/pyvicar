import sys
import importlib.util
from importlib.machinery import ModuleSpec
from hashlib import sha256
from threading import RLock
from pathlib import Path
from dataclasses import dataclass
from packaging.version import Version


def api_version():
    return Version("2.0.0")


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

    @property
    def case_yaml(self):
        return self.pva_src / "pyvicar_addons/case/case.yaml"


_import_lock = RLock()


def _namespace(name, directory):
    spec = ModuleSpec(name, loader=None, is_package=True)
    spec.submodule_search_locations = [str(directory)]
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    return mod


def _load_package(package):
    """Give each trusted installation a private namespace for relative imports."""
    if not package.is_dir():
        raise RuntimeError(f"Missing solver add-on package: {package}")
    name = "_pyvicar_addons_" + sha256(str(package).encode()).hexdigest()
    with _import_lock:
        if name in sys.modules:
            return sys.modules[name]
        init = package / "__init__.py"
        if init.is_file():
            spec = importlib.util.spec_from_file_location(name, init)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
        else:
            module = _namespace(name, package)
        try:
            # Case definitions come exclusively from case.yaml. Only explicitly
            # selected Python components are imported from the case directory.
            module.case = _namespace(name + ".case", package / "case")
            if init.is_file():
                spec.loader.exec_module(module)
            else:
                version = importlib.import_module(".version", name)
                module.min_api_version = version.min_api_version
                module.max_api_version = version.max_api_version
        except BaseException:
            for key in list(sys.modules):
                if key == name or key.startswith(name + "."):
                    del sys.modules[key]
            raise
        return module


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

    paths = AddonsPaths(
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
    package = paths.pva_src / "pyvicar_addons"
    if not paths.case_yaml.is_file():
        raise FileNotFoundError(
            f"Missing required ViCar3D case profile: {paths.case_yaml}"
        )
    addons_mod = _load_package(package)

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

    return addons_mod, paths
