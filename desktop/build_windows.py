# -*- coding: utf-8 -*-
"""Đóng gói bộ cài đặt Susumu Desktop cho Windows (Susumu-Windows-Installer.zip).

Dùng trình chạy pythonw.exe có chữ ký số chính thức của Python Software Foundation
nên tương thích với Windows 11 Smart App Control và cài vào Start Menu / Desktop.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image

DESKTOP_DIR = Path(__file__).resolve().parent
APP_DIR = DESKTOP_DIR.parent
ROOT_DIR = APP_DIR.parents[1]
OUT_ROOT = ROOT_DIR / "build" / "susumu_windows"


def make_icon(png_path: Path, ico_path: Path) -> None:
    img = Image.open(png_path).convert("RGBA")
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])


def zip_dir(src_dir: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(src_dir.rglob("*")):
            if file_path.is_file():
                arc = Path("Susumu-Installer") / file_path.relative_to(src_dir)
                zf.write(file_path, arcname=str(arc))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    stage_dir = OUT_ROOT / "installer_stage"
    zip_path = OUT_ROOT / "Susumu-Windows-Installer.zip"

    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    make_icon(APP_DIR / "web" / "favicon-192.png", stage_dir / "susumu.ico")

    for name in (
        "Install-Susumu.cmd",
        "install_windows.ps1",
        "Uninstall-Susumu.cmd",
        "uninstall_windows.ps1",
    ):
        shutil.copy2(DESKTOP_DIR / name, stage_dir / name)

    desktop_dst = stage_dir / "desktop"
    desktop_dst.mkdir(parents=True, exist_ok=True)
    for name in ("app.py", "audio_packs.py", "popup.html", "requirements.txt"):
        shutil.copy2(DESKTOP_DIR / name, desktop_dst / name)

    shutil.copytree(APP_DIR / "web", stage_dir / "web")
    shutil.copytree(APP_DIR / "data", stage_dir / "data")
    official_images = APP_DIR / "official_media" / "images"
    if official_images.is_dir():
        shutil.copytree(official_images, stage_dir / "official_media" / "images")

    print(f"Đang nén {stage_dir} -> {zip_path}...")
    zip_dir(stage_dir, zip_path)

    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"OK: {zip_path} ({size_mb:.1f} MB, SHA-256={sha})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
