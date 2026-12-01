import io, json, tempfile, threading, unittest, zipfile
from pathlib import Path
from unittest.mock import patch, Mock
import khonshu_local_ai as ai
from khonshu_brain import KhonshuBrain

class LocalSetup(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.manager=ai.LocalAI(Path(self.tmp.name)); self.cancel=threading.Event()
    def test_recommendation(self):
        self.assertEqual([ai.recommended(x) for x in (4,8,16)],['offline','light','balanced'])
    def test_no_config_or_network_before_opt_in(self):
        with patch.object(ai,'api') as api, patch.object(ai,'download_engine') as download:
            self.assertIsNone(self.manager.choice()); self.assertFalse(self.manager.root.exists())
            with self.assertRaises(OSError):self.manager.endpoint()
            self.manager.save('offline')
            with self.assertRaises(OSError):self.manager.endpoint()
            api.assert_not_called(); download.assert_not_called()
    def test_private_preference(self):
        self.manager.save('light'); self.assertEqual(ai.LocalAI(Path(self.tmp.name)).choice(),'light')
        self.assertEqual(set(json.loads(self.manager.config.read_text())),{'mode'})
    def test_existing_does_not_spawn_or_kill(self):
        self.manager.save('existing')
        with patch.object(ai,'installed_models',return_value={'qwen2.5:3b'}), patch.object(ai.subprocess,'Popen') as spawn:
            self.assertEqual(self.manager.endpoint(),(ai.EXTERNAL+'/api/chat','qwen2.5:3b')); self.manager.close(); spawn.assert_not_called()
    def test_closed_refuses_restart(self):
        self.manager.save('balanced'); self.manager.close()
        with self.assertRaises(OSError): self.manager.endpoint()
    def test_reject_archive_escape(self):
        p=Path(self.tmp.name); z=p/'bad.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('../escape.exe','bad')
        with self.assertRaises(OSError):ai.safe_extract(z,p/'stage',self.cancel)
        self.assertFalse((p/'escape.exe').exists())
    def test_cancel_before_extract(self):
        p=Path(self.tmp.name);z=p/'a.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('ollama.exe','test')
        self.cancel.set()
        with self.assertRaises(ai.Cancelled):ai.safe_extract(z,p/'stage',self.cancel)
    def test_checksum_mismatch(self):
        p=Path(self.tmp.name)/'download.zip'
        with patch.object(ai.request,'urlopen',return_value=io.BytesIO(b'bad')),patch.object(ai,'ENGINE_BYTES',3):
            with self.assertRaisesRegex(OSError,'checksum'):ai.download_engine(p,self.cancel,lambda *a:None)
    def test_success_install_and_stop(self):
        self.manager.engine.mkdir(parents=True);(self.manager.engine/'ollama.exe').write_bytes(b'fake')
        with patch.object(ai,'supported',return_value=True),patch.object(ai,'MIN_DISK',0),patch.object(self.manager,'_start',return_value='http://127.0.0.1:6000'),patch.object(ai,'installed_models',side_effect=[set(),{'qwen2.5:1.5b'}]),patch.object(ai,'api',return_value=io.BytesIO(b'{"status":"success"}\n')),patch.object(self.manager,'stop') as stop:
            self.manager.install('light',self.cancel,lambda *a:None);self.assertEqual(self.manager.choice(),'light');stop.assert_called_once()
    def test_failure_keeps_previous_mode(self):
        self.manager.save('offline');self.manager.engine.mkdir();(self.manager.engine/'ollama.exe').write_bytes(b'fake')
        with patch.object(ai,'supported',return_value=True),patch.object(ai,'MIN_DISK',0),patch.object(self.manager,'_start',side_effect=OSError('no engine')),patch.object(self.manager,'stop') as stop:
            with self.assertRaises(OSError):self.manager.install('balanced',self.cancel,lambda *a:None)
            self.assertEqual(self.manager.choice(),'offline');stop.assert_called_once()
    def test_offline_brain_fallback(self):
        b=KhonshuBrain(); b.local_endpoint=self.manager.endpoint
        result=b.reply('What is the capital of France?',[],{})
        self.assertEqual(result.engine,'OFFLINE');self.assertTrue(result.message)
    def test_brain_uses_local_endpoint(self):
        b=KhonshuBrain();b.local_endpoint=lambda:('http://127.0.0.1:54321/api/chat','qwen2.5:1.5b')
        mock=Mock();mock.open.return_value=io.BytesIO(b'{"message":{"content":"Paris."}}')
        with patch('khonshu_brain.request.build_opener',return_value=mock):
            self.assertEqual(b._ollama_reply('Capital of France?',[],{}),'Paris.')
        req=mock.open.call_args.args[0];self.assertEqual(req.full_url,'http://127.0.0.1:54321/api/chat');self.assertEqual(json.loads(req.data)['model'],'qwen2.5:1.5b')
