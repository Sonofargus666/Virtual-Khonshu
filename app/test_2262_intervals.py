"""Independent task intervals and scheduler integration."""
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
import json
import queue
import tempfile
import unittest
from khonshu_tasks import add_task, clean_tasks, due_task_reminders, set_task_done, set_task_interval
from khonshu_scheduler import new_reminder, due_reminders
from khonshu_notifications import deliver_pending_notifications
from test_210_crash import load_stubbed_application

NOW = datetime(2026, 11, 24, 10, 0)

class TaskIntervals(unittest.TestCase):
    def setUp(self):
        self.tasks, self.a = add_task([], 'Homework', 5, NOW)
        self.tasks, self.b = add_task(self.tasks, 'Project', 120, NOW)
        self.tasks, self.c = add_task(self.tasks, 'Read', 0, NOW)
        self.tasks.reverse()  # Explicit fixture order for existing scheduling tests.

    def test_independent_intervals(self):
        tasks, fired = due_task_reminders(self.tasks, NOW + timedelta(minutes=5))
        self.assertEqual([t['id'] for t in fired], [self.a])
        self.assertEqual(tasks[0]['next_reminder_at'], '2026-11-24T10:10:00')
        self.assertEqual(tasks[1]['next_reminder_at'], '2026-11-24T12:00:00')
        self.assertEqual(due_task_reminders(tasks, NOW + timedelta(minutes=5))[1], [])

    def test_not_early(self):
        self.assertEqual(due_task_reminders(self.tasks, NOW + timedelta(minutes=4,seconds=59))[1], [])

    def test_complete_and_reopen(self):
        tasks, msg = set_task_done(self.tasks, self.a, True, NOW)
        self.assertIn('Project', msg)
        self.assertIsNone(tasks[0]['next_reminder_at'])
        self.assertEqual(due_task_reminders(tasks,NOW+timedelta(minutes=5))[1],[])
        tasks,_ = set_task_done(tasks,self.a,False,NOW+timedelta(minutes=20))
        self.assertEqual(tasks[0]['next_reminder_at'],'2026-11-24T10:25:00')

    def test_change_interval_and_turn_off(self):
        tasks, ok = set_task_interval(self.tasks,self.a,17,NOW+timedelta(minutes=1))
        self.assertTrue(ok)
        self.assertEqual(tasks[0]['next_reminder_at'],'2026-11-24T10:18:00')
        tasks, _ = set_task_interval(tasks,self.a,0,NOW)
        self.assertIsNone(tasks[0]['next_reminder_at'])
        self.assertEqual(due_task_reminders(tasks,NOW+timedelta(minutes=50))[1],[])

    def test_sleep_no_catchup_burst(self):
        later = NOW + timedelta(days=3)
        tasks,fired = due_task_reminders(self.tasks,later)
        self.assertEqual([t['id'] for t in fired],[self.a,self.b])
        self.assertEqual(due_task_reminders(tasks,later)[1],[])
        self.assertEqual(tasks[0]['next_reminder_at'],'2026-11-27T10:05:00')

    def test_legacy_defaults_off(self):
        legacy = clean_tasks([{'id':'old','title':'Old task','done':False}],NOW)
        self.assertEqual(legacy[0]['reminder_minutes'],0)
        self.assertIsNone(legacy[0]['next_reminder_at'])

    def test_json_preserves_due(self):
        self.assertEqual(clean_tasks(json.loads(json.dumps(self.tasks)),NOW+timedelta(minutes=2)),self.tasks)

    def test_invalid_due_repairs(self):
        task = dict(self.tasks[0],next_reminder_at='invalid')
        repaired = clean_tasks([task],NOW)
        self.assertEqual(repaired[0]['next_reminder_at'],'2026-11-24T10:05:00')

    def test_expired_scheduled_reminder(self):
        r = new_reminder('Old project',NOW-timedelta(days=3),repeat='daily',until='2026-11-22')
        updated, fired = due_reminders([r],NOW)
        self.assertEqual(fired,[])
        self.assertFalse(updated[0]['enabled'])

    def test_scheduler_loop_and_delivery(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            app.BASE_DIR=Path(d);app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json'
            app.state['tasks']=self.tasks
            app.state['reminders']=[new_reminder('Water',NOW)]
            app.notification_event_queue=queue.Queue()
            with patch.object(app,'due_task_reminders',side_effect=lambda items:due_task_reminders(items,NOW+timedelta(minutes=5))), patch.object(app,'due_reminders',side_effect=lambda items:due_reminders(items,NOW)), patch.object(app.time,'sleep',side_effect=lambda seconds:setattr(app,'running',False)):
                app.reminder_loop()
            self.assertEqual(app.notification_event_queue.qsize(),2)
            pet=queue.Queue(); desktop=[]
            deliver_pending_notifications(app.notification_event_queue,pet_mode=True,pet_available=True,pet_commands=pet,desktop_send=lambda *x:desktop.append(x))
            self.assertEqual(pet.get_nowait(),('bubble','Water'))
            self.assertEqual(pet.get_nowait(),('bubble','Pending: Homework'))
            self.assertEqual(desktop,[])
            self.assertEqual(json.loads(app.SAVE_FILE.read_text())['tasks'][0]['next_reminder_at'],'2026-11-24T10:10:00')

    def test_migration_preserves_tasks_and_timers(self):
        app=load_stubbed_application()
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); old=base/'Virtual_Khonshu_2_26_1';old.mkdir()
            (old/'khonshu_state.json').write_text(json.dumps({'tasks':self.tasks,'devotion':42}))
            app.BASE_DIR=base/'Virtual_Khonshu_2_26_2'; app.SAVE_FILE=app.BASE_DIR/'khonshu_state.json';app.BASE_DIR.mkdir()
            state=app.load_state()
            self.assertEqual(state['tasks'],self.tasks)
            self.assertEqual(state['devotion'],42)

class GeneralNotifications(unittest.TestCase):
    def test_off_does_not_disable_task_timers(self):
        app=load_stubbed_application()
        app.state['general_notification_minutes']=0
        app.notification_event_queue=queue.Queue()
        with patch.object(app.time,'sleep',side_effect=lambda _:setattr(app,'running',False)):
            app.notification_loop()
        self.assertTrue(app.notification_event_queue.empty())
        tasks,_=add_task([],'Homework',5,NOW)
        self.assertEqual(len(due_task_reminders(tasks,NOW+timedelta(minutes=5))[1]),1)

    def test_custom_interval_fires_at_deadline(self):
        app=load_stubbed_application()
        app.state['general_notification_minutes']=3
        app.notification_event_queue=queue.Queue()
        clock=iter([0,179,180,180])
        calls=[]
        def sleep(_):
            calls.append(1)
            if len(calls)==3: app.running=False
        with patch.object(app.time,'monotonic',side_effect=lambda:next(clock)),patch.object(app.time,'sleep',side_effect=sleep),patch.object(app,'choose_notification_message',return_value='Test'),patch.object(app,'save_state',return_value=True):
            app.notification_loop()
        self.assertEqual(app.notification_event_queue.get_nowait(),('KHONSHU','Test'))
        self.assertTrue(app.notification_event_queue.empty())
