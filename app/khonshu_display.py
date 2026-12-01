"""Aspect-preserving display viewport; all game coordinates stay logical."""
LOGICAL = (1024, 760)
_viewport = (0, 0, *LOGICAL)
_window = LOGICAL

def viewport(size, logical=LOGICAL):
    w,h = (max(1,int(v)) for v in size)
    lw,lh = logical
    if w*lh <= h*lw:
        vw,vh=w,max(1,w*lh//lw)
    else:
        vw,vh=max(1,h*lw//lh),h
    return ((w-vw)//2,(h-vh)//2,vw,vh)

def map_point(pos, area, logical=LOGICAL, *, clamp=False):
    x,y,w,h=area
    px,py=pos
    lx=(px-x)*logical[0]//w
    ly=(py-y)*logical[1]//h
    if clamp:
        return (max(0,min(logical[0]-1,lx)),max(0,min(logical[1]-1,ly)))
    return int(lx),int(ly)

def configure(pg, display):
    global _viewport,_window
    size=display.get_size()
    try:
        window=pg.display.get_window_size()
        if not isinstance(window,(tuple,list)) or len(window)!=2 or min(window)<=0:window=size
    except (AttributeError,TypeError,ValueError):window=size
    _viewport=viewport(window);_window=window
    return viewport(size)

def logical_mouse(pg):
    return map_point(pg.mouse.get_pos(),_viewport)

def logical_event(pg,event):
    if hasattr(event,'pos'):
        values=dict(event.dict);values['pos']=map_point(event.pos,_viewport)
        if 'rel' in values:
            rx,ry=values['rel'];values['rel']=(round(rx*LOGICAL[0]/_viewport[2]),round(ry*LOGICAL[1]/_viewport[3]))
        return pg.event.Event(event.type,values)
    return event

def present(pg, canvas, display):
    x,y,w,h=configure(pg,display)
    display.fill((8,9,17))
    image=canvas if canvas.get_size()==(w,h) else pg.transform.scale(canvas,(w,h))
    display.blit(image,(x,y))
    pg.display.flip()

def initial_size(desktop):
    w,h=desktop
    return viewport((min(LOGICAL[0],max(320,w-48)),min(LOGICAL[1],max(240,h-96))))[2:]
