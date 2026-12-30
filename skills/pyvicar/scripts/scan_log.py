"""Read a ViCar3D text log in order. Extract observations, without assigning a cause."""

import argparse
import csv
import math
import re
import sys
from pathlib import Path

step_pattern = re.compile(r"\bNTIME\s*=\s*(\d+)\s*,\s*Time\s*=\s*([^,\s]+)", re.IGNORECASE)
measure_pattern = re.compile(r"\bMax\s+(CFL|Divergence)\s*=\s*(\S+)", re.IGNORECASE)
residual_pattern = re.compile(r"^\s*(\d{4,})\s+(\S+)\s*(?:\(|$)")
extrema_pattern = re.compile(r"Min-Max of ([PUVW])\s*=\s*([^,\s]+),\s*(\S+)", re.IGNORECASE)
fresh_pattern = re.compile(r"Number of Actual\s+Fresh Cells\s*=\s*(\d+)", re.IGNORECASE)
rhs_pattern = re.compile(r"Sum Of Poisson RHS\s*=\s*(\S+)", re.IGNORECASE)
status_patterns = [
    ("stop", re.compile("reached stop time", re.IGNORECASE)),
    (
        "child",
        re.compile(r"returned non-zero exit status|died with <Signals?", re.IGNORECASE),
    ),
    ("wrapper", re.compile(r"^\s*rc=\d+")),
]
event_patterns = [
    ("aborting", r"\baborting\b"),
    ("normal_adjustment", r"zeroing out the small z-normal"),
    (
        "geometry",
        r"search_vertex_dotNorm:|2D body element has normal|nPtsBodyMarker .*does not match|error in ghost cell"
        r"|normal intercept might not be correct|intercept is too long"
        r"|failed to find four nodes surrounding an image point",
    ),
    ("ghost", r"ghost\s*cell (?:pressure|velocity) did not converge"),
    ("pressure", r"pressure did not converge"),
    ("velocity", r"velocity did not converge"),
    ("diverged", r"divergence detected"),
    ("fallback", r"back-up solution"),
    ("nonfinite", r"(?<!\w)(?:[+-]?inf(?:inity)?|nan)(?!\w)|=\s*\*{3,}"),
    (
        "process",
        r"forrtl:\s*(?:severe|error)\b|\bSIG(?:SEGV|TERM|KILL|ABRT|FPE|BUS)\b"
        r"|error while loading shared libraries|symbol lookup error"
        r"|mpi_abort|cannot open socket|out.of.memory|oom.kill|due to (?:time limit|node failure)"
        r"|\bjob\s+\d+\s+cancelled|command not found|killed by signal|memory allocation error",
    ),
    (
        "other",
        r"\bwarning[!:]|(?<!acceptable )\berror\s*:|\berror in\b|\bfatal\b|failed to converge|terminating\.\.\.",
    ),
]
event_patterns = [(key, re.compile(pattern, re.IGNORECASE)) for key, pattern in event_patterns]
phase_markers = [
    ("geometry", "initializing marker"),
    ("geometry", "setting up canonical bodies"),
    ("geometry", "calculating normal surface vector"),
    ("body", "moving the body"),
    ("iblank", "internal boundary"),
    ("iblank", "number of blank"),
    ("iblank", "iblank"),
    ("iblank", "rasteriz"),
    ("iblank", "search_vertex_dotnorm"),
    ("advection", "entering set_solve_ad"),
    ("advection", "solving advection-diffusion"),
    ("poisson", "solving the poisson"),
    ("update", "updating the velocity"),
    ("monitor", "monitoring simulation"),
    ("dump", "outputing fields"),
    ("dump", "outputting fields"),
    ("restart", "writing out restart"),
]
range_fields = [f"{field}_{bound}" for field in "puvw" for bound in ("min", "max")]
columns = [
    "line",
    "step",
    "time",
    "cfl",
    "divergence",
    *range_fields,
    "last_fresh_cells",
    "poisson_rhs",
    "pre_fallback_iter",
    "pre_fallback_residual",
    "prior_same_iter_residual",
    "last_poisson_iter",
    "last_poisson_residual",
    "phase",
    "signals",
]


def number(token):
    # Large exponents can be printed as 0.7521654+104 with the E omitted.
    token = re.sub(
        r"(?<=\d)([+-]\d{3,})$", r"E\1", token.rstrip(",").upper().replace("D", "E")
    )
    try:
        return float(token)
    except ValueError:
        return None


def scan(lines, observe):
    row = None
    phase = "setup"
    for lineno, line in enumerate(lines, 1):
        lower = line.lower()
        step = step_pattern.search(line)
        if step or "starting the simulation" in lower:
            if row is not None:
                yield row
            row = None
            phase = "step"
            if step:
                row = {
                    "line": lineno,
                    "step": int(step[1]),
                    "time": number(step[2]),
                    "phase": phase,
                    "signals": "",
                }
        for label, pattern in phase_markers:
            if pattern in lower:
                phase = label
                break
        if row is not None:
            row["phase"] = phase
            metric = measure_pattern.search(line)
            if metric:
                row[metric[1].lower()] = number(metric[2])
            elif match := extrema_pattern.search(line):
                field = match[1].lower()
                row[field + "_min"] = number(match[2])
                row[field + "_max"] = number(match[3])
            elif match := fresh_pattern.search(line):
                row["last_fresh_cells"] = int(match[1])
            elif match := rhs_pattern.search(line):
                row["poisson_rhs"] = number(match[1])
            elif phase == "poisson":
                if "back-up solution" in lower:
                    for field in ("iter", "residual"):
                        row["pre_fallback_" + field] = row.pop(
                            "last_poisson_" + field, None
                        )
                    row.pop("prior_same_iter_residual", None)
                match = residual_pattern.match(line)
                if match:
                    row.pop("prior_same_iter_residual", None)
                    if row.get("last_poisson_iter") == int(match[1]):
                        row["prior_same_iter_residual"] = row["last_poisson_residual"]
                    row["last_poisson_iter"] = int(match[1])
                    row["last_poisson_residual"] = number(match[2])
        for key, pattern in event_patterns:
            if pattern.search(line):
                observe(key, lineno, row, phase, line.strip())
                if row is not None and key not in row["signals"].split():
                    row["signals"] = (row["signals"] + " " + key).strip()
                break
        for key, pattern in status_patterns:
            if pattern.search(line):
                observe(key, lineno, row, phase, line.strip())
        if "total simulation time:" in lower:
            observe("footer", lineno, row, phase, line.strip())
            if row is not None:
                yield row
                row = None
            phase = "setup"
    if row is not None:
        yield row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "file", type=Path, help="one solver stdout, stderr, or combined text log"
    )
    ap.add_argument(
        "--csv", action="store_true", help="send one row per logged NTIME to stdout"
    )
    args = ap.parse_args()
    events = {}

    def observe(key, i, r, phase, msg):
        if key not in events:
            step = r["step"] if r else "?"
            events[key] = [0, f"L{i} step {step} ({phase}) {msg[:180]}"]
        events[key][0] += 1

    count = monitors = 0
    peaks = {}
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=columns)
        writer.writeheader()
    with args.file.open(errors="replace") as f:
        for row in scan(f, observe):
            if args.csv:
                writer.writerow(row)
                continue
            count += 1
            if count == 1:
                first = row
            last = row
            if "cfl" in row:
                monitors += 1
                last_monitor = row["step"]
            for k in ("cfl", "divergence", "last_poisson_iter", "last_poisson_residual", *range_fields):
                v = row.get(k)
                if (
                    v is not None
                    and math.isfinite(v)
                    and (
                        k not in peaks
                        or (v < peaks[k][0] if k.endswith("_min") else v > peaks[k][0])
                    )
                ):
                    peaks[k] = (v, row["step"], row["line"])
    if args.csv:
        return
    print("Logged NTIME rows", count)
    print(
        "Rows with Max CFL",
        monitors,
        "last such step",
        last_monitor if monitors else "-",
    )
    if count:
        print(
            "First and last logged steps",
            first["step"],
            last["step"],
            "last time",
            last["time"],
            "last observed phase",
            last["phase"],
        )
        for k, (v, step, line) in peaks.items():
            print(
                "Lowest finite" if k.endswith("_min") else "Peak finite",
                k,
                v,
                "at step",
                step,
                "row starts at line",
                line,
            )
    for key, (n, msg) in events.items():
        print(key, n, "first", msg)
    if "aborting" in events:
        print("Abort message present. A timing footer or status 0 can follow an abort.")
    if not count and "footer" in events:
        print("Timing footer with no NTIME rows. Verify whether any steps ran.")
    if "footer" not in events:
        print("No total simulation time footer found in this file.")


if __name__ == "__main__":
    main()
