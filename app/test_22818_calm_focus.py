import random, unittest
from khonshu_lunar_focus import LunarFocus, FOCUS_TIMINGS, WORK_ACTORS, WORK_WEIGHTS, focus_clip_duration, focus_frame_index, animation

class Clock:
    t=0.
    def __call__(self): return self.t
class FixedRoll(random.Random):
    def choices(self, population, weights=None, *, cum_weights=None, k=1):
        assert tuple(weights)==WORK_WEIGHTS
        return ['Frustration']
class CalmFocusTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.s=LunarFocus(clock=self.clock,rng=FixedRoll(0));self.s.start()
    def test_timing_matches_locked_frames(self):
        for name,t in FOCUS_TIMINGS.items():
            self.assertEqual(len(t),len(animation(name)[0])); self.assertTrue(all(x>0 for x in t))
    def test_long_writing_and_return(self):
        self.assertTrue(45<=self.s.actor_until<=63)
        self.clock.t=self.s.actor_until-.01;self.s.tick();self.assertEqual(self.s.actor,'Writing')
        self.clock.t=self.s.actor_until;self.s.tick();self.assertEqual(self.s.actor,'Frustration')
        self.clock.t=self.s.actor_until;self.s.tick();self.assertEqual(self.s.actor,'Writing')
    def test_paused_frame_and_resume(self):
        self.clock.t=4.3; self.s.toggle_pause(); old=self.s.pet_state();idx=focus_frame_index(old[0],old[3]); end=self.s.actor_until
        self.clock.t+=100;self.s.tick(); self.assertEqual(old,self.s.pet_state())
        self.s.toggle_pause();self.assertAlmostEqual(self.s.actor_until,end+100);self.assertEqual(idx,focus_frame_index(self.s.actor,self.s.actor_elapsed()));self.assertIsNone(self.s.pet_state()[3])
    def test_one_shot_does_not_repeat(self):
        for name in ('Reading','Desk_Scan','Thinking','Sealing','Unrolling','Frustration','Finish'):
            self.assertEqual(focus_frame_index(name,100),len(FOCUS_TIMINGS[name])-1)
    def test_divine_dismissal_finish(self):
        self.assertEqual(len(animation('Finish')[0]),8)
        elapsed=0.
        for i,d in enumerate(FOCUS_TIMINGS['Finish']):
            self.assertEqual(focus_frame_index('Finish',elapsed+d/2),i);elapsed+=d
        self.assertEqual(focus_frame_index('Finish',elapsed+30),7)
        self.clock.t=5;self.s.stop();self.assertEqual(self.s.pet_state()[0],'Finish')
        self.clock.t+=elapsed+.01;self.assertIsNone(self.s.pet_state())
    def test_writing_holds(self):
        self.assertEqual(focus_frame_index('Writing',1.0),0);self.assertEqual(focus_frame_index('Writing',2.0),1)
        self.assertEqual(focus_frame_index('Writing',focus_clip_duration('Writing')+1),0)
    def test_approved_motion_and_distribution(self):
        self.assertEqual(WORK_WEIGHTS,(37,12,10,6,10,25))
        self.assertNotIn('Reading',WORK_ACTORS)
        self.assertEqual(FOCUS_TIMINGS['Desk_Scan'],(.26,.35,.42,3.4,.4,.9))
        for scan,write in zip(animation('Desk_Scan')[0],animation('Writing')[0]):
            self.assertEqual(scan.tobytes(),write.tobytes())
        for name in WORK_ACTORS:
            if name=='Writing': continue
            t=0.; indexes=[]
            for duration in FOCUS_TIMINGS[name]:
                indexes.append(focus_frame_index(name,t+duration/2));t+=duration
            self.assertEqual(indexes,list(range(len(FOCUS_TIMINGS[name]))))
    def test_sealing_flows_into_unrolling(self):
        self.s._set_actor('Sealing',self.clock.t)
        self.clock.t=self.s.actor_until;self.s.tick();self.assertEqual(self.s.actor,'Unrolling')
        self.clock.t=self.s.actor_until;self.s.tick();self.assertEqual(self.s.actor,'Writing')
    def test_break_and_timer(self):
        self.clock.t=1500;self.s.tick();self.assertEqual(self.s.phase,'break');self.assertEqual(self.s.actor,'Coffee_Spawn');self.assertEqual(self.s.remaining(),300)
        self.clock.t=self.s.actor_until;self.s.tick();self.assertEqual(self.s.actor,'Scarab_Companion')
        self.clock.t=1800;self.s.tick();self.assertEqual(self.s.actor,'Writing');self.assertEqual(self.s.cycle,2)
if __name__=='__main__':unittest.main()
