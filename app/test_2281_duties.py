import unittest,os,queue,threading
from types import SimpleNamespace
from khonshu_windows import CompanionWindows
from khonshu_tasks import add_task

@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','Tk display required')
class DutiesRowTests(unittest.TestCase):
    def test_inline_title_order_and_no_horizontal_scroll(self):
        tasks,first=add_task([], 'Prepare project', 30)
        tasks,second=add_task(tasks,'Read notes',60)
        tasks.reverse()  # Test manual reorder from a saved list.
        state={'tasks':tasks}
        p=CompanionWindows(state,threading.RLock(),lambda:True,queue.Queue(),SimpleNamespace(english_style='plain'))
        try:
            p.show_tasks();p.pump();w=p.windows['tasks']
            def children(parent):
                for c in parent.winfo_children():
                    yield c;yield from children(c)
            tree=next(c for c in children(w) if c.winfo_class()=='Treeview')
            self.assertFalse(any(c.winfo_class()=='TScrollbar' and c.cget('orient')=='horizontal' for c in children(w)))
            for width in (900,700,660):
                w.geometry(f'{width}x550');p.pump();self.assertAlmostEqual(tree.xview()[1],1.0,places=2)
            tree.selection_set(first);tree.focus(first);tree.focus_force();p.pump();tree.event_generate('<F2>');p.pump()
            editor=next(c for c in tree.winfo_children() if c.winfo_class()=='Entry')
            editor.delete(0,'end');editor.insert(0,'Revised project');editor.event_generate('<Return>');p.pump();self.assertEqual(state['tasks'][0]['title'],'Revised project')
            x,y,a,b=tree.bbox(second,'up');tree.event_generate('<Button-1>',x=x+a//2,y=y+b//2);p.pump();self.assertEqual(state['tasks'][0]['id'],second)
        finally:p.close()
