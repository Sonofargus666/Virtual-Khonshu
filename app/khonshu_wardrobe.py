"""Render-only cloak palette layers for locked animation frames.
Masks are explicit per source frame; missing masks fall back unchanged.
No source GIF or cosmetic PNG is modified.
"""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageOps, ImageChops
from khonshu_cosmetics import slots, ASSETS, ROOT
from khonshu_materials import protection_mask, replace_material, idle_material

MASKS = ROOT / 'animations' / 'wardrobe_masks'
CLOAKS = ('crimsoncloak','greencloak','lapiscloak','obsidiancloak','silvercloak')

def cloak_key(treasury):
    key=slots(treasury).get('cloak')
    return key if key in CLOAKS else None

@lru_cache(maxsize=5)
def palette(key):
    """Sample actual equipped idle cloak, preserving its original target shade."""
    base=Image.open(ROOT/'khonshu_locked_main.png').convert('RGBA')
    overlay=Image.open(ASSETS/(key+'.png')).convert('RGBA')
    overlay=idle_material(base,overlay,'cloak')
    greys=ImageOps.grayscale(base)
    buckets={}
    for gray,old,new in zip(greys.getdata(),base.getdata(),overlay.getdata()):
        if old[3]>=220 and new[3]>=220 and old[:3]!=new[:3]:
            buckets.setdefault(gray,[]).append(new[:3])
    anchors=sorted(buckets)
    colors={g:tuple(round(sum(p[c] for p in buckets[g])/len(buckets[g])) for c in range(3)) for g in anchors}
    # Interpolate small gaps, extrapolate gently for lighter animation artwork.
    tables=[[] for _ in range(3)]
    for g in range(256):
        lo=max((v for v in anchors if v<=g),default=anchors[0]);hi=min((v for v in anchors if v>=g),default=anchors[-1])
        for c in range(3):
            v=colors[lo][c] if lo==hi else round(colors[lo][c]+(colors[hi][c]-colors[lo][c])*(g-lo)/(hi-lo))
            if g<anchors[0]:v=round(v*g/max(1,anchors[0]))
            if g>anchors[-1]:v=min(255,v+round((g-anchors[-1])*.45))
            tables[c].append(v)
    return tuple(tables)

@lru_cache(maxsize=128)
def frame_mask(name,index):
    path=MASKS / f'{name}_{index:02d}.png'
    if not path.is_file():return None
    with Image.open(path) as im:return im.convert('L')

def compose_cloak(frame,name,index,treasury=None):
    key=cloak_key(treasury)
    if not key:return frame
    mask=frame_mask(name,index)
    if mask is None or mask.size!=frame.size:return frame
    source=frame.convert('RGBA')
    gray=ImageOps.grayscale(source)
    rgb=Image.merge('RGB',tuple(gray.point(table) for table in palette(key)))
    # Masks already contain the source-specific cloth selection; reapply the
    # protection and alpha guard at render time, without reclassifying colors.
    mask=ImageChops.multiply(mask,ImageOps.invert(protection_mask(source.size,name,index)))
    mask=ImageChops.multiply(mask,source.getchannel('A').point(lambda a:255 if a>=128 else 0))
    return replace_material(source,rgb,mask)
