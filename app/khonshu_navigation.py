"""Fixed, pixel-aligned dock with consistent optical icon bounds."""
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw
NAV_ITEMS = tuple((label,key,112) for label,key in (("Talk","talk"),("Blessing","bless"),("Duties","reminders"),("Focus","focus"),("Oracle","oracle"),("Bazaar","bazaar"),("More","more"),("Moon Shade","pet")))

def navigation_layout():
    x=(1024-sum(w for _,_,w in NAV_ITEMS)-8*(len(NAV_ITEMS)-1))//2
    result=[]
    for label,action,width in NAV_ITEMS:
        result.append((label,action,(x,694,width,44)));x+=width+8
    return result

@lru_cache(maxsize=64)
def dock_icon(key,gold=(211,185,137)):
    """All icons use the same transparent 22px cell and centered pixel bounds."""
    source=Path(__file__).resolve().parent/'animations'/'icons'/(key+'.png')
    if source.is_file():
        with Image.open(source) as im:return im.convert('RGBA').resize((22,22),Image.Resampling.LANCZOS)
    im=Image.new('RGBA',(24,24));d=ImageDraw.Draw(im);g=(*gold,255);t=(0,0,0,0)
    def poly(*pts):d.polygon(pts,fill=g)
    def rect(x,y,a,b):d.rectangle((x,y,a,b),fill=g)
    if key=='talk':
        d.rounded_rectangle((3,4,20,16),radius=3,fill=g);poly((7,15),(7,20),(13,15))
        for x in (7,11,15):d.rectangle((x,9,x+1,10),fill=t)
    elif key=='bless':
        d.ellipse((2,3,18,19),fill=g);d.ellipse((8,0,21,13),fill=t)
        poly((19,2),(20,6),(23,7),(20,8),(19,12),(18,8),(15,7),(18,6))
    elif key=='reminders':
        d.rounded_rectangle((4,3,19,20),radius=2,fill=g)
        for y in (7,12,17):
            d.line([(7,y),(8,y+1),(10,y-1)],fill=t,width=1);d.line((12,y,16,y),fill=t,width=1)
        d.rectangle((8,2,15,4),fill=g)
    elif key=='focus':
        rect(5,3,18,5);rect(5,18,18,20)
        poly((6,6),(17,6),(15,10),(12,12),(15,14),(17,17),(6,17),(8,14),(11,12),(8,10))
        d.polygon([(8,7),(15,7),(12,10)],fill=t)
        d.line((12,12,12,14),fill=t,width=1)
    elif key=='oracle':
        poly((1,9),(5,5),(11,3),(17,5),(22,9),(17,13),(11,15),(5,13))
        d.ellipse((8,5,14,12),fill=t);d.ellipse((10,7,12,10),fill=g)
        d.line([(11,14),(11,20)],fill=g,width=2);d.line([(16,13),(19,17),(16,19)],fill=g,width=2)
    elif key=='bazaar':
        poly((5,3),(18,3),(22,9),(2,9));rect(4,10,19,20)
        d.rectangle((7,13,11,20),fill=t);d.rectangle((14,13,17,16),fill=t)
        for x in (7,12,17):d.line((x,4,x-1,8),fill=t,width=1)
        d.line((3,10,20,10),fill=t,width=1)
    elif key=='more':
        for x in (3,10,17):d.rounded_rectangle((x,10,x+4,14),radius=1,fill=g)
    elif key=='pet':
        poly((3,12),(4,7),(8,3),(14,3),(18,6),(19,10),(22,14),(17,14),(14,17),(8,17),(4,20),(2,17))
        d.ellipse((10,6,15,11),fill=t);d.point((17,12),fill=t)
        d.line([(5,13),(7,15),(11,15)],fill=t,width=1)
    box=im.getbbox();out=Image.new('RGBA',(22,22))
    if box:
        im=im.crop(box);out.alpha_composite(im,((22-im.width)//2,(22-im.height)//2))
    return out

@lru_cache(maxsize=64)
def dock_surface(pg,key,gold):
    im=dock_icon(key,gold);return pg.image.fromstring(im.tobytes(),im.size,'RGBA')

def draw_dock_icon(pg,surface,key,x,y,gold,bg):
    icon=dock_surface(pg,key,tuple(gold));surface.blit(icon,(x-11,y-11))
