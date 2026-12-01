import unittest
from pathlib import Path
from PIL import Image
from khonshu_refinement import tutorial_pending, ritual_phase, TUTORIAL
from khonshu_hover import main_hover_offset, MAIN_HOVER_PERIOD_MS
import test_2286_inline_panels

class RefinementTests(unittest.TestCase):
    def test_tutorial_migration(self):
        self.assertTrue(tutorial_pending({}, 'bundled seed'))
        self.assertFalse(tutorial_pending({}, 'current'))
        self.assertFalse(tutorial_pending({}, 'migrated from prior'))
        self.assertTrue(tutorial_pending({'tutorial_seen':False}, 'current'))
        self.assertFalse(tutorial_pending({'tutorial_seen':True}, 'current'))
        self.assertEqual(len(TUTORIAL),3)
    def test_17_hover_positions(self):
        offsets=[main_hover_offset(t) for t in range(0,MAIN_HOVER_PERIOD_MS,16)]
        self.assertEqual(set(offsets),set(range(-8,9)))
        self.assertLessEqual(max(abs(a-b) for a,b in zip(offsets,offsets[1:])),1)
        self.assertEqual(main_hover_offset(0),main_hover_offset(MAIN_HOVER_PERIOD_MS))
    def test_ritual_timings(self):
        for kind,end in [('oracle',1800),('blessing',1400)]:
            self.assertEqual(ritual_phase(kind,0),(0,0))
            self.assertAlmostEqual(ritual_phase(kind,end//2)[1],1)
            self.assertIsNone(ritual_phase(kind,end))
            self.assertIsNone(ritual_phase(kind,-1))
        self.assertIsNone(ritual_phase('judge',0))
    def test_fullscreen_action(self):
        case=test_2286_inline_panels.PanelsTests();case.setUp();case.p.open('settings');case.draw();case.click(250,141)
        case.p.action.assert_called_once_with('fullscreen')
    def test_header_and_hooks(self):
        with Image.open('thebes_header_proportional.png') as im:self.assertEqual(im.size,(992,95))
        src=Path('virtual_khonshu_v225.py').read_text()
        self.assertIn('pygame.FULLSCREEN, display=index',src)
        self.assertIn('present(pygame, screen, display)',src)
        self.assertIn('thebes_header_moonlit_approved.png',src)
        self.assertIn('state["tutorial_seen"] = True',src)
        self.assertIn('start_ritual("oracle")',src)
        self.assertIn('draw_ritual(pygame, screen',src)
