# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-1 to RF-5, H1 (decisions 4 to 8, 10): the operations of the API, their errors, their catalogue and
the Python client."""

from __future__ import annotations

import inspect
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from ogr_coreblock.automation.calls import error_info

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.compute import CalculationCancelled


def _error(name: str, workspace: Workspace, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError("no error")


@contextmanager
def _operation(name: str, function):
    """An operation of the table replaced for the test, given back after (rule 5)."""

    before = OPERATIONS.get(name)
    OPERATIONS[name] = function
    try:
        yield
    finally:
        if before is None:
            del OPERATIONS[name]
        else:
            OPERATIONS[name] = before


@contextmanager
def _folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-api-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


# ------------------------------------------------------------ T1: RF-2, RF-3, RF-4


def test_rf2_every_operation_says_what_it_does_and_the_new_ones_are_there():
    missing = [name for name, function in OPERATIONS.items() if not (function.__doc__ or "").strip()]
    assert not missing, missing
    assert {"project_list", "units_convert"} <= set(OPERATIONS)


def test_rf2_the_open_projects_are_listed():
    workspace = Workspace(auto_compute=False)
    first = call(workspace, "project_new")["project_id"]
    second = call(workspace, "project_new")["project_id"]
    call(workspace, "slope_properties_set", project_id=second, material={"unit_weight": 25.0})
    listed = call(workspace, "project_list")["projects"]
    assert [p["project_id"] for p in listed] == [first, second]
    assert [p["modified"] for p in listed] == [False, True]
    assert all(p["path"] is None and p["units"] == "metric_kpa" for p in listed)


def test_rf3_an_argument_that_is_not_there_or_is_missing_is_named():
    workspace = Workspace(auto_compute=False)
    project = call(workspace, "project_new")["project_id"]
    unknown = _error("slope_properties_set", workspace, project_id=project, materal={"unit_weight": 25.0})
    assert unknown.said.code == "api.argument_unknown"
    info = error_info(unknown)
    assert info["field"] == "materal" and "material" in info["message"]
    missing = _error("joint_orientation_set", workspace, project_id=project, dip=40.0)
    assert missing.said.code == "api.argument_missing" and error_info(missing)["field"] == "number"
    assert workspace.get(project).history.steps() == []  # nothing ran


def test_rf3_a_value_refused_gives_its_field_its_value_and_why():
    workspace = Workspace(auto_compute=False)
    project = call(workspace, "project_new")["project_id"]
    refused = _error("settings_set", workspace, project_id=project, units="imperial_furlongs")
    info = error_info(refused)
    assert info["value"] == "imperial_furlongs" and info["field"] and info["reason"]
    assert not info["reason"].startswith(info["field"])
    dip = error_info(_error("joint_orientation_set", workspace, project_id=project, number=1, dip=95.0))
    assert dip["field"] == "joints.families[0].orientations[0].dip" and dip["value"] == "95", dip
    assert dip["reason"] == "the value must be from 0 to 90, not 95"
    assert workspace.get(project).history.steps() == []  # a value refused leaves the project as it was


def test_rf3_an_unexpected_failure_is_said_with_its_type_and_a_cancel_goes_up_as_it_is():
    workspace = Workspace(auto_compute=False)

    def broken(workspace):
        """Fails."""

        return {}["nothing"]

    with _operation("broken", broken):
        error = _error("broken", workspace)
    assert error.said.code == "api.internal" and "KeyError" in error.said.english

    def cancelled(workspace):
        """Cancelled."""

        raise CalculationCancelled()

    with _operation("cancelled", cancelled):
        try:
            call(workspace, "cancelled")
        except CalculationCancelled:
            pass
        else:
            raise AssertionError("the cancel did not go up")
    assert _error("no_such_operation", workspace).said.code == "api.unknown_operation"


def test_rf4_the_conversion_to_the_units_of_a_project_is_asked_for():
    workspace = Workspace(auto_compute=False)
    project = call(workspace, "project_new")["project_id"]
    call(workspace, "settings_set", project_id=project, units="imperial_psf")
    feet = call(workspace, "units_convert", values=[1.0, 20.0], quantity="length", project_id=project)
    assert feet["unit"] == "ft" and abs(feet["values"][0] - 1.0 / 0.3048) < 1e-12
    back = call(workspace, "units_convert", values=feet["values"][1], quantity="length", units="imperial_psf",
                to="internal")
    assert abs(back["values"] - 20.0) < 1e-12
    mpa = call(workspace, "units_convert", values=250.0, quantity="stress", units="metric_mpa")
    assert mpa["unit"] == "MPa" and abs(mpa["values"] - 0.25) < 1e-15
    assert _error("units_convert", workspace, values=1.0, quantity="speed", units="metric_kpa").said.code == \
        "units.unknown_quantity"
    assert _error("units_convert", workspace, values=1.0, quantity="length", units="metric_kpa",
                  to="sideways").said.code == "units.direction"


# ------------------------------------------------------------ T2: the catalogue (RF-2, RF-5, decision 5) and H1


def test_decision5_every_operation_has_its_kind_and_an_example_and_every_example_works():
    """The walk of the catalogue on the default project: every example works (the documentation does not lie), every
    «edit» adds exactly one step of the history (RF-5) and every «read» leaves the model and its history as they were;
    a «file» or «compute» adds no step."""

    from ogr_suprablock.api.catalog import DESTRUCTIVE, EXAMPLES, FILES, HIDDEN, KINDS, LONG, PATHS
    from ogr_suprablock.core.project.fingerprint import model_fingerprint

    assert set(KINDS) == set(OPERATIONS), set(KINDS) ^ set(OPERATIONS)
    assert set(KINDS.values()) <= {"read", "edit", "history", "compute", "file", "project"}
    assert {name for name, _ in EXAMPLES} == set(OPERATIONS), set(OPERATIONS) - {name for name, _ in EXAMPLES}
    assert set(DESTRUCTIVE) <= set(OPERATIONS) and set(LONG) <= set(OPERATIONS)
    for name, function in OPERATIONS.items():
        names = set(inspect.signature(function).parameters)
        assert not (set(PATHS) & set(HIDDEN)) and names, name
    with _folder() as folder:
        for file_name, text in FILES.items():
            (folder / file_name).write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        workspace = Workspace(auto_compute=True)
        main = call(workspace, "project_new")["project_id"]
        other, previous = None, None

        def fill(value):
            if value == "{previous}":
                return previous
            if isinstance(value, str):
                return value.replace("{folder}", str(folder)).replace("{other}", other or "")
            if isinstance(value, list):
                return [fill(v) for v in value]
            if isinstance(value, dict):
                return {k: fill(v) for k, v in value.items()}
            return value

        for name, arguments in EXAMPLES:
            given = fill(arguments)
            if "project_id" in inspect.signature(OPERATIONS[name]).parameters:
                given.setdefault("project_id", main)
            document = workspace.documents.get(given.get("project_id"))
            before = (model_fingerprint(document.project), document.history.steps(), document.history.index) \
                if document is not None else None
            previous = call(workspace, name, **given)
            if name == "project_new" and other is None:
                other = previous["project_id"]
            kind = KINDS[name]
            if document is None or kind in ("project", "history"):
                continue
            after = (model_fingerprint(document.project), document.history.steps(), document.history.index)
            if kind == "edit":
                assert len(after[1]) == len(before[1]) + 1 and after[2] == before[2] + 1, (name, before[1], after[1])
                assert after[1][-1], name  # a step with its name
            else:
                assert after == before, (name, kind)
        assert workspace.get(main).history.steps()  # the walk changed the project


def test_h1_the_python_client_calls_the_operations_by_name_and_says_their_errors():
    from ogr_suprablock.api.client import Api, ClientError

    api = Api()
    pid = api.project_new()["project_id"]
    assert "slope_geometry_set" in dir(api) and "results_table" in api.operations()
    api.slope_geometry_set(pid, face={"dip": 60.0})
    assert api.slope_get(pid)["slope"]["face"]["dip"] == 60.0
    fs = {a: api.results_table(pid, analysis=a)["min_fs"] for a in ("wedge", "planar", "toppling")}
    assert all(isinstance(v, float) for v in fs.values()), fs
    try:
        api.joint_orientation_set(pid, number=1, dip=95.0)
    except ClientError as error:
        assert error.info["field"] == "joints.families[0].orientations[0].dip" and error.info["value"] == "95"
    else:
        raise AssertionError("no error")
    text = api.help("seismic_load_set")
    assert text.startswith("seismic_load_set(project_id") and "Kind: edit" in text and "Example: " in text
    try:
        api.call("results_table", pid, "wedge")
    except TypeError:
        pass
    else:
        raise AssertionError("only the project may go first")


# ------------------------------------------------------------ spec 019: the program for OGR-CoreBlock's automation


def test_spec019_rf2_the_core_finds_nothing_missing_in_the_program_and_its_messages():
    from ogr_coreblock.automation.messages import check_messages
    from ogr_coreblock.automation.program import program_problems

    from ogr_suprablock.api.catalog import CATALOG, READ_PATHS, WRITE_PATHS
    from ogr_suprablock.api.program import PROGRAM
    from ogr_suprablock.core.messages import CATALOGUE, MESSAGES

    assert program_problems(PROGRAM) == [] and check_messages(CATALOGUE) == []
    assert CATALOGUE.templates is MESSAGES  # one source of templates, the one the test of texts reads
    assert PROGRAM.catalog is CATALOG and PROGRAM.operations is OPERATIONS
    # every parameter named a path is read or written, never both, and every operation of kind «file» writes one
    for name, function in OPERATIONS.items():
        named = set(inspect.signature(function).parameters) & {"path", "paths", "output_folder", "folder"}
        declared = set(READ_PATHS.get(name, ())) | set(WRITE_PATHS.get(name, ()))
        assert named == declared, (name, named, declared)
        assert not set(READ_PATHS.get(name, ())) & set(WRITE_PATHS.get(name, ())), name
    assert {n for n, kind in CATALOG.kinds.items() if kind == "file"} <= set(WRITE_PATHS)
    # what an operation reads is what a person opens; what it writes, what a person saves or exports
    assert set(READ_PATHS) == {"project_open", "project_validate", "joints_import", "result_filter_import", "batch_run",
                               "report_image_add"}  # review R02-25
    assert WRITE_PATHS["batch_run"] == ("output_folder",) and WRITE_PATHS["project_save"] == ("path",)
