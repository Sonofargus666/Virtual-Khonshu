"""Native Windows clipboard support for Pygame text input (no pip extras).

The UI deliberately treats Ctrl+V as text input, not a letter V. Any clipboard
failure is nonfatal; feedback is returned to the caller.
"""
from __future__ import annotations

import ctypes
import os
import re
import time

MAX_INPUT_CHARS = 600
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def normalize_paste(value: str, limit: int = MAX_INPUT_CHARS) -> str:
    if not isinstance(value, str):
        return ''
    # Multi-line browser prompts become a single readable chat message.
    cleaned = re.sub(r'[\r\n\t]+', ' ', value)
    cleaned = ''.join(ch for ch in cleaned if ch.isprintable())
    return cleaned[:max(0, int(limit))]


def _win_apis():
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_int
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = ctypes.c_int
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = ctypes.c_int
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_int
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.restype = ctypes.c_void_p
    return user32, kernel32


def _open_clipboard(user32) -> bool:
    for _ in range(6):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.025)
    return False


def get_clipboard_text() -> str:
    if os.name == 'nt':
        user32, kernel32 = _win_apis()
        if not _open_clipboard(user32):
            return ''
        try:
            handle = user32.GetClipboardData(CF_UNICODETEXT)
            if not handle:
                return ''
            pointer = kernel32.GlobalLock(handle)
            if not pointer:
                return ''
            try:
                return ctypes.wstring_at(pointer)
            finally:
                kernel32.GlobalUnlock(handle)
        finally:
            user32.CloseClipboard()
    # Development/test fallback; no graphical backend is required in production.
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        try:
            return root.clipboard_get()
        finally:
            root.destroy()
    except Exception:
        return ''


def set_clipboard_text(value: str) -> bool:
    value = str(value)
    if os.name == 'nt':
        user32, kernel32 = _win_apis()
        buffer = ctypes.create_unicode_buffer(value + '\0')
        size = ctypes.sizeof(buffer)
        hmem = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not hmem:
            return False
        pointer = kernel32.GlobalLock(hmem)
        if not pointer:
            kernel32.GlobalFree(hmem)
            return False
        ctypes.memmove(pointer, ctypes.addressof(buffer), size)
        kernel32.GlobalUnlock(hmem)
        if not _open_clipboard(user32):
            kernel32.GlobalFree(hmem)
            return False
        transferred = False
        try:
            if user32.EmptyClipboard() and user32.SetClipboardData(CF_UNICODETEXT, hmem):
                transferred = True
        finally:
            user32.CloseClipboard()
            if not transferred:
                kernel32.GlobalFree(hmem)
        return transferred
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        try:
            root.clipboard_clear()
            root.clipboard_append(value)
            root.update()
            return True
        finally:
            root.destroy()
    except Exception:
        return False
