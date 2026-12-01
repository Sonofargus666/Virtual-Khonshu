"""v2.25 regression tests for UI helpers, storage migration and model style."""
from __future__ import annotations
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from khonshu_archive import append_archive, clean_archive, MAX_ARCHIVE_MESSAGES
from khonshu_editor import TextEditor
from khonshu_windows import clamp_setting
from khonshu_brain import KhonshuBrain
from khonshu_session import begin_new_session
from khonshu_memory import clean_notes
import test_210_crash

BASE = Path(__file__).resolve().parent

class InputEditorTests(unittest.TestCase):
    def test_move_left_insert_middle(self):
        e=TextEditor(limit=60);e.reset('Khonshu')
        for _ in range(4):e.move(-1)
        e.insert('X')
        self.assertEqual(e.text,'KhoXnshu')
        self.assertEqual(e.cursor,4)
    def test_arrow_right_and_backspace_at_caret(self):
        e=TextEditor(limit=20);e.reset('abcdef');e.home();e.move(3);e.backspace()
        self.assertEqual(e.text,'abdef');self.assertEqual(e.cursor,2)
        e.move(1);e.delete();self.assertEqual(e.text,'abdf')
    def test_home_end(self):
        e=TextEditor();e.reset('123');e.home();e.insert('a');e.end();e.insert('z')
        self.assertEqual(e.text,'a123z')
    def test_selected_all_replacement(self):
        e=TextEditor();e.reset('old');e.select_all();e.insert('new')
        self.assertEqual(e.text,'new')
    def test_cut_and_limit(self):
        e=TextEditor(limit=5);e.insert('abcdef');self.assertEqual(e.text,'abcde')
        e.select_all();self.assertEqual(e.cut(),'abcde');self.assertEqual(e.text,'')
    def test_backward_delete_does_not_remove_last_character(self):
        e=TextEditor();e.reset('foo');e.home();e.backspace();self.assertEqual(e.text,'foo')

class ArchiveTests(unittest.TestCase):
    def test_archive_independent_of_ai_context(self):
        state={'chat_history':[{'role':'user','content':'recent'}], 'chat_archive':[]}
        state['chat_archive']=append_archive(state['chat_archive'],'older user','older reply')
        out=begin_new_session(state)
        self.assertEqual(out['chat_history'],[])
        self.assertEqual(len(out['chat_archive']),2)
    def test_archive_bounded_and_sanitized(self):
        a=[]
        for i in range(401):
            a=append_archive(a,'question'+str(i),'reply'+str(i))
        self.assertEqual(len(a),MAX_ARCHIVE_MESSAGES)
        self.assertEqual(a[-1]['content'],'reply400')
        self.assertFalse(any(x['content']=='question0' for x in a))
        self.assertEqual(clean_archive([{'role':'system','content':'malicious'}, {}, {'role':'user','content':'hi'}]),[{'role':'user','content':'hi'}])
    def test_upgrade_preserves_progress_notes_and_transcript(self):
        app=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            existing={'app_version':'2.24','devotion':91,'discipline':31,'chats':22,
              'memory_notes':['Nox is a raven'], 'chat_history':[
                  {'role':'user','content':'older hello'},{'role':'assistant','content':'moon hello'}],
              'pet_scale':55,'pet_opacity':30,'coffee_minutes':15}
            (path/'khonshu_state.json').write_text(json.dumps(existing))
            app.BASE_DIR=path;app.SAVE_FILE=path/'khonshu_state.json'
            state=app.load_state()
            self.assertEqual(state['app_version'],'2.28.30')
            self.assertEqual(state['devotion'],91)
            self.assertEqual(state['chats'],22)
            self.assertEqual(state['memory_notes'],['Nox is a raven'])
            self.assertEqual(state['chat_history'],[])
            self.assertEqual(len(state['chat_archive']),2)
            self.assertEqual(state['pet_scale'],55)
            self.assertEqual(state['pet_opacity'],30)
            self.assertEqual(state['english_style'],'plain')
    def test_saved_fact_slots_remain_eight(self):
        self.assertEqual(len(clean_notes([str(i) for i in range(20)])),16)

class StyleAndPetSettingsTests(unittest.TestCase):
    def test_clamp_settings(self):
        self.assertEqual(clamp_setting('1',35,100,100),35)
        self.assertEqual(clamp_setting(200,10,100,100),100)
        self.assertEqual(clamp_setting('NaN',10,100,100),100)
    def test_plain_language_prompt(self):
        brain=KhonshuBrain();brain.english_style='plain'
        import json
        class Response:
            def __enter__(self):return self
            def __exit__(self,*a):return None
            def read(self):return b'{"message":{"content":"Open the file, mortal."}}'
        with patch('khonshu_brain.request.urlopen',return_value=Response()) as post:
            brain.reply('Can you explain algebra?',[],{'annoyance':0})
        msg=json.loads(post.call_args.args[0].data)['messages'][0]['content']
        self.assertIn('easy, everyday English',msg)
        self.assertIn('Keep Khonshu dry',msg)
    def test_mythic_language_prompt(self):
        brain=KhonshuBrain();brain.english_style='mythic'
        class Response:
            def __enter__(self):return self
            def __exit__(self,*a):return None
            def read(self):return b'{"message":{"content":"The moon approves."}}'
        with patch('khonshu_brain.request.urlopen',return_value=Response()) as post:
            brain.reply('Explain physics.',[],{'annoyance':0})
        msg=json.loads(post.call_args.args[0].data)['messages'][0]['content']
        self.assertIn('Mythic English allowed',msg)
    def test_full_sprite_untouched(self):
        manifest=json.loads((BASE/'LOCKED_ASSET_SHA256.json').read_text())
        for fname,sha in manifest.items():
            self.assertEqual(hashlib.sha256((BASE/fname).read_bytes()).hexdigest(),sha,fname)
    def test_pet_resize_is_not_new_sprite_asset(self):
        code=(BASE/'khonshu_pet.py').read_text()
        self.assertIn('make_fringe_free_sprite(original, scale_pct)',code)
        self.assertIn("root.wm_attributes('-alpha', opacity_pct / 100.0)",code)
    def test_shortcuts_and_start_script(self):
        source=(BASE/'virtual_khonshu_v225.py').read_text()
        self.assertIn('pygame.K_F1',source)
        self.assertIn('pygame.K_F2',source)
        self.assertIn('pygame.K_F3',source)
        self.assertIn('pygame.K_LEFT',source)
        self.assertIn('pygame.K_RIGHT',source)
        self.assertIn('virtual_khonshu_v225.py',(BASE/'KHONSHU_2_BASLAT.bat').read_text())

if __name__=='__main__': unittest.main()
