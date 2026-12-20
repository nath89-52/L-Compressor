# -*- mode: python ; coding: utf-8 -*-
# Build : pyinstaller L-Compressor.spec
# Fonctionne sous Windows ET Linux : sous Windows, ffmpeg.exe et VLC sont embarqués.
import sys
from pathlib import Path

ROOT = Path(SPECPATH)
windows = sys.platform == "win32"

binaries = []
datas = [(str(ROOT / "assets"), "assets")]

if windows:
    binaries += [
        (str(ROOT / "ffmpeg" / "windows" / "ffmpeg.exe"), "."),
        (str(ROOT / "vlc" / "libvlc.dll"), "vlc"),
        (str(ROOT / "vlc" / "libvlccore.dll"), "vlc"),
    ]
    datas += [(str(ROOT / "vlc" / "plugins"), "vlc/plugins")]

a = Analysis(
    [str(ROOT / "src" / "main.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="L-Compressor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(ROOT / "assets" / "logo.ico")],
)
