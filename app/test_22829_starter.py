import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from khonshu_treasury import fresh_treasury, buy_cosmetic, equip_cosmetic
from khonshu_cosmetics import slots, background_key
from test_210_crash import load_stubbed_application

class StarterProfile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.app = load_stubbed_application()
        self.app.BASE_DIR = root / 'Virtual_Khonshu_2_28_30'; self.app.BASE_DIR.mkdir()
        self.app.SAVE_FILE = root/'private'/'khonshu_state.json'
        self.app.SAVE_FILE.parent.mkdir()
    def test_clean_new_profile(self):
        s=self.app.load_state(); self.assertEqual(s['treasury'],fresh_treasury())
        self.assertEqual(slots(s['treasury']),{}); self.assertEqual(background_key(s['treasury']),'original')
        for key in ('tasks','reminders','chat_archive','chat_history','memory_notes'): self.assertEqual(s[key],[])
        self.assertFalse(equip_cosmetic(s['treasury'],'crimsoncloak')[1])
    def test_bundled_seed_cannot_unlock_cosmetics(self):
        (self.app.BASE_DIR/'khonshu_state_seed.json').write_text(json.dumps({'treasury':{'balance':999,'owned':['crimsoncloak'],'slots':{'cloak':'crimsoncloak'}},'memory_notes':['private']}))
        s=self.app.load_state(); self.assertEqual(s['treasury'],fresh_treasury()); self.assertEqual(s['memory_notes'],[])
    def test_existing_balance_not_refilled(self):
        for balance in (0,25,700):
            t={'balance':balance,'owned':['crimsoncloak'],'equipped':'crimsoncloak','slots':{'cloak':'crimsoncloak'},'rewarded_tasks':['done']}
            self.app.SAVE_FILE.write_text(json.dumps({'treasury':t,'devotion':9}))
            s=self.app.load_state(); self.assertEqual(s['treasury'],t); self.assertEqual(s['devotion'],9)
    def test_restart_keeps_purchase(self):
        t,ok=buy_cosmetic(self.app.load_state()['treasury'],'amber_frame'); self.assertTrue(ok)
        self.app.SAVE_FILE.write_text(json.dumps({'treasury':t}))
        self.assertEqual(self.app.load_state()['treasury'],t)
    def test_legacy_migration_preserved(self):
        old=self.app.BASE_DIR.parent/'Virtual_Khonshu_2_28_26'; old.mkdir()
        (old/'khonshu_state.json').write_text(json.dumps({'treasury':{'balance':12,'owned':['crimsoncloak'],'equipped':'crimsoncloak','slots':{'cloak':'crimsoncloak'}}}))
        s=self.app.load_state(); self.assertEqual(s['treasury']['balance'],12); self.assertEqual(slots(s['treasury']),{'cloak':'crimsoncloak'})
    def test_fresh_wallet_independent(self):
        a=fresh_treasury(); a['owned'].append('crimsoncloak'); self.assertEqual(fresh_treasury()['owned'],[])
