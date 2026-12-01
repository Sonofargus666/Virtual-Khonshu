import unittest, threading, queue
from types import SimpleNamespace
from pathlib import Path
from khonshu_inline_duties import complete_task,InlineDuties
from khonshu_tasks import add_task
from khonshu_animation import duration

class InlineDutiesTests(unittest.TestCase):
    def setUp(self):
        tasks,self.ident=add_task([], 'First assignment',30)
        tasks,self.next=add_task(tasks,'Next assignment',60)
        tasks.reverse()  # Existing saved order for completion tests.
        self.state={'tasks':tasks,'treasury':{},'burn_animation':True}
        self.pg=SimpleNamespace(Rect=lambda *a:a,time=SimpleNamespace(get_ticks=lambda:100),key=SimpleNamespace(stop_text_input=lambda:None,start_text_input=lambda:None,set_text_input_rect=lambda r:None))
        self.notices=[]
        self.panel=InlineDuties(self.pg,self.state,threading.Lock(),lambda:True,lambda *a:self.notices.append(a),lambda:None,lambda:None,queue.Queue())
    def test_completion_once(self):
        title,earned,msg=complete_task(self.state,self.ident)
        self.assertEqual((title,earned),('First assignment',10));self.assertIn('Next assignment',msg)
        self.assertIsNone(self.state['tasks'][0]['next_reminder_at'])
        self.assertIsNone(complete_task(self.state,self.ident))
        self.assertEqual(complete_task(self.state,self.ident)[1],0)
        self.assertEqual(self.state['treasury']['balance'],10)
    def test_animation_and_reward(self):
        self.panel.open();self.panel.toggle(self.ident)
        self.assertEqual(self.panel.animation(100),(0,'First assignment',10))
        self.assertIsNone(self.panel.animation(100+duration('burn')+950))
        self.assertEqual(len(self.notices),1)
        self.panel.close();self.assertFalse(self.panel.active)
    def test_disable_animation_keeps_reward(self):
        self.state['burn_animation']=False; self.panel.toggle(self.ident)
        self.assertIsNone(self.panel.animation(100));self.assertEqual(self.state['treasury']['balance'],10)
    def test_edit_title_interval_add_order(self):
        self.panel.begin('title',self.ident,'Revised'); self.panel.submit()
        self.panel.begin('interval',self.ident,'45');self.panel.submit()
        self.panel.begin('add',value='New task');self.panel.submit()
        self.panel.move(self.next,-1)
        self.assertEqual(self.state['tasks'][0]['title'],'New task')
        self.assertEqual(self.state['tasks'][1]['id'],self.next)
        self.assertEqual(self.state['tasks'][2]['title'],'Revised')
        self.assertEqual(self.state['tasks'][2]['reminder_minutes'],45)
        self.assertEqual(len(self.state['tasks']),3)
    def test_integrated_route(self):
        src=Path('virtual_khonshu_v225.py').read_text()
        self.assertIn('duties.open()',src);self.assertIn('duties.draw(screen',src);self.assertIn("ritual_surface('burn',burn_index",src)
        self.assertNotIn('panels.show_tasks()',src);self.assertNotIn('show_burn(',src)
if __name__=='__main__':unittest.main()
