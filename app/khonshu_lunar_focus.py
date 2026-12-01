"""Shared monotonic Pomodoro timeline and approved, immutable sprite playback."""
from pathlib import Path
from functools import lru_cache
from bisect import bisect_right
import time, math, random
from PIL import Image
from khonshu_typewriter import Typewriter
from khonshu_living import text_rate
from khonshu_wardrobe import compose_cloak, cloak_key
ROOT = Path(__file__).resolve().parent / 'animations'
NAMES = ('Writing','Reading','Thinking','Sealing','Unrolling','Frustration','Resting','Lean_Back','Finish')
FILES = {name:ROOT/'focus'/'aligned'/f'{i:02d}_{name}.gif' for i,name in enumerate(NAMES,1)}
FILES['Staff_Strike']=ROOT/'staff_strike.gif'
# Desk_Scan reuses Writing frames; the original Reading GIF stays locked and unused.
FILES['Desk_Scan'] = FILES['Writing']
# Rev.04 assets are copied verbatim; legacy rest assets remain locked but unused.
FILES['Coffee_Spawn'] = ROOT/'focus'/'aligned'/'Khonshu_Coffee_Spawn_Dark_Pixel_Rev04.gif'
FILES['Scarab_Companion'] = ROOT/'focus'/'aligned'/'Khonshu_Scarab_Companion_Pixel_Rev04.gif'
BREAK_ACTORS = ('Coffee_Spawn', 'Scarab_Companion')
BREAK_HOLD_SECONDS = 8.0  # calm hold AFTER each complete approved GIF, no frame timing changes
WORK_ACTORS = ('Writing','Desk_Scan','Thinking','Sealing','Unrolling','Frustration')
WORK_WEIGHTS = (37,12,10,6,10,25)
# A shared, calm storyboard; only timing changes, never the locked GIF pixels.
# Durations per existing frame (seconds). Held poses create natural pauses.
FOCUS_TIMINGS = {
    'Writing': (1.9, .36, .43, 1.6, .36, 1.5),
    'Desk_Scan': (.26, .35, .42, 3.4, .4, .9),
    'Reading': (.6, .6, .7, 5.0, .7, 1.2),
    'Thinking': (.24, .35, .44, 2.9, .44, .5),
    'Sealing': (.32, .32, .42, .6, .32, .7),
    'Unrolling': (.32, .36, .48, .68, .36, .85),
    'Frustration': (.35, .48, .55, .7, 1.5, .9),
    'Resting': (6.0, .8, .8, 2.0, .8, 8.0),
    'Lean_Back': (6.0, .8, .8, .8, .8, 8.0),
    'Coffee_Spawn': (.25,) * 6,
    'Scarab_Companion': (.48,) * 6,
    # Approved Divine Dismissal: play forward at original cadence, then hold idle.
    'Finish': (.22, .22, .22, .22, .22, .22, .22, 1.5),
}
FOCUS_LOOPS = ('Writing', 'Resting', 'Lean_Back')

def focus_clip_duration(name):
    return sum(FOCUS_TIMINGS[name])

def focus_frame_index(name, elapsed):
    timings = FOCUS_TIMINGS[name]
    duration = sum(timings)
    elapsed = max(0., elapsed)
    if name in FOCUS_LOOPS: elapsed %= duration
    for index, seconds in enumerate(timings):
        if elapsed < seconds: return index
        elapsed -= seconds
    return len(timings)-1


def normalize_config(config=None):
    config=config if isinstance(config,dict) else {}
    def num(k,lo,hi,default):
        try:return max(lo,min(hi,int(config.get(k,default))))
        except (ValueError,TypeError,OverflowError):return default
    return {'work':num('work',1,180,25),'short':num('short',1,60,5),'long':num('long',1,120,15),'cycles':num('cycles',1,12,4),'quiet':config.get('quiet') is not False}

@lru_cache(maxsize=16)
def animation(name):
    result=[]; ends=[]; elapsed=0
    with Image.open(FILES[name]) as im:
        for i in range(im.n_frames):
            im.seek(i); result.append(im.convert('RGBA')); elapsed+=max(20,int(im.info.get('duration',200) or 200));ends.append(elapsed)
    return tuple(result),tuple(ends)

def frame_index(name,elapsed,loop=True):
    frames,ends=animation(name); ms=max(0,int(elapsed*1000)); ms=ms%ends[-1] if loop else min(ms,ends[-1]-1)
    return min(len(frames)-1,bisect_right(ends,ms))

def fit_frame(im,size):
    # Fixed transparent canvas, no deformation or per-frame scaling.
    w,h=size; s=min(w/im.width,h/im.height); return im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.NEAREST)

def oriented_focus_frame(name, index, size, facing='right', treasury=None):
    """Normalize the two locked rest clips to Writing's right-facing base.

    Flip a rendered copy only; cached source frames and GIF files stay untouched.
    """
    im = fit_frame(compose_cloak(animation(name)[0][index], name, index, treasury), size)
    if (name in BREAK_ACTORS) != (facing == 'left'):
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

class LunarFocus:
    def __init__(self,config=None,clock=time.monotonic,rng=None):
        self.config=normalize_config(config);self.clock=clock;self.rng=rng or random.Random();self.phase='setup';self.cycle=0;self.completed=0;self.work_seconds=0.;self.deadline=None;self.paused=None;self.task_id=None;self.task_title='';self.actor='Writing';self.actor_since=clock();self.actor_until=0.;self.actor_paused_at=None;self.phase_since=clock();self.events=[]
    @property
    def active(self):return self.phase in ('focus','break','long_break')
    @property
    def quiet(self):return self.phase=='focus' and self.config['quiet'] and self.paused is None
    def phase_duration(self):return 60*self.config[{'focus':'work','break':'short','long_break':'long'}.get(self.phase,'work')]
    def remaining(self,now=None):
        now=self.clock() if now is None else now
        if self.paused is not None:return max(0,self.paused)
        if self.deadline is None:return self.phase_duration() if self.phase=='setup' else 0
        return max(0,self.deadline-now)
    def _enter(self,phase,now):
        self.phase=phase;self.phase_since=now;self.paused=None;self.deadline=now+self.phase_duration() if self.active else None
        self.actor_paused_at=None
        self._set_actor({'focus':'Writing','break':BREAK_ACTORS[0],'long_break':BREAK_ACTORS[0],'finish':'Finish','setup':'Writing'}[phase],now)
        self.events.append(phase)
    def _set_actor(self,name,now):
        self.actor=name;self.actor_since=now
        # Each looping action ends at a complete cycle, not halfway through a gesture.
        cycles=self.rng.randint(8,10) if name=='Writing' else self.rng.randint(1,2) if name in ('Resting','Lean_Back') else 1
        self.actor_until=now+cycles*focus_clip_duration(name)+(BREAK_HOLD_SECONDS if name in BREAK_ACTORS else 0.)
    def actor_elapsed(self,now=None):
        now=self.clock() if now is None else now
        return max(0.,(self.actor_paused_at if self.actor_paused_at is not None else now)-self.actor_since)
    def frozen_elapsed(self):
        return self.actor_elapsed() if self.actor_paused_at is not None else None
    def start(self,now=None):
        if self.active:return False
        now=self.clock() if now is None else now;self.cycle=1;self.completed=0;self.work_seconds=0;self._enter('focus',now);return True
    def toggle_pause(self,now=None):
        if not self.active:return
        now=self.clock() if now is None else now
        if self.paused is None:
            self.paused=self.remaining(now);self.deadline=None;self.actor_paused_at=now
        else:
            self.deadline=now+self.paused;self.paused=None
            shift=now-self.actor_paused_at;self.actor_since+=shift;self.actor_until+=shift;self.actor_paused_at=None
    def _advance(self,now):
        if self.phase=='focus':
            self.completed+=1;self.work_seconds+=self.phase_duration();self._enter('long_break' if self.cycle==self.config['cycles'] else 'break',now)
        elif self.phase=='break':self.cycle+=1;self._enter('focus',now)
        elif self.phase=='long_break':self._enter('finish',now)
    def tick(self,now=None):
        now=self.clock() if now is None else now
        if self.active and self.paused is None and self.deadline is not None and now>=self.deadline:
            # Do not fast-forward several work periods after a suspended computer.
            self._advance(now)
        if self.active and self.paused is None and now>=self.actor_until:
            if self.phase=='focus':
                # Only roll after a full writing block. Every gesture returns to writing.
                # 25% is the chance per roll, not percentage of screen time.
                # Approved preview flows directly from sealing into unrolling.
                name=self.rng.choices(WORK_ACTORS,weights=WORK_WEIGHTS,k=1)[0] if self.actor=='Writing' else 'Unrolling' if self.actor=='Sealing' else 'Writing'
            else:
                name=BREAK_ACTORS[1] if self.actor==BREAK_ACTORS[0] else BREAK_ACTORS[0]
            self._set_actor(name,now)
        return self.phase
    def skip_break(self,now=None):
        if self.phase in ('break','long_break'):self._advance(self.clock() if now is None else now)
    def stop(self,now=None):
        if self.phase=='focus':self.work_seconds+=max(0,self.phase_duration()-self.remaining(now))
        self._enter('finish' if self.completed or self.work_seconds>0 else 'setup',self.clock() if now is None else now)
    def reset(self):self._enter('setup',self.clock());self.completed=0;self.cycle=0;self.work_seconds=0
    def pet_state(self):
        return (self.actor,self.actor_since,self.phase,self.frozen_elapsed()) if self.active or self.phase=='finish' and self.clock()-self.phase_since<focus_clip_duration('Finish') else None
    def pop_events(self):events,self.events=self.events,[];return events

class FocusPanel:
    """In-window Focus UI; no extra desktop widget or timer."""
    def __init__(self,pg,session,state,save,lock):
        self.pg=pg;self.session=session;self.state=state;self.save=save;self.lock=lock;self.visible=False;self.hit=[];self.surfaces={};self.edit=None;self.edit_text='';self.last_line=None;self.writer=Typewriter(punctuation=True);self.last_draw=None;self.replace_entry=False;self.pending_glyphs=0
    def open(self):self.visible=True;self.hit=[]
    def close(self):self.visible=False;self.hit=[];self.edit=None;self.pg.key.stop_text_input()
    def change(self,key,value):
        if self.session.active:return
        self.session.config=normalize_config({**self.session.config,key:value})
        with self.lock:self.state['focus_config']=self.session.config.copy();self.save()
    def task_next(self):
        tasks=[(None,'No linked duty')]+[(t['id'],t['title']) for t in self.state.get('tasks',[]) if not t.get('done')]
        ids=[x[0] for x in tasks];i=(ids.index(self.session.task_id)+1)%len(ids) if self.session.task_id in ids else 0
        self.session.task_id,self.session.task_title=tasks[i]
    def link(self,ident):
        if not self.session.active:
            self.session.task_id=ident;self.session.task_title=next((t['title'] for t in self.state.get('tasks',[]) if t['id']==ident),'')
    def begin_edit(self,key):
        self.edit=key;self.edit_text=str(self.session.config[key]);self.replace_entry=True;self.pg.key.start_text_input()
    def event(self,e):
        p=self.pg
        if self.edit:
            if e.type==p.TEXTINPUT:
                digits=''.join(c for c in e.text if c.isdigit());self.edit_text=((('' if self.replace_entry else self.edit_text)+digits)[:3]);self.replace_entry=False;return True
            if e.type==p.KEYDOWN:
                if e.key in (p.K_RETURN,p.K_KP_ENTER):self.change(self.edit,self.edit_text);self.edit=None;p.key.stop_text_input()
                elif e.key==p.K_BACKSPACE:self.edit_text='' if self.replace_entry else self.edit_text[:-1];self.replace_entry=False
                elif e.key==p.K_ESCAPE:self.edit=None;p.key.stop_text_input()
                return True
        if e.type==p.MOUSEBUTTONDOWN and e.button==1:
            if p.Rect(118,478,788,67).collidepoint(e.pos):self.writer.reveal_all();return True
            for r,fn in self.hit:
                if r.collidepoint(e.pos):fn();return True
            return 108<=e.pos[1]<690
        if e.type==p.KEYDOWN and e.key==p.K_ESCAPE:self.close();return True
        return False
    def surface(self,name,elapsed):
        index=focus_frame_index(name,elapsed)
        treasury=self.state.get("treasury",{})
        key=(name,index,cloak_key(treasury))
        if key not in self.surfaces:
            if len(self.surfaces)>=128:self.surfaces.clear()
            im=oriented_focus_frame(name,index,(310,310),treasury=treasury);self.surfaces[key]=self.pg.image.fromstring(im.tobytes(),im.size,'RGBA').convert_alpha()
        return self.surfaces[key]
    def draw(self,screen,font,small,render):
        p=self.pg;s=self.session;self.hit=[];gold=(211,181,125);cream=(238,219,183);muted=(159,145,124);bg=(10,11,21);now=s.clock()
        def txt(text,x,y,ft=small,col=cream,center=False):
            z=render(ft,str(text),True,col);screen.blit(z,z.get_rect(center=(x,y)) if center else (x,y))
        def btn(label,x,y,w,fn,h=32):
            r=p.Rect(x,y,w,h);self.hit.append((r,fn));p.draw.rect(screen,(35,30,45),r);p.draw.rect(screen,gold,r,1);txt(label,r.centerx,r.centery,small,cream,True)
        r=p.Rect(102,120,820,558);p.draw.rect(screen,bg,r);p.draw.rect(screen,gold,r,2)
        txt('LUNAR FOCUS',122,133,font,gold)
        btn('Temple',803,128,106,self.close,28)
        # Separate sprite and timer areas; every image is aspect-fitted.
        name=s.actor;im=self.surface(name,s.actor_elapsed(now));screen.blit(im,im.get_rect(midbottom=(326,474)))
        cx,cy,rad=718,310,116;p.draw.circle(screen,(23,22,35),(cx,cy),rad);p.draw.circle(screen,(97,76,52),(cx,cy),rad,2)
        remain=s.remaining(now);total=s.phase_duration();progress=0 if s.phase=='setup' else 1 if s.phase=='finish' else 1-remain/total
        for i in range(60):
            a=(i/60-.25)*2*math.pi;co,si=math.cos(a),math.sin(a);p.draw.line(screen,gold if i/60<progress or s.phase=='setup' else (77,62,55),(round(cx+co*105),round(cy+si*105)),(round(cx+co*112),round(cy+si*112)),3)
        p.draw.circle(screen,gold,(cx-3,cy-70),16);p.draw.circle(screen,(23,22,35),(cx+5,cy-75),15)
        label='PAUSED' if s.paused is not None else {'setup':'PREPARE','focus':'FOCUS','break':'REST','long_break':'LONG BREAK','finish':'COMPLETE'}[s.phase]
        txt(label,cx,cy-37,small,gold,True);seconds=math.ceil(remain)
        if not hasattr(self,'timer_font'):
            from khonshu_living import readable_font
            self.timer_font=readable_font(p,"consolas",40,True)
        txt(f'{seconds//60:02d}:{seconds%60:02d}',cx,cy,self.timer_font,cream,True)
        txt(f'CYCLE {max(1,s.cycle)} / {s.config["cycles"]}',cx,cy+32,small,muted,True)
        for i in range(s.config['cycles']):
            x=cx+(i-(s.config['cycles']-1)/2)*14;y=cy+58;p.draw.polygon(screen,gold,[(x,y-4),(x+4,y),(x,y+4),(x-4,y)],0 if i<s.completed else 1)
        line={'setup':'The night awaits. What shall we accomplish?','focus':'I have scrolls to attend to.','break':'The scrolls can wait.','long_break':'A longer respite.','finish':'The work is done.'}[s.phase]
        if s.actor=='Frustration' and s.phase=='focus':line='Even gods tire of paperwork.'
        if s.paused is not None:line='We shall continue later.'
        if line!=self.last_line:self.last_line=line;self.writer.reset(line,instant=self.state.get('instant_text',False));self.last_draw=now
        self.writer.chars_per_second=text_rate('WATCHING',self.state.get('text_speed',55))
        if self.state.get('instant_text'):self.writer.reveal_all()
        _,self.pending_glyphs=self.writer.advance(now-self.last_draw if self.last_draw is not None else 0);self.last_draw=now
        p.draw.rect(screen,(8,9,16),(118,478,788,67));p.draw.rect(screen,gold,(118,478,788,67),2);txt('KHONSHU  /  '+label,130,485,small,gold);txt(self.writer.visible_text,130,510,small,cream)
        if self.writer.complete and int(now*2)%2==0:p.draw.polygon(screen,gold,[(891,527),(895,531),(891,535),(887,531)])
        if s.phase=='setup':
            for i,(k,label) in enumerate((('work','Focus'),('short','Short break'),('long','Long break'),('cycles','Cycles'))):
                x=122+i*195;txt(label,x,552,small,muted);btn(str(s.config[k])+(' min' if k!='cycles' else ''),x,573,173,lambda k=k:self.begin_edit(k),30)
            btn(('Silent: On' if s.config['quiet'] else 'Silent: Off'),122,612,145,lambda:self.change('quiet',not s.config['quiet']))
            title=s.task_title or 'No linked duty';btn(title[:34],276,612,385,self.task_next);btn('BEGIN FOCUS',671,612,235,s.start)
        elif s.active:
            btn('Resume' if s.paused is not None else 'Pause',122,571,190,s.toggle_pause);btn('End session',322,571,190,s.stop)
            if s.phase!='focus':btn('Skip break',522,571,190,s.skip_break)
            txt((s.task_title or 'No linked duty')[:75],124,622,small,muted)
        else:
            txt(f'Completed {s.completed}/{s.config["cycles"]}  /  Focus time {int(s.work_seconds)//60} min',128,566,small,cream);btn('New session',122,611,220,s.reset);btn('Return to Temple',352,611,235,self.close)
        if self.edit:
            p.draw.rect(screen,bg,(320,253,385,105));p.draw.rect(screen,gold,(320,253,385,105),2);txt('Enter minutes / cycles, then Enter',335,265,small);txt(self.edit_text+'_',335,303,font,gold)
