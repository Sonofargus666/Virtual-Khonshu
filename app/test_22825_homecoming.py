import random
import unittest
from pathlib import Path
from khonshu_afk import Patrol
from khonshu_pet import desktop_motion_offset

class HomecomingTests(unittest.TestCase):
    def setUp(self):
        self.p = Patrol(random.Random(19))
        self.bounds = (0,0,1920,1080)
    def step(self, t, idle=120, allowed=True, x=1350, y=500, bounds=None):
        return self.p.step(t,idle,allowed,x,y,bounds or self.bounds,224,320,quiet=True)
    def wander(self):
        self.step(0)
        pos=(1350,500)
        for i in range(1,80):
            pos,_,_=self.step(i*.1,x=pos[0],y=pos[1])
        self.assertNotEqual(pos,(1350,500))
        return pos
    def test_input_teleports_to_exact_start_once(self):
        x,y=self.wander()
        self.assertEqual(self.step(8,0,x=x,y=y),((1350,500),None,None))
        self.assertTrue(self.p.just_returned)
        self.assertFalse(self.p.active)
        self.assertEqual(self.step(8.1,0),(None,None,None))
        self.assertFalse(self.p.just_returned)
        self.assertEqual(desktop_motion_offset('dynamic',9,100,self.p),(0,0))
    def test_new_patrol_captures_new_home(self):
        self.wander(); self.step(8,0)
        self.step(130,x=80,y=200)
        self.assertEqual(self.step(131,0),((80,200),None,None))
    def test_changed_screen_clamps_return(self):
        self.wander()
        self.assertEqual(self.step(8,0,bounds=(0,0,800,600)),((576,280),None,None))
    def test_click_interrupt(self):
        self.wander()
        self.assertEqual(self.p.stop_for_input(self.bounds,224,320),(1350,500))
        self.assertIsNone(self.p.stop_for_input(self.bounds,224,320))
    def test_input_wins_over_simultaneous_block(self):
        self.wander()
        self.assertEqual(self.step(8,0,False),((1350,500),None,None))
    def test_non_input_cancellation_drops_stale_home(self):
        self.wander(); self.assertEqual(self.step(8,120,False),(None,None,None))
        self.assertFalse(self.p.just_returned)
        self.assertEqual(self.step(9,0),(None,None,None))
        self.assertIsNone(self.p.home)
    def test_wiring(self):
        s=Path('khonshu_pet.py').read_text()
        self.assertIn('if patrol.just_returned and position is not None:',s)
        self.assertIn('finish_afk_return(position)',s)
        self.assertIn('home = return_on_pet_input()',s)
        self.assertIn('if afk_bubble: afk_bubble.hide()',s)
        self.assertIn('bubbles.add(Notice(AFK_TITLE, patrol.last_return_line))',s)
