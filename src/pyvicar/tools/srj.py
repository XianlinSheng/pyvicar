import shutil
import re
import h5py
import numpy as np
from dataclasses import dataclass
from functools import partial
import pyvicar.tools.log as log


@dataclass
class SrjParams:
    n_omega: int
    omegas: np.ndarray


def preset36():
    return SrjParams(
        n_omega=36,
        omegas=np.array(
            [
                [297.7724258],
                [0.5002377712],
                [0.9571478258],
                [2.152616084],
                [0.5966655686],
                [6.296132447],
                [0.722842847],
                [0.5299004681],
                [1.426818452],
                [12.74917157],
                [0.5118302742],
                [3.06347303],
                [0.8214342569],
                [0.6502556805],
                [38.33900958],
                [1.148323483],
                [0.5575372581],
                [1.851813902],
                [0.5021453759],
                [4.789145161],
                [0.7683161051],
                [0.575508563],
                [20.56133703],
                [1.273845174],
                [0.5197583086],
                [2.543395235],
                [0.8837256681],
                [91.30355166],
                [0.6214142807],
                [0.5059897697],
                [3.776234975],
                [1.044237077],
                [0.6838090436],
                [8.675977693],
                [0.5424229022],
                [1.615558299],
            ]
        ),
    )


# rearrange srj omega list to stablize
# N is grid number nx or ny
def rearrange_omegas(omegas, multiplicities, n):
    kappamin = 2 * np.sin(np.pi / 2 / n) ** 2
    kappa = np.arange(kappamin, 2, kappamin)
    amplification = np.ones_like(kappa)

    # first omega is omega_0
    omegalist = [omegas[0]]
    amplification *= np.abs(1 - omegas[0] * kappa)  # current G(kappa) curve after applying omega

    # omega[0] used up, delete it
    omegas = omegas[1:]
    multiplicities = multiplicities[1:]

    # find the next best omega to apply
    while np.sum(multiplicities) > 0:
        # the best new omega theoretically, which reduces the maxima of current G curve to 0. (1 - kappa[i] * newomegabest = 0)
        newomegabest = 1 / kappa[np.argmax(amplification)]

        # the omega (index in the array) we have closest to above best theoretical omega
        bestomegai = np.argmin(np.abs(omegas - newomegabest))

        # set this as the next omega
        omegalist += [omegas[bestomegai]]
        amplification *= np.abs(1 - omegas[bestomegai] * kappa)

        # remove it if used up, otherwise decrease usable count by 1
        if multiplicities[bestomegai] == 1:
            omegas = omegas.tolist()
            multiplicities = multiplicities.tolist()
            del omegas[bestomegai], multiplicities[bestomegai]
            omegas = np.array(omegas)
            multiplicities = np.array(multiplicities)
        else:
            multiplicities[bestomegai] -= 1

    return np.array(omegalist)


# key example: P3N256
def read_omegas(key, grid_n=None, file="./srj_database.h5"):
    key = key.upper()
    splitted_keys = re.findall(r"[A-Z][0-9]+", key)
    path = "/".join(splitted_keys)

    n = int(re.search(r"[A-Za-z](\d+)", splitted_keys[1]).group(1))
    if grid_n is None:
        grid_n = n

    with h5py.File(file) as f:
        omegas = f[f"{path}/omegas"]
        multiplicities = f[f"{path}/Ms"]

        omegalist = rearrange_omegas(omegas, multiplicities, grid_n)

    arr = np.array(omegalist)[:, np.newaxis]
    return SrjParams(
        n_omega=arr.shape[0],
        omegas=arr,
    )


# key example: P3N256
def read_rearranged_omegas(key, file="./srj_rearranged_database.h5"):
    key = key.upper()
    splitted_keys = re.findall(r"[A-Z][0-9]+", key)
    path = "/".join(splitted_keys)

    with h5py.File(file) as f:
        omegalist = f[f"{path}/omegalist"]

        # omegalist is a reference of h5 dataset, so this must be done within f scope
        arr = np.array(omegalist)[:, np.newaxis]

    return SrjParams(
        n_omega=arr.shape[0],
        omegas=arr,
    )


# predefine database
def generate_database(name="./srj_database.h5"):
    with h5py.File(f"{name}", "w") as f:
        # total 2 omegas
        p2 = f.create_group("P2")

        p2_n16 = p2.create_group("N16")
        p2_n16.attrs["rho"] = 3.31
        p2_n16.create_dataset("omegas", data=np.array([32.60, 0.8630], dtype=float))
        p2_n16.create_dataset("Ms", data=np.array([1, 15], dtype=int))

        p2_n32 = p2.create_group("N32")
        p2_n16.attrs["rho"] = 3.81
        p2_n32.create_dataset("omegas", data=np.array([81.22, 0.9178], dtype=float))
        p2_n32.create_dataset("Ms", data=np.array([1, 30], dtype=int))

        p2_n64 = p2.create_group("N64")
        p2_n16.attrs["rho"] = 4.14
        p2_n64.create_dataset("omegas", data=np.array([190.2, 0.9532], dtype=float))
        p2_n64.create_dataset("Ms", data=np.array([1, 63], dtype=int))

        p2_n128 = p2.create_group("N128")
        p2_n16.attrs["rho"] = 4.34
        p2_n128.create_dataset("omegas", data=np.array([425.8, 0.9742], dtype=float))
        p2_n128.create_dataset("Ms", data=np.array([1, 130], dtype=int))

        p2_n256 = p2.create_group("N256")
        p2_n16.attrs["rho"] = 4.45
        p2_n256.create_dataset("omegas", data=np.array([877.8, 0.98555], dtype=float))
        p2_n256.create_dataset("Ms", data=np.array([1, 257], dtype=int))

        p2_n512 = p2.create_group("N512")
        p2_n16.attrs["rho"] = 4.52
        p2_n512.create_dataset("omegas", data=np.array([1972, 0.99267], dtype=float))
        p2_n512.create_dataset("Ms", data=np.array([1, 564], dtype=int))

        p2_n1024 = p2.create_group("N1024")
        p2_n16.attrs["rho"] = 4.55
        p2_n1024.create_dataset("omegas", data=np.array([4153, 0.99615], dtype=float))
        p2_n1024.create_dataset("Ms", data=np.array([1, 1172], dtype=int))

        # total 3 omegas
        p3 = f.create_group("P3")

        p3_n16 = p3.create_group("N16")
        p3_n16.attrs["rho"] = 5.71
        p3_n16.create_dataset(
            "omegas", data=np.array([64.66, 6.215, 0.7042], dtype=float)
        )
        p3_n16.create_dataset("Ms", data=np.array([1, 5, 21], dtype=int))

        p3_n32 = p3.create_group("N32")
        p3_n16.attrs["rho"] = 7.90
        p3_n32.create_dataset(
            "omegas", data=np.array([213.8, 11.45, 0.7616], dtype=float)
        )
        p3_n32.create_dataset("Ms", data=np.array([1, 7, 45], dtype=int))

        p3_n64 = p3.create_group("N64")
        p3_n16.attrs["rho"] = 10.2
        p3_n64.create_dataset(
            "omegas", data=np.array([684.3, 20.73, 0.8149], dtype=float)
        )
        p3_n64.create_dataset("Ms", data=np.array([1, 11, 106], dtype=int))

        p3_n128 = p3.create_group("N128")
        p3_n16.attrs["rho"] = 12.5
        p3_n128.create_dataset(
            "omegas", data=np.array([2114, 36.78, 0.8611], dtype=float)
        )
        p3_n128.create_dataset("Ms", data=np.array([1, 17, 252], dtype=int))

        p3_n256 = p3.create_group("N256")
        p3_n16.attrs["rho"] = 14.6
        p3_n256.create_dataset(
            "omegas", data=np.array([6319, 63.99, 0.8989], dtype=float)
        )
        p3_n256.create_dataset("Ms", data=np.array([1, 27, 625], dtype=int))

        p3_n512 = p3.create_group("N512")
        p3_n16.attrs["rho"] = 16.4
        p3_n512.create_dataset(
            "omegas", data=np.array([18278, 109.2, 0.9282], dtype=float)
        )
        p3_n512.create_dataset("Ms", data=np.array([1, 43, 1571], dtype=int))

        p3_n1024 = p3.create_group("N1024")
        p3_n16.attrs["rho"] = 17.8
        p3_n1024.create_dataset(
            "omegas", data=np.array([51769.1, 184.31, 0.95025], dtype=float)
        )
        p3_n1024.create_dataset("Ms", data=np.array([1, 68, 3955], dtype=int))

        # total 4 omegas
        p4 = f.create_group("P4")

        p4_n16 = p4.create_group("N16")
        p4_n16.attrs["rho"] = 7.40
        p4_n16.create_dataset(
            "omegas", data=np.array([80.154, 17.217, 2.6201, 0.62230], dtype=float)
        )
        p4_n16.create_dataset("Ms", data=np.array([1, 2, 8, 20], dtype=int))

        p4_n32 = p4.create_group("N32")
        p4_n16.attrs["rho"] = 11.3
        p4_n32.create_dataset(
            "omegas", data=np.array([289.46, 40.791, 4.0877, 0.66277], dtype=float)
        )
        p4_n32.create_dataset("Ms", data=np.array([1, 3, 14, 46], dtype=int))

        p4_n64 = p4.create_group("N64")
        p4_n16.attrs["rho"] = 16.6
        p4_n64.create_dataset(
            "omegas", data=np.array([1029.4, 95.007, 6.3913, 0.70513], dtype=float)
        )
        p4_n64.create_dataset("Ms", data=np.array([1, 5, 26, 114], dtype=int))

        p4_n128 = p4.create_group("N128")
        p4_n16.attrs["rho"] = 23.1
        p4_n128.create_dataset(
            "omegas", data=np.array([3596.4, 217.80, 9.9666, 0.74755], dtype=float)
        )
        p4_n128.create_dataset("Ms", data=np.array([1, 7, 50, 285], dtype=int))

        p4_n256 = p4.create_group("N256")
        p4_n16.attrs["rho"] = 30.8
        p4_n256.create_dataset(
            "omegas", data=np.array([12329, 492.05, 15.444, 0.78831], dtype=float)
        )
        p4_n256.create_dataset("Ms", data=np.array([1, 9, 86, 664], dtype=int))

        p4_n512 = p4.create_group("N512")
        p4_n16.attrs["rho"] = 39.0
        p4_n512.create_dataset(
            "omegas", data=np.array([41459, 1096.3, 23.730, 0.82597], dtype=float)
        )
        p4_n512.create_dataset("Ms", data=np.array([1, 12, 155, 1650], dtype=int))

        # total 5 omegas
        p5 = f.create_group("P5")

        p5_n16 = p5.create_group("N16")
        p5_n16.attrs["rho"] = 8.5
        p5_n16.create_dataset(
            "omegas",
            data=np.array([88.190, 30.122, 6.8843, 1.6008, 0.58003], dtype=float),
        )
        p5_n16.create_dataset("Ms", data=np.array([1, 2, 5, 12, 23], dtype=int))

        p5_n32 = p5.create_group("N32")
        p5_n16.attrs["rho"] = 14.0
        p5_n32.create_dataset(
            "omegas",
            data=np.array([330.57, 82.172, 13.441, 2.2402, 0.60810], dtype=float),
        )
        p5_n32.create_dataset("Ms", data=np.array([1, 2, 7, 20, 46], dtype=int))

        p5_n64 = p5.create_group("N64")
        p5_n16.attrs["rho"] = 22.0
        p5_n64.create_dataset(
            "omegas",
            data=np.array([1228.8, 220.14, 26.168, 3.1668, 0.63890], dtype=float),
        )
        p5_n64.create_dataset("Ms", data=np.array([1, 3, 10, 38, 106], dtype=int))

        p5_n128 = p5.create_group("N128")
        p5_n16.attrs["rho"] = 33.2
        p5_n128.create_dataset(
            "omegas",
            data=np.array([4522.0, 580.86, 50.729, 4.5018, 0.67161], dtype=float),
        )
        p5_n128.create_dataset("Ms", data=np.array([1, 3, 16, 73, 250], dtype=int))

        p5_n256 = p5.create_group("N256")
        p5_n16.attrs["rho"] = 48.3
        p5_n256.create_dataset(
            "omegas",
            data=np.array([16459, 1513.4, 97.832, 6.4111, 0.70531], dtype=float),
        )
        p5_n256.create_dataset("Ms", data=np.array([1, 4, 26, 142, 605], dtype=int))

        p5_n512 = p5.create_group("N512")
        p5_n16.attrs["rho"] = 67.7
        p5_n512.create_dataset(
            "omegas",
            data=np.array([59226, 3900.56, 187.53, 9.1194, 0.73905], dtype=float),
        )
        p5_n512.create_dataset("Ms", data=np.array([1, 6, 40, 277, 1500], dtype=int))


def node_omega_rearrange(path, obj, grid_n):
    # a struct
    splitted_keys = path.split("/")
    name = splitted_keys[-1]
    if re.match("N[0-9]+", name):
        n = int(re.search(r"[A-Za-z](\d+)", name).group(1))

        if grid_n is None:
            grid_n = n

        omegas = obj["omegas"]
        multiplicities = obj["Ms"]
        log.log_host(f"Rearranging {path} datasets, using grid_n = {grid_n}")

        obj.create_dataset("omegalist", data=rearrange_omegas(omegas, multiplicities, grid_n))
        # del obj['omegas']
        # del obj['Ms']


# rearrange database
def generate_rearranged_database(
    origdb="./srj_database.h5",
    rearrangeddb="./srj_rearranged_database.h5",
    grid_n=None,
):

    shutil.copy(origdb, rearrangeddb)
    with h5py.File(f"{rearrangeddb}", "a") as f:
        f.visititems(partial(node_omega_rearrange, grid_n=grid_n))
