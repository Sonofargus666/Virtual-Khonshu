import sys, types, os, queue, threading, importlib, tempfile
from pathlib import Path
from unittest.mock import Mock
from PIL import Image
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
class Rect:
 def __init__(self,*a):
  if len(a)==1:a=a[0]
  self.x,self.y,self.w,self.h=map(int,a)
 width=property(lambda s:s.w,lambda s,v:setattr(s,'w',v));height=property(lambda s:s.h,lambda s,v:setattr(s,'h',v));right=property(lambda s:s.x+s.w);bottom=property(lambda s:s.y+s.h);left=property(lambda s:s.x);top=property(lambda s:s.y);centerx=property(lambda s:s.x+s.w//2);centery=property(lambda s:s.y+s.h//2);center=property(lambda s:(s.centerx,s.centery));size=property(lambda s:(s.w,s.h));topleft=property(lambda s:(s.x,s.y))
 def collidepoint(self,p):return self.x<=p[0]<self.right and self.y<=p[1]<self.bottom
class Surface:
 def __init__(self,sz,*a,depth=32):self.sz=tuple(sz);self.depth=depth
 def get_bitsize(self):return self.depth
 def get_size(self):return self.sz
 def get_width(self):return self.sz[0]
 def get_height(self):return self.sz[1]
 def convert_alpha(self):return self
 def convert(self):return self
 def fill(self,*a,**kw):pass
 def blit(self,*a,**kw):pass
 def set_at(self,*a,**kw):pass
 def get_rect(self,**kw):
  w,h=self.sz;x,y=0,0
  if 'center' in kw:x,y=kw['center'];x-=w//2;y-=h//2
  if 'midbottom' in kw:x,y=kw['midbottom'];x-=w//2;y-=h
  return Rect(x,y,w,h)
render_calls=[]
class Font:
 def __init__(self,sz):self.sz=sz
 def set_bold(self,b):pass
 def size(self,t):return (len(t)*max(1,self.sz//2),self.sz)
 def render(self,t,a,c):
  render_calls.append((self.sz,a,t));return Surface(self.size(t),depth=32 if a else 8)
scaled_low_depth=[]
def scale(s,sz):
 if s.get_bitsize()==8:scaled_low_depth.append(tuple(sz))
 return Surface(sz,depth=s.get_bitsize())
def smoothscale(s,sz):
 if s.get_bitsize() not in (24,32):raise ValueError('Only 24-bit or 32-bit surfaces can be smoothly scaled')
 return Surface(sz,depth=s.get_bitsize())
p=types.ModuleType('pygame');p.error=RuntimeError;p.Rect=Rect;p.Surface=Surface;p.SRCALPHA=1;p.RESIZABLE=16;p.FULLSCREEN=32
p.init=lambda:None;p.quit=lambda:None
p.font=types.SimpleNamespace(SysFont=lambda n,s,**kw:Font(s),Font=lambda n,s:Font(s),get_init=lambda:True);p.image=types.SimpleNamespace(load=lambda file:Surface(Image.open(file).size),fromstring=lambda b,sz,fmt:Surface(sz));p.transform=types.SimpleNamespace(scale=scale,smoothscale=smoothscale,rotate=lambda s,a:s)
p.draw=Mock();p.mouse=Mock();p.mouse.get_pos.return_value=(-10,-10);p.key=Mock();p.mixer=Mock();p.mixer.get_init.return_value=True;p.time=types.SimpleNamespace(Clock=lambda:types.SimpleNamespace(tick=lambda fps:None,get_time=lambda:17),get_ticks=lambda:1000)
p.event=types.SimpleNamespace(get=lambda:[]);p.display=Mock();p.display.set_mode.side_effect=lambda sz,*a,**kw:Surface(sz);p.display.get_desktop_sizes.return_value=[(1920,1080)];p.display.get_window_display_index.return_value=0;p.display.get_window_size.side_effect=lambda:p.display.set_mode.call_args.args[0]
sys.modules['pygame']=p
import virtual_khonshu_v225 as app
class Proc:
 def __init__(self,*a,**k):self.alive=False;self.pid=None
 def start(self):self.alive=True;self.pid=1
 def is_alive(self):return self.alive
 def join(self,*a,**k):self.alive=False
 def terminate(self):self.alive=False
class IPCQueue(queue.Queue):
 def close(self):pass
 def cancel_join_thread(self):pass
ctx=types.SimpleNamespace(Event=threading.Event,Queue=IPCQueue,Process=Proc)
app.mp.get_context=lambda *a:ctx
app.threading.Thread=lambda *a,**k:types.SimpleNamespace(start=lambda:None)
app.save_state=lambda:True
n=[0]
def flip():
 n[0]+=1
 if n[0]>=16:raise AssertionError("Startup test did not stop")
p.display.flip.side_effect=flip
with tempfile.TemporaryDirectory() as d:
 from unittest.mock import patch
 with patch.object(Path,'write_text',return_value=0):
  app.main(startup_check=True)
assert n[0]==14,n;assert any(c.args[1]==p.FULLSCREEN for c in p.display.set_mode.call_args_list if len(c.args)>1);assert p.display.set_mode.call_args.args[1]==p.RESIZABLE;assert any(sz==15 and aa for sz,aa,t in render_calls), 'native antialiased button rendering missing';assert any(sz==40 and aa for sz,aa,t in render_calls), 'native timer rendering missing';print('simulated first frames executed',n,'native font rendering verified')
