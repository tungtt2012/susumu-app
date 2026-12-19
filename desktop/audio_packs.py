# -*- coding: utf-8 -*-
"""Trình tải 7 gói audio Google Drive sau khi cài cho Susumu Windows."""
from __future__ import annotations

import hashlib
import threading
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioPack:
    id: str
    name: str
    file_id: str
    file_name: str
    bytes: int
    sha256: str

    @property
    def download_url(self) -> str:
        return (
            f"https://drive.usercontent.google.com/download"
            f"?id={self.file_id}&export=download&confirm=t"
        )


PACKS: tuple[AudioPack, ...] = (
    AudioPack(
        id="tts",
        name="TTS 48 kbps",
        file_id="18gdKp0LORFjJ6_7XOWLxXTzrBgI1PWUs",
        file_name="tts.zip",
        bytes=326583530,
        sha256="cf456b7f142ced991865069c2c694c7b905f99a1b984a83d8010117ba9e06b83",
    ),
    AudioPack(
        id="minna",
        name="Minna nghe",
        file_id="1lJXMQ06aPTCKX3XBNdF42w8G_VydMIQq",
        file_name="minna.zip",
        bytes=465850618,
        sha256="4f9ccd462420e8ccd4f4214e4a5c61da1e9c27902d2d3b63e9f2327c80c148ea",
    ),
    AudioPack(
        id="shinkanzen",
        name="Shinkanzen nghe",
        file_id="1kuK2JL3jlwlX0XuGmfTfE1zDj1UHEBw-",
        file_name="shinkanzen.zip",
        bytes=927120973,
        sha256="9640913bbc5467d59582b55ff529f9597c076376dca816beac36a90cbf093ad5",
    ),
    AudioPack(
        id="marugoto",
        name="Marugoto nghe",
        file_id="11atILwMYxf_Yn7c7nb1IXbTLn_2h-oef",
        file_name="marugoto.zip",
        bytes=1375407505,
        sha256="6a230b7ba7a79942c7ef600f86f5907fa42a20731b3e606f6302e778998af3a9",
    ),
    AudioPack(
        id="official",
        name="Đề nghe chính thức",
        file_id="1E4nwIXdFjDG4RokVNxzh3UzVKHtSvbFj",
        file_name="official.zip",
        bytes=6275176982,
        sha256="c30fe2dd112153bdf5e66b059d76d025bcbb853c01d5c922d5f5eea5450fc439",
    ),
    AudioPack(
        id="nook",
        name="Đề nghe Nook",
        file_id="1BUYbX0m2f9LslYLzg6o1TwbkaCbVB7De",
        file_name="nook.zip",
        bytes=1332352264,
        sha256="ba02944cef82b34ccfe87cc43be80d36eb64eb47e1b81164ee2504b0904d06da",
    ),
    AudioPack(
        id="topic_listening",
        name="Nghe theo chủ đề",
        file_id="15Qh3eueFQiepSe7tn2AHDzl_tTmn5i6p",
        file_name="topic_listening.zip",
        bytes=80564614,
        sha256="f6b69afab15fb5cbbea9a1707424ec0066f2d12a12bf5b32bc5e2efc52ce3e9f",
    ),
)


class DesktopAudioManager:
    def __init__(self, audio_dir: Path) -> None:
        self.audio_dir = audio_dir
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir = audio_dir / "_tmp"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._running = False
        self._stop_requested = False
        self._state = "idle"
        self._current_pack = ""
        self._current_downloaded = 0
        self._extract_pct = 0
        self._error = ""
        self.total_bytes = sum(p.bytes for p in PACKS)

    def _marker_path(self, pack: AudioPack) -> Path:
        return self.audio_dir / f".pack_{pack.id}.done"

    def is_pack_done(self, pack: AudioPack) -> bool:
        marker = self._marker_path(pack)
        if not marker.is_file():
            return False
        try:
            return marker.read_text(encoding="utf-8").strip().lower() == pack.sha256.lower()
        except OSError:
            return False

    def all_ready(self) -> bool:
        return all(self.is_pack_done(p) for p in PACKS)

    def status(self) -> dict:
        with self._lock:
            done_bytes = sum(p.bytes for p in PACKS if self.is_pack_done(p))
            ready = self.all_ready()
            downloaded = self.total_bytes if ready else min(
                self.total_bytes, done_bytes + self._current_downloaded
            )
            pct = 100 if ready else int((downloaded * 100) / self.total_bytes) if self.total_bytes else 0
            return {
                "ready": ready,
                "state": "ready" if ready else self._state,
                "pack": self._current_pack,
                "percent": pct,
                "extractPercent": self._extract_pct,
                "downloaded": downloaded,
                "total": self.total_bytes,
                "network": "wifi",
                "allowMetered": True,
                "error": self._error,
            }

    def start(self) -> None:
        with self._lock:
            if self._running or self.all_ready():
                return
            self._running = True
            self._stop_requested = False
            self._error = ""
            self._state = "downloading"
        t = threading.Thread(target=self._run, name="susumu-audio-dl", daemon=True)
        t.start()

    def retry(self) -> None:
        self.start()

    def stop(self) -> None:
        self._stop_requested = True

    def _run(self) -> None:
        try:
            for pack in PACKS:
                if self._stop_requested:
                    return
                if self.is_pack_done(pack):
                    continue
                self._download_and_extract(pack)
            with self._lock:
                self._state = "ready"
                self._current_pack = ""
                self._current_downloaded = 0
                self._extract_pct = 100
        except Exception as exc:
            with self._lock:
                self._state = "error"
                self._error = str(exc)
        finally:
            with self._lock:
                self._running = False

    def _download_and_extract(self, pack: AudioPack) -> None:
        zip_path = self.tmp_dir / pack.file_name
        with self._lock:
            self._state = "downloading"
            self._current_pack = pack.name
            self._current_downloaded = 0
            self._extract_pct = 0

        req = urllib.request.Request(
            pack.download_url,
            headers={"User-Agent": "SusumuDesktop/1.0"},
        )
        hasher = hashlib.sha256()
        dl_bytes = 0
        with urllib.request.urlopen(req, timeout=60) as resp, open(zip_path, "wb") as out:
            while True:
                if self._stop_requested:
                    return
                chunk = resp.read(262144)
                if not chunk:
                    break
                out.write(chunk)
                hasher.update(chunk)
                dl_bytes += len(chunk)
                with self._lock:
                    self._current_downloaded = min(dl_bytes, pack.bytes)

        digest = hasher.hexdigest().lower()
        if digest != pack.sha256.lower():
            zip_path.unlink(missing_ok=True)
            raise RuntimeError(f"SHA-256 không khớp ở gói {pack.name}")

        with self._lock:
            self._state = "extracting"
            self._extract_pct = 0

        with zipfile.ZipFile(zip_path, "r") as zf:
            members = [m for m in zf.infolist() if not m.is_dir()]
            total_members = max(1, len(members))
            for idx, member in enumerate(members, start=1):
                if self._stop_requested:
                    return
                rel = Path(member.filename)
                if rel.is_absolute() or ".." in rel.parts:
                    continue
                target = self.audio_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member, "r") as src, open(target, "wb") as dst:
                    while True:
                        buf = src.read(262144)
                        if not buf:
                            break
                        dst.write(buf)
                if idx % 20 == 0 or idx == total_members:
                    with self._lock:
                        self._extract_pct = int((idx * 100) / total_members)

        zip_path.unlink(missing_ok=True)
        self._marker_path(pack).write_text(pack.sha256, encoding="utf-8")
        with self._lock:
            self._current_downloaded = 0
            self._extract_pct = 100
