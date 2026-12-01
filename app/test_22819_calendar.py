import unittest,json,queue,threading
from datetime import date,datetime,timedelta
from types import SimpleNamespace
from khonshu_tasks import add_task,clean_tasks,set_task_schedule,set_task_interval,due_task_reminders,set_task_done,task_reminder_valid
from khonshu_lunar_calendar import month_grid,shift_month,phase,illumination,phase_label,scheduled_on
from khonshu_inline_duties import InlineDuties
NOW=datetime(2026,11,25,12)
DUE=NOW+timedelta(days=2,hours=4)
class Scheduling(unittest.TestCase):
 def test_future_wait_and_repeat(self):
  tasks,i=add_task([], 'Project',15,NOW)
  tasks,ok=set_task_schedule(tasks,i,DUE.isoformat(),NOW);self.assertTrue(ok)
  self.assertEqual(due_task_reminders(tasks,DUE-timedelta(seconds=1))[1],[])
  after,fired=due_task_reminders(tasks,DUE);self.assertEqual(len(fired),1)
  self.assertTrue(task_reminder_valid(after[0],DUE));self.assertEqual(after[0]['next_reminder_at'],(DUE+timedelta(minutes=15)).isoformat())
 def test_once_no_repeat_and_round_trip(self):
  tasks,i=add_task([], 'One time',0,NOW,scheduled_at=DUE.isoformat())
  after,fired=due_task_reminders(tasks,DUE+timedelta(days=1));self.assertEqual(len(fired),1)
  self.assertIsNone(after[0]['next_reminder_at']);self.assertEqual(due_task_reminders(json.loads(json.dumps(after)),DUE+timedelta(days=2))[1],[])
  self.assertTrue(task_reminder_valid(after[0],DUE));self.assertEqual(scheduled_on(after,DUE.date())[0]['id'],i)
 def test_invalid_dates(self):
  ts,i=add_task([], 'Task',15,NOW)
  for d in ('bad',NOW.isoformat(),(NOW-timedelta(days=1)).isoformat(),'2026-11-28T12:00:00+01:00'):
   self.assertEqual(set_task_schedule(ts,i,d,NOW),(ts,False))
 def test_clear_and_interval_change(self):
  ts,i=add_task([], 'Task',15,NOW,scheduled_at=DUE.isoformat())
  ts,_=set_task_interval(ts,i,0,NOW);self.assertEqual(ts[0]['next_reminder_at'],DUE.isoformat())
  ts,_=set_task_schedule(ts,i,None,NOW);self.assertNotIn('scheduled_at',ts[0]);self.assertIsNone(ts[0]['next_reminder_at'])
 def test_done_and_future_task_context(self):
  ts,i=add_task([], 'Future',15,NOW,scheduled_at=DUE.isoformat());ts,j=add_task(ts,'Today',0,NOW)
  ts,msg=set_task_done(ts,j,True,NOW);self.assertIn('No duties due now',msg)
  ts,_=set_task_done(ts,i,True,NOW);self.assertFalse(task_reminder_valid(ts[1],DUE));self.assertEqual(due_task_reminders(ts,DUE)[1],[])
 def test_legacy_clean(self):
  ts,i=add_task([], 'Legacy',5,NOW);self.assertNotIn('scheduled_at',ts[0]);self.assertEqual(clean_tasks(ts,NOW),ts)
 def test_ui_schedule_edit(self):
  ts,i=add_task([], 'Task',0,NOW);state={'tasks':ts};pg=SimpleNamespace(Rect=lambda *a:a,key=SimpleNamespace(start_text_input=lambda:None,stop_text_input=lambda:None,set_text_input_rect=lambda r:None))
  panel=InlineDuties(pg,state,threading.Lock(),lambda:True,lambda *a:None,lambda:None,lambda:None,queue.Queue())
  future=(datetime.now()+timedelta(days=3)).replace(second=0,microsecond=0)
  panel.begin('schedule',i,future.strftime('%Y-%m-%d %H:%M'));panel.submit();self.assertEqual(state['tasks'][0]['scheduled_at'],future.isoformat())
  panel.begin('schedule',i,'');panel.clear_schedule();self.assertNotIn('scheduled_at',state['tasks'][0])
 def test_calendar_add_atomic(self):
  state={'tasks':[]};pg=SimpleNamespace(Rect=lambda *a:a,key=SimpleNamespace(start_text_input=lambda:None,stop_text_input=lambda:None,set_text_input_rect=lambda r:None))
  panel=InlineDuties(pg,state,threading.Lock(),lambda:True,lambda *a:None,lambda:None,lambda:None,queue.Queue())
  panel.open(calendar=True);panel.calendar_day=date.today()+timedelta(days=3)
  panel.begin('calendar_add',value='Homework');panel.submit();self.assertEqual(state['tasks'],[])
  panel.cancel_edit();self.assertEqual(state['tasks'],[])
  panel.begin('calendar_add',value='Homework');panel.submit();panel.submit()
  self.assertEqual(len(state['tasks']),1);self.assertEqual(state['tasks'][0]['reminder_minutes'],0)
  self.assertTrue(state['tasks'][0]['scheduled_at'].startswith(panel.calendar_day.isoformat()))
class CalendarPicker(unittest.TestCase):
 def setUp(self):
  ts,self.ident=add_task([], 'Planned',0);self.state={'tasks':ts}
  pg=SimpleNamespace(Rect=lambda *a:a,key=SimpleNamespace(start_text_input=lambda:None,stop_text_input=lambda:None,set_text_input_rect=lambda r:None))
  self.panel=InlineDuties(pg,self.state,threading.Lock(),lambda:True,lambda *a:None,lambda:None,lambda:None,queue.Queue())
 def test_click_date_time_and_save(self):
  p=self.panel;p.begin('schedule',self.ident,'');target=date.today()+timedelta(days=35)
  p.picker_click('pick_next');p.picker_click('pick_day',target);p.editor.reset('14:00');p.picker_click('pick_adjust',5);p.picker_click('save')
  self.assertEqual(self.state['tasks'][0]['scheduled_at'],target.isoformat()+'T14:05:00');self.assertIsNone(p.edit)
 def test_past_invalid_and_cancel(self):
  p=self.panel;p.begin('schedule',self.ident,'');original=p.pick_day;p.picker_click('pick_day',date.today()-timedelta(days=1));self.assertEqual(p.pick_day,original)
  p.editor.reset('25:00');p.picker_click('save');self.assertIsNotNone(p.edit);self.assertNotIn('scheduled_at',self.state['tasks'][0]);p.picker_click('cancel');self.assertIsNone(p.pick_day)
 def test_month_navigation_and_clear(self):
  p=self.panel;p.begin('schedule',self.ident,'');month=p.pick_month;p.picker_click('pick_next');self.assertEqual(p.pick_month,shift_month(month,1));p.picker_click('pick_today');self.assertEqual(p.pick_day,date.today());p.picker_click('pick_clear');self.assertIsNone(p.edit)
 def test_planned_title_survives_date_selection(self):
  p=self.panel;p.open(calendar=True);p.calendar_day=date.today()+timedelta(days=3);p.begin('calendar_add',value='New future task');p.submit();target=date.today()+timedelta(days=10);p.picker_click('pick_day',target);p.editor.reset('16:45');p.picker_click('save');new=next(t for t in self.state['tasks'] if t['title']=='New future task');self.assertEqual(new['scheduled_at'],target.isoformat()+'T16:45:00')
class Calendar(unittest.TestCase):
 def test_month_and_leap(self):
  grid=month_grid(date(2028,2,1));self.assertIn(date(2028,2,29),sum(grid,[]));self.assertTrue(all(len(row)==7 for row in grid));self.assertEqual(shift_month(date(2028,1,31),1),date(2028,2,29))
 def test_phase(self):
  self.assertIn(phase_label(date(2000,1,6)),['New Moon']);self.assertLess(illumination(date(2000,1,6)),.02);self.assertGreater(illumination(date(2000,1,21)),.95)
  self.assertTrue(0<=phase(date(2026,11,25))<1)
