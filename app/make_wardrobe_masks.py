"""Developer-only conservative mask draft; preserve furniture, props and effects."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
from khonshu_lunar_focus import FILES
from khonshu_animation import FILES as RITUALS,ROOT as RITUAL_ROOT
from khonshu_wardrobe import MASKS
from khonshu_materials import guard_cloth

# Coordinates describe actor-only areas on a fixed 180x180 reference grid.
# Restrict the fabric hue within these areas. The banner and paper are excluded.
DESK=[(0,0),(137,0),(137,116),(39,118),(32,124),(30,167),(0,173)]
BREAK=[(40,20),(156,20),(172,103),(157,111),(143,108),(139,102),(50,102),(40,109)]
BREAK_TAIL=[(160,109),(174,109),(174,165),(165,165),(165,142),(159,130)]
STANDING=[(0,0),(125,0),(129,178),(0,178)]
BLESS=[(0,0),(145,0),(145,177),(0,177)]
LEAN=[(24,0),(145,0),(153,119),(27,119)]

def area_for(name,index):
    if name in ('Coffee_Spawn','Scarab_Companion'):return [BREAK,BREAK_TAIL]
    if name=='Finish':return [DESK] if index<5 else [[(0,0),(133,0),(133,180),(0,180)]]
    if name=='Lean_Back':return [LEAN]
    if name=='Resting':return [[(25,0),(132,0),(132,118),(25,118)]]
    if name in ('burn','oracle'):return [STANDING]
    if name=='blessing':return [BLESS]
    if name=='Staff_Strike':return [[(0,0),(151,0),(151,180),(0,180)]]
    return [DESK]

def mask_for(im,name,index):
    w,h=im.size;region=Image.new('L',(w,h));d=ImageDraw.Draw(region)
    for polygon in area_for(name,index):d.polygon([(round(x*w/180),round(y*h/180)) for x,y in polygon],fill=255)
    return guard_cloth(region,im,name,index)

if __name__=='__main__':
    MASKS.mkdir(parents=True,exist_ok=True)
    paths={**FILES,**{n:RITUAL_ROOT/f for n,f in RITUALS.items()}}
    for name,path in paths.items():
        with Image.open(path) as src:
            for i in range(src.n_frames):
                src.seek(i);mask_for(src.convert('RGBA'),name,i).save(MASKS/f'{name}_{i:02d}.png',optimize=True)
    print('Created',len(list(MASKS.glob('*.png'))),'per-frame draft masks')
