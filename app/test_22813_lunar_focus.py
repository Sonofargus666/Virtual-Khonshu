import unittest,hashlib,json,random,time,queue,os
from pathlib import Path
from khonshu_lunar_focus import LunarFocus, normalize_config, animation, frame_index, fit_frame, NAMES, WORK_WEIGHTS
from khonshu_living import LivingActor, WEIGHTS, text_rate
from khonshu_typewriter import Typewriter

class Clock:
    t=0.
    def __call__(self):return self.t
    def go(self,seconds):self.t+=seconds;return self.t

class LunarFocusTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.s=LunarFocus({'work':1,'short':1,'long':1,'cycles':2},self.clock,random.Random(5))
    def test_phase_order_and_complete_once(self):
        s=self.s;c=self.clock;s.start();self.assertEqual(s.pop_events(),['focus']);c.go(60);s.tick();self.assertEqual(s.phase,'break');self.assertEqual(s.completed,1);c.go(60);s.tick();self.assertEqual((s.phase,s.cycle),('focus',2));c.go(60);s.tick();self.assertEqual((s.phase,s.completed,s.work_seconds),('long_break',2,120));c.go(60);s.tick();self.assertEqual(s.phase,'finish');self.assertEqual(s.pop_events(),['break','focus','long_break','finish']);s.tick();self.assertEqual(s.pop_events(),[])
    def test_pause_resume_preserves_time(self):
        self.s.start();self.clock.go(17);self.s.toggle_pause();self.clock.go(500);self.s.tick();self.assertEqual(self.s.remaining(),43);self.s.toggle_pause();self.clock.go(42);self.s.tick();self.assertEqual(self.s.phase,'focus');self.clock.go(1);self.s.tick();self.assertEqual(self.s.phase,'break')
    def test_same_timer_without_panel(self):
        self.s.start();self.clock.go(10);self.assertEqual(self.s.pet_state()[2],'focus');self.clock.go(50);self.s.tick();self.assertEqual(self.s.pet_state()[2],'break');self.assertEqual(self.s.remaining(),60)
    def test_end_early_no_completed_cycle(self):
        self.s.start();self.clock.go(30);self.s.stop();self.assertEqual((self.s.completed,self.s.work_seconds,self.s.phase),(0,30,'finish'))
    def test_skip_only_break(self):
        self.s.start();self.s.skip_break();self.assertEqual(self.s.phase,'focus');self.clock.go(60);self.s.tick();self.s.skip_break();self.assertEqual((self.s.phase,self.s.cycle),('focus',2))
    def test_silent_only_during_focus(self):
        self.assertFalse(self.s.quiet);self.s.start();self.assertTrue(self.s.quiet);self.s.toggle_pause();self.assertFalse(self.s.quiet);self.s.toggle_pause();self.clock.go(60);self.s.tick();self.assertFalse(self.s.quiet)
    def test_no_fast_forward_through_sleep(self):
        self.s.start();self.clock.go(5000);self.s.tick();self.assertEqual(self.s.completed,1);self.assertEqual(self.s.phase,'break');self.assertEqual(self.s.remaining(),60)
    def test_config_validation(self):
        self.assertEqual(normalize_config({'work':'bad','short':-1,'long':999,'cycles':0}),{'work':25,'short':1,'long':120,'cycles':1,'quiet':True})
    def test_asset_hashes_and_geometry(self):
        root=Path(__file__).resolve().parent;locked=json.loads((root/'animations/LIVING_ART_LOCK.json').read_text())
        for name,digest in locked.items():self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),digest)
        manifest=json.loads((root/'animations/focus/manifest.json').read_text())
        for i,item in enumerate(manifest,1):
            original=next((root/'animations/focus/originals').glob(f'{i:02d}_*.gif'))
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),item['original_sha256'])
        for name in NAMES:
            frames,ends=animation(name);self.assertGreater(len(frames),1);self.assertEqual(len(frames),len(ends));self.assertTrue(all(im.size==frames[0].size for im in frames));self.assertTrue(all(im.getpixel((0,0))[3]==0 for im in frames));self.assertEqual(frame_index(name,0),0);self.assertEqual(frame_index(name,ends[-1]/1000+100,False),len(frames)-1)
            fitted=fit_frame(frames[0],(202,234));self.assertLessEqual(fitted.width,202);self.assertLessEqual(fitted.height,234)
        self.assertEqual(sum(WORK_WEIGHTS),100)
    def test_one_shot_finish_pet_returns_normal(self):
        self.s.start();self.clock.go(5);self.s.stop();self.assertEqual(self.s.pet_state()[0],'Finish');self.clock.go(20);self.assertIsNone(self.s.pet_state())

class LivingTests(unittest.TestCase):
    def test_rng_distribution(self):
        for w in WEIGHTS:self.assertEqual(sum(w),100)
        self.assertEqual(WEIGHTS[0][-1],5);self.assertEqual(WEIGHTS[-1][-1],35)
    def test_repeated_pray_and_decay(self):
        c=Clock();a=LivingActor(c,random.Random(0));a.pray();self.assertEqual(a.level,0);a.pray();self.assertEqual(a.level,10);c.go(60);a.tick(quiet=True);self.assertEqual(a.level,0)
    def test_wrathful_transitions(self):
        c=Clock();a=LivingActor(c);a.set('WRATHFUL');c.go(30);a.tick(quiet=True);self.assertEqual(a.mood,'IRRITATED');c.go(120);a.tick(quiet=True);self.assertEqual(a.mood,'WATCHING')
    def test_strike_cooldown(self):
        c=Clock();a=LivingActor(c);self.assertTrue(a.strike_allowed());self.assertFalse(a.strike_allowed());c.go(8);self.assertTrue(a.strike_allowed())
    def test_dialogue_punctuation_and_skip(self):
        w=Typewriter(100,punctuation=True);w.reset('A, B.');w.advance(.1);self.assertEqual(w.visible_text,'A,');w.advance(.1);self.assertEqual(w.visible_text,'A,');w.reveal_all();self.assertTrue(w.complete);self.assertGreater(text_rate('WRATHFUL'),text_rate('WEARY'))
    def test_approved_strike_frames(self):
        frames,ends=animation('Staff_Strike');self.assertGreater(len(frames),1);self.assertGreater(ends[-1],0)

if __name__=='__main__':unittest.main()
