import unittest, random, pathlib, ast
from khonshu_afk import Patrol, IdleSource, LINES

class PatrolTests(unittest.TestCase):
    def setUp(self): self.p=Patrol(random.Random(7))
    def step(self,t,idle=120,allowed=True,x=500,y=500,bounds=(0,0,1000,800),quiet=False,threshold=120):
        return self.p.step(t,idle,allowed,x,y,bounds,224,320,threshold,quiet)
    def test_waits_for_idle(self):
        self.assertEqual(self.step(0,119),(None,None,None));self.assertIsNotNone(self.step(1)[0])
    def test_moves_without_jump(self):
        pos,_,_=self.step(0); nxt,d,_=self.step(.1)
        self.assertLessEqual(abs(pos[0]-nxt[0]),6);self.assertIn(d,('left','right'))
    def test_bounds(self):
        for i in range(6000):
            pos,_,_=self.step(i*.1,x=999,y=900)
            self.assertTrue(0<=pos[0]<=776);self.assertTrue(0<=pos[1]<=480)
    def test_input_stops(self):
        self.step(0); self.assertEqual(self.step(.1,0),((500,480),None,None));self.assertFalse(self.p.active)
    def test_blocked(self):
        self.step(0);self.assertEqual(self.step(.1,allowed=False),(None,None,None));self.assertIsNone(self.p.target)
    def test_threshold(self):
        self.assertIsNone(self.step(0,idle=299,threshold=300)[0]);self.assertIsNotNone(self.step(1,idle=300,threshold=300)[0])
    def test_cooldown_and_no_repetition(self):
        lines=[]
        for t in range(500):
            _,_,line=self.step(t)
            if line:lines.append((t,line))
        self.assertGreater(len(lines),1);self.assertGreaterEqual(lines[0][0],20)
        for a,b in zip(lines,lines[1:]):self.assertGreaterEqual(b[0]-a[0],75);self.assertNotEqual(a[1],b[1])
    def test_quiet(self):
        for t in range(200): self.assertIsNone(self.step(t,quiet=True)[2])
    def test_unsupported_idle_source(self):
        source=IdleSource();source.read=None;source.work_area=None
        self.assertEqual(source.idle_seconds(),0);self.assertEqual(source.bounds(100,200),(0,0,100,200))
    def test_wiring(self):
        s=pathlib.Path('khonshu_pet.py').read_text();ast.parse(s)
        self.assertIn("not focus_actor and not interacting",s);self.assertIn("pet_motion != 'still'",s);self.assertIn('clear_afk_bubble()',s)
        self.assertIn("bubbles.current.title != AFK_TITLE",s)
