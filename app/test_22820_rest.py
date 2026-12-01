import hashlib, json, random, unittest
from pathlib import Path
from PIL import Image
from khonshu_lunar_focus import (LunarFocus, BREAK_ACTORS, BREAK_HOLD_SECONDS, FILES,
    FOCUS_TIMINGS, WORK_ACTORS, WORK_WEIGHTS, animation, focus_clip_duration,
    focus_frame_index, fit_frame)

class Clock:
    t = 0.
    def __call__(self): return self.t

class RestTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.s = LunarFocus({'work':1,'short':1,'long':1,'cycles':2}, self.clock, random.Random(42))
        self.s.start()
    def go(self, t):
        self.clock.t = t; self.s.tick()
    def test_exact_approved_assets(self):
        hashes = ('0c42e77ac3d145bc74ed24230bc3b1a95176876ac3a67bcd67fb39d1b2db7140',
                  '813b0c9e02160787529d55550758b940bf1b6f002a5ef1e8d625cd04f173bbdb')
        for actor, digest in zip(BREAK_ACTORS, hashes):
            self.assertEqual(hashlib.sha256(FILES[actor].read_bytes()).hexdigest(), digest)
            with Image.open(FILES[actor]) as gif:
                self.assertEqual(gif.n_frames, 6)
                for i, t in enumerate(FOCUS_TIMINGS[actor]):
                    gif.seek(i); self.assertEqual(gif.info['duration'], round(t*1000))
                    rgba=gif.convert('RGBA'); self.assertEqual(rgba.getpixel((0,0))[3], 0)
                    self.assertTrue(rgba.getbbox())
    def test_forward_timing_and_hold(self):
        for actor in BREAK_ACTORS:
            t=0.
            for i, seconds in enumerate(FOCUS_TIMINGS[actor]):
                self.assertEqual(focus_frame_index(actor,t+seconds/2),i); t+=seconds
            self.assertEqual(focus_frame_index(actor,t+5),5)
    def test_alternation_and_no_work_rest(self):
        self.assertEqual(self.s.actor,'Writing')
        self.assertTrue(set(BREAK_ACTORS).isdisjoint(WORK_ACTORS))
        self.assertEqual(WORK_WEIGHTS,(37,12,10,6,10,25))
        self.go(60); self.assertEqual(self.s.actor,BREAK_ACTORS[0])
        for actor in (BREAK_ACTORS[0], BREAK_ACTORS[1], BREAK_ACTORS[0]):
            self.assertEqual(self.s.actor,actor)
            self.assertAlmostEqual(self.s.actor_until-self.s.actor_since,focus_clip_duration(actor)+BREAK_HOLD_SECONDS)
            self.go(self.s.actor_until-.001); self.assertEqual(self.s.actor,actor)
            self.go(self.s.actor_until)
        self.go(120); self.assertEqual((self.s.phase,self.s.actor),('focus','Writing'))
        self.go(180); self.assertEqual((self.s.phase,self.s.actor),('long_break',BREAK_ACTORS[0]))
        self.go(240); self.assertEqual((self.s.phase,self.s.actor),('finish','Finish'))
    def test_pause_freezes_rest_and_skip(self):
        self.go(60); self.go(60.6); self.s.toggle_pause()
        old=self.s.pet_state(); end=self.s.actor_until
        self.go(200); self.assertEqual(self.s.pet_state(),old)
        self.s.toggle_pause(); self.assertAlmostEqual(self.s.actor_until,end+139.4)
        self.assertAlmostEqual(self.s.actor_elapsed(),old[3])
        self.s.skip_break(); self.assertEqual((self.s.phase,self.s.actor),('focus','Writing'))
    def test_display_sizes(self):
        for actor in BREAK_ACTORS:
            for frame in animation(actor)[0]:
                for dims in ((310,310),(202,234),(71,82)):
                    fitted=fit_frame(frame,dims)
                    self.assertLessEqual(fitted.width,dims[0]); self.assertLessEqual(fitted.height,dims[1]); self.assertEqual(fitted.getpixel((0,0))[3],0)
    def test_all_locked_assets(self):
        base=Path(__file__).parent
        for manifest in ('LOCKED_ASSET_SHA256.json','animations/LIVING_ART_LOCK.json'):
            for name,digest in json.loads((base/manifest).read_text()).items():
                self.assertEqual(hashlib.sha256((base/name).read_bytes()).hexdigest(),digest,name)

if __name__=='__main__': unittest.main()
