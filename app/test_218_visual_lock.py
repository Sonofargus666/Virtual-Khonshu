"""2.21 locked sprite and statue geometry checks."""
import ast,unittest
from pathlib import Path
from PIL import Image
from khonshu_pet import PET_WIDTH,PET_HEIGHT
R=Path(__file__).parent
class CloakAndAnubis(unittest.TestCase):
 def test_sources_compile(self):
  for p in R.glob('*.py'):ast.parse(p.read_text(encoding='utf8'),filename=str(p))
 def test_pet_and_main_sprite_have_alpha_margin(self):
  for name in ('khonshu_locked_main.png','khonshu_locked_pet.png'):
   im=Image.open(R/name).convert('RGBA');x1,y1,x2,y2=im.getchannel('A').getbbox()
   self.assertGreaterEqual(min(x1,y1,im.width-x2,im.height-y2),8)
 def test_sprite_is_fuller_and_pet_is_compact(self):
  main=Image.open(R/'khonshu_locked_main.png').convert('RGBA')
  self.assertGreater(main.getchannel('A').getbbox()[2]-main.getchannel('A').getbbox()[0],235)
  self.assertLessEqual(PET_WIDTH,245)
  self.assertLessEqual(PET_HEIGHT,315)
 def test_one_single_bob_sprite(self):
  s=(R/'virtual_khonshu_v225.py').read_text('utf8')
  self.assertEqual(s.count('screen.blit(floating_character,'),1)
  self.assertIn('main_hover_offset',s)
  self.assertNotIn('staff_offset',s)
 def test_no_altar(self):
  ss=(R/'khonshu_pet.py').read_text('utf8')
  self.assertNotIn('altar_photo',ss)
  self.assertIn('Preview coffee speech',ss)
 def test_scene_and_script_version(self):
  with Image.open(R/'approved_court_background.png') as im:
   self.assertEqual(im.size,(466,320))
  self.assertIn('v225.py',(R/'KHONSHU_2_BASLAT.bat').read_text())
if __name__=='__main__':unittest.main()
