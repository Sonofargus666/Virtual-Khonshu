"""P0 regressions. Real Tk integration under Xvfb, Win32 flags tested without Windows."""
import multiprocessing as mp
import os
from pathlib import Path
import queue
import time
import unittest
from unittest.mock import Mock
from khonshu_bubbles import BubbleQueue, Notice, wrap_pixels
from khonshu_notifications import deliver_pending_notifications
from khonshu_win_pet import passive_style, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_APPWINDOW
from khonshu_pet import run_pet
from khonshu_tasks import add_task, set_task_done, due_task_reminders
from datetime import datetime, timedelta

ROOT=Path(__file__).resolve().parent
MEASURE=lambda s: len(s)*7

class BubbleTests(unittest.TestCase):
    def test_long_unbroken_task_not_lost(self):
        text='Pending: '+'X'*160
        lines=wrap_pixels(text,MEASURE,202)
        self.assertEqual(''.join(lines),text.replace(' ',''))
        self.assertTrue(all(MEASURE(line)<=202 for line in lines))
    def test_task_name_pages_not_truncated(self):
        q=BubbleQueue(); n=Notice('Task','Pending: '+('assignment '*14),'a'); q.add(n)
        self.assertTrue(q.advance(0,MEASURE,202)); self.assertGreater(len(q.pages),1)
        before=q.current
        self.assertTrue(q.advance(7,MEASURE,202)); self.assertEqual(q.current,before); self.assertEqual(q.page,1)
    def test_repeat_coalesces_and_completion_cancels(self):
        q=BubbleQueue(); a=Notice('Task','Pending: A','a'); b=Notice('Task','Pending: B','b')
        q.add(a);q.add(a);q.add(b);q.advance(0,MEASURE,202);q.add(a)
        self.assertEqual(len(q.pending),1)
        self.assertTrue(q.cancel_task('a'));q.advance(1,MEASURE,202);self.assertEqual(q.current,b)
    def test_hide_returns_only_undelivered_messages(self):
        q=BubbleQueue();a=Notice('Task','First','a');b=Notice('Task','Second','b');q.add(a);q.add(b);q.advance(0,MEASURE,202)
        self.assertEqual(q.drain(),[b]); self.assertIsNone(q.current)
    def test_partially_read_message_returns(self):
        q=BubbleQueue();a=Notice('Task','X'*160,'a');q.add(a);q.advance(0,MEASURE,202)
        self.assertEqual(q.drain(),[a]);self.assertEqual(q.drain(),[])
    def test_task_id_routing_and_completed_task_filter(self):
        inbox=queue.Queue();pet=queue.Queue();sink=Mock()
        inbox.put(('Task','Pending: A','a'));inbox.put(('Task','Pending: B','b'))
        self.assertEqual(deliver_pending_notifications(inbox,pet_mode=True,pet_available=True,pet_commands=pet,desktop_send=sink,structured=True,valid_task=lambda ident:ident=='b'),1)
        self.assertEqual(pet.get_nowait(),('bubble',('Task','Pending: B','b')));sink.assert_not_called()
    def test_reopen_restarts_reminder(self):
        now=datetime(2026,11,25,0,0)
        tasks,ident=add_task([], 'Exam',1,now)
        tasks,fired=due_task_reminders(tasks,now+timedelta(minutes=1));self.assertEqual(len(fired),1)
        tasks,_=set_task_done(tasks,ident,True,now+timedelta(minutes=1));tasks,fired=due_task_reminders(tasks,now+timedelta(minutes=5));self.assertFalse(fired)
        tasks,_=set_task_done(tasks,ident,False,now+timedelta(minutes=5));tasks,fired=due_task_reminders(tasks,now+timedelta(minutes=6));self.assertEqual(len(fired),1)
    def test_passive_window_style_preserves_layered_transparency(self):
        style=passive_style(WS_EX_APPWINDOW|0x80000|8)
        self.assertTrue(style&WS_EX_NOACTIVATE);self.assertTrue(style&WS_EX_TOOLWINDOW);self.assertFalse(style&WS_EX_APPWINDOW)
        self.assertEqual(style&(0x80000|8),0x80000|8)
    def test_no_passive_foreground_call(self):
        pet=(ROOT/'khonshu_pet.py').read_text(); native=(ROOT/'khonshu_win_pet.py').read_text(); app=(ROOT/'virtual_khonshu_v225.py').read_text()
        self.assertNotIn('root.lift()',pet);self.assertIn('SWP_NOACTIVATE',native);self.assertIn('if activate:\n                    user32.SetForegroundWindow',app)
        self.assertIn('show_main(already_restored=True)',app);self.assertIn('if not main_is_minimized(hwnd)',app)
    def test_standalone_builder_includes_tk_and_smoke_test(self):
        ps=(ROOT/'build_standalone_windows.ps1').read_text();app=(ROOT/'virtual_khonshu_v225.py').read_text()
        for token in ('--onedir','--windowed','--contents-directory','--smoke-test','PIL.ImageTk','cosmetics','animations','RELEASE_ASSETS.json'):
            self.assertIn(token,ps)
        self.assertIn('LOCKED_ASSET_SHA256.json',(ROOT/'RELEASE_ASSETS.json').read_text())
        self.assertLess(app.index('mp.freeze_support()'),app.index('import pygame'))

@unittest.skipUnless(os.name!='nt' and os.environ.get('DISPLAY'),'Xvfb/Tk integration test; Win32 focus needs manual test')
class TkPetIntegration(unittest.TestCase):
    def test_real_tk_child_receives_task_and_returns_pending_on_switch(self):
        ctx=mp.get_context('spawn');events,commands=ctx.Queue(),ctx.Queue();main_visible=ctx.Event();main_visible.set()
        proc=ctx.Process(target=run_pet,args=(events,commands,str(ROOT/'khonshu_locked_pet.png'),None,main_visible,{'pet_scale':35}),daemon=True)
        proc.start()
        def wait_kind(kind, seconds=5):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                try: event=events.get(timeout=.25)
                except queue.Empty: continue
                if event[0]=='error': self.fail(event[1])
                if event[0]==kind:return event[1]
            self.fail('No '+kind+' event')
        try:
            wait_kind('ready');main_visible.clear();commands.put('show')
            a=('Task','Pending: '+('A'*150),'a');b=('Task','Pending: B','b')
            commands.put(('bubble',a));commands.put(('bubble',b))
            self.assertEqual(wait_kind('bubble_shown'),a)
            commands.put(('settings',{'pet_scale':65}));commands.put(('cancel_task','a'))
            self.assertEqual(wait_kind('bubble_shown'),b)
            c=('Task','Pending: C','c');commands.put(('bubble',c))
            time.sleep(.2);main_visible.set();commands.put('hide')
            self.assertEqual(wait_kind('notice_return'),c)
            # Notification arriving after mode switch returns rather than disappearing.
            commands.put(('bubble',a));self.assertEqual(wait_kind('notice_return'),a)
            self.assertTrue(proc.is_alive())
        finally:
            commands.put('quit');proc.join(5)
            if proc.is_alive():proc.terminate();proc.join(2)
        self.assertEqual(proc.exitcode,0)
