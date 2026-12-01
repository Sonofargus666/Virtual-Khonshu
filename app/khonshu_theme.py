"""Thebes palette for companion panels, with the approved masthead reused as art."""
from pathlib import Path

BG = '#121523'
FIELD = '#1c2031'
INK = '#efe7da'
GOLD = '#d8c7a3'
EDGE = '#73654f'
MUTED = '#b5b7c7'
BUTTON = '#292638'
HOVER = '#40354b'
SELECT = '#5a4c70'


class ThebesTheme:
    def __init__(self, root, base_dir):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.root = tk, root
        self.art = None
        try:
            from PIL import Image
            with Image.open(Path(base_dir) / 'thebes_header_221.png') as src:
                self.art = src.convert('RGB')
        except Exception:
            pass
        root.configure(bg=BG)
        options = {
            'background': BG, 'foreground': INK, 'font': ('Segoe UI', 10),
            'Entry.background': FIELD, 'Entry.foreground': INK,
            'Entry.insertBackground': GOLD, 'Entry.selectBackground': SELECT,
            'Entry.selectForeground': INK, 'Entry.relief': 'flat',
            'Entry.highlightThickness': 1, 'Entry.highlightBackground': EDGE,
            'Entry.highlightColor': GOLD,
            'Listbox.selectForeground': INK, 'Listbox.relief': 'flat',
            'Listbox.highlightThickness': 1, 'Listbox.highlightBackground': EDGE,
            'Listbox.highlightColor': GOLD,
            'Text.selectBackground': SELECT, 'Text.selectForeground': INK,
            'Text.highlightBackground': EDGE, 'Text.highlightColor': GOLD,
            'Text.highlightThickness': 1,
            'Scrollbar.background': BUTTON, 'Scrollbar.activeBackground': HOVER,
            'Scrollbar.troughColor': FIELD, 'Scrollbar.relief': 'flat',
            'Scale.troughColor': FIELD, 'Scale.activeBackground': GOLD,
            'Scale.sliderRelief': 'flat', 'Scale.borderWidth': 1,
            'Scale.relief': 'flat', 'Scale.highlightBackground': BG,
            'Checkbutton.highlightBackground': BG, 'Checkbutton.highlightColor': GOLD,
            'Radiobutton.highlightBackground': BG, 'Radiobutton.highlightColor': GOLD,
        }
        for key, val in options.items():
            root.option_add('*' + key, val, 80)
        style = ttk.Style(root)
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        style.configure('.', background=BG, foreground=INK, font=('Segoe UI', 10),
                        bordercolor=EDGE, lightcolor=EDGE, darkcolor=EDGE,
                        troughcolor=FIELD, fieldbackground=FIELD)
        style.configure('TNotebook', background=BG, borderwidth=0, bordercolor=EDGE)
        style.configure('TNotebook.Tab', background=BUTTON, foreground=INK, padding=(9,7))
        style.map('TNotebook.Tab', background=[('selected', FIELD), ('active', HOVER)], foreground=[('selected', GOLD)])
        style.configure('TCombobox', fieldbackground=FIELD, background=BUTTON,
                        foreground=INK, arrowcolor=GOLD, padding=4)
        style.map('TCombobox', fieldbackground=[('readonly', FIELD)],
                  foreground=[('readonly', INK)], background=[('active', HOVER)])
        root.option_add('*TCombobox*Listbox.background', FIELD)
        root.option_add('*TCombobox*Listbox.foreground', INK)
        root.option_add('*TCombobox*Listbox.selectBackground', SELECT)
        root.option_add('*TCombobox*Listbox.selectForeground', INK)
        for orient in ('Vertical', 'Horizontal'):
            style.configure(orient + '.TScrollbar', background=BUTTON, arrowcolor=GOLD,
                            troughcolor=FIELD, bordercolor=EDGE)
            style.map(orient + '.TScrollbar', background=[('active', HOVER)])
        style.configure('Treeview', background=FIELD, fieldbackground=FIELD, foreground=INK)
        for name in ('Treeview.Heading', 'MoonTasks.Treeview.Heading'):
            style.configure(name, background=BUTTON, foreground=GOLD, relief='flat',
                            padding=(7, 6), font=('Segoe UI', 10, 'bold'))
            style.map(name, background=[('active', HOVER)])

    def button(self, parent, **kwargs):
        opts = dict(bg=BUTTON, fg=INK, activebackground=HOVER, activeforeground=GOLD,
                    disabledforeground=MUTED, relief='flat', borderwidth=0,
                    highlightthickness=1, highlightbackground=EDGE, highlightcolor=GOLD,
                    padx=9, pady=4, cursor='hand2', font=('Segoe UI', 10))
        opts.update(kwargs)
        btn = self.tk.Button(parent, **opts)
        def enter(_):
            if str(btn.cget('state')) != 'disabled':
                btn.configure(bg=HOVER, fg=GOLD)
        def leave(_):
            btn.configure(bg=opts['bg'], fg=opts['fg'])
        btn.bind('<Enter>', enter, add='+')
        btn.bind('<Leave>', leave, add='+')
        return btn

    def header(self, parent):
        """Compact header. Art is rendered at display size, never changed on disk."""
        tk = self.tk
        canvas = tk.Canvas(parent, height=53, bg='#101120', highlightthickness=0, borderwidth=0)
        canvas.pack(fill='x', side='top')
        def paint(event):
            width = max(1, event.width)
            canvas.delete('all')
            if self.art is not None:
                try:
                    from PIL import Image, ImageTk
                    # Draw at natural aspect ratio on the right; never stretch the moon.
                    h = 53
                    # Use only the scenery half: the original left crescent must not repeat.
                    scenery = self.art.crop((int(self.art.width * .40), 0, self.art.width, self.art.height))
                    scaled = scenery.resize((round(scenery.width * h / scenery.height), h), Image.Resampling.LANCZOS).convert('RGBA')
                    mask = Image.new('L', scaled.size)
                    mask.putdata([min(255, round(255 * x / 45)) for y in range(h) for x in range(scaled.width)])
                    scaled.putalpha(mask)
                    canvas._art = ImageTk.PhotoImage(scaled, master=canvas)
                    canvas.create_image(width, 0, image=canvas._art, anchor='ne')
                except Exception:
                    pass
            # Quiet solid title block; line echoes the original gold frame.
            canvas.create_rectangle(0, 0, min(235, width), 52, fill='#101120', outline='')
            canvas.create_oval(16, 13, 40, 37, fill=GOLD, outline='')
            canvas.create_oval(24, 9, 44, 31, fill='#101120', outline='')
            canvas.create_text(49, 18, text='THEBES PROTOCOL', fill=GOLD, anchor='w', font=('Segoe UI', 11, 'bold'))
            canvas.create_text(49, 36, text='VIRTUAL KHONSHU', fill=MUTED, anchor='w', font=('Segoe UI', 8))
            canvas.create_line(0, 52, width, 52, fill=EDGE)
        canvas.bind('<Configure>', paint)
        return canvas

    def dialog(self, title, prompt, *, parent=None, kind='info', initialvalue='', minvalue=None, maxvalue=None):
        """Application-owned modal, rather than a white native dialog."""
        tk = self.tk
        parent = parent or self.root
        dlg = tk.Toplevel(parent)
        dlg.withdraw()
        dlg.title(title)
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        if parent.winfo_viewable():
            dlg.transient(parent)
        self.header(dlg)
        body = tk.Frame(dlg, bg=BG, padx=18, pady=15)
        body.pack(fill='both', expand=True)
        tk.Label(body, text=title, bg=BG, fg=GOLD, font=('Segoe UI', 13, 'bold'), anchor='w').pack(fill='x', pady=(0, 8))
        tk.Label(body, text=prompt, bg=BG, fg=INK, justify='left', anchor='w', wraplength=420).pack(fill='x')
        value = tk.StringVar(dlg, value=str(initialvalue))
        error = tk.StringVar(dlg, '')
        entry = None
        if kind in ('string', 'integer'):
            entry = tk.Entry(body, textvariable=value, width=48, font=('Segoe UI', 11))
            entry.pack(fill='x', pady=(12, 3), ipady=5)
            tk.Label(body, textvariable=error, bg=BG, fg='#e6a99a', anchor='w').pack(fill='x')
        result = [False if kind == 'yesno' else None]
        def accept(_=None):
            out = True
            if kind == 'string':
                out = value.get()
            elif kind == 'integer':
                try:
                    out = int(value.get())
                    if (minvalue is not None and out < minvalue) or (maxvalue is not None and out > maxvalue):
                        raise ValueError
                except ValueError:
                    error.set(f'Enter a whole number between {minvalue} and {maxvalue}.')
                    return
            result[0] = out
            dlg.destroy()
        def cancel(_=None):
            dlg.destroy()
        row = tk.Frame(body, bg=BG)
        row.pack(fill='x', pady=(16, 0))
        if kind in ('yesno', 'integer', 'string'):
            self.button(row, text='No' if kind == 'yesno' else 'Cancel', command=cancel).pack(side='left')
        self.button(row, text='Yes' if kind == 'yesno' else 'OK', command=accept).pack(side='right')
        dlg.protocol('WM_DELETE_WINDOW', cancel)
        dlg.bind('<Escape>', cancel)
        dlg.bind('<Return>', accept if kind != 'yesno' else cancel)
        dlg.update_idletasks()
        w, h = max(475, dlg.winfo_reqwidth()), dlg.winfo_reqheight()
        x = max(0, min(parent.winfo_rootx() + (parent.winfo_width()-w)//2, dlg.winfo_screenwidth()-w))
        y = max(0, min(parent.winfo_rooty() + (parent.winfo_height()-h)//2, dlg.winfo_screenheight()-h))
        if not parent.winfo_viewable():
            x, y = max(0, (dlg.winfo_screenwidth()-w)//2), max(0, (dlg.winfo_screenheight()-h)//2)
        dlg.geometry(f'{w}x{h}+{x}+{y}')
        dlg.deiconify()
        dlg.wait_visibility()
        dlg.grab_set()
        if entry:
            entry.focus_force(); entry.selection_range(0, 'end')
        else:
            dlg.focus_force()
        dlg.wait_window()
        return result[0]

    def askyesno(self, title, prompt, **kw):
        return self.dialog(title, prompt, kind='yesno', **kw)

    def askstring(self, title, prompt, **kw):
        return self.dialog(title, prompt, kind='string', **kw)

    def askinteger(self, title, prompt, **kw):
        return self.dialog(title, prompt, kind='integer', **kw)

    def showinfo(self, title, prompt, **kw):
        return self.dialog(title, prompt, **kw)

    showwarning = showinfo
    showerror = showinfo
