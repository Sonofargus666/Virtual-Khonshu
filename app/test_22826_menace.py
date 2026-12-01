import unittest, random
from datetime import datetime
from pathlib import Path
from khonshu_afk import Patrol, LINES
from khonshu_menace import (NIGHT_LINE, AFK_CLEAN, AFK_RAW, AFK_CHAOS, RETURN_RAW,
    TEMPER_LEVELS, afk_line, normalize_temper, return_line, event_line, talk_guidance)
from khonshu_brain import KhonshuBrain

class MenaceTests(unittest.TestCase):
    def test_night_exact_and_once(self):
        local=datetime(2026,11,26,2,30)
        line,key=afk_line(LINES,'unfiltered',None,None,random.Random(1),local)
        self.assertEqual(line,"It's the middle of the fucking night. Even Anubis is asleep.")
        self.assertEqual(key,local.date())
        self.assertNotEqual(afk_line(LINES,'unfiltered',line,key,local=local)[0],line)
    def test_midnight_bounds(self):
        for hour,expected in [(0,True),(5,True),(6,False),(23,False)]:
            line,_=afk_line(LINES,'chaos',None,None,local=datetime(2026,11,26,hour,59))
            self.assertEqual(line==NIGHT_LINE,expected)
    def test_next_night(self):
        old=datetime(2026,11,25).date()
        self.assertEqual(afk_line(LINES,'chaos',None,old,local=datetime(2026,11,26,0))[0],NIGHT_LINE)
    def test_clean_night(self):
        for t in ('calm','sarcastic'):
            line,_=afk_line(LINES,t,None,None,local=datetime(2026,11,26,2))
            self.assertNotIn('fuck',line)
    def test_temper_levels_and_unique(self):
        self.assertEqual(normalize_temper('invalid'),'unfiltered')
        pool=LINES+AFK_CLEAN+AFK_RAW+AFK_CHAOS
        self.assertEqual(len(pool),len(set(pool)))
        for t in TEMPER_LEVELS:
            rng=random.Random(2);prev=None;seen=set()
            for i in range(300):
                line,_=afk_line(LINES,t,prev,None,rng,datetime(2026,11,26,15))
                self.assertNotEqual(line,prev);seen.add(line);prev=line
            if t in ('calm','sarcastic'): self.assertFalse(any('fuck' in s.lower() for s in seen))
            if t=='chaos': self.assertTrue(set(AFK_CHAOS).issubset(seen))
    def test_return_varies(self):
        rng=random.Random(4);prev=None;seen=set()
        for i in range(100):
            line=return_line('chaos',rng,prev);self.assertNotEqual(line,prev);seen.add(line);prev=line
        self.assertTrue(set(RETURN_RAW).issubset(seen))
    def test_events_and_support(self):
        for t in TEMPER_LEVELS:
            for event in ('break','finish','restart','duty','coffee'): self.assertTrue(event_line(event,t))
        for intent in ('sad','distress','tired','food'):
            self.assertIn('no insults or pressure',talk_guidance('chaos',intent))
    def test_patrol_quiet_and_return(self):
        p=Patrol(random.Random(4));d=datetime(2026,11,26,2)
        def step(t,idle=120,quiet=False):return p.step(t,idle,True,400,300,(0,0,1000,800),224,320,quiet=quiet,local=d)
        step(0);self.assertIsNone(step(60,quiet=True)[2]);self.assertIsNone(p.last_night)
        self.assertEqual(step(61)[2],NIGHT_LINE)
        self.assertEqual(step(62,0)[0],(400,300))
        self.assertTrue(p.just_returned)
    def test_offline_variety_and_support(self):
        brain=KhonshuBrain();stats={'pet_divine_temper':'chaos'}
        seen={brain._fallback_reply('I finished the assignment',[],stats) for _ in range(100)}
        self.assertTrue(any('FUCK' in x.upper() for x in seen))
        for i in range(20):self.assertNotIn('fuck',brain._fallback_reply('I am sad',[],stats).lower())
    def test_integration(self):
        pet=Path('khonshu_pet.py').read_text();app=Path('virtual_khonshu_v225.py').read_text();brain=Path('khonshu_brain.py').read_text()
        self.assertIn('temper=pet_divine_temper',pet);self.assertIn('return_line(pet_divine_temper',pet)
        self.assertIn('quiet=not pet_afk_comments or bool(bubbles.current or bubbles.pending)',pet)
        self.assertIn('DIVINE TEMPER:',brain);self.assertIn('event_line(\'break\'',app)
        self.assertIn('pet_divine_temper',Path('khonshu_inline_panels.py').read_text())
        self.assertIn('event_line(\'duty\'',Path('khonshu_inline_duties.py').read_text())
