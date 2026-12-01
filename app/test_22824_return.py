import unittest, random
from pathlib import Path
from khonshu_afk import Patrol, LINES, RETURN_LINE
from khonshu_pet import desktop_motion_offset, pet_motion_offset

class ReturnTests(unittest.TestCase):
    def setUp(self): self.p=Patrol(random.Random(7))
    def tick(self,t,idle=120,allowed=True,quiet=True):
        return self.p.step(t,idle,allowed,400,300,(0,0,1000,800),224,320,quiet=quiet)
    def test_no_bob_during_pause(self):
        self.tick(0); self.p.target=None; self.p.next_walk=50
        p0,_,_=self.tick(1)
        for i in range(2,50):
            self.assertEqual(self.tick(i)[0],p0)
            self.assertEqual(desktop_motion_offset('dynamic',i,100,self.p),(0,0))
    def test_return_stays_still_even_after_fade(self):
        self.tick(0); self.tick(.1,0)
        self.assertTrue(self.p.just_returned)
        for i in range(1,100):
            self.assertEqual(self.tick(i,0),(None,None,None))
            self.assertFalse(self.p.just_returned)
            self.assertEqual(desktop_motion_offset('float',i,100,self.p),(0,0))
        self.tick(120)
        self.assertTrue(self.p.active);self.assertFalse(self.p.resting_after_return)
    def test_return_only_actual_input(self):
        self.tick(0); self.tick(.1,allowed=False)
        self.assertFalse(self.p.just_returned)
        self.tick(1); self.tick(1.1,0)
        self.assertTrue(self.p.just_returned)
        self.tick(1.2,0);self.assertFalse(self.p.just_returned)
    def test_interaction_stops_old_motion(self):
        self.tick(0);self.p.stop_for_input();self.tick(.1,0,False)
        self.assertTrue(self.p.resting_after_return)
        self.assertEqual(desktop_motion_offset('dynamic',.8,100,self.p,interacting=True),(0,0))
    def test_explicit_reset_reenables_normal_idle(self):
        self.tick(0);self.tick(.1,0);self.p.reset()
        self.assertEqual(desktop_motion_offset('float',.8,100,self.p),pet_motion_offset('float',.8,100))
        self.assertNotEqual(desktop_motion_offset('float',.8,100,self.p),(0,0))
    def test_focus_motion_preserved(self):
        self.tick(0);self.tick(.1,0)
        self.assertEqual(desktop_motion_offset('float',.8,100,self.p,focus_actor=True),pet_motion_offset('float',.8,100))
    def test_dialogues(self):
        self.assertEqual(len(LINES),21);self.assertEqual(len(set(LINES)),21)
        self.assertEqual(RETURN_LINE,'At last, mortal. You finally made it back.')
        self.assertNotIn(RETURN_LINE,LINES)
    def test_wiring(self):
        s=Path('khonshu_pet.py').read_text()
        self.assertIn('if patrol.active or tick-idle_checked >= .25:',s)
        self.assertIn('if greet and pet_afk_comments and not (bubbles.current or bubbles.pending):',s)
        self.assertIn('bubbles.add(Notice(AFK_TITLE, patrol.last_return_line))',s)
        self.assertIn('if notice.title == AFK_TITLE: bubbles.pending.remove(notice)',s)
