"""Non-blocking task celebration using the approved hand-under-cloak GIF."""
from khonshu_animation import frames, index_at, duration
# Legacy helper retained for compatibility with the existing public tests.
DURATION=duration('burn')/1000

def frame(t):
    t=max(0,min(DURATION,t)); return min(1,t/.44),max(0,min(1,(t-.74)/1.3)),t>=DURATION

def show_burn(owner,title,earned,treasury,on_impact=None):
    from tkinter import Toplevel,Canvas
    from PIL import Image,ImageTk
    from khonshu_cosmetics import paper_style
    from khonshu_shell import set_tk_icon
    from pathlib import Path
    import time
    win=Toplevel(owner);win.title('Moon Duties · Completed');win.geometry('480x435');win.resizable(False,False)
    set_tk_icon(win,Path(__file__).resolve().parent)
    canvas=Canvas(win,width=480,height=435,bg='#111321',highlightthickness=0);canvas.pack(fill='both',expand=True)
    # Full frame on a constant canvas: no per-frame cropping, no jitter from rescaling.
    photos=[ImageTk.PhotoImage(im.resize((340,340),Image.Resampling.NEAREST),master=win) for im in frames('burn')]
    canvas.photos=photos
    canvas.create_text(240,19,text='DUTY FULFILLED',fill='#d8c7a3',font=('Segoe UI',11,'bold'))
    bg,fg,edge,_=paper_style(treasury)
    canvas.create_rectangle(30,38,450,75,fill=bg,outline=edge)
    canvas.create_text(240,56,text=title[:90],width=400,fill=fg,font=('Segoe UI',10))
    actor=canvas.create_image(240,78,image=photos[0],anchor='n')
    from khonshu_wallet import shard_icon
    canvas.shard=ImageTk.PhotoImage(shard_icon().resize((16,22),Image.Resampling.NEAREST),master=win)
    gem=canvas.create_image(143,414,image=canvas.shard,state='hidden')
    reward=canvas.create_text(250,414,text='',fill='#efd299',font=('Segoe UI',13,'bold'))
    started=time.monotonic();timer=[None]
    def cancel(event=None):
        if event is not None and event.widget != win:return
        if timer[0] is not None:
            try:win.after_cancel(timer[0])
            except Exception:pass
            timer[0]=None
    def close(event=None):
        cancel();win.destroy()
    def draw():
        elapsed=(time.monotonic()-started)*1000
        canvas.itemconfigure(actor,image=photos[index_at('burn',elapsed)])
        if elapsed<duration('burn'):
            timer[0]=win.after(25,draw)
        else:
            canvas.itemconfigure(reward,text=f'+{earned} Moon Shards' if earned else 'Task completed')
            if earned:canvas.itemconfigure(gem,state='normal')
            timer[0]=win.after(950,close)
    win.bind('<Destroy>',cancel,add='+');win.bind('<Escape>',close);win.bind('<Button-1>',close);win.protocol('WM_DELETE_WINDOW',close);draw()
    return win
