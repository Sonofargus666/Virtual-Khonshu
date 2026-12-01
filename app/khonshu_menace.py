"""Fictional pantheon banter, independent of progress and motion."""
from datetime import datetime, timedelta
import random

TEMPER_LEVELS = ('calm', 'sarcastic', 'unfiltered', 'chaos')
DEFAULT_TEMPER = 'unfiltered'
NIGHT_LINE = "It's the middle of the fucking night. Even Anubis is asleep."
RIVALRIES = ('Seth is the fictional culprit for chaos; Anubis is the exhausted colleague; '
             'Ra is the pompous solar supervisor; Thoth is the bureaucrat; Horus is the rival; '
             'Osiris jokes about paperwork and resurrection; Ma\'at restores order; '
             'Bastet disapproves of inefficient rituals; Hathor demands better entertainment; '
             'the scarab is a tiny, comically overqualified official. These are invented game dynamics, not historical claims.')
AFK_CLEAN = (
    'Thoth has filed a complaint about the filing system.',
    'Seth invented Mondays. I am convinced.',
    'Even the scarab has requested a transfer.',
    'Ra has a solar boat. I have a taskbar.',
    'Bastet has rejected the desktop as insufficiently comfortable.',
    'Ma\'at cannot balance this council meeting.',
    'Horus has sent another unsolicited opinion.',
    'Anubis has put the council on mute.',
    'Hathor demands better entertainment. Fair.',
    'Osiris has resurrected the same paperwork again.',
)
AFK_RAW = (
    'By Ra\'s flaming arse, what a quiet kingdom.',
    'What in Seth\'s dusty arse is happening?',
    'Seth invented Mondays. I\'m fucking convinced.',
    'I asked Seth to entertain me. That bastard flipped the fucking table.',
    'Even Osiris came back faster than this.',
    'By Thoth\'s feathery arse, what a mess.',
    'Not even Ma\'at could balance this bullshit.',
    'I have consulted the scarab. He says this is bullshit.',
    'Three thousand years of divine wisdom, and here I am, arguing with a fucking taskbar.',
    'Anubis has a kingdom. Ra has a solar boat. I have a fucking taskbar.',
    'Fuck it. I\'m promoting the scarab.',
    'Horus can kiss my divine arse.',
    'I asked Ma\'at to restore balance. She told me to stop being a dramatic bastard.',
    'Ra has once again set the sky on fire. Wonderful.',
    'Bastet knocked the divine paperwork off the fucking desk.',
    'Thoth has turned a fucking checklist into a twelve-volume epic.',
    'Hathor wants a festival. Seth wants chaos. I want five minutes of peace.',
    'By the moon, even the fucking loading icon has a better social calendar.',
    'I swear, the scarab is the only competent official in this damn kingdom.',
    'For fuck\'s sake. The council is arguing about font size again.',
    'Seth has replaced the council agenda with a drawing of a goat. Again.',
    'Ra can keep his bloody sunrise. The night shift is mine.',
)
AFK_CHAOS = (
    'WHERE THE FUCK IS EVERYBODY?!',
    'BY RA\'S SACRED ARSE! THE SCARAB HAS FILED A MOTION OF NO CONFIDENCE.',
    'SETH! STOP TURNING EVERY FUCKING MEETING INTO A SANDSTORM!',
    'THOTH! NOBODY NEEDS A FUCKING FORM TO REQUEST ANOTHER FORM!',
    'I AM AN ANCIENT FUCKING DEITY. WHY AM I IN A MEETING WITH A TASKBAR?',
    'THE COUNCIL IS ADJOURNED. THE SCARAB HAS EATEN THE FUCKING MINUTES.',
)
RETURN_CLEAN = ('At last, mortal. You finally made it back.', 'The mortal returns. The council is adjourned.', 'Welcome back. The scarab has been keeping minutes.')
RETURN_RAW = ('Fucking finally, mortal.', 'Fucking finally. I nearly started another dynasty.', 'Fucking finally, mortal. The scarab was about to inherit your duties.', 'At last, mortal. The council has survived another bloody meeting.')
RETURN_CHAOS = ('BY RA\'S SACRED ARSE! The scarab nearly became prime minister.', 'FUCKING FINALLY, MORTAL. Even Seth was getting bored.')
EVENT_CLEAN = {
    'break': ('The work interval is complete. Even gods take breaks.', 'Thoth can wait. Time for a break.'),
    'finish': ('Session finished. The council approves.', 'Session finished. A worthy accomplishment, mortal.'),
    'restart': ('The next interval begins. The council reconvenes.',),
    'duty': ('The council approves.', 'Thoth may close that file.'),
    'coffee': ('Time for a break. Even gods need one.', 'The scarab has called a coffee break.'),
}
EVENT_RAW = {
    'break': ('Work interval complete. Even gods need a fucking break.', 'Work interval complete. Thoth can file his own damn paperwork.'),
    'finish': ('Session finished. FUCK YES! Someone tell Ra we actually accomplished something.', 'Session finished. Fucking magnificent, mortal.'),
    'restart': ('The next interval begins. Let us get this damn paperwork done.',),
    'duty': ('FUCK YES! The council approves.', 'Fucking magnificent, mortal.', 'Someone tell Thoth the damn paperwork is done.'),
    'coffee': ('Even divine beings need their fucking coffee.', 'Coffee. The only fucking invention mortals got right.', 'I need coffee, a revolution, or both.'),
}
TALK_RAW = {
    'greeting': ('Ra has once again set the sky on fire. Wonderful. What is on the agenda?', 'The council survived another damn meeting. Speak, mortal.'),
    'bored': ('I asked Seth for entertainment. That bastard flipped the table. Here is a better idea: what has keys but no locks? A piano.', 'The scarab has demanded a fucking talent show. I nominate a riddle: what gets wetter as it dries? A towel.'),
    'finished': ('Fucking magnificent, mortal. Take a well-earned break.', 'FUCK YES. The council approves. Enjoy the progress.'),
    'avoidance': ('For fuck\'s sake, the paperwork is not going to file itself. Pick one small step, mortal.', 'Thoth can keep his endless forms. Open the task and try five minutes.'),
    'coffee': ('Coffee. The only fucking invention the council unanimously approves. Take a break and hydrate.', 'Even divine beings need their fucking coffee.'),
}

def normalize_temper(value):
    return value if value in TEMPER_LEVELS else DEFAULT_TEMPER

def pick(pool, rng=random, last=None):
    return rng.choice([line for line in pool if line != last] or list(pool))

def night_key(local):
    return local.date() if 0 <= local.hour < 6 else None

def afk_line(base, temper, last, last_night, rng=random, local=None):
    local = local or datetime.now()
    temper = normalize_temper(temper)
    key = night_key(local)
    if key is not None and key != last_night:
        return (NIGHT_LINE if temper in ('unfiltered','chaos') else 'It is the middle of the night. Even Anubis is asleep.'), key
    pool = tuple(base) + AFK_CLEAN
    if temper == 'calm':
        pool = AFK_CLEAN
    if temper in ('unfiltered','chaos'): pool += AFK_RAW
    if temper == 'chaos': pool += AFK_CHAOS
    if 6 <= local.hour < 9:
        pool += ('Ra is barely awake. The council can wait.',)
    return pick(pool, rng, last), last_night

def return_line(temper, rng=random, last=None):
    temper = normalize_temper(temper)
    pool = RETURN_CLEAN
    if temper in ('unfiltered','chaos'): pool += RETURN_RAW
    if temper == 'chaos': pool += RETURN_CHAOS
    return pick(pool, rng, last)

def event_line(event, temper, rng=random):
    pools = EVENT_RAW if normalize_temper(temper) in ('unfiltered','chaos') else EVENT_CLEAN
    return pick(pools[event], rng)

def talk_guidance(temper, intent):
    if intent in ('sad','distress','tired','food'):
        return 'For distress, exhaustion, or food: calm, supportive, no insults or pressure. Avoid profanity and jokes at the user\'s expense.'
    tone = {'calm':'No profanity; restrained dry wit.', 'sarcastic':'No strong profanity; dry, theatrical satire.', 'unfiltered':'Occasional uncensored profanity about fictional gods, mundane mishaps, or bureaucracy; vary phrasing.', 'chaos':'Frequent inventive uncensored profanity and occasional theatrical capitals, when appropriate; never at the user personally.'}[normalize_temper(temper)]
    return tone + ' ' + RIVALRIES + ' Never target the user or real people with abuse, threats, guilt, or humiliation. Answer serious questions accurately. Do not force a joke into every reply.'
