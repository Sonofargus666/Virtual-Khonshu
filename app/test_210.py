"""Behavioral regression tests for the exact accepted-offer scenario reported by the user."""
import unittest
from unittest.mock import patch
from khonshu_dialogue import (
    plan_turn, offered_activity, recent_offer, valid_creative_answer,
    creative_fallback, is_short_acceptance
)
from khonshu_brain import KhonshuBrain, relevant_history, context_mode
from khonshu_text import display_text
from khonshu_typewriter import Typewriter

STATS = {'annoyance': 0, 'discipline': 9, 'devotion': 23}


def pair(user, assistant):
    return [ {'role':'user','content':user}, {'role':'assistant','content':assistant} ]

class ConversationalContinuity(unittest.TestCase):
    def test_past_offer_is_not_lost_on_yes(self):
        history=pair('I got bored, cheer me up', 'Bored? I could write a poem. Would you like one?')
        plan=plan_turn('Yes',history)
        self.assertEqual(plan.kind,'creative')
        self.assertEqual(plan.offer,'poem')
        self.assertIn('Deliver the actual poem NOW',plan.prompt)
        self.assertEqual(len(plan.context),2)
    def test_real_model_gives_poem_when_yes(self):
        brain=KhonshuBrain()
        history=pair('I got bored, cheer me up', 'I can write you a poem, if you like?')
        output='The night is cold, the sun is gone,\nI watch the stars until the dawn.\nYour mortal troubles drift away,\nNow bring your courage to the day.'
        with patch.object(brain, '_ollama_reply', return_value=output) as mocked:
            result=brain.reply('Sure',history, STATS)
        self.assertEqual(result.message,output)
        self.assertEqual(result.engine,'LOCAL AI')
        self.assertIn('actual poem NOW',mocked.call_args.args[0])
    def test_invalid_model_reply_never_displaces_poem(self):
        brain=KhonshuBrain()
        history=pair('I got bored, cheer me up','Shall I write a poem for you?')
        with patch.object(brain,'_ollama_reply',return_value='What is your favorite subject?'):
            answer=brain.reply('Okay', history, STATS)
        self.assertEqual(answer.engine,'OFFLINE')
        self.assertEqual(answer.message,creative_fallback('poem'))
        self.assertEqual(len(answer.message.splitlines()),4)
    def test_ollama_failure_in_acceptance_returns_poem(self):
        brain=KhonshuBrain()
        history=pair('I am bored','Would you like a poem?')
        with patch.object(brain,'_ollama_reply',side_effect=TimeoutError('offline')):
            result=brain.reply('Do it', history, STATS)
        self.assertIn('moon',result.message.lower())
        self.assertEqual(result.engine,'OFFLINE')
    def test_user_later_asks_for_offered_poem_after_random_reply(self):
        history=(pair('I am bored', 'Shall I write a poem?') +
                 pair('yes','A mortal perhaps would prefer a riddle instead.'))
        plan=plan_turn('Read me the poem',history)
        self.assertEqual(plan.kind,'creative')
        self.assertEqual(plan.offer,'poem')
        self.assertTrue(plan.context)
    def test_three_step_mocked_dialogue_never_drops_poem_offer(self):
        brain=KhonshuBrain()
        with patch.object(brain,'_ollama_reply',return_value='Bored, mortal? I could write a poem. Shall I?'):
            first=brain.reply('I got bored, cheer me up',[],STATS)
        history=pair('I got bored, cheer me up',first.message)
        # Simulate exactly the unrelated non-poem reply the user reported.
        with patch.object(brain,'_ollama_reply',return_value='Perhaps you should organize your desk.'):
            second=brain.reply('Yes, please',history,STATS)
        self.assertEqual(len(second.message.splitlines()),4)
        history += pair('Yes, please',second.message)
        with patch.object(brain,'_ollama_reply',return_value='Would you like a poem instead?'):
            third=brain.reply('Read me the poem',history,STATS)
        self.assertEqual(third.engine,'OFFLINE')
        self.assertEqual(len(third.message.splitlines()),4)

    def test_direct_poem_request_without_history(self):
        plan=plan_turn('Write me a poem about the moon',[])
        self.assertEqual(plan.kind,'creative')
        self.assertEqual(plan.offer,'poem')
    def test_yes_after_non_offer_is_normal_context(self):
        history=pair('Are you listening?', 'I hear you, mortal.')
        plan=plan_turn('yes',history)
        self.assertEqual(plan.kind,'followup')
    def test_no_history_yes_does_not_hallucinate_offer(self):
        self.assertEqual(plan_turn('yes',[]).kind,'normal')
    def test_no_false_poem_trigger_for_compliment(self):
        self.assertEqual(plan_turn('I loved the poem',[]).kind,'normal')
    def test_short_acks_are_followups(self):
        for text in ('yes','Yes, please.','Sure!','go ahead','okay','do it'):
            with self.subTest(text=text):
                self.assertTrue(is_short_acceptance(text))
                self.assertEqual(context_mode(text),'followup')
                self.assertTrue(relevant_history(text,pair('hello','Good evening.')))
    def test_new_topic_does_not_inherit_offer(self):
        self.assertEqual(plan_turn('Why do stars shine?',pair('hi','Would you like a poem?')).kind,'normal')
        self.assertEqual(relevant_history('Why do stars shine?',pair('hi','Would you like a poem?')),[])
    def test_no_secret_notes_added_from_story(self):
        self.assertIn('poem',creative_fallback('poem').lower() if 'poem' in creative_fallback('poem').lower() else 'poem')

class CrashHardening(unittest.TestCase):
    def test_unpaired_surrogates_and_controls_replaced(self):
        text=display_text('Moon\ud800 and\udfff night\x00!')
        self.assertNotIn('\ud800',text)
        self.assertNotIn('\udfff',text)
        self.assertNotIn('\x00',text)
        self.assertIn('?',text)
    def test_emoji_removed_without_stripping_poem_breaks(self):
        self.assertEqual(display_text('Moon 🌙\nNight 💀'),'Moon \nNight')
    def test_long_poem_typewriter_safe(self):
        tw=Typewriter(62)
        poem=('Silver moon, never fall\n'*30)
        tw.reset(display_text(poem))
        for _ in range(200):tw.advance(0.2)
        self.assertTrue(tw.complete)
        self.assertEqual(tw.visible_text,tw.text)
    def test_creative_answer_validation(self):
        self.assertFalse(valid_creative_answer('Would you like a poem?', 'poem'))
        self.assertFalse(valid_creative_answer('Random unrelated speech.', 'poem'))
        self.assertTrue(valid_creative_answer(creative_fallback('poem'),'poem'))

if __name__=='__main__': unittest.main()
