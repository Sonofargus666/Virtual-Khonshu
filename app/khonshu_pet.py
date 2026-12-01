"""Gothic Moon Court transparent Moon Shade for Windows.

The Moon Shade window is an independent child process and never touches Pygame. Only
simple tuples cross the multiprocessing queues. No third-party assets needed.
"""
from __future__ import annotations

import math
import queue
from khonshu_bubbles import BubbleQueue, Notice
from khonshu_afk import IdleSource, Patrol, AFK_TITLE, RETURN_LINE
from khonshu_menace import normalize_temper, return_line, TEMPER_LEVELS
from khonshu_afk_bubble import AfkBubbleWindow
import time
from pathlib import Path

PET_WIDTH = 224  # invisible side margins prevent wide capes from clipping
PET_HEIGHT = 302  # invisible vertical margin preserves float at full extent
TRANSPARENT_COLOR = '#ff00ff'


def make_fringe_free_sprite(master, scale_pct):
    """Resize a *copy* of the locked pixel-art pet for Tk colorkey windows.

    Tk uses a magenta transparent window background on Windows. LANCZOS
    interpolation creates intermediate-alpha edge pixels which Tk blends with
    that magenta key, leaving purple halos after the key is removed.

    Nearest-neighbour resampling from the ORIGINAL unscaled artwork and a
    strictly binary alpha mask avoid the mixed pixels completely. This does
    NOT modify the master asset on disk.
    """
    from PIL import Image

    scale = max(35, min(100, int(scale_pct)))
    source = master.convert('RGBA')
    alpha = source.getchannel('A').point(lambda value: 255 if value >= 128 else 0)
    source.putalpha(alpha)
    size = (max(20, int(round(source.width * scale / 100))),
            max(25, int(round(source.height * scale / 100))))
    return source.resize(size, Image.Resampling.NEAREST)


def facing_direction(mode, x, width, screen_width, previous='right'):
    if mode in ('left','right'):
        return mode
    delta=x+width/2-screen_width/2
    return 'left' if delta>28 else 'right' if delta<-28 else previous


def apply_pet_visibility(root, command: str, main_visible_event=None, topmost=True) -> bool:
    if command == 'hide':
        root.withdraw()
        return True
    if command == 'show':
        if main_visible_event is not None and main_visible_event.is_set():
            root.withdraw()
            return True
        root.deiconify()
        root.wm_attributes('-topmost', topmost)
        return True
    return False


def request_pet_visibility(command_queue, *, main_hidden: bool) -> None:
    command_queue.put('show' if main_hidden else 'hide')


def request_open_main(root, event_queue, main_visible_event=None) -> None:
    if main_visible_event is not None:
        main_visible_event.set()
    root.withdraw()
    event_queue.put(('open', None))


def compact_bubble_text(message: str, max_chars: int = 60) -> str:
    """Turn coffee reminder into short, readable and English-only pet speech."""
    result = ' '.join(str(message or '').strip().split())
    if not result:
        result = 'Coffee. The mortal vessel requires fuel.'
    if len(result) > max_chars:
        # Avoid leaving dangling broken words in speech bubbles.
        result = result[:max_chars - 3].rsplit(' ', 1)[0].rstrip(' ,;:') + '...'
    return result


def pet_motion_offset(mode, tick, scale=100):
    """Continuous time-based movement; only Still intentionally stops."""
    if mode == 'still':
        return 0, 0
    factor = scale / 100
    bob = (6 + (1.5 * math.sin(tick * .31) if mode == 'dynamic' else 0)) * math.sin(tick * 2)
    drift = 3 * math.sin(tick * .52) if mode == 'dynamic' else 0
    return round(drift * factor), round(bob * factor)


def desktop_motion_offset(mode, tick, scale, patrol, speech_visible=False, interacting=False, focus_actor=False):
    """Do not let the legacy oscillator leak into patrol pauses or AFK return."""
    if patrol.active or speech_visible or interacting or (patrol.resting_after_return and not focus_actor):
        return 0, 0
    return pet_motion_offset(mode, tick, scale)


def run_pet(event_queue, command_queue, image_path: str, saved_position=None,
            main_visible_event=None, settings=None):
    """Entry point for multiprocessing.Process (main GUI stays independent)."""
    try:
        import tkinter as tk

        root = tk.Tk()
        def callback_error(exc_type, exc, tb):
            import traceback
            event_queue.put(('error',''.join(traceback.format_exception(exc_type,exc,tb))))
            root.destroy()
        root.report_callback_exception = callback_error
        root.withdraw()
        root.title('Khonshu Moon Shade 2.28.24')
        from khonshu_shell import set_app_identity, set_tk_icon
        set_app_identity()
        set_tk_icon(root, Path(image_path).resolve().parent)
        root.overrideredirect(True)
        root.configure(bg=TRANSPARENT_COLOR)
        native = None
        if root.tk.call('tk', 'windowingsystem') == 'win32':
            root.wm_attributes('-transparentcolor', TRANSPARENT_COLOR)
            from khonshu_win_pet import PassivePetWindow
            native = PassivePetWindow(root)
        else:
            root.wm_attributes('-topmost', True)

        # Pillow is already a declared dependency and keeps the EXACT approved
        # sprite artwork at any user-selected size. No regenerated character art.
        try:
            from PIL import Image, ImageTk
            original = Image.open(str(Path(image_path))).convert('RGBA')
        except ImportError:
            original = None
        config = dict(settings or {})
        from khonshu_cosmetics import character, slots, paper_style
        from khonshu_wardrobe import cloak_key
        pet_treasury=config.get('treasury',{})
        def cosmetic_master(t):
            if not any(c in slots(t) for c in ('cloak','staff','adorn','effect')):return Image.open(str(Path(image_path))).convert('RGBA')
            return character(t).resize((202,234),Image.Resampling.NEAREST)
        if original is not None:original=cosmetic_master(pet_treasury)
        scale_pct = max(35, min(100, int(config.get('pet_scale', 100))))
        opacity_pct = max(10, min(100, int(config.get('pet_opacity', 100))))
        pet_motion = config.get('pet_motion', 'float') if config.get('pet_motion') in ('float', 'still', 'dynamic') else 'float'
        pet_facing = config.get('pet_facing', 'auto')
        pet_topmost = config.get('pet_topmost', True) is not False
        pet_afk = config.get('pet_afk', True) is not False
        pet_afk_comments = config.get('pet_afk_comments', True) is not False
        pet_afk_minutes = config.get('pet_afk_minutes', 2)
        pet_divine_temper = normalize_temper(config.get('pet_divine_temper'))
        if pet_afk_minutes not in (1,2,5,10): pet_afk_minutes = 2
        patrol, idle_source = Patrol(), IdleSource()
        idle_seconds, idle_checked = 0.0, -1.0
        work_bounds = (0,0,root.winfo_screenwidth(),root.winfo_screenheight())
        interacting = False
        facing = 'right'
        current_width = max(224, int(round(PET_WIDTH * scale_pct / 100)))
        sprite_y = max(80 + round(117 * scale_pct / 100), round(172 * scale_pct / 100))
        current_height = max(round(PET_HEIGHT * scale_pct / 100), sprite_y + round(117 * scale_pct / 100) + 10)
        photo = tk.PhotoImage(file=str(Path(image_path)))
        canvas = tk.Canvas(root, width=current_width, height=current_height,
                           bg=TRANSPARENT_COLOR, highlightthickness=0, bd=0,
                           cursor='hand2')
        canvas.pack(fill='both', expand=True)
        sprite_id = canvas.create_image(current_width // 2, sprite_y, image=photo, tags='sprite')
        canvas.photo = photo

        from khonshu_lunar_focus import focus_frame_index as focus_index, oriented_focus_frame
        focus_actor=None
        focus_photo_key=None
        focus_photos={}
        def update_orientation(x=None, force=False, travel=None):
            nonlocal photo, facing, focus_photo_key
            focus_photo_key=None
            direction = facing_direction(pet_facing, root.winfo_x() if x is None else x, current_width, root.winfo_screenwidth(), facing)
            if pet_facing == 'auto' and travel in ('left','right'): direction = travel
            if original is not None and (force or direction != facing):
                scaled = make_fringe_free_sprite(original, scale_pct)
                if direction == 'left': scaled = scaled.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                photo = ImageTk.PhotoImage(scaled)
                canvas.photo = photo
                canvas.itemconfigure(sprite_id,image=photo)
            facing=direction

        bubbles = BubbleQueue()
        from tkinter import font as tkfont
        speech_font = tkfont.Font(root=root, family='Consolas', size=-12)
        visible = False
        afk_bubble = None

        def apply_settings(updated, initial_position=None):
            nonlocal photo, scale_pct, opacity_pct, current_width, current_height, sprite_y, pet_motion, pet_facing, pet_topmost, original, pet_treasury
            nonlocal pet_afk, pet_afk_comments, pet_afk_minutes, pet_divine_temper
            old_settings = (scale_pct, opacity_pct, pet_motion, pet_facing, pet_topmost, pet_treasury)
            if not isinstance(updated, dict):
                return
            pet_divine_temper = normalize_temper(updated.get('pet_divine_temper', pet_divine_temper))
            pet_afk = updated.get('pet_afk', pet_afk) is not False
            pet_afk_comments = updated.get('pet_afk_comments', pet_afk_comments) is not False
            if updated.get('pet_afk_minutes') in (1,2,5,10): pet_afk_minutes = updated['pet_afk_minutes']
            if 'treasury' in updated and updated['treasury'] != pet_treasury:
                pet_treasury=updated['treasury']
                if original is not None:original=cosmetic_master(pet_treasury)
            try:
                scale_pct = max(35, min(100, int(updated.get('pet_scale', scale_pct))))
                opacity_pct = max(10, min(100, int(updated.get('pet_opacity', opacity_pct))))
                next_motion = updated.get('pet_motion', pet_motion)
                if next_motion in ('float', 'still', 'dynamic'):
                    pet_motion = next_motion
                pet_facing = updated.get('pet_facing', pet_facing)
                pet_topmost = updated.get('pet_topmost', pet_topmost) is not False
            except (TypeError, ValueError):
                return
            if initial_position is None and old_settings == (scale_pct, opacity_pct, pet_motion, pet_facing, pet_topmost, pet_treasury):
                return
            patrol.reset(keep_rest=old_settings[2] == pet_motion)
            current_width = max(224, int(round(PET_WIDTH * scale_pct / 100)))
            sprite_y = max(80 + round(117 * scale_pct / 100), round(172 * scale_pct / 100))
            current_height = max(round(PET_HEIGHT * scale_pct / 100), sprite_y + round(117 * scale_pct / 100) + 10)
            canvas.configure(width=current_width, height=current_height)
            canvas.coords(sprite_id, current_width // 2, sprite_y)
            try:
                root.wm_attributes('-alpha', opacity_pct / 100.0)
            except tk.TclError:
                pass
            old_x = initial_position[0] if initial_position else root.winfo_x()
            old_y = initial_position[1] if initial_position else root.winfo_y()
            x = min(max(0, old_x), max(0, root.winfo_screenwidth() - current_width))
            y = min(max(0, old_y), max(0, root.winfo_screenheight() - current_height))
            root.geometry(f'{current_width}x{current_height}+{x}+{y}')
            if native is not None:
                if initial_position is None and old_settings[4] != pet_topmost:
                    native.set_layer(pet_topmost)
            elif initial_position is not None or old_settings[4] != pet_topmost:
                root.wm_attributes('-topmost', pet_topmost)
            update_orientation(x, force=(initial_position is not None or old_settings[0]!=scale_pct or old_settings[5]!=pet_treasury))
            if bubbles.current:
                draw_bubble()  # fixed bubble width; preserve page and deadline

        def draw_bubble():
            nonlocal afk_bubble
            canvas.delete('speech')
            if not visible:
                if afk_bubble: afk_bubble.hide()
                return
            if not bubbles.current:
                if afk_bubble: afk_bubble.dismiss(time.monotonic())
                return
            lines = bubbles.pages[bubbles.page]
            height = 16 + len(lines) * 14
            pb,pf,pe,_=paper_style(pet_treasury) if slots(pet_treasury).get('papyrus')=='bubble' else ('#10131f','#f4e9d2','#b99a65','')
            if bubbles.current.title == AFK_TITLE:
                if afk_bubble is None:
                    afk_bubble = AfkBubbleWindow(root,speech_font,clear_afk_bubble,TRANSPARENT_COLOR)
                afk_bubble.set_content(lines,(pb,pf,pe),bubbles.until,current_width)
                return
            if afk_bubble: afk_bubble.hide()  # Real notifications take priority.
            canvas.create_rectangle(4,4,current_width-4,4+height,fill=pb,outline=pe,width=1,tags='speech')
            canvas.create_polygon(current_width//2-5,4+height,current_width//2+5,4+height,current_width//2,12+height,fill=pb,outline=pe,tags='speech')
            for i,line in enumerate(lines):
                canvas.create_text(current_width//2,17+i*14,text=line,fill=pf,font=speech_font,tags='speech')
            if len(bubbles.pages)>1:
                canvas.create_text(current_width-8,9,text=f'{bubbles.page+1}/{len(bubbles.pages)}',anchor='ne',fill=pe,font=('Consolas',6),tags='speech')

        def clear_afk_bubble():
            # Discard local chatter only; preserve pending task reminders.
            for notice in list(bubbles.pending):
                if notice.title == AFK_TITLE: bubbles.pending.remove(notice)
            if bubbles.current and bubbles.current.title == AFK_TITLE:
                bubbles.dismiss()
                draw_bubble()
        def enqueue_bubble(message):
            clear_afk_bubble()  # Real reminders take priority over idle chatter.
            bubbles.add(Notice.parse(message))

        def finish_afk_return(position, greet=True):
            # One immediate relocation; do not animate the journey back.
            root.geometry(f'+{position[0]}+{position[1]}')
            clear_afk_bubble()
            # Do not carry the old chatter across the teleport. The new greeting
            # uses the ordinary 300 ms fade, without changing notification priority.
            if afk_bubble: afk_bubble.hide()
            if greet and pet_afk_comments and not (bubbles.current or bubbles.pending):
                patrol.last_return_line = return_line(pet_divine_temper, patrol.rng, patrol.last_return_line)
                bubbles.add(Notice(AFK_TITLE, patrol.last_return_line))

        def return_on_pet_input():
            position = patrol.stop_for_input(work_bounds, current_width, current_height)
            if position is not None:
                finish_afk_return(position)
            else:
                clear_afk_bubble()
            return position

        def set_visible(show):
            nonlocal visible
            if show:
                if visible: return
                if native: native.show(pet_topmost)
                else: apply_pet_visibility(root,'show',main_visible_event,pet_topmost)
                visible = True
            else:
                if visible:
                    if patrol.active and idle_source.idle_seconds() < pet_afk_minutes*60:
                        position = patrol.stop_for_input(work_bounds, current_width, current_height)
                        if position is not None: finish_afk_return(position, greet=False)
                    if native: native.hide()
                    else: root.withdraw()
                visible = False
                patrol.reset()
                clear_afk_bubble()
                for notice in bubbles.drain():
                    event_queue.put(('notice_return',notice.payload()))
                canvas.delete('speech')
                if afk_bubble: afk_bubble.hide()

        def advance_bubble(tick):
            previous = bubbles.current
            if bubbles.advance(tick, speech_font.measure, current_width-22):
                draw_bubble()
                if bubbles.current is not None and bubbles.current is not previous and bubbles.current.title != AFK_TITLE:
                    event_queue.put(('bubble_shown', bubbles.current.payload()))

        def animate_float():
            nonlocal photo, focus_photo_key, idle_seconds, idle_checked, work_bounds
            # Use the same normal Moon Shade window dimensions, not a widget.
            if not visible:
                root.after(100, animate_float)
                return
            tick = time.monotonic()
            # Read fresh input every active patrol frame; cached input can otherwise
            # keep moving after the user has returned. Work area needs less polling.
            if patrol.active or tick-idle_checked >= .25:
                idle_seconds = idle_source.idle_seconds()
            if tick-idle_checked >= .25:
                idle_checked = tick
                work_bounds = idle_source.bounds(root.winfo_screenwidth(),root.winfo_screenheight())
            allowed = (pet_afk and pet_motion != 'still' and not focus_actor and not interacting
                       and (main_visible_event is None or not main_visible_event.is_set()))
            was_active = patrol.active
            position, travel, line = patrol.step(tick,idle_seconds,allowed,
                root.winfo_x(),root.winfo_y(),work_bounds,
                current_width,current_height,threshold=pet_afk_minutes*60,
                quiet=not pet_afk_comments or bool(bubbles.current or bubbles.pending),
                temper=pet_divine_temper)
            if patrol.just_returned and position is not None:
                finish_afk_return(position)
            elif position is not None:
                if position != (root.winfo_x(),root.winfo_y()):
                    root.geometry(f'+{position[0]}+{position[1]}')
                # Turn only the sprite, in the actual travel direction. Keep
                # the last facing during pauses, including at screen corners.
                if travel in ('left','right'):
                    update_orientation(position[0],travel=travel)
            if was_active and not patrol.active and not patrol.just_returned:
                clear_afk_bubble()
            if not pet_afk_comments: clear_afk_bubble()
            if line: bubbles.add(Notice(AFK_TITLE,line))
            advance_bubble(tick)
            # No independent float/bob while patrolling or its speech fades.
            if afk_bubble:
                px,py = position if position is not None else (root.winfo_x(),root.winfo_y())
                afk_bubble.sync(tick,px,py,current_width,opacity_pct,pet_topmost)
            x_shift, bob = desktop_motion_offset(pet_motion, tick, scale_pct, patrol,
                speech_visible=bool(afk_bubble and afk_bubble.visible),
                interacting=interacting, focus_actor=bool(focus_actor))
            if focus_actor:
                name,start,phase,frozen=focus_actor
                idx=focus_index(name,tick-start if frozen is None else frozen)
                key=(name,idx,scale_pct,facing,cloak_key(pet_treasury))
                if key!=focus_photo_key:
                    if key not in focus_photos:
                        # Fit the entire desk inside normal pet sprite bounds.
                        im=oriented_focus_frame(name,idx,(round(202*scale_pct/100),round(234*scale_pct/100)),facing,treasury=pet_treasury)
                        im.putalpha(im.getchannel('A').point(lambda a:255 if a>=128 else 0))
                        if len(focus_photos)>=80:focus_photos.clear()
                        focus_photos[key]=ImageTk.PhotoImage(im)
                    photo=focus_photos[key];canvas.photo=photo;canvas.itemconfigure(sprite_id,image=photo);focus_photo_key=key
                canvas.coords(sprite_id,current_width//2+x_shift,sprite_y+bob)
            else:
                if focus_photo_key is not None:update_orientation(force=True)
                canvas.coords(sprite_id, current_width // 2 + x_shift, sprite_y + bob)
            root.after(25, animate_float)
        root.after(25, animate_float)

        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x = max(0, sw - current_width - 24)
        y = max(0, sh - current_height - 74)
        if isinstance(saved_position, (list, tuple)) and len(saved_position) == 2:
            try:
                x = max(0, min(max(0, sw - current_width), int(saved_position[0])))
                y = max(0, min(max(0, sh - current_height), int(saved_position[1])))
            except (TypeError, ValueError):
                pass
        root.geometry(f'{current_width}x{current_height}+{x}+{y}')
        apply_settings(config, (x, y))
        drag = {'sx':0, 'sy':0, 'x':0, 'y':0, 'moved':False}

        def on_press(event):
            nonlocal interacting, idle_seconds, idle_checked
            interacting = True
            idle_seconds, idle_checked = 0.0, time.monotonic()
            home = return_on_pet_input()
            drag.update(sx=event.x_root, sy=event.y_root,
                        x=home[0] if home is not None else root.winfo_x(),
                        y=home[1] if home is not None else root.winfo_y(), moved=False)
        def on_move(event):
            dx, dy = event.x_root - drag['sx'], event.y_root - drag['sy']
            if abs(dx) + abs(dy) > 6:
                drag['moved'] = True
            if drag['moved']:
                root.geometry(f'+{max(0, min(sw - current_width, drag["x"] + dx))}'
                              f'+{max(0, min(sh - current_height, drag["y"] + dy))}')
        def open_main():
            if main_visible_event is not None:
                main_visible_event.set()
            set_visible(False)
            event_queue.put(('open', None))
        def on_release(event):
            nonlocal interacting
            interacting = False
            if drag['moved']:
                update_orientation()
                event_queue.put(('position', [root.winfo_x(), root.winfo_y()]))
            elif bubbles.current and event.y < 75:
                # Click advances the current page or dismisses the last one.
                bubbles.until = 0
                advance_bubble(time.monotonic())
            else:
                open_main()

        for widget in (canvas,):
            widget.bind('<ButtonPress-1>', on_press)
            widget.bind('<B1-Motion>', on_move)
            widget.bind('<ButtonRelease-1>', on_release)

        menu = tk.Menu(root, tearoff=False, bg='#121523', fg='#efe7da', activebackground='#40354b', activeforeground='#d8c7a3', borderwidth=1, font=('Segoe UI', 10))
        menu.add_command(label='Open Moon Theatre', command=open_main)
        def quick_set(key,value):
            apply_settings({key:value})
            event_queue.put(('pet_settings',{key:value}))
        def submenu(label,key,values):
            child=tk.Menu(menu,tearoff=False,bg='#121523',fg='#efe7da',activebackground='#40354b')
            for title,value in values:
                child.add_command(label=title,command=lambda v=value:quick_set(key,v))
            menu.add_cascade(label=label,menu=child)
        submenu('Size','pet_scale',[(f'{v}%',v) for v in (35,50,65,80,100)])
        submenu('Opacity','pet_opacity',[(f'{v}%',v) for v in (10,25,50,75,100)])
        submenu('Orientation','pet_facing',[('Automatic','auto'),('Left','left'),('Right','right')])
        submenu('Layer','pet_topmost',[('Always on top',True),('Normal window',False)])
        submenu('Movement','pet_motion',[('Gentle','float'),('Dynamic','dynamic'),('Still','still')])
        submenu('AFK patrol','pet_afk',[('On',True),('Off',False)])
        submenu('AFK after','pet_afk_minutes',[(f'{v} min',v) for v in (1,2,5,10)])
        submenu('AFK comments','pet_afk_comments',[('On',True),('Off',False)])
        submenu('Divine Temper','pet_divine_temper',[(v.title(),v) for v in TEMPER_LEVELS])
        menu.add_separator()
        menu.add_command(label='Preview coffee speech',
                         command=lambda:enqueue_bubble('Coffee. The mortal vessel requires fuel.'))
        menu.add_command(label='Preview judgment speech',
                         command=lambda:enqueue_bubble('JUDGMENT: CHAOTIC, SALVAGEABLE.'))
        menu.add_separator()
        menu.add_command(label='Quit Khonshu', command=lambda:event_queue.put(('quit', None)))
        def on_context(event):
            nonlocal interacting, idle_seconds, idle_checked
            interacting = True
            idle_seconds, idle_checked = 0.0, time.monotonic()
            return_on_pet_input()
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()
                interacting = False
        for widget in (canvas,):
            widget.bind('<Button-3>', on_context)

        def poll_parent_commands():
            nonlocal focus_actor
            # Bound work per tick so bursts cannot starve Tk input/animation.
            try:
                for _ in range(32):
                    try: cmd = command_queue.get_nowait()
                    except queue.Empty: break
                    if isinstance(cmd,tuple) and len(cmd)==2 and cmd[0]=='bubble':
                        if main_visible_event is None or not main_visible_event.is_set():
                            enqueue_bubble(cmd[1])
                        else:
                            event_queue.put(('notice_return',Notice.parse(cmd[1]).payload()))
                    elif isinstance(cmd,tuple) and len(cmd)==2 and cmd[0]=='cancel_task':
                        if bubbles.cancel_task(cmd[1]): draw_bubble()
                    elif isinstance(cmd,tuple) and len(cmd)==2 and cmd[0]=='focus_actor':
                        focus_actor=cmd[1]
                        if not focus_actor:update_orientation(force=True)
                    elif isinstance(cmd,tuple) and len(cmd)==2 and cmd[0]=='settings':
                        apply_settings(cmd[1])
                    elif cmd=='quit':
                        root.destroy(); return
                    elif cmd=='show' and (main_visible_event is None or not main_visible_event.is_set()):
                        set_visible(True)
                    elif cmd=='hide':
                        # Ignore a stale hide following a rapid return to Moon Shade.
                        if main_visible_event is None or main_visible_event.is_set(): set_visible(False)
                if main_visible_event is not None and main_visible_event.is_set():
                    set_visible(False)
                root.after(60,poll_parent_commands)
            except Exception as exc:
                event_queue.put(('error',f'Moon Shade: {type(exc).__name__}: {exc}'))
                root.destroy()
        root.after(120, poll_parent_commands)
        event_queue.put(('ready', None))
        root.mainloop()
    except Exception as exc:
        event_queue.put(('error', f'{type(exc).__name__}: {exc}'))
