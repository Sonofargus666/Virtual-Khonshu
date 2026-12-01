"""Offline approximate lunar phases and calendar grid; no network required."""
from datetime import date, datetime, timezone
import calendar
import math

EPOCH = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
SYNODIC_DAYS = 29.530588853
PHASES = ('New Moon','Waxing Crescent','First Quarter','Waxing Gibbous','Full Moon','Waning Gibbous','Last Quarter','Waning Crescent')

def phase(day):
    # Mean lunation, evaluated at local noon (converted to UTC).
    # The actual lunar orbit is nonuniform: this is approximate, not an ephemeris.
    instant = datetime(day.year, day.month, day.day, 12).astimezone(timezone.utc)
    return ((instant-EPOCH).total_seconds()/86400/SYNODIC_DAYS) % 1

def phase_label(day):
    return PHASES[int(phase(day)*8+0.5)%8]

def focus_discipline_reward(day):
    # One extra existing progression point per completed interval in the
    # approximate Full Moon phase window. No login reward, streak or penalty.
    return 2 if phase_label(day) == 'Full Moon' else 1

def lunar_effect_label(day):
    label = phase_label(day)
    if label == 'Full Moon': return 'Full Moon: +1 bonus Discipline per completed Focus'
    if label == 'New Moon': return 'New Moon: Khonshu is more contemplative'
    return 'Normal Focus rewards and idle behavior'

def illumination(day):
    return (1-math.cos(2*math.pi*phase(day)))/2

def month_grid(day):
    return calendar.Calendar(firstweekday=0).monthdatescalendar(day.year, day.month)

def shift_month(day, delta):
    index = day.year*12+day.month-1+delta
    y,m = divmod(index,12)
    if not 1900 <= y <= 2100: return day
    return date(y,m+1,min(day.day,calendar.monthrange(y,m+1)[1]))

def scheduled_on(tasks, day):
    prefix = day.isoformat()+'T'
    return sorted([t for t in tasks if (t.get('scheduled_at') or '').startswith(prefix)],key=lambda t:t['scheduled_at'])

def draw_moon(pg, surface, cx, cy, fraction, radius=5):
    # Draw projected illuminated hemisphere pixel by pixel at UI icon scale.
    dark=(55,54,70); light=(226,194,133)
    pg.draw.circle(surface,dark,(cx,cy),radius)
    c=math.cos(2*math.pi*fraction); s=math.sin(2*math.pi*fraction)
    for y in range(-radius,radius+1):
        for x in range(-radius,radius+1):
            z2=radius*radius-x*x-y*y
            if z2>=0 and x*s-math.sqrt(z2)*c>0:
                surface.set_at((cx+x,cy+y),light)
