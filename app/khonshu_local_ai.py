"""Opt-in, per-user local inference. No admin rights, startup service or cloud API."""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import socket
import sys
import subprocess
import tempfile
import threading
import time
from urllib import request
import zipfile

ENGINE_VERSION = 'v0.40.14'
ENGINE_URL = f'https://github.com/ollama/ollama/releases/download/{ENGINE_VERSION}/ollama-windows-amd64.zip'
ENGINE_SHA = '65d68cade6cf6375f398b518224f8c8a15e062387f38cf477abfc848de7e7e29'
ENGINE_BYTES = 1601954968
MODELS = {'light':'qwen2.5:1.5b', 'balanced':'qwen2.5:3b'}
MIN_DISK = 12 * 1024**3
EXTERNAL = 'http://127.0.0.1:11434'
LOCAL_HTTP = request.build_opener(request.ProxyHandler({}))

class Cancelled(OSError): pass

def check_cancel(cancel):
    if cancel.is_set(): raise Cancelled('Setup cancelled.')

def ram_gib():
    if os.name == 'nt':
        class Memory(ctypes.Structure):
            _fields_ = [('length',ctypes.c_ulong),('load',ctypes.c_ulong)] + [(k,ctypes.c_ulonglong) for k in ('total','available','page','page_avail','virtual','virtual_avail','extended')]
        s=Memory(); s.length=ctypes.sizeof(s)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)): return s.total / 1024**3
    return 0

def recommended(ram): return 'balanced' if ram >= 15 else 'light' if ram >= 7 else 'offline'

def supported(): return os.name == 'nt' and platform.machine().lower() in ('amd64','x86_64')

def safe_extract(archive, dest, cancel):
    """Extract only regular files beneath a fresh staging directory."""
    with zipfile.ZipFile(archive) as z:
        if sum(i.file_size for i in z.infolist()) > 8*1024**3: raise OSError('Engine archive exceeds size limit.')
        for i in z.infolist():
            check_cancel(cancel)
            p=PurePosixPath(i.filename.replace('\\','/'))
            if p.is_absolute() or not p.parts or any(x in ('..','.') or ':' in x for x in p.parts) or (i.external_attr >> 16)&0o170000 == 0o120000:
                raise OSError('Unsafe engine archive path.')
            target=dest.joinpath(*p.parts)
            if i.is_dir(): target.mkdir(parents=True,exist_ok=True); continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src, target.open('wb') as out:
                while True:
                    check_cancel(cancel); chunk=src.read(1024*1024)
                    if not chunk: break
                    out.write(chunk)

def download_engine(target, cancel, progress):
    h=hashlib.sha256(); n=0
    with request.urlopen(ENGINE_URL, timeout=15) as src, target.open('wb') as dst:
        while True:
            check_cancel(cancel); chunk=src.read(1024*1024)
            if not chunk: break
            n+=len(chunk)
            if n>ENGINE_BYTES: raise OSError('Unexpected engine download size.')
            h.update(chunk); dst.write(chunk); progress('Downloading AI engine',n,ENGINE_BYTES)
    if n!=ENGINE_BYTES or h.hexdigest()!=ENGINE_SHA: raise OSError('Engine checksum mismatch. Nothing was installed.')

def api(base, path, data=None, timeout=5):
    req=request.Request(base+path, data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    return LOCAL_HTTP.open(req, timeout=timeout)

def installed_models(base):
    with api(base,'/api/tags') as r: return {m.get('name') for m in json.load(r).get('models',[]) if isinstance(m,dict)}

def terminate_owned(proc):
    if proc is None or proc.poll() is not None: return
    if os.name=='nt':
        try: subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=8)
        except (OSError,subprocess.TimeoutExpired): pass
    if proc.poll() is None: proc.terminate()
    try: proc.wait(timeout=5)
    except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=5)

class LocalAI:
    def __init__(self, profile):
        self.root=Path(profile)/'local_ai'; self.config=self.root/'preferences.json'
        self.engine=self.root/('ollama-'+ENGINE_VERSION); self.models=self.root/'models'
        self.lock=threading.RLock(); self.proc=None; self.base=None; self.closed=False; self.closing=threading.Event()
    def choice(self):
        try: value=json.loads(self.config.read_text(encoding='utf-8')).get('mode')
        except (OSError,ValueError,AttributeError): return None
        return value if value in ('offline','existing',*MODELS) else None
    def save(self, mode):
        if mode not in ('offline','existing',*MODELS): raise ValueError('Invalid mode')
        self.root.mkdir(parents=True,exist_ok=True); tmp=self.config.with_suffix('.tmp')
        tmp.write_text(json.dumps({'mode':mode}),encoding='utf-8'); os.replace(tmp,self.config)
    def exe(self):
        p=self.engine/'ollama.exe'
        return p if p.is_file() else None
    def install(self, mode, cancel, progress):
        if mode not in MODELS or not supported(): raise OSError('Portable AI requires Windows x64.')
        self.root.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(self.root).free < MIN_DISK: raise OSError('Keep at least 12 GB free for AI setup.')
        with self.lock:
            try:
                if not self.exe():
                    with tempfile.TemporaryDirectory(prefix='setup-',dir=self.root) as tmp:
                        temp=Path(tmp); archive=temp/'engine.zip'; stage=temp/'engine'; stage.mkdir()
                        download_engine(archive,cancel,progress); progress('Verifying and extracting engine',0,0)
                        safe_extract(archive,stage,cancel); check_cancel(cancel)
                        if not (stage/'ollama.exe').is_file(): raise OSError('Engine executable missing.')
                        if self.engine.exists(): shutil.rmtree(self.engine)
                        stage.replace(self.engine)
                progress('Starting local AI',0,0); base=self._start(cancel)
                model=MODELS[mode]
                if model not in installed_models(base):
                    with api(base,'/api/pull',{'model':model,'stream':True},timeout=30) as response:
                        done=False
                        for line in response:
                            check_cancel(cancel); event=json.loads(line)
                            if event.get('error'): raise OSError(str(event['error']))
                            progress(str(event.get('status','Downloading model')),int(event.get('completed',0)),int(event.get('total',0)))
                            if event.get('status')=='success': done=True
                        if not done: raise OSError('Model download did not complete.')
                check_cancel(cancel)
                if model not in installed_models(base): raise OSError('Model not available after download.')
                self.save(mode)
            finally: self.stop()
    def _start(self,cancel=None):
        if self.closed: raise OSError('AI is shutting down.')
        if self.proc and self.proc.poll() is None and self.base: return self.base
        exe=self.exe()
        if not exe: raise OSError('Local AI engine is not installed.')
        self.models.mkdir(parents=True,exist_ok=True)
        with socket.socket() as s: s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        env=dict(os.environ,OLLAMA_HOST=f'127.0.0.1:{port}',OLLAMA_MODELS=str(self.models),OLLAMA_NO_CLOUD='1',OLLAMA_KEEP_ALIVE='1m',OLLAMA_NUM_PARALLEL='1')
        # PyInstaller sets a DLL search path for bundled libraries. Do not expose
        # that search path to the separately distributed Ollama executable.
        frozen_windows = os.name == 'nt' and getattr(sys,'frozen',False)
        if frozen_windows: ctypes.windll.kernel32.SetDllDirectoryW(None)
        try:
            self.proc=subprocess.Popen([str(exe),'serve'],cwd=str(exe.parent),env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        finally:
            if frozen_windows: ctypes.windll.kernel32.SetDllDirectoryW(str(sys._MEIPASS))
        try:
            until=time.monotonic()+40
            while time.monotonic()<until:
                check_cancel(self.closing)
                if cancel: check_cancel(cancel)
                if self.proc.poll() is not None: raise OSError('Local engine stopped unexpectedly.')
                try:
                    with api(base,'/api/version',timeout=1) as r: json.load(r)
                    self.base=base; return base
                except (OSError,ValueError): time.sleep(.25)
            raise OSError('Local engine did not start.')
        except BaseException: self.stop(); raise
    def endpoint(self):
        with self.lock:
            if self.closed: raise OSError('AI is shutting down.')
            mode=self.choice()
            if mode=='existing':
                model=os.environ.get('KHONSHU_MODEL',MODELS['balanced'])
                if model not in MODELS.values(): raise OSError('Choose a supported local Qwen model.')
                if model not in installed_models(EXTERNAL): raise OSError('Selected local model is not installed.')
                return EXTERNAL+'/api/chat',model
            if mode not in MODELS: raise OSError('Offline dialogue selected.')
            return self._start()+'/api/chat',MODELS[mode]
    def stop(self):
        with self.lock:
            proc=self.proc; self.proc=None; self.base=None; terminate_owned(proc)
    def close(self):
        self.closing.set()
        with self.lock: self.closed=True; self.stop()
