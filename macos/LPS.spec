# Linux Photo Studio - Epson Edition
# Permanent portable macOS build specification.

from pathlib import Path
import platform
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent
SOURCE = ROOT / "app"
ICON = ROOT / "macos" / "LPS.icns"

assert (SOURCE / "main.py").is_file()
assert ICON.is_file()

hiddenimports = [
    "cups",
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtPrintSupport",
    "PySide6.QtSvg",
]

hiddenimports += collect_submodules("lps_shared")

resources = [
    "assets",
    "lps_shared",
    "LPS_Business_Card_v0.2.0",
    "LPS_Free_Layout_v0.1.1",
    "LPS_Photo_Layout_BuiltIn_Patterns_v0.7.5",
]

datas = [(str(SOURCE / name), name) for name in resources]

for filename in [
    "LICENSE",
    "BUILD_POLICY.md",
    "docs/THIRD_PARTY_NOTICES.md",
    "docs/ARTWORK_LICENSING_REGISTER.md",
]:
    datas.append((str(ROOT / filename), "Licences"))

a = Analysis(
    [str(SOURCE / "main.py")],
    pathex=[str(SOURCE)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "fitz",
        "pymupdf",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Linux Photo Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    argv_emulation=False,
    target_arch=platform.machine(),
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Linux Photo Studio",
)

app = BUNDLE(
    coll,
    name="Linux Photo Studio.app",
    icon=str(ICON),
    bundle_identifier="org.linuxphotostudio.epson",
)
