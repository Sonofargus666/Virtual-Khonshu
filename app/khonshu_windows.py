"""Small native, optional Windows panels for chat history, saved facts and settings.

Tk runs on the SAME thread as the Pygame loop through pump(), avoiding unsafe
cross-thread widgets. No file or network access outside the existing local save.
"""
from __future__ import annotations
from pathlib import Path
from khonshu_shell import set_tk_icon
from khonshu_theme import ThebesTheme
from khonshu_treasury import clean_treasury, reward_task, buy_cosmetic, equip_cosmetic, unequip_slot, CATALOG
from khonshu_cosmetics import ITEMS, ALIASES, slots, paper_style, character, background_key, ASSETS


def clamp_setting(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


class CompanionWindows:
    def __init__(self, state, state_lock, save_state, pet_commands, brain, notify=None, update_audio=None):
        self.state = state
        self.state_lock = state_lock
        self.save_state = save_state
        self.pet_commands = pet_commands
        self.brain = brain
        self.notify = notify or (lambda title, text: None)
        self.update_audio = update_audio or (lambda preview=None: None)
        self.root = None
        self.windows = {}
        self.open_inline_tasks = None
        self.error = ''
        try:
            import tkinter as tk
            self.tk = tk
            self.root = tk.Tk()
            self.root.withdraw()
            set_tk_icon(self.root, Path(__file__).resolve().parent)
            self.theme = ThebesTheme(self.root, Path(__file__).resolve().parent)
        except Exception as exc:
            self.error = str(exc)
            if self.root is not None:
                self.root.destroy()
                self.root = None

    def pump(self):
        if self.root is not None:
            try:
                self.root.update()
            except self.tk.TclError:
                self.root = None

    def close(self):
        if self.root is not None:
            try:
                # Flush debounced settings and cancel their scheduled callbacks.
                for key in ('settings', 'audio'):
                    win = self.windows.get(key)
                    if win is not None and win.winfo_exists():
                        handler = win.protocol('WM_DELETE_WINDOW')
                        if handler:
                            win.tk.call(handler)
                self.root.destroy()
            except self.tk.TclError:
                pass
            self.root = None

    def _window(self, key, title, geometry):
        if self.root is None:
            return None
        old = self.windows.get(key)
        if old is not None:
            try:
                if old.winfo_exists():
                    old.lift()
                    old.focus_force()
                    return None
            except self.tk.TclError:
                pass
        win = self.tk.Toplevel(self.root)
        win.title(title)
        width, height = map(int, geometry.split("x"))
        # Leave space for the compact masthead while staying on-screen.
        win.geometry(f"{min(width, win.winfo_screenwidth()-30)}x{min(height+54, win.winfo_screenheight()-75)}")
        win.minsize(350, 260)
        win.configure(bg='#121523')
        self.theme.header(win)
        win.bind('<Escape>', lambda event: win.event_generate('<<ClosePanel>>'))
        win.bind('<<ClosePanel>>', lambda event: win.destroy())
        self.windows[key] = win
        return win

    def _save(self):
        with self.state_lock:
            return self.save_state()

    def show_history(self):
        from tkinter import scrolledtext
        messagebox = self.theme
        win = self._window('history', 'Khonshu | Chat History', '740x550')
        if win is None:
            return
        title = self.tk.Label(win, text='CHAT HISTORY · LOCAL ARCHIVE', bg='#121523', fg='#d8c7a3', font=('Segoe UI', 13, 'bold'))
        title.pack(anchor='w', padx=16, pady=(14, 6))
        info = self.tk.Label(win, text='Separate from the 12-turn AI memory. Saved locally between versions.', bg='#121523', fg='#b5b7c7')
        info.pack(anchor='w', padx=16, pady=(0, 10))
        area = scrolledtext.ScrolledText(win, wrap='word', bg='#1c2031', fg='#efe7da', insertbackground='white', font=('Segoe UI', 11), relief='flat', padx=16, pady=12)
        area.pack(fill='both', expand=True, padx=14, pady=(0, 10))
        area.tag_configure('user', foreground='#d9b66c', font=('Segoe UI', 10, 'bold'))
        area.tag_configure('assistant', foreground='#c3b0e2', font=('Segoe UI', 10, 'bold'))
        def redraw():
            area.config(state='normal')
            area.delete('1.0', 'end')
            archive = list(self.state.get('chat_archive', []))
            if not archive:
                area.insert('end', 'No chat messages saved yet.\n')
            for entry in archive:
                label = 'YOU' if entry.get('role') == 'user' else 'KHONSHU'
                tag = 'user' if label == 'YOU' else 'assistant'
                area.insert('end', f'{label}\n', tag)
                area.insert('end', entry.get('content', '') + '\n\n')
            area.config(state='disabled')
            area.see('end')
        def clear_archive():
            if messagebox.askyesno('Delete local archive?', 'Remove saved chat transcript? This will not clear the 12-turn AI session.', parent=win):
                self.state['chat_archive'] = []
                self._save()
                redraw()
        bottom = self.tk.Frame(win, bg='#121523')
        bottom.pack(side='bottom', fill='x', padx=14, pady=(0, 12), before=area.frame)
        self.theme.button(bottom, text='Refresh', command=redraw).pack(side='left')
        self.theme.button(bottom, text='Delete Archive', command=clear_archive).pack(side='left', padx=10)
        self.theme.button(bottom, text='Close', command=win.destroy).pack(side='right')
        redraw()

    def show_notes(self):
        simpledialog = messagebox = self.theme
        from khonshu_memory import clean_notes, MAX_NOTES
        win = self._window('notes', 'Khonshu | Saved Facts', '660x450')
        if win is None:
            return
        self.tk.Label(win, text=f'SAVED FACTS · {MAX_NOTES} SLOTS', bg='#121523', fg='#d8c7a3', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=16, pady=(15, 10))
        lb = self.tk.Listbox(win, font=('Segoe UI', 11), bg='#1c2031', fg='#efe7da', selectbackground='#5a4c70', activestyle='none')
        lb.pack(fill='both', expand=True, padx=14, pady=(0, 12))
        def redraw(select=None):
            lb.delete(0, 'end')
            for index, note in enumerate(self.state.get('memory_notes', [])):
                lb.insert('end', f'{index + 1}. {note}')
            if select is not None and lb.size():
                lb.selection_set(min(select, lb.size()-1))
        def selected():
            chosen = lb.curselection()
            return chosen[0] if chosen else None
        def add():
            notes = clean_notes(self.state.get('memory_notes', []))
            if len(notes) >= MAX_NOTES:
                messagebox.showinfo('Memory full', f'{MAX_NOTES} notes are saved. Edit or delete one first.', parent=win)
                return
            value = simpledialog.askstring('New saved fact', 'What should Khonshu remember?', parent=win)
            if value and value.strip():
                cleaned = clean_notes(notes + [value.strip()])
                if len(cleaned) == len(notes):
                    messagebox.showwarning('Not saved', 'Invalid, sensitive, or duplicate fact.', parent=win)
                    return
                self.state['memory_notes'] = cleaned
                self._save()
                redraw(len(cleaned)-1)
        def edit():
            i = selected()
            if i is None:
                return
            notes = list(self.state.get('memory_notes', []))
            value = simpledialog.askstring('Edit saved fact', 'Update your note:', initialvalue=notes[i], parent=win)
            if value is not None:
                if not value.strip():
                    messagebox.showwarning('Empty note', 'Use Delete to remove a saved fact.', parent=win)
                    return
                copy = notes[:]
                copy[i] = value.strip()
                cleaned = clean_notes(copy)
                if value.strip() and len(cleaned) != len(notes):
                    messagebox.showwarning('Invalid note', 'Could not save that note. Check for duplicates or sensitive data.', parent=win)
                    return
                self.state['memory_notes'] = cleaned
                self._save()
                redraw(i)
        def delete():
            i = selected()
            if i is None:
                return
            if not messagebox.askyesno('Delete fact?', 'Remove this saved fact?', parent=win):
                return
            notes = list(self.state.get('memory_notes', []))
            notes.pop(i)
            self.state['memory_notes'] = clean_notes(notes)
            self._save()
            redraw(i)
        buttons = self.tk.Frame(win, bg='#121523')
        buttons.pack(fill='x', padx=14, pady=(0, 14))
        for text, command in [('Add', add), ('Edit', edit), ('Delete', delete)]:
            self.theme.button(buttons, text=text, command=command, width=10).pack(side='left', padx=(0, 8))
        self.theme.button(buttons, text='Close', command=win.destroy).pack(side='right')
        lb.bind('<Double-Button-1>', lambda event: edit())
        redraw()

    def show_tasks(self):
        """Open the main checklist when attached to the theatre; legacy standalone fallback."""
        if self.open_inline_tasks is not None:
            for key in ("settings", "reminders"):
                win = self.windows.get(key)
                if win is not None and win.winfo_exists():
                    handler = win.protocol("WM_DELETE_WINDOW")
                    if handler: win.tk.call(handler)
                    else: win.destroy()
            self.open_inline_tasks()
            return
        from tkinter import ttk, font
        simpledialog = messagebox = self.theme
        from khonshu_tasks import clean_tasks, add_task, set_task_done, set_task_interval, MAX_TASKS, MAX_INTERVAL_MINUTES
        win = self._window('tasks', 'Khonshu | Moon Duties · Tasks', '900x600')
        if win is None:
            return
        tk = self.tk
        bg, fg = '#121523', '#efe7da'
        tk.Label(win, text='MOON DUTIES · TASK CHECKLIST', bg=bg, fg='#d8c7a3',
                 font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=16, pady=(15,6))
        tk.Label(win, text='Tick to complete. Double-click a title to edit (Enter saves); click its reminder to change minutes. Use the row arrows or × to manage it.',
                 bg=bg, fg='#b5b7c7', wraplength=670, justify='left').pack(anchor='w', padx=16)
        top = tk.Frame(win, bg=bg)
        top.pack(fill='x', padx=16, pady=12)
        entry = tk.Entry(top, font=('Segoe UI', 11), bg='#1c2031', fg=fg, insertbackground='white')
        entry.pack(side='left', fill='x', expand=True, ipady=6)
        tk.Label(top, text='Every', bg=bg, fg=fg).pack(side='left', padx=(12,4))
        minutes_var = tk.StringVar(win, '15')
        interval_box = ttk.Combobox(top, textvariable=minutes_var, width=7,
                                     values=('0','1','5','15','30','60','120','240','1440','10080'))
        interval_box.pack(side='left')
        tk.Label(top, text='min (0 = off)', bg=bg, fg=fg).pack(side='left', padx=4)
        links = tk.Frame(win, bg=bg)
        links.pack(fill='x', padx=16, pady=(0,8))
        self.theme.button(links, text='Scheduled reminders…', command=self.show_reminders).pack(side='left')
        self.theme.button(links, text='General notifications…', command=self.show_notification_settings).pack(side='left', padx=8)
        count = tk.Label(win, bg=bg, fg='#b5b7c7', anchor='w', justify='left', wraplength=680)
        count.pack(fill='x', padx=16, pady=(0,6))
        holder = tk.Frame(win, bg=bg)
        holder.pack(fill='both', expand=True, padx=16, pady=(0,10))
        style = ttk.Style(win)
        style.configure('MoonTasks.Treeview', background='#1c2031', fieldbackground='#1c2031',
                        foreground=fg, rowheight=32, font=('Segoe UI', 11))
        style.map('MoonTasks.Treeview', background=[('selected','#5a4c70')], foreground=[('selected',fg)])
        tree = ttk.Treeview(holder, columns=('check','task','interval','next_due','up','down','delete'), show='headings',
                            style='MoonTasks.Treeview', selectmode='browse')
        tree.heading('check', text='Done')
        tree.heading('task', text='Task')
        tree.column('check', width=48, minwidth=40, stretch=False, anchor='center')
        tree.column('task', width=260, minwidth=40, stretch=True)
        tree.heading('interval', text='Reminder')
        tree.column('interval', width=100, minwidth=70, stretch=False)
        tree.heading('next_due', text='Next reminder')
        tree.column('next_due', width=145, minwidth=110, stretch=False)
        for col, label in [('up','↑'),('down','↓'),('delete','×')]:
            tree.heading(col, text=label)
            tree.column(col, width=32, minwidth=26, stretch=False, anchor='center')
        win.minsize(660, 360)
        done_font = font.Font(root=win, family='Segoe UI', size=11, overstrike=True)
        tree.tag_configure('done', foreground='#9f9baa', font=done_font)
        if self.state.get('papyrus_tasks', True):
            paper_bg,paper_fg,edge,mark=paper_style(self.state.get('treasury'))
            tree.tag_configure('open', foreground=paper_fg, background=paper_bg)
            tree.tag_configure('done', foreground=paper_fg, background=paper_bg, font=done_font)
            if mark:
                from PIL import Image, ImageTk
                seal=Image.open(ASSETS/(mark+'_seal.png')); seal.thumbnail((32,28))
                win.paper_seal=ImageTk.PhotoImage(seal,master=win)
                tk.Label(links,image=win.paper_seal,bg=bg).pack(side='right')
        else:
            tree.tag_configure('open', foreground=fg)
        tree._done_font = done_font
        scroll = ttk.Scrollbar(holder, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        tree.pack(side='left', fill='both', expand=True)
        def fit_columns(event=None):
            width = max(1, tree.winfo_width()-4)
            fixed = {'check':48,'interval':100,'next_due':145,'up':32,'down':32,'delete':32}
            if width < 650:
                fixed.update(check=40, interval=85, next_due=126, up=28, down=28, delete=28)
            for key, size in fixed.items():
                tree.column(key, width=size)
            tree.column('task', width=max(40,width-sum(fixed.values())))
            tree.xview_moveto(0)
        tree.bind('<Configure>', fit_columns)
        # Prevent horizontal scrolling with Shift+wheel or header resize.
        tree.bind('<Shift-MouseWheel>', lambda e: 'break')
        tree.bind('<Button-4>', lambda e: (tree.yview_scroll(-1,'units'),'break')[1])
        tree.bind('<Button-5>', lambda e: (tree.yview_scroll(1,'units'),'break')[1])
        def redraw(ident=None):
            tasks = clean_tasks(self.state.get('tasks', []))
            tree.delete(*tree.get_children())
            for t in tasks:
                tree.insert('', 'end', iid=t['id'], values=('☑' if t['done'] else '☐', t['title'],
                                     ('Every '+str(t['reminder_minutes'])+' min') if t['reminder_minutes'] else 'Off',
                                     t['next_reminder_at'].replace('T',' ')[:16] if t['next_reminder_at'] else '—', '↑', '↓', '×'),
                            tags=('done' if t['done'] else 'open',))
            total_done = sum(t['done'] for t in tasks)
            next_item = next((t['title'] for t in tasks if not t['done']), 'No pending tasks')
            balance = clean_treasury(self.state.get('treasury'))['balance']
            count.configure(text=f'{total_done}/{len(tasks)} complete  ·  Next: {next_item}  ·  {balance} MS')
            if ident and tree.exists(ident):
                tree.selection_set(ident)
                tree.see(ident)
        def commit(transform):
            with self.state_lock:
                tasks = clean_tasks(self.state.get('tasks', []))
                updated, result = transform(tasks)
                self.state['tasks'] = updated
                saved = self.save_state()
            if not saved:
                messagebox.showwarning('Local save deferred', 'Changes remain in memory. Save will be retried on the next change.', parent=win)
            return result
        def selected():
            chosen = tree.selection()
            return chosen[0] if chosen else None
        def create():
            try:
                minutes = int(minutes_var.get())
                if not 0 <= minutes <= MAX_INTERVAL_MINUTES:
                    raise ValueError
            except ValueError:
                messagebox.showerror('Invalid interval', f'Enter whole minutes from 0 to {MAX_INTERVAL_MINUTES}.', parent=win)
                return
            ident = commit(lambda tasks: add_task(tasks, entry.get(), minutes))
            if ident:
                entry.delete(0, 'end')
                redraw(ident)
            else:
                messagebox.showinfo('Task not added', f'Enter a task; maximum {MAX_TASKS} tasks.', parent=win)
        def toggle(ident):
            completed = {}
            if not ident:
                return
            def change(tasks):
                item = next((t for t in tasks if t['id'] == ident), None)
                if not item:
                    return tasks, None
                updated, message = set_task_done(tasks, ident, not item['done'])
                if message:
                    self.state['treasury'], earned = reward_task(self.state.get('treasury'), ident)
                    completed.update(title=item['title'], earned=earned)
                    if earned:
                        message += f'  +{earned} Moon Shards.'
                return updated, message
            message = commit(change)
            redraw(ident)
            if message:
                self.notify('KHONSHU - NEXT TASK', message)
                if completed and self.state.get('burn_animation',True) and completed['earned']:
                    from khonshu_burn import show_burn
                    try:
                        old=self.windows.get('burn')
                        if old is not None and old.winfo_exists():old.protocol('WM_DELETE_WINDOW') and old.tk.call(old.protocol('WM_DELETE_WINDOW'))
                        self.windows['burn']=show_burn(win,completed['title'],completed['earned'],self.state.get('treasury'))
                    except Exception as exc: print('Completion animation:',exc)
        def click(event):
            region = tree.identify_region(event.x, event.y)
            if region == 'separator':
                return 'break'
            if region != 'cell':
                return
            ident = tree.identify_row(event.y)
            if not ident:
                return
            col = tree.identify_column(event.x)
            tree.selection_set(ident)
            tree.focus(ident)
            if col == '#1': toggle(ident)
            elif col == '#3': edit_interval()
            elif col == '#5': move(-1)
            elif col == '#6': move(1)
            elif col == '#7': delete()
            else: return
            return 'break'
        def double_click(event):
            if tree.identify_region(event.x,event.y) == 'cell' and tree.identify_column(event.x)=='#2':
                ident=tree.identify_row(event.y)
                if ident:
                    tree.selection_set(ident)
                    edit()
                    return 'break'
        active_editor = [None]
        def edit():
            ident = selected()
            item = next((t for t in clean_tasks(self.state.get('tasks', [])) if t['id'] == ident), None)
            if not item:
                return
            if active_editor[0] is not None:
                active_editor[0].destroy()
            tree.see(ident)
            tree.update_idletasks()
            bounds = tree.bbox(ident, 'task')
            if not bounds:
                return
            x,y,w,h = bounds
            editor = tk.Entry(tree, font=('Segoe UI', 11), bg='#28283c', fg=fg, insertbackground=fg, relief='flat')
            active_editor[0] = editor
            editor.place(x=x,y=y,width=w,height=h)
            editor.insert(0,item['title'])
            editor.select_range(0,'end')
            editor.focus_force()
            def finish(save):
                if active_editor[0] is not editor:
                    return 'break'
                text = ' '.join(editor.get().split())[:160]
                active_editor[0] = None
                editor.destroy()
                if save and text:
                    def change(tasks):
                        for t in tasks:
                            if t['id'] == ident:
                                t['title'] = text
                        return tasks, None
                    commit(change)
                    redraw(ident)
                return 'break'
            editor.bind('<Return>',lambda e:finish(True))
            editor.bind('<Escape>',lambda e:finish(False))
            editor.bind('<FocusOut>',lambda e:finish(True))
        def edit_interval():
            ident = selected()
            item = next((t for t in clean_tasks(self.state.get('tasks', [])) if t['id'] == ident), None)
            if not item:
                return
            minutes = simpledialog.askinteger('Task reminder',
                f'{item["title"]}\nRepeat every how many minutes? (0 = off)',
                initialvalue=item['reminder_minutes'], minvalue=0, maxvalue=MAX_INTERVAL_MINUTES, parent=win)
            if minutes is not None:
                commit(lambda tasks: set_task_interval(tasks, ident, minutes))
                redraw(ident)
        def delete():
            ident = selected()
            if ident and messagebox.askyesno('Delete task?', 'Remove selected task?', parent=win):
                commit(lambda tasks: ([t for t in tasks if t['id'] != ident], None))
                redraw()
        def move(delta):
            ident = selected()
            if not ident:
                return
            def change(tasks):
                i = next((i for i,t in enumerate(tasks) if t['id'] == ident), -1)
                j = i + delta
                if i >= 0 and 0 <= j < len(tasks):
                    tasks[i], tasks[j] = tasks[j], tasks[i]
                return tasks, None
            commit(change)
            redraw(ident)
        self.theme.button(top, text='Add task', command=create).pack(side='left', padx=(8,0))
        entry.bind('<Return>', lambda event: create())
        tree.bind('<Button-1>', click)
        tree.bind('<Double-Button-1>', double_click)
        tree.bind('<space>', lambda event: (toggle(selected()), 'break')[1])
        tree.bind('<F2>', lambda event: (edit(), 'break')[1])
        tree.bind('<Delete>', lambda event: (delete(), 'break')[1])
        redraw()
        # Update only the timer cells, without losing the current selection or scroll.
        def refresh_timers():
            tasks = clean_tasks(self.state.get('tasks', []))
            balance = clean_treasury(self.state.get('treasury'))['balance']
            next_item = next((t['title'] for t in tasks if not t['done']), 'No pending tasks')
            count.configure(text=f"{sum(t['done'] for t in tasks)}/{len(tasks)} complete  ·  Next: {next_item}  ·  {balance} MS")
            for task in tasks:
                if tree.exists(task['id']):
                    tree.set(task['id'], 'next_due', task['next_reminder_at'].replace('T',' ')[:16] if task['next_reminder_at'] else '—')
            timer['id'] = win.after(1000, refresh_timers)
        timer = {'id': win.after(1000, refresh_timers)}
        win.bind('<Destroy>', lambda e: win.after_cancel(timer['id']) if e.widget == win else None, add='+')

    def show_bazaar(self):
        from tkinter import ttk
        from PIL import Image, ImageTk, ImageEnhance, ImageOps
        win=self._window('bazaar','Khonshu | The Moon Bazaar','940x650')
        if win is None:return
        tk=self.tk; bg='#121523'; fg='#e6d5b0'
        from khonshu_wallet import wallet_tk
        mast=tk.Frame(win,bg=bg);mast.pack(fill='x',padx=16,pady=(8,10))
        tk.Label(mast,text='THE MOON BAZAAR',bg=bg,fg=fg,font=('Georgia',15,'bold')).pack(side='left')
        wallet=wallet_tk(mast, self.state.get('treasury',{}).get('balance',0));wallet.pack(side='right')
        categories={'environment':'Environments','cloak':'Cloaks & Robes','staff':'Staff Materials','adorn':'Accessories','temple':'Temple Decorations','sky':'Celestial Effects','effect':'Magical Effects','papyrus':'Papyrus & UI'}
        choice=tk.StringVar(win,'Environments'); bar=tk.Frame(win,bg=bg);bar.pack(fill='x',padx=16)
        combo=ttk.Combobox(bar,textvariable=choice,values=list(categories.values()),state='readonly',width=24);combo.pack(side='left')
        self.theme.button(bar,text='Restore original look',command=lambda:act('original')).pack(side='right')
        area=tk.Frame(win,bg=bg);area.pack(fill='both',expand=True,padx=16,pady=10)
        left=tk.Frame(area,bg=bg);left.pack(side='left',fill='both',expand=True)
        preview=tk.Label(left,bg=bg);preview.pack(pady=8)
        info=tk.Label(left,bg=bg,fg=fg,wraplength=410,justify='left');info.pack()
        right=tk.Frame(area,bg=bg);right.pack(side='right',fill='both',expand=True,padx=(10,0))
        tree=ttk.Treeview(right,columns=('name','price','state'),show='headings',selectmode='browse',height=13)
        for col,label,width in [('name','Cosmetic',195),('price','MS',50),('state','State',82)]:tree.heading(col,text=label);tree.column(col,width=width,minwidth=40)
        sb=ttk.Scrollbar(right,orient='vertical',command=tree.yview);tree.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
        controls=tk.Frame(win,bg=bg);controls.pack(fill='x',padx=16,pady=8)
        status=tk.Label(controls,bg=bg,fg=fg);status.pack(side='left')
        action=self.theme.button(controls,text='Equip',command=lambda:act(selected()));action.pack(side='right')
        remove=self.theme.button(controls,text='Unequip category',command=lambda:act(None,True));remove.pack(side='right',padx=8)
        def selected():return tree.selection()[0] if tree.selection() else None
        def owned(t,k):return k=='original' or k in t['owned'] or any(old in t['owned'] and new==k for old,new in ALIASES.items())
        def render_preview(event=None):
            t=clean_treasury(self.state.get('treasury'));k=selected();active=slots(t)
            if k:
                item=ITEMS[k];active[item['category']]=k
                t={**t,'owned':list(set(t['owned']+[k])),'slots':active}
            try:
                image=ImageOps.fit(Image.open(ASSETS/(background_key(t)+'.png')).convert('RGB'),(435,290),method=Image.Resampling.NEAREST)
                image=ImageEnhance.Brightness(image).enhance(.68).convert('RGBA');sprite=character(t);sprite=sprite.resize((235,271),Image.Resampling.NEAREST);image.alpha_composite(sprite,((435-235)//2,13))
                if k and ITEMS[k]['category']=='papyrus':
                    from PIL import ImageDraw
                    d=ImageDraw.Draw(image);pb,pf,pe,mark=paper_style(t);d.rounded_rectangle((15,226,420,280),radius=3,fill=pb,outline=pe,width=2);d.text((27,240),'MOON DUTIES · Prepare research notes',fill=pf)
                    if mark:
                        seal=Image.open(ASSETS/(mark+'_seal.png'));seal.thumbnail((42,36));image.alpha_composite(seal,(367,235))
                ph=ImageTk.PhotoImage(image,master=win);preview.configure(image=ph);preview.image=ph
            except Exception as exc:info.configure(text=str(exc))
            current=clean_treasury(self.state.get('treasury'))
            if k:
                item=ITEMS[k];info.configure(text=item['name']+' · '+item['category'].title()+' · '+str(item['price'])+' MS');action.configure(text='Equip' if owned(current,k) else f"Unlock · {item['price']} MS",state='normal' if owned(current,k) or current['balance']>=item['price'] else 'disabled')
            else:action.configure(state='disabled')
        def redraw():
            t=clean_treasury(self.state.get('treasury'));wallet.set_balance(t['balance']);old=selected();tree.delete(*tree.get_children());category=next((c for c,v in categories.items() if v==choice.get()),'environment');active=slots(t)
            for k,i in ITEMS.items():
                if i['category']==category:tree.insert('','end',iid=k,values=(i['name'],i['price'],'Equipped' if active.get(category,'original' if category=='environment' else '')==k else 'Owned' if owned(t,k) else 'Locked'))
            children=tree.get_children()
            if children:tree.selection_set(old if old in children else children[0])
            render_preview()
        def act(k,clear=False):
            with self.state_lock:
                t=clean_treasury(self.state.get('treasury'))
                if clear:
                    cat=next((c for c,v in categories.items() if v==choice.get()),'environment');value=unequip_slot(t,cat);ok=True
                elif k:value,ok=(equip_cosmetic if owned(t,k) else buy_cosmetic)(t,k)
                else:return
                if ok:self.state['treasury']=value;saved=self.save_state()
                else:saved=True
            status.configure(text='Saved' if ok and saved else 'Save deferred' if ok else 'Not available')
            if ok:self.pet_commands.put(('settings',{'treasury':value}))
            redraw()
        combo.bind('<<ComboboxSelected>>',lambda e:redraw());tree.bind('<<TreeviewSelect>>',render_preview);redraw()
        last=[clean_treasury(self.state.get('treasury'))]
        def refresh():
            now=clean_treasury(self.state.get('treasury'))
            if now!=last[0]:last[0]=now;redraw()
            timer[0]=win.after(1000,refresh)
        timer=[win.after(1000,refresh)];win.bind('<Destroy>',lambda e:win.after_cancel(timer[0]) if e.widget==win else None,add='+')

    def show_notification_settings(self):
        simpledialog = self.theme
        minutes = simpledialog.askinteger('General notifications',
            'Unscheduled Khonshu messages only. Task reminders and coffee timers are independent.\n\n-1 = random every 15–30 min\n0 = off\n1–43200 = custom interval in minutes',
            initialvalue=self.state.get('general_notification_minutes', -1), minvalue=-1, maxvalue=43200, parent=self.windows.get('tasks', self.root))
        if minutes is not None:
            with self.state_lock:
                self.state['general_notification_minutes'] = minutes
                self.save_state()

    def show_reminders(self):
        """View, create, edit, pause and delete local reminders (no OS privileges)."""
        from datetime import datetime
        simpledialog = messagebox = self.theme
        from khonshu_scheduler import (MAX_REMINDERS, clean_reminders,
                                       new_reminder, parse_reminder_command)
        win = self._window('reminders', 'Khonshu | Moon Duties', '780x560')
        if win is None:
            return
        self.tk.Label(win, text='MOON DUTIES · LOCAL REMINDERS', bg='#121523',
                      fg='#d8c7a3', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=16, pady=(15, 6))
        self.tk.Label(win, text='Khonshu must be running to notify you. Uses your PC local time.',
                      bg='#121523', fg='#b5b7c7').pack(anchor='w', padx=16, pady=(0, 9))
        natural = self.tk.Entry(win, font=('Segoe UI', 11), bg='#1c2031', fg='#efe7da',
                                insertbackground='white')
        natural.pack(fill='x', padx=15, pady=(0, 6), ipady=6)
        natural.insert(0, 'Remind me in 30 minutes to stretch')
        info = self.tk.Label(win, text='English or Turkish: "yarın saat 19:00 ödevimi hatırlat"',
                             bg='#121523', fg='#9f9baa')
        info.pack(anchor='w', padx=16, pady=(0, 10))
        lb = self.tk.Listbox(win, font=('Segoe UI', 10), bg='#1c2031',
                             fg='#efe7da', selectbackground='#5a4c70', activestyle='none')
        lb.pack(fill='both', expand=True, padx=15, pady=(0, 12))
        visible = []
        def redraw(select_id=None):
            nonlocal visible
            visible = sorted(clean_reminders(self.state.get('reminders', [])),
                             key=lambda item: (not item['enabled'], item['due_at'], item['title']))
            lb.delete(0, 'end')
            for i, task in enumerate(visible):
                status = 'ON ' if task['enabled'] else 'OFF'
                until = f' until {task["until"]}' if task['until'] else ''
                label = (f'{i+1:02}  [{status}] {task["due_at"][:16].replace("T"," ")} · '
                         f'{task["repeat"]}{until} · {task["title"]}')
                lb.insert('end', label)
                if task['id'] == select_id:
                    lb.selection_set(i)
        def selected():
            selection = lb.curselection()
            return visible[selection[0]] if selection and selection[0] < len(visible) else None
        def change_reminders(transform):
            with self.state_lock:
                current = clean_reminders(self.state.get('reminders', []))
                updated = transform(current)
                if updated is None:
                    return False
                self.state['reminders'] = clean_reminders(updated)
                self.save_state()
            redraw()
            return True
        def create():
            command = parse_reminder_command(natural.get())
            if command.intent != 'create':
                messagebox.showinfo('More detail needed', command.message or
                    'Try: "Remind me in 30 minutes to stretch".', parent=win)
                return
            if not change_reminders(lambda current: current + [command.task] if len(current) < MAX_REMINDERS else None):
                messagebox.showwarning('List full', f'Maximum {MAX_REMINDERS} reminders.', parent=win)
                return
            messagebox.showinfo('Reminder created', command.message, parent=win)
        def edit():
            task = selected()
            if not task: return
            new_title = simpledialog.askstring('Edit reminder', 'Reminder text:',
                                              initialvalue=task['title'], parent=win)
            if new_title is None: return
            if not new_title.strip():
                messagebox.showwarning('Missing text', 'A reminder needs a title.', parent=win)
                return
            new_due = simpledialog.askstring('Edit reminder',
                'Next due time (YYYY-MM-DD HH:MM):',
                initialvalue=task['due_at'][:16].replace('T',' '), parent=win)
            if new_due is None: return
            try:
                due = datetime.strptime(new_due.strip(), '%Y-%m-%d %H:%M')
            except ValueError:
                messagebox.showerror('Invalid time', 'Use YYYY-MM-DD HH:MM.', parent=win)
                return
            repeat = simpledialog.askstring('Edit reminder', 'Repeat: none / daily / weekly',
                                           initialvalue=task['repeat'], parent=win)
            if repeat is None: return
            if repeat.strip().lower() not in ('none','daily','weekly'):
                messagebox.showerror('Invalid repeat', 'Choose none, daily or weekly.', parent=win)
                return
            def change(current):
                for item in current:
                    if item['id'] == task['id']:
                        item.update(title=new_title.strip()[:160],
                            due_at=due.strftime('%Y-%m-%dT%H:%M:%S'),
                            repeat=repeat.strip().lower(), enabled=True)
                return current
            change_reminders(change)
            redraw(task['id'])
        def toggle():
            task = selected()
            if not task: return
            def change(current):
                for item in current:
                    if item['id'] == task['id']:
                        item['enabled'] = not item['enabled']
                return current
            change_reminders(change)
            redraw(task['id'])
        def delete():
            task = selected()
            if not task: return
            if not messagebox.askyesno('Delete reminder?', f'Delete "{task["title"]}"?', parent=win): return
            change_reminders(lambda current: [t for t in current if t['id'] != task['id']])
        bar = self.tk.Frame(win, bg='#121523')
        bar.pack(fill='x', padx=15, pady=(0, 13))
        for text, command in [('Add from text',create),('Edit',edit),('Pause/Resume',toggle),
                              ('Delete',delete),('Refresh',redraw),('Task checklist',self.show_tasks)]:
            self.theme.button(bar, text=text, command=command).pack(side='left', padx=(0,7))
        self.theme.button(bar, text='Close', command=win.destroy).pack(side='right')
        natural.bind('<Return>', lambda event: create())
        lb.bind('<Double-Button-1>', lambda event: edit())
        redraw()
        def refresh_reminders():
            current = sorted(clean_reminders(self.state.get('reminders', [])),
                             key=lambda item: (not item['enabled'], item['due_at'], item['title']))
            if current != visible:
                item = selected()
                redraw(item['id'] if item else None)
            timer['id'] = win.after(1000, refresh_reminders)
        timer = {'id': win.after(1000, refresh_reminders)}
        win.bind('<Destroy>', lambda e: win.after_cancel(timer['id']) if e.widget == win else None, add='+')

    def show_settings(self):
        from tkinter import ttk
        from khonshu_features import COFFEE_OPTIONS
        win = self._window('settings', 'Khonshu | Settings', '700x570')
        if win is None:
            return
        tk = self.tk
        bg, fg = '#121523', '#efe7da'
        tk.Label(win, text='THEBES SETTINGS', bg=bg, fg='#d8c7a3', font=('Segoe UI',15,'bold')).pack(anchor='w', padx=16, pady=(12,6))
        book = ttk.Notebook(win)
        book.pack(fill='both', expand=True, padx=16, pady=8)
        tabs={}
        for name in ('Appearance','Moon Shade','Chat & Oracle','Notifications','Audio','Data'):
            frame=tk.Frame(book,bg=bg); book.add(frame,text=name); tabs[name]=frame
        pending_save={'id':None}
        def send_settings():
            pending_save['id']=None
            self._save()
            self.pet_commands.put(('settings',{k:self.state.get(k,v) for k,v in {'pet_scale':100,'pet_opacity':100,'pet_motion':'float','pet_facing':'auto','pet_topmost':True}.items()}))
        def schedule_settings():
            if pending_save['id'] is not None:
                win.after_cancel(pending_save['id'])
            pending_save['id'] = win.after(100, send_settings)
        def change(key,value):
            with self.state_lock:
                self.state[key]=value
            if key=='english_style': self.brain.english_style=value
            if key in ('startup_volume','blip_volume','startup_sound_enabled','text_blips_enabled'): self.update_audio()
            schedule_settings()
        def close_settings():
            if pending_save['id'] is not None:
                win.after_cancel(pending_save['id']); send_settings()
            win.destroy()
        win.protocol('WM_DELETE_WINDOW',close_settings)
        win.bind('<<ClosePanel>>', lambda event:close_settings())
        def heading(frame,text):
            tk.Label(frame,text=text,bg=bg,fg='#d8c7a3',font=('Segoe UI',11,'bold')).pack(anchor='w',padx=16,pady=(13,4))
        def note(frame,text):
            tk.Label(frame,text=text,bg=bg,fg='#b5b7c7',wraplength=590,justify='left').pack(anchor='w',padx=16,pady=(3,5))
        def check(frame,key,text,default=True):
            var=tk.BooleanVar(master=win,value=self.state.get(key,default))
            tk.Checkbutton(frame,text=text,variable=var,bg=bg,fg=fg,selectcolor='#303247',activebackground=bg,activeforeground=fg,command=lambda:change(key,bool(var.get()))).pack(anchor='w',padx=16,pady=3)
        def radio(frame,key,options,default):
            var=tk.StringVar(master=win,value=self.state.get(key,default))
            for val,label in options:
                tk.Radiobutton(frame,text=label,value=val,variable=var,bg=bg,fg=fg,selectcolor='#303247',activebackground=bg,activeforeground=fg,command=lambda:change(key,var.get())).pack(anchor='w',padx=16)
        def slider(frame,key,label,low,high,default):
            tk.Label(frame,text=label,bg=bg,fg=fg).pack(anchor='w',padx=16,pady=(8,0))
            sc=tk.Scale(frame,from_=low,to=high,orient='horizontal',bg=bg,fg=fg,highlightthickness=0,length=430,command=lambda v:change(key,int(float(v))))
            sc.set(clamp_setting(self.state.get(key),low,high,default)); sc.pack(anchor='w',padx=16)
        f=tabs['Appearance']; heading(f,'Moon Theatre'); note(f,'The approved temple and character artwork remain unchanged.'); check(f,'main_motion','Animate Khonshu in the main theatre'); check(f,'burn_animation','Papyrus completion animation'); check(f,'papyrus_tasks','Papyrus colours for task list'); slider(f,'background_brightness','Background brightness (%)',25,100,68); note(f,'Task list appearance updates when reopened.'); self.theme.button(f,text='Moon Bazaar · Cosmetics…',command=self.show_bazaar).pack(anchor='w',padx=16,pady=8)
        f=tabs['Moon Shade']; slider(f,'pet_scale','Character size (%)',35,100,100); slider(f,'pet_opacity','Window opacity (%)',10,100,100)
        heading(f,'Movement'); radio(f,'pet_motion',[('float','Gentle float'), ('dynamic','Dynamic · pauses & drifting'), ('still', 'Still · no bobbing')],'float')
        heading(f,'Orientation'); radio(f,'pet_facing',[('auto','Automatic · face screen centre'),('left','Always face left'),('right','Always face right')],'auto'); check(f,'pet_topmost','Always on top')
        f=tabs['Chat & Oracle']; heading(f,'Dialogue style'); radio(f,'english_style',[('plain','Plain English · easier to understand'),('mythic','Mythic English · theatrical')],'plain'); heading(f,'Daily Oracle language'); radio(f,'oracle_language',[('en','English'),('tr','Türkçe')],'en'); note(f,'Chat language is English in this build. Reply length adapts to the question. Oracle remains one claim per day.')
        f=tabs['Notifications']; heading(f,'General notifications'); note(f,'-1 = random 15–30 min; 0 = off; positive = custom minutes. Tasks and coffee are independent.')
        def general():
            n=self.theme.askinteger('General notifications','Interval in minutes (-1 random, 0 off)',parent=win,initialvalue=self.state.get('general_notification_minutes',-1),minvalue=-1,maxvalue=43200)
            if n is not None: change('general_notification_minutes',n); general_label.configure(text=f'Current: {n} min')
        general_label=tk.Label(f,text=f"Current: {self.state.get('general_notification_minutes',-1)} min",bg=bg,fg=fg); general_label.pack(anchor='w',padx=16)
        self.theme.button(f,text='Set general interval…',command=general).pack(anchor='w',padx=16,pady=6)
        heading(f,'Coffee reminders'); coffee=tk.StringVar(master=win,value=str(self.state.get('coffee_minutes',30))); combo=ttk.Combobox(f,textvariable=coffee,values=tuple(str(n) for n in COFFEE_OPTIONS),state='readonly',width=12); combo.pack(anchor='w',padx=16)
        def coffee_change(event):
            n=int(coffee.get()); change('coffee_minutes',n)
            if n: change('coffee_last_minutes',n)
        combo.bind('<<ComboboxSelected>>',coffee_change); note(f,'0 = off. Individual task intervals and scheduled alarms are managed in Duties.'); self.theme.button(f,text='Open Moon Duties…',command=self.show_tasks).pack(anchor='w',padx=16,pady=5)
        f=tabs['Audio']; heading(f,'Sound effects'); check(f,'startup_sound_enabled','Opening sound'); slider(f,'startup_volume','Opening volume (%)',0,100,35); self.theme.button(f,text='Preview opening',command=lambda:self.update_audio('startup')).pack(anchor='w',padx=16); check(f,'text_blips_enabled','Dialogue typing effects'); slider(f,'blip_volume','Dialogue volume (%)',0,100,55); self.theme.button(f,text='Preview dialogue',command=lambda:self.update_audio('blip')).pack(anchor='w',padx=16)
        f=tabs['Data']; heading(f,'Local data'); note(f,'Saved facts, chat archive and task data remain on this computer.'); self.theme.button(f,text='Chat history…',command=self.show_history).pack(anchor='w',padx=16,pady=5); self.theme.button(f,text='Saved notes…',command=self.show_notes).pack(anchor='w',padx=16,pady=5)
        def reset_progress():
            if not self.theme.askyesno('Reset progress?', 'Reset counters? Saved facts, chat archive and tasks remain.',parent=win): return
            with self.state_lock:
                for key in ('devotion','discipline','annoyance','prayers','judgments','notifications','coffee_breaks','choices','chats','blessings'): self.state[key]=0
                self.save_state()
            self.theme.showinfo('Progress reset','Counters are now zero.',parent=win)
        self.theme.button(f,text='Reset Progress...',command=reset_progress).pack(anchor='w',padx=16,pady=5)
        self.theme.button(win,text='Close',command=close_settings).pack(anchor='e',padx=16,pady=(0,12))

    def show_audio(self):
        win = self._window('audio', 'Khonshu | Audio Effects', '500x365')
        if win is None:
            return
        tk = self.tk
        bg, fg = '#121523', '#efe7da'
        tk.Label(win, text='AUDIO EFFECTS', bg=bg, fg='#d8c7a3',
                 font=('Segoe UI',13,'bold')).pack(anchor='w', padx=16, pady=(16,8))
        tk.Label(win, text='Adjust the opening sound and dialogue blips separately.', bg=bg, fg='#b5b7c7').pack(anchor='w', padx=16)
        pending = {'id': None}
        def flush():
            pending['id'] = None
            self._save()
        def schedule():
            if pending['id'] is not None:
                win.after_cancel(pending['id'])
            pending['id'] = win.after(150, flush)
        def set_value(key, value):
            with self.state_lock:
                self.state[key] = value
            self.update_audio()
            schedule()
        def close():
            if pending['id'] is not None:
                win.after_cancel(pending['id'])
                flush()
            win.destroy()
        win.protocol('WM_DELETE_WINDOW', close)
        win.bind('<<ClosePanel>>', lambda event: close())
        for flag, key, label, preview, default in [
            ('startup_sound_enabled','startup_volume','Opening sound','startup',35),
            ('text_blips_enabled','blip_volume','Dialogue typing effects','blip',55)]:
            row = tk.Frame(win, bg=bg)
            row.pack(fill='x', padx=16, pady=(12,0))
            enabled = tk.BooleanVar(master=win, value=self.state.get(flag,True))
            tk.Checkbutton(row, text=label, variable=enabled, bg=bg, fg=fg, selectcolor='#303247',
                           activebackground=bg, activeforeground=fg,
                           command=lambda f=flag,v=enabled: set_value(f,bool(v.get()))).pack(side='left')
            self.theme.button(row, text='Preview', command=lambda p=preview: self.update_audio(p)).pack(side='right')
            slider = tk.Scale(win, from_=0,to=100,orient='horizontal', bg=bg,fg=fg,
                              highlightthickness=0,length=410, label='Volume (%)',
                              command=lambda v,k=key: set_value(k,int(float(v))))
            slider.set(clamp_setting(self.state.get(key),0,100,default))
            slider.pack(anchor='w', padx=16)
        tk.Label(win, text='0% = silent. Settings are saved locally.', bg=bg, fg='#b5b7c7').pack(anchor='w', padx=16, pady=8)
        self.theme.button(win,text='Close',command=close).pack(anchor='e', padx=16,pady=(0,12))

    def show_oracle(self, claim, heading, footer):
        from khonshu_oracle import clean_oracle_claim
        claim = clean_oracle_claim(claim)
        if not claim:
            return
        # Reopen on a new date or if the user requests the already claimed quote.
        old = self.windows.get('oracle')
        if old is not None and old.winfo_exists():
            old.destroy()
        win = self._window('oracle', 'Khonshu | Daily Oracle', '540x310')
        if win is None:
            return
        tk = self.tk
        tk.Label(win, text=heading, bg='#121523', fg='#d8c7a3', font=('Segoe UI', 13, 'bold')).pack(pady=(17, 5))
        tk.Label(win, text=claim['day'] + '  ·  0/1', bg='#121523', fg='#b5b7c7').pack()
        paper_bg,paper_fg,edge,mark=paper_style(self.state.get('treasury')) if slots(self.state.get('treasury')).get('papyrus') else ('#1c2031','#efe7da','#73654f','')
        card = tk.Frame(win, bg=paper_bg, highlightthickness=1, highlightbackground=edge, padx=20, pady=18)
        card.pack(fill='both', expand=True, padx=18, pady=14)
        if mark:
            from PIL import Image,ImageTk
            card.seal=ImageTk.PhotoImage(Image.open(ASSETS/(mark+'_seal.png')),master=win)
            tk.Label(card,image=card.seal,bg=paper_bg).pack()
        tk.Label(card, text=claim['text'], wraplength=420, bg=paper_bg, fg=paper_fg, font=('Georgia', 15), justify='center').pack(expand=True)
        if footer.strip():
            tk.Label(win, text=footer.strip(), bg='#121523', fg='#b5b7c7', wraplength=430).pack(pady=(0, 5))
        self.theme.button(win, text='Close', command=win.destroy).pack(anchor='e', padx=18, pady=(0, 12))
