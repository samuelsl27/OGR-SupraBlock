# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""``python -m ogr_suprablock.mcp_server`` (under the guard: Windows imports the main module again in a child)."""

if __name__ == "__main__":
    import sys

    from ogr_suprablock.mcp_server.cli import main

    sys.exit(main())
