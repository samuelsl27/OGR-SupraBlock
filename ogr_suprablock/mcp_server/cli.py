# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""``ogr-suprablock-mcp``: the MCP server over stdio (spec 017, RF-7, RF-9; decision 11).

Nothing is written to the standard output: over stdio that stream is the protocol. Messages and the log go to the
standard error (or ``--log-file``).
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ogr-suprablock-mcp",
                                     description="MCP server of OGR SupraBlock (rock slope stability: planar, wedge "
                                                 "and toppling failure), over stdio.")
    parser.add_argument("--workdir", help="The only folder where the server opens and writes files (projects, "
                                          "results, reports); relative paths are taken from it. Default: the current "
                                          "folder.")
    parser.add_argument("--no-window", action="store_true",
                        help="Never act on the projects of an open window of the program.")
    parser.add_argument("--log-file", help="Write the log here instead of the standard error.")
    parser.add_argument("--version", action="store_true", help="Write the version (to the standard error) and end.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse(sys.argv[1:] if argv is None else argv)
    from ogr_suprablock import __version__

    if args.version:
        print(f"ogr-suprablock-mcp {__version__}", file=sys.stderr)
        return 0
    target = {"filename": args.log_file} if args.log_file else {"stream": sys.stderr}
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s", **target)
    try:
        import mcp  # noqa: F401
    except ImportError:
        print('The MCP SDK is not installed. Install the extra:\n    pip install "ogr-suprablock[mcp]"',
              file=sys.stderr)
        return 3
    if args.workdir and not Path(args.workdir).is_dir():
        print(f"--workdir {args.workdir} is not a folder.", file=sys.stderr)
        return 2
    from ogr_suprablock.mcp_server.server import build_server

    build_server(workdir=args.workdir, window=not args.no_window).run("stdio")
    return 0
