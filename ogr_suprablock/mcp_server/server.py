# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The MCP tools: one per operation of the API, made from the operation (spec 017, RF-4, RF-7 to RF-11; decisions 12
to 17; as OGR InfraBlock's spec 015).

Each tool takes the signature of its operation — without the workspace and without what a call from outside cannot
give (``api.catalog.HIDDEN``: functions and pictures of the window) —, ``project_id`` optional while one project is
open, the types of its parameters (the SDK writes the schema from them) and a description: the docstring of the
operation, a line of units (RF-4) and its first example of the catalogue. A parameter has the description of the
catalogue's common ones or is named in the docstring (a test checks it). Written from the operations, the tools cannot
drift from the API, as hand-written ones can.

The calls go through ``api.bridge.Router``: to the window of the program when it is open, else to the server's own
projects (RF-8). Every path is taken from the working folder and must stay inside it (RF-9). The long calls are jobs
(RF-10). This module imports the SDK; the package does not. It makes no network call: the protocol goes over stdio
and the channel with the window is local (RF-11).
"""

from __future__ import annotations

import inspect
import json
import logging
import math
import typing
from pathlib import Path
from typing import Annotated, Any, Optional

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from ogr_suprablock import __version__
from ogr_suprablock.api import catalog
from ogr_suprablock.api.bridge import Router
from ogr_suprablock.api.errors import error_info
from ogr_suprablock.api.jobs import CANCELLED, DONE, Jobs
from ogr_suprablock.api.ops import OPERATIONS
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.mcp_server.guide import GUIDE, INSTRUCTIONS, SOURCE_URL

log = logging.getLogger("ogr_suprablock.mcp")

#: RF-4: the line every description ends with
UNITS_LINE = "Values in internal units: kN, kPa, m, kN/m3, degrees."
#: the open-ended operations (``**fields``) and the description of their one parameter
OPEN_ENDED = {"mode_filter_set": "The options of the failure mode filter and their values, as mode_filter_get writes "
                                 "them (applied, both, joint_1, joint_2, basal, stable…).",
              "summary_set": "The fields of the project summary and their values, as summary_get writes them (title, "
                             "analysis, author, company, comments…).",
              "report_options_set": "The options of the report and their values, as report_options_get writes them "
                                    "(sections, comments, style, header, footer, watermark…)."}
OPEN_ENDED_NAME = "fields"


def _json_safe(value: Any) -> Any:
    """Infinity as «inf» (an unconditionally stable block), NaN as null: JSON has neither."""

    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return value
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, bytes):
        return f"<{len(value)} bytes>"
    if hasattr(value, "item") and callable(value.item):  # a number of NumPy
        return _json_safe(value.item())
    return value


def _clean(annotation: Any) -> Any:
    """A type a client can send: a path as a text."""

    if annotation is Path:
        return str
    origin = typing.get_origin(annotation)
    if origin in (typing.Union, getattr(__import__("types"), "UnionType", None)):
        args = tuple(dict.fromkeys(_clean(a) for a in typing.get_args(annotation)))
        if len(args) == 1:
            return args[0]
        result = args[0]
        for arg in args[1:]:
            result = result | arg
        return result
    return annotation


def _hints(operation) -> dict:
    try:
        return typing.get_type_hints(operation)
    except Exception:  # noqa: BLE001  (a hint that names what only the type checker sees: the schema says Any)
        return {}


def _documented(name: str, parameter: str) -> str | None:
    """The description of a parameter: the catalogue's, or a pointer to the docstring that names it."""

    if parameter in catalog.PARAMETERS:
        return catalog.PARAMETERS[parameter]
    if f"``{parameter}``" in (OPERATIONS[name].__doc__ or ""):
        return f"«{parameter}»: see the description of the tool."
    return None


def tool_parameters(name: str) -> list[inspect.Parameter]:
    """The parameters of the tool of operation ``name``, with their types and descriptions (decision 12)."""

    operation = OPERATIONS[name]
    hints = _hints(operation)
    out = []
    for parameter in list(inspect.signature(operation).parameters.values())[1:]:
        if parameter.name in catalog.HIDDEN:
            continue
        if parameter.kind is inspect.Parameter.VAR_KEYWORD:
            if name in OPEN_ENDED:
                annotation = Annotated[Optional[dict[str, Any]], Field(description=OPEN_ENDED[name])]
                out.append(inspect.Parameter(OPEN_ENDED_NAME, inspect.Parameter.KEYWORD_ONLY, default=None,
                                             annotation=annotation))
            continue
        hint = _clean(hints.get(parameter.name, Any))
        default = parameter.default
        if parameter.name == "project_id":
            hint, default = Optional[str], None
        description = _documented(name, parameter.name) or f"«{parameter.name}»."
        if default is inspect.Parameter.empty:
            out.append(inspect.Parameter(parameter.name, inspect.Parameter.KEYWORD_ONLY,
                                         annotation=Annotated[hint, Field(description=description)]))
        else:
            if default is None:
                hint = Optional[hint]
            out.append(inspect.Parameter(parameter.name, inspect.Parameter.KEYWORD_ONLY,
                                         default=default if not isinstance(default, tuple) else list(default),
                                         annotation=Annotated[hint, Field(description=description)]))
    return out


def tool_description(name: str) -> str:
    """RF-4, RF-7, decision 12: the docstring of the operation, the line of units and its example."""

    text = inspect.cleandoc(OPERATIONS[name].__doc__ or name)
    example = catalog.first_example(name)
    parts = [text, UNITS_LINE]
    if example is not None:
        parts.append("Example: " + json.dumps(example, ensure_ascii=False))
    return "\n\n".join(parts)


class Server:
    """What the tools share: where the calls go, the jobs and the working folder."""

    def __init__(self, router: Router, workdir: str | Path | None) -> None:
        self.router = router
        self.workdir = (Path(workdir) if workdir else Path.cwd()).resolve()
        self.jobs = Jobs()

    def error(self, error: BaseException) -> ToolError:
        if isinstance(error, ProjectError):
            info = error_info(error)
            extra = "".join(f"; {k}: {info[k]}" for k in ("field", "value") if info[k] is not None)
            return ToolError(f"[{info['code']}] {info['message']}{extra}")
        log.exception("tool failed")
        said = say("api.internal", operation="tool", kind=type(error).__name__, detail=str(error))
        return ToolError(f"[api.internal] {said.english}")

    def answer(self, result: Any) -> Any:
        return _json_safe(result)

    def inside(self, value: Any) -> Any:
        """RF-9 (decision 13): a path taken from the working folder when relative, resolved, and refused when it is
        outside the working folder."""

        if isinstance(value, (list, tuple)):
            return [self.inside(v) for v in value]
        if not isinstance(value, str) or not value:
            return value
        path = Path(value)
        resolved = (path if path.is_absolute() else self.workdir / path).resolve()
        if not resolved.is_relative_to(self.workdir):
            raise ApiError(say("mcp.outside_workdir", path=value, workdir=str(self.workdir)))
        return str(resolved)

    def arguments(self, name: str, given: dict) -> dict:
        arguments = {k: v for k, v in given.items() if v is not None}
        if name in OPEN_ENDED:
            arguments.update(arguments.pop(OPEN_ENDED_NAME, None) or {})
        for parameter in catalog.PATHS:
            if parameter in arguments:
                arguments[parameter] = self.inside(arguments[parameter])
        parameters = inspect.signature(OPERATIONS[name]).parameters
        if "project_id" in parameters and "project_id" not in arguments \
                and parameters["project_id"].default is inspect.Parameter.empty:
            projects = self.router.call("project_list")["projects"]
            if len(projects) != 1:
                raise ApiError(say("api.project_needed", count=len(projects)))
            arguments["project_id"] = projects[0]["project_id"]
        if name == "project_save" and "path" not in arguments:
            # RF-9: saving to the file the project came from is writing a file too
            found = next((p for p in self.router.call("project_list")["projects"]
                          if p["project_id"] == arguments.get("project_id")), None)
            if found is not None and found["path"]:
                self.inside(found["path"])
        return arguments

    def run(self, name: str, given: dict) -> Any:
        try:
            arguments = self.arguments(name, given)
            if name in catalog.LONG:
                return self.job(name, arguments)
            return self.answer(self.router.call(name, **arguments))
        except ToolError:
            raise
        except Exception as error:  # noqa: BLE001  (RF-3: every failure said)
            raise self.error(error) from None

    def job(self, name: str, arguments: dict) -> Any:
        """RF-10 (decision 16): a long operation in a job; its result when it ends within the wait."""

        window = self.router.target()
        parameters = inspect.signature(OPERATIONS[name]).parameters
        if window is not None:
            def function(cancelled, progress):
                try:
                    return window.call(name, **arguments)
                except ProjectError as error:
                    if error.said.code == "compute.cancelled":  # the window's Cancel, or job_cancel
                        raise CalculationCancelled() from None
                    raise

            on_cancel = lambda: window.cancel(arguments.get("project_id"))  # noqa: E731
        else:
            def function(cancelled, progress):
                extra = {}
                if "cancelled" in parameters:
                    extra["cancelled"] = cancelled
                if "progress" in parameters:
                    extra["progress"] = progress
                return self.router.call(name, **arguments, **extra)

            on_cancel = None
        job = self.jobs.start(name, function, on_cancel)
        if self.jobs.wait(job):
            return self.job_answer(job)
        return self.answer(job.as_dict())

    def job_answer(self, job) -> Any:
        if job.state == DONE:
            return self.answer(job.result)
        if job.state == CANCELLED:
            return self.answer(job.as_dict())
        raise self.error(job.error)


def build_server(router: Router | None = None, workdir: str | Path | None = None, window: bool = True) -> MCPServer:
    """An ``MCPServer`` with a tool per operation of the API and those of the server, over ``router`` (by default:
    the window when it is open, else a workspace of its own that computes after each change)."""

    router = router or Router(Workspace(auto_compute=True), window=window)
    state = Server(router, workdir)
    server = MCPServer("ogr-suprablock", title="OGR SupraBlock",
                       description="Rock slope stability against planar, wedge and toppling failure: water, loads, "
                                   "seismic force, support, sensitivity, probabilistic, persistence and bench design "
                                   "analyses, report and batch calculation.",
                       instructions=INSTRUCTIONS, version=__version__, website_url=SOURCE_URL)
    registered: list[str] = []

    def hints(name: str) -> ToolAnnotations:
        if catalog.KINDS.get(name, "edit") == "read":
            return ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)
        return ToolAnnotations(readOnlyHint=False, destructiveHint=name in catalog.DESTRUCTIVE, openWorldHint=False)

    for name in OPERATIONS:
        parameters = tool_parameters(name)

        def make(_name=name):
            def function(**given):
                return state.run(_name, given)

            function.__name__ = _name
            function.__signature__ = inspect.Signature(parameters, return_annotation=Any)
            function.__annotations__ = {p.name: p.annotation for p in parameters} | {"return": Any}
            return function

        server.add_tool(make(), name=name, description=tool_description(name), annotations=hints(name),
                        structured_output=False)
        registered.append(name)

    def own(name: str, read_only: bool = True):
        def decorate(function):
            server.add_tool(function, name=name, description=inspect.cleandoc(function.__doc__ or name),
                            annotations=ToolAnnotations(readOnlyHint=read_only, idempotentHint=read_only,
                                                        openWorldHint=False),
                            structured_output=False)
            registered.append(name)
            return function

        return decorate

    @own("server_info")
    def server_info() -> Any:
        """RF-8: what this server is, where the next calls go (the window of the program, with its process and
        version, or the server's own projects), its working folder (the only folder where it opens and writes files),
        the units and the open projects. Call it first."""

        try:
            status = state.router.status()
            projects = state.router.call("project_list")["projects"]
        except Exception as error:  # noqa: BLE001
            raise state.error(error) from None
        return _json_safe({"server": "ogr-suprablock", "version": __version__, "calls_go_to": status["target"],
                           "window": status["window"], "workdir": str(state.workdir),
                           "units": "kN, kPa, m, kN/m3, degrees", "open_projects": projects,
                           "tools": len(registered), "guide": "resource ogr-suprablock://guide",
                           "source_code": SOURCE_URL, "licence": "AGPL-3.0-or-later"})

    @own("job_get")
    def job_get(job_id: Annotated[str, Field(description="The job, as a long call gave it («j1»).")]) -> Any:
        """RF-10: the state of a job (running, done, failed, cancelled), its progress (done of total; null when the
        window computes it) and, when it ended, its result or its error."""

        try:
            job = state.jobs.get(job_id)
        except ProjectError as error:
            raise state.error(error) from None
        if job.state == "failed":
            raise state.error(job.error)
        return state.answer(job.as_dict())

    @own("job_cancel", read_only=False)
    def job_cancel(job_id: Annotated[str, Field(description="The job to stop («j1»).")]) -> Any:
        """RF-10: stop a job (its calculation stops; the results it had stay as they were). A job that ended stays as
        it ended."""

        try:
            job = state.jobs.cancel(job_id)
        except ProjectError as error:
            raise state.error(error) from None
        state.jobs.wait(job, 10.0)
        return state.answer({k: v for k, v in job.as_dict().items() if k != "result"})

    @own("job_list")
    def job_list() -> Any:
        """RF-10: every job of this server with its state and progress."""

        return state.answer({"jobs": [{k: v for k, v in j.as_dict().items() if k not in ("result", "error")}
                                      for j in state.jobs.listing()]})

    @server.resource("ogr-suprablock://guide", name="guide", mime_type="text/markdown",
                     description="How to use OGR SupraBlock from an agent.")
    def guide() -> str:
        return GUIDE

    server.registered_tools = registered  # for server_info and the tests
    server.state = state
    return server
