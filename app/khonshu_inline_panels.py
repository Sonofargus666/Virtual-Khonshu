"""Small, scrollable panels inside the original theatre's dialogue area."""
from collections import deque
from datetime import datetime
from khonshu_editor import TextEditor
from khonshu_display import logical_mouse
from khonshu_typewriter import Typewriter
from khonshu_memory import clean_notes, MAX_NOTES
from khonshu_archive import clean_archive
from khonshu_scheduler import clean_reminders, parse_reminder_command, MAX_REMINDERS, DATE_FORMAT
from khonshu_cosmetics import ITEMS, ALIASES, slots, paper_style
from khonshu_treasury import clean_treasury, buy_cosmetic, equip_cosmetic, unequip_slot
from khonshu_features import COFFEE_OPTIONS
from khonshu_wallet import draw_shard_amount, format_balance
from khonshu_bazaar_cards import DESCRIPTIONS, draw_thumbnail

CATEGORIES = {'environment':'Environments','cloak':'Cloaks','staff':'Staff','adorn':'Accessories','temple':'Temple','sky':'Celestial','effect':'Effects','papyrus':'Papyrus & UI'}
SETTINGS = {
 'Appearance': [('main_motion','Main animation',True),('burn_animation','Burn animation',True),('ritual_effects','Oracle / Blessing effects',True),('papyrus_tasks','Papyrus tasks',True),('background_brightness','Background brightness',(25,100,68))],
 'Moon Shade': [('pet_scale','Size (%)',(35,100,100)),('pet_opacity','Opacity (%)',(10,100,100)),('pet_motion','Movement',['float','dynamic','still']),('pet_facing','Orientation',['auto','left','right']),('pet_topmost','Always on top',True),('pet_afk','AFK patrol',True),('pet_afk_minutes','AFK after (min)',[1,2,5,10]),('pet_afk_comments','AFK comments',True)],
 'Chat & Oracle': [('english_style','Dialogue style',['plain','mythic']),('pet_divine_temper','Divine Temper',['calm','sarcastic','unfiltered','chaos']),('oracle_language','Oracle language',['en','tr']),('text_speed','Text speed (ms)',(10,150,55)),('instant_text','Instant text',False)],
 'Notifications': [('general_notification_minutes','General minutes (-1 random, 0 off)',(-1,43200,-1)),('coffee_minutes','Coffee minutes',list(COFFEE_OPTIONS))],
 'Audio': [('startup_sound_enabled','Opening sound',True),('startup_volume','Opening volume (%)',(0,100,35)),('text_blips_enabled','Dialogue sound',True),('blip_volume','Dialogue volume (%)',(0,100,55)),('bubble_sound_enabled','Moon Shade alert',True),('bubble_volume','Alert volume (%)',(0,100,40)),('ritual_sound_enabled','Oracle / Blessing sound',True),('ritual_volume','Ritual volume (%)',(0,100,40))],
 'Data': []}

def owned(t,k):
    return k=='original' or k in t['owned'] or any(old in t['owned'] and new==k for old,new in ALIASES.items())

class NotificationFeed:
    def __init__(self):
        self.pending=deque(); self.current=None; self.until=0; self.history=deque(maxlen=100)
    def push(self,title,message):
        item=(str(title),str(message)); self.pending.append(item); self.history.append(item)
    def advance(self,now):
        if self.current is not None and now>=self.until:self.current=None
        if self.current is None and self.pending:
            self.current=self.pending.popleft(); self.until=now+8000
        return self.current
    def dismiss(self):self.current=None

class InlinePanels:
    def __init__(self,pg,state,lock,save,pet,brain,audio,coffee_changed,feed,action):
        self.pg,self.state,self.lock,self.save=pg,state,lock,save
        self.pet,self.brain,self.audio,self.coffee_changed=pet,brain,audio,coffee_changed
        self.feed,self.action=feed,action
        self.rect=pg.Rect(202,490,620,185)
        self.mode=None;self.scroll=0;self.section=0;self.selected=None;self.edit=None;self.editor=TextEditor(limit=400);self.hit=[];self.notice='';self.confirm=None;self.oracle=None;self._history_key=None;self._history_lines=[];self.oracle_writer=Typewriter(punctuation=True);self.oracle_key=None;self.slider_drag=None
    @property
    def active(self):return self.mode is not None
    def open(self,mode):
        self.close();self.mode=mode;self.scroll=0;self.section=0;self.selected=None;self.notice=''
        if mode=='history':self.scroll=10**9
        if mode=='oracle':self.oracle=None;self.oracle_key=None;self.oracle_writer.reset('')
    def close(self):
        self.mode=None;self.edit=None;self.hit=[];self.confirm=None;self.slider_drag=None;self.pg.key.stop_text_input()
    def change(self,key,value):
        with self.lock:
            self.state[key]=value
            if key=='coffee_minutes' and value:self.state['coffee_last_minutes']=value
            self.save()
        if key=='english_style':self.brain.english_style=value
        if key.startswith('pet_') or key=='treasury':self.pet.put(('settings',{key:value}))
        if key=='coffee_minutes':self.coffee_changed.set()
        if key in ('startup_volume','blip_volume','startup_sound_enabled','text_blips_enabled','bubble_sound_enabled','bubble_volume','ritual_sound_enabled','ritual_volume'):self.audio()
    def begin(self,label,value,callback):
        self.edit=(label,callback);self.editor.reset(str(value));self.editor.select_all();self.pg.key.start_text_input();self.pg.key.set_text_input_rect(self.rect)
    def cancel(self):self.edit=None;self.pg.key.stop_text_input()
    def submit(self):
        if not self.edit:return
        try:
            self.edit[1](self.editor.text.strip());self.cancel()
        except ValueError as exc:self.notice=str(exc)
    def ask(self,key,callback):
        if self.confirm==key: self.confirm=None;callback()
        else:self.confirm=key;self.notice='Click again to confirm.'
    def note(self,index,value):
        with self.lock:
            old=clean_notes(self.state.get('memory_notes',[])); new=old[:]
            if index is None:
                if len(old)>=MAX_NOTES:raise ValueError('Saved facts are full.')
                new.append(value)
            elif index<len(new):new[index]=value
            else:raise ValueError('Note changed; reopen.')
            cleaned=clean_notes(new)
            if len(cleaned)!=len(new):raise ValueError('Empty, duplicate or invalid note.')
            self.state['memory_notes']=cleaned;self.save()
        self.notice='Saved.'
    def delete_note(self,index):
        with self.lock:
            notes=clean_notes(self.state.get('memory_notes',[]))
            if index<len(notes):notes.pop(index)
            self.state['memory_notes']=notes;self.save()
        self.notice='Note deleted.'
    def reminder_edit(self,ident,key,value):
        with self.lock:
            reminders=clean_reminders(self.state.get('reminders',[])); item=next((x for x in reminders if x['id']==ident),None)
            if not item:raise ValueError('Reminder no longer exists.')
            if key=='title':
                if not value:raise ValueError('Title required.')
                item[key]=value[:160]
            elif key=='due_at':
                try:item[key]=datetime.strptime(value,'%Y-%m-%d %H:%M').strftime(DATE_FORMAT)
                except ValueError:raise ValueError('Use YYYY-MM-DD HH:MM.')
                item['enabled']=True
            elif key=='repeat':item[key]=value
            elif key=='enabled':item[key]=not item[key]
            elif key=='delete':reminders.remove(item)
            self.state['reminders']=reminders;self.save()
        self.notice='Reminder updated.'
    def add_reminder(self,value):
        cmd=parse_reminder_command(value)
        if cmd.intent!='create':raise ValueError(cmd.message or 'Try: Remind me in 30 minutes to stretch.')
        with self.lock:
            items=clean_reminders(self.state.get('reminders',[]))
            if len(items)>=MAX_REMINDERS:raise ValueError('Reminder limit reached.')
            self.state['reminders']=items+[cmd.task];self.save()
        self.notice=cmd.message
    def preview(self):
        t=clean_treasury(self.state.get('treasury'))
        if self.mode=='bazaar' and self.selected in ITEMS:
            k=self.selected; s=slots(t);s[ITEMS[k]['category']]=k
            return {**t,'owned':list(set(t['owned']+[k])),'slots':s}
        return t
    def equip(self,key):
        with self.lock:
            t=clean_treasury(self.state.get('treasury'))
            new,ok=(equip_cosmetic(t,key) if owned(t,key) else buy_cosmetic(t,key))
            if ok:self.state['treasury']=new;self.save()
        if ok:self.pet.put(('settings',{'treasury':new}));self.notice='Equipped.'
        else:self.notice='Not enough Moon Shards.'
    def unequip(self):
        with self.lock:
            new=unequip_slot(self.state.get('treasury'),list(CATEGORIES)[self.section]);self.state['treasury']=new;self.save()
        self.pet.put(('settings',{'treasury':new}));self.selected=None;self.notice='Category restored.'
    def switch(self,delta,count):self.section=(self.section+delta)%count;self.scroll=0;self.selected=None;self.cancel()
    def advance_oracle(self,dt,rate,instant):
        claim=self.oracle or self.state.get('oracle_claim',{});key=(claim.get('day'),claim.get('text'))
        if key!=self.oracle_key:self.oracle_key=key;self.oracle_writer.reset(str(claim.get('text','')),instant)
        self.oracle_writer.chars_per_second=rate
        if instant:self.oracle_writer.reveal_all()
        return self.oracle_writer.advance(dt)
    def event(self,e,clipboard_get,clipboard_set):
        p=self.pg
        if e.type==p.MOUSEWHEEL:self.scroll=max(0,self.scroll-e.y);return True
        if e.type==getattr(p,'MOUSEBUTTONUP',-1):
            if self.slider_drag:
                self.slider_drag=None;return True
        if e.type==getattr(p,'MOUSEMOTION',-1) and self.slider_drag:
            self.slider_drag(e.pos[0]);return True
        if e.type==p.MOUSEBUTTONDOWN and e.button==1:
            if self.mode=='oracle' and p.Rect(self.rect.x+12,self.rect.y+32,596,113).collidepoint(e.pos):
                self.oracle_writer.reveal_all();return True
            for rect,fn in self.hit:
                if rect.collidepoint(e.pos):fn();return True
            return self.rect.collidepoint(e.pos)
        if e.type==p.TEXTINPUT and self.edit:
            if not p.key.get_mods()&(p.KMOD_CTRL|p.KMOD_META):self.editor.insert(e.text.replace('\n',' '))
            return True
        if e.type==p.KEYDOWN and self.edit:
            k=e.key;ctrl=bool(e.mod&(p.KMOD_CTRL|p.KMOD_META))
            if k==p.K_ESCAPE:self.cancel()
            elif k in (p.K_RETURN,p.K_KP_ENTER):self.submit()
            elif ctrl and k==p.K_a:self.editor.select_all()
            elif ctrl and k==p.K_c:clipboard_set(self.editor.text)
            elif ctrl and k==p.K_v:self.editor.insert(str(clipboard_get() or '').replace('\n',' '))
            elif ctrl and k==p.K_x and self.editor.selected_all:
                if clipboard_set(self.editor.text):self.editor.cut()
            elif k==p.K_BACKSPACE:self.editor.backspace()
            elif k==p.K_DELETE:self.editor.delete()
            elif k==p.K_LEFT:self.editor.move(-1)
            elif k==p.K_RIGHT:self.editor.move(1)
            elif k==p.K_HOME:self.editor.home()
            elif k==p.K_END:self.editor.end()
            return True
        return False
    def draw(self,screen,font,tiny,render,wrap,clipboard_set):
        p=self.pg;r=self.rect;self.hit=[];gold=(207,181,136);muted=(169,167,180);white=(237,229,218)
        p.draw.rect(screen,(17,19,32),r,border_radius=5);p.draw.rect(screen,(103,91,91),r,1,border_radius=5)
        def text(s,x,y,w,color=gold,f=tiny):
            s=str(s); original=s
            while s and render(f,s,True,color).get_width()>w:s=s[:-1]
            if s!=original and len(s)>3:s=s[:-3]+'...'
            screen.blit(render(f,s,True,color),(r.x+x,r.y+y))
        def btn(x,y,w,label,fn,active=False,h=24,price=None):
            b=p.Rect(r.x+x,r.y+y,w,h);self.hit.append((b,fn));p.draw.rect(screen,(55,47,62) if active or b.collidepoint(logical_mouse(p)) else (29,29,45),b,border_radius=3);p.draw.rect(screen,(111,96,82),b,1,border_radius=3)
            t=render(tiny,label,True,gold)
            if price is not None:draw_shard_amount(p,screen,t,b.center[0],b.center[1],size=18,center=True)
            else:screen.blit(t,t.get_rect(center=b.center))
        def scroll(items,rows=3):
            self.scroll=max(0,min(self.scroll,max(0,len(items)-rows)))
            btn(530,4,34,'↑',lambda:setattr(self,'scroll',max(0,self.scroll-1)));btn(568,4,34,'↓',lambda:setattr(self,'scroll',self.scroll+1))
            return list(enumerate(items))[self.scroll:self.scroll+rows]
        def row(i,label,color=white):
            y=33+i*30;p.draw.rect(screen,(27,29,44),(r.x+9,r.y+y,r.w-18,27),border_radius=3);text(label,15,y+6,340,color,font);return y
        mode=self.mode;text({'history':'CHAT HISTORY','notes':'SAVED FACTS','settings':'SETTINGS','bazaar':'MOON BAZAAR','oracle':'DAILY ORACLE','scheduled':'TIMED REMINDERS','notifications':'NOTIFICATIONS'}.get(mode,mode),10,8,205)
        if mode=='history':
            entries=clean_archive(self.state.get('chat_archive',[])); key=tuple((e['role'],e['content']) for e in entries)
            if key!=self._history_key:
                self._history_key=key;self._history_lines=[]
                for e in entries:self._history_lines += [('YOU' if e['role']=='user' else 'KHONSHU',gold)]+[(x,white) for x in wrap(e['content'],font,585)]+[('',muted)]
            lines=self._history_lines
            btn(215,4,85,'Copy all',lambda:clipboard_set('\n\n'.join(e['role']+': '+e['content'] for e in entries)))
            btn(307,4,105,'Clear archive',lambda:self.ask('archive',lambda:self.change('chat_archive',[])))
            for i,(_, (line,c)) in enumerate(scroll(lines,6)):text(line,14,32+i*21,590,c,font)
            if not lines:text('No chat messages saved yet.',14,42,590,muted,font)
        elif mode=='notes':
            notes=clean_notes(self.state.get('memory_notes',[]));text(f'{len(notes)}/{MAX_NOTES}',185,8,80);btn(280,4,90,'+ Add',lambda:self.begin('New fact','',lambda v:self.note(None,v)))
            for i,(j,n) in enumerate(scroll(notes)):
                y=row(i,n);btn(362,y+1,130,'Edit',lambda j=j,n=n:self.begin('Edit fact',n,lambda v:self.note(j,v)));btn(500,y+1,102,'Delete',lambda j=j:self.ask(('note',j),lambda:self.delete_note(j)))
        elif mode=='settings':
            names=list(SETTINGS);name=names[self.section];btn(205,4,30,'‹',lambda:self.switch(-1,len(names)));text(name,241,8,180);btn(445,4,30,'›',lambda:self.switch(1,len(names)))
            if name=='Data':
                btn(12,35,180,'History',lambda:self.open('history'));btn(205,35,180,'Notes',lambda:self.open('notes'))
                def reset():
                    with self.lock:
                        for k in ('devotion','discipline','annoyance','prayers','judgments','notifications','coffee_breaks','choices','chats','blessings'):self.state[k]=0
                        self.save()
                    self.notice='Counters reset. Tasks and cosmetics kept.'
                btn(12,69,180,'Reset counters',lambda:self.ask('reset',reset));text('Local saves are kept.',12,105,580,muted)
            else:
                for i,(_, (key,label,spec)) in enumerate(scroll(SETTINGS[name])):
                    y=row(i,label);value=self.state.get(key,spec if isinstance(spec,bool) else spec[2] if isinstance(spec,tuple) else spec[0])
                    if isinstance(spec,bool):btn(420,y+1,182,'On' if value else 'Off',lambda k=key,v=value:self.change(k,not v),bool(value))
                    elif isinstance(spec,tuple) and key in ('pet_scale','pet_opacity','bubble_volume','blip_volume','text_speed'):
                        slider=p.Rect(r.x+385,r.y+y+2,158,24)
                        p.draw.rect(screen,(45,39,51),slider,border_radius=3)
                        x0,x1=slider.x+8,slider.right-8
                        p.draw.line(screen,gold,(x0,slider.y+12),(x1,slider.y+12),1)
                        thumb=round(x0+(x1-x0)*(float(value)-spec[0])/(spec[1]-spec[0]))
                        p.draw.rect(screen,gold,(thumb-3,slider.y+5,6,14))
                        def slide(x,k=key,ss=spec,a=x0,b=x1):
                            v=max(ss[0],min(ss[1],round(ss[0]+(x-a)/(b-a)*(ss[1]-ss[0]))))
                            if self.state.get(k)!=v:self.change(k,v)
                        def drag(fn=slide):self.slider_drag=fn;fn(logical_mouse(p)[0])
                        self.hit.append((slider,drag));text(str(value),555,y+6,48)
                    elif isinstance(spec,tuple):
                        def number(v,k=key,s=spec):
                            try:n=int(v)
                            except ValueError:raise ValueError('Enter a whole number.')
                            if not s[0]<=n<=s[1]:raise ValueError(f'Range: {s[0]}–{s[1]}')
                            self.change(k,n)
                        btn(420,y+1,182,str(value)+'  ·  Edit',lambda l=label,v=value,fn=number:self.begin(l,v,fn))
                    else:btn(420,y+1,182,str(value)+'  ›',lambda k=key,v=value,s=spec:self.change(k,s[(s.index(v)+1)%len(s)] if v in s else s[0]))
                if name=='Chat & Oracle' and not self.edit:btn(12,129,180,'Local AI setup',lambda:self.action('ai_setup'))
                if name=='Audio' and not self.edit:btn(12,129,140,'Preview opening',lambda:self.audio('startup'));btn(160,129,140,'Preview dialogue',lambda:self.audio('blip'));btn(308,129,140,'Preview alert',lambda:self.audio('bubble'));btn(12,155,140,'Preview Oracle',lambda:self.audio('oracle'));btn(160,155,140,'Preview Blessing',lambda:self.audio('blessing'))
                if name=='Notifications' and not self.edit:btn(12,129,145,'Timed reminders',lambda:self.open('scheduled'));btn(165,129,145,'Recent notices',lambda:self.open('notifications'))
                if name=='Appearance' and not self.edit:btn(12,129,145,'Moon Bazaar',lambda:self.open('bazaar'));btn(165,129,180,'Fullscreen (F11)',lambda:self.action('fullscreen'))
        elif mode=='bazaar':
            cat=list(CATEGORIES)[self.section]
            btn(200,4,30,'‹',lambda:self.switch(-1,len(CATEGORIES)));text(CATEGORIES[cat],235,8,190);btn(445,4,30,'›',lambda:self.switch(1,len(CATEGORIES)))
            t=clean_treasury(self.state.get('treasury'));items=[(k,v) for k,v in ITEMS.items() if v['category']==cat]
            for i,(_, (k,item)) in enumerate(scroll(items,2)):
                x=10+i*303;y=32;card=p.Rect(r.x+x,r.y+y,297,91)
                chosen=self.selected==k;hover=card.collidepoint(logical_mouse(p))
                p.draw.rect(screen,(42,38,53) if chosen or hover else (25,27,42),card,border_radius=4)
                p.draw.rect(screen,gold if chosen else (85,77,88),card,1,border_radius=4)
                self.hit.append((card,lambda k=k:setattr(self,'selected',k)))
                draw_thumbnail(p,screen,k,card.x+4,card.y+4)
                for j,line in enumerate(wrap(item['name'],tiny,173)[:2]):text(line,x+116,y+5+j*15,173,white,tiny)
                for j,line in enumerate(wrap(DESCRIPTIONS[k],tiny,173)[:2]):text(line,x+116,y+37+j*14,173,muted,tiny)
                if slots(t).get(cat)==k or owned(t,k):text('Equipped' if slots(t).get(cat)==k else 'Owned / free' if k=='original' else 'Owned',x+116,y+70,173,gold)
                else:draw_shard_amount(p,screen,render(tiny,format_balance(item['price']),True,muted),r.x+x+116,r.y+y+77,size=18)
            if self.selected in ITEMS:
                k=self.selected;btn(12,129,160,'Equip' if owned(t,k) else 'Buy · '+format_balance(ITEMS[k]['price']),lambda k=k:self.equip(k),price=None if owned(t,k) else ITEMS[k]['price']);btn(180,129,110,'Cancel preview',lambda:setattr(self,'selected',None))
            else:text('Select a card to preview',12,136,280,muted)
            btn(305,129,140,'Unequip category',self.unequip);btn(453,129,149,'Original look',lambda:self.ask('original',lambda:(self.equip('original'),setattr(self,'selected',None))))
            if not self.notice and not (self.selected in ITEMS and ITEMS[self.selected]['category']=='papyrus'):text(f'{self.scroll+1}–{min(self.scroll+2,len(items))} / {len(items)}  ·  Scroll for more  ·  Preview is free',12,163,595,muted)
        elif mode=='scheduled':
            items=sorted(clean_reminders(self.state.get('reminders',[])),key=lambda t:(not t['enabled'],t['due_at']));btn(215,4,145,'+ Add from text',lambda:self.begin('Reminder command','',self.add_reminder));btn(365,4,110,'Checklist',lambda:self.action('reminders'))
            if self.selected and not any(t['id']==self.selected for t in items):self.selected=None
            if self.selected:
                t=next(t for t in items if t['id']==self.selected);ident=t['id'];text(t['title'],12,35,590,white,font);text(t['due_at'][:16].replace('T',' ')+' · '+t['repeat'],12,57,590,muted)
                btn(12,80,145,'Edit title',lambda:self.begin('Title',t['title'],lambda v:self.reminder_edit(ident,'title',v)));btn(165,80,145,'Edit date / time',lambda:self.begin('YYYY-MM-DD HH:MM',t['due_at'][:16].replace('T',' '),lambda v:self.reminder_edit(ident,'due_at',v)));btn(318,80,145,'Repeat: '+t['repeat'],lambda:self.reminder_edit(ident,'repeat',['none','daily','weekly'][(['none','daily','weekly'].index(t['repeat'])+1)%3]));btn(470,80,132,'Pause' if t['enabled'] else 'Resume',lambda:self.reminder_edit(ident,'enabled',None));btn(12,109,145,'Back to list',lambda:setattr(self,'selected',None));btn(165,109,145,'Delete',lambda:self.ask(('rem',ident),lambda:self.reminder_edit(ident,'delete',None)))
            else:
                for i,(_,t) in enumerate(scroll(items)):
                    y=row(i,t['title']);text(t['due_at'][:16].replace('T',' '),350,y+6,155,muted);btn(512,y+1,90,'Edit' if t['enabled'] else 'Off / edit',lambda t=t:setattr(self,'selected',t['id']))
                if not items:text('No timed reminders. Use + Add from text.',12,40,590,muted,font)
        elif mode=='oracle':
            claim=self.oracle or self.state.get('oracle_claim',{});text(str(claim.get('day',''))+' · Read',425,8,185,muted)
            bg,fg,edge=(8,9,16),(235,216,182),(183,149,98);p.draw.rect(screen,bg,(r.x+12,r.y+32,596,113),border_radius=2);p.draw.rect(screen,edge,(r.x+12,r.y+32,596,113),2,border_radius=2)
            if self.oracle_key is None:self.advance_oracle(0,18,self.state.get('instant_text',False))
            lines=wrap(self.oracle_writer.visible_text,font,550);self.scroll=max(0,min(self.scroll,max(0,len(lines)-5)))
            for i,line in enumerate(lines[self.scroll:self.scroll+5]):text(line,25,44+i*20,550,fg,font)
            if self.oracle_writer.complete and p.time.get_ticks()%1000<500:text('◆',578,120,20,edge)
            text('Yeni söz yarın.' if claim.get('language')=='tr' else 'Same reading today · New oracle tomorrow.',12,160,420,muted);btn(463,151,145,'Replay ritual',lambda:self.action('oracle'))
        elif mode=='notifications':
            lines=[]
            for title,msg in reversed(self.feed.history):lines += [(title,gold)]+[(line,white) for line in wrap(msg,font,590)]+[('',muted)]
            for i,(_, (line,c)) in enumerate(scroll(lines,6)):text(line,12,32+i*21,590,c,font)
            if not lines:text('No recent notices.',12,40,590,muted)
        if self.edit:
            # Modal editor stays inside panel, and obscured row buttons are disabled.
            self.hit=[];p.draw.rect(screen,(17,19,32),(r.x+5,r.y+30,r.w-10,127));text(self.edit[0],12,38,590)
            field=p.Rect(r.x+12,r.y+63,596,34);p.draw.rect(screen,(32,32,49),field,border_radius=3);p.draw.rect(screen,gold,field,1,border_radius=3)
            v=self.editor.text;c=self.editor.cursor;start=0
            while start<c and render(font,v[start:c],True,gold).get_width()>570:start+=1
            text(v[start:],18,70,580,white,font)
            cx=field.x+6+render(font,v[start:c],True,white).get_width()
            if self.editor.selected_all:p.draw.rect(screen,gold,field,2)
            elif p.time.get_ticks()%1000<600:p.draw.line(screen,gold,(cx,field.y+5),(cx,field.bottom-5))
            btn(12,110,100,'Save',self.submit);btn(120,110,100,'Cancel',self.cancel)
        if mode=='bazaar' and self.selected in ITEMS and ITEMS[self.selected]['category']=='papyrus' and not self.edit:
            pb,pf,pe,_=paper_style(self.preview());p.draw.rect(screen,p.Color(pb),(r.x+12,r.y+159,596,22),border_radius=3);p.draw.rect(screen,p.Color(pe),(r.x+12,r.y+159,596,22),1,border_radius=3);text(self.notice or 'Sample duty · Review lecture notes',19,162,580,p.Color(pf))
        elif self.notice:text(self.notice,12,163,595,muted)
