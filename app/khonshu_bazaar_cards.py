"""Thumbnails derived from the approved, already-installed cosmetic assets."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageOps
from khonshu_cosmetics import ROOT, ASSETS, ITEMS, PAPER
DESCRIPTIONS=dict(zip(ITEMS, [
 'Blue stone on the crescent staff','Warm amber staff reflections','Silver moonlit staff metal','Dark obsidian crescent',
 'Deep lapis-blue cloak','Crimson cloth and gold trim','Green cloth and gold trim','Dark velvet cloak','Pale silver linen cloak',
 'Ivory feather at the shoulder','Gold and lapis cloak clasp',
 'Warm amber temple accents','Cool silver temple accents','Violet brazier flames','Blue column accents','Lotus courtyard decoration',
 'Thoth’s moonlit reading garden','Solar temple and sacred barque','Royal falcon temple hall','Black jackal shrine','Balance chamber with Medjed','The original moonlit temple',
 'New moon sky treatment','Waxing crescent sky','Quarter moon sky','Full moon illumination','Copper eclipse sky',
 'Bright staff-side sparks','Small stardust particles','Soft moonlit cloak glow','Thoth-inspired magical effect','Golden judgment particles','Subtle crescent edge light','Tiny lunar glints','Starry Thebes sky',
 'Warm cream task parchment','Dark navy task parchment','Gold ankh parchment seal','Wedjat eye parchment seal','Blue ink on cream paper','Charred parchment edges','Blue and gold speech panel']))

def fit(im,size):
    im=im.copy();im.thumbnail(size,Image.Resampling.LANCZOS);return im

@lru_cache(maxsize=64)
def thumbnail(key):
    item=ITEMS[key];cat=item['category'];canvas=Image.new('RGBA',(106,82),(20,21,35,255));d=ImageDraw.Draw(canvas)
    if cat in ('environment','temple','sky'):
        src=Image.open(ASSETS/(key+'.png')).convert('RGBA');canvas.alpha_composite(ImageOps.fit(src,(106,82),method=Image.Resampling.LANCZOS))
    elif cat=='papyrus':
        bg,fg,edge,mark=PAPER[key];d.rounded_rectangle((5,9,100,73),radius=5,fill=bg,outline=edge,width=2)
        d.line((9,14,96,14),fill=edge);d.line((9,68,96,68),fill=edge)
        if key=='ash':
            for x in range(8,100,9):d.line((x,10,x+3,14),fill='#5d3a26',width=2)
        if mark:
            seal=fit(Image.open(ASSETS/(mark+'_seal.png')).convert('RGBA'),(28,32));canvas.alpha_composite(seal,(72,24))
        for y,w in ((25,44),(36,38),(47,47),(58,32)):
            d.line((13,y,13+w,y),fill=fg,width=2)
        if key=='bubble':d.polygon([(21,72),(21,79),(32,72)],fill=bg);d.line([(21,72),(21,79),(32,72)],fill=edge)
    else:
        src=Image.open(ROOT/'khonshu_locked_main.png').convert('RGBA');over=Image.open(ASSETS/(key+'.png')).convert('RGBA');src.alpha_composite(over)
        if cat=='staff':src=src.crop((200,0,325,140))
        elif cat=='adorn':
            b=over.getbbox();src=src.crop((max(0,b[0]-35),max(0,b[1]-28),min(src.width,b[2]+35),min(src.height,b[3]+28)))
        elif cat=='cloak':src=src.crop(src.getbbox())
        else:src=src.crop(src.getbbox())
        src=fit(src,(102,78));canvas.alpha_composite(src,((106-src.width)//2,(82-src.height)//2))
    return canvas

@lru_cache(maxsize=64)
def thumbnail_surface(pg,key):
    im=thumbnail(key);return pg.image.fromstring(im.tobytes(),im.size,'RGBA')

def draw_thumbnail(pg,screen,key,x,y):
    # Legacy mock drawing backends lack image support.
    if hasattr(pg,'image'):screen.blit(thumbnail_surface(pg,key),(x,y))
