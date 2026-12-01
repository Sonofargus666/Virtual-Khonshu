import os
import unittest
import ast
from pathlib import Path
from khonshu_afk_bubble import fade_alpha, bubble_geometry, AfkBubbleWindow
from khonshu_afk import LINES

class StableAfkTests(unittest.TestCase):
    def test_fade_timing(self):
        self.assertEqual(fade_alpha(10,10,17),0)
        self.assertAlmostEqual(fade_alpha(10.15,10,17),.5)
        self.assertEqual(fade_alpha(11,10,17),1)
        self.assertAlmostEqual(fade_alpha(16.85,10,17),.5)
        self.assertEqual(fade_alpha(17,10,17),0)
    def test_fixed_offset_and_screen_edges(self):
        for x in (*range(0,777,5),*range(776,-1,-5)):
            bx,by,w,h=bubble_geometry(x,480,224,3)
            self.assertEqual((bx-x,by-480),(4,4))
            self.assertTrue(0<=bx and bx+w<=1000 and by+h<=800)
    def test_wiring(self):
        s=Path('khonshu_pet.py').read_text();ast.parse(s)
        self.assertIn("if travel in ('left','right'):",s)
        self.assertIn('desktop_motion_offset(pet_motion, tick, scale_pct, patrol,',s)
        self.assertIn('afk_bubble.sync(tick,px,py,current_width,opacity_pct,pet_topmost)',s)
        self.assertIn('if afk_bubble: afk_bubble.hide()',s)
        self.assertGreaterEqual(len(LINES),8)

@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','Display required')
class OverlayTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from tkinter import font
        try: self.root=tk.Tk()
        except tk.TclError as e: self.skipTest(str(e))
        self.root.withdraw()
        self.b=AfkBubbleWindow(self.root,font.Font(root=self.root,family='Consolas',size=-12),lambda:None)
        self.b.set_content(['Damn. Even the moon','has moved on.'],('#10131f','#f4e9d2','#b99a65'),17,224)
    def tearDown(self): self.root.destroy()
    def test_move_both_directions_no_text_rebuild(self):
        original=self.b.canvas.find_all()
        for i,x in enumerate([0,100,200,100,0]):
            self.b.sync(11+i*.1,x,300,224,80,True)
            self.root.update()
            self.assertEqual((self.b.win.winfo_x(),self.b.win.winfo_y()),(x+4,304))
            self.assertEqual(self.b.canvas.find_all(),original)
            self.assertAlmostEqual(self.b.opacity,.8)
        self.b.sync(16.85,0,300,224,80,True)
        self.assertAlmostEqual(self.b.opacity,.4)
        self.b.sync(17,0,300,224,80,True)
        self.assertFalse(self.b.visible)
    def test_early_dismiss_fades_and_hides(self):
        self.b.sync(11,100,300,224,100,True)
        self.b.dismiss(11)
        self.b.sync(11.15,100,300,224,100,True)
        self.assertAlmostEqual(self.b.opacity,.5)
        self.b.sync(11.31,100,300,224,100,True)
        self.assertFalse(self.b.visible)
