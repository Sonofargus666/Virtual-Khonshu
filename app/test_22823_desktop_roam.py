import math, random, unittest
from pathlib import Path
from PIL import Image, ImageChops
from khonshu_afk import Patrol
from khonshu_afk_bubble import bubble_geometry
from khonshu_lunar_focus import animation, fit_frame, oriented_focus_frame, BREAK_ACTORS, WORK_ACTORS

class DesktopRoamTests(unittest.TestCase):
    def test_full_area_and_speed(self):
        p=Patrol(random.Random(19)); bounds=(0,0,1920,1080); x,y=1500,700
        visited=set(); previous=None
        for i in range(16000):
            pos,dir,_=p.step(i*.1,120,True,x,y,bounds,224,320,quiet=True)
            x,y=pos
            self.assertTrue(0<=x<=1696 and 0<=y<=760)
            if previous is not None:
                self.assertLessEqual(math.dist(previous,pos),5.2+math.sqrt(2)+.01)
            if x<1696*.35 and y<760*.35: visited.add('TL')
            if x>1696*.65 and y<760*.35: visited.add('TR')
            if x<1696*.35 and y>760*.65: visited.add('BL')
            if x>1696*.65 and y>760*.65: visited.add('BR')
            if 1696*.35<=x<=1696*.65 and 760*.35<=y<=760*.65: visited.add('C')
            bx,by,w,h=bubble_geometry(x,y,224,3)
            self.assertEqual((bx-x,by-y),(4,4))
            self.assertTrue(bx+w<=1920 and by+h<=1080)
            previous=pos
        self.assertEqual(visited,{'TL','TR','BL','BR','C'})
    def test_vertical_only_and_stop(self):
        p=Patrol(random.Random(3)); bounds=(0,0,224,1000)
        pts=[p.step(i*.1,120,True,0,0,bounds,224,320,quiet=True) for i in range(400)]
        self.assertTrue(any(pos[1]>0 for pos,_,_ in pts))
        self.assertTrue(all(pos[0]==0 and d is None for pos,d,_ in pts))
        self.assertEqual(p.step(40,0,True,0,0,bounds,224,320),((0,0),None,None))
        self.assertIsNone(p.y)
    def test_tiny_work_area(self):
        p=Patrol(random.Random(3)); self.assertEqual(p.step(0,120,True,300,400,(0,0,200,200),224,320)[0],(0,0))
    def test_mirror_both_break_actors_all_frames(self):
        for name in (*BREAK_ACTORS,*WORK_ACTORS,'Finish'):
            for i,frame in enumerate(animation(name)[0]):
                before=frame.tobytes()
                base=fit_frame(frame,(202,234))
                for direction in ('right','left'):
                    flip=(name in BREAK_ACTORS)!=(direction=='left')
                    expected=base.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else base
                    result=oriented_focus_frame(name,i,(202,234),direction)
                    self.assertEqual(result.tobytes(),expected.tobytes(),(name,i,direction))
                self.assertEqual(frame.tobytes(),before)
    def test_render_wiring(self):
        pet=Path('khonshu_pet.py').read_text();focus=Path('khonshu_lunar_focus.py').read_text()
        self.assertIn('oriented_focus_frame(name,idx,',pet)
        self.assertIn('oriented_focus_frame(name,index,(310,310),treasury=treasury)',focus)
