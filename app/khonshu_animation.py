"""Playback of the approved ritual GIFs; never regenerate or alter their source files."""
from pathlib import Path
from functools import lru_cache
from bisect import bisect_right
from PIL import Image

ROOT = Path(__file__).resolve().parent / 'animations'
FILES = {'burn': 'papyrus_burn.gif', 'oracle': 'oracle.gif', 'blessing': 'blessing.gif'}
# Longer hold at the anticipation and impact frames, without changing the artwork.
TIMINGS = {'burn': (220,220,300,300,300,300,220,220),
           'oracle': (220,220,220,220,220,220,220,600),
           'blessing': (180,180,180,180,180,180,180,420)}

@lru_cache(maxsize=3)
def frames(kind):
    with Image.open(ROOT / FILES[kind]) as im:
        result=[]
        for i in range(im.n_frames):
            im.seek(i)
            result.append(im.convert('RGBA'))
    if len(result)!=len(TIMINGS[kind]):
        raise ValueError('Unexpected approved animation frame count')
    return tuple(result)

def boundaries(kind):
    total=0; ends=[]
    for ms in TIMINGS[kind]:
        total+=ms;ends.append(total)
    return tuple(ends)

def duration(kind):
    return boundaries(kind)[-1]

def index_at(kind, elapsed_ms):
    return min(len(TIMINGS[kind])-1, bisect_right(boundaries(kind), max(0,elapsed_ms)))


def ritual_layout(kind):
    """Scale a constant canvas to the idle actor's 339 px height, with fixed baseline.
    Keep the tree, hand, staff and particles inside the full frame; never crop per frame.
    Returns size and offset relative to the 312x360 idle canvas.
    """
    first = frames(kind)[0].getbbox()
    x0,y0,x1,y1 = first
    scale = 339 / (y1-y0)
    size = tuple(round(v*scale) for v in frames(kind)[0].size)
    offset = (round(156-(x0+x1)*scale/2), round(349-y1*scale))
    return size, offset


def active_ritual(effect, now_ms):
    if not effect or effect[0] not in ('oracle','blessing'):
        return None
    kind,start=effect
    elapsed=now_ms-start
    return (kind,index_at(kind,elapsed)) if 0<=elapsed<duration(kind) else None
