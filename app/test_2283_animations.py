import unittest,hashlib,json,time,os
from khonshu_animation import frames,index_at,duration,ROOT,FILES
class ApprovedAnimations(unittest.TestCase):
    def test_exact_gif_bytes(self):
        for name,sha in json.loads((ROOT/'DESIGN_LOCK.json').read_text()).items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),sha)
    def test_frames_and_transparency(self):
        for name in ('burn','oracle','blessing'):
            self.assertEqual(len(frames(name)),8)
            self.assertTrue(all(x.size==(443,443) and x.mode=='RGBA' and x.getpixel((0,0))[3]==0 for x in frames(name)))
            self.assertEqual(index_at(name,0),0)
            self.assertEqual(index_at(name,duration(name)+100),7)
    def test_judge_approved_asset(self):
        self.assertEqual(set(FILES), {'burn','oracle','blessing'})
        self.assertTrue((ROOT/'staff_strike.gif').exists())
        source=(ROOT.parent/'virtual_khonshu_v225.py').read_text()
        self.assertNotIn("frames('judge')",source)
        self.assertNotIn('judge_started',source)
    @unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'),'Tk display required')
    def test_popup_can_finish_and_skip(self):
        import tkinter as tk
        from khonshu_burn import show_burn
        root=tk.Tk();root.withdraw()
        try:
            popup=show_burn(root,'An example duty',10,{})
            root.update();self.assertTrue(popup.winfo_exists())
            canvas=popup.winfo_children()[0];self.assertEqual(len(canvas.photos),8)
            end=time.monotonic()+duration('burn')/1000+.15
            while time.monotonic()<end:
                root.update();time.sleep(.02)
            self.assertTrue(any(canvas.type(i)=='text' and canvas.itemcget(i,'text')=='+10 Moon Shards' for i in canvas.find_all()))
            popup.tk.call(popup.protocol('WM_DELETE_WINDOW'));root.update()
            self.assertFalse(popup.winfo_exists())
        finally:root.destroy()
