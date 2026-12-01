import ast
import hashlib
import queue
import unittest
from pathlib import Path
from khonshu_notifications import deliver_pending_notifications
from khonshu_pet import compact_bubble_text, PET_WIDTH, PET_HEIGHT

ROOT=Path(__file__).resolve().parent

class NotificationRoutingTests(unittest.TestCase):
 def setUp(self):
  self.inbox=queue.Queue(); self.pet=queue.Queue(); self.toasts=[]
  self.sink=lambda title,message:self.toasts.append((title,message))
 def test_all_types_to_pet_bubble(self):
  messages=[('KHONSHU','JUDGMENT: CHAOTIC'),('KHONSHU - COFFEE BREAK','Coffee. Move.'),('KHONSHU','Finish your task.'),('KHONSHU','Stand behind me.'),('KHONSHU','Your devotion is noted.')]
  for msg in messages:self.inbox.put(msg)
  self.assertEqual(deliver_pending_notifications(self.inbox,pet_mode=True,pet_available=True,pet_commands=self.pet,desktop_send=self.sink),len(messages))
  self.assertEqual(self.toasts,[])
  self.assertEqual([self.pet.get_nowait() for _ in messages],[('bubble',m[1]) for m in messages])
 def test_main_screen_uses_only_toasts(self):
  self.inbox.put(('KHONSHU','The moon observes.'))
  deliver_pending_notifications(self.inbox,pet_mode=False,pet_available=True,pet_commands=self.pet,desktop_send=self.sink)
  self.assertEqual(self.toasts,[('KHONSHU','The moon observes.')]); self.assertTrue(self.pet.empty())
 def test_pet_missing_fallback_to_toast(self):
  self.inbox.put(('KHONSHU','Continue.'))
  deliver_pending_notifications(self.inbox,pet_mode=True,pet_available=False,pet_commands=self.pet,desktop_send=self.sink)
  self.assertEqual(self.toasts,[('KHONSHU','Continue.')]); self.assertTrue(self.pet.empty())
 def test_empty_queue(self):
  self.assertEqual(deliver_pending_notifications(self.inbox,pet_mode=True,pet_available=True,pet_commands=self.pet,desktop_send=self.sink),0)
 def test_compact_bubble(self):
  m=compact_bubble_text('JUDGMENT: DISAPPOINTING BUT ALIVE')
  self.assertIn('JUDGMENT:',m);self.assertLessEqual(len(m),60)
 def test_all_sources_use_one_queue(self):
  s=(ROOT/'virtual_khonshu_v225.py').read_text(encoding='utf8')
  self.assertIn('notification_event_queue.put(("KHONSHU", message))',s)
  self.assertIn('notification_event_queue.put(("KHONSHU - COFFEE BREAK",',s)
  self.assertIn('deliver_pending_notifications(',s)
  self.assertNotIn('coffee_event_queue',s)
 def test_pet_does_not_overwrite_bubble(self):
  s=(ROOT/'khonshu_pet.py').read_text(encoding='utf8')
  self.assertIn('bubbles = BubbleQueue()',s)
  self.assertIn('enqueue_bubble(cmd[1])',s)
  self.assertIn('bubbles.advance(',s)
 def test_design_assets_untouched(self):
  self.assertTrue((ROOT/'APPROVED_DESIGN_LOCK_REFERENCE.png').exists())
  self.assertEqual(PET_WIDTH,224)
  self.assertEqual(PET_HEIGHT,302)
  self.assertTrue((ROOT/'khonshu_approved_source.png').exists())
  from PIL import Image
  with Image.open(ROOT/'khonshu_locked_pet.png') as image:
   bbox=image.convert('RGBA').getchannel('A').getbbox()
   self.assertGreaterEqual(min(bbox[0],bbox[1],image.width-bbox[2],image.height-bbox[3]),6)
  import hashlib
  expected='64323a04ef16e0f320a233fb05e6494ed40caf0871e9c9174a79bfe0fd9f1300'
  actual=hashlib.sha256((ROOT/'thebes_court_empty.png').read_bytes()).hexdigest()
  self.assertEqual(actual, expected)
 def test_all_source_compiles(self):
  for file in ROOT.glob('*.py'):
   ast.parse(file.read_text(encoding='utf8'),filename=str(file))

if __name__=='__main__':unittest.main()
