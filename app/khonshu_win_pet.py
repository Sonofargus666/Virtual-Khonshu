"""Windows desktop-pet presentation without foreground activation.
The Tk wrapper HWND is the top-level native window, not the canvas HWND.
No polling, focus forcing, simulated Alt-Tab, or global input hooks.
"""
from __future__ import annotations
import ctypes
from ctypes import wintypes

GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x80
WS_EX_APPWINDOW = 0x40000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
SW_HIDE = 0


def passive_style(style):
    return (style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW


class PassivePetWindow:
    def __init__(self, root):
        self.root = root
        self.visible = False
        self.initialized = False
        self.u = ctypes.WinDLL('user32', use_last_error=True)
        self.u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.u.GetAncestor.restype = wintypes.HWND
        self.u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.u.SetWindowPos.restype = wintypes.BOOL
        self.u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        self.u.ShowWindow.restype = wintypes.BOOL
        self.get_style = getattr(self.u, 'GetWindowLongPtrW', self.u.GetWindowLongW)
        self.set_style = getattr(self.u, 'SetWindowLongPtrW', self.u.SetWindowLongW)
        self.get_style.argtypes = [wintypes.HWND, ctypes.c_int]
        self.get_style.restype = ctypes.c_ssize_t
        self.set_style.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        self.set_style.restype = ctypes.c_ssize_t

    def hwnd(self):
        self.root.update_idletasks()
        child = self.root.winfo_id()
        return self.u.GetAncestor(child, 2) or child

    def configure(self, topmost, show=False):
        hwnd = self.hwnd()
        style = self.get_style(hwnd, GWL_EXSTYLE)
        desired = passive_style(style)
        if style != desired:
            ctypes.set_last_error(0)
            previous = self.set_style(hwnd, GWL_EXSTYLE, desired)
            if not previous and ctypes.get_last_error():
                raise ctypes.WinError(ctypes.get_last_error())
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED
        if show:
            flags |= SWP_SHOWWINDOW
        if not self.u.SetWindowPos(hwnd, wintypes.HWND(-1 if topmost else -2), 0, 0, 0, 0, flags):
            raise ctypes.WinError(ctypes.get_last_error())

    def show(self, topmost):
        if self.visible:
            return
        if not self.initialized:
            # Apply the style before Tk's first mapping and again afterwards,
            # since Tk may construct/reconfigure its native wrapper on mapping.
            self.configure(topmost)
            self.root.deiconify()
            self.initialized = True
        self.configure(topmost, show=True)
        self.visible = True

    def hide(self):
        if self.visible:
            self.u.ShowWindow(self.hwnd(), SW_HIDE)
            self.visible = False

    def set_layer(self, topmost):
        self.configure(topmost, show=self.visible)
