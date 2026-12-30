"""Read selected numeric settings from pyvicar 2.x input.dat files without importing a solver."""

import argparse
import json
import math
import re
from pathlib import Path


# Match names within their printed section. Common and GPU can use different
# codes, row positions and optional groups, including several solver limits.
field_names = {
    "parallel": "npx npy ngl",
    "domain": (
        "i_restart i_flow i_acou user_wall_vel n_dim flow_type nx ny nz xgrid_unif xout ygrid_unif yout "
        "zgrid_unif zout uinit vinit winit fully_developed_profile ic_in"
    ),
    "time_step": (
        "n_steps n_monitor n_dump n_restart n_probe n_init n_dump_init "
        "i_draglift re dt frac_step advec_scheme"
    ),
    "hybridization": "upwind_weight i_direct_forcing",
    "ib": "i_ib iblank i_cc i_ssmp form",
    "ad": "itermax resmax",
    "poisson": "solver_type itermax resmax check_interval",
    "les": "turb_active turb_model",
    "fea": "iflux jflux kflux",
    "wall_time": "i_scalar",
    "misc": "stop_time restart_autodetect restart_autocopy bicg_precond i_comm solver_type_ad",
    "misc.laplace": "ivdv solver_type itermax restol",
    "misc.formats": "fields marker spline report compress",
}
# A pressure row on every face includes an identically named i_user flag.
# Keep the face in each location, as in c.input.pbc.x1.i_user.
face_names = ("x1", "x2", "y1", "y2", "z1", "z2")
for face in face_names:
    field_names[f"bc.{face}"] = " ".join(
        name + face for name in ("bc", "u", "v", "w", "frequ", "freqv", "freqw", "beta")
    )
    field_names[f"pbc.{face}"] = f"pbc{face} ppp{face} i_user"

required_fields = {
    "parallel": "npx npy",
    "domain": "nx ny nz n_dim i_restart",
    "time_step": "n_steps dt re n_dump n_probe n_restart",
    "poisson": "solver_type itermax resmax",
}
section_pattern = re.compile(r"^=+.*\(([a-z_0-9.]+)\)=+$")
face_pattern = re.compile(r"^-+.*\(([xyz][12])\)-+$")
annotation_pattern = re.compile(r"\[[^\]]*\]|\([^()]*\)")


def number(token):
    if re.fullmatch(r"[+-]?\d+", token):
        return int(token)
    value = float(token.lower().replace("d", "e"))
    if not math.isfinite(value):
        raise ValueError("nonfinite value")
    return value


def scan(lines):
    """Return qualified values and one-based line numbers of their value rows."""
    values, locations = {}, {}
    headers = {}
    group = section = None
    for index, row in enumerate(lines):
        row = row.strip()
        if row.startswith("=="):
            match = section_pattern.fullmatch(row)
            group = section = match[1] if match else None
            if section in field_names or section in ("bc", "pbc"):
                if section in headers:
                    raise ValueError(
                        f"repeated {section} section at lines {headers[section]} and "
                        f"{index + 1}, check for appended input blocks"
                    )
                headers[section] = index + 1
            continue
        if row.startswith("--") and group in ("bc", "pbc"):
            match = face_pattern.fullmatch(row)
            if not match:
                raise ValueError(f"unrecognized {group} face at line {index + 1}")
            section = f"{group}.{match[1]}"
            continue
        if section not in field_names or not row or not row[0].isalpha():
            continue
        # Strip option maps and nested descriptions before splitting labels.
        while annotation_pattern.search(row):
            row = annotation_pattern.sub("", row)
        names = row.split()
        if group in ("bc", "pbc") and names and names[0] != section.replace(".", ""):
            raise ValueError(f"line {index + 1} has inconsistent labels under {section}")
        selected = set(names).intersection(field_names[section].split())
        if not selected:
            continue
        tokens = lines[index + 1].split() if index + 1 < len(lines) else []
        if len(names) != len(tokens):
            raise ValueError(f"line {index + 1} expects {len(names)} values, got {len(tokens)}")
        for name, token in zip(names, tokens):
            if name not in selected:
                continue
            key = f"{section}.{name}"
            if key in values:
                raise ValueError(f"repeated {key} at lines {locations[key]} and {index + 2}")
            try:
                values[key] = number(token)
            except ValueError as exc:
                raise ValueError(f"invalid {key} at line {index + 2} ({token})") from exc
            locations[key] = index + 2
    required = {f"{s}.{k}" for s, keys in required_fields.items() for k in keys.split()}
    missing = sorted(required.difference(values))
    if missing:
        raise ValueError("missing core fields in this format — " + ", ".join(missing))
    return {"values": values, "lines": locations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="case directory or input.dat")
    parser.add_argument("--json", action="store_true", help="emit a list with value line numbers")
    args = parser.parse_args()
    reports = []
    for path in args.paths:
        if path.is_dir():
            path = path / "input.dat"
        try:
            result = scan(path.read_text(encoding="utf-8").splitlines())
        except (OSError, ValueError) as exc:
            result = {"error": str(exc)}
        reports.append({"path": str(path), **result})
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for report in reports:
            print(report["path"])
            if "error" in report:
                print("  ERROR", report["error"])
                continue
            for key, value in report["values"].items():
                print(f"  L{report['lines'][key]:<4} {key} = {value}")
    return int(any("error" in report for report in reports))


if __name__ == "__main__":
    raise SystemExit(main())
