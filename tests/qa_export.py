"""Offline allowlist. Never copy inputs to the handoff or upload anything."""
import argparse
import json
from pathlib import Path

EXPECTED = {f"G{i:02}" for i in range(1, 22)}


def canonical(rows):
    if set(rows) != EXPECTED or any(type(value) is not bool for value in rows.values()):
        raise ValueError("Expected exactly G01-G21 as booleans")
    return (json.dumps(rows, sort_keys=True, indent=2) + "\n").encode("ascii")


def validate(folder):
    path = folder / "summary.json"
    if (folder.is_symlink() or set(folder.iterdir()) != {path} or path.is_symlink()
            or not path.is_file() or getattr(folder, 'is_junction', lambda: False)()):
        raise ValueError("Only summary.json is allowed")
    raw = path.read_bytes()
    if raw != canonical(json.loads(raw)):
        raise ValueError("Noncanonical or unexpected data")


def export(paths, dest):
    rows = {}
    for src in paths:
        data = json.loads(src.read_bytes())
        if data.get("errors") != [] or not EXPECTED.intersection(data):
            raise ValueError("Missing results or page errors")
        for case in EXPECTED.intersection(data):
            row = data[case]
            checks = row.get("checks")
            if (case in rows or "error" in row or "skipped" in row or not checks
                    or not isinstance(checks, dict)
                    or any(type(v) is not bool for v in checks.values())
                    or row.get("ok") is True and not all(checks.values())):
                raise ValueError(f"Unusable or repeated case {case}")
            rows[case] = row["ok"]
    output = canonical(rows)
    dest.mkdir(exist_ok=False)
    with (dest / "summary.json").open("xb") as f:
        f.write(output)
    validate(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("results", nargs="*", type=Path, help="Omit to check existing export")
    args = cli.parse_args()
    if args.results:
        export(args.results, args.directory)
    else:
        validate(args.directory)
