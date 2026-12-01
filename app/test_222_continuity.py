"""Regression: user-established fictional son / Khonshu role-follow-up."""
import unittest
from unittest.mock import patch
from khonshu_brain import KhonshuBrain, context_mode, relevant_history
from khonshu_dialogue import recent_familial_reply

STATS = {'devotion':0,'discipline':0,'annoyance':0}
HISTORY = [
    {'role':'user','content':'Your beloved son is tired.'},
    {'role':'assistant','content':'Rest, mortal. Even the moon permits it.'},
]

class FamilialFollowup(unittest.TestCase):
    def test_prompt_is_recall_not_new_topic(self):
        self.assertEqual(context_mode('Who am I?'), 'recall')
        self.assertEqual(relevant_history('Who am I?', HISTORY), HISTORY)
    def test_fictional_followup_reply(self):
        self.assertIn('My beloved son', recent_familial_reply('Who am I?', HISTORY))
    def test_variants(self):
        for question in ('who am i', 'Who am I to you?', 'What am I to you?'):
            self.assertIn('beloved son', recent_familial_reply(question, HISTORY).lower())
    def test_reject_not_your_son(self):
        h=[{'role':'user','content':'I am not your son.'},{'role':'assistant','content':'Understood.'}]
        self.assertEqual(recent_familial_reply('Who am I?',h), '')
    def test_no_invented_relationship_when_no_context(self):
        self.assertEqual(recent_familial_reply('Who am I?',[]), '')
    def test_no_bleed_into_new_topic(self):
        self.assertEqual(recent_familial_reply('How do tides work?', HISTORY), '')
    def test_not_recalled_after_long_unrelated_conversation(self):
        h=HISTORY + [{'role':'user','content':f'Topic {i}'} if i%2==0 else {'role':'assistant','content':f'Reply {i}'} for i in range(10)]
        self.assertEqual(recent_familial_reply('Who am I?',h), '')
    def test_other_phrase_without_familial_role_not_assumed(self):
        h=[{'role':'user','content':'I am tired.'},
           {'role':'assistant','content':'Then rest, mortal.'}]
        self.assertEqual(recent_familial_reply('Who am I?',h),'')
    def test_ollama_unavailable_does_not_break_followup(self):
        brain=KhonshuBrain()
        with patch.object(brain,'_ollama_reply',side_effect=OSError('offline')) as model:
            answer=brain.reply('Who am I?',HISTORY,STATS)
        self.assertIn('My beloved son',answer.message)
        self.assertEqual(answer.engine,'CONTEXT')
        model.assert_not_called()
    def test_regular_questions_still_use_ai(self):
        brain=KhonshuBrain()
        with patch.object(brain,'_ollama_reply',return_value='The moon remains watchful.') as model:
            answer=brain.reply('What is a lunar eclipse?',HISTORY,STATS)
        self.assertEqual(answer.engine,'LOCAL AI')
        model.assert_called_once()

if __name__=='__main__': unittest.main()
