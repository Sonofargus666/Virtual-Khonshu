"""Regression checks for variable-depth replies and Windows PE/icon packaging."""
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
from PIL import Image
from khonshu_brain import KhonshuBrain
from khonshu_reply_length import reply_budget, fit_reply
from khonshu_archive import append_archive, clean_archive
from khonshu_recap import append_exchange, model_history
from khonshu_state_store import read_best_state

ROOT = Path(__file__).resolve().parent

class ReplyDepthTests(unittest.TestCase):
    def test_brief_limits(self):
        for text in ('Hi!', 'Give only the number.', 'Explain gravity in one sentence.', 'Explain hieroglyphs in twelve words or fewer.', 'Give me one short line.'):
            self.assertEqual(reply_budget(text).name, 'brief', text)
    def test_detailed_requests(self):
        for text in ('Explain how an electric motor works.', 'Compare two Egyptian temples.', 'Give me a step-by-step plan.', 'Tell me more.', 'Why does the moon change shape?'):
            self.assertEqual(reply_budget(text).name, 'detailed', text)
    def test_normal_not_false_short(self):
        self.assertEqual(reply_budget('What is a short circuit?').name, 'normal')
    def test_generation_parameters_and_long_response(self):
        answer = ('The Moon is visible because it reflects sunlight. ' * 24).strip()
        class Reply:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self): return json.dumps({'message':{'content':answer}}).encode()
        b=KhonshuBrain()
        with patch('khonshu_brain.request.urlopen',return_value=Reply()) as call:
            res=b.reply('Explain the phases of the Moon in detail.',[],{})
        payload=json.loads(call.call_args.args[0].data)
        self.assertEqual(payload['options']['num_predict'],800)
        self.assertEqual(payload['options']['num_ctx'],8192)
        self.assertEqual(res.message,answer)
        self.assertIn('several short paragraphs',payload['messages'][0]['content'])
        self.assertIn('easy, everyday English',payload['messages'][0]['content'])
        with patch('khonshu_brain.request.urlopen',return_value=Reply()) as call:
            b._ollama_reply('Give only the number.',[],{})
        self.assertEqual(json.loads(call.call_args.args[0].data)['options']['num_predict'],128)
    def test_rewrite_preserves_depth(self):
        class Reply:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self): return b'{"message":{"content":"An explanation."}}'
        with patch('khonshu_brain.request.urlopen',return_value=Reply()) as call:
            KhonshuBrain()._ollama_reply('Explain gravity in detail.',[],{},rewrite_draft='Of course, here are the details.')
        p=json.loads(call.call_args.args[0].data)
        self.assertIn('keep the requested level of detail',p['messages'][0]['content'])
        self.assertEqual(p['options']['num_predict'],800)
    def test_long_archive_and_latest_memory(self):
        text=('A useful explanation. ' * 100).strip()
        self.assertGreater(len(text),1200)
        archive=append_archive([], 'Explain this',text)
        self.assertEqual(clean_archive(archive)[-1]['content'],text)
        history,_=append_exchange([],[],'Explain this',text)
        self.assertEqual(history[-1]['content'],text)
        self.assertEqual(model_history(history)[-1]['content'],text)
    def test_long_save_reopens(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            data={'chat_archive':[{'role':'assistant','content':'a'*3500} for _ in range(600)]}
            (p/'khonshu_state.json').write_text(json.dumps(data))
            self.assertGreater((p/'khonshu_state.json').stat().st_size,1_500_000)
            restored,origin=read_best_state(p)
            self.assertEqual(origin,'current')
            self.assertEqual(restored,data)
    def test_clipping_never_mid_word(self):
        self.assertEqual(fit_reply('a sentence.',100),'a sentence.')
        self.assertLessEqual(len(fit_reply('sentence '*1000,3600)),3600)
        self.assertTrue(fit_reply('sentence '*1000,3600).endswith('sentence…'))

class LauncherTests(unittest.TestCase):
    def test_windows_gui_and_real_embedded_icon_resources(self):
        data=(ROOT/'Virtual Khonshu.exe').read_bytes()
        pe=struct.unpack_from('<I',data,0x3c)[0]
        self.assertEqual(data[pe:pe+4],b'PE\0\0')
        machine,count=struct.unpack_from('<HH',data,pe+4)
        self.assertEqual(machine,0x8664)
        opt=pe+24
        self.assertEqual(struct.unpack_from('<H',data,opt)[0],0x20b)
        self.assertEqual(struct.unpack_from('<H',data,opt+68)[0],2) # Windows GUI
        size=struct.unpack_from('<H',data,pe+20)[0]
        sections={}
        for i in range(count):
            at=opt+size+40*i
            name=data[at:at+8].rstrip(b'\0')
            virtual_size,rva,raw_size,raw=struct.unpack_from('<IIII',data,at+8)
            sections[name]=(rva,raw,raw_size)
        rva,raw,raw_size=sections[b'.rsrc']
        blob=data[raw:raw+raw_size]
        def children(off):
            named,ids=struct.unpack_from('<HH',blob,off+12)
            self.assertEqual(named,0)
            return dict(struct.unpack_from('<II',blob,off+16+8*i) for i in range(ids))
        def resource(kind,id):
            names=children(children(0)[kind]&0x7fffffff)
            lang=children(names[id]&0x7fffffff)
            entry=next(iter(lang.values()))
            addr,n,_,_=struct.unpack_from('<IIII',blob,entry)
            self.assertGreaterEqual(addr,rva)
            return blob[addr-rva:addr-rva+n]
        group=resource(14,1)
        self.assertEqual(struct.unpack_from('<HHH',group),(0,1,7))
        master=Image.open(ROOT/'khonshu_icon.png').convert('RGBA')
        for i,sz in enumerate((16,24,32,48,64,128,256)):
            img=Image.open(BytesIO(resource(3,i+1))).convert('RGBA')
            self.assertEqual(img.size,(sz,sz))
            self.assertEqual(img.tobytes(),master.resize((sz,sz),Image.Resampling.NEAREST).tobytes())
    def test_taskbar_and_no_console_wiring(self):
        launcher=(ROOT/'launcher_source/main.go').read_text()
        app=(ROOT/'virtual_khonshu_v225.py').read_text()
        self.assertIn('pythonw.exe',launcher)
        self.assertIn('CreationFlags: noWindow',launcher)
        self.assertNotIn('HideWindow: true',launcher)
        self.assertIn('import sys; import pygame',launcher)
        self.assertIn('c.Stdout = f',launcher)
        self.assertIn('c.Stderr = f',launcher)
        self.assertIn('set_app_identity()',app)
        self.assertIn('set_native_icon',app)
        self.assertIn('SW_MINIMIZE',app)
        self.assertIn('main_is_restored',app)
        self.assertTrue((ROOT/'khonshu_app.ico').is_file())

if __name__=='__main__': unittest.main()
