"""Independent, local cosmetic slots; source PNGs are never modified."""
from pathlib import Path
import json
from functools import lru_cache
from PIL import Image,ImageDraw
from khonshu_materials import idle_material
ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'cosmetics'
ITEMS={i['id']:i for i in json.loads((ASSETS/'catalog.json').read_text(encoding='utf8'))}
ALIASES={'amber_frame':'amber','silver_frame':'silver','lunar_sparks':'sparks'}
PAPER={'classic':('#e6cfa4','#49351f','#ac8a57',''), 'night':('#1d233b','#e8d7b6','#aa8b55',''), 'ankh':('#ead4ad','#49351f','#a78349','ankh'), 'horus':('#ead4ad','#49351f','#a78349','horus'), 'ink':('#e5d3b1','#263f77','#6885b7',''), 'ash':('#d7b88c','#54331f','#92502e',''), 'bubble':('#202b47','#f1dfbb','#c5a063','')}
def slots(t):
    if not isinstance(t,dict):return {}
    out={}
    for category,key in (t.get('slots') or {}).items() if isinstance(t.get('slots'),dict) else ():
        if isinstance(key,str) and key in ITEMS and ITEMS[key]['category']==category and (key in t.get('owned',[]) or key=='original' or any(old in t.get('owned',[]) and new==key for old,new in ALIASES.items())):out[category]=key
    legacy=ALIASES.get(t.get('equipped')) if isinstance(t.get('equipped'),str) else None
    if legacy and not isinstance(t.get('slots'),dict):out[ITEMS[legacy]['category']]=legacy
    return out

def paper_style(t):return PAPER.get(slots(t).get('papyrus'),PAPER['classic'])
def background_key(t):
    s=slots(t); bg=s.get('environment','original')
    return (s.get('sky') or s.get('temple') or bg) if bg=='original' else bg
@lru_cache(maxsize=32)
def sprite_for(keys, effects=True):
    im=Image.open(ROOT/'khonshu_locked_main.png').convert('RGBA')
    for k in keys:
        if k and k in ITEMS and ITEMS[k]['category'] in ('cloak','staff','adorn','effect') and (effects or ITEMS[k]['category']!='effect'):
            layer=Image.open(ASSETS/(k+'.png')).convert('RGBA')
            category=ITEMS[k]['category']
            if category in ('cloak','staff'):
                im=idle_material(im,layer,category)
            else:
                im.alpha_composite(layer)
    return im

def character(t,effects=True):
    s=slots(t);return sprite_for(tuple(s.get(c) for c in ('cloak','staff','adorn','effect')),effects).copy()
