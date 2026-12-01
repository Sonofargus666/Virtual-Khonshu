import unittest,hashlib
from pathlib import Path
from khonshu_cosmetics import ITEMS,slots,character,background_key,paper_style,ASSETS
from khonshu_treasury import buy_cosmetic,equip_cosmetic,clean_treasury,unequip_slot,reward_task
from khonshu_burn import frame,DURATION
class Cosmetics(unittest.TestCase):
 def test_all_catalog(self):
  self.assertEqual(len(ITEMS),42)
  for k,i in ITEMS.items():
   if i['category']!='papyrus':self.assertTrue((ASSETS/(k+'.png')).is_file(),k)
 def test_slots_and_restore(self):
  t={'balance':1000}
  for k in ('ra','crimsoncloak','staffblue','feather','classic','sparks'):
   t,ok=buy_cosmetic(t,k);self.assertTrue(ok)
  t=clean_treasury(t);self.assertEqual(len(slots(t)),6);self.assertEqual(background_key(t),'ra');self.assertEqual(character(t).size,(325,375));self.assertEqual(paper_style(t)[0],'#e6cfa4')
  self.assertEqual(len(slots(unequip_slot(t,'staff'))),5)
  self.assertEqual(slots(equip_cosmetic(t,'original')[0]),{})
 def test_legacy_alias(self):
  t={'balance':100,'owned':['amber_frame'],'equipped':'amber_frame'}
  self.assertEqual(slots(t)['temple'],'amber');self.assertFalse(buy_cosmetic(t,'amber')[1]);self.assertTrue(equip_cosmetic(t,'amber')[1]);self.assertEqual(slots(clean_treasury(equip_cosmetic(t,'amber')[0]))['temple'],'amber')
 def test_reward_and_animation_independent(self):
  t,n=reward_task({},'one');self.assertEqual(n,10);self.assertEqual(reward_task(t,'one')[1],0);self.assertEqual(frame(0),(0,0,False));self.assertEqual(frame(DURATION),(1,1,True))
