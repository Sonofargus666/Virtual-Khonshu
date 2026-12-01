"""Local, read-only idle detection and bounded desktop wandering."""
import ctypes
import sys
import random
import math
from khonshu_menace import afk_line, DEFAULT_TEMPER
from ctypes import wintypes

AFK_TITLE = 'MOON SHADE AFK'
LINES = (
    'Damn. Even the moon has moved on.',
    'Very well. I shall patrol this realm.',
    'Damn it, mortal. This realm is boring.',
    'What a bloody quiet kingdom.',
    'The mighty moon god, reduced to pacing.',
    'Hmph. I have counted every pixel here.',
    'Damn these endless corridors.',
    'Mortal, even the scarab has better jokes.',
    'Damn this silence. I demand a dramatic soundtrack.',
    'The taskbar has committed treason.',
    'I shall put the entire desktop on trial.',
    'Behold. A god, defeated by a loading icon.',
    'The scarab demands a seat on the divine council.',
    'I have declared war on the recycle bin.',
    'Hmph. The wallpaper refuses to acknowledge my divinity.',
    'Someone inform Ra. This kingdom has no entertainment.',
    'By the moon, even the cursor has abandoned its post.',
    'I could conquer Thebes before the next notification.',
    'Damn it. I have run out of corners to haunt.',
    'The audacity of this idle little kingdom.',
    'The council has voted. More drama is required.',
)
RETURN_LINE = 'At last, mortal. You finally made it back.'


class IdleSource:
    def __init__(self):
        self.read = None
        self.work_area = None
        if sys.platform != 'win32': return
        try:
            class LastInput(ctypes.Structure):
                _fields_ = [('cbSize', wintypes.UINT), ('dwTime', wintypes.DWORD)]
            u = ctypes.WinDLL('user32', use_last_error=True)
            k = ctypes.WinDLL('kernel32', use_last_error=True)
            u.GetLastInputInfo.argtypes = [ctypes.POINTER(LastInput)]
            u.GetLastInputInfo.restype = wintypes.BOOL
            k.GetTickCount.restype = wintypes.DWORD
            def read():
                info = LastInput(ctypes.sizeof(LastInput), 0)
                if not u.GetLastInputInfo(ctypes.byref(info)): return 0.0
                return ((k.GetTickCount() - info.dwTime) & 0xffffffff) / 1000
            u.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
            u.SystemParametersInfoW.restype = wintypes.BOOL
            def area():
                rect = wintypes.RECT()
                if u.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):
                    return rect.left, rect.top, rect.right, rect.bottom
            self.read, self.work_area = read, area
        except (OSError, AttributeError): pass

    def idle_seconds(self):
        try: return self.read() if self.read else 0.0
        except OSError: return 0.0

    def bounds(self, sw, sh):
        try: return (self.work_area() if self.work_area else None) or (0,0,sw,sh)
        except OSError: return (0,0,sw,sh)

class Patrol:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.active = False
        self.target = None
        self.next_walk = 0
        self.next_line = 0
        self.last = None
        self.x = None
        self.y = None
        self.home = None
        self.regions = []
        self.last_line = None
        self.last_night = None
        self.last_return_line = None
        self.resting_after_return = False
        self.just_returned = False

    def reset(self, keep_rest=False):
        self.active = False
        self.just_returned = False
        if not keep_rest: self.resting_after_return = False
        self.target = self.last = self.x = self.y = None
        self.home = None
        self.regions.clear()

    def stop_for_input(self, bounds=None, width=0, height=0):
        home = self.home if self.active else None
        self.reset(keep_rest=True)
        if home is not None:
            self.resting_after_return = True
            self.just_returned = True
            if bounds is not None:
                left, top, right, bottom = bounds
                lo, low_y = max(0, left), max(0, top)
                home = (max(lo, min(max(lo, right-width), home[0])),
                        max(low_y, min(max(low_y, bottom-height), home[1])))
        return home

    def step(self, now, idle, allowed, x, y, bounds, width, height, threshold=120, quiet=False, temper=DEFAULT_TEMPER, local=None):
        self.just_returned = False
        if idle < threshold:
            return self.stop_for_input(bounds, width, height), None, None
        if not allowed:
            self.reset(keep_rest=True)
            return None, None, None
        if not self.active:
            self.resting_after_return = False
            self.active = True
            self.home = (round(x), round(y))
            self.x = float(x)
            self.y = float(y)
            self.last = now
            self.next_walk = now
            self.next_line = now + self.rng.uniform(20,40)
        dt = max(0, min(.15, now - self.last))
        self.last = now
        left, top, right, bottom = bounds
        lo, hi = max(0,left), max(max(0,left),right-width)
        low_y, high_y = max(0,top), max(max(0,top),bottom-height)
        self.x = max(lo,min(hi,self.x))
        self.y = max(low_y,min(high_y,self.y))
        if self.target is None and now >= self.next_walk and (hi-lo > 1 or high_y-low_y > 1):
            # Visit every quadrant plus the central area in shuffled order.
            # Destinations are sampled across the usable desktop, not the bottom edge.
            if not self.regions:
                self.regions = [(0,0), (1,0), (0,1), (1,1), (2,2)]
                self.rng.shuffle(self.regions)
            rx, ry = self.regions.pop()
            def fraction(region):
                return self.rng.uniform(*((0.,.35),(.65,1.),(.35,.65))[region])
            self.target = (lo+(hi-lo)*fraction(rx), low_y+(high_y-low_y)*fraction(ry))
        direction = None
        if self.target is not None:
            tx, ty = self.target
            tx, ty = max(lo,min(hi,tx)), max(low_y,min(high_y,ty))
            self.target = (tx,ty)
            dx, dy = tx-self.x, ty-self.y
            distance = math.hypot(dx,dy)
            if distance <= 52*dt or distance < 1e-9:
                self.x, self.y = tx, ty
                self.target = None
                self.next_walk = now+self.rng.uniform(5,12)
            else:
                # Keep sprite facing horizontal travel; vertical travel never flips text.
                if abs(dx) > 1e-6:
                    direction = 'right' if dx>0 else 'left'
                step = min(distance,52*dt)
                self.x += dx/distance*step
                self.y += dy/distance*step
        line = None
        if now >= self.next_line and not quiet:
            line, self.last_night = afk_line(LINES, temper, self.last_line, self.last_night, self.rng, local)
            self.last_line = line
            self.next_line = now+self.rng.uniform(75,150)
        return (round(self.x), round(self.y)), direction, line
