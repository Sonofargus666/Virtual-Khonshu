"""Checklist in the existing Pygame dialogue area. No extra task or burn window."""
from khonshu_menace import event_line
from khonshu_tasks import clean_tasks, add_task, set_task_done, set_task_interval, set_task_schedule, MAX_INTERVAL_MINUTES
from khonshu_treasury import reward_task
from khonshu_editor import TextEditor
from khonshu_display import logical_mouse
from khonshu_cosmetics import paper_style
from khonshu_animation import duration
from datetime import date, datetime, timedelta
from khonshu_lunar_calendar import month_grid, shift_month, phase, phase_label, illumination, scheduled_on, draw_moon, lunar_effect_label

ROWS = 3

def complete_task(state, ident):
    tasks = clean_tasks(state.get('tasks', []))
    item = next((t for t in tasks if t['id'] == ident), None)
    if not item:
        return None
    state['tasks'], message = set_task_done(tasks, ident, not item['done'])
    if message is None:
        return None
    state['treasury'], earned = reward_task(state.get('treasury'), ident)
    return item['title'], earned, message

class InlineDuties:
    def __init__(self, pg, state, lock, save, notify, scheduled, notifications, pet_commands):
        self.pg, self.state, self.lock, self.save = pg, state, lock, save
        self.notify, self.scheduled, self.notifications = notify, scheduled, notifications
        self.pet_commands = pet_commands
        self.active = False
        self.calendar = False
        self.calendar_day = date.today()
        self.planned_title = None
        self.pick_day = None
        self.pick_month = None
        self.scroll = 0
        self.edit = None
        self.editor = TextEditor(limit=160)
        self.hit = []
        self.notice = 'Click a title or reminder to edit.'
        self.burn = None
        self.delete_pending = None
        self.focus_callback = None
        self.rect = pg.Rect(202, 490, 620, 185)

    def open(self, calendar=False):
        if self.edit: self.cancel_edit()
        self.active = True
        self.calendar = calendar
        if calendar: self.calendar_day = date.today()
        self.hit = []

    def close(self):
        self.active = False
        self.cancel_edit()
        self.burn = None
        self.hit = []

    def cancel_edit(self):
        self.planned_title = None
        self.pick_day = self.pick_month = None
        self.edit = None
        self.pg.key.stop_text_input()

    def begin(self, kind, ident=None, value=''):
        self.edit = (kind, ident)
        if kind in ('schedule','calendar_time'):
            now = datetime.now()
            try: when = datetime.fromisoformat(str(value))
            except ValueError: when = (now + timedelta(minutes=10)).replace(second=0,microsecond=0)
            self.pick_day = max(when.date(), now.date())
            self.pick_month = self.pick_day.replace(day=1)
            value = when.strftime('%H:%M')
            self.notice = 'Select a date, adjust the time, then Save.'
        self.editor.reset(str(value)); self.editor.select_all()
        self.pg.key.start_text_input()
        self.pg.key.set_text_input_rect(self.rect)

    def rows(self):
        with self.lock:
            tasks = clean_tasks(self.state.get('tasks', []))
        self.scroll = min(max(0, self.scroll), max(0, len(tasks)-ROWS))
        return tasks

    def mutate(self, operation):
        with self.lock:
            tasks = clean_tasks(self.state.get('tasks', []))
            self.state['tasks'], result = operation(tasks)
            saved = self.save()
        if not saved: self.notice = 'Local save deferred; will retry.'
        return result

    def submit(self):
        if not self.edit: return
        kind, ident = self.edit
        value = self.editor.text.strip()
        if kind in ('calendar_time','schedule'):
            try:
                when = datetime.combine(self.pick_day, datetime.strptime(value, '%H:%M').time())
            except (ValueError, TypeError):
                self.notice = 'Enter a valid time (HH:MM).'; return
            if when <= datetime.now():
                self.notice = 'Choose a future date and time.'; return
            if kind == 'calendar_time':
                new = self.mutate(lambda ts: add_task(ts, self.planned_title, 0, scheduled_at=when.isoformat()))
                if not new:
                    self.notice = 'Could not add duty; check date or task limit.'; return
                self.calendar_day = when.date(); self.scroll = 0; self.notice = 'Planned duty saved.'
            else:
                if not self.mutate(lambda ts: set_task_schedule(ts, ident, when.isoformat(timespec='seconds'))):
                    self.notice = 'Could not save schedule.'; return
                self.pet_commands.put(('cancel_task', ident))
                self.notice = 'Schedule saved.'
        elif kind == 'interval':
            try:
                minutes = int(value)
                if not 0 <= minutes <= MAX_INTERVAL_MINUTES: raise ValueError
            except ValueError:
                self.notice = 'Enter whole minutes: 0–43200.'; return
            self.mutate(lambda ts: set_task_interval(ts, ident, minutes))
            self.pet_commands.put(('cancel_task', ident))
            self.notice = 'Reminder updated.'
        elif not value:
            self.notice = 'Enter a task title.'; return
        elif kind in ('add','calendar_add'):
            if kind == 'calendar_add':
                now = datetime.now(); when = datetime.combine(self.calendar_day, datetime.min.time()).replace(hour=9)
                if when <= now: when = (now + timedelta(minutes=10)).replace(second=0,microsecond=0)
                self.planned_title = value
                self.begin('calendar_time', value=when.strftime('%Y-%m-%d %H:%M'))
                self.notice = 'Select a date and time. One-time reminder.'
                return
            new = self.mutate(lambda ts: add_task(ts, value))
            if new:
                self.scroll = 0; self.notice = 'Task added. Reminder on.'
            else: self.notice = 'Task limit reached.'
        elif kind == 'title':
            def change(ts):
                for t in ts:
                    if t['id'] == ident: t['title'] = ' '.join(value.split())[:160]
                return ts, None
            self.mutate(change); self.pet_commands.put(('cancel_task', ident)); self.notice = 'Task updated.'
        self.cancel_edit()

    def clear_schedule(self):
        if not self.edit or self.edit[0] != 'schedule': return
        ident = self.edit[1]
        if self.mutate(lambda ts: set_task_schedule(ts, ident, None)):
            self.pet_commands.put(('cancel_task', ident))
            self.notice = 'Schedule cleared.'
            self.cancel_edit()

    def picker_click(self, kind, value=None):
        if kind == 'pick_prev': self.pick_month = shift_month(self.pick_month,-1)
        elif kind == 'pick_next': self.pick_month = shift_month(self.pick_month,1)
        elif kind == 'pick_today': self.pick_day = date.today(); self.pick_month = self.pick_day.replace(day=1)
        elif kind == 'pick_day' and value >= date.today():
            self.pick_day = value; self.pick_month = value.replace(day=1)
        elif kind == 'pick_time': self.editor.select_all()
        elif kind == 'pick_adjust':
            try: t = datetime.strptime(self.editor.text.strip(),'%H:%M')
            except ValueError: t = datetime.strptime('09:00','%H:%M')
            self.editor.reset((t+timedelta(minutes=value)).strftime('%H:%M'))
            self.editor.select_all()
        elif kind == 'pick_clear': self.clear_schedule()
        elif kind == 'save': self.submit()
        elif kind == 'cancel': self.cancel_edit()

    def toggle(self, ident):
        # Keep task/reward updates atomic and prevent repeat rewards.
        with self.lock:
            result = complete_task(self.state, ident)
            self.save()
        self.pet_commands.put(('cancel_task', ident))
        if result:
            title, earned, message = result
            self.notice = message + (f'  +{earned} Moon Shards' if earned else '')
            if earned and self.state.get('burn_animation', True):
                self.burn = (self.pg.time.get_ticks(), title, earned)
            self.notify('KHONSHU - NEXT TASK', event_line('duty', self.state.get('pet_divine_temper')) + ' ' + self.notice)
            self.pet_commands.put(('settings', {'treasury': self.state.get('treasury', {})}))
        else:
            self.notice = 'Task reopened.'

    def move(self, ident, delta):
        def change(ts):
            i = next((i for i,t in enumerate(ts) if t['id']==ident), -1)
            j = i+delta
            if i>=0 and 0<=j<len(ts): ts[i],ts[j]=ts[j],ts[i]
            return ts,None
        self.mutate(change)

    def click(self, pos):
        for rect, kind, ident, value in self.hit:
            if not rect.collidepoint(pos): continue
            if self.edit and self.edit[0] in ('schedule','calendar_time'):
                self.picker_click(kind,value); return True
            if self.edit and kind not in ('save','cancel'):
                self.cancel_edit()
            if kind in ('add','title','interval','schedule','calendar_add'):
                if kind=='calendar_add' and self.calendar_day<date.today():
                    self.notice='Select today or a future date.'
                else: self.begin(kind,ident,value)
            elif kind=='calendar': self.calendar=True; self.calendar_day=date.today()
            elif kind=='list': self.calendar=False
            elif kind=='month_prev': self.calendar_day=shift_month(self.calendar_day,-1)
            elif kind=='month_next': self.calendar_day=shift_month(self.calendar_day,1)
            elif kind=='today': self.calendar_day=date.today()
            elif kind=='day': self.calendar_day=value
            elif kind=='calendar_task': self.calendar=False; self.begin('schedule',ident,value)
            elif kind=='save': self.submit()
            elif kind=='cancel': self.cancel_edit()
            elif kind=='check': self.toggle(ident)
            elif kind=='up': self.move(ident,-1)
            elif kind=='down': self.move(ident,1)
            elif kind=='delete':
                if self.delete_pending==ident:
                    self.mutate(lambda ts: ([t for t in ts if t['id']!=ident],None)); self.delete_pending=None; self.pet_commands.put(('cancel_task', ident)); self.notice='Task removed.'
                else:
                    self.delete_pending=ident; self.notice='Click × again to remove this task.'
            elif kind=='scheduled': self.scheduled()
            elif kind=='notifications': self.notifications()
            elif kind=='focus' and self.focus_callback:self.focus_callback(ident)
            elif kind=='prev': self.scroll=max(0,self.scroll-1)
            elif kind=='next': self.scroll+=1; self.rows()
            return True
        return self.rect.collidepoint(pos)

    def event(self, event, clipboard_get, clipboard_set):
        pg=self.pg
        if event.type==pg.MOUSEWHEEL:
            if self.pick_month is not None:
                self.pick_month=shift_month(self.pick_month,-event.y); return True
            self.scroll-=event.y; self.rows(); return True
        if event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            return self.click(event.pos)
        if event.type==pg.TEXTINPUT and self.edit:
            if not pg.key.get_mods()&(pg.KMOD_CTRL|pg.KMOD_META):
                self.editor.insert(event.text.replace('\n',' '))
            return True
        if event.type==pg.KEYDOWN and self.edit:
            key=event.key; ctrl=bool(event.mod&(pg.KMOD_CTRL|pg.KMOD_META))
            if key==pg.K_ESCAPE: self.cancel_edit()
            elif key in (pg.K_RETURN,pg.K_KP_ENTER): self.submit()
            elif ctrl and key==pg.K_a: self.editor.select_all()
            elif ctrl and key==pg.K_v: self.editor.insert(str(clipboard_get() or '').replace('\n',' '))
            elif ctrl and key==pg.K_c: clipboard_set(self.editor.text)
            elif ctrl and key==pg.K_x and self.editor.selected_all:
                if clipboard_set(self.editor.text): self.editor.cut()
            elif key==pg.K_BACKSPACE: self.editor.backspace()
            elif key==pg.K_DELETE: self.editor.delete()
            elif key==pg.K_LEFT: self.editor.move(-1)
            elif key==pg.K_RIGHT: self.editor.move(1)
            elif key==pg.K_HOME: self.editor.home()
            elif key==pg.K_END: self.editor.end()
            return True
        return False

    def draw(self, screen, font, tiny, render):
        pg=self.pg; r=self.rect; self.hit=[]
        bg=(17,19,32); gold=(207,181,136); muted=(169,167,180)
        pg.draw.rect(screen,bg,r,border_radius=5); pg.draw.rect(screen,(103,91,91),r,1,border_radius=5)
        def text(s,x,y,width,color=gold,f=tiny):
            s=str(s)
            while s and render(f,s,True,color).get_width()>width: s=s[:-1]
            screen.blit(render(f,s,True,color),(x,y))
        def button(x,y,w,h,label,kind,ident=None,value='',active=False):
            b=pg.Rect(x,y,w,h);self.hit.append((b,kind,ident,value))
            pg.draw.rect(screen,(50,44,56) if active or b.collidepoint(logical_mouse(pg)) else (29,29,45),b,border_radius=3)
            pg.draw.rect(screen,(111,96,82),b,1,border_radius=3)
            t=render(tiny,label,True,gold);screen.blit(t,t.get_rect(center=b.center))
        tasks=self.rows()
        if self.edit and self.edit[0] in ('schedule','calendar_time'):
            today=date.today(); month=self.pick_month; selected=self.pick_day
            text(month.strftime('%B %Y'),r.x+10,r.y+7,155,gold,font)
            button(r.x+172,r.y+4,32,24,'<','pick_prev');button(r.x+208,r.y+4,32,24,'>','pick_next')
            button(r.x+248,r.y+4,75,24,'Today','pick_today')
            for j,label in enumerate(('M','T','W','T','F','S','S')): text(label,r.x+28+j*47,r.y+32,22,muted)
            scheduled_days={str(t.get('scheduled_at',''))[:10] for t in tasks if not t['done']}
            for i,week in enumerate(month_grid(month)):
                for j,d in enumerate(week):
                    cell=pg.Rect(r.x+10+j*47,r.y+47+i*20,44,19)
                    enabled=d>=today
                    if enabled: self.hit.append((cell,'pick_day',None,d))
                    fill=(78,62,64) if d==selected else ((40,37,51) if enabled and cell.collidepoint(logical_mouse(pg)) else (27,27,40))
                    pg.draw.rect(screen,fill,cell,border_radius=3)
                    if d==selected or d==today: pg.draw.rect(screen,gold if d==selected else muted,cell,1,border_radius=3)
                    text(str(d.day),cell.x+4,cell.y+2,23,gold if enabled and d.month==month.month else (106,105,119))
                    if d.isoformat() in scheduled_days: pg.draw.circle(screen,(120,194,163),(cell.right-5,cell.bottom-4),2)
            pg.draw.line(screen,(83,74,80),(r.x+348,r.y+8),(r.x+348,r.y+158),1)
            text('SCHEDULE DUTY',r.x+360,r.y+7,248,gold,font)
            text(selected.strftime('%a %d %b %Y'),r.x+360,r.y+30,248,muted,font)
            text('Local time',r.x+360,r.y+53,100,muted)
            field=pg.Rect(r.x+422,r.y+48,87,28)
            pg.draw.rect(screen,(33,32,49),field,border_radius=3);pg.draw.rect(screen,gold,field,1,border_radius=3)
            self.hit.append((field,'pick_time',None,None))
            text(self.editor.text,field.x+8,field.y+5,field.w-16,gold,font)
            if self.editor.selected_all: pg.draw.rect(screen,gold,field,2,border_radius=3)
            elif pg.time.get_ticks()%1000<600:
                cx=min(field.right-5,field.x+8+render(font,self.editor.text[:self.editor.cursor],True,gold).get_width())
                pg.draw.line(screen,gold,(cx,field.y+5),(cx,field.bottom-5),1)
            button(r.x+360,r.y+81,57,24,'-1 h','pick_adjust',value=-60)
            button(r.x+422,r.y+81,57,24,'+1 h','pick_adjust',value=60)
            button(r.x+484,r.y+81,57,24,'-5 m','pick_adjust',value=-5)
            button(r.x+546,r.y+81,60,24,'+5 m','pick_adjust',value=5)
            button(r.x+360,r.y+120,78,29,'Save','save')
            button(r.x+443,r.y+120,78,29,'Cancel','cancel')
            if self.edit[0]=='schedule': button(r.x+526,r.y+120,80,29,'Clear date','pick_clear')
            text(self.notice,r.x+10,r.y+166,r.w-20,muted)
            return
        if self.calendar and not self.edit:
            day=self.calendar_day
            text(day.strftime('%B %Y'),r.x+10,r.y+7,130,gold,font)
            button(r.x+145,r.y+4,29,22,'<','month_prev');button(r.x+178,r.y+4,29,22,'>','month_next')
            button(r.x+212,r.y+4,58,22,'Today','today');button(r.x+276,r.y+4,63,22,'Duties','list')
            for col,label in enumerate(('M','T','W','T','F','S','S')): text(label,r.x+20+col*47,r.y+31,20,muted)
            scheduled_days={str(t.get('scheduled_at',''))[:10] for t in tasks if not t['done']}
            for i,week in enumerate(month_grid(day)):
                for j,d in enumerate(week):
                    b=pg.Rect(r.x+10+j*47,r.y+47+i*20,44,19)
                    self.hit.append((b,'day',None,d))
                    if d==day: pg.draw.rect(screen,(78,62,64),b,border_radius=3);pg.draw.rect(screen,gold,b,1,border_radius=3)
                    text(str(d.day),b.x+3,b.y+2,22,gold if d.month==day.month else (101,103,119))
                    draw_moon(pg,screen,b.x+31,b.y+9,phase(d),5)
                    if d.isoformat() in scheduled_days: pg.draw.circle(screen,(120,194,163),(b.right-3,b.bottom-3),2)
            text(day.strftime('%a %d %b %Y'),r.x+355,r.y+7,250,gold,font)
            text(f'{phase_label(day)} · {illumination(day):.0%} lit (approx.)',r.x+355,r.y+31,255,muted)
            button(r.x+355,r.y+50,244,23,'+ Plan duty','calendar_add')
            due=scheduled_on(tasks,day)
            for i,t in enumerate(due[:3]):
                y=r.y+78+i*22
                label=t['scheduled_at'][11:16]+'  '+t['title']+(' [done]' if t['done'] else '')
                b=pg.Rect(r.x+355,y,244,21); self.hit.append((b,'calendar_task',t['id'],t['scheduled_at'].replace('T',' ')[:16]))
                text(label,b.x+3,b.y+2,b.w-6,muted if t['done'] else gold)
            if not due: text('No scheduled duties.',r.x+355,r.y+82,245,muted)
            elif len(due)>3: text(f'+{len(due)-3} more in Duties',r.x+355,r.y+148,244,muted)
            text(lunar_effect_label(day) if day>=date.today() else 'Past date · choose today or a future date to plan a duty.',r.x+10,r.y+169,r.w-20,muted)
            return
        text(f'DUTIES  ·  {sum(t["done"] for t in tasks)}/{len(tasks)} complete',r.x+10,r.y+8,160)
        button(r.x+172,r.y+4,52,23,'+ Add','add')
        button(r.x+228,r.y+4,102,23,'Lunar calendar','calendar')
        button(r.x+334,r.y+4,96,23,'Timed alerts','scheduled')
        button(r.x+434,r.y+4,94,23,'Notifications','notifications')
        button(r.x+534,r.y+4,34,23,'↑','prev');button(r.x+573,r.y+4,34,23,'↓','next')
        if self.state.get('papyrus_tasks',True):
            pbg,pfg,edge,_=paper_style(self.state.get('treasury'))
            pbg,pfg,edge=pg.Color(pbg),pg.Color(pfg),pg.Color(edge)
        else: pbg,pfg,edge=(31,32,47),(224,218,205),(85,79,92)
        for i,t in enumerate(tasks[self.scroll:self.scroll+ROWS]):
            y=r.y+32+i*31; row=pg.Rect(r.x+9,y,r.w-18,28)
            pg.draw.rect(screen,pbg,row,border_radius=3);pg.draw.rect(screen,edge,row,1,border_radius=3)
            ident=t['id']; check=pg.Rect(row.x+7,y+6,16,16)
            pg.draw.rect(screen,pfg,check,1,border_radius=2)
            if t['done']: pg.draw.lines(screen,pfg,False,[(check.x+3,check.y+7),(check.x+7,check.y+11),(check.x+14,check.y+3)],2)
            self.hit.append((pg.Rect(row.x,y,28,28),'check',ident,None))
            title=pg.Rect(row.x+29,y,190,28);self.hit.append((title,'title',ident,t['title']))
            text(t['title'],title.x+3,y+6,title.w-6,pfg,font)
            if t['done']: pg.draw.line(screen,pfg,(title.x+3,y+14),(title.x+min(title.w-6,render(font,t['title'],True,pfg).get_width()),y+14),1)
            if self.focus_callback and not t['done']:button(row.x+222,y+2,47,24,'Focus','focus',ident)
            minutes=t['reminder_minutes']; label=f'{minutes} min' if minutes else ('Once' if t.get('scheduled_at') else 'Off')
            stamp=t.get('scheduled_at',''); date_label=stamp[5:16].replace('T',' ') if stamp else 'Set date'
            button(row.x+273,y+2,103,24,date_label,'schedule',ident,stamp.replace('T',' ')[:16])
            button(row.x+380,y+2,58,24,label,'interval',ident,minutes)
            for x,l,k in [(442,'↑','up'),(484,'↓','down'),(526,'×','delete')]:button(row.x+x,y+2,38,24,l,k,ident)
        if not tasks: text('No duties yet. Click + Add to create one.',r.x+14,r.y+48,r.w-28,muted,font)
        if self.edit:
            kind,_=self.edit; label={'add':'New task','title':'Edit title','interval':'Minutes (0=off)','schedule':'Date / time','calendar_add':'New planned duty','calendar_time':'Date / time'}[kind]
            text(label,r.x+10,r.y+133,112)
            if kind in ('schedule','calendar_time'): text('YYYY-MM-DD HH:MM · local time · 0 min = once' if kind=='calendar_time' else 'YYYY-MM-DD HH:MM · blank clears · local time · 0 min = once',r.x+10,r.y+116,r.w-20,muted)
            field=pg.Rect(r.x+124,r.y+129,340,27);pg.draw.rect(screen,(33,32,49),field,border_radius=3);pg.draw.rect(screen,gold,field,1,border_radius=3)
            value=self.editor.text; cursor=self.editor.cursor
            start=0
            while start<cursor and render(font,value[start:cursor],True,gold).get_width()>field.w-20:start+=1
            text(value[start:],field.x+6,field.y+4,field.w-12,gold,font)
            cx=field.x+6+render(font,value[start:cursor],True,gold).get_width()
            if self.editor.selected_all: pg.draw.rect(screen,gold,field,2)
            elif pg.time.get_ticks()%1000<600:pg.draw.line(screen,gold,(cx,field.y+4),(cx,field.bottom-4),1)
            button(r.x+470,r.y+129,65,27,'Save','save');button(r.x+540,r.y+129,67,27,'Cancel','cancel')
        else:
            if len(tasks)>ROWS:text(f'{self.scroll+1}–{min(len(tasks),self.scroll+ROWS)} of {len(tasks)} · wheel to scroll',r.x+10,r.y+132,r.w-20,muted)
        text(self.notice,r.x+10,r.y+163,r.w-20,muted)

    def animation(self, now):
        if not self.burn: return None
        started,title,earned=self.burn; elapsed=now-started
        if elapsed>=duration('burn')+950:
            self.burn=None; return None
        return elapsed,title,earned
