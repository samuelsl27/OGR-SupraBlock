# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 021: the version, the self-test, the executable and the installers of the three systems, as declared.

The executable and the installers themselves are built by ``packaging/build.py`` (which runs the self-test on the
frozen program: RF-6) and installed, checked and uninstalled by ``packaging/check_installers.py`` (RF-17), on the
development PC (Windows) and in the release workflow (Windows, macOS, Ubuntu and Fedora); these tests check what the sources declare, the self-test from the
sources, the wizard images and the language transform of the .msi.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from _gui import qapp
from _shared import ROOT

PACKAGING = ROOT / "packaging"
WINDOWS = PACKAGING / "windows"


def _module(name: str, path: Path):
    """A script of packaging/, which is not part of the package."""

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _build():
    return _module("ogr_suprablock_build", PACKAGING / "build.py")


# ------------------------------------------------------------ RF-1, RF-3: the version and the tag


def test_rf1_the_version_is_written_once_and_the_package_takes_it():
    import ogr_suprablock

    assert ogr_suprablock.__version__ == "0.1.1"
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in pyproject["project"] and "version" in pyproject["project"]["dynamic"]
    assert pyproject["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "ogr_suprablock.__version__"}
    assert _build().version() == ogr_suprablock.__version__
    # its notes (RF-1), which the release takes (RF-2)
    notes = ROOT / "docs" / "changelog" / f"CHANGELOG_v{ogr_suprablock.__version__}.md"
    assert notes.is_file() and ogr_suprablock.__version__ in notes.read_text(encoding="utf-8")


def test_rf3_the_tag_must_be_the_package_version():
    build = _build()
    version = build.version()
    assert build.check_tag(f"v{version}") is None
    for wrong in (version, f"v{version}.1", "v0.0.0", f"V{version}"):
        assert wrong in (build.check_tag(wrong) or ""), wrong


def test_rf2_the_files_of_each_system():
    build = _build()
    assert build.release_names("0.1.1", "win32") == ["OGR-SupraBlock-0.1.1-windows-x64.zip",
                                                     "OGR-SupraBlock-0.1.1-windows-x64-setup.exe",
                                                     "OGR-SupraBlock-0.1.1-windows-x64.msi"]
    assert build.release_names("0.1.1", "darwin") == ["OGR-SupraBlock-0.1.1-macos-arm64.pkg"]
    assert build.release_names("0.1.1", "linux") == ["ogr-suprablock_0.1.1_amd64.deb",
                                                     "ogr-suprablock-0.1.1-1.x86_64.rpm"]


def test_rf2_rf3_rf17_rf24_rf25_the_release_workflow_gates():
    """The tag is checked first; every installer is checked on its system before the release is made, with the six
    files; Linux is frozen on an old glibc; a run by hand publishes nothing."""

    text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert text.startswith("# SPDX-License-Identifier: AGPL-3.0-or-later\n# Copyright (C) 2026")
    assert 'tags: ["v*"]' in text and "workflow_dispatch:" in text
    assert "packaging/build.py --check-tag" in text
    assert "check_installers.py --scope machine" in text and "check_installers.py --scope user" in text
    jobs = text.split("\njobs:\n", 1)[1]
    assert "_amd64.deb" in text and ".x86_64.rpm" in text and "runner.os == 'macOS'" in text
    assert "os: [windows-latest, macos-15, ubuntu-22.04]" in jobs
    assert "${{ steps.build.outputs.files }}" in jobs  # what build.py writes to GITHUB_OUTPUT
    assert '"files<<EOF' in (PACKAGING / "build.py").read_text(encoding="utf-8")
    assert jobs.index("needs: check") < jobs.index("needs: build") < jobs.index("needs: [build, check-rpm]")
    release = jobs.split("  release:", 1)[1]
    assert "if: github.ref_type == 'tag'" in release and "-eq 6" in release  # a run by hand publishes nothing
    assert "CHANGELOG_${TAG}.md" in release
    assert text.count("contents: write") == 1 and "contents: write" in release


# ------------------------------------------------------------ RF-4 to RF-6: the executable and its self-test


def test_rf5_the_self_test_passes_from_the_sources_on_the_command_line():
    """RF-5: ``python -m ogr_suprablock --self-test`` in its own process passes every check, in a folder of its own,
    without touching the preferences (it isolates them)."""

    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-self-test-"))
    try:
        report_path = folder / "informe ñ.json"
        env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
        done = subprocess.run([sys.executable, "-m", "ogr_suprablock", "--self-test", str(report_path)],
                              cwd=folder, env=env, capture_output=True, text=True, timeout=600)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert done.returncode == 0 and report["ok"], (done.stdout, done.stderr, report)
        assert [c["name"] for c in report["checks"]] == ["wedge", "processes", "project", "icons", "window", "examples",
                                                   "report"]
        assert report["version"] == _build().version() and report["frozen"] is False
        assert "FS = 1.75" in report["checks"][0]["detail"]
        assert "passed" in done.stdout
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_rf5_a_failed_check_is_reported_with_its_reason_and_the_others_still_run():
    from ogr_suprablock.gui import selftest

    def broken() -> str:
        raise AssertionError("FS = 9.99 (Hoek and Bray 1.751)")

    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-self-test-"))
    kept = selftest.CHECKS
    try:
        qapp()
        selftest.CHECKS = (("broken", broken), ("icons", selftest._check_icons))
        code = selftest.run_self_test(folder / "report.json", isolate_settings=False)
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    finally:
        selftest.CHECKS = kept
        shutil.rmtree(folder, ignore_errors=True)
    assert code == 1 and report["ok"] is False
    assert report["checks"][0]["ok"] is False and "9.99" in report["checks"][0]["detail"]
    assert report["checks"][1]["ok"] is True


def test_rf5_the_wedge_of_the_self_test_is_the_validated_case():
    """RF-5, rule 1: the same case and tolerances as test_wedge_validation (Hoek and Bray, 1981)."""

    from ogr_suprablock.gui import selftest

    assert selftest.HOEK_BRAY == {"volume": (8262.8, 0.05), "fs": (1.751, 0.0005)}
    assert "FS = 1.75" in selftest._check_wedge()
    assert selftest.SAMPLES >= _pool_threshold()  # the processes are used, not skipped


def _pool_threshold() -> int:
    from ogr_suprablock.core.probabilistic import pool

    return pool.THRESHOLD


def test_rf4_rf6_the_executable_takes_the_package_data_the_hidden_modules_and_starts_its_processes():
    build = _build()
    assert build.APP_NAME == "OGR SupraBlock" and build.exe_name("linux") == "ogr-suprablock"
    assert build.exe_name("win32") == build.exe_name("darwin") == "OGR SupraBlock"
    assert build.archive_name("0.1.0") == "OGR-SupraBlock-0.1.0-windows-x64.zip"
    data = {path.name for path, _ in build.package_data_files()}
    assert {"ogr-suprablock.ico", "ogr-suprablock.svg", "ogr-suprablock-16.png", "ogr-suprablock-512.png"} <= data
    assert "wedge_priest.ogrsb" in data  # the example models (R02-22, RF-6)
    spec = (PACKAGING / "ogr-suprablock.spec").read_text(encoding="utf-8")
    assert "collect_submodules" in spec and '"ogr_coreblock"' in spec  # ogr_coreblock.ui.view3d, imported by name
    assert "icon=ICON" in spec and "console=False" in spec
    launcher = (PACKAGING / "launcher.py").read_text(encoding="utf-8")
    assert launcher.index("multiprocessing.freeze_support()") < launcher.index("main()")
    # the self-test option is taken before the single instance: it never goes to an open program
    main = (ROOT / "ogr_suprablock" / "__main__.py").read_text(encoding="utf-8")
    assert main.index('"--self-test"') < main.index("single_instance.forward")


def test_rf6_rf17_a_missing_tool_says_what_to_install():
    build = _build()
    try:
        build.require_tool("no-such-tool-021", [Path(tempfile.gettempdir()) / "no-such-tool-021.exe"],
                           "install it from X")
    except SystemExit as exc:
        assert "no-such-tool-021" in str(exc) and "install it from X" in str(exc)
    else:
        raise AssertionError("a missing tool must stop the build")


def test_rf18_the_documents_next_to_the_program():
    """RF-18: the licence, the notices of the bundled libraries and the README with the version and its source."""

    build = _build()
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-documents-"))
    try:
        build._documents(folder, "0.1.0")
        assert (folder / "LICENSE.txt").read_text(encoding="utf-8").startswith(
            (ROOT / "LICENSE").read_text(encoding="utf-8")[:60])
        readme = (folder / "README.txt").read_text(encoding="utf-8")
        assert "{" not in readme and "OGR SupraBlock 0.1.0" in readme
        assert "https://github.com/samuelsl27/OGR-SupraBlock/tree/v0.1.0" in readme
        assert "OGR-SupraBlock-0.1.0-windows-x64-setup.exe" in readme and "SmartScreen" in readme
        notices = (folder / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
        for library in ("Qt 6", "PySide6", "VTK", "PyVista", "NumPy", "SciPy", "Matplotlib", "OGR-CoreBlock",
                        "OGR-GUI", "Inno Setup", "WiX"):
            assert library in notices, library
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ------------------------------------------------------------ RF-7 to RF-13: the Inno Setup script (.exe)


def _iss_text() -> str:
    raw = (WINDOWS / "ogr-suprablock.iss").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # UTF-8 with its mark: Inno reads the accents right only so
    return raw.decode("utf-8-sig")


def _iss() -> dict[str, list[str]]:
    """Sections of the Inno Setup script, each a list of its non-comment lines."""

    sections: dict[str, list[str]] = {}
    current = ""
    for raw in _iss_text().splitlines():
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("//"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def _setup() -> dict[str, str]:
    return dict(line.split("=", 1) for line in _iss()["Setup"])


def test_rf7_rf15_inno_asks_all_users_or_only_me_and_a_silent_install_is_for_all():
    setup = _setup()
    assert setup["PrivilegesRequired"] == "admin"  # the default mode, also of a silent install (RF-15)
    assert {"dialog", "commandline"} <= set(setup["PrivilegesRequiredOverridesAllowed"].split())
    assert setup["DefaultDirName"].startswith("{autopf}")


def test_rf8_inno_takes_the_language_of_windows():
    setup = _setup()
    assert setup["ShowLanguageDialog"] == "no" and setup["LanguageDetectionMethod"] == "uilanguage"
    languages = _iss()["Languages"]
    assert len(languages) == 2 and "Default.isl" in languages[0] and "Spanish.isl" in languages[1]
    messages = _iss()["CustomMessages"]
    for key in ("ProjectFileType", "NewerInstalled"):
        assert any(m.startswith(f"en.{key}=") for m in messages) and any(m.startswith(f"es.{key}=") for m in messages)
    assert "es.ProjectFileType=Proyecto de OGR SupraBlock" in messages


def test_rf9_rf10_rf18_inno_shortcuts_and_licence():
    sections = _iss()
    tasks = sections["Tasks"]
    assert len(tasks) == 1 and "desktopicon" in tasks[0] and "unchecked" in tasks[0]
    icons = sections["Icons"]
    assert any(i.startswith('Name: "{autoprograms}') and "Tasks:" not in i for i in icons)
    assert any(i.startswith('Name: "{autodesktop}') and "Tasks: desktopicon" in i for i in icons)
    assert _setup()["LicenseFile"] == r"{#SourceDir}\LICENSE.txt"
    assert any(r"{#SourceDir}\*" in f and "recursesubdirs" in f for f in sections["Files"])


def test_rf11_rf14_inno_links_ogrsb_to_the_program_and_removes_it():
    registry = _iss()["Registry"]
    assert all(r.startswith("Root: HKA;") for r in registry)
    by_key = {r.split('Subkey: "', 1)[1].split('"', 1)[0]: r for r in registry}
    assert 'ValueData: "{#ProgId}"' in by_key[r"Software\Classes\.ogrsb"]
    for key in (r"Software\Classes\.ogrsb", r"Software\Classes\.ogrsb\OpenWithProgids"):
        assert "uninsdeletevalue uninsdeletekeyifempty" in by_key[key], key  # nothing of it left
    assert "uninsdeletekey" in by_key[r"Software\Classes\{#ProgId}"]
    assert r'"""{app}\{#ExeName}"" ""%1"""' in by_key[r"Software\Classes\{#ProgId}\shell\open\command"]
    assert _setup()["ChangesAssociations"] == "yes"
    assert '#define ProgId "OGRSupraBlock.Project"' in _iss_text()
    assert '#define ExeName "OGR SupraBlock.exe"' in _iss_text()


def test_rf12_rf13_inno_replaces_an_older_version_and_refuses_a_newer_one():
    text = _iss_text()
    assert '#define AppGuid "AC7F554F-C150-49EE-A37D-2B0420105F55"' in text
    assert _setup()["AppId"] == "{{{#AppGuid}}"
    assert r"Uninstall\{{#AppGuid}}_is1" in text
    assert "ComparePackedVersion(Installed, Mine) > 0" in text
    assert "NewerVersionIn(HKLM64, Found) or NewerVersionIn(HKCU, Found)" in text
    checker = (PACKAGING / "check_installers.py").read_text(encoding="utf-8")
    assert 'INNO_GUID = "{AC7F554F-C150-49EE-A37D-2B0420105F55}"' in checker


# ------------------------------------------------------------ RF-7 to RF-18: the WiX package (.msi)

_WXS = "{http://wixtoolset.org/schemas/v4/wxs}"
_WXL = "{http://wixtoolset.org/schemas/v4/wxl}"


def _package():
    return ET.parse(WINDOWS / "ogr-suprablock.wxs").getroot().find(f"{_WXS}Package")


def test_rf7_rf15_msi_one_package_for_both_scopes_all_users_without_a_ui():
    package = _package()
    assert package.get("Scope") == "perUserOrMachine" and package.get("Name") == "OGR SupraBlock"
    ui = package.find("{http://wixtoolset.org/schemas/v4/wxs/ui}WixUI")
    assert ui is not None and ui.get("Id") == "WixUI_Advanced"
    properties = {p.get("Id"): p.get("Value") for p in package.findall(f"{_WXS}Property")}
    assert properties["WixAppFolder"] == "WixPerMachineFolder"
    folder = package.find(f"{_WXS}SetProperty")
    assert folder.get("Id") == "WixPerUserFolder" and folder.get("Value").startswith("[LocalAppDataFolder]Programs")
    assert 'remove_property(out, "MSIINSTALLPERUSER")' in (PACKAGING / "build.py").read_text(encoding="utf-8")


def test_rf12_rf13_msi_a_fixed_upgrade_code_a_product_code_per_version_no_downgrade():
    package = _package()
    assert package.get("UpgradeCode") == "$(var.UpgradeCode)" and package.get("ProductCode") == "$(var.ProductCode)"
    upgrade = package.find(f"{_WXS}MajorUpgrade")
    assert upgrade.get("DowngradeErrorMessage") == "!(loc.NewerInstalled)" and upgrade.get("IgnoreLanguage") == "yes"
    build = _build()
    assert build.UPGRADE_CODE == "4485EA44-66D4-4E47-AAA2-CD0FED77AC45"
    # the code the .msi of 0.1.0 was released with: with another, an update would not find what it replaces
    assert build.product_code("0.1.0") == "96DD3760-40B5-5F27-B567-8DED6DBBAD01" != build.product_code("0.1.1")
    # never the code of another program of the suite (OGR Data's, OGR InfraBlock's), nor the Inno AppId
    assert build.UPGRADE_CODE not in ("748F8AF0-FAAE-4D4E-9B35-E2F8817169C4", "B108D512-A920-4AB8-B6D7-E2B83B3A399F",
                                      "AC7F554F-C150-49EE-A37D-2B0420105F55")


def test_rf9_rf10_rf11_rf14_rf18_msi_shortcuts_association_and_licence():
    package = _package()
    features = {f.get("Id"): f for f in package.findall(f"{_WXS}Feature")}
    assert features["Main"].get("Level") == "1" and features["Main"].get("AllowAbsent") == "no"
    assert int(features["DesktopShortcut"].get("Level")) > 1  # above INSTALLLEVEL: off unless chosen (RF-10)
    assert {"MainExecutable", "StartMenuShortcut"} <= {c.get("Id") for c in features["Main"].findall(
        f"{_WXS}ComponentRef")}
    exe = next(c for c in package.iter(f"{_WXS}Component") if c.get("Id") == "MainExecutable")
    assert exe.find(f"{_WXS}File").get("Source").endswith(r"\OGR SupraBlock.exe")
    progid = exe.find(f"{_WXS}ProgId")
    assert progid.get("Id") == "OGRSupraBlock.Project" and progid.get("Advertise") == "no"
    extension = progid.find(f"{_WXS}Extension")
    assert extension.get("Id") == "ogrsb" and extension.find(f"{_WXS}Verb").get("Argument") == '"%1"'
    variables = {v.get("Id"): v.get("Value") for v in package.findall(f"{_WXS}WixVariable")}
    assert variables["WixUILicenseRtf"] == "$(var.LicenseRtf)"
    # the settings' key (QSettings: «OpenGeoRock Suite\OGR SupraBlock») is never an installer key path (RF-14)
    for value in package.iter(f"{_WXS}RegistryValue"):
        assert "OpenGeoRock Suite" not in value.get("Key")


def test_rf8_msi_texts_in_both_languages():
    keys = {}
    for culture in ("en-US", "es-ES"):
        root = ET.parse(WINDOWS / f"{culture}.wxl").getroot()
        assert root.get("Culture") == culture
        keys[culture] = {s.get("Id"): s.get("Value") for s in root.findall(f"{_WXL}String")}
    assert set(keys["en-US"]) == set(keys["es-ES"])
    used = set(re.findall(r"!\(loc\.(\w+)\)", (WINDOWS / "ogr-suprablock.wxs").read_text(encoding="utf-8")))
    assert used == set(keys["en-US"]), used ^ set(keys["en-US"])
    assert all(keys["en-US"][k] != keys["es-ES"][k] for k in keys["en-US"])
    assert keys["es-ES"]["ProjectFileType"] == "Proyecto de OGR SupraBlock"


def test_rf18_the_licence_page_of_the_msi():
    build = _build()
    rtf = build.license_rtf("GNU {AFFERO}\\ Sáez\nline two")
    assert rtf.startswith(r"{\rtf1") and rtf.rstrip().endswith("}")
    assert r"GNU \{AFFERO\}\\ S\u225?ez\par" in rtf and "line two" in rtf
    licence = build.license_rtf((ROOT / "LICENSE").read_text(encoding="utf-8"))
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in licence
    licence.encode("ascii")


def _msi_tools():
    if sys.platform != "win32":
        raise unittest.SkipTest("Windows Installer databases (msi.dll) exist only on Windows")
    return _module("ogr_suprablock_msi_tools", WINDOWS / "msi_tools.py")


def test_rf8_every_spanish_variant_and_nothing_else():
    lcids = _msi_tools().spanish_lcids()
    assert {1034, 3082, 2058, 11274, 22538} <= set(lcids)  # es-ES (both sorts), es-MX, es-AR, es-419
    assert all(lcid & 0x3FF == 0x0A for lcid in lcids) and len(set(lcids)) == len(lcids) == 22
    assert 1033 not in lcids


def test_rf8_the_language_transform_round_trip():
    msi = _msi_tools()
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-msi-"))
    try:
        base, spanish = folder / "en.msi", folder / "es.msi"
        msi.create_minimal(base, 1033, "Project file")
        msi.create_minimal(spanish, 3082, "Fichero de proyecto")
        msi.embed_language(base, spanish, msi.spanish_lcids())
        assert sorted(msi.storages(base)) == sorted(str(lcid) for lcid in msi.spanish_lcids())
        platform, languages = msi.template(base).split(";")
        assert platform == "x64" and languages.split(",")[0] == "1033"
        assert msi.property_value(base, "ProductName") == "Project file"  # the package itself stays English
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ------------------------------------------------------------ RF-16: the wizard images


def _branding():
    return _module("ogr_suprablock_branding", WINDOWS / "branding.py")


def test_rf16_the_wizard_images_come_from_the_icon_at_their_sizes():
    qapp()
    branding = _branding()
    assert branding.ICON == ROOT / "ogr_suprablock" / "gui" / "icons" / "app" / "ogr-suprablock-256.png"
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-branding-"))
    try:
        images = branding.make_images(folder)
        from PySide6.QtGui import QColor, QImage

        banner, dialog = QImage(str(images["msi_banner"])), QImage(str(images["msi_dialog"]))
        assert (banner.width(), banner.height()) == (493, 58) and (dialog.width(), dialog.height()) == (493, 312)
        sizes = [(QImage(str(p)).width(), QImage(str(p)).height()) for p in images["inno_side"]]
        assert sizes == [(164, 314), (205, 393), (246, 471), (328, 628), (410, 785)]
        assert [QImage(str(p)).width() for p in images["inno_small"]] == [55, 69, 83, 110, 138]
        # the icon's green is in the banner (its wedge), not WiX's default picture
        green = QColor(branding.GREEN)
        found = {banner.pixelColor(x, y).name() for x in range(430, 493) for y in range(58)}
        assert any(abs(QColor(c).green() - green.green()) < 40 and QColor(c).green() > QColor(c).red() + 30
                   for c in found)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_rf16_both_installers_use_the_images():
    iss = _setup()
    assert iss["DisableWelcomePage"] == "no"  # the first page shows the large image
    assert iss["WizardImageFile"] == "{#WizardImages}" and iss["WizardSmallImageFile"] == "{#WizardSmallImages}"
    assert iss["SetupIconFile"] == "{#IconFile}"
    variables = {v.get("Id"): v.get("Value") for v in _package().findall(f"{_WXS}WixVariable")}
    assert variables["WixUIBannerBmp"] == "$(var.BannerBmp)" and variables["WixUIDialogBmp"] == "$(var.DialogBmp)"


# ------------------------------------------------------------ RF-20: OpenGL asked to a child in a frozen program

_NO_GL = "import sys; open(sys.argv[1], 'w').write('VTK has no OpenGL 3.2 off screen here\\n'); sys.exit(1)"


def _asked(command):
    """What OGR-CoreBlock's test of OpenGL (its spec 015, RF-15, since v0.1.21) says as a frozen program with
    ``command`` as its child: (VTK paints, why not); its answer forgotten after (rule 5)."""

    from ogr_coreblock.ui.view3d import scene

    kept = (scene._AVAILABLE, scene._REASON, scene._RENDERER, scene._OIT)
    try:
        scene._probe(frozen=True, command=command)
        return bool(scene._AVAILABLE), scene._REASON
    finally:
        scene._AVAILABLE, scene._REASON, scene._RENDERER, scene._OIT = kept


def test_rf20_a_child_that_cannot_paint_is_said_with_its_reason():
    """The core reads the child's report: what it wrote, or its code when it ends without a word."""

    assert _asked([sys.executable, "-c", _NO_GL]) == (False, "VTK has no OpenGL 3.2 off screen here")
    answer = _asked([sys.executable, "-c", "import os; os._exit(5)"])
    assert answer[0] is False and "5" in answer[1]


def test_rf20_the_child_of_the_program_says_what_the_core_says_here():
    """The program's own child (``--opengl-probe REPORT``, the option the core runs a frozen program with) runs the
    core's test: on this computer it answers as the core's child does. It is handled before the single instance."""

    from ogr_coreblock.ui.view3d import PROBE_OPTION
    from ogr_coreblock.ui.view3d.scene import rendering_available, rendering_reason

    assert PROBE_OPTION == "--opengl-probe"
    answer = _asked([sys.executable, "-m", "ogr_suprablock", PROBE_OPTION])
    assert answer[0] == rendering_available(), (answer, rendering_reason())
    main = (ROOT / "ogr_suprablock" / "__main__.py").read_text(encoding="utf-8")
    assert main.index('"--opengl-probe"') < main.index("single_instance.forward")
    assert not (ROOT / "ogr_suprablock" / "gui" / "opengl_probe.py").exists()  # the local copy went with v0.1.21


# ------------------------------------------------------------ RF-19: the downloads in the READMEs


def test_rf19_both_readmes_say_what_to_download():
    build = _build()
    for name, version in (("README.md", "<version>"), ("README.es.md", "<versión>")):
        text = (ROOT / name).read_text(encoding="utf-8")
        for system in ("win32", "darwin", "linux"):
            for file in build.release_names(version, system):
                assert f"`{file}`" in text, (name, file)
        assert "SmartScreen" in text and "https://github.com/samuelsl27/OGR-SupraBlock/releases" in text, name
        assert "Contents/Resources/uninstall.sh" in text and "apt remove ogr-suprablock" in text, name


def test_the_publisher_is_the_author_and_no_institution_is_named():
    """Spec 001, decision 47: nothing the user reads in an installer names the university, nor does the licence
    header of the sources (decision 48)."""

    build = _build()
    assert build.PUBLISHER == "Samuel Sáez López" == _setup()["AppPublisher"] == _package().get("Manufacturer")
    welcome = (PACKAGING / "macos" / "welcome.html").read_text(encoding="utf-8")
    for text in (welcome, (PACKAGING / "README.txt").read_text(encoding="utf-8"), build.SUMMARY):
        assert "Cartagena" not in text and "UPCT" not in text


def test_rf19_rf21_the_documents_ask_for_the_least_macos_of_the_package():
    build = _build()
    for name in ("README.md", "README.es.md"):
        assert f"macOS {build.MACOS_MINIMUM}+" in (ROOT / name).read_text(encoding="utf-8"), name
    assert (PACKAGING / "README.txt").read_text(encoding="utf-8").count(f"macOS {build.MACOS_MINIMUM} ") == 2
    assert float(build.MACOS_MINIMUM) >= 14.4  # what Qt 6.12 supports (its documentation, «Qt for macOS»)


# ------------------------------------------------------------ RF-21 to RF-23: macOS and Linux


def test_rf14_rf21_the_macos_installer_shows_the_icon_the_licence_and_what_it_installs():
    macos = PACKAGING / "macos"
    root = ET.parse(macos / "distribution.xml").getroot()
    assert root.find("background").get("file") == "background.png" and root.find("license").get("file") == "LICENSE.txt"
    assert root.find("welcome").get("file") == "welcome.html"
    assert root.find("volume-check/allowed-os-versions/os-version").get("min") == "{minimum}"
    build = _build()
    assert {p.get("id") for p in root.iter("pkg-ref")} == {build.BUNDLE_ID} == {"org.opengeorock.suprablock"}
    assert (macos / "ogr-suprablock.icns").read_bytes()[:4] == b"icns"
    uninstall = (macos / "uninstall.sh").read_text(encoding="utf-8")
    assert build.BUNDLE_ID in uninstall and 'rm -rf "$APP"' in uninstall
    assert 'APP="/Applications/OGR SupraBlock.app"' in uninstall


def test_rf11_rf21_the_app_of_macos_declares_the_ogrsb_type():
    spec = (PACKAGING / "ogr-suprablock.spec").read_text(encoding="utf-8")
    assert '"public.filename-extension": ["ogrsb"]' in spec and '"LSItemContentTypes": [ogr_build.UTI]' in spec
    assert '"LSMinimumSystemVersion": ogr_build.MACOS_MINIMUM' in spec
    assert spec.count('"ogr-suprablock.icns"') == 2  # the icon of the type, in both declarations


def test_rf11_rf22_the_linux_packages_have_the_menu_entry_the_icons_and_the_type():
    build, linux = _build(), PACKAGING / "linux"
    desktop = (linux / f"{build.BUNDLE_ID}.desktop").read_text(encoding="utf-8")
    for line in ("Name=OGR SupraBlock", "Exec=ogr-suprablock %f", "Icon=ogr-suprablock",
                 f"MimeType={build.MIME_TYPE};"):
        assert line in desktop.splitlines(), line
    assert all(f"{key}[es]=" in desktop for key in ("GenericName", "Comment"))
    mime = ET.parse(linux / "ogr-suprablock.xml").getroot()
    space = "{http://www.freedesktop.org/standards/shared-mime-info}"
    kind = mime.find(f"{space}mime-type")
    assert kind.get("type") == build.MIME_TYPE and kind.find(f"{space}glob").get("pattern") == "*.ogrsb"
    for size in build.HICOLOR_SIZES:
        assert (build.ICON_DIR / f"ogr-suprablock-{size}.png").is_file(), size


def test_the_scripts_of_macos_and_linux_keep_their_line_endings_and_are_ours():
    """A CRLF in a shell script breaks it on the user's system; and nothing of OGR InfraBlock, whose packaging this
    one follows, may stay: with its identifiers one program would replace the other."""

    for folder in ("macos", "linux", "windows"):
        for path in sorted((PACKAGING / folder).iterdir()):
            if path.is_file() and path.suffix != ".icns":
                data = path.read_bytes()
                assert folder == "windows" or b"\r" not in data, path.name
                for foreign in (b"infrablock", b"ogrib", b"41ac819b", b"b108d512", b"tunnel", "túnel".encode()):
                    assert foreign not in data.lower(), (path.name, foreign)


def test_rf23_a_file_from_the_finder_opens_and_the_untouched_start_window_closes():
    """macOS hands the file over with a ``QFileOpenEvent``: it opens in its window, and the empty project the program
    started with goes away only if nobody has touched it."""

    from PySide6.QtCore import QEvent

    from _gui import folder, program
    from ogr_suprablock.gui.file_open import FileOpenFilter
    from ogr_suprablock.gui.selftest import save_project

    class Event:
        def __init__(self, path):
            self.path = path

        def type(self):
            return QEvent.Type.FileOpen

        def file(self):
            return str(self.path)

    with folder() as where:
        path = save_project(where / "Talud ñ.ogrsb")
        for touched in (False, True):
            with program() as app:
                start = app.new_project()
                opener = FileOpenFilter(app, start)
                try:
                    if touched:
                        start.run("slope_geometry_set", compute=False, tension_crack={"exists": True})
                        assert start.document.modified
                    assert opener.eventFilter(app.qapp, Event(path)) is True
                    names = [w.project_name() for w in app.windows()]
                    assert path.name in names and (start in app.windows()) is touched, (touched, names)
                    assert opener.eventFilter(app.qapp, QEvent(QEvent.Type.User)) is False
                finally:
                    app.qapp.removeEventFilter(opener)
                    opener.deleteLater()
    main = (ROOT / "ogr_suprablock" / "__main__.py").read_text(encoding="utf-8")
    assert "FileOpenFilter(app, start)" in main


# ------------------------------------------------------------ RF-26: the program of macOS, open on a screen


def _checker():
    path = list(sys.path)
    try:
        return _module("ogr_suprablock_check_installers", PACKAGING / "check_installers.py")
    finally:
        sys.path[:] = path  # it puts packaging/windows there


def _capture(path, colour):
    from PySide6.QtGui import QColor, QImage

    image = QImage(200, 100, QImage.Format.Format_RGB32)
    image.fill(QColor("#fafafa"))
    for x in range(50):
        for y in range(40):
            image.setPixelColor(x, y, QColor(colour))
    assert image.save(str(path), "PNG")


def test_rf26_the_wedge_is_told_from_the_rest_of_the_window():
    checker = _checker()
    with tempfile.TemporaryDirectory() as folder:
        picture = Path(folder) / "screen.png"
        # the wedge in the light and in the shade; the row chosen, the joints of the table and the context are not it
        for colour, drawn in (("#e47e00", 2000), ("#804400", 2000), ("#ffdd66", 0), ("#e69f00", 0), ("#d8d2c8", 0)):
            _capture(picture, colour)
            assert checker.drawn_pixels(picture) == drawn, colour


def test_rf26_a_program_that_ends_or_draws_nothing_does_not_pass():
    checker = _checker()
    stays = [sys.executable, "-c", "import time; time.sleep(60)"]
    ends = [sys.executable, "-c", "raise SystemExit(11)"]
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
        for command, colour, passes in ((stays, "#e47e00", True), (stays, "#fafafa", False), (ends, "#e47e00", False)):
            checker.screenshot = lambda path, colour=colour: _capture(path, colour)
            try:
                checker.check_on_screen(command, Path(folder), starts=1, seconds=1.0 if command is stays else 30.0)
                passed = True
            except checker.CheckFailed:
                passed = False
            assert passed is passes, (command, colour)


def test_rf26_the_check_of_the_pkg_opens_the_installed_program_on_the_screen():
    text = (PACKAGING / "check_installers.py").read_text(encoding="utf-8")
    body = text.split("def check_pkg(")[1].split("\ndef ")[0]
    assert body.index("build.self_test(") < body.index("check_on_screen(") < body.rindex('"uninstall.sh")])')
