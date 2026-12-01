"""Shared, compact Moon Shards wallet: pixel crystal + readable counter."""
from PIL import Image, ImageDraw
from functools import lru_cache
from khonshu_pixel_scale import fit_pixel_width

from pathlib import Path

@lru_cache(maxsize=8)
def shard_icon(size=32):
    im=Image.open(Path(__file__).with_name('moon_shard_currency.png')).convert('RGBA')
    return im.resize((size,size),Image.Resampling.LANCZOS)

@lru_cache(maxsize=16)
def shard_surface(pg,size=18):
    im=shard_icon(size)
    return pg.image.fromstring(im.tobytes(),im.size,'RGBA')

def draw_shard_amount(pg, screen, text_surface, x, y, size=18, gap=5, center=False):
    width=size+gap+text_surface.get_width()
    if center: x-=width//2
    # Align the icon and value to the same vertical center.
    screen.blit(shard_surface(pg,size),(x,y-size//2))
    screen.blit(text_surface,(x+size+gap,y-text_surface.get_height()//2))

def format_balance(value):
    return f'{max(0,value):,}' if type(value) is int else '0'

def draw_wallet_pygame(pg, screen, rect, value, label_font, value_font):
    x,y,w,h=rect
    # Compact, matte indicator: no plaque, gold border or glow.
    icon_size=19
    screen.blit(shard_surface(pg,icon_size),(x+3,y+(h-icon_size)//2))
    amount=value_font.render(format_balance(value),True,(202,192,179))
    available=w-icon_size-12
    amount=fit_pixel_width(pg,amount,available)
    screen.blit(amount,(x+icon_size+8,y+(h-amount.get_height())//2))

def wallet_tk(parent,value):
    import tkinter as tk
    from PIL import ImageTk
    canvas=tk.Canvas(parent,width=220,height=52,bg='#121523',highlightthickness=0)
    canvas.create_rectangle(2,2,218,50,fill='#191a2c',outline='#a18455')
    canvas.create_line(6,6,24,6,fill='#e1c18a')
    canvas.icon=ImageTk.PhotoImage(shard_icon(36),master=canvas)
    canvas.create_image(23,26,image=canvas.icon)
    canvas.create_text(45,13,text='MOON SHARDS',anchor='w',fill='#c3aa80',font=('Segoe UI',8,'bold'))
    number=canvas.create_text(45,33,anchor='w',fill='#f1e1c1',font=('Segoe UI',15,'bold'))
    def set_balance(v):
        text=format_balance(v);canvas.itemconfigure(number,text=text,font=('Segoe UI',15 if len(text)<14 else 10,'bold'))
    canvas.set_balance=set_balance;set_balance(value)
    return canvas
