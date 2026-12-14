# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""OGR SupraBlock from Python, without a window (spec 017, H1, RF-1; decision 10).

A front, as the window and the MCP server: it calls the operations of the API (``api.ops``) on a workspace of its
own::

    from ogr_suprablock.api.client import Api

    api = Api()
    p = api.project_new()["project_id"]
    api.slope_geometry_set(p, face={"dip": 60.0, "height": 20.0})   # every value in internal units
    api.seismic_load_set(p, horizontal=0.1)                          # (kN, kPa, m, kN/m³, degrees)
    for failure in ("wedge", "planar", "toppling"):
        print(failure, api.results_table(p, analysis=failure)["min_fs"])
    api.project_save(p, path="slope.ogrsb")

Each method is an operation of the API with the same name and arguments; the first argument, when given without its
name, is the project (``project_id``). ``help(name)`` gives what an operation does, its kind and an example. An error
is raised as :class:`ClientError` with its message and ``info`` (code, field, value and reason, RF-3).
"""

from __future__ import annotations

import inspect
from typing import Any

from ogr_coreblock.automation.calls import error_info

from ogr_suprablock.api.catalog import KINDS, first_example
from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError, say


class ClientError(ApiError):
    """An error of an operation; ``info``: code, message, field, value and reason (RF-3)."""

    def __init__(self, error: ProjectError) -> None:
        super().__init__(error.said)
        self.info = error_info(error)
        self.path = getattr(error, "path", None)


class Api:
    """The operations of the API on a workspace of its own (``workspace``). ``auto_compute``: compute what is out of
    date after every change (as the window's «Auto Compute»)."""

    def __init__(self, auto_compute: bool = True) -> None:
        self.workspace = Workspace(auto_compute=auto_compute)

    def call(self, name: str, *args: Any, **arguments: Any) -> dict:
        """The operation ``name``; a first argument without its name is the project."""

        if args:
            if len(args) > 1 or "project_id" in arguments or name not in OPERATIONS \
                    or "project_id" not in inspect.signature(OPERATIONS[name]).parameters:
                raise TypeError(f"{name} takes its arguments by name (only the project may go first)")
            arguments["project_id"] = args[0]
        try:
            return call(self.workspace, name, **arguments)
        except ProjectError as error:
            raise ClientError(error) from None

    def operations(self) -> list[str]:
        return list(OPERATIONS)

    def help(self, name: str) -> str:
        """What operation ``name`` does, its arguments, its kind and an example."""

        if name not in OPERATIONS:
            raise ClientError(ApiError(say("api.unknown_operation", name=name)))
        parameters = list(inspect.signature(OPERATIONS[name]).parameters.values())[1:]
        signature = "(" + ", ".join(str(p) for p in parameters) + ")"
        example = first_example(name)
        return (f"{name}{signature}\n\n{inspect.cleandoc(OPERATIONS[name].__doc__ or '')}\n\n"
                f"Kind: {KINDS.get(name, '?')}"
                + (f"\nExample: {name}({', '.join(f'{k}={v!r}' for k, v in example.items())})" if example else ""))

    def __getattr__(self, name: str):
        if name.startswith("_") or name not in OPERATIONS:
            raise AttributeError(name)

        def operation(*args: Any, **arguments: Any) -> dict:
            return self.call(name, *args, **arguments)

        operation.__name__ = name
        operation.__doc__ = OPERATIONS[name].__doc__
        return operation

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(OPERATIONS))
