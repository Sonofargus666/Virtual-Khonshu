"""Startup regressions; simulated rendering is explicitly not a real SDL test."""
from pathlib import Path
import subprocess,sys,tempfile,unittest,os
from unittest.mock import patch
from test_210_crash import load_stubbed_application
from khonshu_living import PixelFont
ROOT=Path(__file__).resolve().parent
class StartupTests(unittest.TestCase):
    def test_main_and_focus_first_frames_control_flow(self):
        r=subprocess.run([sys.executable,str(ROOT/'startup_control_flow_probe.py'),str(ROOT)],capture_output=True,text=True,timeout=20)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('KHONSHU_STARTUP_CHECK_OK',r.stdout)
    def test_unwritable_local_error_log_falls_back(self):
        a=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            a.ERROR_LOG=Path(d)/'blocked'/'khonshu_error.log'
            (Path(d)/'blocked').write_text('file, not a directory')
            with patch.dict(os.environ,LOCALAPPDATA=str(Path(d)/'fallback')):
                p=a.append_error_log('startup','test traceback')
                self.assertEqual(p,Path(d)/'fallback'/'VirtualKhonshu'/'khonshu_error.log')
                self.assertIn('test traceback',p.read_text())
    def test_no_writable_error_log_is_not_fatal(self):
        a=load_stubbed_application()
        with patch.object(a,'open_error_log',return_value=(None,None)):
            self.assertIsNone(a.append_error_log('startup','test'))
    def test_pixel_font_native_fallback(self):
        from types import SimpleNamespace
        class Native:
            def set_bold(self,b): pass
            def size(self,t):return (len(t)*7,18)
            def render(self,t,a,c):return ('native',t)
        def fail(*a,**k):raise RuntimeError('font unavailable')
        pg=SimpleNamespace(font=SimpleNamespace(Font=lambda *a:Native(),SysFont=fail),Surface=lambda size,flags:('empty',size),SRCALPHA=1)
        f=PixelFont(pg)
        self.assertEqual(f.size('abc'),(21,18));self.assertEqual(f.render('abc',False,(1,2,3)),('native','abc'))
        self.assertEqual(f.render('',False,(1,2,3)),('empty',(1,18)))
if __name__=='__main__':unittest.main()
