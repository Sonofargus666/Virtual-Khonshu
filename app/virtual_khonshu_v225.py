import json
import math
import ctypes
from ctypes import wintypes
import multiprocessing as mp
import os
import queue
import random
import threading
import time
from pathlib import Path
from datetime import date
import sys
import traceback
import faulthandler
import tempfile

# PyInstaller's multiprocessing hook must run before importing GUI modules.
if __name__ == "__main__":
    mp.freeze_support()

import pygame

from khonshu_brain import (
    DEFAULT_MODEL, KhonshuBrain, clean_history, intent_from_text, preferred_language,
    context_mode,
)
from khonshu_features import (
    DEFAULT_COFFEE_MINUTES, normalize_coffee_minutes, step_coffee_minutes,
    wants_protection, blessing_message, simple_blessing_request,
)
from khonshu_pet import run_pet, request_pet_visibility
from khonshu_notifications import deliver_pending_notifications
from khonshu_hover import main_hover_offset
from khonshu_refinement import TUTORIAL, tutorial_pending, draw_ritual
from khonshu_memory import add_note, clean_notes, extract_remember_note, MAX_NOTES
from khonshu_state_store import read_best_state, read_private_state, private_profile_dir
from khonshu_needs import refresh_energy, add_offering
from khonshu_shutdown import stop_pet
from khonshu_local_ai import LocalAI
from khonshu_ai_wizard import open_setup
from khonshu_text import display_text
from khonshu_choices import propose_choice, selection_message, choice_buttons_text
from khonshu_typewriter import Typewriter
from khonshu_lunar_focus import LunarFocus, FocusPanel, normalize_config, animation as living_frames, frame_index as living_index, fit_frame as living_fit
from khonshu_pixel_scale import fit_pixel_width
from khonshu_display import configure as configure_display, logical_mouse, logical_event, present, initial_size
from khonshu_living import LivingActor, readable_font, COLORS as LIVING_COLORS, text_rate
from khonshu_lunar_calendar import phase_label, focus_discipline_reward
from khonshu_session import begin_new_session
from khonshu_recap import MAX_TURNS, clean_recap, append_exchange
from khonshu_personality import mood_for_turn, update_mood_after_turn
from khonshu_menace import normalize_temper, event_line, DEFAULT_TEMPER
from khonshu_dialogue import offered_activity
from khonshu_clipboard import get_clipboard_text, set_clipboard_text, normalize_paste, MAX_INPUT_CHARS
from khonshu_archive import clean_archive, append_archive
from khonshu_editor import TextEditor
from khonshu_oracle import oracle_for_day, clean_oracle_claim, claim_oracle
from khonshu_tasks import clean_tasks, due_task_reminders, task_reminder_valid
from khonshu_scheduler import (parse_reminder_command, clean_reminders, due_reminders, MAX_REMINDERS)
from khonshu_windows import clamp_setting
from khonshu_inline_panels import InlinePanels, NotificationFeed
from khonshu_navigation import navigation_layout, draw_dock_icon
from khonshu_treasury import clean_treasury, CATALOG, fresh_treasury
from khonshu_cosmetics import background_key, character, slots, ASSETS, paper_style
from khonshu_wardrobe import compose_cloak, cloak_key
from khonshu_shell import set_app_identity, set_native_icon, main_is_restored, main_is_minimized

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------
APP_VERSION = "2.28.30"
WIDTH = 1024
HEIGHT = 760
FPS = 60

BASE_DIR = Path(__file__).resolve().parent
SAVE_FILE = private_profile_dir() / "khonshu_state.json"
SPRITE_FILE = BASE_DIR / "khonshu_locked_main.png"
SOUND_FILE = BASE_DIR / "khonshu_veil.wav"

ERROR_LOG = private_profile_dir() / "khonshu_error.log"

def log_paths():
    # OneDrive or protected folders must not prevent the app from starting.
    yield ERROR_LOG
    local = os.environ.get("LOCALAPPDATA")
    if local:
        yield Path(local) / "VirtualKhonshu" / "khonshu_error.log"
    yield Path(tempfile.gettempdir()) / "VirtualKhonshu" / "khonshu_error.log"


def open_error_log():
    for path in log_paths():
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            return path.open("a", encoding="utf-8"), path
        except OSError:
            continue
    return None, None


def append_error_log(where, details):
    log, path = open_error_log()
    if log is not None:
        try:
            with log:
                log.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] {where}\n{details}\n")
            return path
        except OSError:
            pass
    return None


MIN_NOTIFICATION_INTERVAL = 900      # 15 min
MAX_NOTIFICATION_INTERVAL = 1800     # 30 min
CALM_INTERVAL = 300                  # 5 min: Khonshu slowly calms down

BG = (8, 10, 21)
WHITE = (235, 235, 235)
MUTED = (150, 150, 160)
PANEL = (18, 20, 34)
INPUT_BG = (10, 11, 24)
INPUT_ACTIVE = (32, 29, 47)

DEFAULT_STATE = {
    "app_version": APP_VERSION,
    "devotion": 0,
    "discipline": 0,
    "annoyance": 0,
    "prayers": 0,
    "judgments": 0,
    "notifications": 0,
    "coffee_breaks": 0,
    "choices": 0,
    "chats": 0,
    "chat_history": [],
    "chat_archive": [],
    "reminders": [],
    "tasks": [],
    "treasury": {},
    "general_notification_minutes": -1,  # -1: legacy random 15–30 min; 0: off
    "oracle_claim": {},
    "startup_volume": 35,
    "blip_volume": 55,
    "bubble_sound_enabled": True,
    "bubble_volume": 40,
    "oracle_language": "en",
    "pet_scale": 100,
    "pet_opacity": 100,
    "pet_motion": "float",
    "pet_facing": "auto",
    "pet_topmost": True,
    "pet_afk": True,
    "pet_afk_minutes": 2,
    "pet_afk_comments": True,
    "pet_divine_temper": DEFAULT_TEMPER,
    "main_motion": True,
    "tutorial_seen": False,
    "ritual_effects": True,
    "ritual_sound_enabled": True,
    "ritual_volume": 40,
    "papyrus_tasks": True,
    "burn_animation": True,
    "background_brightness": 68,
    "english_style": "plain",
    "chat_summary": [],
    "memory_notes": [],
    "pending_offer": "",
    "mood_event": "",
    "mood_ttl": 0,
    "coffee_minutes": DEFAULT_COFFEE_MINUTES,  # 0 = disabled
    "coffee_last_minutes": DEFAULT_COFFEE_MINUTES,
    "blessings": 0,
    "pet_position": None,
    "start_in_pet_mode": False,
    "startup_sound_enabled": True,
    "text_blips_enabled": True,
    "focus_config": {},
    "text_speed": 55,
    "instant_text": False,
    "offer_energy": 0,
    "offer_energy_at": None
}


# --------------------------------------------------
# KHONSHU LINES
# --------------------------------------------------
JUDGMENTS = [
    "JUDGMENT: DISAPPOINTING BUT ALIVE",
    "JUDGMENT: CHAOTIC, SALVAGEABLE",
    "JUDGMENT: NOT HOPELESS. BARELY.",
    "JUDGMENT: DEVOTION EXISTS. DISCIPLINE DOES NOT.",
    "JUDGMENT: LOUD MORTAL. LOW FOCUS.",
    "JUDGMENT: UNSTABLE. CONTINUE.",
    "JUDGMENT: YOU ARE TRYING. INEFFICIENTLY.",
    "JUDGMENT: YOUR WILL IS PRESENT. YOUR METHOD IS NOT.",
    "JUDGMENT: A MESS, BUT MOVING.",
    "JUDGMENT: THE MOON HAS SEEN WORSE.",
    "JUDGMENT: YOU DELAY. I NOTICE.",
    "JUDGMENT: YOU SURVIVED. DO NOT CELEBRATE YET.",
    "JUDGMENT: PROMISING. UNFORTUNATELY.",
    "JUDGMENT: FOCUS IS WEAK. STUBBORNNESS IS ACCEPTABLE."
]

DAILY_JUDGMENTS = [
    "DAILY JUDGMENT:\nCHAOTIC\nBUT FUNCTIONAL",
    "DAILY JUDGMENT:\nDISAPPOINTING\nBUT MOBILE",
    "DAILY JUDGMENT:\nUNSTABLE\nCONTINUE",
    "DAILY JUDGMENT:\nPROMISING\nUNFORTUNATELY",
    "DAILY JUDGMENT:\nALIVE\nUSE IT",
    "DAILY JUDGMENT:\nFOCUS LOW\nSTUBBORNNESS HIGH",
    "DAILY JUDGMENT:\nTHE MOON WATCHES\nTRY HARDER"
]

BLESSING_LINES = [
    "BLESSING:\nTHE MOON RELEASES YOU\n\nGo. Return with purpose.",
    "BLESSING:\nWALK UNDER MOONLIGHT\n\nDo not waste the night.",
    "BLESSING:\nPROTECTION GRANTED\n\nBriefly. Do not become arrogant.",
    "BLESSING:\nTHE NIGHT COVERS YOU\n\nLeave. Return stronger.",
    "BLESSING:\nYOU ARE DISMISSED\n\nAlive. Questionable. Blessed."
]

TALK_LINES = [
    "The moon found you.",
    "Do not flee the night.",
    "I watch. Continue.",
    "Rise. Again.",
    "Finish it. Then breathe.",
    "Weakness is noise.",
    "Purpose before doubt.",
    "You delay. I notice.",
    "The night remembers.",
    "Stand. Do not fold.",
    "Mortal fear. Predictable.",
    "Enough. Move.",
    "Your chaos has a schedule. Unfortunately.",
    "I have seen temples collapse with more grace."
]

WRATHFUL_TALK_LINES = [
    "Enough delay. Move.",
    "You have tested my patience.",
    "The moon does not negotiate with avoidance.",
    "Less noise. More action.",
    "Your excuses have become boring."
]

FOCUS_LINES = [
    "Finish the task. Then breathe.",
    "Purpose before doubt.",
    "One step. Then another.",
    "Open the work. Do not negotiate with it.",
    "Move. The moon is watching.",
    "Your excuses are repetitive.",
    "Begin badly if you must. Begin.",
    "A task avoided becomes a god. Defeat it.",
    "Do not wait for motivation. Summon motion."
]

PRAY_LINES = [
    "Your devotion is noted.",
    "Prayer without action is noise.",
    "The moon listens.",
    "Kneel if you must. Then rise.",
    "Do not beg. Act.",
    "Your prayer was received. Your excuses were not.",
    "Devotion is easy. Discipline is rare."
]

PROTECTIVE_LINES = [
    "Stand behind me.",
    "The night shields you.",
    "I am watching. Continue.",
    "The dark is not your enemy.",
    "Breathe. Then move.",
    "You are not alone. Unfortunately for you, neither am I."
]

SON_LINES = [
    "You are my son. Rise.",
    "You are my son. Do not embarrass the moon.",
    "You are my son. I will not watch you rot.",
    "You are my son. The night has not abandoned you.",
    "You are my son. Act like you were chosen.",
    "You are my son. Do not mistake mercy for approval.",
    "You are my son. I expect better. Naturally."
]

COFFEE_LINES = [
    "Coffee break. Ten minutes. Do not vanish.",
    "Hydrate too. Coffee alone is not worship.",
    "Coffee break granted. Return with purpose.",
    "The moon permits caffeine. Briefly.",
    "Stand up. Coffee. Stretch. Then continue.",
    "Caffeine ritual detected. Proceed carefully."
]

REDBULL_LINES = [
    "Red Bull? Reckless little wings.",
    "Energy drink ritual detected. Dangerous. Effective.",
    "Red Bull is not discipline. It is borrowed panic.",
    "The moon questions this beverage.",
    "Caffeine with wings. Mortal arrogance.",
    "Drink water after that. This is not a suggestion.",
    "You seek wings while crawling. Fascinating.",
    "A can of panic with branding. Proceed carefully.",
    "Red Bull will not save you. It may accelerate the disaster.",
    "Tiny metal chalice of chaos detected.",
    "Borrowed energy always sends an invoice.",
    "The wings are temporary. The consequences remain.",
    "You call this fuel. I call it a warning.",
    "This is not devotion. This is carbonated desperation.",
    "The moon permits this mistake. Once.",
    "Your heart has filed a complaint.",
    "Do not mistake trembling for productivity.",
    "Red Bull before work? Bold. Suspicious. Very mortal.",
    "The night watches your beverage choices with concern.",
    "Energy borrowed from tomorrow is still debt.",
    "Drink it if you must. Then obey the task.",
    "Ah. Liquid urgency.",
    "The can promises wings. I promise judgment.",
    "You have chosen speed over wisdom. Typical.",
    "Caffeine ritual upgraded to minor chaos.",
    "Your discipline remains low. Your pulse, however, rises.",
    "This beverage has the aura of poor decisions.",
    "Very well. Summon the wings. Then move.",
    "The moon does not endorse this. I merely observe.",
    "Red Bull? You bargain with your nervous system.",
    "Hydrate after this, mortal. I am not asking.",
    "This is not a strategy. It is a chemical argument.",
    "Your body requested water. You offered thunder.",
    "I have seen cult rituals with better nutrition.",
    "Proceed. But do not blame the moon.",
    "The wings are false. The deadline is real."
]

CHAT_FALLBACKS = [
    "I hear you. Unclear. Proceed anyway.",
    "Your words circle the altar. Choose an action.",
    "Explain less. Move more.",
    "The moon has received your confusion.",
    "A mortal sentence. A divine disappointment.",
    "Continue. I will judge the next step."
]




# --------------------------------------------------
# STATE
# --------------------------------------------------
# From 2.25 onward progress, saved facts, chat archive and user preferences
# migrate between versions. Only ephemeral AI session state resets on launch.
PREFERENCE_KEYS = (
    "coffee_minutes", "coffee_last_minutes", "pet_position",
    "startup_sound_enabled", "text_blips_enabled", "pet_scale",
    "pet_opacity", "pet_motion", "english_style", "oracle_language",
    "startup_volume", "blip_volume", "bubble_sound_enabled", "bubble_volume", "general_notification_minutes",
    "pet_facing", "pet_topmost", "pet_afk", "pet_afk_minutes", "pet_afk_comments", "pet_divine_temper", "main_motion", "papyrus_tasks", "burn_animation", "background_brightness",
    "ritual_sound_enabled", "ritual_volume", "ritual_effects",
    "focus_config", "text_speed", "instant_text",
)


def load_state():
    try:
        if any(flag in sys.argv for flag in ("--smoke-test", "--startup-check")):
            data, origin = {}, "new profile"
        else:
            data, origin = read_private_state(BASE_DIR, SAVE_FILE)
        print(f"Khonshu settings source: {origin}")
        new_state = DEFAULT_STATE.copy()
        if isinstance(data, dict):
            # A real save from a previous version should never lose progress.
            # The bundled seed is a fallback configuration, not a live save.
            if origin == "current" or origin.startswith("migrated from"):
                new_state.update({key: value for key, value in data.items() if key in DEFAULT_STATE})
                if not new_state.get("chat_archive"):
                    new_state["chat_archive"] = clean_archive(data.get("chat_history", []))
            else:
                new_state["treasury"] = fresh_treasury()
                for key in PREFERENCE_KEYS:
                    if key in data:
                        new_state[key] = data[key]
        new_state["tutorial_seen"] = not tutorial_pending(data, origin)
        new_state["ritual_effects"] = new_state.get("ritual_effects") is not False
        new_state["ritual_sound_enabled"] = new_state.get("ritual_sound_enabled") is not False
        new_state["ritual_volume"] = clamp_setting(new_state.get("ritual_volume"), 0, 100, 40)
        new_state["focus_config"] = normalize_config(new_state.get("focus_config"))
        new_state["text_speed"] = clamp_setting(new_state.get("text_speed"),10,150,55)
        new_state["instant_text"] = new_state.get("instant_text") is True
        new_state["offer_energy"] = clamp_setting(new_state.get("offer_energy"),0,100,0)
        refresh_energy(new_state)
        new_state["app_version"] = APP_VERSION
        new_state["chat_history"] = clean_history(new_state.get("chat_history", []))
        new_state["chat_summary"] = clean_recap(new_state.get("chat_summary", []))
        new_state["memory_notes"] = clean_notes(new_state.get("memory_notes", []))
        new_state["chat_archive"] = clean_archive(new_state.get("chat_archive", []))
        new_state["reminders"] = clean_reminders(new_state.get("reminders", []))
        new_state["tasks"] = clean_tasks(new_state.get("tasks", []))
        new_state["treasury"] = clean_treasury(new_state.get("treasury"))
        new_state["oracle_claim"] = clean_oracle_claim(new_state.get("oracle_claim"))
        new_state["startup_volume"] = clamp_setting(new_state.get("startup_volume"), 0, 100, 35)
        new_state["blip_volume"] = clamp_setting(new_state.get("blip_volume"), 0, 100, 55)
        new_state["bubble_volume"] = clamp_setting(new_state.get("bubble_volume"), 0, 100, 40)
        new_state["bubble_sound_enabled"] = new_state.get("bubble_sound_enabled") is not False
        new_state["general_notification_minutes"] = clamp_setting(new_state.get("general_notification_minutes"), -1, 43200, -1)
        new_state["background_brightness"] = clamp_setting(new_state.get("background_brightness"),25,100,68)
        new_state["pet_scale"] = clamp_setting(new_state.get("pet_scale"), 35, 100, 100)
        new_state["pet_opacity"] = clamp_setting(new_state.get("pet_opacity"), 10, 100, 100)
        new_state["pet_motion"] = new_state.get("pet_motion") if new_state.get("pet_motion") in ("float", "still", "dynamic") else "float"
        new_state["pet_facing"] = new_state.get("pet_facing") if new_state.get("pet_facing") in ("auto", "left", "right") else "auto"
        if new_state.get("pet_afk_minutes") not in (1,2,5,10): new_state["pet_afk_minutes"] = 2
        for flag in ("pet_afk", "pet_afk_comments", "pet_topmost", "main_motion", "papyrus_tasks", "burn_animation"):
            new_state[flag] = new_state.get(flag) is not False
        new_state["pet_divine_temper"] = normalize_temper(new_state.get("pet_divine_temper"))
        new_state["english_style"] = new_state.get("english_style") if new_state.get("english_style") in ("plain", "mythic") else "plain"
        new_state["oracle_language"] = new_state.get("oracle_language") if new_state.get("oracle_language") in ("en", "tr") else "en"
        new_state["startup_sound_enabled"] = new_state.get("startup_sound_enabled") is not False
        new_state["text_blips_enabled"] = new_state.get("text_blips_enabled") is not False
        new_state["coffee_minutes"] = normalize_coffee_minutes(new_state.get("coffee_minutes"))
        new_state["coffee_last_minutes"] = normalize_coffee_minutes(new_state.get("coffee_last_minutes")) or 30
        pos = new_state.get("pet_position")
        if not (isinstance(pos, list) and len(pos) == 2 and all(isinstance(n, int) for n in pos)):
            new_state["pet_position"] = None
        return begin_new_session(new_state)
    except Exception as exc:
        print("State load failed:", exc)
        return begin_new_session(DEFAULT_STATE.copy())


def save_state():
    """Do not crash the UI if OneDrive temporarily locks the JSON save.

    Our user has the app on an OneDrive-backed Desktop. os.replace() can
    intermittently fail on Windows when the sync client scans a file. Preserve
    the in-memory state and retry next time rather than closing the app.
    """
    if any(flag in sys.argv for flag in ("--smoke-test", "--startup-check")):
        return True
    try:
        SAVE_FILE.parent.mkdir(parents=True, exist_ok=True)
        refresh_energy(state)
        # Replace atomically; leave the old complete JSON intact on failure.
        temporary_save = SAVE_FILE.with_suffix(".json.tmp")
        for attempt in range(4):
            try:
                with temporary_save.open("w", encoding="utf-8") as f:
                    json.dump(state, f, indent=2, ensure_ascii=False)
                os.replace(temporary_save, SAVE_FILE)
                return True
            except OSError as exc:
                if attempt == 3:
                    append_error_log("JSON save failed (will retry on next event)", repr(exc))
                    print("Khonshu save deferred:", exc)
                    return False
                time.sleep(0.07 * (attempt + 1))
    except (OSError, TypeError, ValueError) as exc:
        append_error_log("JSON save failed", repr(exc))
        print("Khonshu save deferred:", exc)
    return False


state = load_state()
running = True
state_lock = threading.Lock()


# --------------------------------------------------
# NOTIFICATIONS
# --------------------------------------------------
def choose_notification_message():
    roll = random.randint(1, 100)

    if roll <= 5:
        return random.choice(SON_LINES)

    if roll <= 50:
        with state_lock:
            state["judgments"] += 1
            save_state()
        return random.choice(JUDGMENTS)

    if roll <= 75:
        return random.choice(FOCUS_LINES)

    if roll <= 90:
        return random.choice(PROTECTIVE_LINES)

    return random.choice(PRAY_LINES)


def notification_loop():
    global running

    previous = None
    deadline = None
    while running:
        with state_lock:
            minutes = state.get("general_notification_minutes", -1)
        now = time.monotonic()
        if minutes != previous:
            previous = minutes
            seconds = random.randint(MIN_NOTIFICATION_INTERVAL, MAX_NOTIFICATION_INTERVAL) if minutes == -1 else minutes * 60
            deadline = now + seconds if minutes != 0 else None
        if deadline is not None and now >= deadline:
            message = choose_notification_message()
            with state_lock:
                if state.get("general_notification_minutes", -1) == minutes:
                    state["notifications"] += 1
                    save_state()
                    if not focus_quiet_runtime:
                        notification_event_queue.put(("KHONSHU", message))
            seconds = random.randint(MIN_NOTIFICATION_INTERVAL, MAX_NOTIFICATION_INTERVAL) if minutes == -1 else minutes * 60
            deadline = time.monotonic() + seconds
        time.sleep(1)


focus_quiet_runtime = False
coffee_settings_changed = threading.Event()
# All notification sources share ONE main-thread delivery queue.
notification_event_queue = queue.Queue()


def coffee_loop():
    """Adjustable clock, wake immediately whenever settings change."""
    deadline = None
    previous_minutes = None
    while running:
        with state_lock:
            minutes = state["coffee_minutes"]
        if minutes != previous_minutes:
            deadline = time.monotonic() + minutes * 60 if minutes else None
            previous_minutes = minutes
        if not minutes:
            coffee_settings_changed.wait(timeout=1.0)
            coffee_settings_changed.clear()
            continue
        timeout = max(0, min(2.0, deadline - time.monotonic()))
        if coffee_settings_changed.wait(timeout=timeout):
            coffee_settings_changed.clear()
            deadline = None
            previous_minutes = None
            continue
        if running and time.monotonic() >= deadline:
            with state_lock:
                # A setting may have changed while our wait was ending.
                if state["coffee_minutes"] != minutes:
                    continue
                state["coffee_breaks"] += 1
                state["notifications"] += 1
                save_state()
            if not focus_quiet_runtime:
                notification_event_queue.put(("KHONSHU - COFFEE BREAK", event_line("coffee", state.get("pet_divine_temper"))))
            deadline = time.monotonic() + minutes * 60


def reminder_loop():
    """Deliver local reminders through the EXISTING Moon Shade/in-app queue.

    No background daemon outside the app. Wall-clock scheduling allows next
    launch to deliver a missed one-time reminder once, without a notification
    storm for recurring reminders after sleep.
    """
    while running:
        if not running:
            return
        with state_lock:
            before = clean_reminders(state.get("reminders", []))
            after, fired = due_reminders(before)
            old_tasks = state.get("tasks", [])
            new_tasks, task_fired = due_task_reminders(old_tasks)
            if after != before or new_tasks != old_tasks or fired or task_fired:
                state["reminders"] = after
                state["tasks"] = new_tasks
                state["notifications"] += len(fired) + len(task_fired)
                save_state()
            # Enqueue under the same lock as checklist edits.
            for reminder in fired:
                notification_event_queue.put(("KHONSHU - MOON DUTIES", reminder["title"]))
            for task in task_fired:
                notification_event_queue.put(("KHONSHU - TASK REMINDER", "Pending: " + task["title"], task["id"]))
        time.sleep(1)


def calm_loop():
    global running

    while running:
        for _ in range(CALM_INTERVAL):
            if not running:
                return
            time.sleep(1)

        with state_lock:
            if state["annoyance"] > 0:
                state["annoyance"] -= 1
                save_state()


# --------------------------------------------------
# PERSONALITY / AI BRAIN
# --------------------------------------------------
living_actor = LivingActor()

def get_mood():
    return living_actor.mood


def get_mood_color():
    mood = get_mood()

    return LIVING_COLORS.get(mood, LIVING_COLORS["WATCHING"])


def get_status_text():
    devotion = state["devotion"]
    discipline = state["discipline"]
    annoyance = state["annoyance"]
    mood = get_mood()

    if devotion <= 1:
        devotion_line = "QUESTIONABLE"
    elif devotion <= 3:
        devotion_line = "NOTED"
    elif devotion <= 6:
        devotion_line = "ACCEPTABLE. BARELY."
    else:
        devotion_line = "NOISY. FOCUS."

    if discipline <= 1:
        discipline_line = "WEAK"
    elif discipline <= 3:
        discipline_line = "PRESENT"
    elif discipline <= 6:
        discipline_line = "USEFUL"
    else:
        discipline_line = "UNUSUAL. CONTINUE."

    return (
        f"DEVOTION: {devotion} / {devotion_line}\n"
        f"DISCIPLINE: {discipline} / {discipline_line}\n"
        f"RITUAL ENERGY: {state.get('offer_energy',0)}/100\n"
        f"MOOD: {mood}"
    )


def rare_son_or(line_pool):
    if random.randint(1, 100) <= 5:
        return random.choice(SON_LINES)
    return random.choice(line_pool)


def apply_effect(effect):
    with state_lock:
        if effect == "devotion":
            state["devotion"] += 1
        elif effect == "discipline":
            state["discipline"] += 1
        elif effect == "annoyance":
            state["annoyance"] += 1
        elif effect == "chat":
            state["chats"] += 1

        save_state()



# --------------------------------------------------
# PYGAME HELPERS
# --------------------------------------------------
def safe_render(font, text, antialias_or_color, color=None):
    """A broken model glyph must not take down the whole desktop app."""
    color = antialias_or_color if color is None else color
    try:
        return font.render(str(text), True, color)
    except (UnicodeError, ValueError, OverflowError, pygame.error) as exc:
        append_error_log("Font render failure", repr(exc))
        backup = str(text).encode("ascii", errors="replace").decode("ascii")[:900]
        return font.render(backup, True, color)

def safe_font_width(font, text):
    try:
        return font.size(text)[0]
    except (UnicodeError, ValueError, OverflowError, pygame.error):
        return font.size(str(text).encode("ascii", "replace").decode("ascii"))[0]


def wrap_text(text, font, max_width):
    # All text from Ollama is untrusted for display: sanitize BEFORE font.size.
    safe = display_text(text)
    lines = []
    for paragraph in safe.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for word in paragraph.split(" "):
            # Split even unbroken very long model output (e.g., code blocks).
            chunks = []
            piece = ""
            for char in word:
                candidate = piece + char
                try:
                    fits = safe_font_width(font, candidate) <= max_width
                except (UnicodeError, ValueError, OverflowError, pygame.error):
                    char = "?"
                    candidate = piece + char
                    fits = safe_font_width(font, candidate) <= max_width
                if piece and not fits:
                    chunks.append(piece)
                    piece = char
                else:
                    piece = candidate
            if piece:
                chunks.append(piece)
            if not chunks:
                chunks = [""]
            for chunk in chunks:
                test = chunk if not current else current + " " + chunk
                if safe_font_width(font, test) <= max_width:
                    current = test
                else:
                    if current:
                        lines.append(current)
                    current = chunk
        if current:
            lines.append(current)
    return lines


def remove_background_by_corners(surface, tolerance=28):
    surface = surface.convert_alpha()
    w, h = surface.get_size()

    bg_colors = []
    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        r, g, b, a = surface.get_at((sx, sy))
        bg_colors.append((r, g, b))

    for y in range(h):
        for x in range(w):
            r, g, b, a = surface.get_at((x, y))

            if r <= 35 and g <= 35 and b <= 35:
                continue

            for br, bg, bb in bg_colors:
                if abs(r - br) <= tolerance and abs(g - bg) <= tolerance and abs(b - bb) <= tolerance:
                    surface.set_at((x, y), (0, 0, 0, 0))
                    break

    return surface


def crop_to_content(surface, alpha_threshold=10):
    w, h = surface.get_size()

    min_x, min_y = w, h
    max_x, max_y = 0, 0
    found = False

    for y in range(h):
        for x in range(w):
            _, _, _, a = surface.get_at((x, y))
            if a > alpha_threshold:
                found = True
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)

    if not found:
        return surface

    rect = pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
    return surface.subsurface(rect).copy()


def add_padding(surface, pad_x=24, pad_y=24):
    w, h = surface.get_size()
    padded = pygame.Surface((w + pad_x * 2, h + pad_y * 2), pygame.SRCALPHA)
    padded.blit(surface, (pad_x, pad_y))
    return padded


def fit_surface_to_box(surface, max_w, max_h):
    w, h = surface.get_size()

    if w == 0 or h == 0:
        return surface

    scale = min(max_w / w, max_h / h)

    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))

    return pygame.transform.scale(surface, (new_w, new_h))


def load_sprite():
    if not SPRITE_FILE.exists():
        print(f"Sprite not found: {SPRITE_FILE}")
        return None
    try:
        image = pygame.image.load(str(SPRITE_FILE)).convert_alpha()
        return fit_surface_to_box(image, 206, 315)
    except Exception as exc:
        print("Sprite load error:", exc)
        return None


def draw_background_moon(surface, panel_rect):
    moon_x = panel_rect.x + 158
    moon_y = panel_rect.y + 58

    mood_color = get_mood_color()

    pygame.draw.circle(surface, mood_color, (moon_x, moon_y), 34)
    pygame.draw.circle(surface, PANEL, (moon_x + 14, moon_y - 2), 33)


def draw_ui_panel(surface, rect):
    pygame.draw.rect(surface, PANEL, rect, border_radius=14)
    pygame.draw.rect(surface, MUTED, rect, width=1, border_radius=14)


# --------------------------------------------------
# MAIN APP / DESKTOP PET
# --------------------------------------------------
def main(startup_check=False, local_ai=None):
    global focus_quiet_runtime
    global running
    set_app_identity()  # Before creating a Windows window.
    pygame.init()
    # SDL mixer initialization is optional; display and fonts are required.
    if not pygame.font.get_init():
        pygame.font.init()
    try:
        pygame.display.set_icon(pygame.image.load(str(BASE_DIR / "khonshu_icon.png")))
    except (pygame.error, OSError):
        pass
    pygame.display.set_caption("Virtual Khonshu 2.28.30 - Thebes Protocol")
    try:
        desktop_size = pygame.display.get_desktop_sizes()[0]
        windowed_size = initial_size(desktop_size)
    except (AttributeError, IndexError, TypeError, ValueError, pygame.error):
        desktop_size = (WIDTH, HEIGHT)
        windowed_size = (WIDTH, HEIGHT)
    display = pygame.display.set_mode(windowed_size, getattr(pygame, "RESIZABLE", 0))
    screen = pygame.Surface((WIDTH, HEIGHT))
    configure_display(pygame, display)
    fullscreen = False
    fullscreen_change_ms = -10000
    clock = pygame.time.Clock()
    startup_frames = 0
    # Draw text at its actual display size, with anti-aliasing in safe_render.
    # Keep the retro monospace dialogue, not the low-resolution raster.
    font = readable_font(pygame, 'consolas', 18)
    small_font = readable_font(pygame, 'segoeui', 15)
    tiny_font = readable_font(pygame, 'segoeui', 13)
    title_font = readable_font(pygame, 'consolas', 27, True)
    button_font = readable_font(pygame, 'segoeui', 15, True)
    sprite = load_sprite()
    def load_gothic_texture(name, dims):
        try:
            asset = pygame.image.load(str(BASE_DIR / name)).convert_alpha()
            if asset.get_size() != dims:
                return pygame.transform.scale(asset, dims)
            return asset
        except (pygame.error, OSError) as exc:
            print('Gothic artwork unavailable:', name, exc)
            return None
    # The approved, empty temple artwork is fixed; Khonshu remains a separate layer.
    shrine_background = load_gothic_texture('THEBES_TEMPLE_LOCKED.png', (864, 576))
    floating_character = load_gothic_texture('khonshu_locked_main.png', (312, 360))
    # Reversible render-only lighting: keep locked artwork and character pixels intact.
    if shrine_background:
        shade = pygame.Surface(shrine_background.get_size(), pygame.SRCALPHA)
        shade.fill((9, 11, 24, 68))
        shrine_background.blit(shade, (0, 0))
    last_cosmetics = None
    reply_background = load_gothic_texture('gothic_reply_214.png', (506, 364))
    # All seven action icons are transparent crops from the approved 2.13 board.
    action_icons = {}
    for action_name in ('talk', 'bless', 'pray', 'status', 'focus', 'pet', 'quit'):
        try:
            icon_img = pygame.image.load(str(BASE_DIR / f'icon_{action_name}.png')).convert_alpha()
            scale = min(1.0, 38.0 / max(icon_img.get_width(), 1), 24.0 / max(icon_img.get_height(), 1))
            size = (max(1, int(icon_img.get_width() * scale)), max(1, int(icon_img.get_height() * scale)))
            action_icons[action_name] = pygame.transform.scale(icon_img, size)
        except (pygame.error, OSError):
            pass
    # Restrained Thebes header; approved temple and Khonshu layers are untouched.
    header_art = load_gothic_texture('thebes_header_moonlit_approved.png', (1000, 68))
    from khonshu_wallet import draw_wallet_pygame, draw_shard_amount
    wallet_label_font = readable_font(pygame, "segoeui", 13, True)
    wallet_value_font = readable_font(pygame, "segoeui", 18)
    decree_font = pygame.font.SysFont('georgia', 23, bold=False)
    try:
        icon = pygame.image.load(str(BASE_DIR / 'khonshu_icon.png')).convert_alpha()
        pygame.display.set_icon(icon)
        if os.name == "nt":
            set_native_icon(pygame.display.get_wm_info()["window"], BASE_DIR / "khonshu_app.ico")
    except Exception as exc:
        append_error_log("Optional Windows icon", repr(exc))
    brain = KhonshuBrain(model=os.environ.get("KHONSHU_MODEL", DEFAULT_MODEL))
    brain.english_style = state.get("english_style", "plain")
    if local_ai is not None: brain.local_endpoint = local_ai.endpoint
    startup_effect = None
    blip_sounds = []
    bubble_sound = None
    ritual_sounds = {}
    try:
        # Audio must never stop the application from loading.
        if startup_check or "--safe-start" in sys.argv:
            raise pygame.error("Optional audio disabled for startup check / safe mode")
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=1)
        if SOUND_FILE.exists():
            startup_effect = pygame.mixer.Sound(str(SOUND_FILE))
            startup_effect.set_volume(state["startup_volume"] / 100)
            if state.get("startup_sound_enabled", True):
                startup_effect.play()
        bubble_file = BASE_DIR / "khonshu_bubble_chime.wav"
        if bubble_file.exists():
            bubble_sound = pygame.mixer.Sound(str(bubble_file))
        for kind in ("oracle", "blessing"):
            try:
                ritual_sounds[kind] = pygame.mixer.Sound(str(BASE_DIR / f"khonshu_{kind}_ritual.wav"))
            except (pygame.error, OSError) as exc:
                append_error_log("ritual sound", str(exc))
        for i in (1, 2, 3):
            blip_file = BASE_DIR / f"khonshu_blip_{i}.wav"
            if blip_file.exists():
                sound = pygame.mixer.Sound(str(blip_file))
                sound.set_volume(state["blip_volume"] / 100)
                blip_sounds.append(sound)
    except (pygame.error, OSError) as exc:
        print("Audio unavailable:", exc)
    last_engine = "AUTO"
    last_context = "FRESH"
    tutorial_step = 0 if not state.get("tutorial_seen", False) else None
    ritual_effect = None
    strike_since = None
    strike_surfaces = {}
    focus_session = LunarFocus(state.get("focus_config"))
    focus_panel = FocusPanel(pygame, focus_session, state, save_state, state_lock)
    tutorial_writer=Typewriter(punctuation=True)
    tutorial_writer_key=None
    last_pet_focus = None

    # Retro dialogue reveal: persistent message, never auto-dismissed.
    current_message = "The moon wakes.\nTalk to Khonshu, or ask for a blessing before you go out."
    typewriter = Typewriter(chars_per_second=text_rate(get_mood(), state.get("text_speed",55)), punctuation=True)
    typewriter.reset(current_message, instant=state.get("instant_text",False))
    last_blip_ms = 0
    message_scroll = 0
    manual_scroll = False
    ui_mode = "idle"
    active_choice = None
    editor = TextEditor(limit=MAX_INPUT_CHARS)
    chat_busy = False
    chat_request_id = 0
    pending_clear = False
    result_queue = queue.Queue()
    shutting_down = False
    app_hidden = False
    restore_armed = False
    pet_error = ""

    # The main interpreter has redirected stdout/stderr and no console. Use
    # the GUI interpreter for the spawned pet so Windows cannot open a second
    # console. The spawn child still imports the same project modules.
    if os.name == "nt" and not getattr(sys, "frozen", False) and os.environ.get("KHONSHU_SILENT_LAUNCH") == "1":
        gui_python = Path(sys.executable).with_name("pythonw.exe")
        if gui_python.is_file():
            mp.set_executable(str(gui_python))
    ctx = mp.get_context("spawn")
    main_visible_event = ctx.Event()
    main_visible_event.set()  # Startup: main window, NEVER the pet, owns the screen.
    pet_events = ctx.Queue()
    pet_commands = ctx.Queue()
    pet_process = ctx.Process(
        target=run_pet,
        args=(pet_events, pet_commands, str(BASE_DIR / "khonshu_locked_pet.png"),
              state.get("pet_position"), main_visible_event,
              {"pet_scale": state.get("pet_scale", 100), "pet_opacity": state.get("pet_opacity", 100), "pet_motion": state.get("pet_motion", "float"), "pet_facing": state.get("pet_facing", "auto"), "pet_topmost": state.get("pet_topmost", True), "treasury": state.get("treasury", {}), "pet_afk": state.get("pet_afk", True), "pet_afk_minutes": state.get("pet_afk_minutes", 2), "pet_afk_comments": state.get("pet_afk_comments", True), "pet_divine_temper": state.get("pet_divine_temper", DEFAULT_TEMPER)}),
        name="KhonshuDesktopPet", daemon=True,
    )
    try:
        if not startup_check and "--safe-start" not in sys.argv:
            pet_process.start()
    except Exception as exc:
        pet_error = str(exc)
        print("Desktop pet start failed:", exc)

    def strike():
        nonlocal strike_since, ritual_effect
        if living_actor.strike_allowed():
            strike_since = time.monotonic()
            ritual_effect = None
            for sound in ritual_sounds.values():sound.stop()

    def play_ritual_sound(kind):
        if state.get("ritual_sound_enabled", True) and state.get("ritual_volume", 40):
            try:
                for sound in ritual_sounds.values(): sound.stop()
                sound = ritual_sounds.get(kind)
                if sound is not None:
                    sound.set_volume(state.get("ritual_volume", 40)/100)
                    sound.play()
            except pygame.error:
                pass

    def start_ritual(kind):
        nonlocal ritual_effect
        now = pygame.time.get_ticks()
        # Repeated clicks during a playing ritual must not restart its audio or frames.
        if active_ritual(ritual_effect, now) and ritual_effect[0] == kind:
            return
        ritual_effect = (kind, now)
        play_ritual_sound(kind)

    def play_bubble_sound():
        if bubble_sound is not None and state.get("bubble_sound_enabled", True):
            try:
                bubble_sound.set_volume(state.get("bubble_volume", 40) / 100)
                bubble_sound.play()
            except pygame.error:
                pass

    def update_audio(preview=None):
        try:
            for sound in ritual_sounds.values():
                sound.set_volume(state.get("ritual_volume",40)/100)
                if not state.get("ritual_sound_enabled",True): sound.stop()
            if preview in ("oracle", "blessing"):
                play_ritual_sound(preview)
            if bubble_sound is not None:
                bubble_sound.set_volume(state.get("bubble_volume", 40) / 100)
                if not state.get("bubble_sound_enabled", True):
                    bubble_sound.stop()
                elif preview == "bubble":
                    play_bubble_sound()
            if startup_effect is not None:
                startup_effect.set_volume(state["startup_volume"] / 100)
                if not state["startup_sound_enabled"]:
                    startup_effect.stop()
                elif preview == "startup" and state["startup_volume"]:
                    startup_effect.stop()
                    startup_effect.play()
            for sound in blip_sounds:
                sound.set_volume(state["blip_volume"] / 100)
                if not state["text_blips_enabled"]:
                    sound.stop()
            if preview == "blip" and blip_sounds and state["text_blips_enabled"] and state["blip_volume"]:
                blip_sounds[0].play()
        except pygame.error:
            pass

    feed = NotificationFeed()
    inline = InlinePanels(pygame, state, state_lock, save_state, pet_commands, brain,
                          update_audio, coffee_settings_changed, feed, lambda name: action(name))
    from khonshu_inline_duties import InlineDuties
    from khonshu_animation import frames as burn_frames, index_at as burn_index, duration as burn_duration, ritual_layout, active_ritual
    duties = InlineDuties(pygame, state, state_lock, save_state,
        lambda title,text: notification_event_queue.put((title,text)),
        lambda: action('scheduled'), lambda: action('notification_settings'), pet_commands)
    def focus_duty(ident):
        action("focus");focus_panel.link(ident)
    duties.focus_callback = focus_duty
    notice_rect = pygame.Rect(202, 106, 620, 51)
    burn_surfaces = []
    try:
        from PIL import Image
        for im in burn_frames("burn"):
            im = im.crop((58,10,377,432)).resize((264,349),Image.Resampling.NEAREST)
            burn_surfaces.append(pygame.image.fromstring(im.tobytes(),im.size,"RGBA").convert_alpha())
    except Exception as exc:
        append_error_log("burn frames",str(exc))

    ritual_surfaces = {}
    ritual_offsets = {}
    for kind in ("oracle", "blessing"):
        try:
            size, offset = ritual_layout(kind)
            surfaces = []
            for frame in burn_frames(kind):
                im = frame.resize(size, Image.Resampling.NEAREST)
                surfaces.append(pygame.image.fromstring(im.tobytes(),im.size,"RGBA").convert_alpha())
            ritual_surfaces[kind] = surfaces
            ritual_offsets[kind] = offset
        except Exception as exc:
            append_error_log("ritual frames " + kind, str(exc))

    wardrobe_ritual_surfaces = {}

    def ritual_surface(kind, index, treasury):
        cloak = cloak_key(treasury)
        if cloak is None:
            return burn_surfaces[index] if kind == "burn" else ritual_surfaces[kind][index]
        key = (kind, index, cloak)
        if key not in wardrobe_ritual_surfaces:
            if len(wardrobe_ritual_surfaces) >= 96: wardrobe_ritual_surfaces.clear()
            im = compose_cloak(burn_frames(kind)[index], kind, index, treasury)
            if kind == "burn":
                im = im.crop((58,10,377,432)).resize((264,349), Image.Resampling.NEAREST)
            else:
                im = im.resize(ritual_layout(kind)[0], Image.Resampling.NEAREST)
            wardrobe_ritual_surfaces[key] = pygame.image.fromstring(im.tobytes(), im.size, "RGBA").convert_alpha()
        return wardrobe_ritual_surfaces[key]

    def pet_alive():
        return pet_process.is_alive()

    def show_main(*, activate=False, already_restored=False):
        nonlocal app_hidden, display, restore_armed
        # Hard shared visibility flag, not only a queued command.
        main_visible_event.set()
        request_pet_visibility(pet_commands, main_hidden=False)
        app_hidden = False
        restore_armed = False
        if already_restored:
            return
        pygame.display.set_caption("Virtual Khonshu 2.28.30 - Thebes Protocol")
        if os.name == "nt":
            try:
                hwnd = wintypes.HWND(pygame.display.get_wm_info()["window"])
                user32 = ctypes.windll.user32
                user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
                user32.ShowWindow.restype = wintypes.BOOL
                # Only an explicit click on the pet may request foreground focus.
                user32.ShowWindow(hwnd, 9 if activate else 4)  # SW_RESTORE / SW_SHOWNOACTIVATE
                if activate:
                    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
                    user32.SetForegroundWindow.restype = wintypes.BOOL
                    user32.SetForegroundWindow(hwnd)
                return
            except Exception as exc:
                print("Windows restore failed:", exc)
        display = pygame.display.set_mode(windowed_size, getattr(pygame, "RESIZABLE", 0))
        configure_display(pygame, display)
        pygame.display.set_caption("Virtual Khonshu 2.28.30 - Thebes Protocol")

    def toggle_fullscreen(force=None):
        nonlocal display, fullscreen, fullscreen_change_ms, windowed_size
        target = (not fullscreen) if force is None else bool(force)
        if target == fullscreen or app_hidden:
            return
        fullscreen_change_ms = pygame.time.get_ticks()
        try:
            if target:
                windowed_size = display.get_size()
                sizes = pygame.display.get_desktop_sizes()
                index = getattr(pygame.display, 'get_window_display_index', lambda: 0)()
                if not isinstance(index, int) or not 0 <= index < len(sizes): index = 0
                display = pygame.display.set_mode(sizes[index], pygame.FULLSCREEN, display=index)
            else:
                display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
            fullscreen = target
        except (pygame.error, OSError, TypeError, IndexError) as exc:
            append_error_log('fullscreen', str(exc))
            display = pygame.display.set_mode(windowed_size, getattr(pygame, 'RESIZABLE', 0))
            fullscreen = False
            feed.push('DISPLAY', 'Fullscreen unavailable. Window mode restored.')
        configure_display(pygame, display)
        pygame.display.set_caption(f'Virtual Khonshu {APP_VERSION} - Thebes Protocol')
        if os.name == 'nt':
            try: set_native_icon(pygame.display.get_wm_info()['window'], BASE_DIR / 'khonshu_app.ico')
            except Exception as exc: append_error_log('Optional Windows icon', str(exc))

    def finish_tutorial():
        nonlocal tutorial_step
        tutorial_step = None
        with state_lock:
            state["tutorial_seen"] = True
            save_state()

    def hide_to_pet():
        nonlocal app_hidden, restore_armed
        if app_hidden:
            return
        if not pet_alive():
            set_message("The desktop pet is unavailable. Keep this window open or press Q to quit.\n" + pet_error)
            return
        if fullscreen:
            toggle_fullscreen(False)
        feed.dismiss()
        app_hidden = True
        if os.name == "nt":
            try:
                hwnd = wintypes.HWND(pygame.display.get_wm_info()["window"])
                user32 = ctypes.windll.user32
                user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
                user32.ShowWindow.restype = wintypes.BOOL
                if not main_is_minimized(hwnd):
                    user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE only once; retain taskbar icon
                restore_armed = main_is_minimized(hwnd)
                main_visible_event.clear()
                request_pet_visibility(pet_commands, main_hidden=True)
                return
            except Exception as exc:
                print("Windows hide failed:", exc)
        pygame.display.iconify()
        main_visible_event.clear()
        request_pet_visibility(pet_commands, main_hidden=True)

    def set_message(message: str):
        nonlocal current_message, message_scroll, manual_scroll
        current_message = display_text(message)
        typewriter.chars_per_second = text_rate(get_mood(), state.get("text_speed",55))
        typewriter.reset(current_message, instant=state.get("instant_text",False))
        message_scroll = 0
        manual_scroll = False

    def stop_chat_entry():
        nonlocal ui_mode
        if ui_mode == "chat":
            pygame.key.stop_text_input()
        ui_mode = "idle"

    def cancel_pending_reply():
        nonlocal chat_busy, chat_request_id
        if chat_busy:
            chat_request_id += 1
            chat_busy = False

    def graceful_shutdown():
        nonlocal shutting_down
        global running
        if shutting_down:
            return
        shutting_down = True
        main_visible_event.set()  # Do not leave a stray pet during shutdown.
        running = False
        coffee_settings_changed.set()
        with state_lock:
            save_state()
        if pet_alive():
            try: pet_commands.put_nowait("quit")
            except (OSError, ValueError): pass

    def enter_chat_mode():
        nonlocal ui_mode
        if chat_busy:
            return
        ui_mode = "chat"
        editor.reset()
        pygame.key.start_text_input()
        pygame.key.set_text_input_rect(pygame.Rect(24, 536, 976, 54))

    def paste_into_talk():
        if chat_busy:
            return
        if ui_mode != "chat":
            enter_chat_mode()
        try:
            pasted = normalize_paste(get_clipboard_text())
        except Exception as exc:
            print("Clipboard paste unavailable:", exc)
            pasted = ""
        if pasted:
            editor.insert(pasted)

    def fetch_reply(request_id, user_text, history, stats, notes, offered_choice=None, recap=None, pending_offer=''):
        try:
            result = brain.reply(user_text, history, stats, notes, recap, pending_offer=pending_offer)
        except Exception as exc:
            from khonshu_brain import BrainResponse
            print("AI worker error:\n" + traceback.format_exc())
            append_error_log("AI worker exception", traceback.format_exc())
            result = BrainResponse("The moon lost the thread. Try again, mortal.", "OFFLINE", str(exc))
        result_queue.put((request_id, user_text, result, offered_choice))

    def give_blessing(user_text=None):
        nonlocal active_choice, last_engine, last_context, ritual_effect
        start_ritual("blessing")
        last_engine = "RITUAL"
        last_context = "FRESH"
        cancel_pending_reply()
        stop_chat_entry()
        active_choice = None
        response = blessing_message('en', request_text=user_text or "")
        with state_lock:
            state["blessings"] += 1
            if user_text:
                state["chats"] += 1
            save_state()
        # A standalone ritual is an action, not a chat turn. Keeping it out
        # of chat history prevents it contaminating the next unrelated answer.
        set_message(response)

    def submit_chat():
        nonlocal chat_busy, chat_request_id, ui_mode, last_context, active_choice
        if chat_busy:
            return
        message = editor.text.strip()
        if not message:
            return
        pygame.key.stop_text_input()
        editor.reset()
        ui_mode = "idle"
        active_choice = None  # a new question replaces any pending choice
        last_context = {"independent": "FRESH", "followup": "THREAD",
                        "recall": "RECALL", "new": "NEW"}[context_mode(message)]
        command = parse_reminder_command(message)
        if command.intent in ("create", "clarify", "list"):
            reply = command.message
            if command.intent == "create":
                with state_lock:
                    tasks = clean_reminders(state.get("reminders", []))
                    if len(tasks) >= MAX_REMINDERS:
                        reply = "Reminder list full. Open F4 and delete old tasks first."
                    else:
                        state["reminders"] = tasks + [command.task]
            elif command.intent == "list":
                action("scheduled")
            with state_lock:
                state["chats"] += 1
                state["chat_archive"] = append_archive(state.get("chat_archive", []), message, reply)
                save_state()
            set_message(reply)
            return
        if simple_blessing_request(message):
            give_blessing(message)
            return
        with state_lock:
            history = clean_history(state.get("chat_history", []))
            stats = {k: state.get(k, 0) for k in ("devotion", "discipline", "annoyance", "mood_ttl", "mood_event")}
            stats["actor_mood"] = get_mood()
            stats["pet_divine_temper"] = state.get("pet_divine_temper", DEFAULT_TEMPER)
            pending_offer = state.get("pending_offer", "")
            note = extract_remember_note(message)
            if note:
                state["memory_notes"] = add_note(state.get("memory_notes", []), note)
            notes = clean_notes(state.get("memory_notes", []))
            recap = clean_recap(state.get("chat_summary", []))
            state["chats"] += 1
            save_state()
        chat_request_id += 1
        request_id = chat_request_id
        chat_busy = True
        offered_choice = propose_choice(message)
        # Keep the previous answer visible until the new one is ready.
        threading.Thread(target=fetch_reply, args=(request_id, message, history, stats, notes, offered_choice, recap, pending_offer),
                         daemon=True).start()

    def simple_action(kind):
        nonlocal ui_mode, active_choice
        cancel_pending_reply()
        stop_chat_entry()
        active_choice = None
        if kind == "pray":
            with state_lock:
                state["prayers"] += 1
                state["devotion"] += 1
                add_offering(state)
                total = state["devotion"]
                save_state()
            mood, line = living_actor.pray()
            if mood == "WRATHFUL": strike()
            set_message(f"+1 DEVOTION | ENERGY {state['offer_energy']}/100\n\n" + line)
        elif kind == "status":
            with state_lock:
                set_message(get_status_text() + f"\nBLESSINGS: {state['blessings']}")
        elif kind == "judge":
            with state_lock:
                state["judgments"] += 1
                save_state()
            living_actor.set("JUDGMENTAL")
            strike()
            set_message("The moon has delivered its verdict.")
        elif kind == "focus":
            focus_panel.open()

    def resolve_choice(left):
        nonlocal active_choice, ui_mode, chat_busy, chat_request_id, last_context
        if chat_busy or active_choice is None:
            return
        choice = active_choice
        active_choice = None
        stop_chat_entry()
        ui_mode = "idle"
        user_text = selection_message(choice, left)
        last_context = "THREAD"
        with state_lock:
            history = clean_history(state.get("chat_history", []))
            stats = {k: state.get(k, 0) for k in ("devotion", "discipline", "annoyance", "mood_ttl", "mood_event")}
            stats["actor_mood"] = get_mood()
            stats["pet_divine_temper"] = state.get("pet_divine_temper", DEFAULT_TEMPER)
            pending_offer = state.get("pending_offer", "")
            notes = clean_notes(state.get("memory_notes", []))
            recap = clean_recap(state.get("chat_summary", []))
            state["choices"] += 1
            state["chats"] += 1
            save_state()
        chat_request_id += 1
        request_id = chat_request_id
        chat_busy = True
        threading.Thread(target=fetch_reply,
                         args=(request_id, user_text, history, stats, notes, None, recap, pending_offer),
                         daemon=True).start()

    def update_coffee_minutes(new_minutes):
        with state_lock:
            state["coffee_minutes"] = normalize_coffee_minutes(new_minutes)
            if state["coffee_minutes"] > 0:
                state["coffee_last_minutes"] = state["coffee_minutes"]
            minutes = state["coffee_minutes"]
            save_state()
        coffee_settings_changed.set()
        set_message("COFFEE REMINDERS: " + (
            f"every {minutes} minutes. The moon approves a reasonable break."
            if minutes else "OFF. The moon will stay silent about coffee."))

    def coffee_decrease():
        update_coffee_minutes(step_coffee_minutes(state["coffee_minutes"], -1))

    def coffee_increase():
        update_coffee_minutes(step_coffee_minutes(state["coffee_minutes"], 1))

    def coffee_toggle():
        update_coffee_minutes(0 if state["coffee_minutes"] else state.get("coffee_last_minutes", 30))

    def toggle_sound():
        with state_lock:
            enabled = not state.get("startup_sound_enabled", True)
            state["startup_sound_enabled"] = enabled
            save_state()
        update_audio("startup" if enabled else None)
        set_message("OPENING SOUND: " + ("ON. The moon has a voice." if enabled else "OFF. Silence, then."))

    def toggle_text_blips():
        with state_lock:
            enabled = not state.get("text_blips_enabled", True)
            state["text_blips_enabled"] = enabled
            save_state()
        update_audio()
        set_message("DIALOGUE BLIPS: " + ("ON. The moon has found its voice." if enabled else "OFF. Silence suits you."))

    def clear_memory():
        nonlocal pending_clear
        if pending_clear:
            with state_lock:
                state["chat_history"] = []
                state["memory_notes"] = []
                state["chat_summary"] = []
                state["pending_offer"] = ""
                brain.session_notes.clear()
                save_state()
            set_message("Conversation and pinned notes cleared. Other progress remains saved.")
            pending_clear = False
        else:
            pending_clear = True
            set_message("Clear recent conversation memory? Press H again to confirm.")

    # Moon Theatre: central art; compact dialogue and single bottom dock.
    COURT_RECT = pygame.Rect(80, 104, 864, 576)
    REPLY_RECT = pygame.Rect(202, 477, 620, 145)
    navigation = [(label, name, pygame.Rect(bounds)) for label, name, bounds in navigation_layout()]
    controls = {
        "notifications": pygame.Rect(821, 29, 35, 37),
        "scheduled": pygame.Rect(867, 29, 35, 37),
        "settings": pygame.Rect(912, 29, 35, 37),
        "fullscreen": pygame.Rect(957, 29, 35, 37),
        "input": pygame.Rect(202, 633, 540, 42),
        "send": pygame.Rect(750, 633, 72, 42),
        "left_choice": pygame.Rect(218, 587, 280, 29),
        "right_choice": pygame.Rect(526, 587, 280, 29),
    }
    more_open = False
    drawer = pygame.Rect(748, 148, 264, 316)
    drawer_controls = [(label, name, pygame.Rect(760, 191 + i*36, 240, 31)) for i,(label,name) in enumerate([
        ("History  ·  F1","history"), ("Saved notes  ·  F2","notes"),
        ("Notices","notifications"), ("Pray  ·  P","pray"), ("Judge  ·  J","judge"), ("Status  ·  S","status"), ("Quit  ·  Q","quit")])]

    def action(name):
        nonlocal pending_clear, more_open, ritual_effect, active_choice
        if name not in ("focus", "pet", "fullscreen", "more") and focus_panel.visible:
            focus_panel.close()
        if name == "fullscreen":
            toggle_fullscreen()
            return
        if name in ("reminders", "calendar"):
            stop_chat_entry()
            more_open = False
            inline.close()
            if name == "calendar": duties.open(calendar=True)
            else: duties.open()
            return
        if name == "ai_setup":
            if chat_busy:
                set_message("Wait for the current reply before changing AI settings.")
                return
            if local_ai is not None:
                stop_chat_entry()
                try: open_setup(local_ai)
                except Exception as exc: set_message("AI setup unavailable: " + str(exc))
            return
        if name in ("history", "notes", "settings", "bazaar", "scheduled", "notification_settings", "notifications"):
            stop_chat_entry(); duties.close(); more_open = False
            if name == "notification_settings":
                inline.open("settings"); inline.section = 3
            else:
                inline.open(name)
            return
        if name in ("talk", "input", "bless", "pray", "status", "judge", "focus", "oracle", "pet", "memory"):
            if duties.active: duties.close()
            if inline.active: inline.close()
        if name == "more":
            more_open = not more_open
            return
        if name == "send":
            if ui_mode == "chat":
                submit_chat()
            else:
                enter_chat_mode()
            return
        more_open = False
        if name != "memory":
            pending_clear = False
        if name in ("talk", "input"):
            if ui_mode != "chat":
                enter_chat_mode()
        elif name == "oracle":
            stop_chat_entry()
            cancel_pending_reply()
            active_choice = None
            with state_lock:
                claim, fresh = claim_oracle(state.get("oracle_claim"), language=state.get("oracle_language", "en"))
                state["oracle_claim"] = claim
                saved = save_state()
            language = claim["language"]
            if language == "tr":
                heading = "AYIN FISILTISI" if fresh else "BUGÜNKÜ HAKKIN KULLANILDI"
                footer = "\n\nYeni söz yarın." if not fresh else ""
            else:
                heading = "THE MOON'S WHISPER" if fresh else "TODAY'S ORACLE ALREADY CLAIMED"
                footer = "\n\nA new oracle tomorrow." if not fresh else ""
            if not saved:
                footer += "\nLocal save deferred."
            set_message(heading + "\n\n" + claim["text"] + footer)
            inline.open("oracle")
            inline.oracle = claim
            # A replay is visual only: it must not create a new daily reading.
            # This applies to F5 and the navigation button, even on the same day.
            start_ritual("oracle")
        elif name == "bless":
            give_blessing()
        elif name == "pet":
            stop_chat_entry()
            hide_to_pet()
        elif name == "quit":
            graceful_shutdown()
        elif name in ("pray", "status", "judge", "focus"):
            simple_action(name)
        elif name == "sound":
            toggle_sound()
        elif name == "blips":
            toggle_text_blips()
        elif name == "coffee_minus":
            coffee_decrease()
        elif name == "coffee_plus":
            coffee_increase()
        elif name == "coffee_toggle":
            coffee_toggle()
        elif name == "memory":
            clear_memory()
        elif name == "left_choice":
            resolve_choice(True)
        elif name == "right_choice":
            resolve_choice(False)


    def draw_button(rect, label, active=False, action_key=None):
        # Refined Gothic Moon Court controls with subdued metal borders.
        mouse = logical_mouse(pygame)
        hovered = rect.collidepoint(mouse) and not app_hidden
        bg = (38, 36, 57) if active else (31, 29, 49) if hovered else (19, 19, 35)
        outline = (187, 163, 131) if hovered or active else (103, 99, 119)
        fg = (245, 232, 218) if active else (227, 224, 233)
        pygame.draw.rect(screen, bg, rect, border_radius=3)
        pygame.draw.rect(screen, outline, rect, 1, border_radius=3)
        if action_key is not None:
            draw_dock_icon(pygame,screen,action_key,rect.centerx,rect.y+12,(211,185,137),bg)
            rendered = safe_render(button_font,label,True,fg)
            screen.blit(rendered,rendered.get_rect(center=(rect.centerx,rect.y+32)))
        else:
            rendered = safe_render(button_font,label,True,fg)
            rendered = fit_pixel_width(pygame, rendered, rect.w-8)
            screen.blit(rendered,rendered.get_rect(center=rect.center))


    # Background schedulers remain active when only the little pet is visible.
    if not startup_check:
        for job in (notification_loop, coffee_loop, calm_loop, reminder_loop):
            threading.Thread(target=job, daemon=True).start()
    print("[Virtual Khonshu 2.28.30] Thebes Protocol / Moon Shade / temple background locked")
    notification_event_queue.put(("KHONSHU", "The moon wakes. Again."))

    def valid_task_reminder(ident):
        with state_lock:
            return any(t.get('id') == ident and task_reminder_valid(t) for t in state.get('tasks',[]))

    tutorial_rect = pygame.Rect(202, 490, 620, 185)
    tutorial_next = pygame.Rect(660, 635, 145, 30)
    tutorial_skip = pygame.Rect(218, 635, 100, 30)

    lunar_day = None
    last_energy_check = 0.0
    while running:
        clock.tick(FPS if not app_hidden else 12)
        energy_check = time.monotonic()
        if not startup_check and energy_check - last_energy_check >= 30:
            last_energy_check = energy_check
            with state_lock:
                old_energy = state.get("offer_energy", 0)
                if refresh_energy(state) != old_energy:
                    save_state()
        today = date.today()
        if today != lunar_day:
            lunar_day = today
            living_actor.set_lunar_phase(phase_label(today))
        focus_session.tick()
        focus_quiet_runtime = focus_session.quiet
        living_actor.tick(quiet=focus_session.quiet)
        for phase in focus_session.pop_events():
            if phase in ('break','long_break'):
                with state_lock:
                    earned = focus_discipline_reward(lunar_day)
                    state['discipline'] += earned; save_state()
                message = event_line('break', state.get('pet_divine_temper'))
                if earned > 1: message += ' Full Moon: +1 bonus Discipline.'
                notification_event_queue.put(('KHONSHU - FOCUS',message))
            elif phase=='finish':
                living_actor.set('PLEASED');notification_event_queue.put(('KHONSHU - FOCUS',event_line('finish', state.get('pet_divine_temper'))))
            elif phase=='focus' and focus_session.cycle>1:
                notification_event_queue.put(('KHONSHU - FOCUS',event_line('restart', state.get('pet_divine_temper'))))
        pet_focus = focus_session.pet_state()
        if pet_focus != last_pet_focus:
            pet_commands.put(('focus_actor',pet_focus)); last_pet_focus=pet_focus
        if app_hidden and os.name == "nt":
            # Clicking the taskbar restores the main window and dismisses Moon Shade.
            hwnd = pygame.display.get_wm_info()["window"]
            # Ignore transitional visibility until minimization was observed.
            if main_is_minimized(hwnd):
                restore_armed = True
            elif restore_armed and main_is_restored(hwnd):
                show_main(already_restored=True)
        if app_hidden and not pet_alive():
            show_main()  # Never strand the user with a hidden app.
            set_message("Desktop pet was closed unexpectedly. Main window restored.")

        # Every notification (coffee, judgment, focus, prayer, protection, etc.)
        # uses the same route: in-app notice or pet bubble, never a Windows toast.
        deliver_pending_notifications(
            notification_event_queue, pet_mode=app_hidden,
            pet_available=pet_alive(), pet_commands=pet_commands,
            desktop_send=feed.push, structured=True, valid_task=valid_task_reminder,
        )

        # Pet event handling is independent of main-window visibility.
        try:
            while True:
                command, payload = pet_events.get_nowait()
                if command == "open":
                    if app_hidden:
                        show_main(activate=True)
                elif command == "bubble_shown":
                    # Play once per new visible message, never per animation frame/page.
                    if app_hidden:
                        play_bubble_sound()
                elif command == "notice_return":
                    if isinstance(payload, (tuple,list)) and len(payload) == 3:
                        notification_event_queue.put(tuple(payload))
                elif command == "hide":
                    hide_to_pet()
                elif command == "quit":
                    graceful_shutdown()
                elif command == "pet_settings" and isinstance(payload, dict):
                    with state_lock:
                        for key in ("pet_scale", "pet_opacity", "pet_motion", "pet_facing", "pet_topmost", "pet_afk", "pet_afk_minutes", "pet_afk_comments", "pet_divine_temper"):
                            if key in payload:
                                state[key] = payload[key]
                        save_state()
                elif command == "position":
                    with state_lock:
                        state["pet_position"] = payload
                        save_state()
                elif command == "error":
                    pet_error = payload
                    print("Desktop pet error:", payload)
                    append_error_log("Moon Shade", str(payload))
                    if app_hidden:
                        show_main()
                elif command == "ready":
                    print("Desktop pet ready. Click to open, drag to move.")
                    # Always start on the main screen, even with legacy save flags.
        except queue.Empty:
            pass

        try:
            while True:
                result_id, user_text, result, choice_candidate = result_queue.get_nowait()
                if result_id != chat_request_id or shutting_down:
                    continue
                chat_busy = False
                active_choice = choice_candidate
                last_engine = result.engine
                with state_lock:
                    state["chat_archive"] = append_archive(state.get("chat_archive", []), user_text, result.message)
                    state["chat_history"], state["chat_summary"] = append_exchange(
                        state.get("chat_history", []), state.get("chat_summary", []),
                        user_text, result.message)
                    state["pending_offer"] = offered_activity(result.message) or ""
                    intent = "general" if user_text.startswith("Regarding our two options about ") else intent_from_text(user_text)
                    if intent == "finished":
                        state["discipline"] += 1
                    elif intent == "avoidance":
                        state["annoyance"] += 1
                    elif intent in ("sad", "distress"):
                        state["annoyance"] = max(0, state["annoyance"] - 1)
                    update_mood_after_turn(state, intent)
                    if intent == "finished":living_actor.set("PLEASED")
                    save_state()
                if result.error:
                    print("Khonshu local AI unavailable:", result.error)
                reply_text = result.message
                if active_choice:
                    reply_text += "\n\n" + choice_buttons_text(active_choice)
                set_message(reply_text)
                # Choice buttons appear after the message has finished revealing.
                # The player may skip the reveal via Space or a click in the reply pane.
        except queue.Empty:
            pass

        configure_display(pygame, display)
        events_this_frame = pygame.event.get()
        for event in (() if startup_check else events_this_frame):
            configure_display(pygame, display)
            event = logical_event(pygame, event)
            if event.type == pygame.QUIT:
                graceful_shutdown()
                break
            if event.type == getattr(pygame, "WINDOWMINIMIZED", -100) and not app_hidden:
                # A display-mode transition can emit a synthetic minimize event.
                if pygame.time.get_ticks() - fullscreen_change_ms > 500:
                    hide_to_pet()
                continue
            if not app_hidden and event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                toggle_fullscreen(); continue
            if not app_hidden and fullscreen and event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                toggle_fullscreen(False); continue
            if not app_hidden and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                header_action = next((name for name in ('notifications','scheduled','settings','fullscreen') if controls[name].collidepoint(event.pos)), None)
                if header_action and (tutorial_step is None or header_action == 'fullscreen'):
                    action(header_action); continue
            if tutorial_step is not None and not app_hidden:
                advance = event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                skip = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    advance = tutorial_next.collidepoint(event.pos)
                    skip = tutorial_skip.collidepoint(event.pos)
                if skip or (advance and tutorial_step == len(TUTORIAL)-1):
                    finish_tutorial()
                elif advance:
                    if not tutorial_writer.complete:tutorial_writer.reveal_all()
                    else:tutorial_step += 1
                continue
            if not app_hidden and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and feed.current and notice_rect.collidepoint(event.pos):
                feed.dismiss(); continue
            if focus_panel.visible and not app_hidden and not more_open and focus_panel.event(event):
                continue
            if inline.active and not app_hidden:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_F1,pygame.K_F2,pygame.K_F3,pygame.K_F4,pygame.K_F5):
                    pass
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and (more_open or any(rect.collidepoint(event.pos) for _,_,rect in navigation) or any(controls[k].collidepoint(event.pos) for k in ('settings','scheduled','notifications','fullscreen'))):
                    pass
                elif inline.event(event,get_clipboard_text,set_clipboard_text):
                    continue
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    inline.close(); continue
                elif event.type in (pygame.MOUSEWHEEL,pygame.MOUSEBUTTONDOWN,pygame.TEXTINPUT,pygame.KEYDOWN):
                    continue
            if duties.active and not app_hidden:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_F1,pygame.K_F2,pygame.K_F3,pygame.K_F4,pygame.K_F5):
                    pass
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and (more_open or any(rect.collidepoint(event.pos) for _,_,rect in navigation) or any(controls[k].collidepoint(event.pos) for k in ('settings','scheduled','notifications','fullscreen'))):
                    pass
                elif duties.event(event,get_clipboard_text,set_clipboard_text):
                    continue
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    duties.close(); continue
                elif event.type in (pygame.MOUSEWHEEL,pygame.MOUSEBUTTONDOWN,pygame.TEXTINPUT):
                    continue
            if event.type == pygame.MOUSEWHEEL and not app_hidden:
                manual_scroll = True
                message_scroll = max(0, message_scroll - event.y)
                continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not app_hidden:
                pos = event.pos
                if more_open:
                    selected = next((name for _, name, rect in drawer_controls if rect.collidepoint(pos)), None)
                    if selected:
                        action(selected)
                        continue
                    if drawer.collidepoint(pos):
                        continue
                    if not any(name == "more" and rect.collidepoint(pos) for _,name,rect in navigation):
                        more_open = False
                if not duties.active and not inline.active and REPLY_RECT.collidepoint(pos) and not typewriter.complete:
                    typewriter.reveal_all()
                    message_scroll = max(0, len(wrap_text(current_message, font, REPLY_RECT.width - 40)) - (3 if active_choice else 4))
                    continue
                if not duties.active and not inline.active and active_choice and typewriter.complete and controls["left_choice"].collidepoint(pos):
                    action("left_choice")
                    continue
                if not duties.active and not inline.active and active_choice and typewriter.complete and controls["right_choice"].collidepoint(pos):
                    action("right_choice")
                    continue
                nav_action = next((name for _, name, rect in navigation if rect.collidepoint(pos)), None)
                if nav_action is not None:
                    action(nav_action)
                    continue
                if pygame.Rect(360,160,305,320).collidepoint(pos) and not inline.active and not duties.active and not focus_panel.visible:
                    mood = living_actor.click()
                    if mood == "WRATHFUL": strike()
                for name, rect in controls.items():
                    if name not in ("left_choice", "right_choice") and rect.collidepoint(pos):
                        action("calendar" if name=="scheduled" else name)
                        break
                continue
            if event.type == pygame.TEXTINPUT and ui_mode == "chat" and not app_hidden:
                # SDL may also emit TEXTINPUT after Ctrl+V. Never insert the
                # control character or duplicate the pasted text.
                if pygame.key.get_mods() & (pygame.KMOD_CTRL | pygame.KMOD_META):
                    continue
                typed = normalize_paste(event.text)
                if typed:
                    editor.insert(typed)
                continue
            if event.type == pygame.KEYDOWN:
                ctrl = bool(getattr(event, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_META))
                if event.key == pygame.K_F1:
                    action("history")
                    continue
                if event.key == pygame.K_F2:
                    action("notes")
                    continue
                if event.key == pygame.K_F3:
                    action("settings")
                    continue
                if event.key == pygame.K_F4:
                    action("reminders")
                    continue
                if event.key == pygame.K_F5:
                    action("oracle")
                    continue
                if ctrl:
                    if duties.active:
                        continue
                    if event.key == pygame.K_v:
                        paste_into_talk()
                    elif event.key == pygame.K_a and ui_mode == "chat":
                        editor.select_all()
                    elif event.key == pygame.K_c:
                        if ui_mode == "chat" and editor.selected_all:
                            set_clipboard_text(editor.text)
                        elif ui_mode != "chat":
                            set_clipboard_text(current_message)
                    elif event.key == pygame.K_x and ui_mode == "chat" and editor.selected_all:
                        if set_clipboard_text(editor.text):
                            editor.cut()
                    continue
                if duties.active and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_DELETE, pygame.K_BACKSPACE):
                    if event.key in (pygame.K_UP,pygame.K_DOWN):
                        duties.scroll += -1 if event.key==pygame.K_UP else 1
                        duties.rows()
                    continue
                if event.key not in (pygame.K_h,):
                    pending_clear = False
                if event.key == pygame.K_ESCAPE:
                    if more_open:
                        more_open = False
                    elif ui_mode == "chat":
                        stop_chat_entry()
                        editor.reset()
                    elif chat_busy:
                        cancel_pending_reply()
                        set_message("Question canceled. The moon listens when you return.")
                    elif active_choice:
                        active_choice = None
                    else:
                        hide_to_pet()
                elif event.key == pygame.K_q and ui_mode != "chat":
                    action("quit")
                elif ui_mode == "chat":
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        submit_chat()
                    elif event.key == pygame.K_BACKSPACE:
                        editor.backspace()
                    elif event.key == pygame.K_DELETE:
                        editor.delete()
                    elif event.key == pygame.K_LEFT:
                        editor.move(-1)
                    elif event.key == pygame.K_RIGHT:
                        editor.move(1)
                    elif event.key == pygame.K_HOME:
                        editor.home()
                    elif event.key == pygame.K_END:
                        editor.end()
                elif not chat_busy:
                    if event.key in (pygame.K_TAB, pygame.K_SPACE) and not typewriter.complete:
                        typewriter.reveal_all()  # Skip animation, keep full text on screen.
                    elif event.key in (pygame.K_t, pygame.K_c):
                        action("talk")  # Talk and Chat are now the SAME feature.
                    elif event.key == pygame.K_b:
                        action("bless")
                    elif event.key == pygame.K_p:
                        action("pray")
                    elif event.key == pygame.K_s:
                        action("status")
                    elif event.key == pygame.K_j:
                        action("judge")
                    elif event.key == pygame.K_f:
                        action("focus")
                    elif event.key == pygame.K_u:
                        action("sound")
                    elif event.key == pygame.K_y:
                        action("blips")
                    elif event.key == pygame.K_m:
                        action("pet")
                    elif event.key == pygame.K_h and ui_mode == "idle":
                        action("memory")
                    elif active_choice and typewriter.complete and event.key == pygame.K_a:
                        action("left_choice")
                    elif active_choice and typewriter.complete and event.key == pygame.K_d:
                        action("right_choice")

        if not running or app_hidden:
            continue

        # Reveal at a readable pace. A short ORIGINAL retro blip follows
        # visible glyphs, not every whitespace or every frame.
        if state.get('instant_text'):typewriter.reveal_all()
        changed, glyphs = typewriter.advance(clock.get_time() / 1000.0)
        if inline.mode == 'oracle':
            changed, glyphs = inline.advance_oracle(clock.get_time()/1000, text_rate(get_mood(),state.get('text_speed',55)), state.get('instant_text',False))
        elif focus_panel.visible:
            glyphs=0 if focus_session.quiet else focus_panel.pending_glyphs
        elif inline.active or duties.active:
            glyphs=0
        if tutorial_step is not None:
            if tutorial_writer_key!=tutorial_step:
                tutorial_writer_key=tutorial_step;tutorial_writer.reset(TUTORIAL[tutorial_step][1],instant=state.get('instant_text',False))
            tutorial_writer.chars_per_second=text_rate('WATCHING',state.get('text_speed',55))
            if state.get('instant_text'):tutorial_writer.reveal_all()
            changed,glyphs=tutorial_writer.advance(clock.get_time()/1000)
        now_ms = pygame.time.get_ticks()
        if (glyphs and blip_sounds and state.get("text_blips_enabled", True)
                and state.get("blip_volume", 55) > 0 and now_ms - last_blip_ms >= max(55, int(2000/text_rate(get_mood(),state.get("text_speed",55))))):
            try:
                mood=get_mood();tone=0 if mood in ('WRATHFUL','JUDGMENTAL','WEARY','CONTEMPLATIVE') else 2 if mood in ('AMUSED','PLEASED','IRRITATED') else 1
                blip_sounds[min(tone,len(blip_sounds)-1)].play()
                last_blip_ms = now_ms
            except pygame.error:
                pass
        screen.fill(BG)
        GOLD = (186, 155, 125)
        GOLD_DIM = (91, 87, 105)
        if header_art:
            screen.blit(header_art, (12, 15))
        else:
            screen.blit(safe_render(title_font, 'VIRTUAL KHONSHU', True, (245,239,229)), (78,27))
            screen.blit(safe_render(small_font, "THEBES PROTOCOL", True, (183,161,132)), (81,64))
            for key, label in [('notifications','N'),('scheduled','Cal'),('settings','F3'),('fullscreen','F11')]:
                draw_button(controls[key],label)
        pygame.draw.line(screen, GOLD_DIM, (18, 99), (1005, 99), 1)
        sprite_panel = COURT_RECT
        max_body_lines = 3 if active_choice else 4
        count_lines = len(wrap_text(current_message, font, REPLY_RECT.width - 40))
        if active_choice:
            REPLY_RECT.y, REPLY_RECT.height = 477,145
        else:
            height = min(145, max(66, 43 + 23*min(count_lines, max_body_lines)))
            REPLY_RECT.y, REPLY_RECT.height = 622-height,height
        text_panel = REPLY_RECT
        treasury = inline.preview() if inline.mode == "bazaar" else state.get("treasury", {})
        brightness = clamp_setting(state.get('background_brightness'),25,100,68)
        cosmetic_key=(tuple(sorted(slots(treasury).items())),brightness)
        if cosmetic_key != last_cosmetics:
            from PIL import Image, ImageOps, ImageEnhance
            try:
                bg = ImageOps.fit(Image.open(ASSETS/(background_key(treasury)+'.png')).convert('RGB'),sprite_panel.size,method=Image.Resampling.NEAREST)
                bg = ImageEnhance.Brightness(bg).enhance(brightness/100)
                shrine_background=pygame.image.fromstring(bg.tobytes(),bg.size,'RGB').convert()
                ch=character(treasury).resize((312,360),Image.Resampling.NEAREST)
                floating_character=pygame.image.fromstring(ch.tobytes(),ch.size,'RGBA').convert_alpha()
                last_cosmetics=cosmetic_key
            except Exception as exc:
                append_error_log('cosmetics',str(exc));last_cosmetics=cosmetic_key
        if shrine_background:
            screen.blit(shrine_background, sprite_panel.topleft)
        else:
            pygame.draw.rect(screen, PANEL, sprite_panel)
        if floating_character:
            hover_offset = main_hover_offset(pygame.time.get_ticks()) if state.get("main_motion", True) else 0
            character_anchor = (sprite_panel.centerx - floating_character.get_width() // 2,
                                sprite_panel.y + 25 + hover_offset)
            anim = duties.animation(now_ms) if duties.active else None
            if anim and burn_surfaces and len(burn_surfaces)==8 and anim[0]<burn_duration('burn'):
                screen.blit(ritual_surface('burn',burn_index('burn',anim[0]),treasury),(character_anchor[0]+24,character_anchor[1]+10))
            else:
                playing = active_ritual(ritual_effect, now_ms) if state.get("ritual_effects", True) else None
                striking = strike_since is not None and time.monotonic()-strike_since < living_frames('Staff_Strike')[1][-1]/1000
                if striking:
                    ix=living_index('Staff_Strike',time.monotonic()-strike_since,False)
                    strike_key=(ix,cloak_key(treasury))
                    if strike_key not in strike_surfaces:
                        if len(strike_surfaces)>=64:strike_surfaces.clear()
                        im=living_fit(compose_cloak(living_frames('Staff_Strike')[0][ix],'Staff_Strike',ix,treasury),(312,360));strike_surfaces[strike_key]=pygame.image.fromstring(im.tobytes(),im.size,'RGBA').convert_alpha()
                    im=strike_surfaces[strike_key];screen.blit(im,im.get_rect(midbottom=(sprite_panel.centerx,character_anchor[1]+360)))
                elif playing and playing[0] in ritual_surfaces:
                    kind, frame_no = playing
                    dx, dy = ritual_offsets[kind]
                    screen.blit(ritual_surface(kind,frame_no,treasury), (character_anchor[0]+dx, character_anchor[1]+dy))
                else:
                    if focus_session.active and not duties.active and not inline.active and not focus_panel.visible:
                        im=focus_panel.surface(focus_session.actor,focus_session.actor_elapsed())
                        screen.blit(im,im.get_rect(midbottom=(sprite_panel.centerx,character_anchor[1]+360)))
                    else:
                        angle,shift,aura=living_actor.render_motion() if state.get('main_motion',True) and not focus_session.quiet else (0,0,False)
                        if angle:
                            im=pygame.transform.rotate(floating_character,angle);screen.blit(im,im.get_rect(center=(character_anchor[0]+156,character_anchor[1]+180+shift)))
                        else:
                            idle_anchor=character_anchor
                            character_anchor=(idle_anchor[0],idle_anchor[1]+shift)
                            screen.blit(floating_character, character_anchor)
                            character_anchor=idle_anchor
                        if aura:
                            pygame.draw.circle(screen,(175,146,96),(sprite_panel.centerx,character_anchor[1]+175),117,1)
                    if playing:
                        draw_ritual(pygame, screen, playing[0], now_ms-ritual_effect[1], character_anchor)
                if ritual_effect and now_ms >= ritual_effect[1] + burn_duration(ritual_effect[0]):
                    ritual_effect = None
            if anim:
                elapsed, task_title, earned = anim
                if elapsed>=burn_duration('burn'):
                    reward_text = safe_render(button_font,f'+{earned}',True,(238,208,151))
                    draw_shard_amount(pygame,screen,reward_text,sprite_panel.centerx,477,size=22,center=True)
                else:
                    reward_text = safe_render(button_font,'DUTY FULFILLED',True,(238,208,151))
                    screen.blit(reward_text,reward_text.get_rect(center=(sprite_panel.centerx,477)))
        treasury = state.get("treasury", {})
        equipped = treasury.get("equipped", "original") if not slots(treasury) else "original"
        if equipped in ("amber_frame", "silver_frame"):
            pygame.draw.rect(screen,CATALOG[equipped][3],sprite_panel,2,border_radius=4)
        elif equipped == "lunar_sparks" and floating_character:
            for dx,dy in ((-12,85),(12,190),(-21,245),(15,112)):
                xx=character_anchor[0]+(dx if dx<0 else floating_character.get_width()+dx)
                yy=character_anchor[1]+dy
                pygame.draw.circle(screen,(205,194,240),(xx,yy),2)
                pygame.draw.line(screen,(205,194,240),(xx-4,yy),(xx+4,yy),1)
                pygame.draw.line(screen,(205,194,240),(xx,yy-4),(xx,yy+4),1)
        draw_wallet_pygame(pygame, screen, (414, 33, 82, 30), treasury.get("balance", 0), wallet_label_font, wallet_value_font)
        mood_badge = pygame.Rect(8, 109, 80, 28)
        pygame.draw.rect(screen, (16,18,31), mood_badge, border_radius=4)
        pygame.draw.rect(screen, GOLD_DIM, mood_badge, 1, border_radius=4)
        mood_text=safe_render(tiny_font,get_mood(),True,get_mood_color())
        if mood_text.get_width()>70:mood_text=pygame.transform.scale(mood_text,(70,mood_text.get_height()))
        screen.blit(mood_text,mood_text.get_rect(center=mood_badge.center))
        header_labels = {'notifications':'Notifications', 'scheduled':'Lunar Calendar', 'settings':"Settings (F3)", 'fullscreen':'Exit fullscreen (Esc)' if fullscreen else 'Fullscreen (F11)'}
        header_hover = next((key for key in header_labels if controls[key].collidepoint(logical_mouse(pygame))), None)
        if header_hover:
            pygame.draw.rect(screen,(222,189,135),controls[header_hover],1,border_radius=4)
        if fullscreen:
            pygame.draw.rect(screen,(222,189,135),controls['fullscreen'],1,border_radius=4)
        open_count = sum(not t.get("done") for t in state.get("tasks", []))
        screen.blit(safe_render(tiny_font, f"{open_count} open duties", True, GOLD), (12, 660))
        if focus_panel.visible:
            focus_panel.draw(screen,title_font,small_font,safe_render)
        elif duties.active:
            duties.draw(screen,small_font,tiny_font,safe_render)
        elif inline.active:
            inline.draw(screen, small_font, tiny_font, safe_render, wrap_text, set_clipboard_text)
        else:
            # Compact translucent dialogue; long replies scroll without hiding the stage.
            overlay = pygame.Surface(text_panel.size, pygame.SRCALPHA)
            dialogue_col=(237,229,218); dialogue_edge=GOLD_DIM
            if slots(treasury).get('papyrus')=='bubble':
                overlay.fill((32,43,71,249));dialogue_col=(241,223,187);dialogue_edge=(197,160,99)
            else:overlay.fill((15,17,30,239))
            screen.blit(overlay, text_panel.topleft)
            pygame.draw.rect(screen, dialogue_edge, text_panel, 2, border_radius=2)
            if typewriter.complete and pygame.time.get_ticks()%1000<500:
                xx,yy=text_panel.right-15,text_panel.bottom-12
                pygame.draw.polygon(screen,GOLD,[(xx,yy-4),(xx+4,yy),(xx,yy+4),(xx-4,yy)])
            engine_text = "THINKING..." if chat_busy else last_engine
            speaker = safe_render(tiny_font, f"KHONSHU  ·  {engine_text}", True, GOLD)
            screen.blit(speaker, (text_panel.x+14,text_panel.y+9))
            full_lines = wrap_text(current_message, font, text_panel.width - 40)
            shown_lines = wrap_text(typewriter.visible_text, font, text_panel.width - 40) if typewriter.visible_text else []
            max_lines = 3 if active_choice else 4
            max_scroll = max(0, len(full_lines)-max_lines)
            if changed and not manual_scroll:
                message_scroll = max(0, len(shown_lines)-max_lines)
            message_scroll = min(max_scroll,max(0,message_scroll))
            for index,line in enumerate(shown_lines[message_scroll:message_scroll+max_lines]):
                rendered = safe_render(font,line,True,dialogue_col)
                screen.blit(rendered,(text_panel.x+18,text_panel.y+32+index*23))
            if max_scroll:
                screen.blit(safe_render(tiny_font,"Scroll · History F1",True,MUTED),(text_panel.right-137,text_panel.y+9))
            if active_choice and typewriter.complete:
                draw_button(controls["left_choice"], "[A] " + active_choice.left[:25], True)
                draw_button(controls["right_choice"], "[D] " + active_choice.right[:25], True)

            input_rect = controls["input"]
            pygame.draw.rect(screen, INPUT_ACTIVE if ui_mode == "chat" else PANEL,
                             input_rect, border_radius=9)
            pygame.draw.rect(screen, (172, 142, 65) if ui_mode == "chat" else MUTED,
                             input_rect, 1, border_radius=9)
            if ui_mode == "chat":
                prefix = "> "
                available = input_rect.width - 34
                # Render the segment ending at the caret; preserve cursor position
                # even when a long message is horizontally scrolled.
                left = editor.text[:editor.cursor]
                right = editor.text[editor.cursor:]
                content = prefix + left
                while content and safe_font_width(small_font, display_text(content + "|")) > available:
                    content = content[1:]
                caret_x = input_rect.x + 12 + safe_font_width(small_font, display_text(content))
                after = right
                while after and safe_font_width(small_font, display_text(content + after)) > available:
                    after = after[:-1]
                shown_input = display_text(content + after)
                screen.blit(safe_render(small_font, shown_input, True, WHITE), (input_rect.x + 12, input_rect.y + 13))
                if editor.selected_all:
                    hint = safe_render(tiny_font, "ALL SELECTED", True, (232, 190, 114))
                    screen.blit(hint, (input_rect.right - hint.get_width() - 12, input_rect.y + 1))
                elif pygame.time.get_ticks() % 1100 < 650:
                    pygame.draw.line(screen, (244, 217, 159), (caret_x, input_rect.y + 11), (caret_x, input_rect.y + 34), 2)
            else:
                shown_input = "The moon is preparing its response..." if chat_busy else "Click here or TALK to speak to Khonshu."
                screen.blit(safe_render(small_font, shown_input, True, MUTED), (input_rect.x + 12, input_rect.y + 13))
            draw_button(controls["send"], "Send", active=ui_mode=="chat")
        pygame.draw.rect(screen, (16,18,31), (0,690,WIDTH,70))
        pygame.draw.line(screen,GOLD_DIM,(0,690),(WIDTH,690))
        for label, name, rect in navigation:
            draw_button(rect,label,active=(name=="talk" and not duties.active and not inline.active) or (name=="reminders" and duties.active) or (name==inline.mode) or (name=="focus" and focus_panel.visible) or (name=="more" and more_open),action_key=name)
        if more_open:
            pygame.draw.rect(screen,(16,18,31),drawer,border_radius=5)
            pygame.draw.rect(screen,GOLD_DIM,drawer,1,border_radius=5)
            screen.blit(safe_render(button_font,"THEBES  /  MORE",True,GOLD),(drawer.x+13,drawer.y+13))
            for label,name,rect in drawer_controls:
                if name=="pray":
                    draw_button(rect,label)
                    draw_dock_icon(pygame,screen,"pray",rect.x+15,rect.centery,(211,185,137),BG)
                else:draw_button(rect,label)
        footer = f"SESSION {len(state.get('chat_history', []))//2}/{MAX_TURNS}  ·  NOTES {len(state.get('memory_notes', []))}/{MAX_NOTES}  ·  F3 SETTINGS"
        screen.blit(safe_render(tiny_font,footer,True,MUTED),(16,740))
        notice = feed.advance(now_ms)
        if notice:
            pygame.draw.rect(screen,(20,22,36),notice_rect,border_radius=5)
            pygame.draw.rect(screen,(136,112,81),notice_rect,1,border_radius=5)
            screen.blit(safe_render(tiny_font,notice[0],True,GOLD),(notice_rect.x+10,notice_rect.y+4))
            for i,line in enumerate(wrap_text(notice[1],small_font,notice_rect.w-34)[:2]):
                screen.blit(safe_render(small_font,line,True,(237,229,218)),(notice_rect.x+10,notice_rect.y+19+i*15))
            screen.blit(safe_render(tiny_font,"×",True,GOLD),(notice_rect.right-18,notice_rect.y+4))
        if tutorial_step is not None:
            heading, body = TUTORIAL[tutorial_step]
            pygame.draw.rect(screen,(19,21,34),tutorial_rect,border_radius=5)
            pygame.draw.rect(screen,GOLD_DIM,tutorial_rect,1,border_radius=5)
            screen.blit(safe_render(tiny_font,f"KHONSHU  ·  GETTING STARTED  {tutorial_step+1}/{len(TUTORIAL)}",True,GOLD),(218,501))
            screen.blit(safe_render(button_font,heading,True,(238,221,191)),(218,525))
            for i,line in enumerate(wrap_text(tutorial_writer.visible_text,font,585)[:3]):
                screen.blit(safe_render(font,line,True,(237,229,218)),(218,551+i*23))
            draw_button(tutorial_skip,"Skip")
            draw_button(tutorial_next,"Done" if tutorial_step==len(TUTORIAL)-1 else "Next")
        if mood_badge.collidepoint(logical_mouse(pygame)) and tutorial_step is None:
            tooltip=pygame.Rect(8,139,245,28);pygame.draw.rect(screen,(14,15,25),tooltip);pygame.draw.rect(screen,GOLD_DIM,tooltip,1)
            screen.blit(safe_render(tiny_font,"Khonshu's current mood",True,GOLD),(15,146))
        if header_hover and tutorial_step is None:
            tip=safe_render(tiny_font,header_labels[header_hover],True,(239,218,183))
            tx=min(1004-tip.get_width()-12,max(12,controls[header_hover].centerx-tip.get_width()//2))
            tr=pygame.Rect(tx,86,tip.get_width()+12,24)
            pygame.draw.rect(screen,(16,18,31),tr,border_radius=3)
            pygame.draw.rect(screen,GOLD_DIM,tr,1,border_radius=3)
            screen.blit(tip,(tx+6,90))
        present(pygame, screen, display)
        startup_frames += 1
        if startup_frames == 1:
            print("KHONSHU_FIRST_FRAME_OK", flush=True)
        if startup_check and startup_frames >= 14:
            # Exercise actual display, fonts, assets, dialogue and setup panel.
            # No persistent progress is changed by this diagnostic run.
            running = False
        elif startup_check and startup_frames == 2:
            toggle_fullscreen(True)
            if not fullscreen:
                raise RuntimeError('Fullscreen diagnostic could not enter fullscreen')
        elif startup_check and startup_frames == 3:
            toggle_fullscreen(False)
            if fullscreen:
                raise RuntimeError('Fullscreen diagnostic could not restore window mode')
        elif startup_check and startup_frames == 4:
            tutorial_step = None
            focus_panel.open()
        elif startup_check and startup_frames == 6:
            focus_session._set_actor('Coffee_Spawn', focus_session.clock())
        elif startup_check and startup_frames == 8:
            focus_session._set_actor('Scarab_Companion', focus_session.clock())
        elif startup_check and startup_frames == 10:
            focus_panel.close()
            duties.open(calendar=True)
        elif startup_check and startup_frames == 12:
            duties.begin('schedule', value='')

    stop_pet(pet_process, pet_commands, pet_events)
    if not startup_check:
        with state_lock:
            save_state()
    pygame.quit()
    if startup_check:
        report = {"ok": True, "frames": startup_frames, "version": APP_VERSION, "views": ["temple", "fullscreen", "windowed", "focus", "coffee_spawn", "scarab_companion", "calendar", "date_picker"]}
        report_dir = os.environ.get("KHONSHU_BUILD_REPORT_DIR")
        report_folders = (Path(report_dir),) if report_dir else (BASE_DIR, private_profile_dir())
        for folder in report_folders:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "khonshu_startup_check.json").write_text(json.dumps(report), encoding="utf-8")
                break
            except OSError:
                continue
        print("KHONSHU_STARTUP_CHECK_OK", flush=True)


def acquire_single_instance():
    """Refuse accidental double launch of this version on Windows."""
    if os.name != "nt":
        return 0
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.GetLastError.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    handle = kernel32.CreateMutexW(None, False, "Local\\VirtualKhonshu_OneMoon_2_18")
    last_error = kernel32.GetLastError()
    if not handle:
        raise OSError("Cannot initialize Virtual Khonshu single-instance guard")
    if last_error == 183:  # ERROR_ALREADY_EXISTS
        kernel32.CloseHandle(handle)
        print("Virtual Khonshu is already open. Use the running pet or main window.")
        try:
            ctypes.windll.user32.MessageBoxW(None, "Virtual Khonshu is already running. Use its taskbar icon or Moon Shade. To upgrade, quit the older version first.", "Virtual Khonshu", 0x40)
        except (OSError, AttributeError):
            pass
        return None
    return handle


def run_application():
    instance = None
    fault_log = None
    fault_enabled = False
    local_ai = None
    try:
        if "--smoke-test" in sys.argv:
            from khonshu_startup_smoke import run_smoke
            return 0 if run_smoke(BASE_DIR) else 1
        instance = acquire_single_instance()
        if instance is None:
            return 0
        fault_log, _ = open_error_log()
        if fault_log is not None:
            try:
                faulthandler.enable(file=fault_log, all_threads=True)
                fault_enabled = True
            except (OSError, RuntimeError, ValueError):
                pass
        diagnostic = "--startup-check" in sys.argv
        if not diagnostic:
            local_ai = LocalAI(private_profile_dir())
            if local_ai.choice() is None and "--safe-start" not in sys.argv:
                try: open_setup(local_ai)
                except Exception as exc: append_error_log("Optional AI setup", repr(exc))
        main(startup_check=diagnostic, local_ai=local_ai)
        return 0
    except Exception:
        details = traceback.format_exc()
        print(details, flush=True)
        path = append_error_log("Fatal application exception", details)
        if os.name == "nt":
            try:
                ctypes.windll.user32.MessageBoxW(
                    None,
                    "Khonshu could not start.\n\n" + details[-1400:] +
                    ("\n\nLog: " + str(path) if path else "\n\nNo writable log folder; see launcher diagnostics."),
                    "Virtual Khonshu 2.28.30 — Startup error", 0x10)
            except Exception:
                pass
        return 1
    finally:
        if local_ai is not None:
            try: local_ai.close()
            except Exception as exc: append_error_log("Local AI shutdown", repr(exc))
        if fault_enabled:
            faulthandler.disable()
        if fault_log:
            fault_log.close()
        if instance and os.name == "nt":
            ctypes.windll.kernel32.CloseHandle(wintypes.HANDLE(instance))


if __name__ == "__main__":
    raise SystemExit(run_application())
