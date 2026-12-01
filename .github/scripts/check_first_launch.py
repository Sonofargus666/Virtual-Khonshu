"""Exercise a new player's first launch of the standalone Windows executable."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def close_when_visible(process, title):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Application exited with {process.returncode} before opening {title!r}")
        window = user32.FindWindowW(None, title)
        if window and user32.IsWindowVisible(window):
            print(f"Opened {title}", flush=True)
            if not user32.PostMessageW(window, 0x0010, 0, 0):  # WM_CLOSE, as from the title bar
                raise ctypes.WinError(ctypes.get_last_error())
            return
        time.sleep(0.2)
    raise TimeoutError(f"Window did not appear: {title}")


def check_first_launch(executable):
    with tempfile.TemporaryDirectory() as temp:
        profile = Path(temp) / "VirtualKhonshu"
        process = subprocess.Popen([executable], cwd=temp, env={**os.environ, "LOCALAPPDATA": temp})
        try:
            close_when_visible(process, "Argus | Awakening of the Moon")
            close_when_visible(process, "Virtual Khonshu 2.28.30 - Thebes Protocol")
            if process.wait(timeout=45) != 0:
                raise RuntimeError(f"Application exited with {process.returncode}")
        finally:
            if process.poll() is None:
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], check=False)
                process.wait(timeout=15)
        preferences = json.loads((profile / "local_ai" / "preferences.json").read_text(encoding="utf-8"))
        save = json.loads((profile / "khonshu_state.json").read_text(encoding="utf-8"))
        if preferences.get("mode") != "offline" or save.get("app_version") != "2.28.30":
            raise RuntimeError("The offline choice or game version was not saved")
        if save["treasury"]["balance"] != 100 or save["treasury"]["owned"]:
            raise RuntimeError("Unexpected starter balance or cosmetics")
        print("Closed normally; the new offline profile has 100 Moon Shards and no purchased cosmetics.")


if __name__ == "__main__":
    check_first_launch(Path(sys.argv[1]).resolve(strict=True))
