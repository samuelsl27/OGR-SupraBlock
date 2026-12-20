# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Entry script of the frozen OGR SupraBlock (spec 021, RF-4).

``freeze_support()`` first: the probabilistic analysis starts its processes with «spawn» (spec 012), and in a frozen
program each one is this executable again, which must run its task and end instead of opening a window.
"""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()

    from ogr_suprablock.__main__ import main

    raise SystemExit(main())
