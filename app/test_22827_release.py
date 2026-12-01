import json, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from khonshu_needs import refresh_energy, add_offering
from khonshu_state_store import read_private_state
from khonshu_shutdown import stop_pet

class Needs(unittest.TestCase):
    def test_legacy_starts_clock_without_penalty(self):
        s={'offer_energy':90,'devotion':12}; self.assertEqual(refresh_energy(s,10000),90)
        self.assertEqual(s['devotion'],12)
    def test_offline_and_fractional(self):
        s={'offer_energy':100,'offer_energy_at':10000}
        self.assertEqual(refresh_energy(s,10000+86400+1799),52)
        self.assertEqual(refresh_energy(s,10000+86400+1800),51)
    def test_zero_never_debt(self):
        s={'offer_energy':1,'offer_energy_at':10000};self.assertEqual(refresh_energy(s,30000),0)
        self.assertEqual(add_offering(s,31000),10);self.assertEqual(refresh_energy(s,32799),10)
        self.assertEqual(refresh_energy(s,32800),9)
    def test_cap_and_clock_rollback(self):
        s={'offer_energy':95,'offer_energy_at':10000};self.assertEqual(add_offering(s,10001),100)
        self.assertEqual(refresh_energy(s,9000),100)

class Profile(unittest.TestCase):
    def test_private_profile_migrates_then_wins(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'Virtual_Khonshu_2_28_26';old.mkdir();new=root/'Virtual_Khonshu_2_28_27';new.mkdir();profile=root/'profile'/'khonshu_state.json';profile.parent.mkdir()
            (old/'khonshu_state.json').write_text(json.dumps({'devotion':20}))
            result,origin=read_private_state(new,profile);self.assertEqual(result['devotion'],20);self.assertTrue(origin.startswith('migrated from'))
            profile.write_text(json.dumps({'devotion':25}));self.assertEqual(read_private_state(new,profile)[0]['devotion'],25)
            self.assertFalse((new/'khonshu_state.json').exists())
    def test_fresh_profile(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);app=root/'app';app.mkdir();profile=root/'profile'/'khonshu_state.json';(app/'khonshu_state_seed.json').write_text('{}')
            self.assertEqual(read_private_state(app,profile),({},'new profile'))
    def test_release_seed(self):
        s=json.loads(Path('khonshu_state_seed.json').read_text());self.assertEqual(s['app_version'],'2.28.30')
        for k in ('devotion','discipline','prayers','chats','annoyance'):self.assertEqual(s[k],0)
        for k in ('chat_history','chat_summary','memory_notes'):self.assertEqual(s[k],[])
        self.assertNotIn('treasury',s)
    def test_release_metadata(self):
        self.assertIn("StringStruct('CompanyName', 'Argus')",Path('windows_version_info.txt').read_text())
        self.assertIn('--version-file',Path('build_standalone_windows.ps1').read_text())

class Shutdown(unittest.TestCase):
    def test_cooperative(self):
        p=Mock(pid=1);p.is_alive.side_effect=[True,False,False,False];q,e=Mock(),Mock();stop_pet(p,q,e)
        q.put_nowait.assert_called_once_with('quit');p.terminate.assert_not_called();q.close.assert_called_once();e.close.assert_called_once()
    def test_escalation(self):
        p=Mock(pid=1);p.is_alive.side_effect=[True,True,True,False];q,e=Mock(),Mock();stop_pet(p,q,e)
        p.terminate.assert_called_once();p.kill.assert_called_once();self.assertEqual(p.join.call_count,3)
    def test_never_started(self):
        p=Mock(pid=None);q,e=Mock(),Mock();stop_pet(p,q,e);p.join.assert_not_called();q.close.assert_called_once()

class Wardrobe(unittest.TestCase):
    def test_all_cloak_masks_preserve_unmasked_pixels_and_alpha(self):
        from PIL import ImageChops
        from khonshu_wardrobe import compose_cloak, frame_mask, CLOAKS
        from khonshu_lunar_focus import animation, FILES
        from khonshu_animation import frames, FILES as ritual_files
        paths={n:animation(n)[0] for n in FILES}
        paths.update({n:frames(n) for n in ritual_files})
        for name,ims in paths.items():
            for i,im in enumerate(ims):
                self.assertIs(compose_cloak(im,name,i,{}),im)
                mask=frame_mask(name,i);self.assertIsNotNone(mask,(name,i));self.assertEqual(mask.size,im.size)
                before=im.tobytes()
                for key in CLOAKS:
                    t={'owned':[key],'slots':{'cloak':key}}
                    out=compose_cloak(im,name,i,t)
                    self.assertEqual(out.getchannel('A').tobytes(),im.getchannel('A').tobytes())
                    diff=ImageChops.difference(out.convert('RGB'),im.convert('RGB'))
                    from PIL import ImageOps
                    inverse=ImageOps.invert(mask)
                    self.assertIsNone(ImageChops.multiply(diff,inverse.convert('RGB')).getbbox(),(name,i,key))
                self.assertEqual(im.tobytes(),before)
    def test_equip_unequip_and_orientation(self):
        from khonshu_lunar_focus import oriented_focus_frame
        from PIL import Image, ImageChops
        t={'owned':['crimsoncloak'],'slots':{'cloak':'crimsoncloak'}}
        for name in ('Writing','Coffee_Spawn','Scarab_Companion','Finish'):
            before=oriented_focus_frame(name,0,(310,310));after=oriented_focus_frame(name,0,(310,310),treasury=t)
            self.assertIsNotNone(ImageChops.difference(before.convert('RGB'),after.convert('RGB')).getbbox(),name)
            left=oriented_focus_frame(name,0,(310,310),'left',t)
            self.assertEqual(left.tobytes(),after.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes())
            self.assertEqual(oriented_focus_frame(name,0,(310,310)).tobytes(),before.tobytes())
