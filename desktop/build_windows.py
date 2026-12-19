# -*- coding: utf-8 -*-
"""Đóng gói Susumu Desktop (.exe) + nén Susumu-Windows.zip."""
from __future__ import annotations

import hashlib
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


def make_icon(png_path: Path, ico_path: Path) -> None:
    img = Image.open(png_path).convert("RGBA")
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])


def zip_dir(src_dir: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(src_dir.rglob("*")):
            if file_path.is_file():
                arc = Path("Susumu") / file_path.relative_to(src_dir)
                zf.write(file_path, arcname=str(arc))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    dist_dir = OUT_ROOT / "dist"
    work_dir = OUT_ROOT / "work"
    spec_dir = OUT_ROOT / "spec"
    ico_path = OUT_ROOT / "susumu.ico"
    zip_path = OUT_ROOT / "Susumu-Windows.zip"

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
    exe_path = app_dist / "Susumu.exe"
    if not exe_path.is_file():
        print("Lỗi: không thấy Susumu.exe sau khi build.")
        return 1

    print(f"Đang nén {app_dist} -> {zip_path}...")
    zip_dir(app_dist, zip_path)

    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"OK: {exe_path}")
    print(f"OK: {zip_path} ({size_mb:.1f} MB, SHA-256={sha})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
