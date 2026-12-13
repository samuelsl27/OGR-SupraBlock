# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""``ogr-suprablock-batch``: the batch calculation from the command line (spec 017, RF-18; decision 24).

    ogr-suprablock-batch slope1.ogrsb slope2.ogrsb projects/ --output results [--format xlsx|csv]
    python -m ogr_suprablock --batch …                                  (the same, through the program)

Without Qt: the operation ``batch_run`` of the API. It writes a line per project with its state (and its reason) and
the summary written; it ends with 0 when every project was computed, 1 when one was not, 2 when the arguments are not
valid (and says why to the standard error).
"""

from __future__ import annotations

import argparse
import sys

from ogr_suprablock.core.messages import ProjectError


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ogr-suprablock-batch",
                                     description="Compute OGR SupraBlock projects in a batch and write their results "
                                                 "(spec 017). The projects are not changed.")
    parser.add_argument("paths", nargs="+", help=".ogrsb projects, or folders whose .ogrsb projects are computed")
    parser.add_argument("--output", required=True, help="folder of the results (made if it is not there)")
    parser.add_argument("--format", choices=("xlsx", "csv"), default="xlsx", help="format of the results (xlsx)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse(sys.argv[1:] if argv is None else argv)
    except SystemExit as stop:  # argparse said why to the standard error
        return 2 if stop.code else 0
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    try:
        result = call(Workspace(auto_compute=False), "batch_run", paths=args.paths, output_folder=args.output,
                      kind=args.format)
    except ProjectError as error:
        print(error.said.english, file=sys.stderr)
        return 2
    for entry in result["projects"]:
        line = f"{entry['name']}: {entry['state_text']}"
        why = entry.get("reason") or "; ".join(entry.get("warnings") or [])
        print(line + (f" ({why})" if why else ""))
    print(f"Summary: {result['summary']}")
    return 0 if all(e["state"] in ("computed", "duplicate") for e in result["projects"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
