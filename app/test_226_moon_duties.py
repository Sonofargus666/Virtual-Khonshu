"""v2.26 scheduler, saved data, Daily Oracle and design lock regression."""
from __future__ import annotations
from datetime import date, datetime, timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from khonshu_scheduler import (MAX_REMINDERS, clean_reminders, due_reminders,
                               new_reminder, parse_reminder_command)
from khonshu_oracle import oracle_for_day
from khonshu_memory import MAX_NOTES, clean_notes
import test_210_crash

ROOT=Path(__file__).parent
NOW=datetime(2026,11,23,23,36)

class NaturalLanguageReminders(unittest.TestCase):
    def test_half_hour_english(self):
        c=parse_reminder_command('Remind me in 30 minutes to drink water', NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['title'],'drink water')
        self.assertEqual(c.task['due_at'],'2026-11-24T00:06:00')
        self.assertEqual(c.task['repeat'],'none')

    def test_half_hour_turkish(self):
        c=parse_reminder_command('30 dakika sonra alarm kur', NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['due_at'],'2026-11-24T00:06:00')

    def test_turkish_tomorrow(self):
        c=parse_reminder_command('yarın saat 19:00 ödevimi hatırlat',NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['due_at'],'2026-11-24T19:00:00')
        self.assertIn('ödevimi',c.task['title'])

    def test_daily_turkish(self):
        c=parse_reminder_command('her gün saat 19:00 proje için bana hatırlat',NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['repeat'],'daily')
        self.assertEqual(c.task['due_at'],'2026-11-24T19:00:00')

    def test_recurring_english_until_friday(self):
        c=parse_reminder_command('remind me every day at 7 PM until Friday about my project',NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['repeat'],'daily')
        self.assertEqual(c.task['until'],'2026-11-27')
        self.assertEqual(c.task['title'],'my project')

    def test_weekly_english(self):
        c=parse_reminder_command('remind me every Monday at 09:00 to study',NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['repeat'],'weekly')
        self.assertEqual(c.task['due_at'],'2026-11-30T09:00:00')

    def test_future_five_days(self):
        c=parse_reminder_command('bana 5 gün sonra proje teslimini hatırlat',NOW)
        self.assertEqual(c.intent,'create')
        self.assertEqual(c.task['due_at'],'2026-11-28T23:36:00')

    def test_ambiguous_time_does_not_guess(self):
        self.assertEqual(parse_reminder_command('remind me to study',NOW).intent,'clarify')
        self.assertEqual(parse_reminder_command('her gün ödevimi hatırlat',NOW).intent,'clarify')

    def test_discussing_alarm_not_schedule_command(self):
        for s in ('What is an alarm?', 'Can you explain reminders?', 'I once used a reminder.'):
            with self.subTest(message=s):
                self.assertEqual(parse_reminder_command(s,NOW).intent,'none')

    def test_recall_question_goes_to_ai_not_scheduler(self):
        self.assertEqual(parse_reminder_command('Remind me what my secret project was?',NOW).intent,'none')
        self.assertEqual(parse_reminder_command('remind me who I am to you',NOW).intent,'none')

    def test_polite_alarm_request(self):
        c=parse_reminder_command('Could you remind me in 30 minutes to stretch?',NOW)
        self.assertEqual(c.intent,'create')

    def test_listing_reminders(self):
        self.assertEqual(parse_reminder_command('show my reminders',NOW).intent,'list')
        self.assertEqual(parse_reminder_command('hatırlatıcılarım',NOW).intent,'list')

    def test_past_today_time_does_not_schedule_yesterday(self):
        self.assertEqual(parse_reminder_command('Remind me today at 19:00 to read',NOW).intent,'clarify')

    def test_relative_recurrence_needs_explicit_clock_time(self):
        self.assertEqual(parse_reminder_command('remind me every day in 30 minutes to stretch',NOW).intent,'clarify')

class ReminderClock(unittest.TestCase):
    def test_one_shot_fires_once(self):
        task=new_reminder('drink water',NOW)
        future=NOW+timedelta(seconds=1)
        updated,fired=due_reminders([task],future)
        self.assertEqual([x['title'] for x in fired],['drink water'])
        self.assertFalse(updated[0]['enabled'])
        new,fired_again=due_reminders(updated,future+timedelta(minutes=2))
        self.assertEqual(fired_again,[])

    def test_early_does_not_fire(self):
        task=new_reminder('test',NOW+timedelta(hours=1))
        updated,fired=due_reminders([task],NOW)
        self.assertEqual(fired,[])
        self.assertTrue(updated[0]['enabled'])

    def test_daily_missed_days_only_notifies_once(self):
        task=new_reminder('study',datetime(2026,11,10,19),repeat='daily')
        new,fired=due_reminders([task],NOW)
        self.assertEqual(len(fired),1)
        self.assertEqual(new[0]['due_at'],'2026-11-24T19:00:00')
        self.assertEqual(due_reminders(new,NOW)[1],[])

    def test_weekly_missed_weeks_only_notifies_once(self):
        task=new_reminder('weekly task',datetime(2026,10,1,10),repeat='weekly')
        new,fired=due_reminders([task],NOW)
        self.assertEqual(len(fired),1)
        self.assertGreater(datetime.fromisoformat(new[0]['due_at']),NOW)

    def test_expired_recurrence_disables(self):
        task=new_reminder('temporary',datetime(2026,11,22,19),repeat='daily',until='2026-11-23')
        new,fired=due_reminders([task],NOW)
        self.assertEqual(len(fired),1)
        self.assertFalse(new[0]['enabled'])

    def test_disabled_reminder_does_not_fire(self):
        task=new_reminder('no',NOW);task['enabled']=False
        self.assertEqual(due_reminders([task],NOW)[1],[])

    def test_corrupted_data_rejected_and_list_bounded(self):
        bad=[{}, {'id':'X','due_at':'not a date','title':'abc'},
             {'id':'abcdef','due_at':'2026-11-23T00:00:00','title':'secret','repeat':'os.system'}]
        self.assertEqual(clean_reminders(bad),[])
        many=[new_reminder(str(i),NOW) for i in range(MAX_REMINDERS+6)]
        self.assertEqual(len(clean_reminders(many)),MAX_REMINDERS)

    def test_tasks_survive_version_migration(self):
        old=test_210_crash.load_stubbed_application()
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            p=parent/'Virtual_Khonshu_2_25_1';p.mkdir()
            q=parent/'Virtual_Khonshu_2_26';q.mkdir()
            original=new_reminder('submit assignment',NOW+timedelta(days=5))
            prior={'app_version':'2.25.1','devotion':123,'chat_archive':[],
                   'memory_notes':['Nox is a raven'], 'reminders':[original],
                   'pet_scale':42,'pet_opacity':67}
            (p/'khonshu_state.json').write_text(json.dumps(prior))
            old.BASE_DIR=q
            old.SAVE_FILE=q/'khonshu_state.json'
            load=old.load_state()
            self.assertEqual(load['app_version'],'2.28.30')
            self.assertEqual(load['devotion'],123)
            self.assertEqual(load['reminders'][0]['title'],'submit assignment')
            self.assertEqual(load['pet_scale'],42)
            self.assertEqual(load['memory_notes'],['Nox is a raven'])

class VisualAndOracle(unittest.TestCase):
    def test_locked_assets_unchanged(self):
        manifest=json.loads((ROOT/'LOCKED_ASSET_SHA256.json').read_text('utf8'))
        for name,digest in manifest.items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)

    def test_oracle_same_quote_per_day(self):
        d=date(2026,11,23)
        self.assertEqual(oracle_for_day(d,'en'),oracle_for_day(d,'en'))
        self.assertEqual(oracle_for_day(d,'tr'),oracle_for_day(d,'tr'))

    def test_oracle_turkish_and_english(self):
        self.assertIn(' ',oracle_for_day(date(2026,11,23),'en'))
        self.assertIn(' ',oracle_for_day(date(2026,11,23),'tr'))

    def test_new_hotkeys_and_notification_queue_integration(self):
        main=(ROOT/'virtual_khonshu_v225.py').read_text('utf8')
        self.assertIn('pygame.K_F4',main)
        self.assertIn('pygame.K_F5',main)
        self.assertIn('due_reminders(before)',main)
        self.assertIn('notification_event_queue.put(("KHONSHU - MOON DUTIES"',main)
        self.assertIn('"reminders": []',main)

    def test_dynamic_motion_preserves_approved_sprite(self):
        pet=(ROOT/'khonshu_pet.py').read_text('utf8')
        self.assertIn("mode == 'dynamic'",pet)
        self.assertIn('make_fringe_free_sprite(original, scale_pct)',pet)
        self.assertIn("desktop_motion_offset(pet_motion, tick, scale_pct, patrol,",pet)

    def test_note_capacity_sixteen(self):
        self.assertEqual(MAX_NOTES,16)
        self.assertEqual(len(clean_notes([str(x) for x in range(20)])),16)

if __name__=='__main__':
    unittest.main()
