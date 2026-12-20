# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Freeze OGR SupraBlock with PyInstaller, check it, pack it and build its Windows installers (spec 021).

    python packaging/build.py                    # freeze, self-test, the .zip and both installers
    python packaging/build.py --installers-only  # rebuild only the installers from the staged folder
    python packaging/build.py --check-tag v0.1.0 # the tag names the package's version (RF-3)

One folder (PyInstaller's ``onedir``, as OGR Data): Qt and PySide6 stay as replaceable shared libraries (LGPL-3). The
check runs the executable from a temporary folder outside the source tree, without PYTHONPATH or PYTHONHOME, so it
cannot fall back on the sources: it must say it is frozen and pass ``--self-test`` (RF-5, RF-6). Everything goes to
``build/release/``:

* ``OGR-SupraBlock-<v>-windows-x64.zip``: a folder with ``OGR SupraBlock.exe`` (RF-4);
* ``OGR-SupraBlock-<v>-windows-x64-setup.exe`` (Inno Setup 6) and ``OGR-SupraBlock-<v>-windows-x64.msi`` (WiX
  Toolset 7), built from the same folder (RF-2).

Each one carries LICENSE, THIRD-PARTY-NOTICES.md and README.txt (RF-18). PyInstaller is the ``build`` extra of
pyproject.toml; Inno Setup and WiX are build tools, not dependencies of the program. Windows only: the executables of
macOS and Linux are out of the scope of spec 021.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
WINDOWS = PACKAGING / "windows"
WORK = ROOT / "build" / "freeze"
DIST = WORK / "dist"
RELEASE = ROOT / "build" / "release"
TOOLS = ROOT / "build" / "tools"
APP_NAME = "OGR SupraBlock"
EXE_NAME = f"{APP_NAME}.exe"
FILE_STEM = "OGR-SupraBlock"
PLATFORM_TAG = "windows-x64"
REPOSITORY = "https://github.com/samuelsl27/OGR-SupraBlock"
ICON_DIR = ROOT / "ogr_suprablock" / "gui" / "icons" / "app"
ICON = ICON_DIR / "ogr-suprablock.ico"


def version() -> str:
    """``ogr_suprablock.__version__``, read from its file (the package takes it from there: spec 021, RF-1)."""

    init = (ROOT / "ogr_suprablock" / "__init__.py").read_text(encoding="utf-8")
    found = next((line.split("=", 1)[1].strip().strip("\"'") for line in init.splitlines()
                  if line.startswith("__version__")), None)
    if not found:
        raise SystemExit("ogr_suprablock/__init__.py declares no __version__")
    return found


def check_tag(tag: str) -> str | None:
    """None when ``tag`` is ``v`` + the version of the package; else why not (RF-3)."""

    declared = version()
    if tag != f"v{declared}":
        return f"the tag {tag!r} is not v{declared}, the version of the package"
    return None


def archive_name(version_: str) -> str:
    return f"{FILE_STEM}-{version_}-{PLATFORM_TAG}.zip"


def installer_names(version_: str) -> tuple[str, str]:
    """The setup .exe and the .msi (RF-2)."""

    stem = f"{FILE_STEM}-{version_}-{PLATFORM_TAG}"
    return f"{stem}-setup.exe", f"{stem}.msi"


def package_data_files() -> list[tuple[Path, str]]:
    """Every file of ``[tool.setuptools.package-data]``, with the folder it goes to inside the executable."""

    import tomllib

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    base = ROOT / "ogr_suprablock"
    found: dict[Path, str] = {}
    for pattern in pyproject["tool"]["setuptools"]["package-data"]["ogr_suprablock"]:
        for path in sorted(base.glob(pattern)):
            if path.is_file():
                found[path] = path.parent.relative_to(ROOT).as_posix()
    return sorted(found.items())


def _require_windows() -> None:
    if sys.platform != "win32":
        raise SystemExit("spec 021 builds the Windows executable and installers: run it on Windows")


# ------------------------------------------------------------------ freeze (RF-4 to RF-6)


def freeze() -> Path:
    """Run PyInstaller; return the program folder."""

    WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--workpath", str(WORK / "work"), "--distpath", str(DIST),
                    str(PACKAGING / "ogr-suprablock.spec")], cwd=ROOT, check=True)
    return DIST / APP_NAME


def self_test(program: Path) -> dict:
    """Run ``--self-test`` outside the source tree and return the report; raise if it does not pass (RF-6)."""

    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    env["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory(prefix="ogr-suprablock-freeze-check-") as folder:
        report_path = Path(folder) / "report.json"
        done = subprocess.run([str(program), "--self-test", str(report_path)], cwd=folder, env=env,
                              capture_output=True, text=True, timeout=900)
        if not report_path.is_file():
            raise SystemExit(f"self-test wrote no report (exit {done.returncode}):\n{done.stdout}\n{done.stderr}")
        report = json.loads(report_path.read_text(encoding="utf-8"))
    for check in report["checks"]:
        print(f"  {'ok  ' if check['ok'] else 'FAIL'} {check['name']}: {check['detail']}")
    if done.returncode != 0 or not report["ok"]:
        raise SystemExit(f"self-test FAILED (exit {done.returncode})\n{json.dumps(report, indent=2)}")
    if not report["frozen"]:
        raise SystemExit("self-test passed, but not in a frozen program: it ran from the sources")
    if report["version"] != version():
        raise SystemExit(f"the executable says version {report['version']}, the package {version()}")
    return report


# ------------------------------------------------------------------ pack (RF-4, RF-18)


def _documents(folder: Path, version_: str) -> None:
    """LICENSE, the notices of the bundled libraries and README.txt next to the program (RF-18)."""

    shutil.copy(ROOT / "LICENSE", folder / "LICENSE.txt")
    shutil.copy(PACKAGING / "THIRD-PARTY-NOTICES.md", folder / "THIRD-PARTY-NOTICES.md")
    readme = (PACKAGING / "README.txt").read_text(encoding="utf-8")
    readme = readme.replace("{version}", version_).replace("{repository}", REPOSITORY)
    (folder / "README.txt").write_text(readme, encoding="utf-8", newline="\r\n")


def staged_folder(version_: str) -> Path:
    return WORK / "stage" / archive_name(version_).removesuffix(".zip")


def pack(bundle: Path) -> Path:
    """The portable .zip: one folder with the program and its documents."""

    version_ = version()
    stage = staged_folder(version_)
    shutil.rmtree(stage.parent, ignore_errors=True)
    shutil.copytree(bundle, stage, symlinks=True)
    _documents(stage, version_)
    RELEASE.mkdir(parents=True, exist_ok=True)
    out = RELEASE / archive_name(version_)
    out.unlink(missing_ok=True)
    shutil.make_archive(str(out).removesuffix(".zip"), "zip", root_dir=stage.parent, base_dir=stage.name)
    return out


# ------------------------------------------------------------------ installers (RF-7 to RF-18)


def require_tool(name: str, places: list[Path], how: str) -> Path:
    """The first of ``places`` that exists, else ``name`` on the PATH; stop the build saying ``how`` if neither."""

    for place in places:
        if place.is_file():
            return place
    found = shutil.which(name)
    if found:
        return Path(found)
    raise SystemExit(f"{name} not found (looked on the PATH and in {', '.join(str(p) for p in places)}): {how}")


def _iscc() -> Path:
    # where its installer puts it: for the current user, or for all users (32 or 64-bit Program Files)
    bases = [(os.environ.get("LOCALAPPDATA"), "Programs"), (os.environ.get("ProgramFiles(x86)"), ""),
             (os.environ.get("ProgramFiles"), "")]
    places = [Path(folder) / sub / "Inno Setup 6" / "ISCC.exe" for folder, sub in bases if folder]
    return require_tool("ISCC", places, "install Inno Setup 6 (https://jrsoftware.org/isdl.php, "
                        "or: winget install JRSoftware.InnoSetup)")


def _staged(version_: str) -> Path:
    stage = staged_folder(version_)
    if not (stage / EXE_NAME).is_file():
        raise SystemExit(f"no staged program in {stage}: run packaging/build.py first")
    return stage


def _windows_module(name: str):
    """A helper module of packaging/windows (msi_tools, branding)."""

    sys.path.insert(0, str(WINDOWS))
    try:
        return __import__(name)
    finally:
        sys.path.remove(str(WINDOWS))


def wizard_images() -> dict:
    """RF-16: the program's icon for both wizards, drawn now from the icon of spec 020."""

    return _windows_module("branding").make_images(WORK / "branding")


def build_setup_exe(stage: Path, version_: str) -> Path:
    """Inno Setup: the installer with the wizard (RF-7 to RF-13, RF-16, RF-18)."""

    out = RELEASE / installer_names(version_)[0]
    out.unlink(missing_ok=True)
    RELEASE.mkdir(parents=True, exist_ok=True)
    images = wizard_images()
    subprocess.run([str(_iscc()), "/Q", f"/DAppVersion={version_}", f"/DSourceDir={stage}",
                    f"/DOutputDir={RELEASE}", f"/DOutputName={out.stem}", f"/DIconFile={ICON}",
                    "/DWizardImages=" + ",".join(str(p) for p in images["inno_side"]),
                    "/DWizardSmallImages=" + ",".join(str(p) for p in images["inno_small"]),
                    str(WINDOWS / "ogr-suprablock.iss")], check=True)
    return out


WIX_VERSION = "7.0.1"  # the CLI and its UI extension must be the same version
WIX_EULA = "wix7"  # its EULA accepted for the suite by the owner on 2026-12-07 (OGR Data, spec 044); spec 021
MSI_CULTURES = (("en-US", 1033), ("es-ES", 3082))  # English is the package; Spanish its transform (RF-8)
#: the UpgradeCode of the .msi, never to change (RF-12), and the namespace of the ProductCode of each version
UPGRADE_CODE = "4485EA44-66D4-4E47-AAA2-CD0FED77AC45"
PRODUCT_CODE_NAMESPACE = uuid.UUID(UPGRADE_CODE)


def product_code(version_: str) -> str:
    """The ProductCode of a version: the same in both language builds, so the transform holds only texts."""

    return str(uuid.uuid5(PRODUCT_CODE_NAMESPACE, f"{APP_NAME} {version_}")).upper()


def license_rtf(text: str) -> str:
    """The licence as RTF, for the licence page of the .msi wizard (RF-18)."""

    def escape(line: str) -> str:
        line = line.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
        return "".join(c if ord(c) < 128 else f"\\u{ord(c) if ord(c) < 32768 else ord(c) - 65536}?" for c in line)

    body = "\\par\n".join(escape(line) for line in text.splitlines())
    return "{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0\\fmodern Consolas;}}\\f0\\fs16\n" + body + "\\par\n}\n"


def _wix() -> tuple[Path, dict]:
    """The wix CLI and the environment to run it (a .NET from build/tools when it was installed there)."""

    home = Path(os.environ.get("USERPROFILE", "~")).expanduser()
    wix = require_tool("wix", [TOOLS / "wix" / "wix.exe", home / ".dotnet" / "tools" / "wix.exe"],
                       f"install WiX Toolset {WIX_VERSION} (dotnet tool install --global wix --version {WIX_VERSION})")
    env = dict(os.environ)
    if (TOOLS / "dotnet" / "dotnet.exe").is_file() and not env.get("DOTNET_ROOT"):
        env["DOTNET_ROOT"] = str(TOOLS / "dotnet")
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    return wix, env


def build_msi(stage: Path, version_: str) -> Path:
    """WiX: the Windows Installer package, English with the Spanish transform embedded (RF-7 to RF-18)."""

    msi_tools = _windows_module("msi_tools")
    images = wizard_images()
    wix, env = _wix()
    work = WORK / "msi"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    # the extension cache goes to work/.wix, not to the user's profile
    subprocess.run([str(wix), "extension", "add", "-acceptEula", WIX_EULA, f"WixToolset.UI.wixext/{WIX_VERSION}"],
                   cwd=work, env=env, check=True)
    rtf = work / "LICENSE.rtf"
    rtf.write_text(license_rtf((ROOT / "LICENSE").read_text(encoding="utf-8")), encoding="ascii")
    built = {}
    for culture, language in MSI_CULTURES:
        out = work / f"{culture}.msi"
        subprocess.run([str(wix), "build", "-acceptEula", WIX_EULA, "-nologo", "-arch", "x64",
                        "-ext", f"WixToolset.UI.wixext/{WIX_VERSION}", "-culture", culture,
                        "-loc", str(WINDOWS / f"{culture}.wxl"),
                        "-d", f"AppVersion={version_}", "-d", f"ProductCode={{{product_code(version_)}}}",
                        "-d", f"UpgradeCode={{{UPGRADE_CODE}}}",
                        "-d", f"Language={language}", "-d", f"SourceDir={stage}",
                        "-d", f"IconFile={ICON}", "-d", f"LicenseRtf={rtf}",
                        "-d", f"BannerBmp={images['msi_banner']}", "-d", f"DialogBmp={images['msi_dialog']}",
                        "-cabcache", str(work / "cabs"), "-pdbtype", "none",
                        str(WINDOWS / "ogr-suprablock.wxs"), "-o", str(out)], cwd=work, env=env, check=True)
        # RF-15: WiX's perUserOrMachine scope sets MSIINSTALLPERUSER=1, so a silent install would be per-user;
        # without it, ALLUSERS=2 installs for all users unless MSIINSTALLPERUSER=1 is given, and the wizard's scope
        # dialog sets it when "just for you" is chosen
        msi_tools.remove_property(out, "MSIINSTALLPERUSER")
        built[culture] = out
    msi_tools.embed_language(built["en-US"], built["es-ES"], msi_tools.spanish_lcids())
    out = RELEASE / installer_names(version_)[1]
    RELEASE.mkdir(parents=True, exist_ok=True)
    shutil.copy(built["en-US"], out)
    return out


def installers(stage: Path) -> list[Path]:
    """Both Windows installers from the staged folder of the .zip."""

    version_ = version()
    return [build_setup_exe(stage, version_), build_msi(stage, version_)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check-tag", metavar="TAG", help="only check that TAG is v + the package version")
    parser.add_argument("--installers-only", action="store_true",
                        help="only build the installers, from the folder staged by a previous run")
    options = parser.parse_args(argv)
    if options.check_tag is not None:
        problem = check_tag(options.check_tag)
        print(problem or f"{options.check_tag}: matches the package version")
        return 1 if problem else 0
    _require_windows()
    if options.installers_only:
        stage = _staged(version())
        _documents(stage, version())  # README, LICENSE and notices as they are now
        outputs = installers(stage)
    else:
        bundle = freeze()
        program = bundle / EXE_NAME
        print(f"self-test of {program}")
        self_test(program)
        outputs = [pack(bundle)]
        outputs += installers(_staged(version()))
    for out in outputs:
        print(f"{out} ({out.stat().st_size / 2**20:.0f} MB)")
    if os.environ.get("GITHUB_OUTPUT"):  # the release workflow uploads these files (RF-2)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write("archive<<EOF\n" + "\n".join(str(out) for out in outputs) + "\nEOF\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
