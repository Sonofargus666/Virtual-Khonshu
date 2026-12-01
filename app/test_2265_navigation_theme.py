"""Click targets and the real Tk panels; GUI checks run when a display is available."""
import os
from pathlib import Path
import queue
import threading
import unittest
from types import SimpleNamespace
from khonshu_navigation import navigation_layout
from khonshu_windows import CompanionWindows
from khonshu_theme import BG, BUTTON, GOLD
from khonshu_oracle import claim_oracle

class NavigationTests(unittest.TestCase):
    def test_six_dock_shortcuts_and_actions(self):
        self.assertEqual([n for _, n, _ in navigation_layout()], ['talk','bless','reminders','focus','oracle','bazaar','more','pet'])
        self.assertEqual(len({label for label, _, _ in navigation_layout()}),8)
    def test_targets_do_not_overlap_each_other_or_sound_controls(self):
        end=23
        for _, _, (x,y,w,h) in navigation_layout():
            self.assertGreater(x,end)
            self.assertEqual((y,h),(694,44))
            self.assertGreater(w,0)
            end=x+w-1
        self.assertLess(end,1024)
    def test_shared_geometry_and_dispatch(self):
        src=Path(__file__).with_name('virtual_khonshu_v225.py').read_text()
        self.assertIn('pygame.Rect(bounds)) for label, name, bounds in navigation_layout()',src)
        self.assertIn('for label, name, rect in navigation:',src)
        self.assertIn('action(nav_action)',src)
        self.assertIn('inline.open("oracle")',src)

@unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'),'Tk display required')
class PanelTests(unittest.TestCase):
    def setUp(self):
        self.state={'tasks':[], 'reminders':[], 'memory_notes':[], 'chat_archive':[], 'pet_scale':100,'pet_opacity':100}
        self.notifications=[]
        self.panels=CompanionWindows(self.state, threading.RLock(), lambda:True, queue.Queue(), SimpleNamespace(english_style='plain'), lambda *a:self.notifications.append(a))
        if self.panels.root is None:
            self.fail(self.panels.error)
    def tearDown(self):
        self.panels.close()
    def descendants(self,w):
        for child in w.winfo_children():
            yield child
            yield from self.descendants(child)
    def widget(self,win,cls,text=None):
        return next(w for w in self.descendants(win) if w.winfo_class()==cls and (text is None or w.cget('text')==text))
    def test_all_panels_themed_and_visible(self):
        for call in (self.panels.show_history,self.panels.show_notes,self.panels.show_settings,self.panels.show_tasks,self.panels.show_reminders,self.panels.show_audio):
            call()
        claim,_=claim_oracle({},language='en'); self.panels.show_oracle(claim,'THE MOON\'S WHISPER','')
        self.panels.pump()
        self.assertEqual(set(self.panels.windows),{'history','notes','settings','tasks','reminders','audio','oracle'})
        for w in self.panels.windows.values():
            self.assertTrue(w.winfo_viewable())
            self.assertEqual(w.cget('bg'),BG)
            self.assertTrue(any(c.winfo_class()=='Canvas' for c in w.winfo_children()))
            for b in (c for c in self.descendants(w) if c.winfo_class()=='Button'):
                self.assertEqual(b.cget('bg'),BUTTON)
                self.assertEqual(b.cget('highlightcolor'),GOLD)
                if b.winfo_viewable(): self.assertGreater(b.winfo_width(),1)
    def test_task_controls_and_themed_interval_dialog(self):
        p=self.panels;p.show_tasks();p.pump();w=p.windows['tasks']
        entry=self.widget(w,'Entry');entry.insert(0,'Review lecture notes')
        combo=self.widget(w,'TCombobox');combo.set('30')
        self.widget(w,'Button','Add task').invoke();p.pump()
        self.assertEqual(self.state['tasks'][0]['reminder_minutes'],30)
        tree=self.widget(w,'Treeview');ident=tree.get_children()[0];tree.selection_set(ident)
        def answer():
            dialogs=[c for c in w.winfo_children() if c.winfo_class()=='Toplevel']
            if not dialogs:
                w.after(30,answer);return
            dlg=dialogs[0];e=self.widget(dlg,'Entry');e.delete(0,'end');e.insert(0,'45');self.widget(dlg,'Button','OK').invoke()
        w.after(100,answer)
        x,y,width,height=tree.bbox(ident,'interval');tree.event_generate('<Button-1>',x=x+width//2,y=y+height//2);p.pump()
        self.assertEqual(self.state['tasks'][0]['reminder_minutes'],45)
        x,y,width,height=tree.bbox(ident,'check');tree.event_generate('<Button-1>',x=x+width//2,y=y+height//2);p.pump()
        self.assertTrue(self.state['tasks'][0]['done'])
        self.assertTrue(self.notifications)
    def test_dialog_cancel(self):
        p=self.panels;p.show_notes();p.pump();w=p.windows['notes']
        def cancel():
            dialogs=[c for c in w.winfo_children() if c.winfo_class()=='Toplevel']
            if not dialogs:
                w.after(30,cancel);return
            self.widget(dialogs[0],'Button','Cancel').invoke()
        w.after(100,cancel)
        self.widget(w,'Button','Add').invoke()
        self.assertEqual(self.state['memory_notes'],[])
