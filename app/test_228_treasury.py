import unittest, os, queue, threading, tempfile, json
from pathlib import Path
from types import SimpleNamespace
from khonshu_treasury import clean_treasury, reward_task, buy_cosmetic, equip_cosmetic, CATALOG
from khonshu_navigation import navigation_layout
from khonshu_windows import CompanionWindows
import test_210_crash

class Treasury(unittest.TestCase):
    def test_clean_malformed(self):
        self.assertEqual(clean_treasury({'balance':-5,'owned':['bad',{},'amber_frame','amber_frame'],'equipped':'bad','rewarded_tasks':['a','a',None]}), {'balance':0,'owned':['amber_frame'],'equipped':'original','rewarded_tasks':['a']})
    def test_once_per_task(self):
        t,n=reward_task({},'first'); self.assertEqual(n,10)
        t,n=reward_task(t,'first'); self.assertEqual(n,0); self.assertEqual(t['balance'],10)
        t,n=reward_task(t,'second'); self.assertEqual(t['balance'],20)
    def test_cannot_spend_unearned(self):
        t,ok=buy_cosmetic({'balance':39},'amber_frame'); self.assertFalse(ok); self.assertEqual(t['balance'],39)
        self.assertFalse(equip_cosmetic(t,'amber_frame')[1])
    def test_purchase_equipment(self):
        t,ok=buy_cosmetic({'balance':100},'amber_frame'); self.assertTrue(ok); self.assertEqual(t['balance'],60); self.assertEqual(t['equipped'],'amber_frame')
        t,ok=buy_cosmetic(t,'amber_frame'); self.assertFalse(ok); self.assertEqual(t['balance'],60)
        t,ok=equip_cosmetic(t,'original'); self.assertTrue(ok); self.assertEqual(t['equipped'],'original'); self.assertIn('amber_frame',t['owned'])
        self.assertEqual(equip_cosmetic(t,'amber_frame')[0]['equipped'],'amber_frame')
    def test_saved_treasury(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d); app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            t,_=buy_cosmetic({'balance':80,'rewarded_tasks':['abc']},'amber_frame')
            (Path(d)/'khonshu_state.json').write_text(json.dumps({'treasury':t}))
            self.assertEqual(app.load_state()['treasury'],t)
    def test_dock_geometry(self):
        items=navigation_layout(); self.assertEqual(len(items),8)
        self.assertIn(('Blessing','bless'),[(l,a) for l,a,_ in items])
        for _,_,(x,y,w,h) in items:
            self.assertGreaterEqual(x,0); self.assertLessEqual(x+w,1024); self.assertLessEqual(y+h,740)
        self.assertEqual(len({b[2] for _,_,b in items}),1)

@unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'),'Tk display required')
class TreasuryUI(unittest.TestCase):
    def setUp(self):
        self.state={'tasks':[], 'reminders':[], 'memory_notes':[], 'chat_archive':[], 'treasury':{'balance':30}}
        self.events=[]; self.saves=[]
        self.p=CompanionWindows(self.state,threading.Lock(),lambda:(self.saves.append(json.dumps(self.state)) or True),queue.Queue(),SimpleNamespace(english_style='plain'),notify=lambda *a:self.events.append(a))
        self.assertIsNotNone(self.p.root,self.p.error)
    def tearDown(self): self.p.close()
    def descendants(self,w):
        for c in w.winfo_children():
            yield c
            yield from self.descendants(c)
    def widget(self,w,kind,text=None):
        return next(c for c in self.descendants(w) if c.winfo_class()==kind and (text is None or c.cget('text')==text))
    def test_complete_buy_restore_and_no_duplicate(self):
        self.p.show_tasks(); self.p.pump(); w=self.p.windows['tasks']
        self.widget(w,'Entry').insert(0,'Read lecture notes'); self.widget(w,'Button','Add task').invoke(); self.p.pump()
        tree=self.widget(w,'Treeview'); ident=tree.get_children()[0]; tree.selection_set(ident)
        def toggle():
            x,y,width,height=tree.bbox(ident,'check');tree.event_generate('<Button-1>',x=x+width//2,y=y+height//2)
        toggle(); self.p.pump()
        self.assertEqual(self.state['treasury']['balance'],40); self.assertIn('+10 Moon Shards',self.events[-1][1])
        toggle(); toggle(); self.p.pump(); self.assertEqual(self.state['treasury']['balance'],40)
        self.p.show_bazaar(); self.p.pump(); b=self.p.windows['bazaar']
        combo=self.widget(b,'TCombobox');combo.set('Temple Decorations');combo.event_generate('<<ComboboxSelected>>');self.p.pump()
        market=self.widget(b,'Treeview');market.selection_set('amber');market.event_generate('<<TreeviewSelect>>');self.p.pump()
        self.widget(b,'Button','Unlock · 40 MS').invoke(); self.p.pump()
        self.assertEqual(self.state['treasury']['balance'],0); self.assertEqual(self.state['treasury']['equipped'],'amber')
        self.widget(b,'Button','Restore original look').invoke(); self.p.pump(); self.assertEqual(self.state['treasury']['equipped'],'original')
        self.assertIn('amber',self.state['treasury']['owned']); self.assertTrue(self.saves)
        self.assertTrue(all(c.winfo_height()>1 for c in self.descendants(b) if c.winfo_class()=='Button' and c.winfo_viewable()))
