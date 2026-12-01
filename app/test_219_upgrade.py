"""2.21 functional tests: versioned counter resets, fidelity, pet transparency."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import test_210_crash

ROOT=Path(__file__).parent
COUNTERS=('devotion','discipline','annoyance','prayers','judgments','notifications','coffee_breaks','choices','chats','blessings')

class NewVersionState(unittest.TestCase):
    def test_old_version_state_migrates_progress_and_saved_facts(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            old=parent/'Virtual_Khonshu_2_20'; old.mkdir()
            new=parent/'Virtual_Khonshu_2_22'; new.mkdir()
            old_state={'devotion':82,'discipline':25,'annoyance':14,'prayers':77,'judgments':8,
                'notifications':12,'coffee_breaks':4,'choices':8,'chats':85,'blessings':17,
                'chat_history':[{'role':'user','content':'keep me?'},{'role':'assistant','content':'no'}],
                'memory_notes':['should reset'], 'coffee_minutes':45, 'coffee_last_minutes':45,
                'startup_sound_enabled':False, 'text_blips_enabled':False, 'pet_position':[23,42]}
            (old/'khonshu_state.json').write_text(json.dumps(old_state))
            app.BASE_DIR=new
            app.SAVE_FILE=new/'khonshu_state.json'
            first=app.load_state()
            self.assertEqual(first['app_version'],'2.28.30')
            for key in COUNTERS:self.assertEqual(first[key],old_state[key],key)
            self.assertEqual(first['chat_history'],[])
            self.assertEqual(first['memory_notes'],['should reset'])
            self.assertEqual(len(first['chat_archive']),2)
            self.assertEqual(first['coffee_minutes'],45)
            self.assertFalse(first['startup_sound_enabled'])
            self.assertFalse(first['text_blips_enabled'])
            self.assertEqual(first['pet_position'],[23,42])
            # Restart within 2.21 keeps its own progress, but not full session history.
            first.update({'prayers':2,'devotion':2,'chats':5,'memory_notes':['lunar note'],
                'chat_history':[{'role':'user','content':'hi'},{'role':'assistant','content':'hello'}]})
            (new/'khonshu_state.json').write_text(json.dumps(first))
            second=app.load_state()
            self.assertEqual((second['prayers'],second['devotion'],second['chats']),(2,2,5))
            self.assertEqual(second['memory_notes'],['lunar note'])
            self.assertEqual(second['chat_history'],[])

    def test_old_version_save_in_new_folder_is_preserved(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            new=Path(d)
            (new/'khonshu_state.json').write_text(json.dumps({'app_version':'2.20','prayers':300,'devotion':300,'coffee_minutes':15}))
            app.BASE_DIR=new
            fresh=app.load_state()
            self.assertEqual(fresh['prayers'],300)
            self.assertEqual(fresh['devotion'],300)
            self.assertEqual(fresh['coffee_minutes'],15)

class ArtworkAndBehavior(unittest.TestCase):
    def test_original_character_unchanged(self):
        current=(ROOT/'khonshu_locked_main.png').read_bytes()
        sha=hashlib.sha256(current).hexdigest()
        recorded=(ROOT/'DESIGN_LOCK.txt').read_text(encoding='utf-8')
        self.assertIn(sha,recorded)

    def test_window_friendly_opacity_has_no_partial_alpha(self):
        with Image.open(ROOT/'khonshu_locked_pet.png') as pic:
            alpha = pic.convert('RGBA').getchannel('A')
            self.assertFalse(any(alpha.histogram()[i] for i in range(1,255)))
            self.assertGreater(alpha.histogram()[255],9000)

    def test_reference_and_approved_background(self):
        self.assertTrue((ROOT/'APPROVED_SCENE_REFERENCE.png').exists())
        with Image.open(ROOT/'approved_court_background.png') as im:
            self.assertEqual(im.size,(466,320))

    def test_all_seven_icons_and_pray_ankh(self):
        for action in ['talk','bless','pray','status','focus','pet','quit']:
            with Image.open(ROOT/f'icon_{action}.png') as im:
                self.assertEqual(im.size,(48,48))
                self.assertEqual(im.mode,'RGBA')
                self.assertIsNotNone(im.getchannel('A').getbbox())
        s=(ROOT/'README_2_21_TR.md').read_text(encoding='utf-8')
        self.assertIn('ankh',s)

    def test_moon_shade_ui_label_and_single_sprite(self):
        source=(ROOT/'virtual_khonshu_v225.py').read_text()
        self.assertIn(('Moon Shade', 'pet'), [(label, action) for label,action,_ in __import__('khonshu_navigation').NAV_ITEMS])
        self.assertIn('THEBES_TEMPLE_LOCKED.png',source)
        self.assertIn('screen.blit(floating_character, character_anchor)',source)
        self.assertEqual(source.count('screen.blit(floating_character, character_anchor)'),1)

    def test_pet_float_fits_window_with_margin(self):
        from khonshu_pet import PET_WIDTH,PET_HEIGHT
        with Image.open(ROOT/'khonshu_locked_pet.png') as im:
            h=im.height;w=im.width
        self.assertGreaterEqual(PET_WIDTH-w,20)
        self.assertGreaterEqual(172-h//2,8)
        self.assertGreaterEqual(PET_HEIGHT-(172+h//2),8)

if __name__=='__main__':unittest.main()
