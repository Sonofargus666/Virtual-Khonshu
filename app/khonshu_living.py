"""Fictional actor-only mood and non-punitive ritual reactions."""
import random,time,math
MOODS=('PLEASED','WATCHING','AMUSED','IRRITATED','WRATHFUL')
WEIGHTS=((25,35,15,20,5),(15,30,15,30,10),(5,20,15,40,20),(0,10,10,45,35))
DURATIONS={'PLEASED':300,'WATCHING':0,'AMUSED':180,'JUDGMENTAL':120,'IRRITATED':120,'WRATHFUL':30,'WEARY':300,'CONTEMPLATIVE':240}
SPEED={'WATCHING':55,'PLEASED':45,'AMUSED':40,'JUDGMENTAL':65,'IRRITATED':35,'WRATHFUL':25,'WEARY':85,'CONTEMPLATIVE':75}
COLORS={'WATCHING':(181,161,125),'PLEASED':(229,193,122),'AMUSED':(164,187,166),'JUDGMENTAL':(173,148,200),'IRRITATED':(206,149,101),'WRATHFUL':(206,102,102),'WEARY':(140,151,176),'CONTEMPLATIVE':(170,161,208)}
LINES={'PLEASED':'An acceptable offering.','WATCHING':'The offering is received.','AMUSED':'How delightfully ceremonial.','IRRITATED':'Another offering? The altar is quite full.','WRATHFUL':'ENOUGH! The altar has its limits.'}
class LivingActor:
    def __init__(self,clock=time.monotonic,rng=None):
        self.clock=clock;self.rng=rng or random.Random();self.level=0.;self.mood='WATCHING';self.until=0.;self.last=clock();self.last_pray=-1e9;self.last_click=-1e9;self.last_wrath=-1e9;self.idle_at=self.last+60;self.idle_name='Normal Idle';self.idle_since=self.last;self.idle_until=self.last;self.lunar_phase=''
    def set_lunar_phase(self, phase):
        self.lunar_phase=phase
    def tick(self,now=None,quiet=False):
        now=self.clock() if now is None else now;self.level=max(0,self.level-max(0,now-self.last)/6);self.last=now
        if self.until and now>=self.until:
            self.set('IRRITATED' if self.mood=='WRATHFUL' else 'WATCHING',now)
        if now>=self.idle_at:
            self.idle_at=now+self.rng.uniform(60,120) if self.lunar_phase=='New Moon' else now+self.rng.uniform(30,90)
            if not quiet:
                self.idle_name=self.rng.choices(('Normal Idle','Looking Around','Cloak Adjustment','Staff Inspection','Moon Gazing','Head Tilt','Lunar Aura'),weights=(65,10,6,6,6,6,1) if self.lunar_phase=='New Moon' else (45,20,10,10,8,5,2),k=1)[0];self.idle_since=now;self.idle_until=now+2.4
                if self.mood=='WATCHING' and (self.lunar_phase=='New Moon' or self.idle_name in ('Moon Gazing','Head Tilt')):
                    self.set('CONTEMPLATIVE',now)
                elif self.mood=='WATCHING' and self.rng.random()<.08:self.set('WEARY',now)
        return self.mood
    def set(self,mood,now=None):
        now=self.clock() if now is None else now;self.mood=mood;self.until=now+DURATIONS[mood] if DURATIONS[mood] else 0
    def disturb(self,amount):self.level=min(100,self.level+amount)
    def pray(self):
        now=self.clock();self.tick(now)
        if now-self.last_pray<3:self.disturb(10)
        self.last_pray=now
        mood=self.rng.choices(MOODS,weights=WEIGHTS[min(3,int(self.level//25))],k=1)[0]
        self.set(mood,now);return mood,LINES[mood]
    def click(self):
        now=self.clock();self.tick(now)
        if now-self.last_click<.65:
            self.disturb(5)
            if self.level>=25:
                mood=self.rng.choices(MOODS,weights=WEIGHTS[min(3,int(self.level//25))],k=1)[0]
                if mood in ('IRRITATED','WRATHFUL'):self.set(mood,now)
        self.last_click=now;return self.mood
    def render_motion(self,now=None):
        # Conservative whole-sprite motion only; detailed limb sprites remain art-locked.
        now=self.clock() if now is None else now
        if self.idle_since<=now<self.idle_until and self.idle_name!='Normal Idle':
            pulse=math.sin(math.pi*(now-self.idle_since)/(self.idle_until-self.idle_since))
            return (2*pulse if self.idle_name in ('Looking Around','Head Tilt','Moon Gazing','Staff Inspection') else 0, round(3*pulse), self.idle_name=='Lunar Aura')
        return (0,0,False)
    def strike_allowed(self):
        now=self.clock()
        if now-self.last_wrath<8:return False
        self.last_wrath=now;return True

def text_rate(mood,base=55):return 1000/max(10,SPEED.get(mood,55)*max(10,min(150,base))/55)

class PixelFont:
    """Pixel raster font with a per-font and per-render native fallback."""
    def __init__(self, pg, px=9, scale=2, bold=False):
        self.pg=pg
        self.scale=scale
        self.native=pg.font.Font(None, px*scale)
        self.native.set_bold(bold)
        self.base=None
        try:
            import sys
            if '--safe-start' not in sys.argv:
                self.base=pg.font.SysFont('consolas',px,bold=bold)
        except Exception:
            pass
    def size(self,text):
        text=str(text)
        if self.base is not None:
            try:
                w,h=self.base.size(text)
                return w*self.scale,h*self.scale
            except Exception:
                pass
        return self.native.size(text)
    def render(self,text,antialias,color):
        text=str(text)
        if not text:
            return self.pg.Surface((1,max(1,self.size('M')[1])),self.pg.SRCALPHA)
        if self.base is not None:
            try:
                surf=self.base.render(text,False,color)
                if surf.get_width()>0 and surf.get_height()>0:
                    return self.pg.transform.scale(surf,(surf.get_width()*self.scale,surf.get_height()*self.scale))
            except Exception:
                pass
        try:
            return self.native.render(text,False,color)
        except Exception:
            return self.native.render(text.encode('ascii','replace').decode('ascii'),False,color)


def readable_font(pg, family, size, bold=False):
    """Native-resolution text; never rasterize tiny glyphs and upscale them."""
    try:
        return pg.font.SysFont(family, size, bold=bold)
    except Exception:
        font = pg.font.Font(None, size)
        font.set_bold(bold)
        return font
