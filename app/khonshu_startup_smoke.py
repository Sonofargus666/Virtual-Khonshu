"""Run on the built Windows executable: test packaged GUI libraries/assets/spawn.
Does not launch the main UI, write player state, or require an Ollama server.
"""
from pathlib import Path
import hashlib
import json
import multiprocessing as mp
import os
import queue
import time
import traceback


def run_smoke(base_dir):
    base_dir = Path(base_dir)
    report = {'ok': False, 'checks': []}
    child = None
    commands = None
    root = None
    pygame = None
    try:
        # Check that all locked assets are present and byte-identical.
        locked = json.loads((base_dir/'LOCKED_ASSET_SHA256.json').read_text(encoding='utf-8'))
        for name, digest in locked.items():
            if hashlib.sha256((base_dir/name).read_bytes()).hexdigest() != digest:
                raise RuntimeError('Asset hash mismatch: '+name)
        living_locked = json.loads((base_dir/'animations/LIVING_ART_LOCK.json').read_text(encoding='utf-8'))
        for name, digest in living_locked.items():
            if hashlib.sha256((base_dir/name).read_bytes()).hexdigest() != digest:
                raise RuntimeError('Focus asset hash mismatch: '+name)
        from khonshu_lunar_focus import animation, focus_frame_index, WORK_WEIGHTS, BREAK_ACTORS, FOCUS_TIMINGS
        assert len(animation('Finish')[0]) == 8 and focus_frame_index('Finish', 100) == 7
        assert WORK_WEIGHTS[-1] == 25
        for actor in BREAK_ACTORS:
            frames, ends = animation(actor)
            assert len(frames) == 6 and ends[-1] == round(sum(FOCUS_TIMINGS[actor])*1000)
            assert focus_frame_index(actor, 100) == 5
        report['checks'].append('approved Divine Dismissal, Rev.04 rest animations and Focus asset lock')
        from khonshu_animation import frames
        from khonshu_cosmetics import ITEMS, character
        assert len(frames('burn')) == 8 and len(ITEMS) == 42
        character({})
        report['checks'].append('locked assets, cosmetic catalog, burn GIF')
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
        import pygame
        pygame.init()
        pygame.display.set_mode((64,64))
        pygame.image.load(str(base_dir/'khonshu_locked_main.png')).convert_alpha()
        pygame.display.flip()
        report['checks'].append('Pygame display, image and SDL runtime')
        import tkinter as tk
        from PIL import Image, ImageTk
        root = tk.Tk(); root.withdraw()
        photo = ImageTk.PhotoImage(Image.open(base_dir/'khonshu_locked_pet.png').convert('RGBA'), master=root)
        root.update_idletasks()
        assert photo.width() > 0
        root.destroy(); root = None
        report['checks'].append('Tcl/Tk and Pillow ImageTk')
        from khonshu_pet import run_pet
        ctx = mp.get_context('spawn')
        visible = ctx.Event(); visible.set()
        events, commands = ctx.Queue(), ctx.Queue()
        child = ctx.Process(target=run_pet,args=(events,commands,str(base_dir/'khonshu_locked_pet.png'),None,visible,{}),daemon=True)
        child.start()
        deadline = time.monotonic()+20
        while time.monotonic()<deadline:
            try: kind, value = events.get(timeout=.5)
            except queue.Empty:
                if not child.is_alive(): raise RuntimeError('Moon Shade child exited during startup')
                continue
            if kind == 'error': raise RuntimeError(value)
            if kind == 'ready': break
        else: raise RuntimeError('Moon Shade child startup timed out')
        commands.put('quit'); child.join(5)
        if child.is_alive() or child.exitcode != 0: raise RuntimeError('Moon Shade child did not exit cleanly')
        report['checks'].append('multiprocessing Moon Shade child startup and shutdown')
        report['ok'] = True
    except Exception:
        report['error'] = traceback.format_exc()
    finally:
        if child and child.is_alive():
            if commands: commands.put('quit')
            child.join(1)
            if child.is_alive(): child.terminate(); child.join(2)
        if root:
            try: root.destroy()
            except Exception: pass
        if pygame: pygame.quit()
        report_dir = Path(os.environ.get('KHONSHU_BUILD_REPORT_DIR') or base_dir)
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir/'khonshu_smoke_test.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report['ok']
