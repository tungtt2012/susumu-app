# -*- coding: utf-8 -*-
"""Susumu Desktop — Ứng dụng học tiếng Nhật độc lập cho Windows."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import logging
import os
import socket
import sys
import threading
import time
import winreg
from ctypes import wintypes
from pathlib import Path

import edge_tts
import pystray
import uvicorn
import webview
from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

FROZEN = getattr(sys, "frozen", False)
BASE_DIR = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]
DESKTOP_DIR = (BASE_DIR / "desktop") if FROZEN else Path(__file__).resolve().parent
sys.path.insert(0, str(DESKTOP_DIR))

from audio_packs import DesktopAudioManager  # noqa: E402

WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
OFFICIAL_MEDIA_DIR = BASE_DIR / "official_media"
USER_DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Susumu"
AUDIO_DIR = USER_DATA_DIR / "audio"
TTS_CACHE_DIR = USER_DATA_DIR / "audio_cache"
WEBVIEW_STORAGE_DIR = USER_DATA_DIR / "webview"

MAIN_TITLE = "Susumu — Học tiếng Nhật"
POPUP_TITLE = "Susumu Noti"

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = wintypes.HWND(-1)
SPI_GETWORKAREA = 0x0030

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
_user32.FindWindowW.restype = wintypes.HWND
_user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.GetWindowLongW.restype = ctypes.c_long
_user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
_user32.SetWindowLongW.restype = ctypes.c_long
_user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.UINT,
]
_user32.SetWindowPos.restype = wintypes.BOOL
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.ShowWindow.restype = wintypes.BOOL
_user32.GetDpiForWindow.argtypes = [wintypes.HWND]
_user32.GetDpiForWindow.restype = wintypes.UINT
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsWindowVisible.restype = wintypes.BOOL
_user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
_user32.SystemParametersInfoW.restype = wintypes.BOOL

LOG = logging.getLogger("susumu.desktop")

DESKTOP_BRIDGE_SCRIPT = """<script>
(function () {
  function syncPost(url, bodyObj) {
    try {
      var xhr = new XMLHttpRequest();
      xhr.open('POST', url, false);
      xhr.setRequestHeader('Content-Type', 'application/json');
      xhr.send(JSON.stringify(bodyObj || {}));
      if (xhr.status >= 200 && xhr.status < 300) {
        return JSON.parse(xhr.responseText || '{}');
      }
    } catch (_) {}
    return null;
  }
  function syncGetText(url) {
    try {
      var xhr = new XMLHttpRequest();
      xhr.open('GET', url, false);
      xhr.send(null);
      if (xhr.status >= 200 && xhr.status < 300) return xhr.responseText || '';
    } catch (_) {}
    return '';
  }
  window.DesktopNotify = {
    show: function (payloadJson) {
      var res = syncPost('/api/desktop/notify', { payload: payloadJson });
      return !!(res && res.ok);
    }
  };
  window.DesktopAudioDownload = {
    status: function () {
      return syncGetText('/api/desktop/audio/status');
    },
    start: function () {
      syncPost('/api/desktop/audio/start', {});
    },
    retry: function () {
      syncPost('/api/desktop/audio/retry', {});
    }
  };
})();
</script>"""


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ,
        ) as key:
            val, _ = winreg.QueryValueEx(key, "Susumu")
            return bool(val)
    except OSError:
        return False


def toggle_autostart() -> bool:
    reg_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    enabled = is_autostart_enabled()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                try:
                    winreg.DeleteValue(key, "Susumu")
                except FileNotFoundError:
                    pass
                return False
            if FROZEN:
                exe_cmd = f'"{sys.executable}"'
            else:
                py_exe = Path(sys.executable)
                pyw = py_exe.with_name("pythonw.exe")
                runner = pyw if pyw.is_file() else py_exe
                exe_cmd = f'"{runner}" "{Path(__file__).resolve()}"'
            winreg.SetValueEx(key, "Susumu", 0, winreg.REG_SZ, exe_cmd)
            return True
    except OSError:
        return enabled


def get_work_area() -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    _user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


def get_popup_hwnd(popup_win) -> int:
    try:
        native = getattr(popup_win, "native", None)
        if native is not None and hasattr(native, "Handle"):
            return int(native.Handle.ToInt64())
    except Exception as exc:
        LOG.warning("native Handle error: %s", exc)
    return int(_user32.FindWindowW(None, POPUP_TITLE) or 0)


def get_dpi_scale(hwnd: int) -> float:
    try:
        dpi = _user32.GetDpiForWindow(hwnd)
        if dpi and dpi > 0:
            return float(dpi) / 96.0
    except Exception:
        pass
    return 1.0


def apply_popup_no_activate_style(popup_win) -> int:
    hwnd = get_popup_hwnd(popup_win)
    if hwnd:
        ex_style = _user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        # Chỉ giữ WS_EX_TOOLWINDOW (bỏ WS_EX_NOACTIVATE) để WebView2 nhận click chuột bình thường;
        # việc không cướp focus khi hiện lên đã được xử lý bằng SWP_NOACTIVATE / SW_SHOWNOACTIVATE.
        new_style = (ex_style | WS_EX_TOOLWINDOW) & ~WS_EX_NOACTIVATE
        _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
    return hwnd


def position_popup_no_activate(
    popup_win, width_dip: int, height_dip: int, position: str = "bottom-right"
) -> tuple[int, int, int, int] | None:
    hwnd = apply_popup_no_activate_style(popup_win)
    if not hwnd:
        LOG.warning("position_popup_no_activate: hwnd not found")
        return None
    scale = get_dpi_scale(hwnd)
    width = int(round(width_dip * scale))
    height = int(round(height_dip * scale))
    margin = int(round(16 * scale))
    left, top, right, bottom = get_work_area()
    pos = (position or "bottom-right").strip().lower()
    if pos == "top-left":
        x = left + margin
        y = top + margin
    elif pos == "top-right":
        x = max(left + 8, right - width - margin)
        y = top + margin
    elif pos == "bottom-left":
        x = left + margin
        y = max(top + 8, bottom - height - margin)
    else:
        x = max(left + 8, right - width - margin)
        y = max(top + 8, bottom - height - margin)
    ok = _user32.SetWindowPos(
        hwnd,
        HWND_TOPMOST,
        x,
        y,
        width,
        height,
        SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )
    _user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    LOG.info("position_popup pos=%s hwnd=%s ok=%s rect=(%s,%s,%s,%s)", pos, hwnd, ok, x, y, width, height)
    return (x, y, x + width, y + height)


def get_popup_rect(popup_win) -> tuple[int, int, int, int] | None:
    hwnd = get_popup_hwnd(popup_win)
    if not hwnd:
        return None
    rect = wintypes.RECT()
    if _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return (rect.left, rect.top, rect.right, rect.bottom)
    return None


def hide_popup_window(popup_win) -> None:
    try:
        hwnd = get_popup_hwnd(popup_win)
        if hwnd:
            _user32.ShowWindow(hwnd, SW_HIDE)
        else:
            popup_win.hide()
    except Exception as exc:
        LOG.warning("hide_popup_window error: %s", exc)


class SusumuDesktopApp:
    def __init__(self, test_popup: bool = False) -> None:
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        WEBVIEW_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=str(USER_DATA_DIR / "desktop.log"),
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            encoding="utf-8",
        )

        self.test_popup = test_popup
        self.audio_manager = DesktopAudioManager(AUDIO_DIR)
        self.port = find_free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.main_win = None
        self.popup_win = None
        self.tray_icon = None
        self.quitting = False
        self.popup_ready = False
        self.last_payload: dict | None = None

    def create_fastapi(self) -> FastAPI:
        app = FastAPI(title="Susumu Desktop", docs_url=None, redoc_url=None)
        app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")
        app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")
        app.mount("/audio", StaticFiles(directory=str(AUDIO_DIR)), name="audio")
        if OFFICIAL_MEDIA_DIR.is_dir():
            app.mount("/media/official", StaticFiles(directory=str(OFFICIAL_MEDIA_DIR)), name="media-official")

        @app.get("/")
        def index():
            html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
            if "</head>" in html:
                html = html.replace("</head>", f"{DESKTOP_BRIDGE_SCRIPT}\n</head>", 1)
            else:
                html = html.replace("</body>", f"{DESKTOP_BRIDGE_SCRIPT}\n</body>", 1)
            return HTMLResponse(html)

        @app.get("/desktop/popup.html")
        def popup_page():
            return FileResponse(DESKTOP_DIR / "popup.html", media_type="text/html")

        @app.get("/api/catalog")
        def catalog():
            return FileResponse(DATA_DIR / "catalog.json", media_type="application/json")

        @app.get("/api/health")
        def health():
            return {"ok": True, "desktop": True}

        @app.get("/api/tts")
        async def synthesize(
            text: str = Query(..., min_length=1, max_length=200),
            voice: str = Query("nanami"),
            rate: int = Query(0, ge=-30, le=30),
        ):
            voice_name = "vi-VN-HoaiMyNeural" if voice == "vi" else "ja-JP-NanamiNeural"
            key = hashlib.sha1(f"{voice_name}|{rate}|{text}".encode("utf-8")).hexdigest()
            cached = TTS_CACHE_DIR / f"{key}.mp3"
            if not cached.is_file():
                try:
                    rate_str = f"{rate:+d}%"
                    comm = edge_tts.Communicate(text, voice_name, rate=rate_str)
                    await comm.save(str(cached))
                except Exception as exc:
                    return JSONResponse({"error": f"TTS lỗi: {exc}"}, status_code=502)
            return FileResponse(
                cached,
                media_type="audio/mpeg",
                headers={"Cache-Control": "public, max-age=31536000, immutable"},
            )

        @app.get("/api/desktop/audio/status")
        def audio_status():
            return JSONResponse(self.audio_manager.status())

        @app.post("/api/desktop/audio/start")
        def audio_start():
            self.audio_manager.start()
            return {"ok": True}

        @app.post("/api/desktop/audio/retry")
        def audio_retry():
            self.audio_manager.retry()
            return {"ok": True}

        @app.get("/api/desktop/popup-current")
        def popup_current():
            self.popup_ready = True
            return JSONResponse(self.last_payload or {})

        @app.post("/api/desktop/notify")
        async def desktop_notify(request: Request):
            body = await request.json()
            raw = body.get("payload", "{}")
            payload = json.loads(raw) if isinstance(raw, str) else (raw or {})
            self.show_popup(payload)
            return {"ok": True}

        @app.post("/api/desktop/popup-action")
        async def popup_action(request: Request):
            body = await request.json()
            act = body.get("type")
            LOG.info("popup_action %s", body)
            if act == "close":
                if self.popup_win:
                    hide_popup_window(self.popup_win)
            elif act == "mark":
                mark_action = body.get("markAction", "")
                mark_key = body.get("markKey", "")
                if self.popup_win:
                    hide_popup_window(self.popup_win)
                if self.main_win and mark_action and mark_key:
                    threading.Thread(
                        target=lambda: self.main_win.evaluate_js(
                            f"window.__desktopNotiAction && window.__desktopNotiAction({json.dumps(mark_action)}, {json.dumps(mark_key)})"
                        ),
                        daemon=True,
                    ).start()
            elif act == "open":
                target = body.get("payload") or (self.last_payload or {}).get("payload") or {}
                if self.popup_win:
                    hide_popup_window(self.popup_win)
                def _open():
                    self.show_main()
                    if self.main_win and target:
                        self.main_win.evaluate_js(
                            f"window.__desktopNotiOpen && window.__desktopNotiOpen({json.dumps(target)})"
                        )
                threading.Thread(target=_open, daemon=True).start()
            elif act == "next":
                if self.main_win:
                    threading.Thread(
                        target=lambda: self.main_win.evaluate_js(
                            "window.__desktopNotiNext && window.__desktopNotiNext()"
                        ),
                        daemon=True,
                    ).start()
            return {"ok": True}

        return app

    def show_main(self) -> None:
        if not self.main_win:
            return
        try:
            self.main_win.show()
            self.main_win.restore()
        except Exception:
            pass

    def _display_popup(self, payload: dict) -> None:
        if not self.popup_win:
            return
        is_kanji = payload.get("topic") == "kanji"
        width_dip = 410
        height_dip = 490 if is_kanji else 260
        position = payload.get("position") or "bottom-right"

        def _do():
            try:
                self.popup_win.evaluate_js("window.loadLatestNotification && window.loadLatestNotification()")
                time.sleep(0.18)
                position_popup_no_activate(self.popup_win, width_dip, height_dip, position=position)
            except Exception as exc:
                LOG.exception("_display_popup error: %s", exc)

        threading.Thread(target=_do, daemon=True).start()

    def show_popup(self, payload: dict) -> None:
        self.last_payload = payload
        LOG.info("show_popup topic=%s popup_ready=%s", payload.get("topic"), self.popup_ready)
        if self.popup_ready:
            self._display_popup(payload)

    def start_server(self) -> None:
        api = self.create_fastapi()
        config = uvicorn.Config(
            api, host="127.0.0.1", port=self.port, log_level="warning", access_log=False
        )
        server = uvicorn.Server(config)
        threading.Thread(target=server.run, name="susumu-http", daemon=True).start()

    def start_tray(self) -> None:
        icon_path = WEB_DIR / "favicon-192.png"
        image = Image.open(icon_path) if icon_path.is_file() else Image.new("RGBA", (64, 64), (178, 59, 46, 255))

        def on_open(_icon, _item):
            self.show_main()

        def on_notify_now(_icon, _item):
            if self.main_win:
                self.main_win.evaluate_js("window.__desktopNotiNext && window.__desktopNotiNext()")

        def on_autostart(_icon, _item):
            toggle_autostart()

        def on_quit(_icon, _item):
            self.quitting = True
            self.audio_manager.stop()
            try:
                if self.tray_icon:
                    self.tray_icon.stop()
            except Exception:
                pass
            try:
                if self.popup_win:
                    self.popup_win.destroy()
            except Exception:
                pass
            try:
                if self.main_win:
                    self.main_win.destroy()
            except Exception:
                pass

        menu = pystray.Menu(
            pystray.MenuItem("Mở Susumu", on_open, default=True),
            pystray.MenuItem("Gửi thông báo ngay", on_notify_now),
            pystray.MenuItem(
                "Khởi động cùng Windows",
                on_autostart,
                checked=lambda _item: is_autostart_enabled(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Thoát hẳn", on_quit),
        )
        self.tray_icon = pystray.Icon("Susumu", image, "Susumu — Học tiếng Nhật", menu)
        threading.Thread(target=self.tray_icon.run, name="susumu-tray", daemon=True).start()

    def run(self) -> None:
        self.start_server()
        # Chờ HTTP server sẵn sàng
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.05)

        self.main_win = webview.create_window(
            MAIN_TITLE,
            f"{self.base_url}/",
            width=1200,
            height=820,
            min_size=(420, 620),
            resizable=True,
        )
        self.popup_win = webview.create_window(
            POPUP_TITLE,
            f"{self.base_url}/desktop/popup.html",
            x=-3200,
            y=-3200,
            width=410,
            height=490,
            frameless=True,
            on_top=True,
            hidden=False,
            resizable=False,
        )

        def on_popup_loaded():
            self.popup_ready = True
            apply_popup_no_activate_style(self.popup_win)
            hide_popup_window(self.popup_win)
            if self.last_payload:
                self._display_popup(self.last_payload)

        self.popup_win.events.loaded += on_popup_loaded

        def on_main_closing():
            if self.quitting:
                return True
            try:
                self.main_win.hide()
            except Exception:
                pass
            return False

        self.main_win.events.closing += on_main_closing

        def on_started():
            self.start_tray()
            # Tự động bắt đầu tải gói audio thiếu sau khi mở app
            if not self.test_popup and not self.audio_manager.all_ready():
                self.audio_manager.start()
            if self.test_popup:
                def _run_test():
                    time.sleep(2.0)
                    bridge_ok = self.main_win.evaluate_js(
                        "Boolean(window.DesktopNotify && window.DesktopAudioDownload)"
                    )
                    self.show_popup({
                        "topic": "kanji",
                        "section": "Kanji",
                        "head": "日",
                        "title": "日",
                        "theme": "kem",
                        "kanjiStrokes": True,
                        "audioText": "にち",
                        "card": {"char": "日", "hanviet": "NHẬT"},
                        "payload": {"bookId": "minna-1", "lessonNo": 1},
                        "metaLines": ["Minna 1 · Bài 1"],
                    })
                    time.sleep(1.5)
                    rect = get_popup_rect(self.popup_win)
                    work = get_work_area()
                    info_strokes = self.popup_win.evaluate_js(
                        "({hasSvg: !!document.querySelector('#strokeHost svg'), "
                        "examples: document.querySelectorAll('.ex-row').length, "
                        "bodyLen: (document.getElementById('body')?.innerText || '').length})"
                    )
                    self.show_popup({
                        "topic": "kanji",
                        "section": "Kanji",
                        "head": "日",
                        "title": "日",
                        "theme": "kem",
                        "kanjiStrokes": False,
                        "audioText": "にち",
                        "card": {"char": "日", "hanviet": "NHẬT"},
                        "payload": {"bookId": "minna-1", "lessonNo": 1},
                        "metaLines": ["Minna 1 · Bài 1"],
                    })
                    time.sleep(1.0)
                    info_plain = self.popup_win.evaluate_js(
                        "({hasSvg: !!document.querySelector('#strokeHost svg'), "
                        "examples: document.querySelectorAll('.ex-row').length})"
                    )
                    hwnd = get_popup_hwnd(self.popup_win)
                    vis_before = bool(_user32.IsWindowVisible(hwnd)) if hwnd else None
                    self.popup_win.evaluate_js("document.getElementById('closeBtn').click()")
                    time.sleep(0.5)
                    vis_after = bool(_user32.IsWindowVisible(hwnd)) if hwnd else None
                    print(
                        f"TEST_RESULT bridge_ok={bridge_ok} work={work} rect={rect} "
                        f"strokes={info_strokes} plain={info_plain} "
                        f"vis_before={vis_before} vis_after={vis_after}"
                    )
                    self.quitting = True
                    try:
                        if self.tray_icon:
                            self.tray_icon.stop()
                    except Exception:
                        pass
                    try:
                        self.popup_win.destroy()
                    except Exception:
                        pass
                    try:
                        self.main_win.destroy()
                    except Exception:
                        pass
                threading.Thread(target=_run_test, daemon=True).start()

        webview.start(
            on_started,
            gui="edgechromium",
            private_mode=False,
            storage_path=str(WEBVIEW_STORAGE_DIR),
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-popup", action="store_true")
    args = parser.parse_args()
    app = SusumuDesktopApp(test_popup=args.test_popup)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
