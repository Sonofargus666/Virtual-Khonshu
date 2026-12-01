"""Local, cosmetic-only rewards. No purchases with real money or loss on rest."""
from copy import deepcopy

CATALOG = {
    'amber_frame': ('Amber Temple', 40, 'Warm amber frame around the theatre.', (201,150,78)),
    'silver_frame': ('Silver Moon', 60, 'Cool silver frame around the theatre.', (172,190,215)),
    'lunar_sparks': ('Lunar Sparks', 80, 'Subtle silver stars around the character.', (205,194,240)),
}
from khonshu_cosmetics import ITEMS, ALIASES, slots
for _key, _item in ITEMS.items():
    if _key != 'original':
        CATALOG[_key] = (_item['name'], _item['price'], _item['category'].title()+' cosmetic', (201,180,125))
TASK_REWARD = 10
STARTER_SHARDS = 100


def fresh_treasury():
    """One-time initial wallet for a new profile, not for saved balances."""
    return {'balance': STARTER_SHARDS, 'owned': [], 'equipped': 'original', 'rewarded_tasks': [], 'slots': {}}


def clean_treasury(raw):
    raw = raw if isinstance(raw, dict) else {}
    def strings(key):
        items = raw.get(key, [])
        return list(dict.fromkeys(v for v in items if isinstance(v, str) and 0 < len(v) <= 64)) if isinstance(items, list) else []
    amount = raw.get('balance', 0)
    amount = max(0, amount) if type(amount) is int else 0
    owned = [v for v in strings('owned') if v in CATALOG]
    equipped = raw.get('equipped')
    if not isinstance(equipped, str) or equipped not in owned:
        equipped = 'original'
    result = {'balance': amount, 'owned': owned, 'equipped': equipped, 'rewarded_tasks': strings('rewarded_tasks')}
    if isinstance(raw.get('slots'),dict):
        result['slots'] = slots({**result,'slots':raw['slots']})
    return result


def reward_task(raw, ident):
    treasury = clean_treasury(raw)
    if not isinstance(ident, str) or not 0 < len(ident) <= 64 or ident in treasury['rewarded_tasks']:
        return treasury, 0
    treasury['rewarded_tasks'].append(ident)
    treasury['balance'] += TASK_REWARD
    return treasury, TASK_REWARD


def buy_cosmetic(raw, key):
    treasury = clean_treasury(raw)
    if not isinstance(key, str) or key not in CATALOG:
        return treasury, False
    if key in treasury['owned'] or any(old in treasury['owned'] and new==key for old,new in ALIASES.items()) or treasury['balance'] < CATALOG[key][1]:
        return treasury, False
    treasury['balance'] -= CATALOG[key][1]
    treasury['owned'].append(key)
    if key in ITEMS:
        active=slots(treasury); active[ITEMS[key]['category']]=key; treasury['slots']=active
    treasury['equipped'] = key
    return treasury, True


def equip_cosmetic(raw, key):
    treasury = clean_treasury(raw)
    if key == 'original' or key in treasury['owned'] or any(old in treasury['owned'] and new==key for old,new in ALIASES.items()):
        active=slots(treasury)
        if key == 'original':
            if 'slots' in treasury: treasury['slots']={}
        elif key in ITEMS:
            active[ITEMS[key]['category']]=key; treasury['slots']=active
        treasury['equipped'] = key
        return treasury, True
    return treasury, False

def unequip_slot(raw, category):
    t=clean_treasury(raw); active=slots(t); active.pop(category,None);t['slots']=active;t['equipped']='original';return t
