"""Small, independent refinements; existing art and saves remain intact."""
from math import sin, pi, cos

TUTORIAL = (
    ("Welcome to the temple", "Welcome, mortal. Talk opens a conversation. Ask questions or request help; your local AI responds here."),
    ("Your duties", "Duties (F4) keeps your tasks and reminders. Complete a task to earn Moon Shards, then spend them on optional cosmetics in Bazaar."),
    ("Make it your own", "Oracle (F5) gives a daily message; Blessing offers encouragement. Moon Shade puts me on your desktop. WATCHING shows my fictional mood. Focus runs a Pomodoro. Settings (F3) adjusts preferences."),
)

def tutorial_pending(data, origin):
    """Existing installations don't receive a new first-launch tutorial on upgrade."""
    if isinstance(data, dict) and isinstance(data.get('tutorial_seen'), bool):
        return not data['tutorial_seen']
    return not (origin == 'current' or origin.startswith('migrated from'))


def ritual_phase(kind, elapsed):
    duration = {'oracle': 1800, 'blessing': 1400}.get(kind, 0)
    if not duration or elapsed < 0 or elapsed >= duration:
        return None
    t = elapsed / duration
    return t, sin(pi*t)**2


def draw_ritual(pg, screen, kind, elapsed, anchor):
    """Draft, non-blocking effects around the locked equipped sprite, no sprite replacement."""
    phase = ritual_phase(kind, elapsed)
    if phase is None:
        return
    t, strength = phase
    layer = pg.Surface((320, 350), pg.SRCALPHA)
    # Restrained, different effects: silver/lapis oracle motes, warm blessing arcs.
    if kind == 'oracle':
        for i in range(7):
            a=2*pi*i/7 + t*1.5
            x=160+int(cos(a)*(65+18*t)); y=79+int(sin(a)*25)-int(20*t)
            alpha=int(135*strength)
            pg.draw.line(layer,(195,204,240,alpha),(x-3,y),(x+3,y),1)
            pg.draw.line(layer,(195,204,240,alpha),(x,y-3),(x,y+3),1)
        # Thin lunar orbit above the staff, never replacing the staff.
        pg.draw.arc(layer,(173,189,231,int(115*strength)),(96,44,128,55),pi*.15,pi*.92,1)
    elif kind == 'blessing':
        for i in range(3):
            radius=round(32+75*t+i*15)
            pg.draw.ellipse(layer,(231,193,116,int((105-i*22)*strength)),(160-radius,300-radius//4,radius*2,max(10,radius//2)),1)
        for i in range(6):
            x=160+int(cos(i*pi/3)*72); y=260-int(90*t)+int(sin(i*pi/3)*15)
            pg.draw.circle(layer,(242,213,158,int(150*strength)),(x,y),2)
    screen.blit(layer,anchor)
