import unittest, random
from datetime import date, timedelta
from khonshu_lunar_calendar import phase_label, focus_discipline_reward, lunar_effect_label
from khonshu_living import LivingActor
class LunarCycle(unittest.TestCase):
    def test_bonus_only_full_phase(self):
        for i in range(60):
            day=date(2026,11,1)+timedelta(days=i)
            self.assertEqual(focus_discipline_reward(day),2 if phase_label(day)=='Full Moon' else 1)
            self.assertEqual('bonus' in lunar_effect_label(day),phase_label(day)=='Full Moon')
    def test_new_moon_quiet_idle(self):
        a=LivingActor(clock=lambda:0,rng=random.Random(12));a.set_lunar_phase('New Moon')
        a.tick(60);self.assertEqual(a.mood,'CONTEMPLATIVE');self.assertTrue(120<=a.idle_at<=180)
        a.set('PLEASED',61);a.tick(62);self.assertEqual(a.mood,'PLEASED')
    def test_new_moon_does_not_change_focus_or_force_mood(self):
        a=LivingActor(clock=lambda:0,rng=random.Random(12));a.set_lunar_phase('New Moon')
        a.tick(60,quiet=True);self.assertEqual(a.mood,'WATCHING');self.assertEqual(a.idle_name,'Normal Idle')
        a.set_lunar_phase('Full Moon');a.tick(181);self.assertTrue(211<=a.idle_at<=271)
