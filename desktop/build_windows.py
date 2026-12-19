# -*- coding: utf-8 -*-
"""Đóng gói Susumu Desktop thành bộ cài đặt Susumu-Setup.exe (PyInstaller + Inno Setup)."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

DESKTOP_DIR = Path(__file__).resolve().parent
APP_DIR = DESKTOP_DIR.parent
ROOT_DIR = APP_DIR.parents[1]
OUT_ROOT = ROOT_DIR / "build" / "susumu_windows"


def find_iscc() -> Path:
    in_path = shutil.which("ISCC") or shutil.which("iscc")
    if in_path:
        return Path(in_path)
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError("Không tìm thấy Inno Setup 6 (ISCC.exe).")


def make_icon(png_path: Path, ico_path: Path) -> None:
    img = Image.open(png_path).convert("RGBA")
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    dist_dir = OUT_ROOT / "dist"
    work_dir = OUT_ROOT / "work"
    spec_dir = OUT_ROOT / "spec"
    ico_path = OUT_ROOT / "susumu.ico"
    setup_exe = OUT_ROOT / "Susumu-Setup.exe"

    iscc = find_iscc()
    print(f"Dùng Inno Setup: {iscc}")

    for d in (dist_dir, work_dir, spec_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    make_icon(APP_DIR / "web" / "favicon-192.png", ico_path)

    add_data = [
        f"{APP_DIR / 'web'};web",
        f"{APP_DIR / 'data'};data",
        f"{APP_DIR / 'official_media' / 'images'};official_media/images",
        f"{DESKTOP_DIR / 'popup.html'};desktop",
        f"{DESKTOP_DIR / 'audio_packs.py'};desktop",
    ]
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noconsole",
        "--name",
        "Susumu",
        "--icon",
        str(ico_path),
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(spec_dir),
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--hidden-import",
        "pystray._win32",
        "--hidden-import",
        "edge_tts",
    ]
    for item in add_data:
        cmd.extend(["--add-data", item])
    cmd.append(str(DESKTOP_DIR / "app.py"))

    print("Đang chạy PyInstaller...")
    res = subprocess.run(cmd, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        return res.returncode

    app_dist = dist_dir / "Susumu"
    if not (app_dist / "Susumu.exe").is_file():
        print("Lỗi: không thấy Susumu.exe sau khi build.")
        return 1

    if setup_exe.exists():
        setup_exe.unlink()

    print("Đang đóng gói Susumu-Setup.exe bằng Inno Setup...")
    iscc_cmd = [
        str(iscc),
        f"/DIcoPath={ico_path}",
        f"/DOutDir={OUT_ROOT}",
        f"/DDistDir={app_dist}",
        str(DESKTOP_DIR / "susumu.iss"),
    ]
    res2 = subprocess.run(iscc_cmd, cwd=str(ROOT_DIR))
    if res2.returncode != 0 or not setup_exe.is_file():
        return res2.returncode or 1

    sha = hashlib.sha256(setup_exe.read_bytes()).hexdigest()
    size_mb = setup_exe.stat().st_size / (1024 * 1024)
    print(f"OK: {setup_exe} ({size_mb:.1f} MB, SHA-256={sha})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
