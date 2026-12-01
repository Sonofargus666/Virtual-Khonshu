"""Checklist, daily entitlement and audio regression tests."""
from datetime import date
from pathlib import Path
import json
import tempfile
import unittest
from khonshu_tasks import clean_tasks, add_task, set_task_done, MAX_TASKS
from khonshu_oracle import claim_oracle, clean_oracle_claim
from test_210_crash import load_stubbed_application

D = date(2026,11,24)

class DailyOracle(unittest.TestCase):
    def test_first_claim(self):
        claim, fresh = claim_oracle({}, D, 'tr')
        self.assertTrue(fresh)
        self.assertEqual(claim['day'], D.isoformat())
        self.assertEqual(claim['language'], 'tr')

    def test_no_second_claim_after_language_change_and_json_roundtrip(self):
        first, _ = claim_oracle({}, D, 'en')
        second, fresh = claim_oracle(json.loads(json.dumps(first)), D, 'tr')
        self.assertFalse(fresh)
        self.assertEqual(first, second)

    def test_next_day_unlocks(self):
        first, _ = claim_oracle({}, D, 'en')
        second, fresh = claim_oracle(first, date(2026,11,25), 'tr')
        self.assertTrue(fresh)
        self.assertEqual(second['language'], 'tr')

    def test_clock_backwards_no_additional_claim(self):
        first, _ = claim_oracle({}, D)
        second, fresh = claim_oracle(first, date(2026,11,23))
        self.assertFalse(fresh)
        self.assertEqual(first,second)

    def test_invalid_data(self):
        self.assertEqual(clean_oracle_claim({'day':'nonsense'}), {})
        self.assertEqual(clean_oracle_claim('bad'), {})

class Checklist(unittest.TestCase):
    def setUp(self):
        self.tasks, self.a = add_task([], 'Read chapter 3')
        self.tasks, self.b = add_task(self.tasks, 'Submit homework')
        self.tasks, self.c = add_task(self.tasks, 'Water plants')
        self.tasks.reverse()  # Explicit fixture order for existing scheduling tests.

    def test_task_order_and_context(self):
        tasks, msg = set_task_done(self.tasks,self.a,True)
        self.assertTrue(tasks[0]['done'])
        self.assertIn('Submit homework',msg)
        self.assertFalse(self.tasks[0]['done'])

    def test_out_of_order_completion(self):
        tasks, msg = set_task_done(self.tasks,self.b,True)
        self.assertIn('Read chapter 3',msg)
        self.assertTrue(tasks[1]['done'])

    def test_no_duplicate_notification(self):
        tasks, _ = set_task_done(self.tasks,self.a,True)
        _, msg = set_task_done(tasks,self.a,True)
        self.assertIsNone(msg)

    def test_reopen_is_silent(self):
        tasks, _ = set_task_done(self.tasks,self.a,True)
        tasks,msg = set_task_done(tasks,self.a,False)
        self.assertFalse(tasks[0]['done'])
        self.assertIsNone(msg)

    def test_all_complete(self):
        tasks = self.tasks
        for ident in [self.a,self.b,self.c]:
            tasks,msg = set_task_done(tasks,ident,True)
        self.assertTrue(all(t['done'] for t in tasks))
        self.assertIn('All tasks complete',msg)

    def test_empty_invalid_and_capacity(self):
        self.assertEqual(add_task([], '  '),([],None))
        self.assertEqual(clean_tasks([{},None]),[])
        many = [{'id':str(i),'title':f'Task {i}','done':False} for i in range(MAX_TASKS)]
        self.assertIsNone(add_task(many,'extra')[1])
        self.assertEqual(len(clean_tasks(many+many)),MAX_TASKS)

    def test_missing_id(self):
        tasks,msg=set_task_done(self.tasks,'nope',True)
        self.assertEqual(tasks,self.tasks)
        self.assertIsNone(msg)

class StateMigration(unittest.TestCase):
    def test_task_oracle_audio_roundtrip(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            old=root/'Virtual_Khonshu_2_26'; old.mkdir()
            new=root/'Virtual_Khonshu_2_26_1'; new.mkdir()
            tasks, ident=add_task([], 'Ödevimi bitir')
            tasks,_=set_task_done(tasks,ident,True)
            claim,_=claim_oracle({},D,'tr')
            prior={'tasks':tasks,'oracle_claim':claim,'startup_volume':19,'blip_volume':0,
                   'startup_sound_enabled':False,'text_blips_enabled':True,'devotion':21}
            (old/'khonshu_state.json').write_text(json.dumps(prior),encoding='utf8')
            app.BASE_DIR=new; app.SAVE_FILE=new/'khonshu_state.json'
            app.state=app.load_state()
            for key,value in prior.items(): self.assertEqual(app.state[key],value)
            self.assertTrue(app.save_state())
            current=app.load_state()
            for key,value in prior.items(): self.assertEqual(current[key],value)
            _, fresh=claim_oracle(current['oracle_claim'],D,'en')
            self.assertFalse(fresh)

    def test_invalid_volume_bounds(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d); app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            (Path(d)/'khonshu_state.json').write_text(json.dumps({'startup_volume':-1,'blip_volume':500}))
            current=app.load_state()
            self.assertEqual(current['startup_volume'],0)
            self.assertEqual(current['blip_volume'],100)
