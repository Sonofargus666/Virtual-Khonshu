import ast, hashlib, json, unittest, wave
from pathlib import Path
from datetime import date
from unittest.mock import Mock
from khonshu_animation import frames, ritual_layout, active_ritual, duration, ROOT
from khonshu_oracle import claim_oracle
import test_2286_inline_panels as panels

class RitualTests(unittest.TestCase):
    def test_locked_animation_bytes_and_geometry(self):
        locked=json.loads((ROOT/'DESIGN_LOCK.json').read_text())
        for kind in ('oracle','blessing'):
            file=ROOT/(kind+'.gif')
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),locked[file.name])
            size,offset=ritual_layout(kind)
            self.assertEqual(size[0],size[1]); self.assertEqual(len(frames(kind)),8)
            for im in frames(kind):
                self.assertEqual(im.size,(443,443)); self.assertEqual(im.getpixel((0,0))[3],0)
    def test_timeline_is_nonblocking_and_ends(self):
        for kind in ('oracle','blessing'):
            self.assertIsNone(active_ritual((kind,100),99))
            self.assertEqual(active_ritual((kind,100),100),(kind,0))
            self.assertEqual(active_ritual((kind,100),100+duration(kind)-1),(kind,7))
            self.assertIsNone(active_ritual((kind,100),100+duration(kind)))
    def test_same_reading_even_after_reopen_or_language_change(self):
        d=date(2026,11,25); a,fresh=claim_oracle({},d,'en');self.assertTrue(fresh)
        b,fresh=claim_oracle(a,d,'tr');self.assertFalse(fresh);self.assertEqual(a,b)
    def test_replay_button_and_no_stale_panel_claim(self):
        c=panels.PanelsTests();c.setUp();c.state['oracle_claim']=claim_oracle({},date(2026,11,25))[0]
        c.p.oracle={'text':'old'};c.p.open('oracle');self.assertIsNone(c.p.oracle)
        c.draw();c.click(500,160);c.p.action.assert_called_once_with('oracle')
    def test_sound_assets_and_controls(self):
        for kind in ('oracle','blessing'):
            with wave.open('khonshu_'+kind+'_ritual.wav','rb') as w:
                self.assertEqual(w.getframerate(),44100);self.assertEqual(w.getnchannels(),1)
                self.assertGreater(w.getnframes(),44100);self.assertNotEqual(w.readframes(w.getnframes()),b'\0'*(w.getnframes()*2))
        c=panels.PanelsTests();c.setUp();c.p.open('settings');c.p.section=4;c.draw();c.click(65,165);c.audio.assert_called_with('oracle');c.click(210,165);c.audio.assert_called_with('blessing')
        c.p.change('ritual_sound_enabled',False);self.assertFalse(c.state['ritual_sound_enabled']);c.audio.assert_called_with()
    def test_actual_action_replay_without_fresh_guard(self):
        # Execute the real nested Oracle branch with mocked UI and save callbacks.
        tree=ast.parse(Path('virtual_khonshu_v225.py').read_text())
        branch=next(n for n in ast.walk(tree) if isinstance(n,ast.If) and ast.unparse(n.test)=="name == 'oracle'" and any('claim_oracle' in ast.unparse(x) for x in n.body))
        from threading import RLock
        saved=claim_oracle({},date.today(),'en')[0];state={'oracle_claim':saved,'oracle_language':'tr'}
        env=dict(state=state,state_lock=RLock(),claim_oracle=claim_oracle,save_state=lambda:True,stop_chat_entry=Mock(),cancel_pending_reply=Mock(),set_message=Mock(),inline=Mock(),start_ritual=Mock(),active_choice='old')
        exec(compile(ast.Module(body=branch.body,type_ignores=[]),'oracle_branch','exec'),env)
        self.assertEqual(state['oracle_claim'],saved);env['start_ritual'].assert_called_once_with('oracle');env['inline'].open.assert_called_once_with('oracle');self.assertIsNone(env['active_choice']);env['cancel_pending_reply'].assert_called_once()
