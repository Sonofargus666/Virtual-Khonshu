"""Independent opacity, shared coordinates: AFK speech never bobs or flips."""
FADE_SECONDS = 0.30


def fade_alpha(now, start, end, duration=FADE_SECONDS):
    return max(0.0, min(1.0, (now-start)/duration, (end-now)/duration))


def bubble_geometry(x, y, width, lines):
    # Same local anchor regardless of sprite direction or screen edge.
    return (x+4, y+4, width-8, 25+14*lines)


class AfkBubbleWindow:
    """A passive Tk overlay permits real opacity without fading the sprite.

    Its position is calculated from the exact same desktop coordinates as
    the pet, not a separate animation or delayed follow target.
    """
    def __init__(self, root, font, dismiss, color_key='#ff00ff'):
        import tkinter as tk
        self.win = tk.Toplevel(root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.configure(bg=color_key)
        self.native = None
        if root.tk.call('tk', 'windowingsystem') == 'win32':
            self.win.wm_attributes('-transparentcolor', color_key)
            from khonshu_win_pet import PassivePetWindow
            self.native = PassivePetWindow(self.win)
        self.canvas = tk.Canvas(self.win, bg=color_key, highlightthickness=0, bd=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<ButtonRelease-1>', lambda event: dismiss())
        self.font = font
        self.visible = False
        self.key = None
        self.lines = ()
        self.until = 0
        self.exit_start = None
        self.exit_alpha = 0.0
        self.alpha = 0.0
        self.geometry = None
        self.topmost = None
        self.opacity = None

    def set_content(self, lines, colors, until, width):
        lines = tuple(lines)
        key = (lines, tuple(colors), until, width)
        if key == self.key and self.exit_start is None:
            return
        self.key, self.lines, self.until = key, lines, until
        self.exit_start = None
        pb, pf, pe = colors
        w, h = width-8, 16+14*len(lines)
        self.canvas.delete('all')
        self.canvas.configure(width=w, height=h+9)
        self.canvas.create_rectangle(0,0,w-1,h,fill=pb,outline=pe,width=1)
        self.canvas.create_polygon(w//2-5,h,w//2+5,h,w//2,h+8,fill=pb,outline=pe)
        for i,line in enumerate(lines):
            self.canvas.create_text(w//2,13+i*14,text=line,fill=pf,font=self.font)

    def dismiss(self, now):
        if self.key is not None and self.exit_start is None:
            self.exit_start, self.exit_alpha = now, self.alpha

    def hide(self):
        if self.visible:
            if self.native: self.native.hide()
            else: self.win.withdraw()
        self.visible = False
        self.key = None
        self.exit_start = None
        self.alpha = 0.0
        self.opacity = None

    def sync(self, now, x, y, width, opacity_pct, topmost):
        if self.key is None:
            return
        if self.exit_start is None:
            self.alpha = fade_alpha(now,self.until-7,self.until)
        else:
            self.alpha = self.exit_alpha * max(0.0,1-(now-self.exit_start)/FADE_SECONDS)
        if self.alpha <= 0 and (self.exit_start is not None or now >= self.until):
            self.hide()
            return
        bx,by,bw,bh = bubble_geometry(x,y,width,len(self.lines))
        g = (bx,by,bw,bh)
        if self.geometry != g:
            self.win.geometry(f'{bw}x{bh}+{bx}+{by}')
            self.geometry = g
        opacity = self.alpha * opacity_pct/100
        if self.opacity != opacity:
            self.win.wm_attributes('-alpha',opacity)
            self.opacity = opacity
        if not self.visible:
            if self.native: self.native.show(topmost)
            else:
                self.win.wm_attributes('-topmost',topmost)
                self.win.deiconify()
            self.visible = True
            self.topmost = topmost
        elif self.topmost != topmost:
            if self.native: self.native.set_layer(topmost)
            else: self.win.wm_attributes('-topmost',topmost)
            self.topmost = topmost
