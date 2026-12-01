"""Best-effort cleanup of orphan windows belonging to old Virtual Khonshu pets.

On Windows, the old Tk subprocess can survive if its parent was force-killed.
We target only an exact Tk window title used by this project, never arbitrary Python apps.
"""
import os


def close_legacy_pet_windows():
    if os.name != 'nt':
        return 0
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    WM_CLOSE = 0x0010
    count = 0
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL

    @callback_type
    def visit(hwnd, _):
        nonlocal count
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0 or length > 180:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        if title.value in (
            'Khonshu Desktop Pet',
            'Khonshu Gothic Moon Court Pet',
            'Khonshu Thebes Protocol Pet',
            'Khonshu 2.13 Thebes Protocol Pet',
            'Khonshu 2.14 Gothic Moon Court Pet',
            'Khonshu 2.15 Gothic Moon Court Pet',
            'Khonshu 2.16 Gothic Moon Court Pet',
            'Khonshu Moon Shade 2.19',
            'Khonshu Moon Shade 2.20',
            'Khonshu Moon Shade 2.21',
            'Khonshu Moon Shade 2.22',
            'Khonshu Moon Shade 2.23',
            'Khonshu Moon Shade 2.24',
            'Khonshu Moon Shade 2.25',
            'Khonshu Moon Shade 2.25.1',
            'Khonshu Moon Shade 2.26',
        ):
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            count += 1
        return True

    user32.EnumWindows(visit, 0)
    return count


if __name__ == '__main__':
    try:
        closed = close_legacy_pet_windows()
        if closed:
            print(f'Closed {closed} older Khonshu pet window(s).')
    except Exception as exc:
        print('Old pet cleanup skipped:', exc)
