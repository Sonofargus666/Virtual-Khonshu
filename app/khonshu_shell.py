"""Windows taskbar integration; no shell commands or special permissions."""
import os
from pathlib import Path

APP_ID = 'VirtualKhonshu.ThebesProtocol'


def set_app_identity():
    if os.name != 'nt':
        return False
    try:
        import ctypes
        from ctypes import wintypes
        func = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        func.argtypes = [wintypes.LPCWSTR]
        func.restype = ctypes.c_long
        return func(APP_ID) == 0
    except (OSError, AttributeError):
        return False


def main_is_restored(hwnd):
    if os.name != 'nt':
        return False
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    for name in ('IsWindowVisible', 'IsIconic'):
        f = getattr(user32, name)
        f.argtypes = [wintypes.HWND]
        f.restype = wintypes.BOOL
    return bool(user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd))


# Loaded HICONs remain valid for the lifetime of the application window.
_icons = []


def set_native_icon(hwnd, path):
    if os.name != 'nt':
        return False
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.LoadImageW.restype = wintypes.HANDLE
        u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.SendMessageW.restype = ctypes.c_ssize_t
        ok = False
        for kind, width in ((0, 16), (1, 48)):
            icon = u.LoadImageW(None, str(Path(path).resolve()), 1, width, width, 0x0010)
            if icon:
                _icons.append(icon)
                u.SendMessageW(hwnd, 0x0080, kind, icon)  # WM_SETICON
                ok = True
        return ok
    except (OSError, AttributeError):
        return False


def set_tk_icon(root, base_dir):
    try:
        import tkinter as tk
        image = tk.PhotoImage(master=root, file=str(Path(base_dir) / 'khonshu_icon.png'))
        root.iconphoto(True, image)
        root._khonshu_icon = image
    except Exception:
        pass


def main_is_minimized(hwnd):
    if os.name != 'nt':
        return False
    import ctypes
    from ctypes import wintypes
    func = ctypes.windll.user32.IsIconic
    func.argtypes = [wintypes.HWND]
    func.restype = wintypes.BOOL
    return bool(func(hwnd))
