import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from khonshu_display import viewport, map_point, initial_size, configure, logical_mouse, logical_event, present

class DisplayTests(unittest.TestCase):
    def test_native(self): self.assertEqual(viewport((1024,760)),(0,0,1024,760))
    def test_wide(self): self.assertEqual(viewport((1920,1080)),(232,0,1455,1080))
    def test_tall(self): self.assertEqual(viewport((1000,1000)),(0,129,1000,742))
    def test_small(self):
        w,h=initial_size((800,600));self.assertLessEqual(w,752);self.assertLessEqual(h,504)
    def test_click_mapping_and_bars(self):
        a=viewport((1920,1080));x,y,w,h=a
        self.assertEqual(map_point((x,y),a),(0,0))
        self.assertEqual(map_point((x+w,y+h),a),(1024,760))
        self.assertLess(map_point((0,400),a)[0],0)
    def test_high_dpi_input_and_render(self):
        target=Mock();target.get_size.return_value=(1920,1080)
        pg=SimpleNamespace(display=SimpleNamespace(get_window_size=lambda:(960,540),flip=Mock()),mouse=SimpleNamespace(get_pos=lambda:(480,270)),transform=SimpleNamespace(scale=Mock()),event=SimpleNamespace(Event=lambda t,d:SimpleNamespace(type=t,**d)))
        canvas=Mock();canvas.get_size.return_value=(1024,760)
        self.assertEqual(configure(pg,target),viewport((1920,1080)))
        self.assertTrue(510<=logical_mouse(pg)[0]<=514)
        e=logical_event(pg,SimpleNamespace(type=1,pos=(480,270),dict={'pos':(480,270),'button':1}))
        self.assertEqual(e.pos,logical_mouse(pg));self.assertEqual(e.button,1)
        present(pg,canvas,target);pg.transform.scale.assert_called_once_with(canvas,(1455,1080));pg.display.flip.assert_called_once()
        configure(SimpleNamespace(display=SimpleNamespace(get_window_size=lambda:(1024,760))),SimpleNamespace(get_size=lambda:(1024,760)))
