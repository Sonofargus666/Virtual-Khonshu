"""New runtime settings and geometry checks for the chosen Moon Theatre."""
import os, queue, threading, unittest, tempfile, json
from pathlib import Path
from types import SimpleNamespace
from khonshu_pet import facing_direction, apply_pet_visibility
from khonshu_navigation import navigation_layout
from khonshu_windows import CompanionWindows
import test_210_crash

class OrientationTests(unittest.TestCase):
    def test_face_center(self):
        self.assertEqual(facing_direction('auto', 0, 150, 1200), 'right')
        self.assertEqual(facing_direction('auto', 1040, 150, 1200), 'left')
    def test_hysteresis(self):
        self.assertEqual(facing_direction('auto',525,150,1200,'left'),'left')
        self.assertEqual(facing_direction('auto',525,150,1200,'right'),'right')
    def test_manual_direction(self):
        self.assertEqual(facing_direction('right',1040,150,1200),'right')
        self.assertEqual(facing_direction('left',0,150,1200),'left')
    def test_layer_setting_on_show(self):
        flags=[]
        root=SimpleNamespace(deiconify=lambda:None,lift=lambda:None,wm_attributes=lambda *v:flags.append(v))
        self.assertTrue(apply_pet_visibility(root,'show',topmost=False))
        self.assertEqual(flags,[('-topmost',False)])
    def test_migrate_new_settings(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d); app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            (Path(d)/'khonshu_state.json').write_text(json.dumps({'pet_facing':'left','pet_topmost':False,'main_motion':False,'papyrus_tasks':False,'pet_scale':65}))
            st=app.load_state()
            self.assertEqual(st['pet_facing'],'left'); self.assertFalse(st['pet_topmost']); self.assertFalse(st['main_motion']); self.assertFalse(st['papyrus_tasks']); self.assertEqual(st['pet_scale'],65)
    def test_dock_is_centered(self):
        items=navigation_layout(); start=items[0][2][0]; x,y,w,h=items[-1][2]
        self.assertLessEqual(abs(start-(1024-x-w)),1)
        self.assertGreater(y,680)

@unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'),'Tk display required')
class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.state={'tasks':[], 'reminders':[], 'memory_notes':[], 'chat_archive':[]}
        self.q=queue.Queue(); self.saves=[]; self.audio=[]
        self.p=CompanionWindows(self.state,threading.RLock(),lambda:self.saves.append(dict(self.state)),self.q,SimpleNamespace(english_style='plain'),update_audio=lambda *a:self.audio.append(a))
        self.assertIsNotNone(self.p.root,self.p.error)
        self.p.show_settings(); self.p.pump(); self.w=self.p.windows['settings']
        self.book=next(c for c in self.w.winfo_children() if c.winfo_class()=='TNotebook')
    def tearDown(self): self.p.close()
    def children(self,w):
        for c in w.winfo_children():
            yield c
            yield from self.children(c)
    def widget(self, name):
        return next(c for c in self.children(self.w) if c.winfo_class() in ('Checkbutton','Radiobutton','Button') and c.cget('text')==name)
    def test_all_tabs_have_visible_content(self):
        self.assertEqual([self.book.tab(i,'text') for i in self.book.tabs()],['Appearance','Moon Shade','Chat & Oracle','Notifications','Audio','Data'])
        for tab in self.book.tabs():
            self.book.select(tab); self.p.pump()
            frame=self.w.nametowidget(tab)
            self.assertTrue(frame.winfo_viewable())
            for c in frame.winfo_children():
                self.assertGreater(c.winfo_height(),1)
                self.assertLessEqual(c.winfo_y()+c.winfo_height(), frame.winfo_height()+2, f'clipped: {c}')
    def test_settings_changes_are_saved_and_sent(self):
        self.widget('Always face left').invoke(); self.widget('Always on top').invoke(); self.widget('Animate Khonshu in the main theatre').invoke(); self.widget('Mythic English · theatrical').invoke(); self.widget('Dialogue typing effects').invoke()
        self.widget('Close').invoke()
        self.assertEqual(self.state['pet_facing'],'left'); self.assertFalse(self.state['pet_topmost']); self.assertFalse(self.state['main_motion']); self.assertEqual(self.p.brain.english_style,'mythic'); self.assertFalse(self.state['text_blips_enabled']); self.assertTrue(self.saves); self.assertTrue(self.audio)
        cmd,settings=self.q.get_nowait(); self.assertEqual(cmd,'settings'); self.assertEqual(settings['pet_facing'],'left'); self.assertFalse(settings['pet_topmost'])
