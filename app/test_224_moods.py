"""Offline deterministic regression tests for 2.24 behavior and safety."""
from __future__ import annotations
import unittest
from pathlib import Path
from unittest.mock import patch
from khonshu_brain import KhonshuBrain, mood_from_state, intent_from_text
from khonshu_personality import basic_mood, mood_for_turn, mood_voice, update_mood_after_turn
from khonshu_dialogue import (plan_turn, offered_activity, offer_only_activity,
                              offer_only_reply)
from khonshu_memory import temporary_note, extract_remember_note, is_temporary_request
from khonshu_session import begin_new_session

STATS = {'devotion':0,'discipline':0,'annoyance':0,'mood_event':'','mood_ttl':0}
BASE = Path(__file__).resolve().parent


class OfferHandling(unittest.TestCase):
    def setUp(self):
        self.brain=KhonshuBrain()

    def offer_history(self):
        request="Offer me a short, dark poem, but don't write it yet."
        with patch.object(self.brain,'_ollama_reply',side_effect=AssertionError('offer should be deterministic')):
            reply=self.brain.reply(request,[],STATS)
        h=[{'role':'user','content':request},{'role':'assistant','content':reply.message}]
        self.assertEqual(reply.engine,'CONTEXT')
        self.assertEqual(offered_activity(reply.message),'poem')
        self.assertNotIn('\n',reply.message)
        return h

    def test_offer_only_does_not_write_poem(self): self.offer_history()

    def test_yes_write_it_now_after_offer(self):
        h=self.offer_history()
        self.assertEqual(plan_turn('Yes, write it now.',h,'poem').kind,'creative')
        with patch.object(self.brain,'_ollama_reply',return_value='Moon above the empty stone,\nSilent in its silver throne,\nNight commands the shadows deep,\nDawn may come, but gods do not sleep.'):
            ans=self.brain.reply('Yes, write it now.',h,STATS,pending_offer='poem')
        self.assertEqual(ans.engine,'LOCAL AI')
        self.assertGreaterEqual(ans.message.count('\n'),3)

    def test_short_yes_creates_poem_when_model_offline(self):
        h=self.offer_history()
        with patch.object(self.brain,'_ollama_reply',side_effect=OSError('offline')):
            ans=self.brain.reply('Yes.',h,STATS,pending_offer='poem')
        self.assertEqual(ans.engine,'OFFLINE')
        self.assertGreaterEqual(ans.message.count('\n'),3)

    def test_an_unrelated_reply_revokes_offer(self):
        h=self.offer_history()
        h.extend([{'role':'user','content':'New topic. What is water?'},
                  {'role':'assistant','content':'A liquid, mortal.'}])
        self.assertEqual(plan_turn('Yes',h, '').kind,'followup')
        with patch.object(self.brain,'_ollama_reply',return_value='Yes to what, mortal?'):
            ans=self.brain.reply('Yes',h,STATS,pending_offer='')
        self.assertNotIn('moon keeps watch',ans.message.lower())

    def test_spontaneous_offer_still_works(self):
        h=[{'role':'user','content':'I am bored.'},
           {'role':'assistant','content':'Shall I tell you a riddle, mortal?'}]
        self.assertEqual(plan_turn('Sure.',h,'riddle').offer,'riddle')

    def test_direct_poem_request_not_stuck_in_offer(self):
        self.assertEqual(plan_turn('Write me a poem now.',[]).kind,'creative')

    def test_question_about_poem_is_not_offer(self):
        self.assertEqual(offered_activity('What did you think of my poem?'),'')

    def test_all_supported_offers(self):
        for kind in ('poem','riddle','joke','story'):
            self.assertEqual(offered_activity(offer_only_reply(kind)),kind)


class MoodLogic(unittest.TestCase):
    def test_basic_states(self):
        for value,expected in [(0,'WATCHING'),(3,'JUDGING'),(7,'ANNOYED'),(12,'WRATHFUL')]:
            self.assertEqual(basic_mood({'annoyance':value}),expected)

    def test_completion_overrides_annoyance_temporarily(self):
        s={'annoyance':12,'mood_ttl':0,'mood_event':''}
        self.assertEqual(mood_for_turn(s,'finished'),'APPROVING')
        update_mood_after_turn(s,'finished')
        self.assertEqual(mood_for_turn(s),'APPROVING')
        update_mood_after_turn(s,'general')
        self.assertEqual(mood_for_turn(s),'APPROVING')
        update_mood_after_turn(s,'general')
        self.assertEqual(mood_for_turn(s),'WRATHFUL')

    def test_distress_always_gets_gentle_voice(self):
        for text in ('I am scared.','I feel lonely.','Your beloved son is tired.'):
            self.assertEqual(mood_from_state({'annoyance':20},text),'WATCHING')

    def test_avoidance_cancels_approval(self):
        s={'annoyance':0,'mood_event':'APPROVING','mood_ttl':2}
        self.assertEqual(mood_for_turn(s,'avoidance'),'JUDGING')
        update_mood_after_turn(s,'avoidance')
        self.assertEqual(s['mood_event'],'')

    def test_no_completion_for_negative_statement(self):
        self.assertNotEqual(intent_from_text('I have not finished it.'),'finished')

    def test_voice_injected_into_model_prompt(self):
        import json
        from unittest.mock import MagicMock
        class Response:
            def __enter__(self): return self
            def __exit__(self,*a): return None
            def read(self): return json.dumps({'message':{'content':'Well done, mortal.'}}).encode('utf-8')
        with patch('khonshu_brain.request.urlopen',return_value=Response()) as post:
            ans=KhonshuBrain().reply('I finished my homework.',[],{'annoyance':15})
        payload=json.loads(post.call_args.args[0].data)
        self.assertIn('APPROVING',payload['messages'][0]['content'])
        self.assertIn('restrained pride',payload['messages'][0]['content'])
        self.assertEqual(ans.engine,'LOCAL AI')

    def test_session_restarts_clear_transient_moods(self):
        s=begin_new_session({'pending_offer':'poem','mood_event':'APPROVING','mood_ttl':2,'memory_notes':['saved']})
        self.assertEqual(s['pending_offer'],'')
        self.assertEqual(s['mood_ttl'],0)
        self.assertEqual(s['memory_notes'],['saved'])


class TemporaryMemory(unittest.TestCase):
    def test_explicitly_no_save_is_not_pinned(self):
        user="I have an imaginary raven named Nox. Remember him during this conversation, but don't save him as a permanent fact."
        self.assertTrue(is_temporary_request(user))
        self.assertIsNone(extract_remember_note(user))
        self.assertEqual(temporary_note(user),'I have an imaginary raven named Nox')

    def test_begin_new_brain_erases_session_notes(self):
        user="I have an imaginary raven named Nox. Remember him during this conversation, but don't save him as a permanent fact."
        brain=KhonshuBrain()
        with patch.object(brain,'_ollama_reply',return_value='Understood, mortal.'):
            brain.reply(user,[],STATS)
        self.assertEqual(len(brain.session_notes),1)
        self.assertEqual(KhonshuBrain().session_notes,[])

    def test_session_fact_recall_only_on_recall(self):
        user="I have an imaginary raven named Nox. Remember him during this conversation, but don't save him as a permanent fact."
        brain=KhonshuBrain()
        with patch.object(brain,'_ollama_reply',return_value='Noted.'):
            brain.reply(user,[],STATS)
        with patch.object(brain,'_ollama_reply',return_value='Nox, mortal.') as model:
            brain.reply('What was my imaginary raven named?',[],STATS)
        self.assertIn('Nox',model.call_args.args[3][0])
        with patch.object(brain,'_ollama_reply',return_value='A stone obelisk.') as model:
            brain.reply('Describe an obelisk.',[],STATS)
        self.assertEqual(model.call_args.args[3],[])

    def test_pinned_command_without_negative_stays_pinned(self):
        self.assertEqual(extract_remember_note('Remember this: BLACK MOON number 731.'),'BLACK MOON number 731.')

    def test_secret_does_not_enter_session_memory(self):
        self.assertIsNone(temporary_note('My password is 1234. Remember this only for our session.'))


class LocksAndCompatibility(unittest.TestCase):
    def test_visual_assets_byte_identical_to_223(self):
        import hashlib,json
        manifest=json.loads((BASE/'LOCKED_ASSET_SHA256.json').read_text())
        for filename,expected in manifest.items():
            self.assertEqual(hashlib.sha256((BASE/filename).read_bytes()).hexdigest(),expected,filename)
    def test_launcher_points_to_current_version(self):
        self.assertIn('virtual_khonshu_v225.py',(BASE/'KHONSHU_2_BASLAT.bat').read_text())
        self.assertTrue((BASE/'virtual_khonshu_v225.py').is_file())

if __name__=='__main__': unittest.main()
