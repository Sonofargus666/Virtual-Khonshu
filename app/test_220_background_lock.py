"""2.21 background must stay identical to the user-approved artwork."""
from pathlib import Path
from PIL import Image
import hashlib
import unittest

ROOT=Path(__file__).parent
LOCKED_SHA='a782a76121a3bd6ac8fb0ab97929e63279a955ab1021cdfc359b230ec093ee25'
CHARACTER_SHA='ddd1c83e158e38f9a4a68cbe4224d3bea6405cccd14d1a8f41a8cf5a02381be3'

def digest(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()

class ThebesTempleLock(unittest.TestCase):
    def test_locked_temple_is_original_unmodified_file(self):
        self.assertEqual(digest('THEBES_TEMPLE_LOCKED.png'),LOCKED_SHA)
        with Image.open(ROOT/'THEBES_TEMPLE_LOCKED.png') as im:
            self.assertEqual(im.size,(1536,1024))
    def test_render_asset_only_resizes_no_regeneration(self):
        with Image.open(ROOT/'THEBES_TEMPLE_LOCKED.png') as source, Image.open(ROOT/'approved_court_background.png') as display:
            self.assertEqual(display.size,(466,320))
            expected=source.convert('RGB').resize((466,320),Image.Resampling.LANCZOS)
            self.assertEqual(display.convert('RGB').tobytes(),expected.tobytes())
    def test_character_sprite_remains_unchanged(self):
        self.assertEqual(digest('khonshu_locked_main.png'),CHARACTER_SHA)
    def test_main_court_is_a_background_plus_separate_sprite(self):
        code=(ROOT/'virtual_khonshu_v225.py').read_text(encoding='utf8')
        self.assertEqual(code.count('screen.blit(floating_character, character_anchor)'),1)
        self.assertIn("'THEBES_TEMPLE_LOCKED.png'", code)
        self.assertIn('"THEBES PROTOCOL"',code)
        self.assertNotIn('"GOTHIC MOON COURT", True',code)
    def test_fresh_version_save_seed(self):
        import json
        seed=json.loads((ROOT/'khonshu_state_seed.json').read_text())
        self.assertEqual(seed['app_version'],'2.28.30')
        for key in ('devotion','discipline','prayers','judgments','chats','blessings'):
            self.assertEqual(seed[key],0)

if __name__=='__main__':unittest.main()
