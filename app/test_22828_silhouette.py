import unittest
from PIL import Image, ImageChops
from khonshu_cosmetics import ROOT, ITEMS, character, ASSETS
from khonshu_wardrobe import CLOAKS, compose_cloak, frame_mask
from khonshu_materials import protection_mask
from khonshu_lunar_focus import FILES, animation, oriented_focus_frame
from khonshu_animation import FILES as RITUALS, frames

def equip(*keys):
    return {'owned':list(keys), 'slots':{ITEMS[k]['category']:k for k in keys}}

def rgb_diff(a,b):
    return ImageChops.difference(a.convert('RGB'),b.convert('RGB'))

class Silhouette(unittest.TestCase):
    def test_idle_all_materials_exact_original_alpha(self):
        base=character({})
        for k in ITEMS:
            if ITEMS[k]['category'] in ('cloak','staff'):
                with self.subTest(k=k):
                    result=character(equip(k))
                    self.assertEqual(result.getchannel('A').tobytes(),base.getchannel('A').tobytes())
                    self.assertIsNotNone(rgb_diff(base,result).getbbox())
    def test_idle_all_cloaks_preserve_face_and_throat(self):
        base=character({});guard=protection_mask(base.size,'Idle').convert('RGB')
        for k in CLOAKS:
            self.assertIsNone(ImageChops.multiply(rgb_diff(base,character(equip(k))),guard).getbbox(),k)
    def test_all_animation_cloaks_face_and_silhouette(self):
        clips={n:animation(n)[0] for n in FILES}
        clips.update({n:frames(n) for n in RITUALS})
        count=0
        for name,seq in clips.items():
            for i,base in enumerate(seq):
                guard=protection_mask(base.size,name,i).convert('RGB')
                self.assertIsNotNone(frame_mask(name,i).getbbox(),(name,i))
                for k in CLOAKS:
                    out=compose_cloak(base,name,i,equip(k));diff=rgb_diff(base,out)
                    self.assertEqual(out.getchannel('A').tobytes(),base.getchannel('A').tobytes(),(name,i,k))
                    self.assertIsNone(ImageChops.multiply(diff,guard).getbbox(),(name,i,k))
                    self.assertIsNotNone(diff.getbbox(),(name,i,k))
                    count+=1
        self.assertEqual(count,540)
    def test_break_fabric_coverage_and_furniture(self):
        for name in ('Coffee_Spawn','Scarab_Companion'):
            for i,base in enumerate(animation(name)[0]):
                out=compose_cloak(base,name,i,equip('lapiscloak'))
                m=frame_mask(name,i);w,h=base.size
                self.assertGreater(m.histogram()[255],10000,(name,i))
                # Bottom-center runner and front of desk are outside the actor mask.
                box=(round(w*.40),round(h*.68),round(w*.87),round(h*.90))
                self.assertEqual(base.crop(box).tobytes(),out.crop(box).tobytes(),(name,i))
    def test_cloak_and_staff_combined_idle(self):
        base=character({});out=character(equip('crimsoncloak','staffblue'))
        self.assertEqual(base.getchannel('A').tobytes(),out.getchannel('A').tobytes())
        self.assertNotEqual(out.tobytes(),character(equip('crimsoncloak')).tobytes())
        self.assertNotEqual(out.tobytes(),character(equip('staffblue')).tobytes())
        self.assertEqual(character({}).tobytes(),base.tobytes())
    def test_flip_after_layering(self):
        t=equip('greencloak')
        for n in ('Writing','Coffee_Spawn','Scarab_Companion','Finish'):
            for i in range(len(animation(n)[0])):
                r=oriented_focus_frame(n,i,(202,234),'right',t)
                l=oriented_focus_frame(n,i,(202,234),'left',t)
                self.assertEqual(r.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes(),l.tobytes())
    def test_idle_accessories_remain_available(self):
        # Physical ornaments and magical effects are allowed to extend beyond
        # the costume silhouette; they must not be clipped by material logic.
        for k in ITEMS:
            if ITEMS[k]['category'] in ('adorn','effect'):
                self.assertNotEqual(character(equip(k)).tobytes(),character({}).tobytes(),k)
