import unittest, queue, threading, textwrap
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from khonshu_inline_panels import InlinePanels, NotificationFeed, SETTINGS, CATEGORIES
from khonshu_notifications import deliver_pending_notifications
from khonshu_cosmetics import slots, ITEMS
from khonshu_oracle import claim_oracle

class Rect:
    def __init__(self,*args):
        if len(args)==1: args=args[0]
        self.x,self.y,self.w,self.h=args
        self.right=self.x+self.w; self.bottom=self.y+self.h; self.center=(self.x+self.w//2,self.y+self.h//2)
    def collidepoint(self,pos):return self.x<=pos[0]<self.right and self.y<=pos[1]<self.bottom
class Text:
    def __init__(self,s):self.s=s
    def get_width(self):return len(self.s)*7
    def get_rect(self,center):return (center[0]-self.get_width()//2,center[1]-6)

class PanelsTests(unittest.TestCase):
    def setUp(self):
        self.state={'treasury':{'balance':1000},'memory_notes':['A fact'],'chat_archive':[{'role':'user','content':'Hello'},{'role':'assistant','content':'Greetings'}]}
        self.pg=NS(Rect=Rect,Color=lambda x:x,draw=NS(rect=Mock(),line=Mock()),key=NS(start_text_input=Mock(),stop_text_input=Mock(),set_text_input_rect=Mock()),mouse=NS(get_pos=lambda:(0,0)),time=NS(get_ticks=lambda:100),MOUSEBUTTONDOWN=1,MOUSEWHEEL=2,TEXTINPUT=3,KEYDOWN=4)
        self.feed=NotificationFeed();self.pet=queue.Queue();self.saved=Mock(return_value=True);self.audio=Mock();self.coffee=threading.Event();self.brain=NS(english_style='plain')
        self.p=InlinePanels(self.pg,self.state,threading.Lock(),self.saved,self.pet,self.brain,self.audio,self.coffee,self.feed,Mock())
    def draw(self):
        with patch("khonshu_inline_panels.draw_shard_amount"):self.p.draw(NS(blit=Mock()),None,None,lambda f,s,a,c:Text(s),lambda s,f,w:textwrap.wrap(s,max(1,w//7)),Mock())
    def click(self,x,y):self.p.event(NS(type=1,button=1,pos=(202+x,490+y)),Mock(),Mock())
    def test_all_modes_draw_within_panel(self):
        self.state['oracle_claim']=claim_oracle({})[0]
        for mode in ['history','notes','settings','bazaar','scheduled','oracle','notifications']:
            self.p.open(mode);self.draw()
            for r,_ in self.p.hit:self.assertTrue(202<=r.x<=r.right<=822 and 490<=r.y<=r.bottom<=675)
    def test_every_settings_section_and_category_draws(self):
        for mode,num in [('settings',len(SETTINGS)),('bazaar',len(CATEGORIES))]:
            self.p.open(mode)
            for i in range(num):self.p.section=i;self.draw()
    def test_history_scroll(self):
        self.p.open('history');self.draw();self.assertEqual(self.p.scroll,0)
    def test_notes_add_edit_delete(self):
        self.p.open('notes');self.draw();self.click(310,12);self.p.editor.reset('Second fact');self.p.submit();self.assertEqual(self.state['memory_notes'],['A fact','Second fact'])
        self.draw();self.click(400,46);self.p.editor.reset('Revised');self.p.submit();self.assertEqual(self.state['memory_notes'][0],'Revised')
        self.draw();self.click(550,46);self.click(550,46);self.assertEqual(self.state['memory_notes'],['Second fact'])
    def test_settings_propagate(self):
        self.p.change('pet_scale',65);self.assertEqual(self.pet.get_nowait(),('settings',{'pet_scale':65}))
        self.p.change('english_style','mythic');self.assertEqual(self.brain.english_style,'mythic')
        self.p.change('coffee_minutes',15);self.assertTrue(self.coffee.is_set());self.assertEqual(self.state['coffee_last_minutes'],15)
        self.p.change('blip_volume',25);self.audio.assert_called_once()
    def test_preview_does_not_spend(self):
        self.p.open('bazaar');self.p.selected='thoth';self.assertEqual(slots(self.p.preview())['environment'],'thoth');self.assertEqual(self.state['treasury']['balance'],1000)
        self.p.equip('thoth');self.assertEqual(self.state['treasury']['balance'],720);self.p.equip('thoth');self.assertEqual(self.state['treasury']['balance'],720)
        self.p.unequip();self.assertNotIn('environment',slots(self.state['treasury']))
    def test_reminder_add_edit_toggle_delete(self):
        self.p.open('scheduled');self.p.add_reminder('Remind me in 30 minutes to stretch');t=self.state['reminders'][0];ident=t['id'];self.p.selected=ident;self.draw()
        self.p.reminder_edit(ident,'title','Stretch');self.p.reminder_edit(ident,'repeat','weekly');self.p.reminder_edit(ident,'enabled',None);self.assertFalse(self.state['reminders'][0]['enabled']);self.p.reminder_edit(ident,'delete',None);self.assertEqual(self.state['reminders'],[])
    def test_notification_sequence_and_pet(self):
        q=queue.Queue();q.put(('A','one'));q.put(('B','two'));deliver_pending_notifications(q,pet_mode=False,pet_available=True,pet_commands=self.pet,desktop_send=self.feed.push)
        self.assertEqual(self.feed.advance(0),('A','one'));self.assertEqual(self.feed.advance(7999),('A','one'));self.assertEqual(self.feed.advance(8000),('B','two'));self.feed.dismiss();self.assertIsNone(self.feed.advance(8001));self.assertEqual(len(self.feed.history),2)
        q.put(('C','three'));deliver_pending_notifications(q,pet_mode=True,pet_available=True,pet_commands=self.pet,desktop_send=self.feed.push);self.assertEqual(self.pet.get_nowait(),('bubble','three'));self.assertEqual(len(self.feed.history),2)
    def test_main_routes_no_toasts_or_new_panels(self):
        src=Path('virtual_khonshu_v225.py').read_text();self.assertNotIn('notification.notify(',src);self.assertNotIn('CompanionWindows(',src);self.assertIn('desktop_send=feed.push',src);self.assertIn('inline.draw(screen',src)
