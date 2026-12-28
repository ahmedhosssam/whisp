# Tells PyInstaller how to make Whisp.app. Run packaging/build.sh to use it.

import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata

PROJECT = Path(SPECPATH).parent
VERSION = tomllib.loads((PROJECT / "pyproject.toml").read_text())["project"]["version"]

analysis = Analysis(
    ["whisp_app.py"],
    # PyInstaller only finds what is imported, so the rest is listed here.
    datas=[
        *collect_data_files("whisp"),  # the menu bar icon
        *copy_metadata("whisp"),  # the version, for the log
        # transcribe.cpp finds its engine through the metadata of the package that has it.
        *copy_metadata("transcribe-cpp"),
        *copy_metadata("transcribe-cpp-native"),
        *collect_data_files("transcribe_cpp_native"),
        *copy_metadata("hf-xet"),  # without it, models download the slow way
    ],
    binaries=collect_dynamic_libs("transcribe_cpp_native"),
    hiddenimports=["transcribe_cpp_native", "transcribe_cpp_native._contract", "hf_xet"],
    excludes=["tkinter"],
)
# Leave out the path of this folder on your Mac, and sounddevice's libraries for Windows.
analysis.datas = [file for file in analysis.datas if not file[0].endswith(("direct_url.json", ".dll"))]

app = BUNDLE(
    COLLECT(
        EXE(
            PYZ(analysis.pure),
            analysis.scripts,
            exclude_binaries=True,
            name="Whisp",
            console=False,
        ),
        analysis.binaries,
        analysis.datas,
        name="Whisp",
    ),
    name="Whisp.app",
    icon="Whisp.icns",
    version=VERSION,
    # macOS ties the permissions to this, so changing it means granting them again.
    bundle_identifier="io.github.ahmedhosssam.whisp",
    info_plist={
        "LSUIElement": True,  # no Dock icon
        "LSMinimumSystemVersion": "14.0",  # what numpy needs
        "NSMicrophoneUsageDescription": "Whisp turns what you say into text while you hold Option.",
    },
)
