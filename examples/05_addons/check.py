"""Exercise both migrations in disposable copies of installed Python add-ons."""

from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory

from pyvicar import import_case

here = Path(__file__).resolve().parent


def overlay(versions, target, solver):
    installed = versions / solver
    prefix = target / solver
    src = Path("lib/pyvicar_addons/src")
    copytree(installed / src, prefix / src, ignore=ignore_patterns("__pycache__"))
    for layer in ("shared", solver):
        copytree(here / layer, prefix / src, dirs_exist_ok=True)
    for name in ("bin", "etc"):
        (prefix / name).symlink_to(installed / name, target_is_directory=True)
    return prefix


def main():
    versions = Path.home() / "opt/ViCar3D/versions"
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        installs = {name: overlay(versions, base, name) for name in ("common", "gpu")}
        expected = {"common": (15, "scalar"), "gpu": (14, "fsi")}
        for first, second in (("common", "gpu"), ("gpu", "common")):
            order = (first, second, first)
            classes = [import_case(installs[name]) for name in order]
            for index, (name, cls) in enumerate(zip(order, classes)):
                code, pack = expected[name]
                case = cls(base / f"{first}_{index}_wing")
                case.job.enable()
                case.input.poisson.solver_type = "srj"
                body, _, wing = case.misc.append_ib2_membrane("wing", (5, 3), (0, 0, 0))
                wing.du, wing.dv = 0.25, 0.5
                assert wing.i_body.value == 1
                assert case.input.ib.i_ib.value == 1
                assert case.input.ib.iblank.value == (4 if name == "gpu" else 1)
                assert case.input.misc.stop_time.value == 9e99
                if name == "gpu":
                    assert case.input.misc.i_comm.value == 1
                    assert case.misc.ib2.i_restart.value == 0
                    body.fsi.enable()
                    body.fsi.youngs_mod = 1500.0
                else:
                    assert case.input.misc.restart_autodetect.value == 0
                    assert "i_restart" not in case.misc.ib2.keys()
                case.write()
                text = (case.path / "input.dat").read_text()
                for field in (
                    "i_restart_acou",
                    "i_draglift",
                    "i_ib",
                    "iblank",
                    "itermax",
                    "resmax",
                    "stop_time",
                ):
                    assert field in text
                assert "i_body" in (case.path / "ib2_in.dat").read_text()
                if name == "gpu":
                    assert (
                        "youngs_mod"
                        in (case.path / "canonical_body_in.dat").read_text()
                    )
                assert body.general.motion_type.value == code
                assert case.installs.root.name == name
                assert (case.path / "ib2_in.dat").is_file()
                assert (case.path / "SRJ_params_in_AD.dat").exists() == (name == "gpu")
                assert list(case.restart.keys()) == ["flow", "body", pack, "ib2"]
                assert (
                    str(installs[name] / "bin/ViCar3D")
                    in (case.path / "job").read_text()
                )
                if name == "gpu":
                    assert case.job.partition.value == "a100"
                    assert case.job.ntasks_per_node.value == 4
                print(name, case.job.partition.value, list(case.restart.keys()), code)


if __name__ == "__main__":
    main()
