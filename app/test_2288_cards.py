import unittest
from khonshu_navigation import NAV_ITEMS,dock_icon
from khonshu_bazaar_cards import thumbnail,DESCRIPTIONS
from khonshu_cosmetics import ITEMS
import test_2286_inline_panels

class CardAssetsTests(unittest.TestCase):
    def test_uniform_icons(self):
        for _,key,_ in NAV_ITEMS:
            im=dock_icon(key);self.assertEqual(im.size,(22,22));x,y,r,b=im.getbbox();self.assertLessEqual(abs(x-(22-r)),1);self.assertLessEqual(abs(y-(22-b)),1)
    def test_all_catalog_thumbnails_and_descriptions(self):
        self.assertEqual(set(DESCRIPTIONS),set(ITEMS))
        for key in ITEMS:
            self.assertEqual(thumbnail(key).size,(106,82));self.assertTrue(DESCRIPTIONS[key])
    def test_different_items_have_different_previews(self):
        for a,b in [('ra','thoth'),('staffblue','staffgold'),('lapiscloak','crimsoncloak'),('ankh','horus')]:self.assertNotEqual(thumbnail(a).tobytes(),thumbnail(b).tobytes())
    def test_card_preview_and_purchase(self):
        test=test_2286_inline_panels.PanelsTests();test.setUp();test.p.open('bazaar');test.draw();test.click(35,65);key=test.p.selected;self.assertEqual(key,'thoth');self.assertEqual(test.state['treasury']['balance'],1000);test.draw();test.click(65,141);self.assertEqual(test.state['treasury']['balance'],720)
