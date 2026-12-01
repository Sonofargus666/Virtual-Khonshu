"""Geometry-preserving materials shared by idle and animation rendering.
Coordinates are normalized to the original canvas (180 x 180). The source
alpha and all pixels outside the selected material are immutable.
"""
from PIL import Image, ImageDraw, ImageChops, ImageOps

# Conservative face/throat zones, in original (unmirrored) frame coordinates.
# Different approved clips have different camera positions; do not reuse the
# idle anchor on a desk or on the standing transition frames.
_FACE = {
    'Idle': [(88,28,134,68)],
    'burn': [(80,28,121,69)],
    'oracle': [(70,23,108,63)],
    'blessing': [(76,23,114,65),(76,23,114,65),(76,23,114,65),(76,23,114,65),(76,23,114,65),(76,23,114,65),(76,23,114,65),(76,23,114,65)],
    'Staff_Strike': [(91,24,139,67)]*8,
    'Writing': [(86,57,117,97),(86,61,117,101),(86,65,117,105),(86,69,117,109),(86,60,117,100),(86,55,117,95)],
    'Reading': [(77,54,110,98)],
    'Thinking': [(82,52,115,96)],
    'Sealing': [(82,55,115,96)],
    'Unrolling': [(82,50,116,95)],
    'Frustration': [(80,54,115,96),(77,36,113,83),(69,33,110,81),(79,55,115,100),(75,72,116,112),(82,50,119,96)],
    'Resting': [(76,52,113,98),(76,50,113,98),(62,48,109,88),(62,48,109,88),(76,52,113,98),(76,52,113,98)],
    'Lean_Back': [(43,42,105,87)],
    'Coffee_Spawn': [(78,54,114,98)],
    'Scarab_Companion': [(78,54,114,98)],
    'Finish': [(82,57,115,98),(82,57,115,98),(82,47,115,89),(79,32,120,76),(79,32,120,76),(79,32,120,76),(79,32,120,76),(79,32,120,76)],
}

def face_box(name,index=0):
    boxes=_FACE.get('Writing' if name=='Desk_Scan' else name)
    if not boxes: return None
    return boxes[min(index,len(boxes)-1)]

def protection_mask(size,name,index=0):
    m=Image.new('L',size)
    box=face_box(name,index)
    if box:
        w,h=size;x0,y0,x1,y1=box
        ImageDraw.Draw(m).rectangle((round(x0*w/180),round(y0*h/180),round(x1*w/180),round(y1*h/180)),fill=255)
    return m

def cloth_pixel(r,g,b,a):
    # Avoid neutral blacks, ivory, gold, parchment, and warm skin shadows.
    return a>=128 and 12<=r<=165 and r-g>=5 and b-g>=4 and r-b<=26

def warm_cloth_pixel(r,g,b,a):
    # Break art is illuminated with a warm lamp; violet cloth has shifted
    # toward muted red-brown. Keep saturated amber/gold and ivory out.
    return cloth_pixel(r,g,b,a) or (a>=128 and 12<=r<=182 and r-g>=5 and r-g<=.80*g+5 and g-b<=.24*g+4 and r-b<=90)

def cloth_mask(im,name=None):
    mask=Image.new('L',im.size)
    predicate=warm_cloth_pixel if name in ('Coffee_Spawn','Scarab_Companion') else cloth_pixel
    mask.putdata([255 if predicate(*p) else 0 for p in im.getdata()])
    return mask

def guard_cloth(mask,source,name,index=0):
    return ImageChops.multiply(ImageChops.multiply(mask,cloth_mask(source,name)),ImageOps.invert(protection_mask(source.size,name,index)))

def replace_material(source,replacement,mask):
    """Never add/remove alpha, and never alter pixels outside the mask."""
    result=Image.composite(replacement.convert('RGB'),source.convert('RGB'),mask).convert('RGBA')
    result.putalpha(source.getchannel('A'))
    return result

def idle_material(source,layer,category):
    # Keep the approved color swatch, but treat the layer's alpha as coverage
    # rather than as a second silhouette. Protect face and throat for cloaks.
    mask=layer.getchannel('A')
    mask=ImageChops.multiply(mask,source.getchannel('A').point(lambda a:255 if a>=128 else 0))
    if category=='cloak':mask=guard_cloth(mask,source,'Idle')
    return replace_material(source,layer,mask)
