import unittest, wave, math
from datetime import datetime,timedelta
from pathlib import Path
from khonshu_tasks import add_task, set_task_interval, due_task_reminders, clean_tasks
from khonshu_pet import pet_motion_offset
import test_2286_inline_panels
from khonshu_inline_panels import SETTINGS

class AlertAndDutyTests(unittest.TestCase):
    def test_new_task_is_first_and_on(self):
        now=datetime(2026,11,25,10)
        tasks,a=add_task([], 'Existing', 0, now)
        tasks,b=add_task(tasks,'New',now=now)
        self.assertEqual([t['id'] for t in tasks],[b,a])
        self.assertEqual(tasks[0]['reminder_minutes'],15)
        self.assertFalse(tasks[0]['done'])
        self.assertEqual(tasks[1]['reminder_minutes'],0)
        self.assertEqual(tasks[0]['next_reminder_at'],'2026-11-25T10:15:00')
        self.assertEqual(due_task_reminders(tasks, now+timedelta(minutes=14))[1],[])
        self.assertEqual([t['id'] for t in due_task_reminders(tasks,now+timedelta(minutes=15))[1]],[b])
        tasks,_=set_task_interval(tasks,b,0,now)
        self.assertEqual(due_task_reminders(tasks,now+timedelta(days=1))[1],[])
        self.assertEqual(clean_tasks(tasks),tasks)
    def test_continuous_movement_and_still(self):
        for mode in ['dynamic','float']:
            for start in range(30):
                self.assertGreater(len({pet_motion_offset(mode,start+i*.025,35) for i in range(80)}),2)
        self.assertEqual(pet_motion_offset('still',123), (0,0))
    def test_original_short_alert_asset(self):
        with wave.open('khonshu_bubble_chime.wav') as f:
            self.assertEqual(f.getnchannels(),1)
            self.assertLess(f.getnframes()/f.getframerate(),.5)
            self.assertGreater(len(set(f.readframes(f.getnframes()))),30)
    def test_alert_settings_preview(self):
        case=test_2286_inline_panels.PanelsTests();case.setUp();case.p.open('settings');case.p.section=list(SETTINGS).index('Audio');case.p.scroll=3;case.draw()
        case.click(360,141);case.audio.assert_called_with('bubble')
        case.p.change('bubble_sound_enabled',False);self.assertFalse(case.state['bubble_sound_enabled'])
        case.p.change('bubble_volume',25);self.assertEqual(case.state['bubble_volume'],25)
    def test_playback_is_parent_event_not_render_tick(self):
        app=Path('virtual_khonshu_v225.py').read_text();pet=Path('khonshu_pet.py').read_text()
        self.assertIn('elif command == "bubble_shown":', app)
        self.assertIn('bubble_sound.play()', app)
        self.assertIn('bubbles.current is not previous',pet)
        self.assertNotIn('pygame.mixer',pet)
