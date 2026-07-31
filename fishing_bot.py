"""
Arcane Odyssey Fishing Bot - Recover Manager Edition
Author: [Your Name]
GitHub: [Your GitHub URL]
Description: Computer vision + OCR automation tool for fishing
             in Roblox: Arcane Odyssey. Works alongside a SikuliX
             macro for precise in-game actions.
"""

# ============================================================
# IMPORTS
# ============================================================
import os
import sys
import ssl
import json
import time
import queue
import datetime
import smtplib
import threading
import subprocess
import re
from pathlib import Path
from collections import deque
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import numpy as np
import pyautogui
import keyboard
import mss
import pytesseract
from PIL import Image, ImageEnhance
import tkinter as tk
from tkinter import ttk, messagebox
import concurrent.futures

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ============================================================
# CONSTANTS - TIMING
# ============================================================
CAST_DELAY          = 0.3    # seconds after pressing cast/lure key
CLICK_SETTLE_DELAY  = 0.5    # seconds after a cast click
FOOD_CLICK_DELAY    = 0.3    # seconds after eating food
MACRO_START_DELAY   = 0.25   # delay before starting any macro
REPAIR_WAIT_SECONDS = 7      # seconds to wait for repair macro
RECOVER_WAIT_SECONDS = 30    # seconds to wait in recover mode
GRACE_PERIOD        = 1.0    # ignore bites for this long after cast
BITE_POLL_INTERVAL  = 0.03   # seconds between bite checks (3 checks per 0.1s)
JUMP_INTERVAL       = 60     # seconds between anti-AFK jumps
OCR_CACHE_DURATION  = 2.0    # seconds to cache OCR results
STAT_UPDATE_MS      = 1000   # milliseconds between stats updates
LOG_POLL_MS         = 100    # milliseconds between log queue checks

# ============================================================
# CONSTANTS - DETECTION DEFAULTS
# ============================================================
DEFAULT_DIFF_THRESHOLD  = 30
DEFAULT_EVENT_SCORE_MIN = 500
DEFAULT_TEMPORAL_WINDOW = 8

# ============================================================
# CONSTANTS - BOX DEFAULTS
# ============================================================
DEFAULT_BOX_X, DEFAULT_BOX_Y   = 920, 400
DEFAULT_BOX_W, DEFAULT_BOX_H   = 100, 100

DEFAULT_CATCH_BOX_X, DEFAULT_CATCH_BOX_Y = 1400, 300
DEFAULT_CATCH_BOX_W, DEFAULT_CATCH_BOX_H = 400,  200

DEFAULT_STRENGTH_X, DEFAULT_STRENGTH_Y = 100, 200
DEFAULT_STRENGTH_W, DEFAULT_STRENGTH_H = 60,  30

DEFAULT_FOOD_X, DEFAULT_FOOD_Y = 100, 230
DEFAULT_FOOD_W, DEFAULT_FOOD_H = 60,  30

DEFAULT_SUPPLIES_X, DEFAULT_SUPPLIES_Y = 100, 260
DEFAULT_SUPPLIES_W, DEFAULT_SUPPLIES_H = 60,  30

# ============================================================
# CONSTANTS - YELLOW DETECTION DEFAULTS
# ============================================================
DEFAULT_YELLOW_R_MIN    = 200
DEFAULT_YELLOW_G_MIN    = 180
DEFAULT_YELLOW_B_MAX    = 120
DEFAULT_YELLOW_PIXEL_MIN = 50

# ============================================================
# CONSTANTS - KEY MAPPINGS
# ============================================================
HOTKEY_START = "page up"
HOTKEY_STOP  = "page down"

FLEET_TASK_KEYS = {
    "Exploring":  "6",
    "Fishing":    "7",
    "Harvesting": "8",
    "Conquest":   "9",
    "Trading":    "0",
    "None":       None,
}

BAIT_KEYS = {
    "Normal": None,
    "Swarm":  "f5",
    "Giant":  "f6",
    "Magic":  "f7",
}

# ============================================================
# DEFAULT SETTINGS
# ============================================================
DEFAULT_SETTINGS = {
    # Keys
    "cast_key":  "1",
    "lure_key":  "0",
    "food_key":  "9",
    # Timers
    "max_spam_duration":  30,
    "food_interval":      175,
    "repair_interval":    600,
    "bait_switch_delay":  3.0,
    # Detection
    "diff_threshold":    DEFAULT_DIFF_THRESHOLD,
    "event_score_min":   DEFAULT_EVENT_SCORE_MIN,
    "temporal_window":   DEFAULT_TEMPORAL_WINDOW,
    # Boxes
    "box_x": DEFAULT_BOX_X, "box_y": DEFAULT_BOX_Y,
    "box_width": DEFAULT_BOX_W, "box_height": DEFAULT_BOX_H,
    "catch_box_x": DEFAULT_CATCH_BOX_X, "catch_box_y": DEFAULT_CATCH_BOX_Y,
    "catch_box_width": DEFAULT_CATCH_BOX_W, "catch_box_height": DEFAULT_CATCH_BOX_H,
    # Yellow detection
    "yellow_r_min":    DEFAULT_YELLOW_R_MIN,
    "yellow_g_min":    DEFAULT_YELLOW_G_MIN,
    "yellow_b_max":    DEFAULT_YELLOW_B_MAX,
    "yellow_pixel_min": DEFAULT_YELLOW_PIXEL_MIN,
    # Fleet OCR boxes
    "strength_x": DEFAULT_STRENGTH_X, "strength_y": DEFAULT_STRENGTH_Y,
    "strength_w": DEFAULT_STRENGTH_W, "strength_h": DEFAULT_STRENGTH_H,
    "food_x": DEFAULT_FOOD_X, "food_y": DEFAULT_FOOD_Y,
    "food_w": DEFAULT_FOOD_W, "food_h": DEFAULT_FOOD_H,
    "supplies_x": DEFAULT_SUPPLIES_X, "supplies_y": DEFAULT_SUPPLIES_Y,
    "supplies_w": DEFAULT_SUPPLIES_W, "supplies_h": DEFAULT_SUPPLIES_H,
    # Fleet
    "enable_fleet_monitor": True,
    "fleet_threshold":      60,
    "fleet_task":           "None",
    # Email
    "email_enabled":   False,
    "email_sender":    "",
    "email_password":  "",
    "email_recipient": "",
    "smtp_server":     "smtp.gmail.com",
    "smtp_port":       587,
    "email_cooldown":  5,
    # Misc
    "show_overlay":             True,
    "log_level":                "INFO",
    "saved_positions":          {},
    "selected_bait":            "Normal",
    "max_consecutive_timeouts": 15,
    "tesseract_path": r"C:\Program Files\Tesseract-OCR\tesseract.exe",
}

# ============================================================
# PATH HELPERS
# ============================================================
def _is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def get_base_path() -> Path:
    """Return the directory the app is running from."""
    if _is_frozen():
        return Path(sys.executable).parent
    return Path(__file__).parent


def resource_path(relative: str) -> str:
    """Resolve a path that works both for script and PyInstaller EXE."""
    try:
        base = sys._MEIPASS
    except AttributeError:
        base = str(get_base_path())
    return os.path.join(base, relative)


def get_settings_path() -> Path:
    return get_base_path() / "fishing_bot_settings.json"


def get_logs_path() -> Path:
    p = get_base_path() / "logs"
    p.mkdir(exist_ok=True)
    return p


# ============================================================
# SETTINGS PERSISTENCE
# ============================================================
_settings_path: Path = get_settings_path()


def load_settings() -> dict:
    if _settings_path.exists():
        try:
            with open(_settings_path, "r") as f:
                return {**DEFAULT_SETTINGS, **json.load(f)}
        except Exception as e:
            print(f"[WARN] Could not load settings: {e}")
    return DEFAULT_SETTINGS.copy()


def save_settings(s: dict) -> None:
    try:
        with open(_settings_path, "w") as f:
            json.dump(s, f, indent=2)
    except Exception as e:
        log(f"Could not save settings: {e}", "ERROR")


# ============================================================
# LOGGING
# ============================================================
_log_queue: queue.Queue = queue.Queue()
_log_level_values = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
current_log_level = "INFO"

_LEVEL_EMOJI = {
    "DEBUG":   "🔍",
    "INFO":    "ℹ️",
    "WARNING": "⚠️",
    "ERROR":   "❌",
}


def log(msg: str, level: str = "INFO") -> None:
    if _log_level_values.get(level, 1) < _log_level_values.get(current_log_level, 1):
        return
    ts  = datetime.datetime.now().strftime("%H:%M:%S")
    out = f"[{ts}] {_LEVEL_EMOJI.get(level, '')} [{level}] {msg}"
    print(out)
    try:
        _log_queue.put_nowait(out)
    except queue.Full:
        pass


# ============================================================
# TESSERACT SETUP
# ============================================================
def _find_tesseract() -> str:
    candidates = []

    if _is_frozen():
        candidates += [
            os.path.join(sys._MEIPASS, "tesseract", "tesseract.exe"),
            os.path.join(os.path.dirname(sys.executable), "tesseract", "tesseract.exe"),
            os.path.join(os.path.dirname(sys.executable), "tesseract.exe"),
        ]

    candidates += [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        os.path.join(os.getcwd(), "tesseract.exe"),
    ]

    # Set TESSDATA_PREFIX if running as frozen
    if _is_frozen():
        for td in [
            os.path.join(sys._MEIPASS, "tesseract", "tessdata"),
            os.path.join(os.path.dirname(sys.executable), "tesseract", "tessdata"),
        ]:
            if os.path.exists(td):
                os.environ["TESSDATA_PREFIX"] = td
                break

    for path in candidates:
        if os.path.exists(path):
            return path

    return candidates[0]  # fallback – will show a warning later


def _setup_tesseract() -> None:
    path = _find_tesseract()
    pytesseract.pytesseract.tesseract_cmd = path

    if _is_frozen():
        td = os.path.join(os.path.dirname(path))
        os.environ["PATH"] = td + os.pathsep + os.environ.get("PATH", "")


_setup_tesseract()


def check_tesseract() -> bool:
    """Show a warning dialog if Tesseract is missing. Returns True if found."""
    path = pytesseract.pytesseract.tesseract_cmd
    if not os.path.exists(path):
        messagebox.showwarning(
            "Tesseract Not Found",
            f"Tesseract OCR not found at:\n{path}\n\n"
            "Install from: https://github.com/UB-Mannheim/tesseract/wiki\n\n"
            "Or place tesseract.exe next to this program.\n"
            "OCR features will be disabled until Tesseract is found.",
        )
        return False
    return True


def set_window_icon(root: tk.Tk) -> None:
    for ext in ("ico", "png"):
        path = resource_path(f"icon.{ext}")
        if os.path.exists(path):
            try:
                if ext == "ico":
                    root.iconbitmap(path)
                else:
                    root.iconphoto(True, tk.PhotoImage(file=path))
                return
            except Exception:
                pass

# ============================================================
# APPLICATION STATE
# ============================================================
settings = load_settings()

# Runtime flags
running            = False
spamming           = False
macro_running      = False
switching_to_recover = False

# Session stats
catch_count       = 0
session_start_time: float | None = None
catch_times:  list = []
cycle_times:  list = []
fleet_history: deque = deque(maxlen=50)
consecutive_timeouts = 0
last_email_time      = 0.0

# OCR cache  {key: (timestamp, value)}
_ocr_cache: dict = {}

# Detection box coordinates (updated by apply_boxes)
X1 = settings["box_x"]
Y1 = settings["box_y"]
X2 = X1 + settings["box_width"]
Y2 = Y1 + settings["box_height"]

CX1 = settings["catch_box_x"]
CY1 = settings["catch_box_y"]
CX2 = CX1 + settings["catch_box_width"]
CY2 = CY1 + settings["catch_box_height"]

STR_X1 = settings["strength_x"]
STR_Y1 = settings["strength_y"]
STR_X2 = STR_X1 + settings["strength_w"]
STR_Y2 = STR_Y1 + settings["strength_h"]

FOOD_X1 = settings["food_x"]
FOOD_Y1 = settings["food_y"]
FOOD_X2 = FOOD_X1 + settings["food_w"]
FOOD_Y2 = FOOD_Y1 + settings["food_h"]

SUP_X1 = settings["supplies_x"]
SUP_Y1 = settings["supplies_y"]
SUP_X2 = SUP_X1 + settings["supplies_w"]
SUP_Y2 = SUP_Y1 + settings["supplies_h"]


# ============================================================
# HELPER UTILITIES
# ============================================================
def get_session_duration() -> str:
    if not session_start_time:
        return "0m 0s"
    elapsed = int(time.time() - session_start_time)
    h, rem  = divmod(elapsed, 3600)
    m, s    = divmod(rem, 60)
    return f"{h}h {m}m {s}s" if h else f"{m}m {s}s"


def get_fish_per_hour() -> float:
    if not session_start_time or catch_count == 0:
        return 0.0
    hours = (time.time() - session_start_time) / 3600
    return catch_count / hours if hours > 0 else 0.0


def _extract_number(text: str) -> int | None:
    nums = re.findall(r"\d+", text)
    return int(nums[0]) if nums else None


# ============================================================
# OCR FUNCTIONS
# ============================================================
def _ocr_region(x1: int, y1: int, x2: int, y2: int, label: str = "") -> int | None:
    """
    Capture a screen region, normalise contrast, and run Tesseract.
    Returns an integer 0-100 or None.
    """
    key = f"{x1},{y1},{x2},{y2}"
    if key in _ocr_cache:
        ts, val = _ocr_cache[key]
        if time.time() - ts < OCR_CACHE_DURATION:
            return val

    try:
        with mss.mss() as sct:
            raw = np.array(sct.grab({
                "top": y1, "left": x1,
                "width": x2 - x1, "height": y2 - y1,
            }))

        # Grayscale + contrast normalisation
        gray = (0.299 * raw[:, :, 2] +
                0.587 * raw[:, :, 1] +
                0.114 * raw[:, :, 0]).astype(np.uint8)

        lo, hi = np.percentile(gray, [5, 95])
        if hi > lo:
            gray = np.clip(
                (gray.astype(np.float32) - lo) * (255 / (hi - lo)), 0, 255
            ).astype(np.uint8)

        text = pytesseract.image_to_string(
            Image.fromarray(gray),
            config="--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789 --dpi 70",
        ).strip()

        val = _extract_number(text)
        if val is not None and 0 <= val <= 100:
            _ocr_cache[key] = (time.time(), val)
            return val

    except Exception as e:
        log(f"OCR failed ({label}): {e}", "ERROR")

    return None


def _ocr_binary(x1: int, y1: int, x2: int, y2: int,
                thresholds: list, label: str = "") -> int | None:
    """
    Try multiple binary thresholds to read a percentage.
    Falls back to inverted and contrast-enhanced images.
    """
    try:
        with mss.mss() as sct:
            raw = np.array(sct.grab({
                "top": y1, "left": x1,
                "width": x2 - x1, "height": y2 - y1,
            }))

        gray = (0.299 * raw[:, :, 2] +
                0.587 * raw[:, :, 1] +
                0.114 * raw[:, :, 0]).astype(np.uint8)

        # Try each threshold
        for th in thresholds:
            binary = (gray > th).astype(np.uint8) * 255
            text = pytesseract.image_to_string(
                Image.fromarray(binary),
                config="--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789",
            ).strip()
            val = _extract_number(text)
            if val is not None and 0 <= val <= 100:
                log(f"{label} read {val}% (threshold {th})", "DEBUG")
                return val

        # Inverted fallback
        text = pytesseract.image_to_string(
            Image.fromarray(255 - gray),
            config="--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789",
        ).strip()
        val = _extract_number(text)
        if val is not None and 0 <= val <= 100:
            return val

        # Contrast-enhanced fallback
        enhanced = ImageEnhance.Contrast(Image.fromarray(gray)).enhance(3.0)
        text = pytesseract.image_to_string(
            enhanced,
            config="--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789",
        ).strip()
        val = _extract_number(text)
        if val is not None and 0 <= val <= 100:
            return val

    except Exception as e:
        log(f"Binary OCR failed ({label}): {e}", "ERROR")

    return None


def read_strength() -> int | None:
    return _ocr_region(STR_X1, STR_Y1, STR_X2, STR_Y2, "Strength")


def read_food() -> int | None:
    return _ocr_binary(
        FOOD_X1, FOOD_Y1, FOOD_X2, FOOD_Y2,
        [130, 140, 150, 160, 170, 180, 190, 200, 210],
        "Food",
    )


def read_supplies() -> int | None:
    return _ocr_binary(
        SUP_X1, SUP_Y1, SUP_X2, SUP_Y2,
        [180, 190, 200, 210],
        "Supplies",
    )


# ============================================================
# FLEET VALIDATION
# ============================================================
def _validate_reading(label: str, new: int | None, history: list) -> int | None:
    """
    Reject OCR readings that are statistically implausible
    compared to recent history.
    """
    if new is None:
        return None

    valid = [v for v in history if v is not None and 0 <= v <= 100]

    if not valid:
        if new < 50:
            log(f"First-time {label} reading is low ({new}%) — confirming next cycle", "WARNING")
            return None
        return new

    last = valid[-1]

    if last - new > 50 and last > 70:
        log(f"Impossible {label} drop {last}% → {new}% — keeping previous", "WARNING")
        return last

    if new - last > 50 and last < 30:
        log(f"Impossible {label} rise {last}% → {new}% — keeping previous", "WARNING")
        return last

    if new < 50 and last >= 80:
        log(f"Suspicious {label} drop {last}% → {new}% — confirming next cycle", "WARNING")
        return None

    low_recent = [v for v in valid[-3:] if v < 50]
    if len(low_recent) >= 2 and new < 50:
        return new

    return new


def check_fleet_status() -> tuple:
    """Run all three OCR reads in parallel and validate them."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        fs = ex.submit(read_strength)
        ff = ex.submit(read_food)
        fp = ex.submit(read_supplies)
        try: s = fs.result(timeout=2.0)
        except: s = None
        try: f = ff.result(timeout=2.0)
        except: f = None
        try: p = fp.result(timeout=2.0)
        except: p = None

    s_hist = [h[1] for h in fleet_history if h[1] != -1]
    f_hist = [h[2] for h in fleet_history if h[2] != -1]
    p_hist = [h[3] for h in fleet_history if h[3] != -1]

    return (
        _validate_reading("Strength", s, s_hist),
        _validate_reading("Food",     f, f_hist),
        _validate_reading("Supplies", p, p_hist),
    )


# ============================================================
# SCREEN CAPTURE + BITE DETECTION
# ============================================================
def _grab_region(x1: int, y1: int, x2: int, y2: int) -> np.ndarray | None:
    if macro_running:
        return None
    try:
        with mss.mss() as sct:
            return np.array(sct.grab({
                "top": y1, "left": x1,
                "width": x2 - x1, "height": y2 - y1,
            }))
    except Exception:
        return None


def detect_bite(history: list) -> tuple:
    """
    Compare current frame against a rolling background model.
    Returns (bite_detected, updated_history, score).
    """
    if macro_running:
        return False, history, 0

    img = _grab_region(X1, Y1, X2, Y2)
    if img is None:
        return False, history, 0

    gray = (
        0.299 * img[:, :, 2].astype(np.float32) +
        0.587 * img[:, :, 1].astype(np.float32) +
        0.114 * img[:, :, 0].astype(np.float32)
    )[::2, ::2].astype(np.uint8)

    if not history:
        return False, [gray], 0

    try:
        diff_th    = max(1, int(diff_threshold_entry.get()))
        score_min  = max(1, int(event_score_entry.get()))
        temp_win   = min(50, max(2, int(temporal_window_entry.get())))
    except Exception:
        diff_th, score_min, temp_win = (
            DEFAULT_DIFF_THRESHOLD,
            DEFAULT_EVENT_SCORE_MIN,
            DEFAULT_TEMPORAL_WINDOW,
        )

    bg    = np.mean(history, axis=0).astype(np.float32)
    score = int(np.count_nonzero(
        np.abs(gray.astype(np.float32) - bg) >= diff_th
    ))

    history.append(gray)
    if len(history) > temp_win:
        history.pop(0)

    return score >= score_min, history, score


def detect_fish_caught() -> tuple:
    """
    Scan the catch box for yellow pixels.
    Returns (detected, yellow_pixel_count).
    """
    if macro_running:
        return False, 0

    try:
        r_min = int(yellow_r_entry.get())
        g_min = int(yellow_g_entry.get())
        b_max = int(yellow_b_entry.get())
        p_min = int(yellow_pixel_entry.get())
    except Exception:
        r_min, g_min, b_max, p_min = (
            DEFAULT_YELLOW_R_MIN,
            DEFAULT_YELLOW_G_MIN,
            DEFAULT_YELLOW_B_MAX,
            DEFAULT_YELLOW_PIXEL_MIN,
        )

    try:
        with mss.mss() as sct:
            img = np.array(sct.grab({
                "top": CY1, "left": CX1,
                "width": CX2 - CX1, "height": CY2 - CY1,
            }))
        yellow = np.count_nonzero(
            (img[:, :, 2] >= r_min) &
            (img[:, :, 1] >= g_min) &
            (img[:, :, 0] <= b_max)
        )
        return yellow >= p_min, yellow

    except Exception:
        return False, 0
    
# ============================================================
# FLEET TASK MANAGEMENT
# ============================================================
def apply_fleet_task() -> None:
    task = fleet_task_var.get()
    key  = FLEET_TASK_KEYS.get(task)
    if key:
        log(f"Setting fleet task: {task} (key {key})", "INFO")
        keyboard.press_and_release(key)
        time.sleep(CAST_DELAY)


def switch_to_recover() -> None:
    """
    Press END to trigger the SikuliX recover macro,
    wait for it to complete, then restore the original fleet task.
    """
    global switching_to_recover, macro_running

    if switching_to_recover or macro_running:
        return

    time.sleep(MACRO_START_DELAY)
    switching_to_recover = True
    macro_running        = True
    root.after(0, lambda: macro_status_var.set("⚠ RECOVER MODE"))

    log("Switching to RECOVER mode — pressing END", "WARNING")

    try:
        keyboard.press_and_release("end")

        if email_enabled_var.get():
            s, f, p = check_fleet_status()
            _send_fleet_alert(s, f, p, float(fleet_threshold_entry.get()))

        log(f"Waiting {RECOVER_WAIT_SECONDS}s for recover to complete…", "INFO")
        time.sleep(RECOVER_WAIT_SECONDS)

        log("Recover complete — restoring fleet task", "INFO")
        apply_fleet_task()

    except Exception as e:
        log(f"Error during recover: {e}", "ERROR")
    finally:
        switching_to_recover = False
        macro_running        = False
        root.after(0, lambda: macro_status_var.set(""))


def check_fleet_and_act() -> None:
    """
    Read all fleet resources.
    Trigger recover (END) on low Strength,
    restock (HOME) on low Food or Supplies.
    """
    if switching_to_recover:
        return

    try:
        threshold = float(fleet_threshold_entry.get())
    except Exception:
        threshold = DEFAULT_SETTINGS["fleet_threshold"]

    s, f, p = check_fleet_status()
    root.after(0, lambda: _update_fleet_display(s, f, p))

    if s is not None and s < threshold:
        log(f"Strength low ({s}% < {threshold}%) — triggering recover", "WARNING")
        threading.Thread(target=switch_to_recover, daemon=True).start()
        return

    try:
        delay = float(bait_switch_delay_entry.get())
    except Exception:
        delay = DEFAULT_SETTINGS["bait_switch_delay"]

    if f is not None and f < threshold:
        log(f"Food low ({f}% < {threshold}%) — pressing HOME", "WARNING")
        keyboard.press_and_release("home")
        time.sleep(delay)

    if p is not None and p < threshold:
        log(f"Supplies low ({p}% < {threshold}%) — pressing HOME", "WARNING")
        keyboard.press_and_release("home")
        time.sleep(delay)

    if email_enabled_var.get() and any(
        v is not None and v < threshold for v in [f, p]
    ):
        _send_fleet_alert(s, f, p, threshold)


def repair_fleet() -> None:
    """Press F8 and wait for the SikuliX shipyard macro to complete."""
    global macro_running

    if not running:
        return

    time.sleep(MACRO_START_DELAY)
    log("Repair cycle: pressing F8", "INFO")
    macro_running = True
    root.after(0, lambda: macro_status_var.set("⚠ MACRO RUNNING"))

    try:
        keyboard.press_and_release("f8")
        log(f"Waiting {REPAIR_WAIT_SECONDS}s for repair macro…", "INFO")

        for _ in range(REPAIR_WAIT_SECONDS * 10):
            if not running:
                break
            time.sleep(0.1)

    except Exception as e:
        log(f"Repair error: {e}", "ERROR")
    finally:
        macro_running = False
        root.after(0, lambda: macro_status_var.set(""))

    if running:
        threading.Thread(
            target=lambda: [time.sleep(0.5), check_fleet_and_act()],
            daemon=True,
        ).start()


# ============================================================
# BAIT APPLICATION
# ============================================================
def apply_bait() -> None:
    if not running:
        return

    bait = bait_var.get()
    key  = BAIT_KEYS.get(bait)

    if not key:
        log("Normal bait selected — no key press needed", "DEBUG")
        return

    log(f"Applying {bait} bait ({key.upper()})", "INFO")
    try:
        time.sleep(MACRO_START_DELAY)
        keyboard.press_and_release(key)
        delay = float(bait_switch_delay_entry.get())
        log(f"Waiting {delay}s for bait selection…", "DEBUG")
        time.sleep(delay)
    except Exception as e:
        log(f"Bait apply failed: {e}", "ERROR")


# ============================================================
# FISHING ACTIONS
# ============================================================
def spam_until_caught(max_duration: float) -> None:
    """Click rapidly until the yellow catch indicator appears."""
    global spamming
    spamming = True
    start    = time.time()
    clicks   = 0

    while time.time() - start < max_duration and running:
        pyautogui.click()
        clicks += 1

        if clicks % 5 == 0 and detect_fish_caught()[0]:
            _show_catch_flash()
            log(f"Fish caught after {clicks} clicks!", "INFO")
            break

        time.sleep(0.01)

    # A few extra clicks to clear any UI
    for _ in range(3):
        if not running:
            break
        pyautogui.click()
        time.sleep(0.05)

    spamming = False
    log(f"Spam finished: {clicks} clicks in {time.time()-start:.1f}s", "DEBUG")


def _cast_sequence() -> None:
    """
    Full cast sequence:
      1. Lure key → click  (equip lure)
      2. Cast key → bait   (equip rod + apply bait)
      3. Click             (cast)
    """
    keyboard.press_and_release(lure_key_var.get())
    time.sleep(CAST_DELAY)
    pyautogui.click()
    time.sleep(CAST_DELAY)

    keyboard.press_and_release(cast_key_var.get())
    time.sleep(CAST_DELAY)
    apply_bait()

    pyautogui.click()
    time.sleep(CLICK_SETTLE_DELAY)


def _increment_catch() -> None:
    global catch_count
    catch_count += 1
    catch_count_var.set(str(catch_count))
    if session_start_time:
        catch_times.append((time.time(), catch_count))
        if catch_count % 5 <= 1:
            root.after(0, _update_catch_graph)


# ============================================================
# MAIN FISHING LOOP
# ============================================================
def fishing_bot() -> None:
    global running, session_start_time, cycle_times, consecutive_timeouts

    session_start_time   = time.time()
    consecutive_timeouts = 0

    if email_enabled_var.get():
        _send_startup_alert()

    # 3-second countdown
    for i in range(3, 0, -1):
        if not running:
            return
        root.after(0, lambda i=i: status_label.config(
            text=f"Starting in {i}…", foreground="orange"
        ))
        for _ in range(10):
            if not running:
                return
            time.sleep(0.1)

    root.after(0, lambda: status_label.config(text="Running", foreground="green"))

    try:
        _cast_sequence()
    except Exception as e:
        log(f"Initial cast failed: {e}", "ERROR")
        return

    last_food   = time.time()
    last_repair = time.time()
    total_timeouts = 0
    cycle_count    = 0

    while running:
        if switching_to_recover:
            time.sleep(1)
            continue

        cycle_start = time.time()
        cycle_count += 1
        log(f"=== Cycle #{cycle_count} ===", "INFO")

        # Read timer settings
        try:
            max_spam  = float(max_spam_entry.get())
            food_int  = float(food_interval_entry.get())
            repair_int = float(repair_interval_entry.get())
        except Exception:
            max_spam, food_int, repair_int = 30, 175, 600

        # ── Wait for a bite ────────────────────────────────
        history     = []
        caught      = False
        timeout_at  = time.time() + 90          # 90 s universal timeout
        grace_until = time.time() + GRACE_PERIOD
        last_log    = time.time()

        while running and time.time() < timeout_at:
            if macro_running or switching_to_recover:
                time.sleep(0.05)
                continue

            bite, history, score = detect_bite(history)

            if bite and time.time() >= grace_until:
                log("Bite detected!", "INFO")
                caught = True
                consecutive_timeouts = 0
                spam_until_caught(max_spam)
                if running:
                    root.after(0, _increment_catch)
                break

            if time.time() - last_log >= 10:
                log(f"Waiting… ({int(timeout_at - time.time())}s left)", "DEBUG")
                last_log = time.time()

            time.sleep(BITE_POLL_INTERVAL)

        if not running:
            break

        # ── Handle timeout ─────────────────────────────────
        if not caught:
            log("Bite timeout", "WARNING")
            total_timeouts      += 1
            consecutive_timeouts += 1

            will_stop = consecutive_timeouts >= int(max_consecutive_timeouts_entry.get())

            if email_enabled_var.get():
                _send_timeout_alert(total_timeouts, consecutive_timeouts, will_stop)

            if will_stop:
                log(f"Auto-stopping after {consecutive_timeouts} consecutive timeouts", "ERROR")
                if email_enabled_var.get():
                    _send_shutdown_alert(
                        f"Auto-stop: {consecutive_timeouts} consecutive timeouts"
                    )
                running = False
                break

        if not running:
            break

        # Brief pause before food/repair checks
        time.sleep(0.3)

        now = time.time()

        # ── Food ───────────────────────────────────────────
        if now - last_food >= food_int:
            log("Eating food", "INFO")
            keyboard.press_and_release(food_key_var.get())
            time.sleep(FOOD_CLICK_DELAY)
            pyautogui.click()
            time.sleep(FOOD_CLICK_DELAY)
            last_food = now

        # ── Repair ─────────────────────────────────────────
        if now - last_repair >= repair_int:
            log("Starting fleet repair", "INFO")
            repair_fleet()
            last_repair = now

        if not running:
            break

        # ── Recast ─────────────────────────────────────────
        try:
            _cast_sequence()
        except Exception as e:
            log(f"Recast failed: {e}", "ERROR")

        cycle_times.append(time.time() - cycle_start)
        log(f"Cycle #{cycle_count} complete", "DEBUG")

    log("Fishing bot thread ended", "INFO")
    root.after(0, lambda: status_label.config(text="Idle", foreground="gray"))
    root.after(0, lambda: macro_status_var.set(""))


def jump_loop() -> None:
    """Anti-AFK: jump every 60 seconds while the bot is running."""
    last_jump = time.time()
    while running:
        if time.time() - last_jump >= JUMP_INTERVAL:
            keyboard.press_and_release("space")
            last_jump = time.time()
        time.sleep(0.5)

# ============================================================
# EMAIL ALERTS
# ============================================================
def _send_email(subject: str, body: str) -> bool:
    """
    Core SMTP send function.
    Returns True on success, False on failure.
    """
    global last_email_time

    if not email_enabled_var.get():
        return False

    sender    = email_sender_entry.get().strip()
    password  = email_password_entry.get().strip()
    recipient = email_recipient_entry.get().strip()

    if not all([sender, password, recipient]):
        log("Email credentials incomplete — skipping", "WARNING")
        return False

    try:
        cooldown = float(email_cooldown_entry.get()) * 60
    except Exception:
        cooldown = 300.0

    if time.time() - last_email_time < cooldown:
        remaining = int(cooldown - (time.time() - last_email_time))
        log(f"Email cooldown active ({remaining}s remaining)", "DEBUG")
        return False

    try:
        with smtplib.SMTP(smtp_server_entry.get(),
                          int(smtp_port_entry.get()),
                          timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)

            msg = MIMEMultipart()
            msg["From"]    = sender
            msg["To"]      = recipient
            msg["Subject"] = f"[Fishing Bot] {subject}"
            msg.attach(MIMEText(body, "plain", "utf-8"))
            server.send_message(msg)

        last_email_time = time.time()
        log(f"Email sent: {subject}", "INFO")
        return True

    except smtplib.SMTPAuthenticationError:
        log("Email authentication failed — check App Password", "ERROR")
        return False
    except Exception as e:
        log(f"Email failed: {e}", "ERROR")
        return False


def _send_startup_alert() -> bool:
    body = (
        f"🚀 BOT STARTED\n\n"
        f"Start Time : {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
        f"Bait       : {bait_var.get()}\n"
        f"Fleet Task : {fleet_task_var.get()}\n"
        f"Threshold  : {fleet_threshold_entry.get()}%\n"
        f"Food Int.  : {food_interval_entry.get()}s\n"
        f"Repair Int.: {repair_interval_entry.get()}s\n"
        f"Max Timeouts: {max_consecutive_timeouts_entry.get()}\n"
    )
    return _send_email("Bot Started 🎣", body)


def _send_shutdown_alert(reason: str = "Manual stop") -> bool:
    if catch_count == 0:
        return False
    avg = (sum(cycle_times) / len(cycle_times)) if cycle_times else 0
    body = (
        f"🛑 BOT STOPPED\n\n"
        f"Reason     : {reason}\n"
        f"Duration   : {get_session_duration()}\n"
        f"Catches    : {catch_count}\n"
        f"Fish/Hour  : {get_fish_per_hour():.1f}\n"
        f"Avg Cycle  : {avg:.1f}s\n"
        f"Timeouts   : {consecutive_timeouts}\n\n"
        f"Fleet Status:\n"
        f"  Strength : {strength_var.get()}\n"
        f"  Food     : {food_var.get()}\n"
        f"  Supplies : {supplies_var.get()}\n"
    )
    return _send_email("Bot Stopped 🛑", body)


def _send_timeout_alert(total: int, consecutive: int, will_stop: bool) -> bool:
    subject = (
        f"🛑 CRITICAL — stopping after {consecutive} timeouts"
        if will_stop
        else f"⚠️ Timeout #{total} — {consecutive} in a row"
    )
    body = (
        f"⏰ TIMEOUT DETECTED\n\n"
        f"Total Timeouts     : {total}\n"
        f"Consecutive        : {consecutive}\n"
        f"Auto-Stop Threshold: {max_consecutive_timeouts_entry.get()}\n"
        f"Will Auto-Stop     : {'YES' if will_stop else 'No'}\n\n"
        f"Session Stats:\n"
        f"  Catches   : {catch_count}\n"
        f"  Duration  : {get_session_duration()}\n"
        f"  Fish/Hour : {get_fish_per_hour():.1f}\n\n"
        f"Fleet Status:\n"
        f"  Strength  : {strength_var.get()}\n"
        f"  Food      : {food_var.get()}\n"
        f"  Supplies  : {supplies_var.get()}\n"
    )
    return _send_email(subject, body)


def _send_fleet_alert(s, f, p, threshold: float) -> bool:
    lines = []
    low   = []

    for name, val in [("Strength", s), ("Food", f), ("Supplies", p)]:
        if val is not None:
            flag = "⚠️ LOW" if val < threshold else "✓ OK"
            lines.append(f"  {name}: {val}% {flag}")
            if val < threshold:
                low.append(f"{name} ({val}%)")
        else:
            lines.append(f"  {name}: not detected")

    if not low:
        return False

    body = (
        f"⚓ FLEET WARNING\n\n"
        f"Fleet Status:\n" + "\n".join(lines) + "\n\n"
        f"Threshold  : {threshold}%\n"
        f"Low        : {', '.join(low)}\n\n"
        f"Session Stats:\n"
        f"  Catches   : {catch_count}\n"
        f"  Duration  : {get_session_duration()}\n"
        f"  Fish/Hour : {get_fish_per_hour():.1f}\n"
    )
    return _send_email("⚠️ Fleet Low Resources", body)


def test_email() -> None:
    if not email_enabled_var.get():
        messagebox.showwarning("Warning", "Enable email alerts first.")
        return
    log("Sending test email…", "INFO")
    ok = _send_email(
        "Test Email ✅",
        f"Configuration test at {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
        f"Bot Running: {'Yes' if running else 'No'}\n"
        f"Bait: {bait_var.get()}\n"
        f"Fleet Task: {fleet_task_var.get()}\n",
    )
    if ok:
        messagebox.showinfo("Success", "Test email sent! Check your inbox.")

# ============================================================
# BOT CONTROL
# ============================================================
def start_bot() -> None:
    global running

    if running:
        log("Bot is already running", "WARNING")
        return

    # Validate numeric fields
    try:
        float(max_spam_entry.get())
        float(food_interval_entry.get())
        float(repair_interval_entry.get())
        int(max_consecutive_timeouts_entry.get())
        float(bait_switch_delay_entry.get())
    except ValueError:
        messagebox.showerror("Invalid Input", "Please enter valid numbers in all timer fields.")
        return

    apply_boxes()
    _save_current_settings()

    running = True
    threading.Thread(target=fishing_bot, daemon=True).start()
    threading.Thread(target=jump_loop,   daemon=True).start()
    status_label.config(text="Starting…", foreground="orange")


def stop_bot() -> None:
    global running, spamming, macro_running, switching_to_recover

    if not running:
        log("Bot is not running", "WARNING")
        return

    log("Stop signal received", "WARNING")
    running              = False
    spamming             = False
    macro_running        = False
    switching_to_recover = False

    status_label.config(text="Stopped", foreground="red")
    macro_status_var.set("")

    _update_catch_graph()
    _update_fleet_graph()

    if email_enabled_var.get() and catch_count > 0:
        _send_shutdown_alert("Manual stop (Page Down)")

    log("Bot stopped", "INFO")


def _save_current_settings() -> None:
    save_settings({
        "cast_key":  cast_key_var.get(),
        "lure_key":  lure_key_var.get(),
        "food_key":  food_key_var.get(),
        "max_spam_duration": float(max_spam_entry.get()),
        "food_interval":     float(food_interval_entry.get()),
        "repair_interval":   float(repair_interval_entry.get()),
        "bait_switch_delay": float(bait_switch_delay_entry.get()),
        "show_overlay":      overlay_var.get(),
        "diff_threshold":    int(diff_threshold_entry.get()),
        "event_score_min":   int(event_score_entry.get()),
        "temporal_window":   int(temporal_window_entry.get()),
        "box_x": X1, "box_y": Y1, "box_width": X2-X1, "box_height": Y2-Y1,
        "catch_box_x": CX1, "catch_box_y": CY1,
        "catch_box_width": CX2-CX1, "catch_box_height": CY2-CY1,
        "yellow_r_min":    int(yellow_r_entry.get()),
        "yellow_g_min":    int(yellow_g_entry.get()),
        "yellow_b_max":    int(yellow_b_entry.get()),
        "yellow_pixel_min": int(yellow_pixel_entry.get()),
        "enable_fleet_monitor": fleet_monitor_var.get(),
        "fleet_threshold":      float(fleet_threshold_entry.get()),
        "strength_x": STR_X1, "strength_y": STR_Y1,
        "strength_w": STR_X2-STR_X1, "strength_h": STR_Y2-STR_Y1,
        "food_x": FOOD_X1, "food_y": FOOD_Y1,
        "food_w": FOOD_X2-FOOD_X1, "food_h": FOOD_Y2-FOOD_Y1,
        "supplies_x": SUP_X1, "supplies_y": SUP_Y1,
        "supplies_w": SUP_X2-SUP_X1, "supplies_h": SUP_Y2-SUP_Y1,
        "email_enabled":   email_enabled_var.get(),
        "email_sender":    email_sender_entry.get(),
        "email_password":  email_password_entry.get(),
        "email_recipient": email_recipient_entry.get(),
        "smtp_server":     smtp_server_entry.get(),
        "smtp_port":       int(smtp_port_entry.get()),
        "email_cooldown":  float(email_cooldown_entry.get()),
        "log_level":       log_level_var.get(),
        "saved_positions": saved_positions,
        "fleet_task":      fleet_task_var.get(),
        "selected_bait":   bait_var.get(),
        "max_consecutive_timeouts": int(max_consecutive_timeouts_entry.get()),
    })


def apply_boxes() -> None:
    """Read all GUI entry boxes and update the global coordinates."""
    global X1, Y1, X2, Y2, CX1, CY1, CX2, CY2
    global STR_X1, STR_Y1, STR_X2, STR_Y2
    global FOOD_X1, FOOD_Y1, FOOD_X2, FOOD_Y2
    global SUP_X1, SUP_Y1, SUP_X2, SUP_Y2

    try:
        X1  = int(box_x_entry.get());  Y1 = int(box_y_entry.get())
        X2  = X1 + int(box_w_entry.get()); Y2 = Y1 + int(box_h_entry.get())

        CX1 = int(catch_box_x_entry.get()); CY1 = int(catch_box_y_entry.get())
        CX2 = CX1 + int(catch_box_w_entry.get())
        CY2 = CY1 + int(catch_box_h_entry.get())

        STR_X1 = int(strength_x_entry.get()); STR_Y1 = int(strength_y_entry.get())
        STR_X2 = STR_X1 + int(strength_w_entry.get())
        STR_Y2 = STR_Y1 + int(strength_h_entry.get())

        FOOD_X1 = int(food_x_entry.get()); FOOD_Y1 = int(food_y_entry.get())
        FOOD_X2 = FOOD_X1 + int(food_w_entry.get())
        FOOD_Y2 = FOOD_Y1 + int(food_h_entry.get())

        SUP_X1 = int(supplies_x_entry.get()); SUP_Y1 = int(supplies_y_entry.get())
        SUP_X2 = SUP_X1 + int(supplies_w_entry.get())
        SUP_Y2 = SUP_Y1 + int(supplies_h_entry.get())

        _refresh_overlay_boxes()
        log("All boxes applied", "INFO")

    except Exception as e:
        log(f"Box apply error: {e}", "ERROR")


def hotkey_listener() -> None:
    while True:
        try:
            if keyboard.is_pressed(HOTKEY_START) and not running:
                root.after(0, start_bot)
                time.sleep(0.5)
            elif keyboard.is_pressed(HOTKEY_STOP) and running:
                root.after(0, stop_bot)
                time.sleep(0.5)
        except Exception:
            pass
        time.sleep(0.1)
        
# ============================================================
# OVERLAY
# ============================================================
_overlay: tk.Toplevel | None = None
_canvas:  tk.Canvas   | None = None
_scan_rect = _catch_rect = _str_rect = _food_rect = _sup_rect = None
_flash_rect = None


def _create_overlay() -> None:
    global _overlay, _canvas
    global _scan_rect, _catch_rect, _str_rect, _food_rect, _sup_rect

    _overlay = tk.Toplevel(root)
    _overlay.title("")
    _overlay.overrideredirect(True)
    _overlay.attributes("-topmost", True)
    _overlay.attributes("-transparentcolor", "gray")
    _overlay.attributes("-alpha", 0.7)

    w = root.winfo_screenwidth()
    h = root.winfo_screenheight()
    _overlay.geometry(f"{w}x{h}+0+0")

    _canvas = tk.Canvas(_overlay, width=w, height=h,
                        bg="gray", highlightthickness=0)
    _canvas.pack()

    _scan_rect  = _canvas.create_rectangle(0, 0, 1, 1, outline="green",  width=2)
    _catch_rect = _canvas.create_rectangle(0, 0, 1, 1, outline="yellow", width=2)
    _str_rect   = _canvas.create_rectangle(0, 0, 1, 1, outline="red",    width=2)
    _food_rect  = _canvas.create_rectangle(0, 0, 1, 1, outline="orange", width=2)
    _sup_rect   = _canvas.create_rectangle(0, 0, 1, 1, outline="cyan",   width=2)

    apply_boxes()


def _refresh_overlay_boxes() -> None:
    if not (_overlay and _canvas):
        return
    _canvas.coords(_scan_rect,  X1,    Y1,    X2,    Y2)
    _canvas.coords(_catch_rect, CX1,   CY1,   CX2,   CY2)
    _canvas.coords(_str_rect,   STR_X1, STR_Y1, STR_X2, STR_Y2)
    _canvas.coords(_food_rect,  FOOD_X1, FOOD_Y1, FOOD_X2, FOOD_Y2)
    _canvas.coords(_sup_rect,   SUP_X1, SUP_Y1, SUP_X2, SUP_Y2)


def _show_flash() -> None:
    global _flash_rect
    if not _canvas:
        return
    if _flash_rect:
        _canvas.delete(_flash_rect)
    _flash_rect = _canvas.create_rectangle(X1, Y1, X2, Y2, outline="lime", width=4)
    _overlay.after(200, _clear_flash)


def _show_catch_flash() -> None:
    global _flash_rect
    if not _canvas:
        return
    if _flash_rect:
        _canvas.delete(_flash_rect)
    _flash_rect = _canvas.create_rectangle(CX1, CY1, CX2, CY2, outline="gold", width=4)
    _overlay.after(300, _clear_flash)


def _clear_flash() -> None:
    global _flash_rect
    if _canvas and _flash_rect:
        _canvas.delete(_flash_rect)
        _flash_rect = None


def toggle_overlay() -> None:
    global _overlay
    if overlay_var.get():
        if _overlay is None:
            _create_overlay()
        else:
            _overlay.deiconify()
    else:
        if _overlay:
            _overlay.withdraw()


# ============================================================
# GRAPHS
# ============================================================
def _update_catch_graph() -> None:
    _ax_catch.clear()
    _ax_catch.set_xlabel("Time (min)", fontsize=8)
    _ax_catch.set_ylabel("Catches",    fontsize=8)
    _ax_catch.set_title("Catch History", fontsize=9)
    _ax_catch.grid(True, alpha=0.3)

    if catch_times and session_start_time:
        xs = [(t - session_start_time) / 60 for t, _ in catch_times]
        ys = [c for _, c in catch_times]
        _ax_catch.plot(xs, ys, "b-", linewidth=2)
        _ax_catch.fill_between(xs, ys, alpha=0.3)

    _canvas_catch.draw()


def _update_fleet_graph() -> None:
    _ax_fleet.clear()
    _ax_fleet.set_xlabel("Check", fontsize=8)
    _ax_fleet.set_ylabel("%",     fontsize=8)
    _ax_fleet.set_title("Fleet History", fontsize=9)
    _ax_fleet.set_ylim(0, 100)
    _ax_fleet.grid(True, alpha=0.3)

    if fleet_history:
        xs = range(1, len(fleet_history) + 1)
        _ax_fleet.plot(xs, [max(0, h[1]) for h in fleet_history], "r-", lw=2, label="Str")
        _ax_fleet.plot(xs, [max(0, h[2]) for h in fleet_history], "g-", lw=2, label="Food")
        _ax_fleet.plot(xs, [max(0, h[3]) for h in fleet_history], "b-", lw=2, label="Sup")
        _ax_fleet.legend(loc="lower left", fontsize=7)

    _canvas_fleet.draw()


# ============================================================
# FLEET DISPLAY HELPER
# ============================================================
def _update_fleet_display(s, f, p) -> None:
    strength_var.set(f"{s}%" if s is not None else "ERR")
    food_var.set(    f"{f}%" if f is not None else "ERR")
    supplies_var.set(f"{p}%" if p is not None else "ERR")


def check_fleet_now() -> None:
    """Manual fleet check triggered from the UI."""
    def _check():
        s, f, p = check_fleet_status()
        root.after(0, lambda: _update_fleet_display(s, f, p))
    threading.Thread(target=_check, daemon=True).start()


# ============================================================
# PRESET MANAGEMENT
# ============================================================
def save_preset() -> None:
    name = position_name_entry.get().strip()
    if not name:
        messagebox.showwarning("Warning", "Enter a preset name.")
        return

    apply_boxes()
    saved_positions[name] = {
        "box_x": X1,    "box_y": Y1,    "box_width":  X2-X1,  "box_height": Y2-Y1,
        "catch_box_x": CX1, "catch_box_y": CY1,
        "catch_box_width": CX2-CX1, "catch_box_height": CY2-CY1,
        "strength_x": STR_X1, "strength_y": STR_Y1,
        "strength_w": STR_X2-STR_X1, "strength_h": STR_Y2-STR_Y1,
        "food_x": FOOD_X1, "food_y": FOOD_Y1,
        "food_w": FOOD_X2-FOOD_X1, "food_h": FOOD_Y2-FOOD_Y1,
        "supplies_x": SUP_X1, "supplies_y": SUP_Y1,
        "supplies_w": SUP_X2-SUP_X1, "supplies_h": SUP_Y2-SUP_Y1,
    }

    if name not in preset_listbox.get(0, tk.END):
        preset_listbox.insert(tk.END, name)

    s = load_settings()
    s["saved_positions"] = saved_positions
    save_settings(s)
    position_name_entry.delete(0, tk.END)
    log(f"Preset '{name}' saved", "INFO")


def load_preset() -> None:
    sel = preset_listbox.curselection()
    if not sel:
        messagebox.showwarning("Warning", "Select a preset first.")
        return

    name = preset_listbox.get(sel[0])
    p    = saved_positions.get(name, {})

    def _fill(entry, key, default):
        entry.delete(0, tk.END)
        entry.insert(0, p.get(key, default))

    _fill(box_x_entry,      "box_x",             DEFAULT_BOX_X)
    _fill(box_y_entry,      "box_y",             DEFAULT_BOX_Y)
    _fill(box_w_entry,      "box_width",         DEFAULT_BOX_W)
    _fill(box_h_entry,      "box_height",        DEFAULT_BOX_H)
    _fill(catch_box_x_entry,"catch_box_x",       DEFAULT_CATCH_BOX_X)
    _fill(catch_box_y_entry,"catch_box_y",       DEFAULT_CATCH_BOX_Y)
    _fill(catch_box_w_entry,"catch_box_width",   DEFAULT_CATCH_BOX_W)
    _fill(catch_box_h_entry,"catch_box_height",  DEFAULT_CATCH_BOX_H)
    _fill(strength_x_entry, "strength_x",        DEFAULT_STRENGTH_X)
    _fill(strength_y_entry, "strength_y",        DEFAULT_STRENGTH_Y)
    _fill(strength_w_entry, "strength_w",        DEFAULT_STRENGTH_W)
    _fill(strength_h_entry, "strength_h",        DEFAULT_STRENGTH_H)
    _fill(food_x_entry,     "food_x",            DEFAULT_FOOD_X)
    _fill(food_y_entry,     "food_y",            DEFAULT_FOOD_Y)
    _fill(food_w_entry,     "food_w",            DEFAULT_FOOD_W)
    _fill(food_h_entry,     "food_h",            DEFAULT_FOOD_H)
    _fill(supplies_x_entry, "supplies_x",        DEFAULT_SUPPLIES_X)
    _fill(supplies_y_entry, "supplies_y",        DEFAULT_SUPPLIES_Y)
    _fill(supplies_w_entry, "supplies_w",        DEFAULT_SUPPLIES_W)
    _fill(supplies_h_entry, "supplies_h",        DEFAULT_SUPPLIES_H)

    apply_boxes()
    log(f"Preset '{name}' loaded", "INFO")


def delete_preset() -> None:
    sel = preset_listbox.curselection()
    if not sel:
        return
    name = preset_listbox.get(sel[0])
    if messagebox.askyesno("Confirm", f"Delete preset '{name}'?"):
        del saved_positions[name]
        preset_listbox.delete(sel[0])
        s = load_settings()
        s["saved_positions"] = saved_positions
        save_settings(s)
        log(f"Preset '{name}' deleted", "INFO")


# ============================================================
# TEST FUNCTIONS
# ============================================================
def test_bite_detection() -> None:
    apply_boxes()
    log("Testing bite detection for 5 seconds…", "INFO")
    history, scores, start = [], [], time.time()

    while time.time() - start < 5.0:
        bite, history, score = detect_bite(history)
        scores.append(score)
        if bite:
            _show_flash()
            log(f"Bite detected! score={score}", "INFO")
        time.sleep(0.1)

    if scores:
        log(
            f"Test complete — avg={sum(scores)/len(scores):.1f}, "
            f"max={max(scores)}",
            "INFO",
        )
        messagebox.showinfo(
            "Test Complete",
            f"Avg Score: {sum(scores)/len(scores):.1f}\n"
            f"Max Score: {max(scores)}\n"
            f"Threshold: {event_score_entry.get()}",
        )


def test_catch_detection() -> None:
    apply_boxes()
    detected, count = detect_fish_caught()
    log(f"Yellow pixels: {count} — {'DETECTED' if detected else 'NOT DETECTED'}", "INFO")

    if detected:
        _show_catch_flash()
        messagebox.showinfo("Test Result",
            f"✓ Fish Caught Detected!\nYellow pixels: {count}")
    else:
        messagebox.showwarning("Test Result",
            f"✗ Not Detected\nYellow pixels: {count}\n"
            "Try adjusting the yellow box or thresholds.")


# ============================================================
# LOG CONTROLS
# ============================================================
def export_logs() -> None:
    try:
        ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = get_logs_path() / f"fishing_log_{ts}.txt"
        content = console_text.get("1.0", "end-1c")
        with open(path, "w", encoding="utf-8") as f:
            f.write(
                f"Fishing Bot Log Export — {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
                f"Catches: {catch_count}  Duration: {get_session_duration()}  "
                f"Fish/hr: {get_fish_per_hour():.1f}\n"
                f"{'='*60}\n\n{content}"
            )
        log(f"Logs exported to: {path}", "INFO")
        messagebox.showinfo("Exported", f"Logs saved to:\n{path}")
    except Exception as e:
        log(f"Export failed: {e}", "ERROR")
        messagebox.showerror("Export Failed", str(e))


def clear_logs() -> None:
    console_text.configure(state="normal")
    console_text.delete("1.0", "end")
    console_text.configure(state="disabled")
    log("Console cleared", "INFO")


def on_log_level_change(event=None) -> None:
    global current_log_level
    current_log_level = log_level_var.get()
    log(f"Log level → {current_log_level}", "INFO")
    
# ============================================================
# GUI — ROOT WINDOW
# ============================================================
root = tk.Tk()
set_window_icon(root)
root.title("Arcane Odyssey Fishing Bot — Recover Manager Edition")
root.geometry("1100x1000")
root.after(500, check_tesseract)

main_frame = ttk.Frame(root, padding=5)
main_frame.pack(fill="both", expand=True)

# ── Status bar ─────────────────────────────────────────────
status_bar = ttk.Frame(main_frame)
status_bar.pack(fill="x", pady=(0, 5))

_sf = ttk.LabelFrame(status_bar, text="Status", padding=5)
_sf.pack(side="left", padx=(0, 10))
status_label = ttk.Label(_sf, text="Idle", font=("", 12, "bold"), foreground="gray")
status_label.pack()

_stf = ttk.LabelFrame(status_bar, text="Stats", padding=5)
_stf.pack(side="left", fill="x", expand=True)

catch_count_var  = tk.StringVar(value="0")
session_time_var = tk.StringVar(value="0m 0s")
fish_per_hour_var = tk.StringVar(value="0/hr")
avg_cycle_var    = tk.StringVar(value="--")

_sg = ttk.Frame(_stf)
_sg.pack()
for col, (lbl, var) in enumerate([
    ("Catches:",   catch_count_var),
    ("Session:",   session_time_var),
    ("Rate:",      fish_per_hour_var),
    ("Avg Cycle:", avg_cycle_var),
]):
    ttk.Label(_sg, text=lbl).grid(row=0, column=col*2,   padx=5)
    ttk.Label(_sg, textvariable=var,
              font=("", 10, "bold")).grid(row=0, column=col*2+1, padx=(0, 15))

_cf = ttk.LabelFrame(status_bar, text="Controls", padding=5)
_cf.pack(side="right")
ttk.Button(_cf, text="▶ Start", width=8, command=start_bot).pack(side="left", padx=2)
ttk.Button(_cf, text="■ Stop",  width=8, command=stop_bot).pack(side="left", padx=2)

macro_status_var = tk.StringVar()
ttk.Label(status_bar, textvariable=macro_status_var,
          foreground="orange", font=("", 9, "bold")).pack(side="right", padx=10)

# ── Notebook ───────────────────────────────────────────────
nb = ttk.Notebook(main_frame)
nb.pack(fill="both", expand=True)


# ============================================================
# TAB 1: MAIN
# ============================================================
tab_main = ttk.Frame(nb, padding=10)
nb.add(tab_main, text="⚙️ Main")

_left  = ttk.Frame(tab_main)
_left.pack(side="left", fill="both", expand=True, padx=(0, 10))
_right = ttk.Frame(tab_main)
_right.pack(side="right", fill="both", expand=True)

# Bait
_bf = ttk.LabelFrame(_left, text="🎣 Bait Selection", padding=10)
_bf.pack(fill="x", pady=(0, 10))
bait_var = tk.StringVar(value=settings.get("selected_bait", "Normal"))
ttk.Label(_bf, text="Selected Bait:").pack(side="left", padx=(0, 5))
ttk.Combobox(_bf, textvariable=bait_var,
             values=list(BAIT_KEYS.keys()), width=10,
             state="readonly").pack(side="left")
ttk.Label(_bf, text="(F5=Swarm  F6=Giant  F7=Magic)",
          foreground="gray").pack(side="left", padx=(10, 0))

# Bait switch delay
_bdf = ttk.LabelFrame(_left, text="⏱️ Bait Switch Delay", padding=10)
_bdf.pack(fill="x", pady=(0, 10))
ttk.Label(_bdf, text="Extra time for SikuliX macro to click baits:").pack(side="left")
bait_switch_delay_entry = ttk.Entry(_bdf, width=5)
bait_switch_delay_entry.insert(0, settings.get("bait_switch_delay", 3.0))
bait_switch_delay_entry.pack(side="left", padx=5)
ttk.Label(_bdf, text="seconds").pack(side="left")

# Key bindings
_kf = ttk.LabelFrame(_left, text="🎮 Key Bindings", padding=10)
_kf.pack(fill="x", pady=(0, 10))

cast_key_var = tk.StringVar(value=settings["cast_key"])
lure_key_var = tk.StringVar(value=settings["lure_key"])
food_key_var = tk.StringVar(value=settings["food_key"])

for row, (lbl, var) in enumerate([
    ("Cast:", cast_key_var),
    ("Lure:", lure_key_var),
    ("Food:", food_key_var),
]):
    ttk.Label(_kf, text=lbl).grid(row=row, column=0, sticky="w")
    ttk.Combobox(_kf, textvariable=var,
                 values=[str(i) for i in range(10)],
                 width=5).grid(row=row, column=1, padx=5, pady=2)

# Timers
_tf = ttk.LabelFrame(_left, text="⏱️ Timers", padding=10)
_tf.pack(fill="x", pady=(0, 10))

max_spam_entry        = ttk.Entry(_tf, width=8)
food_interval_entry   = ttk.Entry(_tf, width=8)
repair_interval_entry = ttk.Entry(_tf, width=8)

for row, (lbl, entry, key) in enumerate([
    ("Max Spam Duration:", max_spam_entry,        "max_spam_duration"),
    ("Food Interval (s):", food_interval_entry,   "food_interval"),
    ("Repair Interval (s):", repair_interval_entry, "repair_interval"),
]):
    ttk.Label(_tf, text=lbl).grid(row=row, column=0, sticky="w")
    entry.insert(0, settings[key])
    entry.grid(row=row, column=1, padx=5, pady=2)

# Display
_df = ttk.LabelFrame(_left, text="🖥️ Display", padding=10)
_df.pack(fill="x", pady=(0, 10))
overlay_var = tk.BooleanVar(value=settings["show_overlay"])
ttk.Checkbutton(_df, text="Show Overlay",
                variable=overlay_var,
                command=toggle_overlay).pack(anchor="w")

# Hotkeys
_hf = ttk.LabelFrame(_left, text="⌨️ Hotkeys", padding=10)
_hf.pack(fill="x")
ttk.Label(_hf, text=f"Start: {HOTKEY_START.upper()}").pack(anchor="w")
ttk.Label(_hf, text=f"Stop:  {HOTKEY_STOP.upper()}").pack(anchor="w")

# Presets
_pf = ttk.LabelFrame(_right, text="📍 Position Presets", padding=10)
_pf.pack(fill="both", expand=True)
ttk.Label(_pf, text="Save and load box positions for different fishing spots.").pack(anchor="w")

_pe = ttk.Frame(_pf)
_pe.pack(fill="x", pady=5)
ttk.Label(_pe, text="Name:").pack(side="left")
position_name_entry = ttk.Entry(_pe)
position_name_entry.pack(side="left", fill="x", expand=True, padx=5)

saved_positions = settings.get("saved_positions", {})
preset_listbox  = tk.Listbox(_pf, height=8)
preset_listbox.pack(fill="both", expand=True, pady=5)
for name in saved_positions:
    preset_listbox.insert(tk.END, name)

_pb = ttk.Frame(_pf)
_pb.pack(fill="x")
ttk.Button(_pb, text="Save",   command=save_preset).pack(side="left", padx=2)
ttk.Button(_pb, text="Load",   command=load_preset).pack(side="left", padx=2)
ttk.Button(_pb, text="Delete", command=delete_preset).pack(side="left", padx=2)


# ============================================================
# TAB 2: FLEET TASKS
# ============================================================
tab_tasks = ttk.Frame(nb, padding=10)
nb.add(tab_tasks, text="⚓ Fleet Tasks")

_task_frame = ttk.LabelFrame(tab_tasks, text="🎯 Current Fleet Task", padding=15)
_task_frame.pack(fill="x", pady=(0, 10))

fleet_task_var = tk.StringVar(value=settings.get("fleet_task", "None"))
ttk.Label(_task_frame, text="Select Fleet Task:", font=("", 11)).pack(anchor="w")
ttk.Combobox(_task_frame, textvariable=fleet_task_var,
             values=list(FLEET_TASK_KEYS.keys()),
             width=20, state="readonly",
             font=("", 11)).pack(anchor="w", pady=5)
ttk.Button(_task_frame, text="Apply Task Now",
           command=apply_fleet_task).pack(anchor="w", pady=5)

ttk.Label(_task_frame, justify="left", foreground="gray", text=(
    "ℹ️ Key Mapping:\n"
    "  Exploring → 6    Fishing → 7    Harvesting → 8\n"
    "  Conquest → 9     Trading → 0    None → no key\n\n"
    "The bot will restore this task after every recover cycle."
)).pack(anchor="w", pady=5)

_rm_frame = ttk.LabelFrame(tab_tasks, text="⚔️ Resource Management", padding=15)
_rm_frame.pack(fill="x")

_thr = ttk.Frame(_rm_frame)
_thr.pack(anchor="w", pady=5)
ttk.Label(_thr, text="Fleet Resource Threshold:", font=("", 11)).pack(side="left")
fleet_threshold_entry = ttk.Entry(_thr, width=5)
fleet_threshold_entry.insert(0, settings["fleet_threshold"])
fleet_threshold_entry.pack(side="left", padx=5)
ttk.Label(_thr, text="%").pack(side="left")

ttk.Label(_rm_frame, justify="left", foreground="blue", text=(
    "ℹ️ How It Works:\n"
    "  • Strength < threshold → END key (SikuliX recover macro)\n"
    "  • Food < threshold     → HOME key (SikuliX restock macro)\n"
    "  • Supplies < threshold → HOME key (SikuliX restock macro)\n"
    "  • Original fleet task is restored after recover completes"
)).pack(anchor="w", pady=10)


# ============================================================
# TAB 3: DETECTION
# ============================================================
tab_det = ttk.Frame(nb, padding=10)
nb.add(tab_det, text="🎯 Detection")

_dc1 = ttk.Frame(tab_det)
_dc1.pack(side="left", fill="both", expand=True, padx=5)
_dc2 = ttk.Frame(tab_det)
_dc2.pack(side="left", fill="both", expand=True, padx=5)

# Bite detection
_bdet = ttk.LabelFrame(_dc1, text="🎣 Bite Detection", padding=10)
_bdet.pack(fill="x", pady=(0, 10))

diff_threshold_entry  = ttk.Entry(_bdet, width=8)
event_score_entry     = ttk.Entry(_bdet, width=8)
temporal_window_entry = ttk.Entry(_bdet, width=8)

for row, (lbl, entry, key) in enumerate([
    ("Diff Threshold:",  diff_threshold_entry,  "diff_threshold"),
    ("Event Score Min:", event_score_entry,      "event_score_min"),
    ("Temporal Window:", temporal_window_entry,  "temporal_window"),
]):
    ttk.Label(_bdet, text=lbl).grid(row=row, column=0, sticky="w")
    entry.insert(0, settings[key])
    entry.grid(row=row, column=1, padx=5, pady=2)

ttk.Separator(_bdet, orient="horizontal").grid(
    row=3, column=0, columnspan=2, sticky="ew", pady=5)

_bp = ttk.Frame(_bdet)
_bp.grid(row=4, column=0, columnspan=2, sticky="w")
box_x_entry = ttk.Entry(_bp, width=5); box_y_entry = ttk.Entry(_bp, width=5)
box_w_entry = ttk.Entry(_bp, width=5); box_h_entry = ttk.Entry(_bp, width=5)

for entry, lbl, val in [
    (box_x_entry, "X:", X1), (box_y_entry, "Y:", Y1),
    (box_w_entry, "W:", X2-X1), (box_h_entry, "H:", Y2-Y1),
]:
    ttk.Label(_bp, text=lbl).pack(side="left")
    entry.insert(0, val)
    entry.pack(side="left", padx=2)

ttk.Button(_bdet, text="Test Bite Detection",
           command=test_bite_detection).grid(
    row=5, column=0, columnspan=2, pady=5)

# Catch detection
_cdet = ttk.LabelFrame(_dc1, text="🐟 Catch Detection (Yellow)", padding=10)
_cdet.pack(fill="x")

yellow_r_entry     = ttk.Entry(_cdet, width=5)
yellow_g_entry     = ttk.Entry(_cdet, width=5)
yellow_b_entry     = ttk.Entry(_cdet, width=5)
yellow_pixel_entry = ttk.Entry(_cdet, width=5)

for row, col, lbl, entry, key in [
    (0, 0, "R ≥", yellow_r_entry,     "yellow_r_min"),
    (0, 2, "G ≥", yellow_g_entry,     "yellow_g_min"),
    (1, 0, "B ≤", yellow_b_entry,     "yellow_b_max"),
    (1, 2, "Min Pixels:", yellow_pixel_entry, "yellow_pixel_min"),
]:
    ttk.Label(_cdet, text=lbl).grid(row=row, column=col)
    entry.insert(0, settings[key])
    entry.grid(row=row, column=col+1, padx=2, pady=2)

ttk.Separator(_cdet, orient="horizontal").grid(
    row=2, column=0, columnspan=4, sticky="ew", pady=5)

_cp = ttk.Frame(_cdet)
_cp.grid(row=3, column=0, columnspan=4, sticky="w")
catch_box_x_entry = ttk.Entry(_cp, width=5); catch_box_y_entry = ttk.Entry(_cp, width=5)
catch_box_w_entry = ttk.Entry(_cp, width=5); catch_box_h_entry = ttk.Entry(_cp, width=5)

for entry, lbl, val in [
    (catch_box_x_entry, "X:", CX1), (catch_box_y_entry, "Y:", CY1),
    (catch_box_w_entry, "W:", CX2-CX1), (catch_box_h_entry, "H:", CY2-CY1),
]:
    ttk.Label(_cp, text=lbl).pack(side="left")
    entry.insert(0, val)
    entry.pack(side="left", padx=2)

ttk.Button(_cdet, text="Test Catch Detection",
           command=test_catch_detection).grid(
    row=4, column=0, columnspan=4, pady=5)


# ============================================================
# TAB 4: FLEET MONITOR
# ============================================================
tab_fleet = ttk.Frame(nb, padding=10)
nb.add(tab_fleet, text="📡 Fleet Monitor")

_ft = ttk.Frame(tab_fleet)
_ft.pack(fill="x", pady=(0, 10))

# Status
_fstatus = ttk.LabelFrame(_ft, text="📊 Current Status", padding=10)
_fstatus.pack(side="left", fill="both", expand=True, padx=(0, 10))

strength_var = tk.StringVar(value="--%")
food_var     = tk.StringVar(value="--%")
supplies_var = tk.StringVar(value="--%")

_fg = ttk.Frame(_fstatus)
_fg.pack()
for row, (emoji, lbl, var) in enumerate([
    ("💪", "Strength:", strength_var),
    ("🍖", "Food:",     food_var),
    ("📦", "Supplies:", supplies_var),
]):
    ttk.Label(_fg, text=f"{emoji} {lbl}", font=("", 11)).grid(row=row, column=0, sticky="w", padx=5)
    ttk.Label(_fg, textvariable=var,      font=("", 11, "bold")).grid(row=row, column=1, sticky="w")

ttk.Button(_fstatus, text="Check Now", command=check_fleet_now).pack(pady=5)

# Settings
_fset = ttk.LabelFrame(_ft, text="⚙️ Settings", padding=10)
_fset.pack(side="right", fill="both", expand=True)
fleet_monitor_var = tk.BooleanVar(value=settings["enable_fleet_monitor"])
ttk.Checkbutton(_fset, text="Enable Monitoring",
                variable=fleet_monitor_var).pack(anchor="w")

# OCR boxes
_fboxes = ttk.LabelFrame(tab_fleet, text="📍 OCR Detection Boxes", padding=10)
_fboxes.pack(fill="x", pady=(0, 10))

strength_x_entry = ttk.Entry(_fboxes, width=5)
strength_y_entry = ttk.Entry(_fboxes, width=5)
strength_w_entry = ttk.Entry(_fboxes, width=5)
strength_h_entry = ttk.Entry(_fboxes, width=5)
food_x_entry     = ttk.Entry(_fboxes, width=5)
food_y_entry     = ttk.Entry(_fboxes, width=5)
food_w_entry     = ttk.Entry(_fboxes, width=5)
food_h_entry     = ttk.Entry(_fboxes, width=5)
supplies_x_entry = ttk.Entry(_fboxes, width=5)
supplies_y_entry = ttk.Entry(_fboxes, width=5)
supplies_w_entry = ttk.Entry(_fboxes, width=5)
supplies_h_entry = ttk.Entry(_fboxes, width=5)

for lbl, entries, vals in [
    ("💪 Strength:", (strength_x_entry, strength_y_entry, strength_w_entry, strength_h_entry),
                    (STR_X1, STR_Y1, STR_X2-STR_X1, STR_Y2-STR_Y1)),
    ("🍖 Food:",     (food_x_entry, food_y_entry, food_w_entry, food_h_entry),
                    (FOOD_X1, FOOD_Y1, FOOD_X2-FOOD_X1, FOOD_Y2-FOOD_Y1)),
    ("📦 Supplies:", (supplies_x_entry, supplies_y_entry, supplies_w_entry, supplies_h_entry),
                    (SUP_X1, SUP_Y1, SUP_X2-SUP_X1, SUP_Y2-SUP_Y1)),
]:
    _row = ttk.Frame(_fboxes)
    _row.pack(fill="x", pady=2)
    ttk.Label(_row, text=lbl, width=12).pack(side="left")
    for entry, tag, val in zip(entries, ("X:", "Y:", "W:", "H:"), vals):
        ttk.Label(_row, text=tag).pack(side="left")
        entry.insert(0, val)
        entry.pack(side="left", padx=2)

ttk.Button(_fboxes, text="Apply Boxes", command=apply_boxes).pack(pady=5)

# Fleet graph
_fgraph = ttk.LabelFrame(tab_fleet, text="📈 Fleet History", padding=10)
_fgraph.pack(fill="both", expand=True)

_fig_fleet = Figure(figsize=(7, 2.5), dpi=90)
_ax_fleet  = _fig_fleet.add_subplot(111)
_ax_fleet.set_ylim(0, 100)
_ax_fleet.grid(True, alpha=0.3)
_canvas_fleet = FigureCanvasTkAgg(_fig_fleet, master=_fgraph)
_canvas_fleet.draw()
_canvas_fleet.get_tk_widget().pack(fill="both", expand=True)


# ============================================================
# TAB 5: ADVANCED (EMAIL + TIMEOUT)
# ============================================================
tab_adv = ttk.Frame(nb, padding=10)
nb.add(tab_adv, text="📧 Advanced")

_adv_nb = ttk.Notebook(tab_adv)
_adv_nb.pack(fill="both", expand=True)

# Email sub-tab
_email_tab = ttk.Frame(_adv_nb, padding=10)
_adv_nb.add(_email_tab, text="📧 Email")

_ef = ttk.LabelFrame(_email_tab, text="📧 Configuration", padding=15)
_ef.pack(fill="x", pady=(0, 10))

email_enabled_var = tk.BooleanVar(value=settings.get("email_enabled", False))
ttk.Checkbutton(_ef, text="Enable Email Alerts",
                variable=email_enabled_var).grid(
    row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

email_sender_entry    = ttk.Entry(_ef, width=30)
email_password_entry  = ttk.Entry(_ef, width=30, show="*")
email_recipient_entry = ttk.Entry(_ef, width=30)
email_cooldown_entry  = ttk.Entry(_ef, width=10)
smtp_server_entry     = ttk.Entry(_ef, width=30)
smtp_port_entry       = ttk.Entry(_ef, width=10)

for row, (lbl, entry, key) in enumerate([
    ("Sender:",        email_sender_entry,    "email_sender"),
    ("App Password:",  email_password_entry,  "email_password"),
    ("Recipient:",     email_recipient_entry, "email_recipient"),
    ("Cooldown (min):", email_cooldown_entry, "email_cooldown"),
    ("SMTP Server:",   smtp_server_entry,     "smtp_server"),
    ("SMTP Port:",     smtp_port_entry,       "smtp_port"),
], start=1):
    ttk.Label(_ef, text=lbl).grid(row=row, column=0, sticky="w")
    entry.insert(0, settings.get(key, ""))
    entry.grid(row=row, column=1, padx=5, pady=2, sticky="w")

ttk.Button(_ef, text="Send Test Email",
           command=test_email).grid(row=7, column=0, columnspan=2, pady=10)

ttk.Label(_email_tab, justify="left", text=(
    "Gmail Setup:\n"
    "1. Enable 2-Step Verification on your Google account\n"
    "2. Generate an App Password at myaccount.google.com/apppasswords\n"
    "3. Paste the 16-character App Password above (not your login password)"
)).pack(anchor="w", padx=10)

# Timeout sub-tab
_timeout_tab = ttk.Frame(_adv_nb, padding=10)
_adv_nb.add(_timeout_tab, text="⏰ Timeout Protection")

_to_frame = ttk.LabelFrame(_timeout_tab, text="⏰ Settings", padding=15)
_to_frame.pack(fill="x")

ttk.Label(_to_frame, text="Max Consecutive Timeouts:").grid(
    row=0, column=0, sticky="w")
max_consecutive_timeouts_entry = ttk.Entry(_to_frame, width=8)
max_consecutive_timeouts_entry.insert(0, settings.get("max_consecutive_timeouts", 15))
max_consecutive_timeouts_entry.grid(row=0, column=1, padx=5)
ttk.Label(_to_frame, text="(bot auto-stops after this many)").grid(
    row=0, column=2, sticky="w", padx=5)

ttk.Label(_to_frame, justify="left", wraplength=600, text=(
    "\nWhen the consecutive timeout limit is reached the bot will:\n"
    "  • Send a critical alert email\n"
    "  • Automatically stop all threads\n"
    "  • Log the reason for stopping\n\n"
    "Common causes of timeouts:\n"
    "  • No fish in the current area\n"
    "  • Detection box is in the wrong position\n"
    "  • Thresholds are too strict\n"
    "  • Game lag or disconnect"
)).grid(row=1, column=0, columnspan=3, sticky="w", pady=10)


# ============================================================
# TAB 6: STATISTICS
# ============================================================
tab_stats = ttk.Frame(nb, padding=10)
nb.add(tab_stats, text="📊 Statistics")

_stats_top = ttk.Frame(tab_stats)
_stats_top.pack(fill="x", pady=(0, 10))

_detail = ttk.LabelFrame(_stats_top, text="📊 Details", padding=10)
_detail.pack(side="left", fill="both", expand=True)

consecutive_timeout_var = tk.StringVar(value="0")
_dg = ttk.Frame(_detail)
_dg.pack()

for row, (lbl, var) in enumerate([
    ("Total Catches:",        catch_count_var),
    ("Session Duration:",     session_time_var),
    ("Fish / Hour:",          fish_per_hour_var),
    ("Avg Cycle Time:",       avg_cycle_var),
    ("Consecutive Timeouts:", consecutive_timeout_var),
    ("Fleet Task:",           fleet_task_var),
]):
    ttk.Label(_dg, text=lbl).grid(row=row, column=0, sticky="w", padx=5)
    ttk.Label(_dg, textvariable=var,
              font=("", 10, "bold")).grid(row=row, column=1, sticky="w")


def reset_stats() -> None:
    global catch_count, session_start_time, catch_times, cycle_times
    global fleet_history, consecutive_timeouts

    catch_count          = 0
    session_start_time   = None
    catch_times          = []
    cycle_times          = []
    fleet_history        = deque(maxlen=50)
    consecutive_timeouts = 0

    for var, val in [
        (catch_count_var, "0"), (session_time_var, "0m 0s"),
        (fish_per_hour_var, "0/hr"), (avg_cycle_var, "--"),
        (consecutive_timeout_var, "0"),
        (strength_var, "--%"), (food_var, "--%"), (supplies_var, "--%"),
    ]:
        var.set(val)

    _update_catch_graph()
    _update_fleet_graph()
    log("Statistics reset", "INFO")


ttk.Button(_detail, text="Reset Stats", command=reset_stats).pack(pady=10)

# Catch graph
_cgraph = ttk.LabelFrame(tab_stats, text="📈 Catch Graph", padding=10)
_cgraph.pack(fill="both", expand=True)

_fig_catch = Figure(figsize=(7, 2.5), dpi=90)
_ax_catch  = _fig_catch.add_subplot(111)
_ax_catch.set_xlabel("Time (min)", fontsize=8)
_ax_catch.set_ylabel("Catches",    fontsize=8)
_ax_catch.grid(True, alpha=0.3)
_canvas_catch = FigureCanvasTkAgg(_fig_catch, master=_cgraph)
_canvas_catch.draw()
_canvas_catch.get_tk_widget().pack(fill="both", expand=True)


# ============================================================
# TAB 7: CONSOLE
# ============================================================
tab_console = ttk.Frame(nb, padding=10)
nb.add(tab_console, text="📝 Console")

_cc = ttk.Frame(tab_console)
_cc.pack(fill="x", pady=(0, 5))

ttk.Label(_cc, text="Log Level:").pack(side="left")
log_level_var = tk.StringVar(value=settings.get("log_level", "INFO"))
_ll = ttk.Combobox(_cc, textvariable=log_level_var,
                   values=["DEBUG", "INFO", "WARNING", "ERROR"],
                   width=10, state="readonly")
_ll.pack(side="left", padx=5)
_ll.bind("<<ComboboxSelected>>", on_log_level_change)

ttk.Button(_cc, text="Export", command=export_logs).pack(side="left", padx=5)
ttk.Button(_cc, text="Clear",  command=clear_logs).pack(side="left",  padx=5)

_cf2 = ttk.Frame(tab_console)
_cf2.pack(fill="both", expand=True)

console_text = tk.Text(_cf2, state="disabled", wrap="word",
                       font=("Consolas", 9), bg="black", fg="white")
console_text.pack(side="left", fill="both", expand=True)

console_text.tag_configure("DEBUG",   foreground="gray")
console_text.tag_configure("INFO",    foreground="white")
console_text.tag_configure("WARNING", foreground="orange")
console_text.tag_configure("ERROR",   foreground="red", font=("Consolas", 9, "bold"))

_scroll = ttk.Scrollbar(_cf2, orient="vertical", command=console_text.yview)
_scroll.pack(side="right", fill="y")
console_text.configure(yscrollcommand=_scroll.set)

# Welcome banner
console_text.configure(state="normal")
_banner = (
    "=" * 60 + "\n"
    " ARCANE ODYSSEY FISHING BOT — RECOVER MANAGER EDITION\n"
    "=" * 60 + "\n"
    f" Started: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n"
    " Works with SikuliX macro for precise in-game actions\n"
    "=" * 60 + "\n\n"
)
console_text.insert("end", _banner, "INFO")
console_text.configure(state="disabled")


# ============================================================
# PERIODIC UI UPDATES
# ============================================================
def _process_log_queue() -> None:
    try:
        while True:
            msg = _log_queue.get_nowait()
            console_text.configure(state="normal")

            tag = "INFO"
            if "[ERROR]"   in msg: tag = "ERROR"
            elif "[WARNING]" in msg: tag = "WARNING"
            elif "[DEBUG]"   in msg: tag = "DEBUG"

            console_text.insert("end", msg + "\n", tag)
            console_text.see("end")
            console_text.configure(state="disabled")
    except queue.Empty:
        pass
    root.after(LOG_POLL_MS, _process_log_queue)


def _update_stats_display() -> None:
    if running and session_start_time:
        session_time_var.set(get_session_duration())
        fish_per_hour_var.set(f"{get_fish_per_hour():.1f}/hr")
        if cycle_times:
            avg = sum(cycle_times[-20:]) / len(cycle_times[-20:])
            avg_cycle_var.set(f"{avg:.1f}s")
    consecutive_timeout_var.set(str(consecutive_timeouts))
    root.after(STAT_UPDATE_MS, _update_stats_display)


# ============================================================
# STARTUP
# ============================================================
current_log_level = log_level_var.get()

if overlay_var.get():
    _create_overlay()

_process_log_queue()
_update_stats_display()
threading.Thread(target=hotkey_listener, daemon=True).start()

log("=" * 50, "INFO")
log("ARCANE ODYSSEY FISHING BOT — RECOVER MANAGER EDITION", "INFO")
log("=" * 50, "INFO")
log(f"Tesseract : {pytesseract.pytesseract.tesseract_cmd}", "INFO")
log(f"Tesseract found: {'YES' if os.path.exists(pytesseract.pytesseract.tesseract_cmd) else 'NO'}", "INFO")
log(f"Fleet Task     : {fleet_task_var.get()}", "INFO")
log(f"Bait           : {bait_var.get()}", "INFO")
log(f"Threshold      : {fleet_threshold_entry.get()}%", "INFO")
log(f"Max Timeouts   : {max_consecutive_timeouts_entry.get()}", "INFO")
log("=" * 50, "INFO")

root.mainloop()