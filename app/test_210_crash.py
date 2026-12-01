"""Targeted checks for OneDrive write collisions and unusual model glyphs."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent


def load_stubbed_application():
    stub=types.ModuleType('pygame')
    stub.error=RuntimeError
    spec=importlib.util.spec_from_file_location('khonshu210_stub', ROOT/'virtual_khonshu_v225.py')
    app=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, pygame=stub):
        spec.loader.exec_module(app)
    return app

class SaveSafety(unittest.TestCase):
    def test_retry_after_one_drive_transient_lock(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d); app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            app.SAVE_FILE=Path(d)/'khonshu_state.json'
            app.ERROR_LOG=Path(d)/'khonshu_error.log'
            original_replace=app.os.replace
            counter=[0]
            def sometimes_locked(a,b):
                counter[0]+=1
                if counter[0]==1:raise PermissionError('OneDrive temporarily scanning file')
                return original_replace(a,b)
            with patch.object(app.os, 'replace', side_effect=sometimes_locked), patch.object(app.time,'sleep'):
                self.assertTrue(app.save_state())
            self.assertEqual(counter[0], 2)
            self.assertIn('devotion',app.SAVE_FILE.read_text())

    def test_permanent_file_lock_does_not_crash(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d); app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            app.SAVE_FILE=Path(d)/'khonshu_state.json'
            app.ERROR_LOG=Path(d)/'khonshu_error.log'
            with patch.object(app.os,'replace',side_effect=PermissionError('OneDrive locked')), patch.object(app.time,'sleep'):
                self.assertFalse(app.save_state())
            self.assertTrue((Path(d)/'khonshu_error.log').exists())
            self.assertIn('save failed',(Path(d)/'khonshu_error.log').read_text())

    def test_render_wrap_surrogate_does_not_crash(self):
        app=load_stubbed_application()
        class FakeFont:
            def size(self,t):
                if '\ud800' in t: raise UnicodeError('bad glyph')
                return (len(t)*8,18)
        font=FakeFont()
        lines=app.wrap_text('the moon \ud800 poem: ' + 'A'*200 + '\nsecond line',font,160)
        self.assertTrue(lines)
        self.assertTrue(all(len(x)*8<=160 for x in lines))
        self.assertNotIn('\ud800',''.join(lines))

if __name__=='__main__': unittest.main()
