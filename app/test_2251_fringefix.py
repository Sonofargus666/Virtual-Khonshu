"""v2.25.1: no color-key fringe after resizing; regression and migration tests."""
from __future__ import annotations
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from khonshu_pet import make_fringe_free_sprite
from khonshu_windows import clamp_setting
import test_210_crash

ROOT = Path(__file__).parent
MASTER = ROOT / 'khonshu_locked_pet.png'

class EdgeAndTransparencyTests(unittest.TestCase):
    def test_master_keeps_only_fully_opaque_and_transparent_pixels(self):
        with Image.open(MASTER) as im:
            histogram = im.convert('RGBA').getchannel('A').histogram()
            self.assertEqual(sum(histogram[1:255]), 0)

    def test_resize_has_no_intermediate_alpha_at_many_sizes(self):
        with Image.open(MASTER) as im:
            original = im.convert('RGBA')
            before = original.tobytes()
            for pct in (35, 37, 40, 50, 55, 65, 75, 90, 99, 100):
                with self.subTest(scale=pct):
                    rendered = make_fringe_free_sprite(original, pct)
                    alpha_histogram = rendered.getchannel('A').histogram()
                    self.assertEqual(sum(alpha_histogram[1:255]),0)
                    self.assertGreater(alpha_histogram[255], 0)
            self.assertEqual(original.tobytes(),before)

    def test_resize_correct_dimensions(self):
        im=Image.open(MASTER)
        for pct in (35, 45, 65, 80, 100):
            with self.subTest(scale=pct):
                result=make_fringe_free_sprite(im,pct)
                self.assertEqual(result.size,(round(im.width*pct/100),round(im.height*pct/100)))

    def test_scale_restarts_from_master_without_cumulative_blur(self):
        im=Image.open(MASTER)
        first=make_fringe_free_sprite(im,35)
        _=make_fringe_free_sprite(im,90)
        self.assertEqual(first.tobytes(),make_fringe_free_sprite(im,35).tobytes())
        self.assertEqual(im.size,make_fringe_free_sprite(im,100).size)

    def test_no_opaque_magenta_pixels_that_could_become_holes(self):
        with Image.open(MASTER) as im:
            for pct in (35,60,100):
                result=make_fringe_free_sprite(im,pct)
                magenta=sum(1 for r,g,b,a in result.get_flattened_data() if a==255 and r==255 and g==0 and b==255)
                self.assertEqual(magenta,0)

    def test_original_locked_assets_hashes_unchanged(self):
        manifest=json.loads((ROOT/'LOCKED_ASSET_SHA256.json').read_text('utf8'))
        for fname,digest in manifest.items():
            self.assertEqual(hashlib.sha256((ROOT/fname).read_bytes()).hexdigest(),digest)

class WindowSettingsAndMigrationTests(unittest.TestCase):
    def test_motion_is_user_setting_without_changing_artwork(self):
        source=(ROOT/'virtual_khonshu_v225.py').read_text('utf8')
        pet=(ROOT/'khonshu_pet.py').read_text('utf8')
        panels=(ROOT/'khonshu_windows.py').read_text('utf8')
        self.assertIn('"pet_motion": "float"',source)
        self.assertIn("mode == 'dynamic'",pet)
        self.assertIn("desktop_motion_offset(pet_motion, tick, scale_pct, patrol,",pet)
        self.assertIn("('still', 'Still · no bobbing')",panels)

    def test_settings_slider_writes_debounced(self):
        source=(ROOT/'khonshu_windows.py').read_text('utf8')
        self.assertIn('win.after(100, send_settings)',source)
        self.assertIn('win.after_cancel(pending_save',source)
        self.assertIn('close_settings()',source)

    def test_blank_fact_edit_refused_instead_of_deleting(self):
        source=(ROOT/'khonshu_windows.py').read_text('utf8')
        self.assertIn('Use Delete to remove a saved fact.',source)

    def test_previous_225_settings_and_progress_migrate(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            old=parent/'Virtual_Khonshu_2_25'; old.mkdir()
            new=parent/'Virtual_Khonshu_2_25_1'; new.mkdir()
            old_state={'app_version':'2.25','devotion':42,'chats':13,
                       'memory_notes':['Nox is a raven'],
                       'chat_archive':[{'role':'user','content':'hello'}],
                       'pet_scale':35,'pet_opacity':20,'english_style':'mythic',
                       'coffee_minutes':30}
            (old/'khonshu_state.json').write_text(json.dumps(old_state))
            app.BASE_DIR=new;app.SAVE_FILE=new/'khonshu_state.json'
            result=app.load_state()
            self.assertEqual(result['app_version'],'2.28.30')
            self.assertEqual(result['devotion'],42)
            self.assertEqual(result['chats'],13)
            self.assertEqual(result['memory_notes'],['Nox is a raven'])
            self.assertEqual(result['chat_archive'],[{'role':'user','content':'hello'}])
            self.assertEqual(result['pet_scale'],35)
            self.assertEqual(result['pet_opacity'],20)
            self.assertEqual(result['pet_motion'],'float')

    def test_saved_still_setting_migrates(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as tmp:
            old=Path(tmp)/'Virtual_Khonshu_2_25';old.mkdir()
            new=Path(tmp)/'Virtual_Khonshu_2_25_1';new.mkdir()
            (old/'khonshu_state.json').write_text(json.dumps({'pet_motion':'still','pet_scale':60,'pet_opacity':50}))
            app.BASE_DIR=new;app.SAVE_FILE=new/'khonshu_state.json'
            self.assertEqual(app.load_state()['pet_motion'],'still')

if __name__=='__main__':unittest.main()
