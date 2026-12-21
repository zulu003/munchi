"""뭉치 - a pixel pet that roams the Windows desktop.

Touch it:
  drag            pick it up and throw it (it bounces off the screen edges)
  click           pat it            many quick clicks   tickle it
  rub the mouse   back and forth over it to pet it
  double-click    jump
  right-click     menu: snack, sleep, follow me, pranks, give back a window, quit

On its own it walks the taskbar, lands on and rides the tops of windows,
climbs the screen edges, and (prank mode) now and then:
  bites your cursor and runs off with it   (pull the mouse hard to get it back)
  shoves the active window down             (menu: "창 돌려놔" restores it)
  stomps on a window and shakes it
  hides at the screen edge until you find it

It mirrors the mood the Claude Code pixel-pet mod writes to state.json.
"""

import ctypes
import ctypes.wintypes as wt
import hashlib
import hmac
import ipaddress
import json
import math
import os
import random
import re
import secrets
import socket
import subprocess
import sys
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "1.1.1"  # setup/release.py raises it; the updater compares it with the one on GitHub
REPO = "zulu003/munchi"
UPDATE_BASE = f"https://raw.githubusercontent.com/{REPO}/main/"
MOD_DIR = os.path.join(os.path.expanduser("~"), ".claude", "mods", "pixel-pet")
PET_PYW = os.path.join(HERE, "desktop_pet.pyw")
RETIRED_SKINS = ("강아지",)  # skins taken out: their files are deleted wherever they are left
PREV_PYW = os.path.join(HERE, "desktop_pet.prev.pyw")  # the version before the last update
TRIAL_FILE = os.path.join(HERE, "update_trial.json")  # there while a new version has yet to prove itself
TRIAL_SECONDS = 15  # a new version that runs this long without trouble is kept
WATCH_SECONDS = 60  # one that has not shown that by then is taken back
STATE_FILE = os.path.join(HERE, "state.json")

S = 3  # screen pixels per sprite pixel
GW, GH = 24, 22  # sprite grid
OY = 4  # grid rows above the body (hats, hearts, Zzz)
W, H = GW * S, GH * S  # the window; a skin changes them (set_skin)
FOOT = (OY + 14) * S  # window y of the pet's soles
DEFAULT_SIZE = (W, H, FOOT)

# Skins: PNG sprite sheets in skins/, square frames side by side, facing right,
# feet on the bottom row: frame 1 stands, the rest walk.
SKIN_DIR = os.path.join(HERE, "skins")
SETTINGS_FILE = os.path.join(HERE, "settings.json")
SKIN_ZOOM = 2  # screen pixels per skin pixel
DEFAULT_SKIN = "펭귄.png"  # worn when nothing else was chosen; the drawn 뭉치 if it is missing (the bear before 2026-12)
OLD_DEFAULT_SKIN = "곰돌이.png"  # someone who has had 뭉치 since before then and never picked: keeps their bear
SKIN_TOP = 14 * SKIN_ZOOM  # room above a skin for hearts, Zzz, "!"
KEY = "#010203"  # transparent color

ORANGE, SHADE, INK = "#E07B53", "#B85C3A", "#2B1D16"
PINK, RED, GOLD, GREEN, BLUE, LIGHT = "#F2A0A8", "#E5485F", "#F4C542", "#5FAE4E", "#7FC4F0", "#CFC8C2"

# Themes: the bubble, the settings window, the talk box and the cards change together; one opens every 10 levels.
# Order of colours: panel, box, text, dim, accent, line, off, hover, dim2, dim3, hover2.
UI_KEYS = ["#2B2522", "#3A322E", "#F4EDE8", "#C2B6AD", "#E07B53", "#7A6A60", "#5A4E48", "#4E433D", "#B0A49B", "#A89A90",
           "#3E3531"]
THEMES = {
    "cocoa": ("코코아", 1, UI_KEYS),
    "cream": ("크림", 10, ["#FFF6E6", "#F5E8D2", "#503A28", "#96785F", "#D68C46", "#E6CDA5", "#D9C6A8", "#E8D8BE",
                          "#96785F", "#96785F", "#F0E2CA"]),
    "sky": ("하늘", 20, ["#E2F0FF", "#CDE2FA", "#1E3A64", "#5A78A0", "#468CE6", "#A0C3EB", "#B5CDE8", "#BCD6F2",
                        "#5A78A0", "#5A78A0", "#D6E7FA"]),
    "night": ("별밤", 30, ["#1E2042", "#2E305C", "#F0ECFF", "#AAA8D2", "#E8B93C", "#5A5A96", "#44467A", "#3A3C70",
                          "#AAA8D2", "#AAA8D2", "#2A2C55"]),
    "strawberry": ("딸기우유", 40, ["#FFE8EE", "#FAD4E0", "#782846", "#B46482", "#EB5F8C", "#F0AFC3", "#EBC3D2", "#F3CAD8",
                                 "#B46482", "#B46482", "#FCDDE6"]),
    "forest": ("숲속", 50, ["#E8F2E2", "#D4E6CA", "#284628", "#64825F", "#5AA050", "#AAC896", "#C2D8B6", "#C9DEBD",
                           "#64825F", "#64825F", "#DDEBD4"]),
}
UI = {}


def set_ui_theme(key):
    UI.clear()
    UI.update(zip(UI_KEYS, THEMES.get(key, THEMES["cocoa"])[2]))


def T(colour):
    """A colour of the windows, in the theme the person picked."""
    return UI.get(colour, colour)

PACE = {"idle": 1.6, "working": 3.4, "happy": 2.0, "mischief": 2.4, "thinking": 0, "party": 0,
        "oops": 0, "sleepy": 0, "love": 0, "dizzy": 0, "angry": 0, "cry": 0, "star": 0,
        "meh": 0.8, "confused": 0, "sneeze": 0, "eat": 0}
GRAVITY = 1.2
FRAME_MS = 30
PRANK_EVERY = (90, 300)  # seconds between pranks, at random

user32 = ctypes.windll.user32
_fine_timer = [False]


def set_fine_timer(on):
    """1 ms timers while moving (Windows' default 15.6 ms makes frames uneven), the default
    while resting: fine timers keep the whole computer awake more often."""
    if on != _fine_timer[0]:
        _fine_timer[0] = on
        (ctypes.windll.winmm.timeBeginPeriod if on else ctypes.windll.winmm.timeEndPeriod)(1)


set_fine_timer(True)
kernel32 = ctypes.windll.kernel32

# ---------- single instance ----------

CONFETTI_RUN = sys.argv[1:2] == ["--confetti"]  # a helper process that only draws confetti
WATCH_RUN = sys.argv[1:2] == ["--watch-update"]  # the old version, watching the new one start
if not CONFETTI_RUN and not WATCH_RUN:
    # after an update the old pet is still closing: wait for it a little instead of giving up
    for _ in range(40 if "--restart" in sys.argv else 1):
        _mutex = kernel32.CreateMutexW(None, False, "pixel-pet-munchi")
        if kernel32.GetLastError() != 183:
            break
        kernel32.CloseHandle(_mutex)
        time.sleep(0.5)
    else:
        sys.exit(0)  # already running

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ---------- windows ----------

SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "TkTopLevel",
                 "Windows.UI.Core.CoreWindow", "NotifyIconOverflowWindow"}
EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
MY_PID = os.getpid()


def work_area():
    r = wt.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
    return r.left, r.top, r.right, r.bottom


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


_MonitorFromPoint = ctypes.WINFUNCTYPE(wt.HANDLE, wt.POINT, wt.DWORD)(("MonitorFromPoint", user32))
_MonitorFromWindow = ctypes.WINFUNCTYPE(wt.HANDLE, wt.HWND, wt.DWORD)(("MonitorFromWindow", user32))
_GetMonitorInfo = ctypes.WINFUNCTYPE(wt.BOOL, wt.HANDLE, ctypes.POINTER(MONITORINFO))(("GetMonitorInfoW", user32))


def monitor_at(x, y, nearest=True):
    """The monitor under a point (or the nearest one); None off every screen when not nearest."""
    return _MonitorFromPoint(wt.POINT(int(x), int(y)), 2 if nearest else 0) or None


def monitor_rects(hmon):
    """(work area, whole monitor) of a monitor, each (left, top, right, bottom)."""
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not hmon or not _GetMonitorInfo(hmon, ctypes.byref(mi)):
        return work_area(), work_area()
    w, m = mi.rcWork, mi.rcMonitor
    return (w.left, w.top, w.right, w.bottom), (m.left, m.top, m.right, m.bottom)


def area_at(x, y):
    """The work area (screen minus the taskbar) of the monitor at a point."""
    return monitor_rects(monitor_at(x, y))[0]


def fullscreen_on(x, y):
    """Is something fullscreen (a slideshow, a video, a game) on the monitor at this point?"""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or pid_of(hwnd) == os.getpid():
        return False
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                     "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow", "NotifyIconOverflowWindow",
                     "TopLevelWindowForOverflowXamlIsland", "ForegroundStaging", "LockScreenBackstopFrame"):
        return False  # the desktop itself, the start menu, tray pop-ups
    ex = user32.GetWindowLongW(hwnd, -20)
    if ex & 0x20 or ex & 0x80 or not user32.IsWindowVisible(hwnd) or is_cloaked(hwnd):
        return False  # click-through overlays, tool windows, invisible ones
    rect = window_rect(hwnd)
    hmon = _MonitorFromWindow(hwnd, 2)
    if not rect or not hmon or hmon != monitor_at(x, y):
        return False
    m = monitor_rects(hmon)[1]
    return rect[0] <= m[0] and rect[1] <= m[1] and rect[2] >= m[2] and rect[3] >= m[3]


def window_rect(hwnd):
    r = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return r.left, r.top, r.right, r.bottom


def is_cloaked(hwnd):
    v = ctypes.c_int(0)
    try:
        ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(v), 4)
    except Exception:
        return False
    return v.value != 0


def class_name(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def pid_of(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def usable(hwnd):
    """A normal app window the pet may stand on or play with."""
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    if user32.GetWindowTextLengthW(hwnd) == 0 or is_cloaked(hwnd):
        return False
    if pid_of(hwnd) == MY_PID or class_name(hwnd) in SHELL_CLASSES:
        return False
    r = window_rect(hwnd)
    return r is not None and r[2] - r[0] > 200 and r[3] - r[1] > 100


def app_windows():
    found = []

    def cb(hwnd, _):
        if usable(hwnd):
            found.append(hwnd)
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return found


CLAUDE_APP_ID = "Claude_pzs8sxrjxfjjc!Claude"  # the Claude desktop app, as the Start menu knows it


def exe_of(pid):
    kernel32.OpenProcess.restype = wt.HANDLE
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
        return buf.value if ok else ""
    finally:
        kernel32.CloseHandle(h)


def claude_window():
    """The Claude desktop app's main window, minimized or not; None if it has none showing."""
    best, area = None, -1
    exes = {}

    def cb(hwnd, _):
        nonlocal best, area
        if not user32.IsWindowVisible(hwnd) or user32.GetWindowTextLengthW(hwnd) == 0:
            return True
        pid = pid_of(hwnd)
        if pid not in exes:
            exes[pid] = r"\windowsapps\claude_" in exe_of(pid).lower()
        if exes[pid]:
            r = window_rect(hwnd)
            a = (r[2] - r[0]) * (r[3] - r[1]) if r else 0
            if a > area:
                best, area = hwnd, a
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return best


def has_claude():
    """Is the Claude desktop app on this computer? (Store install, the older installer, or running.)"""
    local = os.environ.get("LOCALAPPDATA", "")
    if local and (os.path.isdir(os.path.join(local, "Packages", CLAUDE_APP_ID.split("!")[0]))
                  or os.path.isdir(os.path.join(local, "AnthropicClaude"))):
        return True
    return claude_window() is not None


DOUBLE_CHOICES = [("auto", "알아서 (고른 AI, 없으면 말 걸기)"), ("claude", "고른 AI 열기"),
                  ("talk", "말 걸기 칸 열기"), ("snack", "간식 주기"), ("hop", "점프만")]


# the AIs a double click (or the menu) can open; "ai" in the settings says which one is theirs
AIS = [("claude", "Claude", "https://claude.ai/"), ("chatgpt", "ChatGPT", "https://chatgpt.com/"),
       ("gemini", "Gemini", "https://gemini.google.com/"), ("copilot", "Copilot", "https://copilot.microsoft.com/"),
       ("custom", "직접 고른 것", ""), ("none", "열지 않기 (말 걸기만)", "")]
AI_NAMES = {key: name for key, name, _ in AIS}


def open_claude():
    """Bring the Claude app to the front, starting it if it is not running."""
    hwnd = claude_window()
    if hwnd:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        return True
    try:
        os.startfile("shell:AppsFolder\\" + CLAUDE_APP_ID)
    except OSError:
        os.startfile("claude://")  # an install outside the Store answers its link
    return False


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


def idle_seconds():
    """How long since the person last touched the mouse or keyboard."""
    info = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return ((kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(**changes):
    data = load_settings()
    data.update(changes)
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass


FOCUS_MIN, BREAK_MIN = 25, 5  # the first time; afterwards the last lengths picked
FOCUS_CHOICES = (15, 25, 30, 45, 60, 90)
BREAK_CHOICES = (5, 10, 15, 30)


def minutes_text(m):
    h, m = divmod(int(m), 60)
    return f"{h}시간 {m}분" if h and m else (f"{h}시간" if h else f"{m}분")
REMIND_EVERY = 60 * 60  # seconds between water / stretch reminders
REMINDERS = ["물 한 잔 마셔요!", "기지개 쭉~ 스트레칭해요", "눈 좀 쉬어요, 먼 곳 보기!", "어깨 돌리기 한 번 해요"]
PLAYS = {"boop": "코 인사", "chat": "수다 떨기", "dance": "같이 춤추기", "leap": "등 넘기",
         "nap": "같이 낮잠", "tag": "술래잡기", "fight": "티격태격"}
FIGHTS = [
    [("그거 내 간식이었잖아!", "angry"), ("아니거든! 내가 먼저 봤거든!", "angry"), ("거짓말!", "angry")],
    [("너 아까 나 밀었지?", "angry"), ("안 밀었어!", "angry"), ("밀었어!!", "angry")],
    [("주인님은 나를 더 좋아해!", "mischief"), ("아니야, 나를 더 좋아해!", "angry"), ("절대 아니야!", "angry")],
    [("내 자리야, 비켜!", "angry"), ("여기 이름 써 있어?", "mischief"), ("으으…!", "angry")],
]
MAKEUPS = [("아까는… 미안해", "나도 미안해!"), ("우리 화해할까?", "응! 다시 친구 하자"),
           ("내가 너무했어…", "아니야, 나도 잘못했어")]
# each skin's own little habit, done now and then when it stops for a moment
QUIRKS = {"펭귄": "slide", "도넛": "roll", "데빌": "poke", "개구리": "leap", "오리": "waddle", "닭": "peck",
          "고양이": "loaf", "곰돌이": "sniff", "돼지": "oink", "토끼": "bunny_hop", "버거": "sauce", "식빵": "toast"}

# each skin's nature: how fast it walks, how much it talks, what it likes to play, how long it stays cross...
PERSONA = {
    "곰돌이": {"name": "먹보 · 다정", "greedy": 1.5, "plays": ["boop", "chat"],
            "says": ["배고프다… 꿀 없나?", "다들 밥은 먹었어?", "킁킁, 맛있는 냄새…"],
            "pat": ["포근하다~", "꿀보다 좋아!"], "ate": ["꿀맛! 친구들도 줄걸 그랬나?", "배부르다~ 행복해"]},
    "고양이": {"name": "새침 · 도도", "speed": 0.9, "talk": 0.8, "sulk": 1.6, "sorry": 0.5, "plays": ["nap", "nap"],
            "says": ["흥, 관심 없어", "(꾹꾹이)", "귀찮아… 낮잠이나 잘래", "…뭘 봐?"],
            "pat": ["…조금만 더 해도 돼", "흥, 기분 좋은 거 아니거든"]},
    "펭귄": {"name": "느긋 · 순둥", "speed": 0.75, "talk": 0.8, "sulk": 0.4, "sorry": 0.9, "peace": True, "plays": ["nap", "chat"],
           "says": ["느긋하게~ 천천히~", "오늘도 평화롭다", "(뒤뚱뒤뚱)"], "pat": ["음~ 좋다…", "스르르…"]},
    "데빌": {"name": "장난꾸러기", "talk": 1.2, "sulk": 1.3, "sorry": 0.35, "plays": ["fight", "fight", "boop"],
           "says": ["히히, 뭐 재밌는 거 없나?", "누구 놀릴까~", "장난치고 싶다!"], "pat": ["히히, 간지러워!", "나 착한 데빌이야~"]},
    "토끼": {"name": "겁쟁이 · 애교", "cuddly": True, "lonely": 300, "plays": ["boop", "chat"],
           "says": ["(두리번두리번)", "방금 무슨 소리 났어?!", "옆에 있어 줘…"], "pat": ["헤헤… 더 쓰다듬어 줘", "따뜻해서 안 무서워"],
           "alone": ["혼자 있으니까 무서워…", "어디 갔어요…?", "(훌쩍) 놀아 줘…"]},
    "오리": {"name": "해맑음", "speed": 1.1, "talk": 1.3, "eager": True, "plays": ["dance", "dance"],
           "says": ["오늘 너무 좋다~!", "꽥꽥! 신난다!", "세상은 아름다워~"], "pat": ["꽥! 행복해~", "최고의 하루야!"]},
    "닭": {"name": "수다쟁이", "talk": 1.8, "plays": ["chat", "chat", "chat"],
          "says": ["있잖아 있잖아!", "그거 알아? 어제 말이야…", "꼬꼬댁! 내 말 좀 들어 봐", "근데 근데~"],
          "pat": ["꼬꼬! 좋아좋아!", "더 해 줘 더!"]},
    "개구리": {"name": "활발", "speed": 1.35, "plays": ["tag", "tag", "leap"],
            "says": ["뛰고 싶다!!", "같이 술래잡기 할 사람?", "개굴! 심심해!"], "pat": ["개굴! 신난다!", "더 빨리 쓰다듬어 줘!"]},
    "돼지": {"name": "먹보 · 잠꾸러기", "speed": 0.8, "greedy": 1.4, "sleepy_after_meal": True, "plays": ["nap", "nap"],
           "says": ["꿀꿀… 졸려", "밥 먹고 낮잠 최고", "음냐음냐…"], "pat": ["꿀꿀… 졸려져…", "음냐…"]},
    "도넛": {"name": "다정 · 중재자", "sulk": 0.5, "sorry": 0.9, "peace": True, "peacemaker": True, "plays": ["chat", "boop"],
           "says": ["다들 사이좋게 지내~", "누구 힘든 친구 없어?", "내가 챙겨 줄게!"], "pat": ["너도 쓰다듬어 줄까?", "고마워 ♥"]},
    "버거": {"name": "허세", "sulk": 1.2, "boast": True, "plays": ["dance", "chat"],
           "says": ["내가 제일 멋지지?", "오늘도 완벽한 나", "치즈가 반짝반짝~"], "pat": ["역시 나 멋지지?", "치즈까지 쓰다듬어 줘~"]},
    "식빵": {"name": "소심 · 순둥", "speed": 0.9, "talk": 0.6, "sulk": 0.8, "sorry": 0.8, "peace": True, "plays": ["boop"],
           "says": ["…", "(수줍)", "나… 나도 끼워 줄래?"], "pat": ["(얼굴 빨개짐)", "고, 고마워…"]},
}

# Birds flap on the way down: wings out at both sides. The duck floats down at its ease; the chicken flaps hard,
# puffing, and still comes down faster. gravity: share of the usual pull · cap: fastest fall (px a frame) ·
# beat: frames a wing beat lasts · colours of the wing: outline, body, light
FLAPPERS = {"오리.png": {"gravity": 0.3, "cap": 6.0, "soft": 3.0, "beat": 5, "colours": ("#4A350E", "#FFCC4B", "#FFE68A"),
                         "fold": (211, 166, 53)},
            "닭.png": {"gravity": 0.55, "cap": 10.0, "soft": 7.0, "beat": 2, "colours": ("#4A3036", "#FAF6F0", "#FFFFFF"),
                       "fold": (217, 204, 196)}}
# The chicken struggling on the way down: eyes squeezed > <, red cheeks, cold sweat, a hot head (picked 2026-12-15).
# (x, y, colour) on the 19x19 picture facing right; "flying" drops swap places every beat.
STRAIN_FACE = ([(x, y, "#FAF6F0") for x, y in ((8, 7), (9, 7), (8, 8), (9, 8), (13, 7), (14, 7), (13, 8), (14, 8))]
               + [(x, y, "#28201E") for x, y in ((8, 6), (9, 7), (8, 8), (14, 6), (13, 7), (14, 8))]
               + [(x, y, "#FF8C96") for x, y in ((6, 9), (7, 9), (15, 9), (16, 9))]
               + [(5, 5, "#78C8FF"), (5, 6, "#4696E6")]
               + [(x, y, "#C82832") for x, y in ((7, 1), (8, 1), (11, 1), (12, 1))])
STRAIN_DROPS = ([(17, 2, "#78C8FF"), (17, 3, "#4696E6"), (1, 3, "#78C8FF"), (1, 4, "#4696E6")],
                [(18, 4, "#78C8FF"), (18, 5, "#4696E6"), (0, 5, "#78C8FF"), (0, 6, "#4696E6")])
STEAM = [".gg.", "gwwg", "gwwG", ".GG."]

# The cat's tail, up and swishing (picked 2026-12-16): where the middle of the tail runs in each beat, on the
# 23x23 picture facing right; only the part left of the body (x < 2) is drawn, in a little window of its own.
CAT_TAIL = [[(2, 17), (1, 16), (0, 15), (-1, 14), (-1, 13), (-1, 12), (-1, 11), (0, 10), (1, 9)],
            [(2, 17), (1, 16), (0, 15), (0, 14), (0, 13), (0, 12), (0, 11), (0, 10), (1, 9)],
            [(2, 17), (1, 16), (0, 15), (-1, 14), (-1, 13), (-1, 12), (-1, 11), (0, 10), (1, 9)],
            [(2, 17), (1, 16), (0, 16), (-1, 15), (-2, 14), (-3, 13), (-3, 12), (-3, 11), (-2, 10)]]
CAT_COLOURS = {"A": "#FFFFFF", "B": "#2E3040", "C": "#C6CAD8", "D": "#9EA3B5"}
# the curled tail drawn on the picture, taken off while the tail is up: (x, y) facing right, and what goes there
CAT_TAIL_OFF = ([(x, 15) for x in range(0, 5)] + [(x, y) for y in (16, 17) for x in range(0, 4)]
                + [(0, 18), (1, 18)])
CAT_TAIL_EDGE = [(2, 18, "#FFFFFF"), (3, 18, "#2E3040")]


# the devil's spade tail (behind the one below, left of the frame facing right; x, y of the top-left dot) and the
# little bat wings of the one on top (up while it hops), "O" its dark edge, "e" red
DEVIL_TAILS = [(-4, 10, ["..O...", ".OeO..", "OeeeO.", ".OOO..", "..O...", "..O...", "..OO..", "...OOO"]),
               (-4, 10, ["......", "......", ".O....", "OeO...", "OeeOOO", "OeO...", ".O....", "......"]),
               (-4, 10, ["...O..", "..OeO.", ".OeeeO", "..OOO.", "...O..", "...O..", "...OO.", "....OO"])]
# (every dot of the tail touches the next one side by side, not corner to corner: a corner step would get white
# rim dots on both sides and look broken; its last dot is next to the body's edge)
DEVIL_WINGS = {True: (["O....", "OOO..", "OeeOO", ".OeeO", "..O.O"], ["....O", "..OOO", "OOeeO", "OeeO.", "O.O.."]),
               False: ([".....", "...OO", ".OOeO", "OeeeO", "O.O.O"], [".....", "OO...", "OeOO.", "OeeeO", "O.O.O"])}
DEVIL_INK = {"O": "#331010", "e": "#E82727"}


def devil_tail_cells(beat, lift):
    """{(x, y): colour} of the tail (swishing: beat 0-3) and both wings, the top one lifted by `lift` dots"""
    cells = {}
    x0, y0, art = DEVIL_TAILS[(0, 1, 0, 2)[beat % 4]]
    rows = [(x0, y0, art)]
    left, right = DEVIL_WINGS[lift >= 1]
    rows += [(-3, 5 - lift, left), (14, 5 - lift, right)]
    for x0, y0, art in rows:
        for j, r in enumerate(art):
            for i, ch in enumerate(r):
                if ch in DEVIL_INK:
                    cells[(x0 + i, y0 + j)] = DEVIL_INK[ch]
    return cells


def cat_tail_cells(beat):
    """{(x, y): colour} of one beat of the tail, facing right, only what shows left of the body."""
    path = CAT_TAIL[beat]
    fill = set(path)
    cells = {xy: "D" for xy in fill}
    cells[path[-1]] = "C"
    for x, y in fill:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in fill:
                cells.setdefault((x + dx, y + dy), "B")
    for (x, y), c in list(cells.items()):
        if c == "B":
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cells.setdefault((x + dx, y + dy), "A")
    return {(x, y): CAT_COLOURS[c] for (x, y), c in cells.items() if x < 2}


# The penguin's flippers out at its sides, beating (picked 2026-12-16): when happy, petted, or lifted up (twice as fast)
PENGUIN_FLIPPERS = {"art": (["..AA", ".ABB", "ABCB", "ABCB", "ABB.", ".AA."], [".AA.", "ABBA", "ABCB", "ABCB", ".ABB", "..AA"]),
                    "drop": 3, "colours": ("#11111A", "#546E7A", "#7A96A3")}
# The frog's tongue act (picked 2026-12-16): the far end of the tongue and the fly, outside the frog's own square.
# Cells (x, y) in skin dots facing right, for each picture of 개구리_tongue (0.14 s each).
FROG_PINK, FROG_PINK2, FLY_BODY, FLY_WING = "#F06E8C", "#C84664", "#282832", "#96AFD7"
def frog_reach_cells(k):
    cells = {}
    def fly(x, y, beat):
        art = ["ww.ww", ".wkw.", "..k.."] if beat % 2 else [".....", "wwkww", "..k.."]
        for j, row in enumerate(art):
            for i, ch in enumerate(row):
                if ch != ".":
                    cells[(x + i, y + j)] = FLY_WING if ch == "w" else FLY_BODY
    # the new frog (2026-12): 25 dots wide, its mouth at x 17, rows 17-18
    if k < 12:
        fly(27 + (k % 4 in (1, 2)), 13 - (k % 3), k)
    elif k < 16:
        reach = [4, 8, 11, 5][k - 12]
        for i in range(reach):
            cells[(17 + i, 17)] = FROG_PINK
            cells[(17 + i, 18)] = FROG_PINK2
        cells[(17 + reach, 16)] = cells[(17 + reach, 17)] = FROG_PINK
        if k < 14:
            fly(27, 13, k)
    return {xy: c for xy, c in cells.items() if xy[0] >= 25}

# a little fish tossed up over the head and gulped: how high it is (skin dots above the head) each beat
FISH_ART = [".ff.f", "fffgf", ".ff.f"]
FISH_HIGH = [8, 6, 4, 2, 1, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
FISH_COLOURS = {"f": "#6AB4E8", "g": "#3C82C8"}

WING_UP = ["...AA", "..ABB", ".ABDB", "ABCCB", "ABCBA", ".AA.."]
WING_DOWN = [".AA..", "ABCBA", "ABCCB", ".ABDB", "..ABB", "...AA"]

# What each one says when something happens to it, in its own way (falls back to the plain lines).
# held: picked up · thrown: sent flying · dizzy: a hard landing · cross: thrown too often · eat: a snack
# kick: kicks a ball · catch: catches the frisbee · balloon: floats with a balloon · pop: the balloon pops
LINES = {
    "곰돌이": {"held": ["어부바야? 헤헤", "높다~ 꿀 보인다!"], "thrown": ["으아아 꿀단지가 보인다~!"],
            "dizzy": ["어질어질… 꿀 먹으면 나을 것 같아", "빙글빙글… 배고파졌어"], "cross": ["그만 던져~ 꿀 줄 때까지 삐질 거야!"],
            "eat": ["냠냠… 꿀맛이야!", "우물우물… 행복해~"], "catch": ["잡았다! 간식 아니어도 좋아!"],
            "balloon": ["둥실~ 하늘에 꿀 있나 볼게!"], "pop": ["펑! 깜짝… 배고파졌어"]},
    "고양이": {"held": ["…내려놔.", "흥, 안아 달라고 한 적 없어", "(발버둥)"], "thrown": ["냐앗?!"],
            "land": ["사뿐.", "냥.", "발부터 착지하는 거, 기본이지", "흥, 이 정도쯤이야"],
            "dizzy": ["…방금 건 못 본 걸로 해", "하악…"], "cross": ["하악! 그만해!", "한 번만 더 하면 할퀼 거야"],
            "eat": ["…나쁘지 않네", "(조용히 냠냠)"], "kick": ["톡.", "(앞발로 툭)"], "catch": ["흥, 이 정도야 쉽지", "(사냥 성공)"],
            "balloon": ["…높은 데는 좋아", "흥, 신난 거 아니야"], "pop": ["냐아앗?!", "…놀란 거 아니거든"]},
    "펭귄": {"held": ["와아~ 하늘이다!", "파닥파닥! 나 날고 있어!", "높다 높다~ 신난다!"], "thrown": ["나도 날 수 있었구나~"],
           "dizzy": ["빙글빙글~ 그래도 괜찮아~", "뒤뚱… 어지러워~"], "cross": ["으음… 이제 그만해 줄래~?"],
           "eat": ["생선은 아니지만 맛있어~", "천천히 냠냠~"], "catch": ["오~ 잡았다~"],
           "balloon": ["드디어 날아 본다~", "둥실둥실~ 평화롭다"], "pop": ["펑…! 어, 놀랐다~"]},
    "데빌": {"held": ["히히, 나 잡았다고 좋아하지 마!", "놔! 장난칠 거야~"], "thrown": ["히히히 신난다~!"],
           "dizzy": ["이건 장난 아니잖아…", "복수할 거야… 어질"], "cross": ["너 두고 봐! 장난 폭탄이다!"],
           "eat": ["히히, 몰래 먹는 게 제일 맛있어", "냠! 다 내 거~"], "kick": ["슛~! 맞아라!", "히히, 받아 봐!"],
           "catch": ["히히, 내 거다!"], "balloon": ["위에서 장난칠 데 찾는 중~"], "pop": ["펑! …내가 터뜨린 거 아니야"]},
    "토끼": {"held": ["히익… 무서워…", "꼬옥 잡아 줘…"], "thrown": ["꺄아아악!!"],
           "dizzy": ["(훌쩍) 무서웠어…", "어지러워… 안아 줘…"], "cross": ["흑… 던지지 마… 진짜 무서워"],
           "eat": ["오물오물… 맛있다", "당근은 아니지만 좋아!"], "catch": ["잡았어! 나 잘했지?"],
           "balloon": ["높아… 그래도 손 꼭 잡을게", "무, 무섭지만 신나!"], "pop": ["히익?! 깜짝이야 ㅠㅠ"]},
    "오리": {"held": ["꽥! 하늘이다~", "높이높이 신난다!"], "thrown": ["꽥꽥~ 날아간다~!"],
           "flap": ["파닥파닥~ 사뿐히 내려갈게!", "꽥! 날개 펴기~", "파닥파닥… 천천히~"],
           "softland": ["사뿐~ 꽥.", "여유롭게 착지~", "꽥! 바람 타는 거 재밌다~"],
           "dizzy": ["꽥… 그래도 재밌었어!", "빙글빙글~ 한 번 더?"], "cross": ["꽥! 이제 그만~ 어지러워!"],
           "eat": ["꽥! 맛있다~!", "세상에서 제일 맛있어!"], "kick": ["꽥! 슛~!"], "catch": ["꽥꽥! 잡았다~!"],
           "balloon": ["꽥! 진짜 날고 있어~!"], "pop": ["꽥?! 깜짝이야~ 헤헤"]},
    "닭": {"held": ["꼬꼬! 어디 가? 어디 가는데?", "높다! 근데 있잖아~"], "thrown": ["꼬끼오오오~!"],
          "flap": ["헥헥… 파닥파닥!!", "꼬, 꼬꼬… 날개 아파!", "파닥파닥파닥! 힘들어~"],
          "softland": ["헥헥… 살았다…", "휴우… 다리 후들후들", "꼬꼬… 다시는 안 날 거야"],
          "dizzy": ["꼬… 꼬… 별이 보여", "어지러워! 근데 들어 봐~"], "cross": ["꼬꼬댁! 그만 던져! 다 말할 거야!"],
          "eat": ["꼬꼬! 맛있어! 근데 있잖아~", "냠냠! 이거 어디서 났어?"], "catch": ["꼬꼬! 봤어? 봤어?"],
          "balloon": ["날았다! 나 날고 있어! 다들 봐!"], "pop": ["꼬끼오?! 깜짝이야!"]},
    "개구리": {"held": ["개굴! 더 높이!", "점프보다 높다!"], "thrown": ["개굴~ 최고 기록이다!"],
            "dizzy": ["개굴… 너무 멀리 뛰었다", "빙글… 그래도 신나!"], "cross": ["개굴! 이제 내가 뛸 거야!"],
            "eat": ["개굴! 냠!", "맛있다! 힘이 난다!"], "kick": ["개굴! 슛!", "점프 슛~!"], "catch": ["점프 캐치! 개굴!"],
            "balloon": ["개굴! 점프보다 높다~!"], "pop": ["개굴?! 깜짝이야!"]},
    "돼지": {"held": ["꿀꿀… 자는데…", "음냐… 어디 가?"], "thrown": ["꿀꾸울~!"],
           "dizzy": ["꿀… 어지러워… 잘래", "음냐… 빙글빙글"], "cross": ["꿀꿀! 자게 둬!"],
           "eat": ["꿀꿀! 맛있다~", "냠냠… 이제 졸려"], "catch": ["꿀꿀… 잡았다… 이제 자도 돼?"],
           "balloon": ["둥실… 구름 침대 같아…"], "pop": ["꿀?! …깼잖아"]},
    "도넛": {"held": ["앗, 나 부서지면 안 돼~", "살살 들어 줘~"], "thrown": ["으앗~ 굴러간다~!"],
           "dizzy": ["괜찮아, 괜찮아… 조금 어지럽네", "다들 다친 데 없지?"], "cross": ["이제 그만~ 다들 사이좋게 놀자!"],
           "catch": ["잡았다! 다 같이 놀자~"], "balloon": ["다들 같이 타면 좋겠다~"], "pop": ["앗! 다들 괜찮아?"]},
    "버거": {"held": ["역시 내가 인기 많지?", "치즈 떨어진다~ 조심!"], "thrown": ["멋지게 날아가는 나~!"],
           "dizzy": ["양상추 다 흐트러졌어…", "멋진 모습 아니었지?"], "cross": ["내 완벽한 모양 망가진다고!"],
           "catch": ["봤어? 완벽한 캐치!"], "balloon": ["하늘 위의 나, 멋지지?"], "pop": ["으악! …방금 건 안 본 걸로 해"]},
    "식빵": {"held": ["(얼굴 빨개짐)", "저, 저 내려 주세요…"], "thrown": ["으, 으앗…!"],
           "dizzy": ["(빵가루 흩날림)", "어, 어지러워요…"], "cross": ["저… 이제 그만 던져 주세요…"],
           "catch": ["자, 잡았어요…!"], "balloon": ["(조용히 둥실)", "노, 높아요…"], "pop": ["히익…!"]},
}

# everyday talk: what was said -> a topic; each pet answers by its own state and nature
TALK_TOPICS = [
    ("sleep", r"(왜|벌써|지금|혹시|너|너네|다들|또)?\s*(자니|자\?|자요\?|자고\s*있|잠\s*자\?|졸려\?|졸리|잠\s*와\?|잠\s*오)"),
    ("hungry", r"배\s*고프|배고파\?|배\s*고파\?|밥\s*(먹었|은\s*먹|먹었)|뭐\s*먹(고\s*싶|을래)|배\s*불러\?"),
    ("bored", r"심심(해|하니|하지)?\?|안\s*심심|뭐\s*하고\s*놀|놀고\s*싶|놀래\?"),
    ("play", r"놀자|놀아\s*줘|놀아줘|같이\s*놀"),
    ("feel", r"기분\s*(어때|좋아|괜찮|이\s*어때)|괜찮아\?|행복해\?|잘\s*지냈|어떻게\s*지내|오늘\s*(어땠|어때)"),
    ("morning", r"좋은\s*아침|굿\s*모닝|good\s*morning|일어났(어|니)|잘\s*잤(어|니)"),
    ("night", r"굿\s*나잇|good\s*night|(나|이제)\s*잘게|자러\s*갈게|먼저\s*잘게"),
    ("home", r"다녀왔|퇴근했|나\s*왔어|집\s*왔|돌아왔|나\s*왔다"),
    ("leave", r"다녀올게|갔다\s*올게|나갔다\s*올게|출근|학교\s*갈게|나\s*갈게|나갈게"),
    ("tired", r"힘들|피곤|지쳤|지친다|우울|슬퍼|속상|짜증|울고\s*싶|외로|스트레스"),
    ("missed", r"보고\s*싶었|그리웠|보고싶었"),
    ("fight", r"싸우지\s*마|싸웠(어|니)|왜\s*싸|사이\s*좋게|화해했"),
    ("likes", r"뭐\s*좋아해|좋아하는\s*(거|것|게|음식)|취미"),
    ("praise", r"잘했어|잘\s*했어|수고했|고생했|대견|기특"),
    ("laugh", r"ㅋㅋ|ㅎㅎ|하하|웃겨|재밌어"),
    ("cold", r"(나\s*)?(추워|춥다|추운)"),
    ("hot", r"(나\s*)?(더워|덥다|더운)"),
    ("love", r"나\s*좋아해\?|나\s*사랑해\?|나\s*좋아\?|날\s*좋아"),
]
TALK_ALL = r"^(너네|너희|얘들아|애들아|다들|모두|여러분|친구들)"

TALK = {
    "sleep_yes": {"_": ["졸려서요… 음냐", "쿨쿨… 5분만…", "꿈에서 놀고 있었어요"],
                  "돼지": ["음냐… 배불러서…", "꿀꿀… 밥 먹고 자는 게 최고야"],
                  "고양이": ["낮잠은 내 일이야", "…깨우지 마"],
                  "펭귄": ["느긋하게 자는 중~", "스르르…"],
                  "토끼": ["혼자 자면 무서워서… 같이 자요", "(꼬옥) 졸려…"],
                  "닭": ["꼬… 꼬… 쿨쿨", "안 잤어! …조금 잤어"],
                  "데빌": ["자는 척한 거야, 히히", "쉿, 장난 준비 중이야"]},
    "sleep_no": {"_": ["안 자는데요?", "눈 말똥말똥해요!", "아직 안 졸려요~"],
                 "고양이": ["안 자거든?", "눈 감고 생각한 거야"],
                 "닭": ["나는 안 자! 근데 있잖아~", "자긴 누가 자! 꼬꼬댁!"],
                 "개구리": ["잠이 안 와! 뛰고 싶어!", "개굴! 쌩쌩해!"],
                 "데빌": ["자는 척하면 놀래 줄 수 있는데~", "안 자지롱~"],
                 "돼지": ["아직… 근데 곧 잘 것 같아", "밥 먹으면 잘 거야"],
                 "오리": ["안 자요! 오늘 너무 신나서!", "꽥! 쌩쌩해요!"]},
    "hungry": {"_": ["조금 배고파요", "간식 주면 좋겠다~", "아까 먹어서 괜찮아요!"],
               "곰돌이": ["완전 배고파! 꿀 있어?", "배에서 꼬르륵 소리 나…"],
               "돼지": ["언제나 배고파! 꿀꿀", "밥! 밥! 간식도!"],
               "고양이": ["흥, 츄르 주면 생각해 볼게", "…조금"],
               "펭귄": ["생선 있으면 먹을래~", "천천히 먹어도 돼~"],
               "도넛": ["나는 괜찮아, 친구들 먼저 줘!", "다들 밥은 먹었어?"],
               "버거": ["내가 버거인데 뭘 먹어? 히히", "치즈 추가해 주면 먹을래"],
               "식빵": ["…조, 조금", "(꼬르륵) …들었어?"]},
    "hungry_eat": {"_": ["지금 먹는 중이에요! 냠냠", "냠냠… 맛있어요!"]},
    "bored": {"_": ["조금 심심해요… 놀아 줄래요?", "같이 놀아요!", "괜찮아요, 친구들이랑 놀고 있었어요"],
              "개구리": ["너무 심심해! 술래잡기 하자!", "뛰어놀자 개굴!"],
              "고양이": ["심심한 거 아니거든? …조금만 놀아 줘", "(꼬리 살랑)"],
              "닭": ["심심하면 내 얘기 들어 볼래?", "수다 떨자!"],
              "데빌": ["심심하면 장난쳐야지~ 히히", "누구 놀릴까?"],
              "펭귄": ["심심해도 좋아~ 평화롭잖아", "멍때리는 중~"],
              "돼지": ["심심하면 자면 돼~", "간식 먹으면 안 심심해!"]},
    "play": {"_": ["좋아요! 놀자~!", "와아 신난다!", "뭐 하고 놀까요?"],
             "고양이": ["…조금만 놀아 줄게", "흥, 심심했던 건 아니야"], "개구리": ["술래잡기! 술래잡기!", "개굴! 신난다!"],
             "데빌": ["히히, 장난 준비 완료!"], "돼지": ["놀고… 간식 먹고… 자자"], "펭귄": ["천천히 놀자~"],
             "식빵": ["나, 나도 껴 줘…"], "닭": ["놀자 놀자! 근데 있잖아~"]},
    "feel_good": {"_": ["완전 좋아요!", "오늘 행복해요~", "기분 최고예요!"],
                  "고양이": ["나쁘지 않아", "흥, 좋은 편이야"], "오리": ["세상에서 제일 행복해요~!", "꽥꽥! 최고!"],
                  "버거": ["완벽해! 나처럼", "오늘도 멋진 하루야"], "식빵": ["(배시시) 좋아요…"]},
    "feel_ok": {"_": ["그냥 그래요~", "괜찮아요!", "음… 보통이에요"],
                "펭귄": ["평화로워~", "느긋해~"], "닭": ["괜찮아! 근데 들어 봐, 아까~"]},
    "feel_sulk": {"_": ["흥… 쟤 때문에 기분 별로야", "지금 삐졌어요…", "말 걸지 마… 아니 걸어도 돼"]},
    "feel_sleepy": {"_": ["졸려요…", "음냐… 좋아요…"]},
    "morning": {"_": ["좋은 아침이에요~!", "잘 잤어요? 저도 잘 잤어요!", "으아~ 일어났다!"],
                "돼지": ["5분만 더…", "음냐… 아침이야?"], "닭": ["꼬끼오~!! 아침이다!", "일찍 일어났지롱!"],
                "고양이": ["…벌써 아침이야?", "흥, 좀 더 잘래"], "오리": ["오늘도 좋은 하루 될 거예요!", "꽥! 굿모닝!"]},
    "night": {"_": ["잘 자요~ 좋은 꿈 꿔요", "내일 또 봐요!", "푹 자요~"],
              "토끼": ["가지 마… 아, 잘 자요…", "꿈에서 만나요"], "고양이": ["흥, 잘 자", "…내일 일찍 와"],
              "데빌": ["꿈에 나타날 거야~ 히히", "잘 자, 장난은 내일 칠게"], "도넛": ["오늘도 고생했어요 ♥", "푹 쉬어요~"]},
    "home": {"_": ["왔다~! 보고 싶었어요!", "어서 와요!", "오늘도 수고했어요!"],
             "토끼": ["왔구나! 혼자 무서웠어…", "(달려가서 꼬옥)"], "고양이": ["…늦었네", "흥, 기다린 거 아니야"],
             "개구리": ["왔다왔다! 놀자!", "개굴개굴! 반가워!"], "곰돌이": ["어서 와~ 간식 사 왔어?", "왔다! 꼬옥 안아 줘"],
             "닭": ["왔어? 오늘 무슨 일 있었는지 다 말해 줘!", "꼬꼬! 기다렸어!"],
             "도넛": ["오늘 하루 고생했어요 ♥", "힘들었지? 쉬어요~"]},
    "leave": {"_": ["잘 다녀와요!", "빨리 와요~", "기다릴게요!"],
              "토끼": ["가, 가는 거야…? 빨리 와…", "(훌쩍) 기다릴게"], "고양이": ["흥, 가든지", "…빨리 와"],
              "데빌": ["없는 동안 장난쳐야지~", "잘 다녀와, 히히"], "곰돌이": ["올 때 간식!", "잘 다녀와~"]},
    "tired": {"_": ["토닥토닥… 고생 많았어요", "제가 옆에 있을게요", "힘내요! 응원해요 ♥"],
              "도넛": ["많이 힘들었구나… 내가 꼭 안아 줄게", "오늘은 푹 쉬어요. 다 괜찮을 거예요"],
              "고양이": ["…특별히 옆에 있어 줄게", "(슬쩍 기댐)"], "펭귄": ["천천히 해도 괜찮아~", "쉬엄쉬엄해요~"],
              "데빌": ["누가 괴롭혔어? 내가 혼내 줄게!", "장난 안 칠게… 오늘만"],
              "곰돌이": ["꿀 먹으면 힘날 거야", "포근하게 안아 줄게"], "식빵": ["(옆에 조용히 앉음)", "저, 저도 응원해요…"]},
    "missed": {"_": ["저도 보고 싶었어요!", "헤헤, 저도요 ♥", "계속 기다렸어요"],
               "고양이": ["…나도 조금", "흥, 나는 안 보고 싶었거든"], "토끼": ["나도 엄청 보고 싶었어!", "이제 어디 가지 마…"]},
    "fight_sulk": {"_": ["쟤가 먼저 그랬어!", "흥, 내 잘못 아니야", "…알았어, 화해할게"]},
    "fight_no": {"_": ["안 싸웠는데요?", "우리 사이좋아요!", "싸우긴요~ 놀고 있었어요"],
                 "데빌": ["싸운 거 아니야, 장난이야~", "히히, 들켰다"], "도넛": ["걱정 마요, 내가 다 화해시켰어요"]},
    "likes": {"_": ["주인님이 제일 좋아요!", "같이 노는 거 좋아해요"],
              "곰돌이": ["꿀! 그리고 친구들!"], "고양이": ["낮잠이랑… 상자"], "펭귄": ["생선이랑 느긋한 시간"],
              "데빌": ["장난치기! 히히"], "토끼": ["당근이랑 쓰다듬어 주는 거"], "오리": ["물놀이! 그리고 다 좋아!"],
              "닭": ["수다 떨기! 너도 좋아해?"], "개구리": ["뛰기! 술래잡기!"], "돼지": ["먹기랑 자기!"],
              "도넛": ["친구들 챙겨 주는 거"], "버거": ["거울 보기! 나 멋지잖아"], "식빵": ["조용한 곳… 그리고 너"]},
    "praise": {"_": ["헤헤, 칭찬 좋아요~", "저 잘했죠?", "더 열심히 할게요!"],
               "고양이": ["당연하지", "…흥, 기분 좋네"], "버거": ["역시 알아보는구나!", "내가 원래 대단하지"],
               "식빵": ["(얼굴 빨개짐)", "고, 고마워요…"]},
    "laugh": {"_": ["헤헤헤", "키득키득", "저도 웃겨요!"], "데빌": ["히히히! 재밌지?"], "식빵": ["(살짝 웃음)"],
              "닭": ["꼬꼬꼬꼬! 웃겨!"], "오리": ["꽥꽥꽥! 웃겨요~"]},
    "cold": {"_": ["추워요? 제가 꼭 붙어 있을게요", "따뜻하게 입어요!"], "펭귄": ["나는 추운 게 좋은데~"],
             "곰돌이": ["내 털 빌려줄게!"]},
    "hot": {"_": ["저도 더워요… 헥헥", "시원한 거 마셔요!"], "펭귄": ["녹을 것 같아…", "에어컨 틀어 줘…"],
            "돼지": ["더우면 진흙 목욕이지!"]},
    "love": {"_": ["당연하죠! 제일 좋아요 ♥", "엄청 좋아해요!", "세상에서 제일 좋아요!"],
             "고양이": ["…말 안 해도 알잖아", "흥, 조금 좋아해"], "식빵": ["(끄덕끄덕) …응"], "데빌": ["히히, 비밀이야~ …좋아해"]},
}
TALK_MOOD = {"play": "party", "sleep_yes": "sleepy", "feel_sulk": "angry", "feel_sleepy": "sleepy", "fight_sulk": "angry",
             "tired": "love", "missed": "love", "love": "love", "praise": "happy", "home": "party", "laugh": "happy",
             "leave": "cry", "night": "sleepy", "hungry_eat": "eat", "cold": "cry", "hot": "cry"}


def talk_topic(text):
    """Everyday talk -> (topic, everyone?, name) or None. Names: '토끼야 배고파?'."""
    t = text.strip().lower()
    everyone = bool(re.match(TALK_ALL, t))
    t2 = re.sub(TALK_ALL + r"\s*", "", t)
    name = None
    m = re.match(r"^(\S+?)(?:야|아|이|님)?[,\s]+", t2)
    if m and m.group(1) in PERSONA:
        name, t2 = m.group(1), t2[m.end():]
    for topic, pat in TALK_TOPICS:
        if re.search(pat, t2):
            return topic, everyone, name
    return None


def talk_line(pet, topic, avoid=()):
    """What this pet says to that, given what it is doing."""
    name = pet.skin_name[:-4] if pet.skin_name else ""
    sleepy = pet.mood() == "sleepy" or pet.pause >= 300 and pet.local_mood == "sleepy"
    if topic == "sleep":
        topic = "sleep_yes" if sleepy else "sleep_no"
    elif topic == "hungry" and pet.state == "eat":
        topic = "hungry_eat"
    elif topic == "feel":
        topic = ("feel_sulk" if pet.sulk else "feel_sleepy" if sleepy
                 else "feel_good" if heart_level(pet.hearts()) >= 2 or pet.mood() in ("happy", "party", "love", "star")
                 else "feel_ok")
    elif topic == "fight":
        topic = "fight_sulk" if pet.sulk else "fight_no"
    lines = TALK[topic].get(name) or TALK[topic]["_"]
    if name in TALK[topic] and random.random() < 0.25:
        lines = TALK[topic]["_"]  # now and then the plain answer
    fresh = [x for x in lines if x not in avoid] or [x for x in TALK[topic]["_"] if x not in avoid] or lines
    return TALK_MOOD.get(topic, "happy"), random.choice(fresh)


HEARTS = [10, 30, 70, 150]  # points for each heart of friendship


# Level: Claude Code work (the mod's xp) plus time together on the desktop, so it grows without Claude Code too.
# tuned so about 6 hours a day at the computer, with a little play, reaches level 20 (1444 XP) in 3 days
DESK_XP = {"pat": 3, "snack": 5, "ball": 5, "errand": 3, "hello": 40, "time": 1}  # time: each minute someone is there; focus: 1 a minute


def level_of(xp):
    return int(math.sqrt(max(0, xp) / 4)) + 1


def xp_for(level):
    return (level - 1) * (level - 1) * 4


# first run: three cards, then five things to try (each worth GUIDE_XP)
GUIDE_MISSIONS = [("pat", "뭉치 쓰다듬기 (클릭)"), ("snack", "간식 주기 (우클릭)"), ("talk", "말 걸기"),
                  ("outfit", "옷 입혀 보기 (우클릭 → 옷장)"), ("friend", "친구 한 명 부르기")]
GUIDE_XP = 10
# today's play: only playing with Munchi (the person asked: no focus or timers, nothing that feels like a duty)
DAILY_PLAY = {"pat": ("쓰다듬기", 3, 5), "snack": ("간식 주기", 1, 3), "ball": ("공 던져 주기", 1, 3),
              "dance": ("춤추게 하기", 1, 2), "follow": ("따라오게 하기", 1, 2), "outfit": ("옷 갈아입히기", 1, 1),
              "friend": ("친구 부르기", 1, 2), "party": ("파티 열기", 1, 1), "sleep": ("재우기", 1, 1)}
DAILY_XP, DAILY_BONUS = 15, 30


def read_time(text):
    """Seconds a bubble needs to be read: a little for each letter, never more than 9."""
    letters = len(re.sub(r"\s", "", str(text)))
    return min(9.0, 1.0 + letters * 0.07)


def heart_level(points):
    return sum(1 for need in HEARTS if points >= need)


def hearts_text(points):
    lv = heart_level(points)
    return "♥" * lv + "♡" * (len(HEARTS) - lv)


def josa(word, with_final, without_final):
    """이/가, 와/과…: which one follows this word."""
    if not word:
        return without_final
    c = ord(word[-1]) - 0xAC00
    return with_final if 0 <= c <= 11171 and c % 28 else without_final


PAT_WORDS = [["헤헤", "좋아요~", "♥", "더 쓰다듬어 줘"],
             ["헤헤", "좋아요~", "손 따뜻해요~"],
             ["기분 최고!", "손 따뜻해요~", "헤헤, 또 해 줘"],
             ["제일 좋아!", "계속 같이 있자", "♥ 행복해~"],
             ["우리 평생 친구야 ♥", "사랑해요!", "세상에서 제일 좋아!"]]


def season_today(now=None, birthday=None):
    """Today's special day, if any: {"cap": hat to wear or None, "id": ..., "greet": what to say}."""
    lt = time.localtime(now)
    md = (lt.tm_mon, lt.tm_mday)
    if birthday and f"{md[0]:02d}-{md[1]:02d}" == birthday:
        return {"id": "birthday", "cap": "party", "greet": "생일 축하해요!! 🎂 오늘은 주인공이에요!"}
    if (12, 20) <= md <= (12, 26):
        return {"id": "christmas", "cap": "santa",
                "greet": "메리 크리스마스! 🎄" if md in ((12, 24), (12, 25)) else "크리스마스가 다가와요~ 🎅"}
    if (10, 25) <= md <= (10, 31):
        return {"id": "halloween", "cap": "witch", "greet": "트릭 오어 트릿! 🎃" if md == (10, 31) else "할로윈 주간이에요~ 🎃"}
    if md <= (1, 3):
        return {"id": "newyear", "cap": "party", "greet": "새해 복 많이 받으세요! 올해도 잘 부탁해요 ✨"}
    if md == (2, 14):
        return {"id": "valentine", "cap": None, "greet": "오늘은 발렌타인데이! 초콜릿 대신 하트 받아요 ♥"}
    if md == (4, 1):
        return {"id": "aprilfools", "cap": None, "greet": "사실 저 오늘부터 고양이예요. …농담! 만우절이에요 헤헤"}
    if md == (5, 5):
        return {"id": "childrensday", "cap": "party", "greet": "어린이날이다! 오늘은 다 같이 신나게 놀아요!"}
    return None


def weather_now(lat, lon):
    r = get_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                 "&current=temperature_2m,weather_code&timezone=auto")
    return r["current"]["weather_code"], r["current"]["temperature_2m"]


def weather_kind(code, temp):
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
        return "rain"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if temp >= 29:
        return "hot"
    if temp <= 0:
        return "cold"
    return None


# ---------- the wardrobe and its clothes ----------
# Pictures in the CazBee way: an outline in a deep shade of the thing's own colour, a darker
# side bottom-right, a glint top-left, and a white ring round the outside. Clothes are placed
# from where each skin's head, eyes and neck are (the "wear" spots in its .json).

CLOSET_COLORS = {'a': '#FFFFFF', 'b': '#4A2A17', 'c': '#F0B880', 'd': '#9C6136', 'e': '#D9995E', 'f': '#B0703F', 'g': '#8A5430', 'h': '#E6AD75', 'i': '#C27D48', 'j': '#7A4524', 'k': '#C98850', 'l': '#F4C542', 'm': '#1E120C', 'n': '#4A3020', 'o': '#3B2618', 'p': '#2C1C12', 'q': '#C9B28A', 'r': '#8A2F52', 's': '#1C2557', 't': '#7A5A12', 'u': '#FFD6E5', 'v': '#B5C4F5', 'w': '#FFF2B0', 'x': '#D45F8A', 'y': '#4A63C9', 'z': '#E0B030', 'A': '#D94A4A', 'B': '#6B4A30'}
CLOSET_ART = {
    "closed": [
        "................................",
        "...........aaaaaaaaaa...........",
        "..........abbbbbbbbbba..........",
        "....aaaaaaabbbbbbbbbbaaaaaaa....",
        "...abbbbbbbbbbbbbbbbbbbbbbbba...",
        "...abccddddddddddddddddddddba...",
        "...abbbbbbbbbbbbbbbbbbbbbbbba...",
        "....abbbbbbbbbbbbbbbbbbbbbba....",
        "....abeefffffffffffffffffgba....",
        "....abfbbbbbbbbbbbbbbbbbbgba....",
        "....abfbhhiiiidbbhhiiiidbgba....",
        "....abfbijjjjjdbbijjjjjdbgba....",
        "....abfbijkkdjdbbijkkdjdbgba....",
        "....abfbijffdjdbbijffdjdbgba....",
        "....abfbijffdjdbbijffdjdbgba....",
        "....abfbijdddjdbbijdddjdbgba....",
        "....abfbijjjjjdbbijjjjjdbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbijjjjjdbbijjjjjdbgba....",
        "....abfbijkkdjlbbljkkdjdbgba....",
        "....abfbijffdjdbbijffdjdbgba....",
        "....abfbijffdjdbbijffdjdbgba....",
        "....abfbijdddjdbbijdddjdbgba....",
        "....abfbijjjjjdbbijjjjjdbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbiiiiiidbbiiiiiidbgba....",
        "....abfbdddddddbbdddddddbgba....",
        "....abfbbbbbbbbbbbbbbbbbbgba....",
        "....abggggggggggggggggggggba....",
        "....abbbbbbbbbbbbbbbbbbbbbba....",
        ".....abbbaaaaaaaaaaaaaabbba.....",
        ".....abbba............abbba.....",
        "......aaa..............aaa......",
        "................................",
    ],
    "open": [
        "................................",
        "...........aaaaaaaaaa...........",
        "..........abbbbbbbbbba..........",
        "....aaaaaaabbbbbbbbbbaaaaaaa....",
        "...abbbbbbbbbbbbbbbbbbbbbbbba...",
        "...abccddddddddddddddddddddba...",
        "...abbbbbbbbbbbbbbbbbbbbbbbba...",
        "....abbbbbbbbbbbbbbbbbbbbbba....",
        "..aaabeefffffffffffffffffgbaaa..",
        ".abbbbfmmmmmmmmmmmmmmmmmmgbbbba.",
        ".abhhbfmnnooooooooooooopmgbhhba.",
        ".abidbfmqqqqqqqqqqqqqqqqmgbidba.",
        ".abidbfmoooqooooqooooqopmgbidba.",
        ".abidbfmorrrrrssssstttttmgbidba.",
        ".abidbfmooruroosvsootwtpmgbidba.",
        ".abidbfmooruroosvsootwtpmgbidba.",
        ".abidbfmoorxroosysootztpmgbidba.",
        ".abidbfmoorxroosysootztpmgbidba.",
        ".abidbfmoorrroosssootttpmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abidbfmooAAooooooooAAopmgbidba.",
        ".abidbfmBBBBBBBBBBBBBBBBmgbidba.",
        ".abidbfmooooooooooooooopmgbidba.",
        ".abddbfmppppppppppppppppmgbddba.",
        ".abbbbfmmmmmmmmmmmmmmmmmmgbbbba.",
        "..aaabggggggggggggggggggggbaaa..",
        "....abbbbbbbbbbbbbbbbbbbbbba....",
        ".....abbbaaaaaaaaaaaaaabbba.....",
        ".....abbba............abbba.....",
        "......aaa..............aaa......",
        "................................",
    ],
}


def _rect(x0, y0, w, h):
    return {(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)}


def _shade(mask, out, base, shade, hi):
    px = {}
    for (x, y) in mask:
        if any((x + a, y + b) not in mask for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            px[(x, y)] = out
        elif (x + 2, y) not in mask or (x, y + 2) not in mask or (x + 1, y + 1) not in mask:
            px[(x, y)] = shade
        else:
            px[(x, y)] = base
    for q in sorted((q for q in mask if px[q] != out), key=lambda q: (q[1], q[0]))[:2]:
        px[q] = hi
    return px


def _rows(rows, pal, dx, dy):
    return {(dx + i, dy + j): pal[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in pal}


def wear_ribbon(a):
    hx, hy = a["head"]
    return _rows([".oo...oo.", "ohbo.ohbo", "obbsokbso", "obso.obso", ".oo...oo."],
                 {"o": "#8A2F52", "b": "#F28BB0", "s": "#D45F8A", "h": "#FFD6E5", "k": "#B8406E"},
                 hx + max(0, a["head_w"] // 2 - 7), hy - 3)


def wear_flower(a):
    hx, hy = a["head"]
    return _rows(["..o..", ".opo.", "opcpo", ".opo.", "..o.."], {"o": "#C2577A", "p": "#FFB3CF", "c": "#FFD84A"},
                 hx - a["head_w"] // 2, hy - 1)


def wear_beanie(a):
    hx, hy = a["head"]
    w = a["head_w"]
    m = {(hx - ww // 2 + i, hy - 3 + j) for j, ww in enumerate([w - 6, w - 2, w]) for i in range(ww)}
    px = _shade(m, "#5C1A22", "#D94A4A", "#A8323A", "#F28080")
    for i in range(w + 2):  # ribbed band
        x = hx - (w + 2) // 2 + i
        px[(x, hy)] = "#5C1A22" if i in (0, w + 1) else ("#F2ECE4" if i % 2 else "#D8CFC4")
        px[(x, hy + 1)] = "#5C1A22"
    for q in [(hx - 1, hy - 5), (hx, hy - 5), (hx - 2, hy - 4), (hx + 1, hy - 4)]:
        px[q] = "#8A7A5A"
    px[(hx - 1, hy - 4)], px[(hx, hy - 4)] = "#FFFFFF", "#FFF4D8"
    return px


def wear_scarf(a):
    nx, ny = a["neck"]
    w = a["neck_w"]
    px = _shade(_rect(nx - w // 2, ny, w, 3) | _rect(nx + w // 2 - 4, ny + 3, 3, 3), "#1F4D3A", "#3FA36B", "#2C7A50", "#7FD6A0")
    for q in list(px):
        if px[q] != "#1F4D3A" and (q[0] + q[1]) % 4 == 0:
            px[q] = "#F2ECE4"
    return px


def wear_glasses(a):
    px = {}
    (lx, ly), (rx, ry) = a["eyes"]
    for cx, cy in ((lx, ly), (rx, ry)):
        x0, y0 = round(cx - 1.5), round(cy - 1.5)
        for i in range(4):
            for j in range(4):
                if (i in (0, 3)) != (j in (0, 3)):
                    px[(x0 + i, y0 + j)] = "#2B1D1D"
        px[(x0 + 2, y0 + 1)] = "#FFFFFF"
    for x in range(round(lx + 2.5), round(rx - 1.5)):
        px[(x, round(ly - 0.5))] = "#2B1D1D"
    return px


def wear_bowtie(a):
    nx, ny = a["neck"]
    if a.get("tie") == "small":  # little birds: a tie their own size
        return _rows(["oo.oo", "obkho", "oo.oo"], {"o": "#1C2557", "b": "#4A63C9", "k": "#1C2557", "h": "#8FA3EE"}, nx - 2, ny)
    return _rows(["oo...oo", "obbobho", "obsksbo", "osbobso", "oo...oo"],
                 {"o": "#1C2557", "b": "#4A63C9", "s": "#33479B", "k": "#1C2557", "h": "#8FA3EE"}, nx - 3, ny - 1)


def wear_gradcap(a):
    hx, hy = a["head"]
    w = a["head_w"]
    px = _shade(_rect(hx - w // 2 - 1, hy - 4, w + 2, 2), "#15151C", "#3A3A48", "#2A2A33", "#5A5A6E")
    px.update(_shade(_rect(hx - w // 2 + 2, hy - 2, w - 4, 3), "#15151C", "#2A2A33", "#22222A", "#3A3A48"))
    px[(hx, hy - 4)] = "#F4C542"
    for j in range(4):
        px[(hx + w // 2 - 1 + (1 if j else 0), hy - 3 + j)] = "#F4C542" if j < 3 else "#D39A2A"
    return px


def wear_crown(a):
    hx, hy = a["head"]
    return _rows(["o..o..o..", "oo.oho.oo", "obhobboso", "obbbrbbso", "osbbbbsso", "ooooooooo"],
                 {"o": "#7A4A12", "b": "#F4C542", "s": "#D39A2A", "h": "#FFF2B0", "r": "#E5485F"}, hx - 4, hy - 5)


def wear_collar(a):
    nx, ny = a["neck"]
    w = a["neck_w"]
    px = _shade(_rect(nx - w // 2 - 1, ny + 1, w + 2, 2), "#5E1414", "#C0392B", "#8F2222", "#E86A5C")
    for i in range(w + 2):  # ermine trim
        px[(nx - (w + 2) // 2 + i, ny)] = "#2B1D1D" if i % 3 == 1 else ("#FFFFFF" if i % 2 else "#E8E4EE")
    px[(nx, ny + 1)], px[(nx - 1, ny + 1)] = "#F4C542", "#D39A2A"
    return px


def wear_starpin(a):
    hx, hy = a["head"]
    return _rows(["..o..", ".obo.", "obhbo", ".obo.", ".o.o."], {"o": "#A06A12", "b": "#F4C542", "h": "#FFF2B0"},
                 hx + max(0, a["head_w"] // 2 - 4), hy - 2)


def _collar(a, out, base, shade, hi, trim=None, dots=None):
    nx, ny = a["neck"]
    w = a["neck_w"]
    px = _shade(_rect(nx - w // 2 - 1, ny + 1, w + 2, 2), out, base, shade, hi)
    for i in range(w + 2):
        px[(nx - (w + 2) // 2 + i, ny)] = trim[i % len(trim)] if trim else out
    if dots:
        for i in range(1, w, 3):
            px[(nx - w // 2 + i, ny + 1)] = dots
    return px


def wear_starcape(a):
    return _collar(a, "#2E1957", "#7B4FC9", "#5A35A0", "#B08AF0", trim=["#F4C542", "#D39A2A"], dots="#FFF2B0")


def wear_chefhat(a):
    hx, hy = a["head"]
    w = a["head_w"]
    m = {(hx - ww // 2 + i, hy - 7 + j) for j, ww in enumerate([w - 8, w - 3, w - 2, w - 2, w - 4]) for i in range(max(2, ww))}
    m |= _rect(hx - (w - 4) // 2, hy - 2, w - 4, 3)
    px = _shade(m, "#8C8C99", "#FFFFFF", "#E2E2EA", "#FFFFFF")
    for i in range(w - 4):
        px[(hx - (w - 4) // 2 + i, hy - 2)] = "#8C8C99" if i in (0, w - 5) else "#D8D8E2"
    return px


def wear_kerchief(a):
    nx, ny = a["neck"]
    w = a["neck_w"]
    m = set()
    for j, ww in enumerate([w, w - 4, w - 8, w - 12]):
        if ww >= 2:
            m |= {(nx - ww // 2 + i, ny + j) for i in range(ww)}
    px = _shade(m, "#6B1010", "#E5484D", "#B8323A", "#FF8A8A")
    for (x, y) in list(px):
        if px[(x, y)] == "#E5484D" and (x + 2 * y) % 4 == 0:
            px[(x, y)] = "#FFFFFF"
    return px


def wear_flowercrown(a):
    hx, hy = a["head"]
    w = a["head_w"]
    px = {}
    for i in range(w):
        px[(hx - w // 2 + i, hy)] = "#3E8A4A" if i % 2 else "#5FAE4E"
    for k, x in enumerate(range(hx - w // 2 + 1, hx + w // 2 - 1, 4)):
        petal, mid = (["#FFB3CF", "#FFFFFF", "#FFE27A"][k % 3], "#F4A640" if k % 3 != 2 else "#E5485F")
        for q in ((x, hy - 2), (x - 1, hy - 1), (x + 1, hy - 1), (x, hy)):
            px[q] = petal
        px[(x, hy - 1)] = mid
    return px


def wear_heartlocket(a):
    nx, ny = a["neck"]
    w = a["neck_w"]
    px = {(nx - w // 2 + i, ny): "#F4C542" for i in range(0, w, 2)}
    px.update(_rows(["o.o", "ooo", ".o."], {"o": "#E5485F"}, nx - 1, ny + 1))
    px[(nx - 1, ny + 1)] = "#FF9AAE"
    return px


def wear_santahat(a):
    hx, hy = a["head"]
    w = a["head_w"]
    m = {(hx - ww // 2 + i + (2 - j) // 2, hy - 5 + j) for j, ww in enumerate([3, 5, w - 4, w - 2]) for i in range(ww)}
    px = _shade(m, "#6B0F1A", "#D7263D", "#A81B2E", "#F26B7A")
    for i in range(w + 2):
        px[(hx - (w + 2) // 2 + i, hy - 1)] = "#FFFFFF" if i % 2 else "#E8E4EE"
        px[(hx - (w + 2) // 2 + i, hy)] = "#9A96A6"
    for q in ((hx + 1, hy - 7), (hx + 2, hy - 7), (hx + 1, hy - 6), (hx + 2, hy - 6)):
        px[q] = "#FFFFFF"
    return px


def wear_redscarf(a):
    nx, ny = a["neck"]
    w = a["neck_w"]
    px = _shade(_rect(nx - w // 2, ny, w, 3) | _rect(nx - w // 2 + 1, ny + 3, 3, 3), "#5E1414", "#D7263D", "#A81B2E", "#F26B7A")
    for q in list(px):
        if px[q] != "#5E1414" and q[0] % 3 == 0:
            px[q] = "#FFFFFF"
    return px


def wear_witchhat(a):
    hx, hy = a["head"]
    w = a["head_w"]
    m = {(hx - ww // 2 + i + (1 if j < 2 else 0), hy - 8 + j) for j, ww in enumerate([1, 2, 3, 4, 5, 6]) for i in range(ww)}
    px = _shade(m, "#24123F", "#5B3A9E", "#432A78", "#8A6AD0")
    for i in range(6):
        px[(hx - 3 + i, hy - 3)] = "#F29C38" if i not in (0, 5) else "#24123F"
    for i in range(w + 4):
        px[(hx - (w + 4) // 2 + i, hy - 2)] = "#24123F"
    px[(hx, hy - 3)] = "#FFE27A"
    return px


def wear_orangebow(a):
    nx, ny = a["neck"]
    return _rows(["oo...oo", "obbobho", "obsksbo", "osbobso", "oo...oo"],
                 {"o": "#7A3A0A", "b": "#F29C38", "s": "#D9761E", "k": "#4B2E83", "h": "#FFD08A"}, nx - 3, ny - 1)


# a yellow raincoat, or a sky-blue one on a skin that is yellow itself ("rain": "blue" in its wear spots)
RAIN = {"yellow": ("#7A5A12", "#FFD84A", "#E0B030", "#FFF2B0", "#F4C542"),
        "blue": ("#1E4F7A", "#5BB8F0", "#3A8FC9", "#C2E8FF", "#3A8FC9")}


def wear_rainhat(a):
    hx, hy = a["head"]
    w = a["head_w"]
    out, base, shade, hi, trim = RAIN[a.get("rain", "yellow")]
    m = {(hx - ww // 2 + i, hy - 3 + j) for j, ww in enumerate([w - 6, w - 2, w]) for i in range(ww)}
    px = _shade(m, out, base, shade, hi)
    for i in range(w + 4):
        px[(hx - (w + 4) // 2 + i, hy)] = out if i in (0, w + 3) else trim
    return px


def wear_raincoat(a):
    out, base, shade, hi, trim = RAIN[a.get("rain", "yellow")]
    return _collar(a, out, base, shade, hi, trim=[trim], dots="#FFFFFF")


def wear_strawhat(a):
    hx, hy = a["head"]
    w = a["head_w"]
    px = _shade(_rect(hx - (w - 6) // 2, hy - 4, w - 6, 3), "#8A6A2A", "#F2D27A", "#D9B45A", "#FFF0B8")
    for i in range(w - 6):
        px[(hx - (w - 6) // 2 + i, hy - 2)] = "#D94A4A" if i not in (0, w - 7) else "#8A6A2A"
    px.update(_shade(_rect(hx - (w + 6) // 2, hy - 1, w + 6, 2), "#8A6A2A", "#F2D27A", "#D9B45A", "#FFF0B8"))
    return px


def wear_pot(a):
    hx, hy = a["head"]
    w = a["head_w"]
    px = _shade(_rect(hx - (w - 2) // 2, hy - 4, w - 2, 4), "#3A3A44", "#A9AEB8", "#7D828C", "#E3E6EC")
    for i in range(w + 2):
        px[(hx - (w + 2) // 2 + i, hy)] = "#3A3A44" if i in (0, w + 1) else "#5C606A"
    for x in (hx - (w - 2) // 2 - 2, hx + (w - 2) // 2 + 1):
        px[(x, hy - 3)] = px[(x + 1 if x < hx else x - 1, hy - 3)] = "#3A3A44"
    px[(hx - 1, hy - 5)] = px[(hx, hy - 5)] = "#3A3A44"
    return px


# name: (on the head, on the face and body)
# 곰돌이's secret: a teal twin-tail wig and a singer's outfit, drawn for its own shape (head and neck spots)
DIVA_PAL = {'o': '#16545A', 'b': '#40CCC6', 's': '#249C9C', 'h': '#9CF0E8', 'k': '#2C2C38', 'p': '#F45492', 'G': '#D6DAE2', 'g': '#A8AEBA', 'd': '#787E8C', 'K': '#3A3A46', 'J': '#22222C', 't': '#40CCC6', 'T': '#167878'}
DIVA_HAIR = (-14, 0, ['......ppkooooooooooookpp.....', '.....okkJobbbbbbbbbboJkk.....', '....ohkkkohhohhbhhbbokkkoo...', '...ohhssobbo.obbo.obbohhsso..', '..ohhbsoobo...oo...obohhbso..', '..ohbbsooo..........ooohbbso.', '..ohbso.oo..........oo.ohbso.', '.ohbso..o............o.ohbso.', '.ohbso.................ohbso.', '.ohbso.................ohbso.', '.ohbso.................ohbso.', '.ohbso.................ohbso.', '.ohso...................ohso.', '.ohso....................ohso', '.oho......................oho', 'oho.......................oho', 'oo.........................oo', 'o...........................o'])
DIVA_BODY = (-4, -1, ['.ttttttTt.', 'GGGGGTtGG.', 'ktGGGTtGgd', 'KKJKJTJKJK', 'tttttTttt.'])


def wear_diva_hair(a):
    hx, hy = a["head"]
    dx, dy, rows = DIVA_HAIR
    return _rows(rows, DIVA_PAL, hx + dx, hy + dy)


def wear_diva_outfit(a):
    nx, ny = a["neck"]
    dx, dy, rows = DIVA_BODY
    return _rows(rows, DIVA_PAL, nx + dx, ny + dy)


OUTFITS = {"러블리": ((wear_ribbon, wear_flower), ()),
           "겨울": ((wear_beanie,), (wear_scarf,)),
           "똑똑이": ((wear_gradcap,), (wear_glasses, wear_bowtie)),
           "왕실": ((wear_crown,), (wear_collar,)),
           "별빛": ((wear_starpin,), (wear_starcape,)),
           "셰프": ((wear_chefhat,), (wear_kerchief,)),
           "베프": ((wear_flowercrown,), (wear_heartlocket,)),
           "산타": ((wear_santahat,), (wear_redscarf,)),
           "마녀": ((wear_witchhat,), (wear_orangebow,)),
           "우비": ((wear_rainhat,), (wear_raincoat,)),
           "밀짚모자": ((wear_strawhat,), ()),
           "냄비": ((wear_pot,), ()),
           "디바": ((wear_diva_hair,), (wear_diva_outfit,))}
# outfits that are not there from the start: what opens them
OUTFIT_RULES = {"별빛": ("level", 20), "셰프": ("level", 30), "베프": ("hearts", 4),
                "산타": ("season", "christmas"), "마녀": ("season", "halloween"),
                "우비": ("weather", "rain"), "밀짚모자": ("weather", "hot"), "냄비": ("prank", None),
                "디바": ("egg", "곰돌이")}  # only ever found by chance, never asked for or listed
OUTFIT_WORDS = {"러블리": "러블리|리본|꽃핀", "겨울": "겨울|비니|목도리|털모자", "똑똑이": "똑똑이|안경|학사모|나비\\s*넥타이",
                "왕실": "왕실|왕관|망토|공주|왕자", "별빛": "별빛|별\\s*핀|별\\s*망토", "셰프": "셰프|요리사|요리\\s*모자",
                "베프": "베프|꽃\\s*왕관|하트\\s*목걸이", "산타": "산타", "마녀": "마녀", "우비": "우비|비옷",
                "밀짚모자": "밀짚", "냄비": "냄비"}


def outfit_pixels(anchors, key, layer, solid=lambda x, y: False):
    """{(x, y): colour} in skin pixels, with the white ring outside the skin."""
    px = {}
    for item in OUTFITS[key][layer]:
        px.update(item(anchors))
    for (x, y) in list(px):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in px and not solid(*q):
                px[q] = "#FFFFFF"
    return px


OUTFIT_SAY = {"러블리": ["리본 달았어요~ 어때요?", "꽃단장 완료!", "오늘은 러블리하게~"],
              "겨울": ["따뜻하다~ 포근포근", "겨울 준비 끝!", "털모자 최고!"],
              "똑똑이": ["에헴, 똑똑해 보이죠?", "오늘부터 박사님이에요", "안경 쓰니까 잘 보여요!"],
              "왕실": ["짐이 왔노라~!", "오늘부터 왕이에요 👑", "다들 인사하거라~"]}
OUTFIT_SAY.update({"별빛": ["반짝반짝~ ✨", "별님이 된 것 같아!"], "셰프": ["오늘의 셰프 등장!", "맛있는 거 만들어 줄게~"],
                   "베프": ["베프 옷이다~ ♥", "우리 평생 친구 맞지?"], "산타": ["호호호~ 메리 크리스마스!", "선물 배달 갑니다~"],
                   "마녀": ["수리수리 마수리~!", "마법 걸어 줄까?"], "우비": ["비 와도 괜찮아!", "첨벙첨벙 준비 완료!"],
                   "밀짚모자": ["여름 준비 끝!", "시원하다~"], "냄비": ["히히 어때? 멋지지?"],
                   "디바": ["♪ 라~라라~ 노래할게요!", "오늘은 내가 무대 주인공! ♪", "마이크 체크, 원 투~ ♪"]})
# everybody in the same clothes, three or more of them: a little secret
UNIFORMS = [{"id": "uniform-" + k, "outfit": k, "name": name, "lines": lines} for k, name, lines in [
    ("러블리", "러블리 클럽", ["우리 다 리본!", "꺄~ 맞춤이다", "러블리 파워!"]),
    ("겨울", "눈사람 클럽", ["다 같이 포근포근~", "눈 오면 눈사람 만들자!", "털모자 삼총사!"]),
    ("똑똑이", "스터디 모임", ["다 같이 공부하자!", "시험 범위 어디까지야?", "흠흠, 다들 안경 썼구나"]),
    ("왕실", "왕실 행차", ["물렀거라~ 행차하신다!", "에헴!", "짐들이 왔노라~"]),
    ("별빛", "별빛 합창단", ["반짝반짝 작은 별~", "아름답게 비치네~", "✨✨✨"]),
    ("셰프", "요리 교실", ["오늘은 다 같이 요리!", "재료 준비 완료!", "맛있어져라~"]),
    ("베프", "베프 연합", ["우리 다 베프야!", "평생 같이 놀자 ♥", "사랑해 다들~"]),
    ("산타", "산타 원정대", ["선물 배달 출발!", "루돌프는 어디 있지?", "호호호~"]),
    ("마녀", "마녀 집회", ["수리수리~", "마수리~!", "얍!!"]),
    ("우비", "빗속 산책단", ["첨벙첨벙~", "비 오는 날 최고!", "웅덩이 찾자!"]),
    ("밀짚모자", "여름 캠프", ["바다 가자~!", "수박 먹자!", "캠프파이어 하자!"])]]
OUTFIT_PAD = 12  # skin pixels of room round a skin for its clothes


def wear_spots(skin, spec):
    """Where clothes go on this skin, in its own pixels."""
    w = spec.get("wear")
    if w:
        spots = {"head": tuple(w["head"]), "head_w": int(w["head_w"]), "eyes": [tuple(e) for e in w["eyes"]],
                 "neck": tuple(w["neck"]), "neck_w": int(w["neck_w"])}
        spots.update({k: str(w[k]) for k in ("tie", "rain") if k in w})  # small tie, other raincoat colour
        return spots
    z = skin["zoom"]
    fw, fh = skin["w"] // z, skin["h"] // z
    hx, top = int(skin["head"][0] * fw), int(skin["head"][1] // z)
    ey = int(top + fh * 0.35)
    return {"head": (hx, top + 1), "head_w": max(8, min(16, fw - 6)), "eyes": [(hx - 3.5, ey), (hx + 3.5, ey)],
            "neck": (hx, ey + 4), "neck_w": max(6, min(14, fw - 8))}


def outfit_images(skin, key):
    """The clothes as pictures over the skin: [head layer, body layer], each (facing right, facing left) or None."""
    cache = skin.setdefault("outfits", {})
    if key not in cache:
        z, frame = skin["zoom"], skin["right"][0]
        fw, fh = frame.width() // z, frame.height() // z

        def solid(x, y):
            return 0 <= x < fw and 0 <= y < fh and not frame.transparency_get(x * z + z // 2, y * z + z // 2)
        P = OUTFIT_PAD
        layers = []
        for layer in (0, 1):
            px = outfit_pixels(skin["wear"], key, layer, solid)
            if not px:
                layers.append(None)
                continue
            pair = []
            for mirror in (False, True):
                img = tk.PhotoImage(width=(fw + 2 * P) * z, height=(fh + 2 * P) * z)
                for (x, y), color in px.items():
                    if mirror:
                        x = fw - 1 - x
                    if -P <= x < fw + P and -P <= y < fh + P:
                        img.put(color, to=((x + P) * z, (y + P) * z, (x + P + 1) * z, (y + P + 1) * z))
                pair.append(img)
            layers.append(pair)
        cache[key] = layers
    return cache[key]


def fitted_outfit(skin, key, fi):
    """Clothes drawn for this friend's own body, frame by frame (skins/<friend>_옷_<outfit>.png, made by
    dev/v2/make_wear_fit.py: a column per walking frame, the head layer on top and the body layer below, each
    OUTFIT_PAD dots bigger all round than the friend). [head, body] each (facing right, facing left), for the
    walking frame fi; None when this friend has none for the outfit and wears the shared clothes."""
    cache = skin.setdefault("fitted", {})
    if (key, fi) not in cache:
        sheet = cache.get(key)
        if sheet is None:
            path = os.path.join(SKIN_DIR, f"{skin['look'].partition('@')[0]}_옷_{key}.png")
            try:
                sheet = tk.PhotoImage(file=path)
            except (tk.TclError, OSError):
                sheet = False
            cache[key] = sheet
        if not sheet:
            cache[(key, fi)] = None
        else:
            z = skin["zoom"]
            cw, ch = skin["w"] // z + 2 * OUTFIT_PAD, sheet.height() // 2
            f = fi % max(1, sheet.width() // cw)
            layers = []
            for layer in (0, 1):
                box = (f * cw, layer * ch, f * cw + cw, layer * ch + ch)
                right, mirrored, left = tk.PhotoImage(), tk.PhotoImage(), tk.PhotoImage()
                right.tk.call(right, "copy", sheet, "-from", *box, "-zoom", z, z)
                mirrored.tk.call(mirrored, "copy", sheet, "-from", *box, "-subsample", -1, 1)
                left.tk.call(left, "copy", mirrored, "-zoom", z, z)
                layers.append((right, left))
            cache[(key, fi)] = layers
    return cache[(key, fi)]


HOUSE_COLORS = {'a': '#FFFFFF', 'o': '#4A2A17', 'R': '#E0605A', 'r': '#B8433F', 'S': '#F58C80', 'q': '#7E2A27', 'w': '#F7E6BE', 'v': '#E3C893', 'x': '#FFF6DE', 'd': '#A8683A', 'e': '#7A4524', 'f': '#C98850', 'k': '#F4C542', 'n': '#2C1C12', 'g': '#FFB85C', 'b': '#9FB8F0', 'c': '#6F8AD0', 'h': '#DCE7FF', 'y': '#FFE27A', 'Y': '#F2B53A', 'm': '#8A5A3A', 'M': '#6A4028', 's': '#DDE3EE', 'z': '#7F8FB8', 'G': '#7CC46A', 'j': '#4E9443'}
HOUSE_ART = {
    'closed': [
        '....................................',
        '....................................',
        '....................................',
        '...........................ss.......',
        '..........................s.........',
        '................aaaa......s.........',
        '..............aaqqqqa....s..........',
        '.............aqqSrrqqa.aaaaaa.......',
        '............aqqSSRrrqqaooooooa......',
        '...........aqqSSRRRrrqqommmMoa......',
        '..........aqqSSRRRrRrrqqmmmMoa......',
        '........aaqqSSRRRRRRRrrqqmmMoa......',
        '.......aqqSSRRRRRRRRRRRrrqqMoa......',
        '......aqqSSrRRRrRRRrRRRrrrqqoa......',
        '.....aqqSSRRRRRRRRRRRRRRRrrqqa......',
        '....aqqSSRRRRRRRRRRRRRRRRRrrqqa.....',
        '..aaqqRRrRRRrRRRrRRRrRRRrRRrrqqaa...',
        '.aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa..',
        'aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa.',
        'qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqa',
        'aaaaaaoxwwwwwwwwwwwwwwwwwwwvvoaaaaa.',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxooooowwwwwwwwwwooooovoa.....',
        '.....aoxohcbowwweeeeewwohcbovoa.....',
        '.....aoxocccowwefdddeewocccovoa.....',
        '.....aoxobcbowwefdddeewobcbovoa.....',
        '.....aoxooooowweeeeeeewooooovoa.....',
        '.....aoxwwwwwwwefdddeewwwwwvvoa.....',
        '.....aoxwwwwwwwefddkeewwwwwvvoa.....',
        '.....aoxwwwwwwwefdddeewwwwwvvoa.....',
        '.....aowwwwwwwweeeeeeewwwwwvvoa.....',
        '.....aovvvvvvvvefdddeevvvvvvvoa.....',
        '.....aovvvvvvvvefdddeevvvvvvvoa.....',
        '....aaooooooooooooooooooooooooaa....',
        '...aGGjGGjGGjGGjGGjGGjGGjGGjGGjGa...',
        '...ajjjjjjjjjjjjjjjjjjjjjjjjjjjja...',
        '....aaaaaaaaaaaaaaaaaaaaaaaaaaaa....',
        '....................................',
    ],
    'open': [
        '....................................',
        '....................................',
        '....................................',
        '...........................ss.......',
        '..........................s.........',
        '................aaaa......s.........',
        '..............aaqqqqa....s..........',
        '.............aqqSrrqqa.aaaaaa.......',
        '............aqqSSRrrqqaooooooa......',
        '...........aqqSSRRRrrqqommmMoa......',
        '..........aqqSSRRRrRrrqqmmmMoa......',
        '........aaqqSSRRRRRRRrrqqmmMoa......',
        '.......aqqSSRRRRRRRRRRRrrqqMoa......',
        '......aqqSSrRRRrRRRrRRRrrrqqoa......',
        '.....aqqSSRRRRRRRRRRRRRRRrrqqa......',
        '....aqqSSRRRRRRRRRRRRRRRRRrrqqa.....',
        '..aaqqRRrRRRrRRRrRRRrRRRrRRrrqqaa...',
        '.aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa..',
        'aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa.',
        'qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqa',
        'aaaaaaoxwwwwwwwwwwwwwwwwwwwvvoaaaaa.',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxooooowwwwwwwwwwooooovoa.....',
        '.....aoxohcbowwwooooowwohcbovoa.....',
        '.....aoxocccowwonnnnnowocccovoa.....',
        '.....aoxobcbowwonnnnnowobcbovoa.....',
        '.....aoxooooowwonnnnnowooooovoa.....',
        '.....aoxwwwwwwwonnnnnowwwwwvvoa.....',
        '.....aoxwwwwwwwonnnnnowwwwwvvoa.....',
        '.....aoxwwwwwwwogggggowwwwwvvoa.....',
        '.....aowwwwwwwwogggggowwwwwvvoa.....',
        '.....aovvvvvvvvogggggovvvvvvvoa.....',
        '.....aovvvvvvvvogggggovvvvvvvoa.....',
        '....aaooooooooooooooooooooooooaa....',
        '...aGGjGGjGGjGGjGGjGGjGGjGGjGGjGa...',
        '...ajjjjjjjjjjjjjjjjjjjjjjjjjjjja...',
        '....aaaaaaaaaaaaaaaaaaaaaaaaaaaa....',
        '....................................',
    ],
    'sleep': [
        '.............................aaaa...',
        '............................azzzza..',
        '.............................aaza...',
        '.........................aaa.azaa...',
        '........................azzzazzzza..',
        '................aaaa.....aza.aaaa...',
        '..............aaqqqqa...azzza.......',
        '.............aqqSrrqqa.aaaaaa.......',
        '............aqqSSRrrqqaooooooa......',
        '...........aqqSSRRRrrqqommmMoa......',
        '..........aqqSSRRRrRrrqqmmmMoa......',
        '........aaqqSSRRRRRRRrrqqmmMoa......',
        '.......aqqSSRRRRRRRRRRRrrqqMoa......',
        '......aqqSSrRRRrRRRrRRRrrrqqoa......',
        '.....aqqSSRRRRRRRRRRRRRRRrrqqa......',
        '....aqqSSRRRRRRRRRRRRRRRRRrrqqa.....',
        '..aaqqRRrRRRrRRRrRRRrRRRrRRrrqqaa...',
        '.aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa..',
        'aqqrrrrrrrrrrrrrrrrrrrrrrrrrrrrrqqa.',
        'qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqa',
        'aaaaaaoxwwwwwwwwwwwwwwwwwwwvvoaaaaa.',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxwwwwwwwwwwwwwwwwwwwvvoa.....',
        '.....aoxooooowwwwwwwwwwooooovoa.....',
        '.....aoxoyYyowwweeeeewwoyYyovoa.....',
        '.....aoxoYYYowwefdddeewoYYYovoa.....',
        '.....aoxoyYyowwefdddeewoyYyovoa.....',
        '.....aoxooooowweeeeeeewooooovoa.....',
        '.....aoxwwwwwwwefdddeewwwwwvvoa.....',
        '.....aoxwwwwwwwefddkeewwwwwvvoa.....',
        '.....aoxwwwwwwwefdddeewwwwwvvoa.....',
        '.....aowwwwwwwweeeeeeewwwwwvvoa.....',
        '.....aovvvvvvvvefdddeevvvvvvvoa.....',
        '.....aovvvvvvvvefdddeevvvvvvvoa.....',
        '....aaooooooooooooooooooooooooaa....',
        '...aGGjGGjGGjGGjGGjGGjGGjGGjGGjGa...',
        '...ajjjjjjjjjjjjjjjjjjjjjjjjjjjja...',
        '....aaaaaaaaaaaaaaaaaaaaaaaaaaaa....',
        '....................................',
    ],
}


class Closet:
    """The wardrobe: falls from the top of the screen, opens, shakes while someone changes inside."""
    Z = 3
    ART, COLORS = CLOSET_ART, CLOSET_COLORS

    def __init__(self, root, x, y):
        self.w, self.h = len(self.ART["closed"][0]) * self.Z, len(self.ART["closed"]) * self.Z
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.configure(bg=KEY)
        self.canvas = tk.Canvas(self.win, width=self.w, height=self.h, bg=KEY, highlightthickness=0)
        self.canvas.pack()
        self.x, self.y, self.vy = float(x), float(y), 0.0
        self.landed, self.alive, self.shaking = False, True, False
        self.user, self.look, self.n = None, None, 0
        self.show("closed")
        self.place()

    def show(self, look):
        if look == self.look or not self.alive:
            return
        self.look = look
        self.canvas.delete("all")
        z = self.Z
        for j, row in enumerate(self.ART[look]):
            i = 0
            while i < len(row):  # one rectangle for each run of a colour
                k = i
                while k < len(row) and row[k] == row[i]:
                    k += 1
                if row[i] in self.COLORS:
                    self.canvas.create_rectangle(i * z, j * z, k * z, (j + 1) * z, fill=self.COLORS[row[i]], width=0)
                i = k

    def step(self, l, t, r, b):
        """True on the frame it lands."""
        self.n += 1
        thud = False
        if not self.landed:
            self.vy = min(self.vy + GRAVITY, 30)
            self.y += self.vy
            if self.y >= b - self.h:
                self.y, self.vy, self.landed, thud = b - self.h, 0.0, True, True
        self.place()
        return thud

    def place(self):
        jig = (self.Z if (self.n // 3) % 2 else -self.Z) if self.shaking else 0
        at = f"{self.w}x{self.h}+{int(self.x) + jig}+{int(self.y)}"
        if at != getattr(self, "at", None):
            self.win.geometry(at)
            self.at = at

    def destroy(self):
        if self.alive:
            self.alive = False
            self.win.destroy()


class House(Closet):
    """뭉치 집: everyone goes in to sleep; the windows light up and little z's float out."""
    ART, COLORS = HOUSE_ART, HOUSE_COLORS


# little things brought back from a walk
GIFTS = ["🌰 도토리", "🐚 조개껍데기", "🍀 네잎클로버", "🌸 꽃 한 송이", "💎 반짝이는 돌", "🍂 예쁜 낙엽",
         "⭐ 별 모양 돌", "🍄 버섯", "🎈 풍선", "🪶 깃털"]
GIFTS_SEASON = {"winter": ["❄ 눈송이", "⛄ 작은 눈사람"], "spring": ["🌷 튤립", "🌸 벚꽃잎"],
                "summer": ["🐚 소라껍데기", "🍉 수박 한 조각"], "autumn": ["🍁 단풍잎", "🌰 밤"]}
GIFTS_SKIN = {"곰돌이": ["🍯 꿀단지"], "고양이": ["🧶 털실 뭉치", "🐟 멸치"], "펭귄": ["🐟 생선", "🧊 얼음 조각"],
              "데빌": ["🐛 장난감 벌레"], "토끼": ["🥕 당근"], "오리": ["🪨 동글동글 조약돌", "🍞 빵 부스러기"],
              "닭": ["🌾 모이 한 줌", "🥚 달걀"], "개구리": ["🍃 연잎", "🍬 젤리"], "돼지": ["🍠 고구마", "🌰 도토리"],
              "도넛": ["✨ 스프링클"], "버거": ["🍟 감자튀김"], "식빵": ["🍓 딸기잼"]}


def gift_for(skin, now=None):
    name = skin[:-4] if skin else ""
    pool = list(GIFTS)
    month = time.localtime(now).tm_mon
    season = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
              6: "summer", 7: "summer", 8: "summer"}.get(month, "autumn")
    pool += GIFTS_SEASON[season] * 2 + GIFTS_SKIN.get(name, []) * 3
    return random.choice(pool)


# two friends who play a lot become best friends; two who fight a lot become rivals
def pair_key(a, b):
    return "|".join(sorted((a, b)))


def pair_status(fun, fight):
    if fun >= 12 and fun >= fight * 3:
        return "단짝"
    if fight >= 5 and fight * 2 >= fun:
        return "라이벌"
    if fun + fight >= 4:
        return "친구"
    return "아직 서먹"


FOOD_SKINS = {"도넛", "버거", "식빵"}  # they see a snack as one of their own
# food friends don't wear clothes: the wardrobe changes their flavour (name@초코.png, ...). The first is the plain picture.
FLAVOURS = {"도넛": ["딸기", "크림", "초코", "말차", "레몬", "블루베리"], "식빵": ["버터", "토스트", "딸기잼", "계란", "초코잼", "꿀"],
            "버거": ["치즈", "토마토", "더블", "베이컨", "새우", "불고기"]}
FLAVOUR_NAMES = {"딸기": "딸기 글레이즈", "크림": "크림 가득", "초코": "초코 무지개", "버터": "버터", "토스트": "노릇노릇 토스트",
                 "딸기잼": "딸기잼", "치즈": "치즈", "토마토": "토마토", "더블": "더블 패티", "말차": "말차", "레몬": "레몬",
                 "블루베리": "블루베리", "계란": "계란 토스트", "초코잼": "초코잼", "꿀": "꿀", "베이컨": "베이컨",
                 "새우": "새우", "불고기": "불고기"}
FLAVOUR_SAY = {"딸기": ["딸기 맛으로 돌아왔어요~", "핑크핑크 기본이 최고!"], "크림": ["크림 꽉꽉 채웠어요!", "말랑말랑 크림 도넛~"],
               "초코": ["초코 맛이다~ 달콤해!", "무지개 스프링클 반짝!"], "버터": ["버터 한 조각 올렸어요~", "고소고소~"],
               "토스트": ["노릇노릇 구워졌어요!", "바삭바삭 토스트 등장!"], "딸기잼": ["딸기잼 듬뿍~!", "새콤달콤 잼 발랐어요"],
               "치즈": ["치즈버거로 돌아왔어요!", "치즈 쭈욱~"], "토마토": ["토마토 넣었어요! 상큼해~", "건강한 버거예요!"],
               "더블": ["패티 두 장! 든든해!", "더블로 업그레이드!"],
               "말차": ["말차 맛이에요~ 쌉싸름 달콤!", "초록초록 말차 도넛!"], "레몬": ["상큼한 레몬 맛!", "새콤새콤~ 눈이 번쩍!"],
               "블루베리": ["블루베리 톡톡!", "보라보라 블루베리~"], "계란": ["계란 프라이 올렸어요!", "반숙 노른자 말랑~"],
               "초코잼": ["초코잼 듬뿍 발랐어요!", "달콤 초코 토스트~"], "꿀": ["꿀 주르륵~ 달달해!", "꿀 토스트 등장!"],
               "베이컨": ["바삭바삭 베이컨!", "베이컨 치즈버거예요~"], "새우": ["탱글탱글 새우버거!", "새우 꼬리 보여요?"],
               "불고기": ["달콤 짭짤 불고기!", "불고기버거 등장~"]}


def flavour_of(root):
    """The flavour this food skin wears now ('' for none)."""
    kinds = FLAVOURS.get(root)
    if not kinds:
        return ""
    pick = load_settings().get("flavours", {}).get(root)
    return pick if pick in kinds else kinds[0]


def skin_look(name):
    """The picture file a skin shows now: its time-of-day look, or its flavour."""
    root = name[:-4]
    flav = flavour_of(root)
    if flav and flav != FLAVOURS[root][0] and os.path.exists(os.path.join(SKIN_DIR, f"{root}@{flav}.png")):
        return f"{root}@{flav}.png"
    return time_look(name)
FOOD_HELLO = ["안녕? 친구야?", "어… 너도 먹는 거야?", "반가워, 친구!", "안녕? 넌 어디서 왔어?"]
FOOD_SHOCK = ["안 돼!! 내 친구를!!", "치, 친구를 먹었어…?!", "어떻게 그걸 먹어?!", "으아앙 친구야!!"]
FOOD_CRY = ["흑흑… 좋은 친구였는데", "잘 가, 친구야…", "훌쩍… 다음엔 먹지 마…"]
MAX_FRIENDS = 3  # friends at once, besides the pet itself

# friends who have something in common put on a little show when they meet
#   roles: lines go round the members in order; with "must", that skin always speaks first
#   finale: what everyone does at the end
MEETUPS = [
    {"id": "bakery", "name": "빵집 개업", "members": {"도넛", "버거", "식빵"}, "need": 2,
     "lines": [("오늘 빵집 문 열었어요~", "happy"), ("갓 구운 냄새 솔솔!", "star"), ("손님 어서 오세요!", "happy"),
               ("개업 기념 케이크 하나 서비스!", "love")], "finale": "cake"},
    {"id": "birds", "name": "날지 못하는 새들", "members": {"오리", "닭", "펭귄"}, "need": 2,
     "lines": [("우리 다 날개 있지?", "happy"), ("하나 둘 셋 하면 날아 보자!", "star"), ("하나, 둘, 셋!", "party")],
     "finale": "fly"},
    {"id": "farm", "name": "농장 밴드", "members": {"돼지", "닭", "오리"}, "need": 3,
     "lines": [("꿀꿀!", "happy"), ("꼬꼬댁!", "happy"), ("꽥꽥!", "happy"), ("우리 농장 밴드 결성이다!", "party")],
     "finale": "dance"},
    {"id": "pond", "name": "연못 수영 대회", "members": {"개구리", "오리", "펭귄"},
     "must": "개구리", "need": 2,
     "lines": [("연못 가고 싶다~", "happy"), ("수영 시합 할래?", "star"), ("개굴! 내가 일등!", "mischief"),
               ("반칙이야~!", "angry")], "finale": "hop"},
    {"id": "fluffy", "name": "포근 털뭉치 모임", "members": {"곰돌이", "고양이", "토끼"},
     "need": 2, "lines": [("보송보송한 친구들이다~", "love"), ("서로 기대면 따뜻해…", "sleepy"),
                          ("우리 같이 낮잠 잘까?", "sleepy")], "finale": "nap"},
    {"id": "devil", "name": "데빌의 간식 습격", "members": {"데빌", "도넛", "버거", "식빵"},
     "must": "데빌", "need": 2,
     "lines": [("히히… 너 맛있어 보인다", "mischief"), ("안 돼! 나 먹는 거 아니야!", "oops"), ("잡았다 요놈~!", "mischief")],
     "finale": "chase"},
    {"id": "cat", "name": "냥이의 사냥 본능", "members": {"고양이", "오리", "닭", "펭귄"},
     "must": "고양이", "need": 2,
     "lines": [("냥… 저건 새잖아?", "mischief"), ("으악! 고양이다!", "oops"), ("놀자는 거야~ 냥!", "happy")],
     "finale": "chase"},
    {"id": "twins", "name": "거울 속 쌍둥이", "twins": True, "need": 2,
     "lines": [("어? 거울인가?", "confused"), ("너 왜 나랑 똑같이 생겼어?", "confused"), ("따라 하지 마!", "angry"),
               ("따라 하지 마!", "angry")], "finale": "twins"},
]


def find_meetup(skins, found=()):
    """The meetup these skins make, and who is in it (a list of indexes, the one who starts first)."""
    best = None
    for egg in MEETUPS:
        if egg.get("twins"):
            for name in set(skins):
                who = [i for i, n in enumerate(skins) if n == name]
                if len(who) >= 2 and best is None:
                    best = (egg, who[:2], (2, egg["id"] not in found))
            continue
        who = [i for i, n in enumerate(skins) if n in egg["members"]]
        names = {skins[i] for i in who}
        if len(names) < egg["need"] or (egg.get("must") and egg["must"] not in names):
            continue
        firsts = {}
        for i in who:  # one of each kind
            firsts.setdefault(skins[i], i)
        who = sorted(firsts.values(), key=lambda i: (skins[i] != egg.get("must"), i))
        # a fuller meetup wins over a smaller one; an unfound one wins a tie
        score = (len(who), egg["id"] not in found)
        if best is None or score > best[2]:
            best = (egg, who, score)
    return best[:2] if best else None


CHATS = [
    [("오늘 뭐 했어?", "happy"), ("주인님 일하는 거 구경했지!", "star"), ("우와 멋지다~", "love")],
    [("배고프지 않아?", "meh"), ("간식 먹고 싶다…", "cry"), ("주인님한테 졸라 보자!", "mischief")],
    [("저 화살표 봤어?", "confused"), ("응! 맨날 움직여", "happy"), ("잡아 볼까? 히히", "mischief")],
    [("너 털 예쁘다", "love"), ("헤헤 고마워~", "happy"), ("너도 귀여워!", "love")],
    [("심심해…", "meh"), ("그럼 놀자!", "star"), ("좋아!", "party")],
    [("오늘 날씨 어때?", "confused"), ("창문 밖은 못 봤어…", "meh"), ("모니터 안은 맑음!", "happy")],
]
LONG_TURN = 20  # seconds: a Claude turn this long gets a "done!" run


def greeting(hour):
    if 5 <= hour < 11:
        return random.choice(["좋은 아침이에요!", "굿모닝~ 오늘도 화이팅"])
    if 11 <= hour < 14:
        return random.choice(["점심 먹었어요?", "배고프다… 점심시간!"])
    if 14 <= hour < 18:
        return random.choice(["오후도 힘내요!", "나른한 오후네요~"])
    if 18 <= hour < 22:
        return random.choice(["오늘 하루 수고했어요", "저녁 먹었어요?"])
    return random.choice(["늦었네요… 졸려요", "이 시간까지 고생 많아요"])


def cursor():
    p = wt.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


# ---------- sprite ----------

def feet(step, dangling):
    y = OY + 12
    if dangling:
        return [(6, y, 2, 2), (9, y + 1, 1, 2), (14, y + 1, 1, 2), (16, y, 2, 2)]
    if step % 2 == 0:
        return [(6, y, 2, 2), (9, y, 1, 2), (14, y, 1, 1), (16, y, 2, 1)]
    return [(6, y, 2, 1), (9, y, 1, 1), (14, y, 1, 2), (16, y, 2, 2)]


def body(step, arms_up, dangling):
    out = [(x, y, w, h, ORANGE) for x, y, w, h in [
        (7, OY + 1, 10, 1), (5, OY + 2, 14, 1), (4, OY + 3, 16, 8), (5, OY + 11, 14, 1),
    ]]
    arms_y = OY + 4 if arms_up else OY + 7
    out += [(2, arms_y, 2, 2, ORANGE), (20, arms_y, 2, 2, ORANGE)]
    out += [(x, y, w, h, ORANGE) for x, y, w, h in feet(step, dangling)]
    out.append((5, OY + 10, 14, 1, SHADE))
    return out


def face(mood, blink):
    y = OY + 5
    if mood in ("happy", "party"):
        return [(7, y + 1, 1, 1, INK), (8, y, 1, 1, INK), (9, y + 1, 1, 1, INK),
                (14, y + 1, 1, 1, INK), (15, y, 1, 1, INK), (16, y + 1, 1, 1, INK),
                (10, y + 4, 4, 1, INK), (11, y + 5, 2, 1, PINK),
                (5, y + 3, 2, 1, PINK), (17, y + 3, 2, 1, PINK)]
    if mood == "mischief":
        return [(7, y - 1, 1, 1, INK), (8, y, 2, 1, INK), (14, y, 2, 1, INK), (16, y - 1, 1, 1, INK),
                (8, y + 1, 2, 1, INK), (14, y + 1, 2, 1, INK),
                (9, y + 4, 6, 1, INK), (10, y + 5, 4, 1, PINK), (9, y + 3, 1, 1, INK), (14, y + 3, 1, 1, INK)]
    if mood == "bite":
        return [(8, y, 2, 2, INK), (14, y, 2, 2, INK), (16, y + 3, 4, 3, INK), (17, y + 4, 2, 1, PINK)]
    if mood == "oops":
        return [(7, y - 1, 3, 3, INK), (14, y - 1, 3, 3, INK), (11, y + 4, 2, 2, INK),
                (7, y - 1, 1, 1, "#FFFFFF"), (14, y - 1, 1, 1, "#FFFFFF")]
    if mood == "dizzy":
        return [(7, y - 1, 1, 1, INK), (9, y - 1, 1, 1, INK), (8, y, 1, 1, INK), (7, y + 1, 1, 1, INK), (9, y + 1, 1, 1, INK),
                (14, y - 1, 1, 1, INK), (16, y - 1, 1, 1, INK), (15, y, 1, 1, INK), (14, y + 1, 1, 1, INK), (16, y + 1, 1, 1, INK),
                (10, y + 4, 4, 1, INK)]
    if mood == "sleepy":
        return [(7, y + 1, 3, 1, INK), (14, y + 1, 3, 1, INK), (11, y + 4, 2, 1, INK)]
    if mood == "love":
        hearts = []
        for ox in (7, 14):
            hearts += [(ox, y, 1, 1, RED), (ox + 2, y, 1, 1, RED), (ox, y + 1, 3, 1, RED), (ox + 1, y + 2, 1, 1, RED)]
        return hearts + [(5, y + 3, 2, 1, PINK), (17, y + 3, 2, 1, PINK),
                         (10, y + 4, 1, 1, INK), (11, y + 5, 2, 1, INK), (13, y + 4, 1, 1, INK)]
    if mood in ("working", "thinking"):
        return [(8, y + 1, 2, 1, INK), (15, y + 1, 2, 1, INK), (11, y + 4, 2, 1, INK)]
    if blink:
        return [(8, y + 1, 2, 1, INK), (14, y + 1, 2, 1, INK), (11, y + 4, 2, 1, INK)]
    return [(8, y, 2, 2, INK), (14, y, 2, 2, INK), (11, y + 4, 2, 1, INK)]


def extras(mood, level, tick):
    out = []
    if level >= 6:
        out += [(9, OY - 2, 6, 2, GOLD), (9, OY - 3, 1, 1, GOLD), (11, OY - 3, 2, 1, GOLD),
                (14, OY - 3, 1, 1, GOLD), (11, OY - 2, 2, 1, RED)]
    elif level >= 3:
        out += [(11, OY - 2, 1, 3, GREEN), (9, OY - 3, 2, 1, GREEN), (12, OY - 4, 2, 2, GREEN)]
    fy = 1 if (tick // 10) % 2 else 0
    if mood == "working":
        out.append((20, OY + 1 + (tick // 4) % 3, 1, 2, BLUE))
    if mood == "thinking":
        out += [(17, 1 + fy, 1, 1, LIGHT), (19, 1, 1, 1, LIGHT), (21, 1 + fy, 1, 1, LIGHT)]
    if mood == "oops":
        out += [(21, 0, 1, 3, GOLD), (21, 4, 1, 1, GOLD)]
    if mood == "sleepy":
        z = 1 - fy
        out += [(18, z, 3, 1, LIGHT), (20, z + 1, 1, 1, LIGHT), (19, z + 2, 1, 1, LIGHT), (18, z + 3, 3, 1, LIGHT)]
    if mood == "love":
        out += [(19, 1 - fy, 1, 1, RED), (21, 1 - fy, 1, 1, RED), (19, 2 - fy, 3, 1, RED), (20, 3 - fy, 1, 1, RED)]
    if mood == "party":
        for i, (x, y) in enumerate([(1, 2), (22, 3), (3, 0), (20, 0)]):
            if (tick // 5 + i) % 2:
                out.append((x, y, 1, 1, GOLD))
    if mood == "mischief":
        out += [(20, 0, 1, 1, LIGHT), (21, 1, 1, 1, LIGHT)] if fy else []
    if mood == "dizzy":
        a = tick / 4
        for k in range(3):
            out.append((int(12 + 7 * math.cos(a + k * 2.1)), int(1 + 1.5 * math.sin(a + k * 2.1)) + 1, 1, 1, GOLD))
    return out


# ---------- skins ----------

def load_skin(path, zoom=None, fw=None):
    """Frames of a sprite sheet, zoomed, facing right and mirrored. fw: the frames' width, when not square."""
    zoom = zoom or SKIN_ZOOM
    sheet = tk.PhotoImage(file=path)
    fh = sheet.height()
    fw = fw or (fh if sheet.width() % fh == 0 else sheet.width())  # one wide frame if not square
    right, left = [], []
    for i in range(max(1, sheet.width() // fw)):
        frame = tk.PhotoImage()
        frame.tk.call(frame, "copy", sheet, "-from", i * fw, 0, (i + 1) * fw, fh, "-zoom", zoom, zoom)
        flipped = tk.PhotoImage()
        flipped.tk.call(flipped, "copy", frame, "-subsample", -1, 1)
        right.append(frame)
        left.append(flipped)
    return {"right": right, "left": left, "w": fw * zoom, "h": fh * zoom, "zoom": zoom}


MOODS = ("idle", "thinking", "working", "happy", "party", "oops", "sleepy", "love",
         "dizzy", "mischief", "bite", "held", "angry", "cry", "star", "meh", "confused", "sneeze", "eat")

QMARK = [".##.", "#..#", "...#", "..#.", "..#.", "....", "..#."]
VEIN = [".#.#.", "##.##", ".....", "##.##", ".#.#."]


def glyph(rows, x, y, z, color):
    return [(x + i * z, y + j * z, z, z, color) for j, row in enumerate(rows) for i, ch in enumerate(row) if ch == "#"]


# Things the pet plays with, drawn in their own little windows: one letter, one pixel.
ITEM_ART = {
    "honey": [
        "...KKKKKK...", "..KCCCCCCK..", "..KccccccK..", "...KKKKKK...", "..KwwwwwwK..", ".KoYhYYyyoK.",
          "KoYhyyyyyyOK", "KoYwwwwwwyOK", "KoywwwwwwyOK", "KoyyyyyyyOOK", ".KooooooOOK.", "..KKKKKKKK.."],
    "cookie": [
        "...KKKKKK...", "..KCCCCcccK.", ".KCCcdccccsK", "KCCcccccdcsK", "KCcdccccccsK", "KcccccdcccsK",
          "KccccccccdsK", "KcdccccccssK", ".KcccdccsssK", "..KsssssssK.", "...KKKKKKK.."],
    "apple": [
        ".....K.KK...", "....KgKlLK..", "....KgKKK...", "..KKKgKKK...", ".KrrWrrrrRK.", "KrWWrrrrrrRK",
          "KrWrrrrrrrRK", "KrrrrrrrrrRK", "KrrrrrrrrRRK", ".KrrrrrrRRK.", "..KRRKKRRK..", "...KK..KK..."],
    "ball": [
        "...KKKKKK...", "..KbbbbbbK..", ".KbWbbbbbBK.", "KwwwwwwwwwsK", "KwWwwwwwwwsK", "KwwwwwwwwssK",
          "KbbbbbbbbbBK", "KbbbbbbbbBBK", ".KbbbbbbBBK.", "..KBBBBBBK..", "...KKKKKK..."],
}
# Rewards of the level: a little finer (2 screen pixels a dot), each with its own colours
ITEM_ART.update({
    "taiyaki": [".....KKKKK....", "...KKYYYyyK..K", "..KYYyydyydKKK", ".KYyyydyydyyyK", "KyeyKyyyyyyyyK",
                "KyyyKydyydyyKK", ".KoyyydyydyoKK", "..KoyyyyyyoK.K", "...KKooooKK...", ".....KKKK....."],
    "beachball": ["....KKKKK....", "..KKrrwwwKK..", ".KrWrrwwwwbK.", ".KWrrrwwwbbK.", "KrrrrrwwbbbbK", "KyyyyyWbbbbbK",
                  "KyyyyyybbbbBK", "KyyyyyyBbbbBK", ".KYyyyyBbbBK.", ".KYYyyyBBBBK.", "..KKYYYBBKK..", "....KKKKK...."],
    "strawcake": [".....l.......", "....KlK......", "...KrRrK.....", "...KrrrK.....", ".KKKKKKKKKKK.", "KwwwwwwwwwwwK",
                  "KwwwwwwwwwwWK", "KppppppppppWK", "KccccccccccCK", "KwwwwwwwwwwWK", "KccccccccccCK", ".KKKKKKKKKKK."],
    "frisbee": ["..KKKKKKKK..", ".KGGGGGGGGK.", "KggggggggggK", ".KKddddddKK."],
    "balloon": ["...KKKKK...", "..KrrrrrK..", ".KrWWrrrrK.", "KrrWrrrrrRK", "KrrrrrrrrRK", "KrrrrrrrrRK", ".KrrrrrrRK.",
                "..KrrrrRK..", "...KKRKK...", "....KKK....", ".....s.....", "....s......", ".....s.....", "......s...."],
})
_K = "#3A2418"
ITEM_PAL = {
    # the first ones, drawn again in 2026-12 to match the rewards
    "honey": {"K": _K, "c": "#8A5A34", "C": "#B07A4A", "w": "#F4EDE8", "o": "#E39A2E", "O": "#B86E1C", "Y": "#FFD86A", "y": "#F4B93C", "h": "#FFF2B8"},
    "cookie": {"K": _K, "c": "#E0A866", "C": "#F2C88A", "s": "#B97A3E", "d": "#4A2A18"},
    "apple": {"K": _K, "r": "#E5485F", "R": "#B42E46", "W": "#FFB4BE", "g": "#6B4A2A", "l": "#5FAE4E", "L": "#3F8A34"},
    "ball": {"K": _K, "b": "#4A7FD6", "B": "#2F5BAA", "w": "#FAF8F0", "W": "#FFFFFF", "s": "#D8D4CC"},
    "cake": {"K": _K, "f": "#F7D774", "F": "#FF9A3C", "r": "#E5485F", "w": "#FFFAF0", "W": "#E6DCCD", "p": "#F2A0A8", "P": "#D9788A", "c": "#E8BE78", "C": "#C8965A"},
    "taiyaki": {"K": _K, "y": "#E8A951", "Y": "#FAD680", "o": "#C47830", "d": "#A05C28", "e": "#281810"},
    "beachball": {"K": _K, "r": "#E5485F", "w": "#FAF8F0", "W": "#FFFFFF", "b": "#4A8CE6", "B": "#3060B4",
                  "y": "#F7CD46", "Y": "#D2A028"},
    "strawcake": {"K": _K, "r": "#E5485F", "R": "#FF8C96", "l": "#5FAE4E", "w": "#FFFAF0", "W": "#E6DCCD",
                  "p": "#FAB0BE", "c": "#E8BE78", "C": "#C8965A"},
    "frisbee": {"K": _K, "g": "#50BE96", "G": "#96E6C8", "d": "#288264"},
    "balloon": {"K": _K, "r": "#F06E96", "R": "#BE466E", "W": "#FFE6F0", "s": "#968C87"},
}
ITEM_Z = {k: 2 for k in ITEM_PAL}
# kind: (name, level, snack or toy, what it does, for the line when it opens)
REWARD_ITEMS = {"taiyaki": ("붕어빵", 8, "snack", "호호 불며 천천히 먹어요"),
                "beachball": ("비치볼", 15, "toy", "높이 통통 튀어요"),
                "strawcake": ("딸기 케이크", 25, "snack", "친구들이랑 나눠 먹어요"),
                "frisbee": ("원반", 35, "toy", "던지면 내가 잡아 올게요"),
                "balloon": ("풍선", 45, "toy", "잡으면 둥실 떠요")}
BALLS = ("ball", "beachball")
TOYS = ("ball", "beachball", "frisbee", "balloon")
ITEM_ART["cake"] = [
    "......F.....", ".....FfF....", "......K.....", "......r.....", "..KKKKrKKK..", ".KwpwwpwwpK.", "KppPppPppPPK",
      "KccccccccCCK", "KwwwwwwwwWWK", "KppppppppPPK", "KccccccccCCK", ".KKKKKKKKKK."]
CONFETTI = [PINK, RED, GOLD, GREEN, BLUE, "#B58BE8", "#FFFFFF"]
HAT = [("#E5485F", "#F4C542"), ("#7FC4F0", "#F2A0A8"), ("#5FAE4E", "#F4C542"), ("#B58BE8", "#FFFFFF")]
ITEM_COLORS = {"p": "#F2A0A8", "k": "#7A4A2A", "w": "#F4EDE8", "y": GOLD, "o": "#D9902F", "Y": "#F7D774", "c": "#D9A25F",
               "d": "#5A3420", "g": "#6B4A2A", "l": GREEN, "r": RED, "b": "#4A7FD6"}


class Item:
    Z = 3

    def __init__(self, root, kind, x, y, on_click=None):
        self.kind = kind
        art = ITEM_ART[kind]
        z = ITEM_Z.get(kind, self.Z)
        colours = ITEM_PAL.get(kind, ITEM_COLORS)
        aw = max(len(row) for row in art)
        self.size = max(aw, len(art)) * z
        ox, oy = (self.size - aw * z) // 2, self.size - len(art) * z  # small things sit on the floor
        self.held_by, self.flying, self.home, self.last_throw = None, False, None, time.time()
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.configure(bg=KEY)
        c = tk.Canvas(self.win, width=self.size, height=self.size, bg=KEY, highlightthickness=0, cursor="hand2")
        c.pack()
        for j, row in enumerate(art):
            for i, ch in enumerate(row):
                if ch in colours:
                    c.create_rectangle(ox + i * z, oy + j * z, ox + (i + 1) * z, oy + (j + 1) * z,
                                       fill=colours[ch], width=0)
        if on_click:
            c.bind("<ButtonPress-1>", lambda e: on_click(self))
        self.x, self.y, self.vx, self.vy = float(x), float(y), 0.0, 0.0
        self.resting = False
        self.alive = True
        self.place()

    def step(self, l, t, r, b):
        p = self.held_by
        if p is not None and self.kind == "frisbee" and (p.goal is not self or not getattr(p, "alive", True)):
            self.held_by, p = None, None  # it forgot the game (a party came): the frisbee drops where it is
            self.vx, self.vy = 0.0, 0.0
        if p is not None:  # carried: in the mouth (a frisbee) or over the head (a balloon)
            top = p.y + SKIN_TOP
            if self.kind == "balloon":
                self.x, self.y = p.x + p.W / 2 - self.size / 2 + p.dir * 6, top - self.size + 4
            else:
                self.x = p.x + p.W / 2 + p.dir * p.W * 0.25 - self.size / 2
                self.y = top + (p.H - SKIN_TOP) * 0.5 - self.size / 2
            self.resting = False
            self.place()
            return
        if self.kind == "balloon":  # it floats up, swaying, and is gone at the top
            self.y -= 0.7
            self.x += math.sin(time.time() * 2.2) * 0.7
            self.resting = False
            if self.y < t - self.size:
                self.destroy()
                return
            self.place()
            return
        lift = {"beachball": 0.55, "frisbee": 0.12 if self.flying else 1}.get(self.kind, 1)
        self.vy = min(self.vy + GRAVITY * lift, 30)
        self.x += self.vx
        self.y += self.vy
        if self.x < l:
            self.x, self.vx = l, abs(self.vx) * 0.7
        if self.x > r - self.size:
            self.x, self.vx = r - self.size, -abs(self.vx) * 0.7
        floor = b - self.size
        if self.y >= floor:
            self.y = floor
            self.flying = False
            bounce = {"ball": 0.6, "beachball": 0.82}.get(self.kind, 0.3)
            self.vy = -self.vy * bounce if self.vy > 4 else 0
            self.vx *= {"ball": 0.93, "beachball": 0.97}.get(self.kind, 0.5)
            if abs(self.vx) < 0.2:
                self.vx = 0
        self.resting = self.y >= floor and self.vy == 0 and abs(self.vx) < 0.5
        self.place()

    def place(self):
        self.win.geometry(f"{self.size}x{self.size}+{int(self.x)}+{int(self.y)}")

    def destroy(self):
        if self.alive:
            self.alive = False
            self.win.destroy()


def drop_retired_skins():
    try:
        for name in os.listdir(os.path.join(HERE, "skins")):
            if name.split("@")[0].split("_")[0].split(".")[0] in RETIRED_SKINS:
                os.remove(os.path.join(HERE, "skins", name))
    except OSError:
        pass


def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def file_sha(path):
    import hashlib
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def fetch(url, timeout=15):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "munchi-updater", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def update_target(name):
    """Where a file of the repository lives on this computer, or None to leave it."""
    parts = name.split("/")
    if parts[0] == "desktop" and len(parts) > 1 and ".." not in parts:
        return os.path.join(HERE, *parts[1:])
    if parts[:2] == ["mod", "pixel-pet"] and len(parts) > 2 and ".." not in parts and os.path.isdir(MOD_DIR):
        return os.path.join(MOD_DIR, *parts[2:])
    return None


def download_update(force=False):
    """Look at GitHub; if there is a newer version, put its changed files in place.
    Returns (status, version, notes): 'updated', 'latest', or 'failed'."""
    import hashlib
    import urllib.parse
    try:
        info = json.loads(fetch(UPDATE_BASE + "version.json").decode("utf-8"))
        new = str(info["version"])
        if version_tuple(new) <= version_tuple(VERSION):
            return "latest", new, ""
        if load_settings().get("skip_version") == new:
            return "skipped", new, ""
        got = {}
        for name, sha in dict(info.get("files", {})).items():
            target = update_target(name)
            if target is None or file_sha(target) == sha:
                continue
            data = fetch(UPDATE_BASE + "/".join(urllib.parse.quote(x) for x in name.split("/")))
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(f"{name}: 받은 파일이 달라요")
            if name.endswith(".pyw"):
                compile(data.decode("utf-8-sig"), name, "exec")  # never swap in a broken pet
            got[target] = data
        import shutil
        shutil.copyfile(PET_PYW, PREV_PYW)  # the version that works, to come back to
        for name in info.get("remove", []):  # files the new version no longer has
            target = update_target(name)
            if target and os.path.isfile(target) and not target.endswith(".pyw"):
                os.remove(target)
        for target, data in got.items():
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target + ".new", "wb") as f:
                f.write(data)
            os.replace(target + ".new", target)
        return "updated", new, str(info.get("notes", ""))
    except Exception as ex:
        return "failed", "", str(ex)


def pythonw_exe():
    exe = sys.executable
    if exe.lower().endswith("python.exe") and os.path.exists(exe[:-10] + "pythonw.exe"):
        exe = exe[:-10] + "pythonw.exe"
    return exe


def watch_update(old_pid, new_version):
    """Run from the previous version's file: start the new version and keep it only if it
    settles in. If it crashes or never says it is fine, put the previous version back."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x00100000, False, old_pid)  # SYNCHRONIZE: wait for the old pet to close
    if h:
        k32.WaitForSingleObject(h, 20000)
        k32.CloseHandle(h)
    new = subprocess.Popen([pythonw_exe(), PET_PYW, "--restart"], cwd=HERE)
    end = time.time() + WATCH_SECONDS
    while time.time() < end:
        if not os.path.exists(TRIAL_FILE):
            return  # it said it is fine
        if new.poll() is not None:
            break  # it died
        time.sleep(0.5)
    try:
        new.kill()
    except OSError:
        pass
    import shutil
    shutil.copyfile(PREV_PYW, PET_PYW)
    try:
        os.remove(TRIAL_FILE)
    except OSError:
        pass
    save_settings(skip_version=new_version, rolled_back=new_version)
    time.sleep(1)
    subprocess.Popen([pythonw_exe(), PET_PYW, "--restart"], cwd=HERE)


class Tray:
    """A bear in the notification area: click to call the pet, right click for a small menu.
    Runs its own Windows message loop on a thread; commands go to the pet through a queue."""

    WM_TRAY = 0x8000 + 1

    def __init__(self, icon_path, tip, commands, hidden_flag):
        import queue
        import threading
        self.queue = queue.Queue()
        self.icon_path, self.tip, self.commands, self.hidden = icon_path, tip, commands, hidden_flag
        self.hwnd = None
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            self._run()
        except Exception as ex:  # no tray is no reason to lose the pet
            print("tray failed:", ex, file=sys.stderr)

    def _run(self):
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                        ("lpszClassName", wt.LPCWSTR)]

        class GUID(ctypes.Structure):
            _fields_ = [("a", wt.DWORD), ("b", wt.WORD), ("c", wt.WORD), ("d", ctypes.c_ubyte * 8)]

        class NID(ctypes.Structure):
            _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
                        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
                        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
                        ("uVersion", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
                        ("guidItem", GUID), ("hBalloonIcon", wt.HICON)]

        u32, sh32, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32"), ctypes.WinDLL("kernel32")
        k32.GetModuleHandleW.restype = wt.HMODULE
        u32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u32.DefWindowProcW.restype = LRESULT
        u32.CreateWindowExW.restype = wt.HWND
        u32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u32.LoadImageW.restype = wt.HANDLE
        u32.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
        u32.LoadIconW.restype = wt.HICON
        u32.LoadIconW.argtypes = [wt.HINSTANCE, wt.LPVOID]
        u32.CreatePopupMenu.restype = wt.HMENU
        u32.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
        u32.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.LPVOID]
        u32.DestroyMenu.argtypes = [wt.HMENU]
        u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u32.SetForegroundWindow.argtypes = [wt.HWND]
        u32.GetMessageW.argtypes = [ctypes.c_void_p, wt.HWND, wt.UINT, wt.UINT]
        u32.DispatchMessageW.argtypes = [ctypes.c_void_p]
        u32.TranslateMessage.argtypes = [ctypes.c_void_p]
        sh32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NID)]
        taskbar_created = u32.RegisterWindowMessageW("TaskbarCreated")

        icon = u32.LoadImageW(None, self.icon_path, 1, 0, 0, 0x10 | 0x40) if os.path.exists(self.icon_path) else None
        if not icon:
            icon = u32.LoadIconW(None, ctypes.c_void_p(32512))
        nid = NID()
        nid.cbSize = ctypes.sizeof(NID)
        nid.uID, nid.uFlags, nid.uCallbackMessage, nid.hIcon = 1, 1 | 2 | 4, self.WM_TRAY, icon
        nid.szTip = self.tip

        def show_menu(hwnd):
            menu = u32.CreatePopupMenu()
            for i, (label, _) in enumerate(self.commands(self.hidden())):
                if label == "-":
                    u32.AppendMenuW(menu, 0x800, 0, None)
                else:
                    u32.AppendMenuW(menu, 0, i + 1, label)
            pt = wt.POINT()
            u32.GetCursorPos(ctypes.byref(pt))
            u32.SetForegroundWindow(hwnd)
            pick = u32.TrackPopupMenu(menu, 0x100 | 0x2, pt.x, pt.y, 0, hwnd, None)
            u32.PostMessageW(hwnd, 0, 0, 0)
            items = self.commands(self.hidden())
            u32.DestroyMenu(menu)
            if pick:
                self.queue.put(items[pick - 1][1])

        def proc(hwnd, msg, wparam, lparam):
            if msg == self.WM_TRAY:
                if lparam == 0x202:  # left button up
                    self.queue.put("come")
                elif lparam == 0x205:  # right button up
                    show_menu(hwnd)
                return 0
            if msg == taskbar_created:  # Explorer restarted: put the icon back
                sh32.Shell_NotifyIconW(0, ctypes.byref(nid))
                return 0
            if msg == 2:  # WM_DESTROY
                sh32.Shell_NotifyIconW(2, ctypes.byref(nid))
                u32.PostQuitMessage(0)
                return 0
            return u32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._proc = WNDPROC(proc)  # keep a reference: Windows calls it
        wc = WNDCLASS()
        wc.lpfnWndProc, wc.lpszClassName = self._proc, "MunchiTrayWindow"
        wc.hInstance = k32.GetModuleHandleW(None)
        u32.RegisterClassW(ctypes.byref(wc))
        self.hwnd = u32.CreateWindowExW(0, "MunchiTrayWindow", "munchi tray", 0, 0, 0, 0, 0, None, None,
                                        wc.hInstance, None)
        nid.hWnd = self.hwnd
        sh32.Shell_NotifyIconW(0, ctypes.byref(nid))
        msg = wt.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg))
            u32.DispatchMessageW(ctypes.byref(msg))

    def stop(self):
        if self.hwnd:
            ctypes.windll.user32.PostMessageW(wt.HWND(self.hwnd), 0x0010, 0, 0)  # WM_CLOSE


class Confetti:
    """Paper bits falling over the whole screen; clicks go straight through."""

    def __init__(self, root, seconds=10, around=None, around_y=None):
        l, t, r, b = work_area() if around is None else area_at(around, around_y if around_y is not None else 0)
        if around is not None:  # a band over the party, not the whole screen: much lighter to draw
            half = 450
            cx = max(l + half, min(r - half, around))
            l, r = int(cx - half), int(cx + half)
            t = max(t, b - 700)
        self.l, self.t, self.w, self.h = l, t, r - l, b - t
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.configure(bg=KEY)
        self.win.geometry(f"{self.w}x{self.h}+{l}+{t}")
        self.canvas = tk.Canvas(self.win, width=self.w, height=self.h, bg=KEY, highlightthickness=0)
        self.canvas.pack()
        self.win.update_idletasks()
        try:  # WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE: never in the way of the mouse
            hwnd = int(self.win.wm_frame(), 16)
            user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20 | 0x08000000)
        except (ValueError, OSError):
            pass
        self.count, self.phase, self.fallen, self.tick_no = 0, 0.0, 0, 0
        self.stop_at = time.time() + seconds
        self.alive = True
        self.tick()

    LAYERS = 5  # bits move in a few groups: one Tk call per group, not per bit

    def add(self):
        x = random.uniform(0, self.w)
        size = random.choice([6, 8, 10])
        k = random.randrange(self.LAYERS)
        self.canvas.create_rectangle(x, -12, x + size, -12 + size * random.choice([1, 2]),
                                     fill=random.choice(CONFETTI), width=0, tags=(f"L{k}",))
        self.count += 1

    def tick(self):
        if not self.alive:
            return
        now = time.time()
        if now < self.stop_at:
            for _ in range(3):
                self.add()
        self.phase += 0.4
        for k in range(self.LAYERS):
            vy = 9 + k * 1.5
            sway = math.sin(self.phase + k * 1.3) * 3
            self.canvas.move(f"L{k}", sway, vy)
        self.fallen += 9  # the slowest group's drop: anything older than the screen height is gone
        if self.fallen > self.h + 20 and now > self.stop_at:
            self.destroy()
            return
        if self.tick_no % 30 == 0:  # now and then drop bits below the bottom, in one search
            for rid in self.canvas.find_overlapping(-50, self.h + 5, self.w + 50, self.h + 400):
                self.canvas.delete(rid)
        self.tick_no += 1
        if now < self.stop_at:
            self.fallen = 0
        self.win.after(40, self.tick)

    def destroy(self):
        if self.alive:
            self.alive = False
            self.win.destroy()
            self.win.master.destroy()  # the helper process ends with its confetti


def start_confetti(seconds, around, around_y=0):
    """Confetti runs in its own process: redrawing a big see-through window takes Tk tens of
    milliseconds, and in the pet's own process that would stall the pets' frames."""
    exe = sys.executable
    if exe.lower().endswith("python.exe") and os.path.exists(exe[:-10] + "pythonw.exe"):
        exe = exe[:-10] + "pythonw.exe"
    try:
        return subprocess.Popen([exe, os.path.abspath(__file__), "--confetti", str(int(seconds)), str(int(around)),
                                 str(int(around_y))],
                                creationflags=0x08000000)  # CREATE_NO_WINDOW
    except OSError:
        return None


# ---------- talking to the pet: a small box that opens on demand ----------

HOTKEY_TEXT = "Ctrl+Alt+Space"
HOTKEYS = {  # key: (shown as, virtual keys held together)
    "ctrl+alt+space": ("Ctrl+Alt+Space", (0x11, 0x12, 0x20)),
    "ctrl+shift+space": ("Ctrl+Shift+Space", (0x11, 0x10, 0x20)),
    "ctrl+alt+b": ("Ctrl+Alt+B", (0x11, 0x12, 0x42)),
    "ctrl+shift+b": ("Ctrl+Shift+B", (0x11, 0x10, 0x42)),
    "alt+shift+m": ("Alt+Shift+M", (0x12, 0x10, 0x4D)),
    "none": ("단축키 안 쓰기", ()),
}
SUGGESTIONS = [
    "30분 뒤에 ", "1시간 뒤에 ", "3시에 회의", "내일 9시에 ", "매일 9시에 약 먹기", "평일 10시 회의", "매주 월요일 9시 ",
    "알림 목록", "알림 1번 취소", "할 일 ", "할 일 보고서 금요일까지", "할 일", "1번 끝", "할 일 다 지워",
    "타이머 25", "타이머 50", "쉬자 10", "5분 더", "남은 시간", "타이머 꺼", "오늘 얼마나 집중했어?",
    "다운로드 열어", "바탕화면 열어", "문서 열어", "바로가기", "바로가기 이름 C:\\경로",
    "방해금지 1시간", "방해금지 꺼", "30분 숨어 있어", "나와",
    "간식", "공", "파티", "춤춰", "따라와", "재워", "친구 불러", "친구 토끼", "친구 보내", "수다 떨어", "싸워", "화해해",
    "소리 줄여", "소리 키워", "음소거", "다음 곡", "일시정지", "검색 ", "유튜브 ", "네이버 검색 ", "캡처",
    "날씨", "내일 날씨", "날씨 지역 ", "D-day ", "D-day 시험 12월 20일", "D-day 목록", "D-day 1번 지워",
    "스킨 고양이", "스킨 곰돌이", "클로드 열어", "챗지피티 열어", "제미나이 열어", "AI 열어", "클로드한테 ", "설정 내보내기", "설정 불러오기", "지금 몇 시야", "?",
]
# the help card, by tab: (what to say, what it does, version it came in, runs when clicked?)
# a click runs it straight away; ones that make or change something (○○ blanks, alarms, to-dos) go into the talk box
HELP_TABS = [
    ("놀기", "🎾", "#F7B2D9", [
        ("간식", "간식을 떨어뜨려 줘요", "1.0.0", True), ("공", "공을 던져 줘요", "1.0.0", True),
        ("쓰다듬어", "쓰다듬어 줘요 (하트가 쌓여요)", "1.0.0", True), ("친구 토끼", "친구를 불러요 (3마리까지)", "1.0.0", True),
        ("파티", "다 같이 신나게!", "1.0.0", True), ("수다 떨어", "친구들끼리 수다", "1.0.0", True),
        ("싸워", "티격태격 놀이", "1.0.0", True), ("화해해", "싸운 친구들 화해시키기", "1.0.0", True),
        ("춤춰", "춤추기", "1.0.0", True), ("따라와", "마우스를 따라와요", "1.0.0", True),
    ]),
    ("대화", "💬", "#9FD3C7", [
        ("너네 왜 자?", "평소처럼 말 걸면 대답해요", "1.0.19", True), ("나 왔어", "반겨 줘요", "1.0.19", True),
        ("나 힘들어", "위로해 줘요", "1.0.19", True), ("같이 놀자", "대답하고 진짜 놀아요", "1.0.19", True),
        ("토끼야 배고파?", "이름을 부르면 그 친구만 대답", "1.0.19", True),
        ("내 이름은 ○○", "이름을 기억해요", "1.0.20", False), ("나 ○○ 좋아해", "좋아하는 걸 기억해요", "1.0.20", False),
        ("내가 뭐 좋아하는지 알아?", "기억한 것 보기", "1.0.20", True),
        ("성격", "친구들 성격 보기", "1.0.18", True), ("친밀도", "하트 보기", "1.0.12", True),
        ("레벨", "레벨과 남은 경험치 보기", "1.0.47", True), ("오늘의 놀이", "오늘 뭉치가 하고 싶은 놀이 보기", "1.1.0", True),
        ("단짝 누구야?", "단짝·라이벌 보기", "1.0.20", True),
    ]),
    ("옷장·집", "🏠", "#E8A87C", [
        ("옷장", "옷장이 떨어지고 다 같이 갈아입어요", "1.0.13", True), ("리본 입어", "원하는 옷 입기", "1.0.13", True),
        ("옷 벗어", "원래 모습으로", "1.0.13", True), ("초코 맛으로 바꿔", "도넛·식빵·버거는 옷 대신 맛이 바뀌어요", "1.0.41", True),
        ("고양이한테 왕관 씌워", "친구를 골라서 옷 입히기", "1.0.42", True), ("다 같이 산타 옷 입어", "모두 똑같은 옷", "1.0.42", True), ("뭉치 집", "다 같이 집에 들어가 자요", "1.0.20", True),
        ("일어나", "집에서 자는 친구들 깨우기", "1.0.20", True), ("선물 상자", "산책 선물 모아 보기", "1.0.20", True),
        ("모임 도감", "찾은 모임 보기", "1.0.10", True), ("내 생일은 ○○월 ○○일", "생일에 축하해 줘요", "1.0.12", False),
    ]),
    ("알림·할 일", "⏰", "#F2A0A8", [
        ("30분 뒤에 빨래", "알림 맞추기", "1.0.0", False), ("3시에 회의", "시각으로 알림", "1.0.0", False),
        ("매일 9시에 약 먹기", "매일 알림", "1.0.0", False), ("알림 목록", "알림 보기", "1.0.0", True),
        ("알림 1번 취소", "알림 지우기", "1.0.0", False), ("할 일 보고서 금요일까지", "할 일 적기", "1.0.0", False),
        ("할 일", "할 일 보기", "1.0.0", True), ("1번 끝", "할 일 끝내기", "1.0.0", False),
        ("D-day 시험 12월 20일", "D-day 세기", "1.0.0", False), ("D-day", "D-day 보기", "1.0.0", True),
    ]),
    ("집중", "⏱", "#7FC4F0", [
        ("타이머 25", "25분 집중 타이머", "1.0.0", False), ("쉬자 10", "10분 쉬기", "1.0.0", False),
        ("5분 더", "타이머 늘리기", "1.0.0", False), ("남은 시간", "남은 시간 보기", "1.0.0", True),
        ("오늘 얼마나 집중했어?", "집중 기록", "1.0.0", True),
    ]),
    ("생활", "🌤", "#8FD18A", [
        ("날씨", "오늘 날씨", "1.0.0", True), ("날씨 지역 서울", "날씨 지역 바꾸기", "1.0.0", False),
        ("소리 줄여", "볼륨 줄이기", "1.0.0", True), ("다음 곡", "다음 노래", "1.0.0", True),
        ("일시정지", "재생·일시정지", "1.0.0", True), ("캡처", "화면 캡처", "1.0.0", True),
        ("검색 ○○", "인터넷 검색", "1.0.0", False), ("제주도 항공권 최저가 찾아줘", "찾기 심부름: 알맞은 사이트를 열어 줘요", "1.0.44", True), ("유튜브 ○○", "유튜브 검색", "1.0.0", False),
        ("다운로드 열어", "폴더 열기", "1.0.0", True), ("바로가기 ○○ C:\\폴더", "자주 여는 곳 등록", "1.0.0", False),
        ("3*45+12", "계산하기", "1.0.0", True),
    ]),
    ("뭉치", "⚙", "#B8B0A8", [
        ("방해금지 1시간", "조용히 있기", "1.0.0", False), ("30분 숨어", "잠깐 숨기", "1.0.0", False),
        ("나와", "다시 나오기", "1.0.0", True), ("스킨 고양이", "스킨 바꾸기", "1.0.0", False),
        ("깜짝 이벤트 꺼", "저절로 생기는 이벤트 끄기", "1.0.14", False),
        ("설정", "뭉치 설정 창 열기", "1.0.51", True), ("테마", "테마 바꾸기 (레벨이 오르면 열려요)", "1.1.0", True),
        ("원반 줘", "새 간식·장난감 주기: 붕어빵, 비치볼, 케이크, 원반, 풍선 (레벨이 오르면 열려요)", "1.1.0", True), ("설정 내보내기", "설정 백업", "1.0.0", True), ("업데이트", "새 버전 확인", "1.0.0", True),
        ("클로드 열어", "클로드 열기", "1.0.0", True), ("클로드한테 ○○ 물어봐", "클로드에게 묻기", "1.0.0", False),
    ]),
]


HELP_GROUPS = [  # the help card: (title, colour, examples); ○○ is a blank to fill in
    ("알림", "#F2A0A8", ["30분 뒤에 빨래", "3시에 회의", "매일 9시에 약 먹기", "평일 10시 회의", "알림 목록", "알림 1번 취소"]),
    ("할 일 · D-day", "#F4C542", ["할 일 보고서 금요일까지", "할 일", "1번 끝", "D-day 시험 12월 20일", "D-day"]),
    ("집중 타이머", "#7FC4F0", ["타이머 25", "쉬자 10", "5분 더", "남은 시간", "오늘 얼마나 집중했어?"]),
    ("생활", "#8FD18A", ["날씨", "날씨 지역 서울", "소리 줄여", "다음 곡", "일시정지", "캡처"]),
    ("찾기 · 열기 · 계산", "#C9A7F0", ["○○ 찾아줘", "검색 ○○", "유튜브 ○○", "다운로드 열어", "바로가기 ○○ C:\\폴더", "3*45+12"]),
    ("AI", "#E8A87C", ["클로드 열어", "챗지피티 열어", "제미나이 열어", "AI 열어", "클로드한테 ○○ 물어봐"]),
    ("놀기", "#F7B2D9", ["간식", "공", "파티", "친구 토끼", "수다 떨어", "싸워", "화해해", "춤춰", "따라와", "친밀도",
              "내 생일은 ○○월 ○○일", "옷장", "리본 입어", "옷 벗어", "뭉치 집", "일어나", "선물 상자",
              "단짝 누구야?", "내 이름은 ○○", "나 ○○ 좋아해"]),
    ("뭉치", "#B8B0A8", ["방해금지 1시간", "30분 숨어", "나와", "스킨 고양이", "크기 작게", "이웃 켜", "○○한테 놀러 가", "설정 내보내기", "업데이트"]),
]
HELP_TEXT = ("이렇게 말해 보세요\n"
             "알림  30분 뒤에 빨래 · 3시에 회의 · 매일 9시에 약 먹기 · 평일 10시 회의 · 알림 목록\n"
             "할 일  할 일 보고서 금요일까지 · 할 일 · 1번 끝 · 할 일 다 지워\n"
             "열기  다운로드 열어 · 바로가기 과제 C:\\폴더 · 과제 열어\n"
             "타이머  타이머 40 · 쉬자 10 · 5분 더 · 남은 시간 · 집중 기록\n"
             "계산  3*45+12 · 1.5시간은 몇 분\n"
             "AI  클로드 열어 · 챗지피티 열어 · 제미나이 열어 · AI 열어(내가 쓰는 AI) · 클로드한테 ○○ 물어봐\n"
             "놀기  간식 · 공 · 파티 · 친구 토끼 · 수다 · 싸워 · 방해금지 1시간\n"
             "생활  소리 줄여 · 다음 곡 · 일시정지 · 검색 ○○ · 유튜브 ○○ · 캡처 · 날씨 · D-day 시험 12월 20일\n"
             "기타  30분 숨어 · 나와 · 설정 내보내기 · 설정 불러오기 · Tab 자동완성")
DEFAULT_SHORTCUTS = {
    "다운로드": os.path.join(os.path.expanduser("~"), "Downloads"),
    "바탕화면": None,  # filled in below: the desktop may live in OneDrive
    "문서": os.path.join(os.path.expanduser("~"), "Documents"),
    "사진": os.path.join(os.path.expanduser("~"), "Pictures"),
}
ASK_TAIL = re.compile(r"\s*(좀\s*)?(알려\s*줘|알려\s*주세요|알려\s*줄래|알려|알림|해\s*줘|해\s*주세요|라고)?[.!~ ]*$")
KOREAN_NUM = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6}


def minutes_in(text):
    """'40', '40분', '1시간', '한 시간 반', '반 시간' -> minutes, or None."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(시간|분|h|m)?", text)
    if m:
        n = float(m.group(1))
        unit = m.group(2) or "분"
        mins = n * 60 if unit in ("시간", "h") else n
        if unit in ("시간", "h") and "반" in text[m.end():m.end() + 3]:
            mins += 30
        return int(round(mins))
    m = re.search(r"(한|두|세|네|다섯|여섯)\s*시간", text)
    if m:
        return KOREAN_NUM[m.group(1)] * 60 + (30 if "반" in text[m.end():m.end() + 3] else 0)
    if "반 시간" in text or "반시간" in text:
        return 30
    return None


def when_in(text, now=None):
    """A reminder: '30분 뒤에 빨래', '1시간 후 회의', '3시에 회의', '오후 3시 반에 전화',
    '내일 9시에 과제'. -> (epoch seconds, what) or None."""
    now = time.time() if now is None else now
    t = text.strip()
    m = re.match(r"^(\d+(?:\.\d+)?|한|두|세|네|다섯|여섯|반)\s*(초|분|시간)\s*(반\s*)?(뒤|후|있다가|지나서|뒤에|후에)\s*(에)?\s*(.*)$", t)
    if m:
        n = KOREAN_NUM.get(m.group(1), 0.5 if m.group(1) == "반" else None)
        n = float(m.group(1)) if n is None else n
        unit = {"초": 1, "분": 60, "시간": 3600}[m.group(2)]
        secs = n * unit + (1800 if m.group(3) and m.group(2) == "시간" else 0)
        return now + secs, ASK_TAIL.sub("", m.group(6)).strip()
    m = re.match(r"^(오늘|내일|모레)?\s*(오전|오후|아침|낮|저녁|밤|새벽)?\s*(\d{1,2})\s*시\s*(반|(\d{1,2})\s*분)?\s*(에|쯤|쯤에)?\s+(.*)$",
                 t + " ")
    if m and (m.group(6) or m.group(7).strip() or m.group(1)):
        day, part, hour = m.group(1), m.group(2), int(m.group(3))
        minute = 30 if m.group(4) == "반" else int(m.group(5) or 0)
        if hour > 23 or minute > 59:
            return None
        lt = time.localtime(now)
        base = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        add_days = {"내일": 1, "모레": 2}.get(day, 0)
        if part in ("오후", "저녁", "밤") and hour < 12:
            hours = [hour + 12]
        elif part in ("오전", "아침", "새벽") or hour >= 12:
            hours = [hour % 12 if part in ("오전", "아침", "새벽") else hour]
        elif 1 <= hour <= 6:
            hours = [hour + 12]  # '3시에 회의' means the afternoon, not 3 at night
        else:
            hours = [hour, hour + 12]  # '8시': the next 8 o'clock, morning or evening
        for d in range(add_days, add_days + 3):
            for h in hours:
                at = base + d * 86400 + h * 3600 + minute * 60
                if at > now + 30 or (day and d == add_days):
                    return at, ASK_TAIL.sub("", m.group(7)).strip()
    return None


WEEKDAYS = "월화수목금토일"
REPEAT_NAMES = {"daily": "매일", "weekdays": "평일", "weekends": "주말"}


def repeat_name(rep):
    if rep and rep.startswith("weekly:"):
        return f"매주 {WEEKDAYS[int(rep[7:])]}요일"
    return REPEAT_NAMES.get(rep, "")


def repeat_in(text):
    """'매일 9시에 약 먹기', '평일 10시 회의', '주말 아침 10시 산책', '매주 월요일 9시 보고서',
    '금요일마다 6시 청소' -> (repeat, hour, minute, what) or None."""
    m = re.match(r"^(매일|날마다|평일(?:마다)?|주말(?:마다)?|매주\s*([월화수목금토일])요일|([월화수목금토일])요일마다)\s*(?:에\s*)?"
                 r"(오전|오후|아침|낮|저녁|밤|새벽)?\s*(\d{1,2})\s*시\s*(반|(\d{1,2})\s*분)?\s*(?:에|마다)?\s*(.*)$", text.strip())
    if not m:
        return None
    kind = m.group(1)
    day = m.group(2) or m.group(3)
    rep = ("daily" if kind in ("매일", "날마다") else "weekdays" if kind.startswith("평일")
           else "weekends" if kind.startswith("주말") else f"weekly:{WEEKDAYS.index(day)}")
    part, hour = m.group(4), int(m.group(5))
    minute = 30 if m.group(6) == "반" else int(m.group(7) or 0)
    if hour > 23 or minute > 59:
        return None
    if part in ("오후", "저녁", "밤") and hour < 12:
        hour += 12
    elif part in ("오전", "아침", "새벽"):
        hour %= 12
    elif part is None and 1 <= hour <= 6:
        hour += 12  # '평일 3시 회의': the afternoon
    return rep, hour, minute, ASK_TAIL.sub("", m.group(8)).strip()


def next_repeat(rep, hour, minute, after):
    """The next time a repeating reminder rings, after a moment."""
    lt = time.localtime(after)
    for d in range(0, 9):
        day = time.localtime(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + d, 12, 0, 0, 0, 0, -1)))
        wd = day.tm_wday
        ok = (rep == "daily" or rep == "weekdays" and wd < 5 or rep == "weekends" and wd >= 5
              or rep.startswith("weekly:") and wd == int(rep[7:]))
        at = time.mktime((day.tm_year, day.tm_mon, day.tm_mday, hour, minute, 0, 0, 0, -1))
        if ok and at > after + 1:
            return at
    return after + 86400


def due_in(text, now=None):
    """'보고서 금요일까지', '과제 내일까지', '발표 12월 15일까지', '신청 3일 뒤까지' -> (what, 'YYYY-MM-DD' or None)."""
    now = time.time() if now is None else now
    m = re.match(r"^(.*?)\s*(오늘|내일|모레|글피|(이번\s*주|다음\s*주)?\s*([월화수목금토일])요일|(\d{1,2})\s*월\s*(\d{1,2})\s*일|"
                 r"(\d{1,2})\s*일|(\d+)\s*일\s*(?:뒤|후))\s*까지\s*$", text.strip())
    if not m or not m.group(1).strip():
        return text.strip(), None
    lt = time.localtime(now)
    today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 12, 0, 0, 0, 0, -1))
    word = m.group(2)
    if word in ("오늘", "내일", "모레", "글피"):
        day = today + {"오늘": 0, "내일": 1, "모레": 2, "글피": 3}[word] * 86400
    elif m.group(4):
        want = WEEKDAYS.index(m.group(4))
        ahead = (want - lt.tm_wday) % 7
        if m.group(3) and m.group(3).startswith("다음"):
            ahead = (7 - lt.tm_wday) + want  # the week after this one
        day = today + ahead * 86400
    elif m.group(5):
        mon, dd = int(m.group(5)), int(m.group(6))
        year = lt.tm_year + (1 if (mon, dd) < (lt.tm_mon, lt.tm_mday) else 0)
        day = time.mktime((year, mon, dd, 12, 0, 0, 0, 0, -1))
    elif m.group(7):
        dd = int(m.group(7))
        mon, year = lt.tm_mon, lt.tm_year
        if dd < lt.tm_mday:
            mon, year = (1, year + 1) if mon == 12 else (mon + 1, year)
        day = time.mktime((year, mon, dd, 12, 0, 0, 0, 0, -1))
    else:
        day = today + int(m.group(8)) * 86400
    return m.group(1).strip(), time.strftime("%Y-%m-%d", time.localtime(day))


def due_text(due, now=None):
    """'금 12/12까지 · D-2', '오늘까지!', '기한 지남'."""
    if not due:
        return ""
    now = time.time() if now is None else now
    y, mo, d = (int(x) for x in due.split("-"))
    at = time.mktime((y, mo, d, 12, 0, 0, 0, 0, -1))
    lt = time.localtime(now)
    today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 12, 0, 0, 0, 0, -1))
    left = round((at - today) / 86400)
    if left < 0:
        return "기한 지남"
    if left == 0:
        return "오늘까지!"
    if left == 1:
        return "내일까지"
    return f"{WEEKDAYS[time.localtime(at).tm_wday]} {mo}/{d}까지 · D-{left}"


def as_todo(x):
    """To-dos used to be plain text; now {"text", "due", "told"}."""
    if isinstance(x, dict) and "text" in x:
        return {"text": str(x["text"]), "due": x.get("due"), "told": list(x.get("told", []))}
    return {"text": str(x), "due": None, "told": []}


MEDIA_KEYS = {"down": 0xAE, "up": 0xAF, "mute": 0xAD, "next": 0xB0, "prev": 0xB1, "play": 0xB3}


def press_media(key, times=1):
    """The keyboard's media keys: volume, mute, play/pause, next/previous track. They act on
    whatever plays (YouTube, Spotify, Windows Media Player)."""
    vk = MEDIA_KEYS[key]
    for _ in range(times):
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, 2, 0)  # key up


def open_url(url):
    try:
        os.startfile(url)
        return True
    except OSError:
        return False


def search_url(engine, words):
    import urllib.parse
    q = urllib.parse.quote_plus(words)
    return {"youtube": f"https://www.youtube.com/results?search_query={q}",
            "naver": f"https://search.naver.com/search.naver?query={q}"}.get(engine, f"https://www.google.com/search?q={q}")


# 찾기 심부름: what is asked for -> which kind of site. Checked in this order; the first that fits wins.
ERRANDS = [
    ("flight", r"항공|비행기|비행\s*편|왕복|편도|티켓.*(가는|행)", "항공권"),
    ("hotel", r"호텔|숙소|펜션|리조트|게스트\s*하우스|게하|에어비앤비|모텔|민박|글램핑", "숙소"),
    ("place", r"맛집|카페|근처|주변|가는\s*길|길\s*찾|위치|어디\s*있|병원|약국|주차장|술집|빵집|가볼\s*만한|놀\s*곳|데이트\s*코스", "지도"),
    ("video", r"영상|동영상|유튜브|강의|뮤비|노래\s*듣", "영상"),
    ("news", r"뉴스|소식|기사", "뉴스"),
    ("shop", r"최저가|가격|얼마|쇼핑|사고\s*싶|구매|살\s*(래|만한)|할인|특가|추천\s*템", "쇼핑"),
]
ERRAND_SAY = {"flight": "항공권 찾아볼게요~ ✈", "hotel": "묵을 곳 찾아볼게요~", "place": "지도에서 찾아볼게요~",
              "video": "영상 찾아볼게요~", "news": "뉴스 찾아볼게요~", "shop": "제일 싼 곳 찾아볼게요~",
              "web": "찾아볼게요~"}


def errand_kind(words):
    for kind, pattern, _ in ERRANDS:
        if re.search(pattern, words):
            return kind
    return "web"


def errand_url(words, engine="naver"):
    """The page that answers the errand: the flight and hotel finders, the map, the shops, the news, or a plain search."""
    import urllib.parse
    kind = errand_kind(words)
    if kind == "shop":  # the shops want the thing's name, not "how much"
        words = re.sub(r"\s*(최저가|가격|얼마야|얼마|쇼핑|사고\s*싶어|구매)\s*", " ", words).strip() or words
    q = urllib.parse.quote_plus(words)
    path = urllib.parse.quote(words)
    google = engine == "google"
    return kind, {
        "flight": f"https://www.google.com/travel/flights?q={q}",
        "hotel": f"https://www.google.com/travel/search?q={q}",
        "place": f"https://www.google.com/maps/search/{path}" if google else f"https://map.naver.com/p/search/{path}",
        "video": f"https://www.youtube.com/results?search_query={q}",
        "news": f"https://www.google.com/search?tbm=nws&q={q}" if google
                else f"https://search.naver.com/search.naver?where=news&query={q}",
        "shop": f"https://www.google.com/search?tbm=shop&q={q}" if google
                else f"https://search.shopping.naver.com/search/all?query={q}",
        "web": search_url("google" if google else "naver", words),
    }[kind]


CITIES = {  # the big ones, so a short name always finds the right place
    "서울": (37.5665, 126.978), "부산": (35.1796, 129.0756), "대구": (35.8714, 128.6014),
    "인천": (37.4563, 126.7052), "광주": (35.1595, 126.8526), "대전": (36.3504, 127.3845),
    "울산": (35.5384, 129.3114), "세종": (36.48, 127.289), "제주": (33.4996, 126.5312),
    "수원": (37.2636, 127.0286), "성남": (37.4201, 127.1265), "고양": (37.6584, 126.832),
    "용인": (37.2411, 127.1776), "창원": (35.2281, 128.6811), "청주": (36.6424, 127.489),
    "전주": (35.8242, 127.148), "천안": (36.8151, 127.1139), "포항": (36.019, 129.3435),
    "춘천": (37.8813, 127.7298), "강릉": (37.7519, 128.8761), "원주": (37.3422, 127.9202),
}
WEATHER_WORDS = [((0,), "맑음"), ((1,), "대체로 맑음"), ((2,), "구름 조금"), ((3,), "흐림"), ((45, 48), "안개"),
                 ((51, 53, 55, 56, 57), "이슬비"), ((61, 63, 65), "비"), ((66, 67), "얼어붙는 비"),
                 ((71, 73, 75, 77), "눈"), ((80, 81, 82), "소나기"), ((85, 86), "눈보라"), ((95, 96, 99), "뇌우")]


def weather_word(code):
    for codes, word in WEATHER_WORDS:
        if code in codes:
            return word
    return "알 수 없음"


def get_json(url):
    return json.loads(fetch(url, timeout=10).decode("utf-8"))


def find_city(name):
    """'서울', '해운대구', '춘천시' -> (shown name, latitude, longitude), or None."""
    import urllib.parse
    name = name.strip()
    short = re.sub(r"(특별시|광역시|특별자치시|특별자치도|시)$", "", name)
    if short in CITIES:
        return (short,) + CITIES[short]
    for q in [name, short + "특별시", short + "광역시", short + "시", short + "군", short + "구"]:
        r = get_json("https://geocoding-api.open-meteo.com/v1/search?"
                     + urllib.parse.urlencode({"name": q, "count": 10, "language": "ko", "countryCode": "KR"}))
        found = sorted(r.get("results") or [], key=lambda x: -(x.get("population") or 0))
        if found and (found[0].get("population") or q == name):
            x = found[0]
            return x.get("name", q), x["latitude"], x["longitude"]
    return None


def weather_report(city, lat, lon, day="today"):
    r = get_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                 "&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,"
                 "temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=2")
    d, i = r["daily"], (1 if day == "tomorrow" else 0)
    lo, hi = round(d["temperature_2m_min"][i]), round(d["temperature_2m_max"][i])
    rain = d["precipitation_probability_max"][i] or 0
    word = weather_word(d["weather_code"][i])
    head = (f"{city} 내일: {word}, {lo}~{hi}°" if i else
            f"{city} 지금 {round(r['current']['temperature_2m'])}° {weather_word(r['current']['weather_code'])}"
            f"\n오늘 {word}, {lo}~{hi}°")
    tips = []
    if rain >= 50 or d["weather_code"][i] in (61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
        tips.append(f"비 올 확률 {rain}%, 우산 챙기세요!")
    elif d["weather_code"][i] in (71, 73, 75, 77, 85, 86):
        tips.append("눈 소식이 있어요. 미끄럼 조심!")
    if lo <= -5:
        tips.append("많이 추워요. 따뜻하게 입어요")
    elif hi >= 30:
        tips.append("더워요. 물 많이 마셔요")
    return head + ("\n" + " ".join(tips) if tips else "")


def dday_left(date, now=None):
    now = time.time() if now is None else now
    y, mo, d = (int(x) for x in date.split("-"))
    lt = time.localtime(now)
    today = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 12, 0, 0, 0, 0, -1))
    return round((time.mktime((y, mo, d, 12, 0, 0, 0, 0, -1)) - today) / 86400)


def dday_text(x, now=None):
    left = dday_left(x["date"], now)
    return f"{x['text']} D-day!" if left == 0 else f"{x['text']} D-{left}" if left > 0 else f"{x['text']} (지남)"


def calc_in(text):
    """'3*45+12', '100/7', '2^10', '(3+4)×2=', '1.5시간은 몇 분', '90분은 몇 시간' -> answer text or None."""
    t = text.strip().rstrip("?=").strip()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*시간\s*(은|는|이면)?\s*몇\s*분", t)
    if m:
        v = float(m.group(1)) * 60
        return f"{m.group(1)}시간은 {v:g}분이에요"
    m = re.match(r"^(\d+(?:\.\d+)?)\s*분\s*(은|는|이면)?\s*몇\s*시간", t)
    if m:
        v = float(m.group(1))
        return f"{m.group(1)}분은 {int(v // 60)}시간 {v % 60:g}분 ({v / 60:.2f}시간)이에요"
    t = re.sub(r"^(계산|계산해\s*줘)\s*", "", t)
    expr = t.replace("×", "*").replace("x", "*").replace("X", "*").replace("÷", "/").replace("^", "**").replace(",", "")
    if not re.fullmatch(r"[\d\s.+\-*/()%]+", expr) or not re.search(r"\d\s*(\*\*|[+\-*/%])\s*[\d(]", expr):
        return None
    import ast
    import operator as op
    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow,
           ast.Mod: op.mod, ast.FloorDiv: op.floordiv, ast.USub: op.neg, ast.UAdd: op.pos}

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 100:
                raise ValueError("too big")
            return ops[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.operand))
        raise ValueError("not arithmetic")
    try:
        v = ev(ast.parse(expr, mode="eval").body)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return "그건 계산을 못 하겠어요…"
    if isinstance(v, float):
        v = round(v, 6)
        v = int(v) if v == int(v) else v
    return f"{t.strip()} = {v:,}" if isinstance(v, int) else f"{t.strip()} = {v:,.6g}"


def when_text(at):
    lt, now = time.localtime(at), time.localtime()
    day = "" if lt.tm_yday == now.tm_yday and lt.tm_year == now.tm_year else (
        "내일 " if (at - time.mktime(now[:3] + (0, 0, 0, 0, 0, -1))) < 2 * 86400 else f"{lt.tm_mon}월 {lt.tm_mday}일 ")
    ampm = "오전" if lt.tm_hour < 12 else "오후"
    mm = f" {lt.tm_min}분" if lt.tm_min else ""
    return f"{day}{ampm} {(lt.tm_hour - 1) % 12 + 1}시{mm}"


def desktop_dir():
    """The real desktop folder (it may live in OneDrive)."""
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:
        return buf.value
    return os.path.join(os.path.expanduser("~"), "Desktop")


DEFAULT_SHORTCUTS["바탕화면"] = desktop_dir()


def skin_in(text):
    """A skin named in the text: '토끼' -> '토끼.png'."""
    for name in sorted(skin_files(), key=len, reverse=True):
        if name[:-4] and name[:-4] in text:
            return name
    aliases = {"곰": "곰돌이", "고양": "고양이", "냥": "고양이", 
               "오리": "오리", "돼지": "돼지", "개구리": "개구리", "토끼": "토끼",
               "도너츠": "도넛", "햄버거": "버거", "치킨": "닭", "병아리": "닭", "악마": "데빌", "펭": "펭귄", "토스트": "식빵", "빵": "식빵"}
    for word, name in aliases.items():
        if word in text and name + ".png" in skin_files():
            return name + ".png"
    return None


def parse_command(text):
    """What the person typed -> (action, argument). Plain keyword rules, forgiving about
    spacing and endings ('간식 줘', '타이머 40분 해 줘')."""
    t = text.strip().lower()
    if not t:
        return None, None
    has = lambda *words: any(w in t for w in words)
    off = has("꺼", "끄", "끝", "그만", "취소", "멈춰", "해제", "stop")
    if t in ("?", "도움", "도움말", "help") or has("뭐 할 수", "명령", "할 수 있는", "사용법"):
        return "help", None
    if re.match(r"^(업데이트|새\s*버전|버전)", t):
        return "update", None
    if re.match(r"^(설정|세팅)\s*(내보내기|내보내|저장|백업)", t) or t in ("백업", "백업해 줘"):
        return "export", None
    if re.match(r"^(설정|세팅)\s*(불러오기|불러와|가져오기|가져와|복원)", t):
        return "import", None
    if re.match(r"^(뭉치\s*)?(설정|세팅)\s*(창|열어|열어\s*줘|보여\s*줘|좀)?\s*[?!.~]*$", t):
        return "settings", None
    if re.match(r"^(테마|테마\s*(바꿔|바꾸기|변경|보여\s*줘))\s*[?!.~]*$", t):
        return "settings", None
    # 이웃 뭉치 (before the friend words: '이웃 친구 누구 있어?')
    if re.match(r"^이웃\s*(?:뭉치)?\s*(켜|켜\s*줘|시작|열어)", t):
        return "lan", "on"
    if re.match(r"^이웃\s*(?:뭉치)?\s*(꺼|꺼\s*줘|끄|그만|닫아)", t):
        return "lan", "off"
    if re.match(r"^이웃\s*(?:뭉치)?\s*(?:친구|목록)?\s*(?:누구|뭐)?\s*(?:있어|보여\s*줘|알려\s*줘)?\??$", t):
        return "lan", "list"
    m = re.match(r"^(?:(\d+)\s*(분|시간)\s*(?:동안\s*)?)?(숨어|숨겨|숨기|사라져|안\s*보이게)", t)
    if m:
        n = int(m.group(1)) if m.group(1) else 30
        return "hide", n * 60 if m.group(2) == "시간" else n
    if t in ("나와", "나와 줘", "다시 나와", "다시 보여", "보여 줘", "어디 있어", "어디야"):
        return "unhide", None
    # turning the computer off later
    if re.search(r"(컴퓨터|pc|피시|노트북)\s*(꺼|끄|종료)", t) or re.match(r"^(끄기|종료|셧다운)\s*(예약\s*)?(취소|안\s*해|그만)", t):
        if re.search(r"(취소|안\s*꺼|끄지\s*마|하지\s*마|그만|말아)", t):
            return "shutdown_cancel", None
        when = when_in(t)
        return "shutdown", when[0] if when else None
    # clipboard history
    if re.match(r"^(클립보드|복사)\s*(기록)?\s*(켜|켜\s*줘|시작)", t):
        return "clip_on", None
    if re.match(r"^(클립보드|복사)\s*(기록)?\s*(꺼|꺼\s*줘|그만|끄기)", t):
        return "clip_off", None
    if re.match(r"^(클립보드|복사)\s*(기록)?\s*(지워|비워|삭제)", t):
        return "clip_clear", None
    if re.match(r"^(클립보드|복사\s*기록|복사한\s*(거|것|글))", t):
        return "clip_show", None
    # sound and music
    m = re.match(r"^(소리|볼륨|음량)\s*(좀\s*)?(많이\s*)?(줄여|낮춰|작게|내려|키워|높여|크게|올려)", t)
    if m:
        return "media", ("down" if m.group(4) in ("줄여", "낮춰", "작게", "내려") else "up", 10 if m.group(3) else 5)
    m = re.match(r"^(?:(.+?)\s*(?:한테|에게|네\s*집에|네\s*집|네|집에)\s*)?(?:몰래\s*)?놀러\s*(?:가|가자|가\s*줘|갔다\s*와|가서\s*때려)", t)
    if m:
        return "lan_visit", (m.group(1) or "").strip() or None
    m = re.match(r"^(?:뭉치\s*)?(?:크기|사이즈|몸집)\s*(?:를|좀)?\s*(작게|줄여|보통|원래대로|기본|크게|키워)", t)
    if m:
        w = m.group(1)
        return "size", "small" if w in ("작게", "줄여") else "big" if w in ("크게", "키워") else "normal"
    if re.match(r"^(작아져|작아지자|작아져\s*줘|좀\s*작아져)$", t):
        return "size", "small"
    if re.match(r"^(커져|커지자|커져\s*줘|좀\s*커져)$", t):
        return "size", "big"
    if re.match(r"^(음소거|뮤트|소리\s*(꺼|끄|켜)|음소거\s*(해제|풀어))", t):
        return "media", ("mute", 1)
    if re.match(r"^다음\s*(곡|노래|음악|영상|트랙)", t):
        return "media", ("next", 1)
    if re.match(r"^이전\s*(곡|노래|음악|영상|트랙)", t):
        return "media", ("prev", 1)
    if re.match(r"^(일시\s*정지|재생|다시\s*재생|(노래|음악)\s*(틀어|멈춰|꺼|다시))", t):
        return "media", ("play", 1)
    # screen capture
    if re.match(r"^(화면\s*)?(캡처|캡쳐|스크린\s*샷|스샷)", t):
        return "capture", None
    # web search
    m = re.match(r"^유튜브(?:에서)?\s*(.*?)\s*(검색해\s*줘|검색해|검색|찾아\s*줘|찾아\s*봐|틀어\s*줘|틀어|열어\s*줘|열어)?$", t)
    if m and (m.group(1) or m.group(2) or t == "유튜브"):
        return "search", ("youtube", m.group(1))
    m = re.match(r"^(?:(구글|네이버)(?:에서|에)?\s*)?검색\s+(.+)$", t) or \
        re.match(r"^(?:(구글|네이버)(?:에서|에)?\s*)?(.+?)\s*검색\s*(해\s*줘|해|해\s*봐)?$", t)
    if m and m.group(2).strip():
        return "search", ({"네이버": "naver"}.get(m.group(1), "google"), m.group(2).strip())
    # 찾기 심부름: "○○ 찾아줘", "○○ 알아봐 줘", "○○ 최저가"
    m = re.match(r"^(?:뭉치\s*야?\s*,?\s*)?(.+?)\s*(?:좀\s*)?(찾아\s*(?:봐\s*)?(?:줘|줄래|주세요|와\s*줘)?|찾아\s*봐|알아\s*(?:봐\s*)?(?:줘|줄래|주세요)|알아\s*봐|최저가)\s*[.!?~]*$", t)
    if m and len(m.group(1).strip()) >= 2:
        words = m.group(1).strip()
        words = re.sub(r"\s*(을|를|좀)$", "", words).strip()
        if m.group(2).startswith("최저가"):
            words += " 최저가"
        return "errand", words
    # weather
    m = re.match(r"^(날씨|지역)\s*(지역|도시)?\s*(?:을|를)?\s*(.+?)\s*(?:으로|로)?\s*(바꿔\s*줘|바꿔|설정|정해)?$", t)
    if m and (m.group(2) or m.group(1) == "지역") and m.group(3) not in ("어때", "알려 줘", "알려줘"):
        return "weather_city", m.group(3)
    if re.match(r"^(오늘\s*|지금\s*|내일\s*)?날씨", t):
        return "weather", "tomorrow" if t.startswith("내일") else "today"
    if re.search(r"(깜짝\s*)?이벤트\s*(꺼|끄|그만)", t):
        return "surprises", False
    if re.search(r"(깜짝\s*)?이벤트\s*(켜|다시)", t):
        return "surprises", True
    # the wardrobe
    if re.match(r"^옷\s*장", t) or re.search(r"옷\s*(갈아\s*입|바꿔|골라)", t):
        return "closet", None
    if re.search(r"맛\s*(을|좀)?\s*(바꿔|바꾸|바뀌|변신|골라)", t):
        return "closet", None
    hits = []  # the flavour named first wins ("계란 토스트로" is 계란, not 토스트)
    for flav in {f for fl in FLAVOURS.values() for f in fl}:
        m = re.search(rf"{flav}\s*(맛|버거|도넛|토스트|식빵|패티)?\s*(으로|로)?\s*(바꿔|바뀌어|변신|해\s*줘|될래|돼)", t)
        if m:
            hits.append((m.start(), -len(flav), flav))
    if hits:
        return "flavour", min(hits)[2]
    wear = r"(입|써|씌워|껴|끼워|해\s*줘|달아|할래|채워)"
    for key, words in OUTFIT_WORDS.items():
        if re.search(rf"({words}).*{wear}", t):
            if re.search(r"다\s*(같이|함께)|모두|전부|다들|우리\s*다", t):
                return "closet_all", key
            who = skin_in(re.sub(words, " ", t))
            if who:
                return "closet_for", (who, key)
            return "closet", key
    m = re.search(r"(옷\s*(벗|빼)|원래\s*맛|기본\s*맛)", t)
    if m and skin_in(t[:m.start()]):
        return "undress_for", skin_in(t[:m.start()])
    if re.search(r"옷\s*(벗|빼)|기본\s*옷|맨몸|원래\s*맛|기본\s*맛", t):
        return "undress", None
    # birthday, friendship
    m = re.search(r"생일\D*?(\d{1,2})\s*월\s*(\d{1,2})\s*일", t)
    if m and 1 <= int(m.group(1)) <= 12 and 1 <= int(m.group(2)) <= 31:
        return "birthday", f"{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    if re.search(r"성격", t):
        return "persona", None
    if re.match(r"^(친밀도|하트|우정|얼마나\s*친해|친한\s*정도)", t):
        return "hearts", None
    if re.match(r"^(레벨|경험치|몇\s*레벨|레벨\s*몇)", t):
        return "level", None
    if re.match(r"^(오늘의?\s*놀이|오늘\s*뭐\s*하고\s*놀|오늘\s*할\s*일)", t):
        return "daily", None
    # D-day
    if re.match(r"^(d-?day|디데이)\s*(목록|보여\s*줘|보여|뭐|확인|보기)?\s*[?]?$", t):
        return "dday_list", None
    m = re.match(r"^(d-?day|디데이)\s*(\d+)\s*번?\s*(지워|삭제|취소|빼)", t)
    if m:
        return "dday_del", int(m.group(2))
    m = re.match(r"^(d-?day|디데이)\s+(.+)$", t)
    if m:
        return "dday_add", text.strip()[len(m.group(1)):].strip()
    # reminders
    if re.match(r"^(알림|리마인더)\s*(목록|보여|뭐|있어|확인)?\s*[?]?$", t):
        return "remind_list", None
    m = re.match(r"^(알림|리마인더)\s*(\d+)\s*번?\s*(취소|지워|삭제|빼)", t) or re.match(r"^(\d+)\s*번\s*알림\s*(취소|지워|삭제)", t)
    if m:
        return "remind_cancel", int(m.group(2) if m.group(1) in ("알림", "리마인더") else m.group(1))
    if re.match(r"^(알림|리마인더)\s*(다|전부|모두)\s*(취소|지워|삭제)", t):
        return "remind_cancel", "all"
    every = repeat_in(t)
    if every:
        return "remind_repeat", every
    when = when_in(t)
    if when:
        return "remind", when
    # to-do list
    m = re.match(r"^(\d+)\s*번\s*(끝|완료|했어|했다|다\s*했어|지워|삭제|체크)", t)
    if m:
        return "todo_done", int(m.group(1))
    if re.match(r"^(할\s*일|할일|메모|투두|todo)\s*(목록|보여\s*줘|보여|뭐야|뭐\s*있어|확인|보기)?\s*[?]?$", t):
        return "todo_list", None
    if re.match(r"^(할\s*일|할일|메모|투두)\s*(다|전부|모두)\s*(지워|삭제|끝)", t):
        return "todo_clear", None
    m = re.match(r"^(할\s*일|할일|메모|투두|todo)\s*[:：]?\s*(.+)$", t)
    if m:
        return "todo_add", text.strip()[len(text.strip()) - len(m.group(2)):].strip()
    m = re.match(r"^(.+?)\s*(메모해\s*줘|메모해|적어\s*줘|적어\s*둬|기억해\s*줘|기억해)$", t)
    if m:
        return "todo_add", text.strip()[:len(m.group(1))].strip()
    # calculation
    answer = calc_in(t)
    if answer:
        return "calc", answer
    # focus record
    if has("집중 기록", "공부 기록", "얼마나 집중", "집중했", "얼마나 공부", "공부했", "이번 주 집중"):
        return "focus_log", None
    # shortcuts
    m = re.match(r"^(바로가기|등록)\s+(\S+)\s+(.+)$", text.strip())
    if m and m.group(3).strip().lower() not in ("지워", "삭제", "취소"):
        return "shortcut_add", (m.group(2), m.group(3).strip().strip('"'))
    m = re.match(r"^바로가기\s+(\S+)\s*(지워|삭제|취소)$", t) or re.match(r"^바로가기\s*(지워|삭제)\s+(\S+)$", t)
    if m:
        return "shortcut_del", m.group(1) if m.group(1) not in ("지워", "삭제") else m.group(2)
    if re.match(r"^바로가기\s*(목록|보여|뭐)?.*$", t) and not t.startswith("바로가기 ") or t in ("바로가기 목록", "바로가기 보여 줘"):
        return "shortcut_list", None
    # ask Claude a question
    m = re.match(r"^(클로드|claude)\s*(한테|에게|야|아)?\s*[,:]?\s*(.+?)\s*(물어\s*봐\s*줘|물어\s*봐|물어봐|질문해\s*줘|질문해|라고\s*해\s*줘|전해\s*줘)?$", text.strip(), re.I)
    if m and m.group(3) and not re.fullmatch(r"(열어|열어\s*줘|켜|켜\s*줘|불러|불러\s*줘|띄워|띄워\s*줘)", m.group(3).strip()):
        return "ask_claude", m.group(3).strip()
    # open something
    m = re.match(r"^(.+?)\s*(열어\s*줘|열어\s*봐|열어|실행해\s*줘)$", text.strip()) or re.match(r"^(?:열어|열기)\s+(.+)$", text.strip())
    if m and m.group(1).strip().lower() not in ("클로드", "claude"):
        name = m.group(1).strip().lower().replace(" ", "")
        ai = {"챗지피티": "chatgpt", "챗gpt": "chatgpt", "chatgpt": "chatgpt", "지피티": "chatgpt", "gpt": "chatgpt",
              "제미나이": "gemini", "제미니": "gemini", "gemini": "gemini", "코파일럿": "copilot", "copilot": "copilot",
              "ai": None, "에이아이": None}
        if name in ai:  # one of the AIs (ai: the one they use)
            return "open_ai", ai[name]
        return "open", m.group(1).strip()
    if has("방해", "조용", "dnd"):
        if off:
            return "dnd", 0
        if has("계속", "끌 때까지", "무제한", "쭉"):
            return "dnd", None
        return "dnd", minutes_in(t) or 60
    if has("남은", "남았", "얼마나", "몇 분 남"):
        return "timer_left", None
    if has("더", "연장", "늘려") and has("분", "시간", "타이머", "집중") and not has("더워"):
        return "timer_more", minutes_in(t) or 5
    if has("타이머", "집중", "포모도로", "공부", "일하자", "일할"):
        if off:
            return "timer_off", None
        return "focus", minutes_in(t)
    if has("휴식", "쉬자", "쉴래", "쉬는", "쉬어", "쉴게", "브레이크"):
        if off:
            return "timer_off", None
        return "rest", minutes_in(t)
    if has("도감", "이스터에그", "이스터 에그") or (has("모임") and has("보여", "목록", "뭐", "찾은")):
        return "meetups", None
    if has("친구"):
        if has("보내", "가라", "잘 가", "잘가", "그만", "안녕히", "집에"):
            return "friend_off", skin_in(t)
        return "friend", skin_in(t)
    if has("보내", "집에 가", "잘 가", "잘가") and skin_in(t):
        return "friend_off", skin_in(t)
    if has("스킨", "변신", "옷", "모습", "바꿔") and (skin_in(t) or has("원래", "기본")):
        return "skin", skin_in(t)
    if has("화해", "미안", "사과해", "사과하"):
        return "makeup", None
    if has("싸워", "싸움", "싸우", "티격", "다퉈"):
        return "play", "fight"
    if has("수다", "얘기", "이야기", "대화"):
        return "play", "chat"
    if has("코 인사", "코인사", "킁킁", "뽀뽀", "인사해"):
        return "play", "boop"
    if has("등 넘", "등넘", "뛰어넘", "점프"):
        return "play", "leap"
    if has("술래", "잡기", "쫓아"):
        return "play", "tag"
    if has("같이 춤", "같이춤"):
        return "play", "dance"
    if has("같이 자", "같이자", "낮잠"):
        return "play", "nap"
    if has("파티", "축하", "빵빠레"):
        return "party", None
    for kind, words in (("taiyaki", ("붕어빵",)), ("beachball", ("비치볼", "비치 볼")), ("strawcake", ("케이크",)),
                        ("frisbee", ("원반", "프리스비")), ("balloon", ("풍선",))):
        if has(*words) and not has("만들", "그려"):
            return "treat", kind
    if has("간식", "밥", "배고", "먹어", "먹자", "꿀", "쿠키", "사과"):
        return "snack", None
    if re.search(r"공(?!부)", t) or has("ball"):
        return "ball", None
    if has("춤", "댄스", "흔들"):
        return "dance", None
    if has("따라", "이리 와", "이리와", "일로 와", "와봐", "와 봐", "컴온"):
        return "follow", None
    if has("자자", "재워", "잘 자", "잘자", "자러", "졸려", "자라"):
        return "sleep", None
    if has("창 돌려", "돌려놔", "돌려 놔", "창 복구"):
        return "give_back", None
    if has("장난"):
        if has("커서", "물어"):
            return "prank", "bite"
        if has("창 내", "내려"):
            return "prank", "shove"
        if has("쿵쿵"):
            return "prank", "stomp"
        if has("숨바", "숨어"):
            return "prank", "hide"
        return "prank", None
    if has("숨바꼭질"):
        return "prank", "hide"
    if has("챗지피티", "챗gpt", "chatgpt", "지피티", "gpt"):
        return "open_ai", "chatgpt"
    if has("제미나이", "제미니", "gemini"):
        return "open_ai", "gemini"
    if has("코파일럿", "copilot"):
        return "open_ai", "copilot"
    if has("ai 열어", "ai 켜", "에이아이"):
        return "open_ai", None
    if has("클로드", "claude"):
        return "claude", None
    if has("쓰다듬", "착하", "귀여", "이뻐", "예뻐", "사랑", "좋아해", "최고"):
        return "pat", None
    if has("안녕", "하이", "hi", "hello", "반가"):
        return "chat_hello", None
    if has("고마", "감사", "땡큐", "thank"):
        return "chat_thanks", None
    if has("몇 시", "몇시", "지금 시간"):
        return "chat_time", None
    if has("이름", "누구"):
        return "chat_name", None
    if has("뭐 해", "뭐해", "뭐하"):
        return "chat_doing", None
    return "unknown", None


def take_keyboard(win):
    """Bring a window of ours to the front with the keyboard, even when another program has it.
    Windows refuses SetForegroundWindow to background programs; sharing the input queue of the
    program in front for a moment is the usual way around it."""
    try:
        hwnd = int(win.wm_frame(), 16)
    except (ValueError, tk.TclError):
        return
    front = user32.GetForegroundWindow()
    theirs = user32.GetWindowThreadProcessId(front, None)
    mine = kernel32.GetCurrentThreadId()
    joined = theirs and theirs != mine and user32.AttachThreadInput(mine, theirs, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetActiveWindow(hwnd)
    finally:
        if joined:
            user32.AttachThreadInput(mine, theirs, False)


def time_look(name, hour=None):
    """The look a skin wears at this hour: its json may list [[from_hour, look], ...]."""
    try:
        with open(os.path.join(SKIN_DIR, name[:-4] + ".json"), encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, ValueError):
        return name
    by_time = spec.get("by_time") if isinstance(spec, dict) else None
    if not by_time:
        return name
    hour = time.localtime().tm_hour if hour is None else hour
    pick = by_time[-1][1]  # before the first hour, the last look still holds (late night)
    for start, look in sorted(by_time):
        if hour >= start:
            pick = look
    path = pick + ".png"
    return path if os.path.exists(os.path.join(SKIN_DIR, path)) else name


SIZES = [("small", "작게"), ("normal", "보통"), ("big", "크게")]


def skin_zoom(base):
    """Screen pixels per skin pixel for a skin whose own zoom is base, at the chosen size."""
    size = load_settings().get("size", "normal")
    if size == "small":
        return max(2, base - 1)
    if size == "big":
        return base + 1
    return base


def load_skin_set(name):
    """The skin, its mood pictures (name_happy.png, ...) and its cheek spots."""
    name = skin_look(name)
    base = name[:-4]
    root, _, flav = base.partition("@")
    spec = {}
    try:
        with open(os.path.join(SKIN_DIR, root + ".json"), encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, ValueError):
        pass
    if flav in FLAVOURS.get(root, ()):  # a flavour: the food's own json, with its own spots for caps
        spec.update(spec.get("flavours", {}).get(flav, {}))
    zoom = skin_zoom(int(spec.get("zoom", SKIN_ZOOM)))  # screen pixels per skin pixel
    skin = load_skin(os.path.join(SKIN_DIR, name), zoom)
    skin["moods"] = {}
    for mood in MOODS:
        path = os.path.join(SKIN_DIR, f"{base}_{mood}.png")
        if os.path.exists(path):
            skin["moods"][mood] = load_skin(path, zoom)
    skin["cheeks"] = [(0.28, 0.62), (0.72, 0.62)]  # fractions of the frame
    fw, fh = skin["w"] / zoom, skin["h"] / zoom
    skin["cheeks"] = [(x / fw, y / fh) for x, y in spec.get("cheeks", [])] or skin["cheeks"]
    skin["look"] = base
    skin["head"] = head_of(skin["right"][0])
    if spec.get("head"):  # where hats go, when the top of the picture is not the head (a raised trident)
        skin["head"] = (float(spec["head"][0]), float(spec["head"][1]) * zoom)
    skin["wear"] = wear_spots(skin, spec)
    # how far the head rises in each frame, in skin pixels (the devil on top hops off its friend):
    # hats and glasses go up with it
    skin["lift"] = [int(v) for v in spec.get("lift", [])]
    skin["shift"] = [int(v) for v in spec.get("shift", [])]  # the same for the clothes on the body
    # moves of its own, played once through (the devil's pitchfork jab): name_poke.png
    skin["acts"] = []
    for act in spec.get("acts", []):
        path = os.path.join(SKIN_DIR, f"{base}_{act}.png")
        if os.path.exists(path):
            skin["moods"][act] = load_skin(path, zoom)
            skin["acts"].append(act)
    # walking pictures of another look, chosen now and then (the devil glancing back, sneaking): name_alt.png
    skin["alts"] = {}
    for alt in spec.get("alts", []):
        path = os.path.join(SKIN_DIR, f"{base}_{alt}.png")
        if os.path.exists(path):
            skin["alts"][alt] = load_skin(path, zoom)
    # what a move puts beside the frame (the devil on top falling off to the side): name_act_side.png,
    # frames {act: width} wide, left of the frame facing right
    skin["sides"] = {}
    for act, sw in spec.get("sides", {}).items():
        path = os.path.join(SKIN_DIR, f"{base}_{act}_side.png")
        if os.path.exists(path):
            skin["sides"][act] = load_skin(path, zoom, int(sw))
    # moves its fitted clothes have columns of their own for, after the walking ones: {act: first column}
    skin["fit_acts"] = {k: int(v) for k, v in spec.get("fit_acts", {}).items()}
    skin["loops"] = set(spec.get("loops", []))  # played round and round (the donut rolling)
    skin["bare"] = set(spec.get("bare", []))    # moves the clothes can't follow: off for a moment
    skin["bare_body"] = set(spec.get("bare_body", []))  # moves that cover the neck: only the neckwear goes
    # a look of its own while resting in a mood (the cat sleeps curled up in a ball): {"sleepy": "curl"}
    skin["poses"] = {}
    for mood, pose in spec.get("poses", {}).items():
        path = os.path.join(SKIN_DIR, f"{base}_{pose}.png")
        if os.path.exists(path):
            skin["poses"][mood] = load_skin(path, zoom)
    return skin


def head_of(img):
    """The top of the picture's head and the middle of it there: (x fraction, y pixels)."""
    w, h = img.width(), img.height()
    step = max(1, w // 32)
    for y in range(0, h, step):
        xs = [x for x in range(0, w, step) if not img.transparency_get(x, y)]
        if xs:
            return ((min(xs) + max(xs)) / 2 / w, y)
    return (0.5, 0)


def skin_marks(mood, tick, w, h, top, dy, cheeks, has_picture):
    """Expression marks drawn over any skin: (x, y, w, h, color) in window pixels."""
    z = SKIN_ZOOM * 2  # one mark pixel: twice a skin pixel, to read at a glance
    out = []
    wob = 1 if (tick // 8) % 2 else 0
    if mood == "idle" and (tick // 50) % 4 == 0:  # humming now and then
        x, y = w * 0.8, top - 5 * z + wob * z
        out += [(x + z, y, z, 4 * z, "#FFFFFF"), (x + z, y, 2 * z, z, "#FFFFFF"), (x - z, y + 3 * z, 2 * z, 2 * z, "#FFFFFF")]
    if not has_picture and mood in ("love", "happy", "party", "bite", "held"):
        for cx, cy in cheeks:  # blush
            x, y = cx * w, top + dy + cy * h
            u = SKIN_ZOOM  # blush stays small: 3 skin pixels wide
            out += [(x - 1.5 * u, y, 3 * u, u, PINK)]
    if mood == "working":  # sweat drop sliding down the side
        y = top + dy + h * 0.15 + ((tick // 3) % 6) * z
        out += [(w * 0.9, y, z, 2 * z, BLUE), (w * 0.9 - z, y + 2 * z, 3 * z, z, BLUE)]
    if mood in ("oops", "held"):  # "!" and twitch lines
        out += [(w * 0.88, top - 3 * z, z, 3 * z, GOLD), (w * 0.88, top + z, z, z, GOLD),
                (w * 0.05, top + h * 0.2, 2 * z, z, LIGHT), (w * 0.03, top + h * 0.3, 2 * z, z, LIGHT)]
    if mood == "angry":  # anger mark and steam
        out += glyph(VEIN, w * 0.72, top + dy - z, z, RED)
        if (tick // 5) % 2:
            out += [(w * 0.1, top + dy - 2 * z, 2 * z, z, LIGHT), (w * 0.05, top + dy - 4 * z, 2 * z, z, LIGHT)]
    if mood == "cry":  # tears dripping off the cheeks
        for cx, cy in cheeks:
            out.append((cx * w, top + dy + 0.55 * h + ((tick // 3) % 5) * z, z, z, BLUE))
    if mood == "confused":
        out += glyph(QMARK, w * 0.78, top - 7 * z + wob * z, z, GOLD)
    if mood == "meh":  # a sigh drifting away
        k = (tick // 6) % 3
        out.append((w * 0.85 + k * z, top + dy + h * 0.45 - k * z, z, z, LIGHT))
    if mood == "sneeze" and (tick // 4) % 2:  # twitching nose
        out += [(w * 0.9, top + dy + h * 0.35, 2 * z, z, LIGHT), (w * 0.93, top + dy + h * 0.47, 2 * z, z, LIGHT)]
    if mood == "eat":  # crumbs
        out.append((w * 0.6 + ((tick // 4) % 3) * z, top + dy + h * 0.6 + ((tick // 2) % 4) * z, z, z, GOLD))
    if mood in ("happy", "party", "star"):  # sparkles
        for i, (fx, fy) in enumerate([(0.05, 0.1), (0.95, 0.25), (0.12, 0.75), (0.9, 0.7)]):
            if (tick // 6 + i) % 2:
                x, y = fx * w, top + fy * h
                out += [(x, y - z, z, 3 * z, GOLD), (x - z, y, 3 * z, z, GOLD)]
    if mood == "love":  # floating heart
        x, y = w * 0.78, top - 4 * z - wob * z
        out += [(x, y, z, z, RED), (x + 2 * z, y, z, z, RED), (x, y + z, 3 * z, z, RED), (x + z, y + 2 * z, z, z, RED)]
    if mood == "sleepy":
        x, y = w * 0.75, top - 5 * z + wob * z
        out += [(x, y, 3 * z, z, LIGHT), (x + 2 * z, y + z, z, z, LIGHT), (x + z, y + 2 * z, z, z, LIGHT), (x, y + 3 * z, 3 * z, z, LIGHT)]
    if mood == "thinking":
        for i in range(3):
            out.append((w * 0.65 + i * 3 * z, top - 2 * z - (wob if i % 2 else 0) * z, z, z, LIGHT))
    if mood == "dizzy":
        a = tick / 4
        for k in range(3):
            out.append((w / 2 + w * 0.35 * math.cos(a + k * 2.1), top - 2 * z + 2 * z * math.sin(a + k * 2.1), z, z, GOLD))
    if mood in ("mischief", "bite"):  # little horns of a prankster
        out += [(w * 0.3, top + dy - 2 * z, z, 2 * z, RED), (w * 0.3 + z, top + dy - 3 * z, z, z, RED),
                (w * 0.7, top + dy - 2 * z, z, 2 * z, RED), (w * 0.7 - z, top + dy - 3 * z, z, z, RED)]
    return out


# ----- 이웃 뭉치: pets on the same Wi-Fi visit each other. Off unless the person turns it on. -----
# Safety: only friends both people accepted (a 4-digit code checked on both screens) can visit;
# every visit is signed with the pair's own key and works once; private network addresses only;
# a few visits an hour; never while busy, hidden or in do-not-disturb; nothing but tiny messages travels.
LAN_PORT = 47231          # everyone's hello goes here (UDP broadcast on the local network)
LAN_MAGIC = "munchi-lan-1"
LAN_MAX_PACKET = 1400
LAN_HELLO_EVERY = 5       # seconds between hellos
LAN_GONE = 20             # no hello for this long: not here any more
LAN_VISITS_FRIEND = 3     # visits taken from one friend in an hour
LAN_VISITS_ALL = 6        # from all friends together in an hour
LAN_VISIT_GAP = 120       # seconds between two visits from the same friend
LAN_SEND_GAP = 60         # and before going out to the same friend again
# what a visiting munchi can get for its prank, and how it tells about it back home
LAN_HURT = {
    "thrown": ["흑흑… {name}네 갔다가 붙잡혀서 휙 던져졌어요…", "{name}네서 날아갔어요… 빙글빙글 너무 무서웠어요 ㅠㅠ",
               "콩 하고 도망치려다가 잡혀서 던져졌어요… 엉덩이 아파요"],
    "caught": ["{name}네 뭉치한테 잡혀서 꿀밤 맞았어요… 아파요 ㅠㅠ", "도망치다 잡혔어요… 꿀밤 콩 맞았어요 흑흑",
               "{name}네 뭉치 엄청 빨라요… 잡혀서 혼났어요 ㅠㅠ"],
    "grabbed": ["{name}네서 덜렁 들려서 쫓겨났어요… 창피해요", "{name}네 주인님한테 붙잡혔어요… 심장 떨어질 뻔했어요",
                "잡혀서 대롱대롱 매달렸어요… 무서웠어요 ㅠㅠ"],
}
LAN_CLOCK = 300           # a signed message this far from now (either way) is thrown away
# RFC 3526 group 14 (2048-bit MODP, a safe prime) for the pairing key exchange
DH_P = int("FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A08798E3404DD"
           "EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
           "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F"
           "83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
           "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6955817183995497CEA956AE515D2261898FA0510"
           "15728E5A8AACAA68FFFFFFFFFFFFFFFF", 16)


def lan_private(ip):
    """Only addresses of a home or office network (and this computer, for trying it out)."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.version == 4 and (a.is_private or a.is_link_local) and not a.is_unspecified and not a.is_multicast


def lan_mac(key_hex, msg):
    body = json.dumps({k: v for k, v in msg.items() if k != "mac"}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hmac.new(bytes.fromhex(key_hex), body.encode("utf-8"), hashlib.sha256).hexdigest()


def lan_key(secret, their_pub):
    """The pair's shared key from my secret and their public number (Diffie-Hellman)."""
    pub = int(their_pub, 16)
    if not 2 <= pub <= DH_P - 2:
        raise ValueError("bad public number")
    shared = pow(pub, secret, DH_P)
    return hashlib.sha256(shared.to_bytes(256, "big") + b"munchi-neighbour").hexdigest()


def lan_code(key_hex):
    """The 4-digit code both screens show while pairing: the same only when nobody sits in between."""
    return "%04d" % (int(hashlib.sha256(bytes.fromhex(key_hex) + b"code").hexdigest(), 16) % 10000)


def lan_clean(text, most=16):
    text = "".join(ch for ch in str(text or "") if ch.isprintable()).strip()
    return text[:most] or "뭉치"


def lan_broadcasts():
    """x.y.z.255 for each of this computer's network addresses (as well as 255.255.255.255)."""
    out = []
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if lan_private(ip) and not ip.startswith("127."):
                out.append(ip.rsplit(".", 1)[0] + ".255")
    except OSError:
        pass
    return out


class Lan:
    """Two UDP sockets: one hears everyone's hello on LAN_PORT, one is this pet's own door."""

    def __init__(self):
        self.hello = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.door = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.hello.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.hello.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self.hello.bind(("", LAN_PORT))
            self.door.bind(("", 0))
        except OSError:
            self.close()
            raise
        self.port = self.door.getsockname()[1]
        self.where = ["255.255.255.255"] + lan_broadcasts()
        for s in (self.hello, self.door):
            s.setblocking(False)

    def shout(self, msg):
        data = json.dumps(msg, ensure_ascii=False).encode("utf-8")
        for to in self.where:
            try:
                self.hello.sendto(data, (to, LAN_PORT))
            except OSError:
                pass

    def send(self, addr, msg):
        try:
            self.door.sendto(json.dumps(msg, ensure_ascii=False).encode("utf-8"), addr)
        except OSError:
            pass

    def read(self, most=40):
        out = []
        for s in (self.hello, self.door):
            for _ in range(most):
                try:
                    data, addr = s.recvfrom(4096)
                except ConnectionResetError:  # Windows says so after a message to a closed door: go on
                    continue
                except OSError:
                    break
                if len(data) > LAN_MAX_PACKET or not lan_private(addr[0]):
                    continue
                try:
                    msg = json.loads(data.decode("utf-8"))
                except (UnicodeDecodeError, ValueError):
                    continue
                if (isinstance(msg, dict) and msg.get("m") == LAN_MAGIC and isinstance(msg.get("t"), str)
                        and isinstance(msg.get("id"), str) and 0 < len(msg["id"]) <= 16):
                    out.append((msg, addr))
        return out

    def close(self):
        for s in (self.hello, self.door):
            try:
                s.close()
            except OSError:
                pass


def skin_files():
    os.makedirs(SKIN_DIR, exist_ok=True)
    names = [f for f in os.listdir(SKIN_DIR) if f.lower().endswith(".png")]
    # a mood picture (name_happy.png) belongs to its skin, not a skin of its own
    # a time-of-day look (name@아침.png) is worn by its skin, not picked on its own
    # and so is any other picture of a skin's own (name_curl.png asleep, name_poke.png, ...): moves, not skins
    own = {f[:-4] for f in names}
    return sorted(f for f in names if "@" not in f and not any(f[:-4].endswith("_" + m) for m in MOODS)
                  and not ("_" in f and f[:-4].rsplit("_", 1)[0] in own))


# ---------- the pet ----------

class Pet:
    outfit = None  # the clothes it has on, a key of OUTFITS
    talk_until = 0.0  # while they answer you, nobody chatters over it
    house = home = trip = None
    memo = {}
    exit_dir = 0  # stomping off home in a huff: which way
    visitor = None  # a neighbour's pet on a visit: {"name", "phase": in | bonk | flee, "until"}
    lan = None  # the network, while 이웃 뭉치 is on (main pet only)
    def __init__(self, master=None, friend_of=None, skin=None):
        self.fresh = not os.path.exists(SETTINGS_FILE)  # a brand-new 뭉치 (looked at before anything saves)
        self.W, self.H, self.FOOT = DEFAULT_SIZE
        self.friend_of = friend_of  # the main pet, when this one is its friend
        self.friends = []  # the friends, on the main pet (oldest first)
        self.skit_until = 0.0
        self.dress, self.closet = None, None
        self.house, self.home, self.trip = None, None, None  # 뭉치 집 on screen; going home to sleep; out for a walk
        self.next_gift, self.last_gift = time.time() + 600, time.time()
        self.memo = load_settings().get("memo", {})
        self.next_surprise, self.last_surprise = time.time() + 300, time.time()  # going to change clothes; the wardrobe out on the screen
        self.slide_until, self.bob = 0.0, (0.0, 4, 0)  # a habit going on: sliding; bobbing (until, period, px)
        self.last_bond = 0.0
        self.root = tk.Tk() if master is None else tk.Toplevel(master)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", KEY)
        self.root.configure(bg=KEY)
        self.canvas = tk.Canvas(self.root, width=self.W, height=self.H, bg=KEY, highlightthickness=0, cursor="hand2")
        self.canvas.pack()

        left, top, right, bottom = work_area()
        self.x = float(random.randint(left + 50, max(left + 51, right - self.W - 50)))
        self.y = float(top)
        self.vx, self.vy = 0.0, 0.0
        self.dir = 1
        # walk | held | fall | rest | climb | hang | chase | bite | shove | stomp | hide | follow
        self.state = "fall"
        self.state_until = 0.0
        self.step = 0
        self.tick = 0
        self.pause = 0
        self.platform = None  # hwnd the pet stands on, None for the taskbar
        self.platforms = []
        self.climb_to = 0.0

        self.file_mood, self.note = "idle", ""
        self.code_xp = 0  # from Claude Code, through state.json
        self.level = level_of(int(load_settings().get("desk_xp", 0) or 0))
        self.local_mood, self.local_until = None, 0.0
        self.state_mtime = 0.0
        self.last_note = ""

        self.press = None
        self.trail = []
        self.clicks = []
        self.rubs = []
        self.last_rub_x = None
        self.last_rub_dir = 0

        self.pranks_on = tk.BooleanVar(value=True)
        self.next_prank = time.time() + random.uniform(40, 90)
        self.target = None  # window of a prank
        self.bitten_at = None  # where we last put the cursor
        self.shoved = []  # windows we minimized, newest last
        self.shake_origin = None

        self.items = []  # snacks and balls lying about
        self.goal = None  # the item the pet is after
        self.goal_until = 0.0
        self.kicks = 0
        self.last_kick = 0.0
        self.last_touch = time.time()
        self.next_lonely = time.time() + 600
        self.throws = []
        self.tickles = []
        self.grumpy = None  # what it will be cross about when it lands

        self.tag_target, self.tag_until, self.flee_until = None, 0.0, 0.0
        self.comfort_until = 0.0  # back from a prank gone wrong: wants a pat
        self.play = None  # playing with the friend: {"kind", "partner", "phase", "until"}
        self.sulk = None  # after a quarrel: {"with", "until"}; then they make up when they meet
        self.party_until = 0.0
        self.hat = random.choice(HAT)
        self.confetti = None
        self.next_tag = time.time() + random.uniform(15, 30)
        self.rush_text = ""
        settings = load_settings()
        self.focus_until, self.focus_kind = 0.0, None
        self.focus_min = int(settings.get("focus_min", FOCUS_MIN))
        self.break_min = int(settings.get("break_min", BREAK_MIN))
        self.remind_on = tk.BooleanVar(value=settings.get("remind", True))
        self.next_remind = time.time() + REMIND_EVERY
        self.last_done = None  # when Claude last finished a long turn
        self.greeted = set()
        self.next_hour_check = 0.0
        until = settings.get("dnd_until", 0)  # -1: until turned off
        self.dnd_until = math.inf if until == -1 else float(until or 0)
        self.last_asked = 0.0  # when the person last used the menu

        set_ui_theme(load_settings().get("theme", "cocoa"))
        self.theme_var = tk.StringVar(value=load_settings().get("theme", "cocoa"))
        self.bubble = tk.Toplevel(self.root)
        self.bubble.overrideredirect(True)
        self.bubble.attributes("-topmost", True)
        self.bubble_label = tk.Label(self.bubble, text="", bg=T("#2B2522"), fg=T("#F4EDE8"),
                                     font=("Malgun Gothic", 10), padx=8, pady=4, wraplength=320)
        self.bubble_label.pack()
        self.bubble.withdraw()
        self.bubble_until = 0.0
        self.bubble_size, self.bubble_at = (0, 0), None
        self.bubble_since = 0.0
        self.bubble_shown = False
        self.ask_box = None
        saved = load_settings()
        self.reminders = [r for r in saved.get("reminders", []) if isinstance(r, dict) and "at" in r]
        self.todos = [as_todo(x) for x in saved.get("todos", [])]
        self.shortcuts = dict(saved.get("shortcuts", {}))
        self.focus_log = dict(saved.get("focus_log", {}))
        self.focus_started = 0.0
        self.waiting_since, self.waiting_tool, self.wait_told = None, "", (None, 0)
        self.battery_told, self.next_battery = 100, 0.0
        self.hidden_by, self.user_hide_until, self.missed = None, 0.0, []
        self.next_update_check = time.time() + 90
        saved_more = load_settings()
        self.ddays = [x for x in saved_more.get("ddays", []) if isinstance(x, dict) and "date" in x]
        self.city = saved_more.get("weather_city")  # [name, lat, lon]
        self.morning_after = time.time() + 20  # let the hello come first
        self.meet_at, self.meetup_last = None, {}
        self.weather, self.next_weather = None, time.time() + 30  # (kind, code, temp) now
        self.event_cap = None
        self.shutdown_at, self.shutdown_sent = None, False
        self.away_since, self.away_log = None, []
        self.clips, self.clip_seq = [], 0
        self.clip_on = bool(saved_more.get("clip_history", False))
        self.quiet_frames = 0
        self.update_result = None  # filled by the update thread
        self.tray = None
        self.ask_history, self.ask_pos = [], 0
        self.hotkey_down = False
        self.win_at = None
        self.next_frame = time.perf_counter()
        self.lan_near, self.lan_pending, self.lan_seen, self.lan_got, self.lan_sent, self.lan_asks = {}, {}, {}, [], {}, {}
        self.lan_next_hello, self.lan_dialog = 0.0, False

        self.menu = tk.Menu(self.root, tearoff=0)
        if friend_of is not None:
            self.build_friend(skin)
            return
        self.claude_here = has_claude()
        self.double_var = tk.StringVar(value=load_settings().get("double", "auto"))
        self.menu.add_command(label=self.level_line(), command=lambda: self.say(self.level_report(), 4, True))
        self.menu.add_command(label="말 걸기…", command=self.open_ask)
        self.ai_var = tk.StringVar(value=load_settings().get("ai", "claude"))
        if self.ai_var.get() not in AI_NAMES:
            self.ai_var.set("claude")
        self.ai_menu = tk.Menu(self.menu, tearoff=0, postcommand=self.fill_ai_menu)  # in 뭉치 설정 now
        double = tk.Menu(self.menu, tearoff=0)
        for key, label in DOUBLE_CHOICES:
            double.add_radiobutton(label=label, value=key, variable=self.double_var,
                                   command=lambda: save_settings(double=self.double_var.get()))
        self.hotkey = load_settings().get("hotkey", "ctrl+alt+space")
        if self.hotkey not in HOTKEYS:
            self.hotkey = "ctrl+alt+space"
        self.hotkey_var = tk.StringVar(value=self.hotkey)
        keys = tk.Menu(self.menu, tearoff=0)
        for key, (label, _) in HOTKEYS.items():
            keys.add_radiobutton(label=label, value=key, variable=self.hotkey_var, command=self.set_hotkey)
        self.settings_menu = tk.Menu(self.menu, tearoff=0)
        self.keys_menu = keys
        self.settings_menu.add_cascade(label="말 걸기 단축키", menu=keys)
        self.settings_menu.add_cascade(label="더블클릭하면…", menu=double)
        pick_ai = tk.Menu(self.menu, tearoff=0)
        for key, name, _ in AIS:
            pick_ai.add_radiobutton(label=name + ("…" if key == "custom" else ""), value=key, variable=self.ai_var,
                                    command=lambda k=key: self.pick_ai(k))
        self.settings_menu.add_cascade(label="내가 쓰는 AI (더블클릭하면 열려요)", menu=pick_ai)
        self.size_var = tk.StringVar(value=load_settings().get("size", "normal"))
        sizes = tk.Menu(self.menu, tearoff=0)
        for key, label in SIZES:
            sizes.add_radiobutton(label=label, value=key, variable=self.size_var, command=lambda k=key: self.set_size(k))
        self.settings_menu.add_cascade(label="크기", menu=sizes)
        self.errand_var = tk.StringVar(value=load_settings().get("errand_site", "naver"))
        sites = tk.Menu(self.menu, tearoff=0)
        for key, label in (("naver", "네이버 (지도·쇼핑·뉴스)"), ("google", "구글")):
            sites.add_radiobutton(label=label, value=key, variable=self.errand_var, command=lambda k=key: self.set_errand_site(k))
        self.settings_menu.add_cascade(label="찾기 심부름 사이트", menu=sites)
        self.clip_var = tk.BooleanVar(value=bool(load_settings().get("clip_history", False)))
        self.settings_menu.add_checkbutton(label="클립보드 기록 (복사한 글 10개 기억, 끄면 잊어요)", variable=self.clip_var,
                                           command=lambda: self.run_command("클립보드 기록 켜" if self.clip_var.get()
                                                                            else "클립보드 기록 꺼"))
        self.surprise_var = tk.BooleanVar(value=load_settings().get("surprises", True))
        self.settings_menu.add_checkbutton(label="깜짝 이벤트 (가끔 공·간식·옷장이 저절로 나타나요)", variable=self.surprise_var,
                                           command=lambda: save_settings(surprises=self.surprise_var.get()))
        self.house_var = tk.BooleanVar(value=load_settings().get("house_night", True))
        self.settings_menu.add_checkbutton(label="밤에는 뭉치 집에서 자기 (오래 자리를 비우면)", variable=self.house_var,
                                           command=lambda: save_settings(house_night=self.house_var.get()))
        self.auto_update_var = tk.BooleanVar(value=load_settings().get("auto_update", True))
        self.settings_menu.add_checkbutton(label="자동 업데이트", variable=self.auto_update_var,
                                           command=lambda: save_settings(auto_update=self.auto_update_var.get()))
        self.settings_menu.add_command(label=f"지금 업데이트 확인 (v{VERSION})",
                                       command=lambda: self.check_update(by_hand=True))
        self.settings_menu.add_separator()
        self.settings_menu.add_command(label="설정 내보내기 (바탕화면에 파일로)", command=self.export_settings)
        self.settings_menu.add_command(label="설정 불러오기…", command=self.import_settings)
        self.menu.add_separator()
        self.menu.add_command(label="간식 주기", command=self.snack)
        self.menu.add_command(label="공 던져 주기", command=self.play_ball)
        self.closet_menu = tk.Menu(self.menu, tearoff=0, postcommand=self.fill_closet_menu)
        self.menu.add_cascade(label="옷장", menu=self.closet_menu)
        play = tk.Menu(self.menu, tearoff=0)
        play.add_command(label="오늘의 놀이", command=self.show_daily)
        play.add_separator()
        play.add_command(label="쓰다듬기", command=self.pat)
        play.add_command(label="춤춰!", command=lambda: (self.play_done("dance"), self.antic("dance")))
        play.add_command(label="따라와!", command=lambda: (self.play_done("follow"), self.follow()))
        play.add_command(label="파티하자!", command=lambda: (self.play_done("party"), self.start_party("파티다~!")))
        play.add_command(label="재우기", command=lambda: (self.play_done("sleep"), self.set_local("sleepy", 20, "쿨쿨…")))
        play.add_separator()
        play.add_command(label="뭉치 집 부르기", command=lambda: self.summon_house(night=False))
        play.add_command(label="선물 상자", command=self.show_gifts)
        self.play_menu = play
        self.menu.add_cascade(label="같이 놀기", menu=play)
        timer = tk.Menu(self.menu, tearoff=0)
        focus = tk.Menu(timer, tearoff=0)
        for m in FOCUS_CHOICES:
            focus.add_command(label=minutes_text(m), command=lambda m=m: self.start_timer("focus", m))
        focus.add_separator()
        focus.add_command(label="직접 정하기…", command=lambda: self.ask_timer("focus"))
        rest = tk.Menu(timer, tearoff=0)
        for m in BREAK_CHOICES:
            rest.add_command(label=minutes_text(m), command=lambda m=m: self.start_timer("break", m))
        rest.add_separator()
        rest.add_command(label="직접 정하기…", command=lambda: self.ask_timer("break"))
        self.timer_menu = timer
        timer.add_command(label="집중 시작", command=lambda: self.start_timer("focus", self.focus_min))
        timer.add_cascade(label="집중 시간 고르기", menu=focus)
        timer.add_cascade(label="쉬는 시간 고르기", menu=rest)
        timer.add_separator()
        timer.add_command(label="5분 더", command=lambda: self.extend_timer(5))
        timer.add_command(label="남은 시간 보기", command=self.tell_timer)
        timer.add_command(label="타이머 끄기", command=self.stop_timer)
        timer.add_separator()
        timer.add_checkbutton(label="1시간마다 물·스트레칭 알림", variable=self.remind_on,
                              command=lambda: save_settings(remind=self.remind_on.get()))
        self.menu.add_cascade(label="집중 · 방해 금지", menu=timer)
        self.dnd_menu = tk.Menu(timer, tearoff=0)
        self.dnd_menu.add_command(label="30분 동안", command=lambda: self.set_dnd(30))
        self.dnd_menu.add_command(label="1시간 동안", command=lambda: self.set_dnd(60))
        self.dnd_menu.add_command(label="2시간 동안", command=lambda: self.set_dnd(120))
        self.dnd_menu.add_command(label="끌 때까지", command=lambda: self.set_dnd(None))
        self.dnd_menu.add_separator()
        self.dnd_menu.add_command(label="방해 금지 끄기", command=lambda: self.set_dnd(0))
        timer.add_separator()
        timer.add_cascade(label="방해 금지", menu=self.dnd_menu)
        timer.add_command(label="30분 숨기 (트레이 아이콘으로 불러와요)", command=lambda: self.hide_for(30))
        self.friend_menu = tk.Menu(self.menu, tearoff=0, postcommand=self.fill_friend_menu)
        self.menu.add_cascade(label="친구 · 이웃 뭉치", menu=self.friend_menu)
        self.lan_var = tk.BooleanVar(value=False)
        self.lan_menu = tk.Menu(self.friend_menu, tearoff=0, postcommand=self.fill_lan_menu)
        if not load_settings().get("lan_id"):
            save_settings(lan_id=secrets.token_hex(6), lan_name="뭉치#%04d" % secrets.randbelow(10000))
        if load_settings().get("lan_on"):
            self.root.after(3000, lambda: self.lan_start(quiet=True))
        pranks = tk.Menu(play, tearoff=0)
        pranks.add_checkbutton(label="장난 모드", variable=self.pranks_on)
        pranks.add_separator()
        pranks.add_command(label="커서 물고 도망", command=lambda: self.start_prank("bite"))
        pranks.add_command(label="창 내려버리기", command=lambda: self.start_prank("shove"))
        pranks.add_command(label="창 위에서 쿵쿵", command=lambda: self.start_prank("stomp"))
        pranks.add_command(label="숨바꼭질", command=lambda: self.start_prank("hide"))
        play.add_separator()
        play.add_cascade(label="장난", menu=pranks)
        play.add_command(label="창 돌려놔", command=self.give_back)
        self.skin = None
        self.skin_name = None
        self.skin_menu = tk.Menu(self.menu, tearoff=0, postcommand=self.fill_skin_menu)  # in 뭉치 설정 now
        self.settings_win = None
        self.menu.add_separator()
        self.menu.add_command(label="뭉치 설정…", command=self.open_settings)
        self.menu.add_command(label="뭉치 보내기 (종료)", command=self.quit)

        c = self.canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Double-Button-1>", self.on_double)
        c.bind("<Button-3>", self.on_menu)
        c.bind("<Motion>", self.on_hover)

        self.read_state()
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                saved = json.load(f).get("skin")
            had_settings = True
        except (OSError, ValueError):
            saved, had_settings = None, False
        if saved and saved in skin_files():  # (a move picture picked by mistake once: back to the default)
            self.set_skin(saved, quiet=True)
        elif had_settings and not self.fresh and not saved and OLD_DEFAULT_SKIN in skin_files():
            self.set_skin(OLD_DEFAULT_SKIN, quiet=True)  # been with the bear all along: the bear stays
        elif os.path.exists(os.path.join(SKIN_DIR, DEFAULT_SKIN)):
            self.set_skin(DEFAULT_SKIN, quiet=True)
        self.start_tray()
        self.tick_errors = 0
        self.root.after(TRIAL_SECONDS * 1000, self.settle_in)
        back = load_settings().get("rolled_back")
        if back:
            save_settings(rolled_back=None)
            self.root.after(2500, lambda: self.say(f"새 버전 v{back}이 잘 안 켜져서 v{VERSION}으로 돌아왔어요.\n"
                                                   "다음 새 버전이 나오면 다시 받을게요", 6, True))
        hello = greeting(time.localtime().tm_hour)
        extra = []
        if self.todos:
            extra.append(f"할 일 {len(self.todos)}개")
        today = [r for r in self.reminders if time.localtime(r["at"]).tm_yday == time.localtime().tm_yday]
        if today:
            extra.append(f"오늘 알림 {len(today)}개")
        self.say(hello + (f" ({', '.join(extra)} 있어요)" if extra else ""), 4 if extra else 3)
        if len(sys.argv) > 1:  # e.g. `desktop_pet.pyw bite`: try one prank right away
            acts = {"snack": self.snack, "ball": self.play_ball, "dance": lambda: self.antic("dance"),
                    "friend": self.toggle_friend, "dnd": lambda: self.set_dnd(1),
                    "party": lambda: self.start_party("파티다~!"), "done": lambda: self.announce("다 했어요! (시험)"),
                    "timer": lambda: (self.start_timer("focus"), setattr(self, "focus_until", time.time() + 3)),
                    "sneeze": lambda: self.antic("sneeze"), "confused": lambda: self.antic("confused")}
            self.root.after(2500, acts.get(sys.argv[1], lambda: self.start_prank(sys.argv[1])))
        self.root.after(6000, self.warm_fonts)
        self.guide_card = self.mission_card = None
        self.root.after(4500, self.maybe_first_run)
        self.loop()

    def build_friend(self, skin):
        """The friend: same pet, a smaller menu, no pranks, its own skin."""
        self.pranks_on = tk.BooleanVar(value=False)
        self.menu.add_command(label="쓰다듬기", command=self.pat)
        plays = tk.Menu(self.menu, tearoff=0)
        for kind, label in PLAYS.items():
            plays.add_command(label=label, command=lambda k=kind: self.start_play(k, self))
        self.menu.add_cascade(label="같이 놀기", menu=plays)
        self.menu.add_separator()
        self.menu.add_command(label="집에 보내기", command=lambda: self.friend_of.send_home(self))
        self.skin, self.skin_name = None, None
        c = self.canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Button-3>", self.on_menu)
        c.bind("<Motion>", self.on_hover)
        self.set_skin(skin, quiet=True)
        self.x = self.friend_of.x + random.choice([-1, 1]) * random.randint(120, 260)
        level = heart_level(self.hearts())
        hello = (["보고 싶었어!!", "나 왔어~ 제일 친한 친구!", "기다렸지? 헤헤"] if level >= 3 else
                 ["또 왔어요~", "반가워! 오늘도 놀자"] if level >= 1 else ["친구 왔다!", "놀러 왔어요~", "안녕! 같이 놀자"])
        if not getattr(self.friend_of, "sorry_arrival", False):
            self.say(random.choice(hello), force=True)
        if level >= 3:
            self.set_local("love", 3)
        self.loop()

    @property
    def friend(self):
        """The first friend: what the one-friend code talks to."""
        return self.friends[0] if self.friends else None

    def group(self):
        main = self.friend_of or self
        return [main] + [f for f in main.friends if getattr(f, "alive", True)]

    def others(self):
        return [p for p in self.group() if p is not self]

    def next_to(self, o):
        """Is the other one standing on the same ground as this one?"""
        return (o.state in ("walk", "rest", "eat") and o.platform == self.platform and abs(o.y - self.y) < 12
                and getattr(o, "alive", True))

    def room(self, o):
        return (self.W + o.W) / 2 * 0.75  # how close two may stand: a little overlap of the edges, no more

    def in_the_way(self, dx):
        """The friend just ahead that one more step of dx would walk into, if any."""
        cx = self.x + self.W / 2
        for o in self.others():
            if self.next_to(o):
                gap = (o.x + o.W / 2) - cx
                if gap * dx > 0 and abs(gap) < self.room(o) + abs(dx):
                    return o
        return None

    def spread_out(self, l, r):
        """Pets do not stand on top of each other: two that overlap each take a small step apart."""
        if self.play is not None or self.sulk is not None or self.visitor is not None or self.trip is not None:
            return
        cx = self.x + self.W / 2
        for o in self.others():
            if not self.next_to(o) or o.play is not None or o.visitor is not None:
                continue
            gap = (o.x + o.W / 2) - cx
            if abs(gap) < self.room(o) * 0.9:
                away = -1 if gap > 0 or (gap == 0 and id(self) < id(o)) else 1
                self.x = max(l, min(r - self.W, self.x + away * (4 if abs(gap) < self.room(o) * 0.4 else 2)))
                break

    def talk_key(self, now):
        """Who this pet is talking with: pets in the same game may talk over each other."""
        if self.skit_until > now:
            return "skit"
        if self.play is not None:
            return frozenset((id(self), id(self.play["partner"])))
        if self.partying():
            return "party"
        if self.sulk is not None:  # the quarrel's last words
            return frozenset((id(self), id(self.sulk["with"])))
        if self.tag_target is not None:
            return frozenset((id(self), id(self.tag_target)))
        chaser = next((o for o in self.others() if o.tag_target is self), None)
        if chaser is not None:
            return frozenset((id(self), id(chaser)))
        return None

    def floor_taken(self):
        """With three pets or more, one conversation at a time: someone else is talking about something else."""
        group = self.group()
        if len(group) < 3:
            return False
        now = time.time()
        main = group[0]
        if now - self.last_touch < 3 or (self is main and now - main.last_asked < 3):
            return False  # an answer to the person
        if self.talk_key(now) is not None:
            return False  # its lines in a game or a show always come out
        return any(o.bubble_until > now for o in self.others())

    def fill_closet_menu(self):
        """Right-click → 옷장: everyone at random, one friend in a chosen outfit, or everyone in the same."""
        m = self.closet_menu
        m.delete(0, "end")
        m.add_command(label="옷장 부르기 (다 같이 아무거나)", command=self.summon_closet)
        m.add_separator()
        for p in self.group():
            if not p.skin_name:
                continue
            sub = tk.Menu(m, tearoff=0)
            name = p.skin_name[:-4]
            if p.is_food():
                now = flavour_of(name)
                for f in FLAVOURS[name]:
                    sub.add_command(label=("✓ " if f == now else "    ") + FLAVOUR_NAMES[f],
                                    command=lambda p=p, f=f: self.summon_closet(f, only=[p]))
                m.add_cascade(label=f"{name} 맛 바꾸기", menu=sub)
                continue
            have = p.outfits_for()
            for k in OUTFITS:
                if k == "냄비" or OUTFIT_RULES.get(k, ("",))[0] == "egg":
                    continue
                if k in have:
                    sub.add_command(label=("✓ " if p.outfit == k else "    ") + k,
                                    command=lambda p=p, k=k: self.summon_closet(k, only=[p]))
                else:
                    sub.add_command(label="    " + k + " (아직 잠겨 있어요)", state="disabled")
            sub.add_separator()
            sub.add_command(label="옷 벗기", command=p.take_off, state="normal" if p.outfit else "disabled")
            m.add_cascade(label=f"{name}{' (나)' if p is self else ''} 옷 고르기", menu=sub)
        dressers = [p for p in self.group() if p.skin_name and not p.is_food()]
        if len(dressers) >= 2:
            same = tk.Menu(m, tearoff=0)
            have = set().union(*(set(p.outfits_for()) for p in dressers))
            for k in OUTFITS:
                if k != "냄비" and k in have:
                    same.add_command(label=k, command=lambda k=k: self.summon_closet(k, everyone=True))
            m.add_separator()
            m.add_cascade(label="다 같이 똑같이 입기", menu=same)

    def fill_friend_menu(self):
        m = self.friend_menu
        m.delete(0, "end")
        if not self.friends:
            m.add_command(label="아무나 불러 줘", command=lambda: self.call_friend(None))
            m.add_separator()
            for name in skin_files():
                m.add_command(label=name[:-4] + " 부르기", command=lambda n=name: self.call_friend(n))
        else:
            names = ", ".join(f.skin_name[:-4] if f.skin_name else "?" for f in self.friends)
            m.add_command(label=f"지금 친구 ({len(self.friends)}/{MAX_FRIENDS}): {names}", state="disabled")
            for kind, label in PLAYS.items():
                m.add_command(label=label, command=lambda k=kind: self.start_play(k, self))
            m.add_separator()
            more = tk.Menu(m, tearoff=0)
            for name in skin_files():
                more.add_command(label=name[:-4], command=lambda n=name: self.call_friend(n))
            full = len(self.friends) >= MAX_FRIENDS
            m.add_cascade(label="친구 더 부르기" + (" (가장 먼저 온 친구가 돌아가요)" if full else ""), menu=more)
            home = tk.Menu(m, tearoff=0)
            for f in self.friends:
                home.add_command(label=f.skin_name[:-4] if f.skin_name else "?", command=lambda f=f: self.send_home(f))
            m.add_cascade(label="한 명 보내기", menu=home)
            m.add_command(label="모두 보내기", command=self.toggle_friend)
        m.add_separator()
        m.add_command(label="모임 도감", command=self.show_meetups)
        m.add_separator()
        m.add_cascade(label="이웃 뭉치 (같은 와이파이)", menu=self.lan_menu)

    def call_friend(self, name):
        self.mission("friend")
        self.play_done("friend")
        self.last_asked = time.time()
        if len(self.friends) >= MAX_FRIENDS:  # full: the one who came first goes home
            old = self.friends.pop(0)
            old.say("다음에 또 놀자~", 1.2, force=True)
            old.root.after(900, old.destroy)
        if name is None:
            here = {self.skin_name} | {f.skin_name for f in self.friends}
            names = [n for n in skin_files() if n not in here] or skin_files()
            if not names:
                self.say("부를 친구가 없어요…", 2)
                return
            name = random.choice(names)
        self.friends.append(Pet(self.root, friend_of=self, skin=name))
        self.next_tag = time.time() + random.uniform(10, 20)
        self.meet_at = time.time() + 6  # a new face: see whether a meetup happens

    def send_home(self, f):
        if f not in self.friends:
            return
        self.friends.remove(f)
        f.end_play()
        f.say("안녕~ 또 올게!", 1.5, force=True)
        f.root.after(1200, f.destroy)

    def toggle_friend(self):
        if self.friends:
            for f in list(self.friends):
                self.send_home(f)
            self.say("친구들 갔다…" if len(self.group()) == 1 else "친구 갔다…", 1.5)
            return
        self.call_friend(None)

    # ----- party: confetti, hats, dancing, cake -----

    def start_party(self, cheer, seconds=15):
        main = self.friend_of or self
        main.last_asked = time.time()
        if not main.friends:  # a party needs a friend, even in do-not-disturb: the person asked for it
            main.call_friend(None)
            main.friend.say("파티? 나도 갈래!", 2)
        now = time.time()
        if main.party_until > now + 2:  # already partying: stretch it, one more cheer, no second party
            for pet in main.group():
                pet.party_until = max(pet.party_until, now + seconds / 2)
            main.root.after(1200, lambda: main.say(cheer, 2.5, True))
            return
        everyone = main.group()
        if main.confetti is None or main.confetti.poll() is not None:
            mid = sum(p.x + p.W / 2 for p in everyone) / len(everyone)
            main.confetti = start_confetti(min(10, seconds), mid, main.y + main.H / 2)
        for i, pet in enumerate(everyone):
            pet.party_until = now + seconds
            pet.hat = random.choice(HAT)
            pet.release_cursor() if pet is main else None
            if pet.state in ("chase", "bite", "shove", "stomp", "hide", "follow"):
                pet.state = "fall"
            pet.goal, pet.tag_target, pet.flee_until, pet.play = None, None, 0.0, None
            pet.set_local("party", seconds - 4)
            pet.pause = int((seconds - 4) * 1000 / FRAME_MS)
            pet.root.after(400 + i * 900, lambda p=pet, c=(cheer if i == 0 else None): p.say(
                c or random.choice(["빵빠레~!", "신난다~!", "축하해!"]), 2.5))
        main.root.after(int((seconds - 4) * 1000), main.party_cake)

    def party_cake(self):
        if time.time() < self.party_until + 1:
            self.drop_item("cake", 25)
            self.say(random.choice(["케이크다!", "마무리는 케이크!"]), 2)

    def partying(self):
        return time.time() < self.party_until

    # ----- playing together -----

    def free(self):
        if self.home is not None or self.trip is not None:
            return False
        return self.free_()

    def free_(self):
        return (getattr(self, "alive", True) and self.state in ("walk", "rest") and not self.goal and self.play is None
                and self.dress is None and not self.exit_dir
                and self.sulk is None and self.skit_until <= time.time()
                and self.tag_target is None and time.time() >= self.flee_until and self.visitor is None)

    def start_play(self, kind, asked_by=None, partner=None):
        """Start a game with the friend. asked_by: the pet whose menu asked (it talks first)."""
        main = self.friend_of or self
        everyone = main.group()
        if len(everyone) < 2:
            return False
        if asked_by is not None:
            if partner is None:
                main.last_asked = time.time()
            a = asked_by
            rest = [p for p in everyone if p is not a]
            b = partner if partner in rest else next(
                (p for p in sorted(rest, key=lambda p: random.random()) if p.free()), rest[0])
            for p in (a, b):  # the person asked: drop what they were doing
                if p.state == "walk":
                    p.goal, p.tag_target, p.flee_until, p.play = None, None, 0.0, None
        else:
            pair = [p for p in everyone if p.free()]
            if len(pair) < 2:
                return False
            a, b = random.sample(pair, 2)
        if not (a.free() and b.free()):
            if asked_by is not None:
                asked_by.say("지금은 바빠요~", 1.5)
            return False
        main.note_pair(a, b, kind)
        if kind == "tag":
            self.start_tag(a, b)
            return True
        now = time.time()
        a.play = {"kind": kind, "partner": b, "phase": "go", "until": now + 12}
        # in leapfrog only the jumper runs; the other waits to be jumped over
        b.play = {"kind": kind, "partner": a, "phase": "wait" if kind == "leap" else "go", "until": now + 12}
        if kind == "leap":
            b.say(random.choice(["엎드려 있을게!", "넘어 봐~"]), 1.5)
        return True

    def start_meetup(self, first_time=False):
        """Friends who have something in common meet: a little show, and a page in the meetup book."""
        main = self.friend_of or self
        everyone = main.group()
        if len(everyone) < 2 or main.dnd() or any(p.skit_until > time.time() for p in everyone):
            return False
        found = load_settings().get("meetups_found", [])
        skins = [p.skin_name[:-4] if p.skin_name else "" for p in everyone]
        hit = find_meetup(skins, found)
        if hit is None:
            return first_time  # nothing in common: nothing to wait for
        egg, who = hit
        cast = [everyone[i] for i in who]
        if not all(p.free() for p in cast):
            return False
        last = main.meetup_last.get(egg["id"], 0)
        if time.time() - last < (3 if first_time else 20) * 60:
            return False
        main.meetup_last[egg["id"]] = time.time()
        now = time.time()
        lines = egg["lines"]
        length = 3.5 + len(lines) * 1.8 + 4
        anchor = cast[0]
        for i, p in enumerate(cast):  # gather round the one who starts
            p.skit_until = now + length
            if p is not anchor:
                p.play = {"kind": "meet", "partner": anchor, "phase": "go", "until": now + 3.5, "gap": 0.8 + 0.7 * i}
        later = main.root.after
        start = 3500
        for i, (text, mood) in enumerate(lines):
            who_says = cast[i % len(cast)]
            later(start + i * 1800, lambda w=who_says, t=text, m=mood: getattr(w, "alive", True) and w.set_local(m, 2.4, t))
        for p in cast:  # stand still for the show
            later(start - 200, lambda p=p: setattr(p, "pause", int((len(lines) * 1.8 + 1) * 1000 / FRAME_MS)))
        end = start + len(lines) * 1800
        later(end, lambda: self.meetup_finale(egg, cast, everyone))
        if egg["id"] not in found:
            found = found + [egg["id"]]
            save_settings(meetups_found=found)
            later(end + 2600, lambda: main.say(f"✨ 새 모임 발견: {egg['name']}! (모임 도감에 {len(found)}번째로 적었어요)", 4, True))
        return True

    def meetup_finale(self, egg, cast, everyone):
        main = self.friend_of or self
        later = main.root.after
        alive = [p for p in cast if getattr(p, "alive", True)]
        if not alive:
            return
        kind = egg["finale"]
        for p in alive:
            p.bond(2)
        if kind == "cake":
            alive[0].drop_item("cake", 25)
            for p in alive:
                p.hop(-7)
        elif kind == "fly":
            for i, p in enumerate(alive):
                later(i * 120, lambda p=p: (p.set_local("star", 1.5), p.hop(-13)))
            later(1700, lambda: alive[0].set_local("meh", 2.5, "…아무도 못 나네"))
            later(3600, lambda: alive[-1].set_local("happy", 2.5, "그래도 점프는 최고야!"))
        elif kind == "dance":
            for p in alive:
                p.pause = 160
                p.set_local("star", 5)
            later(500, lambda: alive[-1].say("♪ 둠칫둠칫 농장 리듬~", 2.5))
        elif kind == "hop":
            for i, p in enumerate(alive):
                later(i * 300, lambda p=p: p.hop(-9))
        elif kind == "nap":
            for p in alive:
                p.pause = 600
                p.set_local("sleepy", 20)
            later(800, lambda: alive[-1].say("쿨쿨…", 2))
        elif kind == "chase" and len(alive) >= 2:
            self.start_tag(alive[0], alive[1])
        elif kind == "twins" and len(alive) >= 2:
            for p in alive[:2]:
                p.hop(-10)
                p.set_local("happy", 3)
            later(700, lambda: alive[0].say("헤헤, 우리 쌍둥이다!", 2.5))
        # every member of a three-kind meetup here: the full set
        kinds = egg.get("members", set())
        here = {p.skin_name[:-4] for p in everyone if p.skin_name}
        if len(kinds) == 3 and kinds <= here and not egg.get("must"):
            def full():
                if main.confetti is None or main.confetti.poll() is not None:
                    mid = sum(p.x + p.W / 2 for p in alive) / len(alive)
                    main.confetti = start_confetti(5, mid, main.y + main.H / 2)
                alive[0].say("완전체다~!!", 2.5, True)
            later(2400, full)

    def show_meetups(self):
        found = set(load_settings().get("meetups_found", []))
        everything = MEETUPS + UNIFORMS
        names = [egg["name"] for egg in everything if egg["id"] in found]
        if not names:
            self.say("모임 도감이 아직 비어 있어요. 친구들이랑 놀다 보면 뭔가 생길지도…?", 4, True)
            return
        rows = [f"모임 도감 (찾은 모임 {len(names)}개)"] + ["✨ " + n for n in names]
        self.say("\n".join(rows), 6 + len(names), True)

    def end_play(self):
        p = self.play
        self.play = None
        if p and p["partner"].play and p["partner"].play.get("partner") is self:
            p["partner"].play = None

    def run_play(self, now, l, r):
        p = self.play
        o = p["partner"]
        if not getattr(o, "alive", True) or now > p["until"] or o.state in ("held", "rush"):
            self.end_play()
            return
        cx, ox = self.x + self.W / 2, o.x + o.W / 2
        if p["phase"] in ("wait", "act", "ready"):
            self.dir = 1 if ox > cx else -1  # face the friend
            return
        close = {"boop": 0.55, "leap": 0.9}.get(p["kind"], 0.95) * (self.W + o.W) / 2 * p.get("gap", 1)
        if abs(ox - cx) > close:
            self.dir = 1 if ox > cx else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * 3.6))
            if self.tick % 5 == 0:
                self.step += 1
            return
        self.dir = 1 if ox > cx else -1
        p["phase"] = "ready"
        theirs = o.play["phase"] if o.play else "wait"
        if p["kind"] == "meet":
            return  # gathered: the show starts on its own clock
        if theirs in ("ready", "wait") or p["kind"] == "share":
            self.act(p["kind"], o)

    def act(self, kind, o):
        """Both have met: do the thing."""
        if kind != "meet":
            self.bond(1)
            o.bond(1)
        for pet in (self, o):
            if pet.play:
                pet.play["phase"], pet.play["until"] = "act", time.time() + 8
        later = self.root.after
        if kind == "boop":
            self.set_local("love", 3, random.choice(["킁킁", "콕!", "안녕~"]))
            o.set_local("love", 3)
            later(900, lambda: o.say(random.choice(["반가워!", "헤헤 간지러워", "킁킁~"]), 2))
            later(2600, lambda: (self.end_play(), self.hop(-5), o.hop(-5)))
        elif kind == "chat":
            lines = random.choice(CHATS)
            for i, (text, mood) in enumerate(lines):
                who = self if i % 2 == 0 else o
                later(i * 1900, lambda w=who, t=text, m=mood: w.set_local(m, 2.2, t))
            later(len(lines) * 1900 + 300, self.end_play)
        elif kind == "dance":
            self.end_play()
            for pet, line in ((self, "같이 춤추자!"), (o, "♪ 둠칫둠칫")):
                pet.pause = 140
                pet.set_local("star", 4.5)
            self.say("같이 춤추자!", 2)
            later(700, lambda: o.say(random.choice(["♪ 둠칫둠칫", "신난다~!", "룰루~"]), 2))
        elif kind == "nap":
            self.end_play()
            for pet in (self, o):
                pet.pause = 600
                pet.set_local("sleepy", 20)
            self.say("같이 낮잠 자자…", 2)
            later(1500, lambda: o.say("쿨쿨…", 2))
        elif kind == "leap":
            self.end_play()
            self.say(random.choice(["영차!", "점프~!", "넘는다!"]), 1.2)
            self.state, self.platform = "fall", None
            self.vy, self.vx = -12, self.dir * 6.5
            o.set_local("oops", 1.5)
            later(900, lambda: o.set_local("happy", 2, random.choice(["우와~ 높다!", "나도 해 볼래!", "멋지다!"])))
        elif kind == "share":
            self.end_play()
            o.say("반 나눠 줄게!", 1.8)
            self.state, self.state_until = "eat", time.time() + 2.4
            later(1000, lambda: self.say(random.choice(["고마워!", "냠냠, 최고야", "너밖에 없어~"]), 1.8))
        elif kind == "fight":
            lines = random.choice(FIGHTS)
            for i, (text, mood) in enumerate(lines):
                who = self if i % 2 == 0 else o
                later(i * 1700, lambda w=who, t=text, m=mood: w.set_local(m, 2.2, t))
            later(len(lines) * 1700, lambda: self.quarrel_end(o, pusher=self if len(lines) % 2 else o))
            watchers = [w for w in self.others() if w is not o and w.free()]
            for i, w in enumerate(watchers):  # the rest look on, and one says something when it is over
                later(600 + i * 400, lambda w=w: w.set_local("oops", len(lines) * 1.7))
            if watchers:
                w = next((x for x in watchers if x.trait("peacemaker")), None) or random.choice(watchers)
                later(len(lines) * 1700 + 2200, lambda: w.free() and (w.set_local("cry", 2.5), w.say(
                    random.choice(["얘들아 싸우지 마~ 사이좋게 지내자!", "내가 화해시켜 줄게!"] if w.trait("peacemaker")
                                  else ["싸우지 마~", "얘들아 화해해…", "둘 다 진정해!"]), 2.5, force=True)))
        elif kind == "jealous":
            self.end_play()
            self.set_local("cry", 2, "나도 쓰다듬어 줘!")
            later(1300, lambda: o.say("헤헤, 같이 받자", 1.6))

    # ----- the talk box -----

    def poll_hotkey(self):
        keys = HOTKEYS.get(self.hotkey, HOTKEYS["ctrl+alt+space"])[1]
        if not keys:
            return
        down = all(user32.GetAsyncKeyState(k) & 0x8000 for k in keys)
        if down and not self.hotkey_down:
            if self.ask_box is None:
                self.open_ask()
            else:
                self.close_ask()
        self.hotkey_down = down

    def open_ask(self):
        self.mission("talk")
        if self.ask_box is not None:
            self.ask_box.focus_force()
            return
        self.last_asked = time.time()
        box = tk.Toplevel(self.root)
        box.overrideredirect(True)
        box.attributes("-topmost", True)
        box.configure(bg=T("#2B2522"), highlightthickness=1, highlightbackground=T("#7A6A60"))
        tk.Label(box, text=f"뭉치에게 말하기  ·  ?  할 수 있는 말  ·  Esc 닫기", bg=T("#2B2522"), fg=T("#C2B6AD"),
                 font=("Malgun Gothic", 9), anchor="w").pack(fill="x", padx=8, pady=(5, 0))
        entry = tk.Entry(box, width=26, bg=T("#3A322E"), fg=T("#F4EDE8"), insertbackground=T("#F4EDE8"),
                         relief="flat", font=("Malgun Gothic", 10))
        entry.pack(padx=8, pady=(3, 2), ipady=3)
        hint = tk.Label(box, text="", bg=T("#2B2522"), fg=T("#B0A49B"), font=("Malgun Gothic", 9), anchor="w")
        hint.pack(fill="x", padx=8, pady=(0, 6))
        self.ask_matches = []
        self.update_hint(entry, hint)
        entry.bind("<KeyRelease>", lambda e: self.update_hint(entry, hint) if e.keysym not in ("Up", "Down") else None)
        entry.bind("<Tab>", lambda e: self.complete_hint(entry, hint))
        entry.bind("<Return>", lambda e: self.submit_ask(entry.get()))
        entry.bind("<Escape>", lambda e: self.close_ask())
        entry.bind("<Up>", lambda e: self.ask_recall(entry, -1))
        entry.bind("<Down>", lambda e: self.ask_recall(entry, 1))
        box.bind("<FocusOut>", lambda e: self.root.after(150, self.close_if_unfocused))
        self.ask_box, self.ask_entry = box, entry
        self.ask_pos = len(self.ask_history)
        box.update_idletasks()
        bw, bh = box.winfo_reqwidth(), box.winfo_reqheight()
        l, t, r, b = self.where()
        x = int(self.x + self.W / 2 - bw / 2)
        y = int(self.y) - bh - 44  # above the pet, leaving the bubble its place
        if y < t:
            y = int(self.y + self.H + 6)
        x = max(l + 4, min(r - bw - 4, x))
        box.geometry(f"+{x}+{max(t, y)}")
        self.pause = max(self.pause, 10 ** 6)  # stand still and listen
        if self.state == "walk":
            self.dir = 1 if self.x < x else -1
        self.set_local("happy", 2.5, random.choice(["네, 듣고 있어요!", "뭐 해 줄까요?", "말씀하세요~"]))
        box.lift()
        self.ask_opened = time.time()
        take_keyboard(box)
        entry.focus_force()
        box.after(80, lambda: (take_keyboard(box), entry.focus_force()) if self.ask_box is box else None)
        box.after(1000, self.watch_ask)

    def watch_ask(self):
        """Close a box nobody is typing in: no keyboard and empty for a while."""
        box = self.ask_box
        if box is None:
            return
        try:
            focused = box.focus_get()
        except (KeyError, tk.TclError):
            focused = None
        if focused is None and not self.ask_entry.get() and time.time() - self.ask_opened > 12:
            self.close_ask()
            return
        box.after(1000, self.watch_ask)

    def update_hint(self, entry, hint):
        q = entry.get().strip()
        if not q:
            self.ask_matches = []
            hint.config(text="예: 30분 뒤에 빨래 · 할 일 · 파티   (Tab 자동완성)")
            return
        starts = [x for x in SUGGESTIONS if x.startswith(q) and x.strip() != q]
        inside = [x for x in SUGGESTIONS if q in x and x not in starts and x.strip() != q]
        seen, self.ask_matches = set(), []
        for x in starts + inside:
            if x.strip() not in seen and len(self.ask_matches) < 3:
                seen.add(x.strip())
                self.ask_matches.append(x)
        hint.config(text=("Tab → " + "  ·  ".join(x.strip() for x in self.ask_matches)) if self.ask_matches else "")

    def complete_hint(self, entry, hint):
        if self.ask_matches:
            entry.delete(0, "end")
            entry.insert(0, self.ask_matches[0])
            entry.icursor("end")
            self.update_hint(entry, hint)
        return "break"  # keep the focus in the box

    def open_settings(self, tab=None):
        """뭉치 설정: what is picked or turned on and off, in tabs. The right-click menu keeps the playing."""
        main = self.friend_of or self
        if main is not self:
            return main.open_settings(tab)
        self.close_settings()
        self.close_help()
        bg, box, text_fg, dim, accent, off = T("#2B2522"), T("#3A322E"), T("#F4EDE8"), T("#C2B6AD"), T("#E07B53"), T("#5A4E48")
        win = tk.Toplevel(self.root)
        self.settings_win = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.0)
        win.configure(bg=bg, highlightthickness=1, highlightbackground=T("#7A6A60"))
        top = tk.Frame(win, bg=bg, cursor="fleur")
        top.pack(fill="x", padx=14, pady=(10, 6))
        title = tk.Label(top, text="뭉치 설정", bg=bg, fg=text_fg, font=("Malgun Gothic", 12, "bold"))
        title.pack(side="left")
        tk.Label(top, text=f"v{VERSION}", bg=bg, fg=dim, font=("Malgun Gothic", 8)).pack(side="left", padx=(6, 0), pady=(4, 0))
        close = tk.Label(top, text="✕", bg=bg, fg=dim, font=("Segoe UI Symbol", 11), cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self.close_settings())
        tk.Label(win, text=self.level_line(), bg=box, fg=text_fg, font=("Malgun Gothic", 9), anchor="w",
                 padx=10, pady=4).pack(fill="x", padx=14, pady=(0, 8))
        drag = {}
        def grab(e):
            drag["at"] = (e.x_root - win.winfo_x(), e.y_root - win.winfo_y())
        def move(e):
            if "at" in drag:
                win.geometry(f"+{e.x_root - drag['at'][0]}+{e.y_root - drag['at'][1]}")
        for w in (top, title):
            w.bind("<ButtonPress-1>", grab)
            w.bind("<B1-Motion>", move)
        win.bind("<Escape>", lambda e: self.close_settings())
        tabrow = tk.Frame(win, bg=bg)
        tabrow.pack(fill="x", padx=12, pady=(0, 8))
        body = tk.Frame(win, bg=bg, width=420, height=440)
        body.pack(fill="both", padx=14, pady=(0, 14))
        body.pack_propagate(False)

        def row(label, hint=None):
            r = tk.Frame(body, bg=bg)
            r.pack(fill="x", pady=4)
            left = tk.Frame(r, bg=bg)
            left.pack(side="left", fill="x", expand=True)
            tk.Label(left, text=label, bg=bg, fg=text_fg, font=("Malgun Gothic", 10)).pack(anchor="w")
            if hint:
                tk.Label(left, text=hint, bg=bg, fg=dim, font=("Malgun Gothic", 9)).pack(anchor="w")
            return r

        def switch(label, var, command, hint=None):
            c = tk.Canvas(row(label, hint), width=40, height=22, bg=bg, highlightthickness=0, cursor="hand2")
            c.pack(side="right")
            def draw():
                c.delete("all")
                on = bool(var.get())
                fill = accent if on else off
                c.create_oval(1, 1, 21, 21, fill=fill, outline="")
                c.create_oval(19, 1, 39, 21, fill=fill, outline="")
                c.create_rectangle(11, 1, 29, 21, fill=fill, outline="")
                x = 20 if on else 2
                c.create_oval(x + 2, 4, x + 16, 18, fill="#FFFFFF", outline="")
            def flip(e):
                var.set(not var.get())
                command()
                draw()
            c.bind("<Button-1>", flip)
            draw()

        def choose(label, choices, var, command, hint=None, short=None):
            mb = tk.Menubutton(row(label, hint), bg=box, fg=text_fg, activebackground=off, activeforeground=text_fg,
                               relief="flat", font=("Malgun Gothic", 9), padx=10, pady=3, cursor="hand2", width=14, anchor="w")
            menu = tk.Menu(mb, tearoff=0)
            mb["menu"] = menu
            names = dict(choices)
            names.update(short or {})
            def shown():
                mb.config(text=names.get(var.get(), var.get()) + "  ▼")
            for value, text in choices:
                menu.add_radiobutton(label=text, value=value, variable=var,
                                     command=lambda v=value: (command(v), shown()))
            shown()
            mb.pack(side="right")

        def action(label, button, command, hint=None):
            b = tk.Label(row(label, hint), text=button, bg=box, fg=text_fg, font=("Malgun Gothic", 9), padx=10, pady=3,
                         cursor="hand2")
            b.pack(side="right")
            b.bind("<Enter>", lambda e: b.config(bg=off))
            b.bind("<Leave>", lambda e: b.config(bg=box))
            b.bind("<Button-1>", lambda e: command())
            return b

        def open_menu(label, button, fill_menu):
            mb = tk.Menubutton(row(label), text=button + "  ▼", bg=box, fg=text_fg, activebackground=off,
                               activeforeground=text_fg, relief="flat", font=("Malgun Gothic", 9), padx=10, pady=3,
                               cursor="hand2")
            menu = tk.Menu(mb, tearoff=0, postcommand=lambda: fill_menu(menu))
            mb["menu"] = menu
            mb.pack(side="right")

        def ais(menu):
            menu.delete(0, "end")
            custom = load_settings().get("ai_custom") or ""
            for key, name, _ in AIS:
                if key != "none" and (key != "custom" or custom):
                    menu.add_command(label=name, command=lambda k=key: self.open_ai(k))

        skin_var = tk.StringVar(value=self.skin_name or DEFAULT_SKIN)

        def general():
            choose("크기", SIZES, self.size_var, self.set_size)
            choose("테마", [(k, v[0] + ("" if self.level >= v[1] else f" (Lv.{v[1]})")) for k, v in THEMES.items()],
                   self.theme_var, self.set_theme, short={k: v[0] for k, v in THEMES.items()})
            choose("스킨", [(n, n[:-4]) for n in skin_files()], skin_var, self.set_skin, "직접 그린 스킨도 넣을 수 있어요")
            choose("내가 쓰는 AI", [(k, n + ("…" if k == "custom" else "")) for k, n, _ in AIS], self.ai_var, self.pick_ai,
                   "더블클릭하면 열려요")
            choose("더블클릭하면", DOUBLE_CHOICES, self.double_var, lambda v: save_settings(double=v),
                   short={"auto": "알아서", "claude": "고른 AI 열기", "talk": "말 걸기 칸"})
            choose("말 걸기 단축키", [(k, v[0]) for k, v in HOTKEYS.items()], self.hotkey_var, lambda v: self.set_hotkey())
            choose("찾기 심부름 사이트", (("naver", "네이버"), ("google", "구글")), self.errand_var, self.set_errand_site)
            open_menu("AI 열기", "열기", ais)

        def alarms():
            switch("1시간마다 물·스트레칭 알림", self.remind_on, lambda: save_settings(remind=self.remind_on.get()))
            switch("깜짝 이벤트", self.surprise_var, lambda: save_settings(surprises=self.surprise_var.get()),
                   "가끔 공·간식·옷장이 저절로 나타나요")
            switch("밤에는 뭉치 집에서 자기", self.house_var, lambda: save_settings(house_night=self.house_var.get()),
                   "오래 자리를 비우면 집에 들어가 자요")
            switch("클립보드 기록", self.clip_var,
                   lambda: self.run_command("클립보드 기록 켜" if self.clip_var.get() else "클립보드 기록 꺼"),
                   "복사한 글 10개를 기억해요. 끄면 잊어요")

        def pranks():
            switch("장난 모드", self.pranks_on, lambda: None, "가끔 커서를 물고 가거나 창 위에서 쿵쿵 뛰어요")
            action("장난치다 내린 창", "돌려놔", self.give_back)
            tk.Label(body, text="장난은 우클릭 → 같이 놀기 → 장난에서 바로 시킬 수도 있어요", bg=bg, fg=dim,
                     font=("Malgun Gothic", 9), wraplength=380, justify="left").pack(anchor="w", pady=(10, 0))

        def updates():
            switch("자동 업데이트", self.auto_update_var, lambda: save_settings(auto_update=self.auto_update_var.get()),
                   "6시간마다 새 버전을 확인해요")
            action(f"지금 버전 v{VERSION}", "지금 확인", lambda: self.check_update(by_hand=True))
            action("할 수 있는 말", "보기", lambda: (self.close_settings(), self.show_help()))
            action("처음 안내", "다시 보기", lambda: (self.close_settings(), self.start_guide()))
            action("설정 내보내기", "바탕화면에 저장", self.export_settings, "다른 컴퓨터로 옮길 때 써요")
            action("설정 불러오기", "파일 고르기…", self.import_settings)

        pages = [("일반", general), ("알림", alarms), ("장난", pranks), ("업데이트", updates)]
        chips = {}

        def show(name):
            for w in body.winfo_children():
                w.destroy()
            for n, chip in chips.items():
                chip.config(bg=accent if n == name else box, fg="#FFFFFF" if n == name else text_fg)
            dict(pages)[name]()

        for name, _ in pages:
            chip = tk.Label(tabrow, text=name, bg=box, fg=text_fg, font=("Malgun Gothic", 9, "bold"), padx=12, pady=3,
                            cursor="hand2")
            chip.pack(side="left", padx=2)
            chip.bind("<Button-1>", lambda e, n=name: show(n))
            chips[name] = chip
        show(tab if tab in dict(pages) else "일반")
        win.update_idletasks()
        l, t, r, b = self.where()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = int(max(l + 8, min(r - w - 8, self.x + self.W / 2 - w / 2)))
        y = int(max(t + 8, min(b - h - 8, self.y - h - 12)))
        win.geometry(f"+{x}+{y}")
        win.attributes("-alpha", 1.0)
        win.focus_force()

    # ----- the first run: three cards, then five things to try -----

    def maybe_first_run(self):
        """Only for someone new: no guide seen, no help opened, no friendships yet."""
        if self.friend_of is not None:
            return
        s = load_settings()
        if s.get("guide_seen") or s.get("help_seen") or s.get("affinity"):
            if s.get("guide_missions") is not None and not s.get("guide_done"):
                self.show_missions()  # started last time: carry on
            return
        self.start_guide()

    def start_guide(self):
        main = self.friend_of or self
        if main is not self:
            return main.start_guide()
        save_settings(guide_seen=True, guide_missions=None, guide_done=False)
        self.close_guide()
        self.show_guide_page(0)

    def close_guide(self):
        for name in ("guide_card", "mission_card"):
            w = getattr(self, name, None)
            setattr(self, name, None)
            if w is not None:
                try:
                    w.destroy()
                except tk.TclError:
                    pass

    def hotkey_text(self):
        shown, held = HOTKEYS.get(self.hotkey, ("", None))
        return shown if held else None

    def show_guide_page(self, i):
        bg, box, text_fg, dim, accent = T("#2B2522"), T("#3A322E"), T("#F4EDE8"), T("#C2B6AD"), T("#E07B53")
        if self.guide_card is not None:
            self.guide_card.destroy()
        key = self.hotkey_text()
        pages = [("우클릭하면 메뉴", "간식, 공, 옷장, 친구는\n뭉치를 오른쪽 버튼으로 누르면 다 있어요"),
                 ("말 걸기", (f"{key}를 누르고 " if key else "우클릭 → 말 걸기에서 ") +
                  "\n'간식', '타이머 25', '날씨'처럼 말해 보세요"),
                 ("뭉치 설정", "크기, 스킨, 알림 같은 건\n우클릭 → 뭉치 설정에서 바꿔요")]
        card = tk.Toplevel(self.root)
        self.guide_card = card
        card.overrideredirect(True)
        card.attributes("-topmost", True)
        card.configure(bg=bg, highlightthickness=1, highlightbackground=T("#7A6A60"))
        top = tk.Frame(card, bg=bg)
        top.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(top, text="뭉치에 온 걸 환영해요!", bg=bg, fg=dim, font=("Malgun Gothic", 9)).pack(side="left")
        skip = tk.Label(top, text="건너뛰기", bg=bg, fg=dim, font=("Malgun Gothic", 9, "underline"), cursor="hand2")
        skip.pack(side="right")
        skip.bind("<Button-1>", lambda e: (save_settings(guide_done=True), self.close_guide()))
        pic = tk.Canvas(card, width=400, height=170, bg=box, highlightthickness=0)
        pic.pack(padx=16, pady=(4, 10))
        self.draw_guide_picture(pic, i, key)
        title, body = pages[i]
        tk.Label(card, text=title, bg=bg, fg=text_fg, font=("Malgun Gothic", 13, "bold")).pack(anchor="w", padx=18)
        tk.Label(card, text=body, bg=bg, fg=dim, font=("Malgun Gothic", 10), justify="left").pack(anchor="w", padx=18, pady=(2, 10))
        dots = tk.Canvas(card, width=60, height=10, bg=bg, highlightthickness=0)
        dots.pack()
        for k in range(3):
            dots.create_oval(6 + k * 18, 1, 14 + k * 18, 9, fill=accent if k == i else T("#5A4E48"), outline="")
        last = i == len(pages) - 1
        go = tk.Label(card, text="시작하기!" if last else "다음", bg=accent if last else box, fg="#FFFFFF",
                      font=("Malgun Gothic", 10, "bold"), pady=6, cursor="hand2")
        go.pack(fill="x", padx=16, pady=(10, 16))
        go.bind("<Button-1>", lambda e: self.start_missions() if last else self.show_guide_page(i + 1))
        card.bind("<Return>", lambda e: self.start_missions() if last else self.show_guide_page(i + 1))
        card.bind("<Escape>", lambda e: (save_settings(guide_done=True), self.close_guide()))
        card.update_idletasks()
        l, t, r, b = self.where()
        w, h = card.winfo_reqwidth(), card.winfo_reqheight()
        card.geometry(f"+{int((l + r - w) / 2)}+{int((t + b - h) / 2)}")
        card.focus_force()
        self.set_local("happy", 3, ["안녕! 나는 뭉치예요. 잘 부탁해요!", "말 걸면 대답도 해요~", "거의 다 왔어요!"][i])
        self.hop(-8)

    def draw_guide_picture(self, c, i, key):
        """Little drawings made of shapes: a menu, the talk box, the settings switches."""
        ink, dim, panel, accent = T("#F4EDE8"), T("#A89A90"), T("#2B2522"), T("#E07B53")
        f = ("Malgun Gothic", 8)
        if i == 0:
            c.create_rectangle(110, 10, 290, 162, fill=panel, outline=T("#5A4E48"))
            for k, (t, more) in enumerate([("Lv.3  ■□□□□", False), ("말 걸기…", False), ("간식 주기", False),
                                           ("공 던져 주기", False), ("옷장", True), ("같이 놀기", True)]):
                y = 18 + k * 24
                if k == 2:
                    c.create_rectangle(114, y - 4, 286, y + 18, fill=T("#4E433D"), outline="")
                c.create_text(126, y + 7, text=t, fill=dim if k == 0 else ink, font=f, anchor="w")
                if more:
                    c.create_text(274, y + 7, text="›", fill=dim, font=f)
            c.create_polygon(200, 70, 200, 92, 205, 87, 209, 96, 212, 95, 208, 86, 215, 86, fill="#FFFFFF", outline="#222222")
        elif i == 1:
            for k, cap in enumerate((key or "우클릭 → 말 걸기").split("+")):
                x = 60 + k * 96
                c.create_rectangle(x, 18, x + 86, 48, fill=panel, outline=T("#5A4E48"))
                c.create_text(x + 43, 33, text=cap, fill=ink, font=f)
            c.create_rectangle(40, 66, 360, 100, fill=panel, outline=accent)
            c.create_text(54, 83, text="간식 줘|", fill=ink, font=("Malgun Gothic", 9), anchor="w")
            for k, chip in enumerate(("타이머 25", "날씨", "옷장", "?")):
                x = 40 + k * 82
                c.create_rectangle(x, 118, x + 74, 146, fill=T("#4E433D"), outline="")
                c.create_text(x + 37, 132, text=chip, fill=ink, font=f)
        else:
            for k, (t, on) in enumerate([("깜짝 이벤트", True), ("밤에는 집에서 자기", True), ("클립보드 기록", False)]):
                y = 28 + k * 44
                c.create_text(60, y + 10, text=t, fill=ink, font=("Malgun Gothic", 9), anchor="w")
                fill = accent if on else T("#5A4E48")
                c.create_oval(300, y, 320, y + 20, fill=fill, outline="")
                c.create_oval(318, y, 338, y + 20, fill=fill, outline="")
                c.create_rectangle(310, y, 328, y + 20, fill=fill, outline="")
                x = 319 if on else 301
                c.create_oval(x + 2, y + 3, x + 16, y + 17, fill="#FFFFFF", outline="")

    def start_missions(self):
        if self.guide_card is not None:
            self.guide_card.destroy()
            self.guide_card = None
        save_settings(guide_missions=[], guide_done=False)
        self.show_missions()
        self.set_local("party", 3, "좋아요! 오른쪽 아래 할 일을 하나씩 해 봐요")
        self.hop(-10)

    def show_missions(self):
        bg, box, text_fg, dim, accent = T("#2B2522"), T("#3A322E"), T("#F4EDE8"), T("#C2B6AD"), T("#E07B53")
        if self.mission_card is not None:
            self.mission_card.destroy()
        done = load_settings().get("guide_missions") or []
        card = tk.Toplevel(self.root)
        self.mission_card = card
        card.overrideredirect(True)
        card.attributes("-topmost", True)
        card.configure(bg=bg, highlightthickness=1, highlightbackground=T("#7A6A60"))
        tk.Label(card, text=f"처음 해 볼 일  {len(done)}/{len(GUIDE_MISSIONS)}", bg=bg, fg=text_fg,
                 font=("Malgun Gothic", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        bar = tk.Canvas(card, width=300, height=8, bg=bg, highlightthickness=0)
        bar.pack(padx=14, fill="x")
        bar.create_rectangle(0, 0, 400, 8, fill=box, outline="")
        if done:
            bar.create_rectangle(0, 0, int(300 * len(done) / len(GUIDE_MISSIONS)), 8, fill=accent, outline="")
        key = self.hotkey_text()
        for k, label in GUIDE_MISSIONS:
            if k == "talk":
                label = f"말 걸기 ({key})" if key else "말 걸기 (우클릭 → 말 걸기)"
            ok = k in done
            row = tk.Frame(card, bg=bg)
            row.pack(fill="x", padx=14, pady=3)
            tk.Label(row, text="✓" if ok else " ", bg=accent if ok else box, fg="#FFFFFF", width=2,
                     font=("Segoe UI Symbol", 9, "bold")).pack(side="left")
            tk.Label(row, text=label, bg=bg, fg=dim if ok else text_fg, font=("Malgun Gothic", 10)).pack(side="left", padx=8)
            tk.Label(row, text=f"+{GUIDE_XP}", bg=bg, fg=accent, font=("Malgun Gothic", 9, "bold")).pack(side="right")
        foot = tk.Frame(card, bg=bg)
        foot.pack(fill="x", padx=14, pady=(6, 12))
        hide = tk.Label(foot, text="숨기기", bg=bg, fg=dim, font=("Malgun Gothic", 9, "underline"), cursor="hand2")
        hide.pack(side="left")
        hide.bind("<Button-1>", lambda e: self.close_guide())
        tk.Label(foot, text="·", bg=bg, fg=dim, font=("Malgun Gothic", 9)).pack(side="left", padx=4)
        never = tk.Label(foot, text="다시 안 보기", bg=bg, fg=dim, font=("Malgun Gothic", 9, "underline"), cursor="hand2")
        never.pack(side="left")
        never.bind("<Button-1>", lambda e: (save_settings(guide_done=True), self.close_guide()))
        card.update_idletasks()
        l, t, r, b = self.where()
        card.geometry(f"+{r - card.winfo_reqwidth() - 16}+{b - card.winfo_reqheight() - 16}")

    def mission(self, key):
        """One of the first things to try is done: a tick, some XP, and a party at the end."""
        main = self.friend_of or self
        if main is not self:
            return main.mission(key)
        s = load_settings()
        done = s.get("guide_missions")
        if done is None or s.get("guide_done") or key in done:
            return
        done = done + [key]
        save_settings(guide_missions=done)
        self.earn("guide", GUIDE_XP)
        label = dict(GUIDE_MISSIONS)[key].split(" (")[0]
        if len(done) >= len(GUIDE_MISSIONS):
            save_settings(guide_done=True)
            self.root.after(800, lambda: self.start_party("처음 해 볼 일 다 했어요! 이제 우리 친구예요~"))
            self.root.after(1500, self.close_guide)
        else:
            self.root.after(600, lambda: self.say(f"✓ {label} 완료! 경험치 +{GUIDE_XP}  ({len(done)}/{len(GUIDE_MISSIONS)})", 3, True))
        if getattr(self, "mission_card", None) is not None:
            self.show_missions()

    # ----- today's play: three things Munchi would like to do with you today -----

    def daily_today(self):
        """Today's three, picked once a day. Kept in settings: {"date", "list": [[key, need, got]], "done"}."""
        today = time.strftime("%Y-%m-%d")
        d = load_settings().get("daily_play") or {}
        if d.get("date") != today:
            keys = random.sample(sorted(DAILY_PLAY), 3)
            d = {"date": today, "list": [[k, random.randint(DAILY_PLAY[k][1], DAILY_PLAY[k][2]), 0] for k in keys],
                 "done": False, "told": False}
            save_settings(daily_play=d)
        return d

    def daily_rows(self, d):
        rows = []
        for k, need, got in d["list"]:
            name = DAILY_PLAY[k][0] + (f" {need}번" if need > 1 else "")
            rows.append(("✓ " if got >= need else "· ") + name + (f"  ({min(got, need)}/{need})" if need > 1 and got < need else ""))
        return rows

    def show_daily(self):
        main = self.friend_of or self
        if main is not self:
            return main.show_daily()
        d = self.daily_today()
        head = "오늘의 놀이 다 했어요! 고마워요~" if d["done"] else "오늘 같이 하고 싶은 거예요 (안 해도 괜찮아요!)"
        self.say("\n".join([head] + self.daily_rows(d)), 5, True)

    def offer_daily(self):
        """Once a day, when someone is there and the first-run list is out of the way: just mention it."""
        s = load_settings()
        if self.friend_of is not None or self.dnd() or idle_seconds() > 120 or self.free() is False:
            return
        if getattr(self, "mission_card", None) is not None or getattr(self, "guide_card", None) is not None:
            return  # the first-run list comes first
        d = self.daily_today()
        if d.get("told") or d["done"]:
            return
        d["told"] = True
        save_settings(daily_play=d)
        self.say("오늘은 이런 거 하고 놀고 싶어요~\n" + "\n".join(self.daily_rows(d)), 5)

    def play_done(self, key):
        """Something from today's play happened: count it, a little XP, and a party when all three are done."""
        main = self.friend_of or self
        if main is not self:
            return main.play_done(key)
        if key not in DAILY_PLAY:
            return
        d = self.daily_today()
        if d["done"]:
            return
        for row in d["list"]:
            if row[0] == key and row[2] < row[1]:
                row[2] += 1
                finished = row[2] >= row[1]
                break
        else:
            return
        if finished:
            self.earn("daily", DAILY_XP)
        if all(got >= need for _, need, got in d["list"]):
            d["done"] = True
            save_settings(daily_play=d)
            self.earn("daily", DAILY_BONUS)
            self.root.after(900, lambda: self.start_party("오늘의 놀이 다 했다! 최고의 하루예요~"))
            return
        save_settings(daily_play=d)
        if finished:
            left = sum(1 for _, need, got in d["list"] if got < need)
            self.root.after(700, lambda: self.say(f"✓ {DAILY_PLAY[key][0]}! 경험치 +{DAILY_XP}  (오늘의 놀이 {3 - left}/3)", 3, True))

    def close_settings(self):
        win = getattr(self, "settings_win", None)
        self.settings_win = None
        if win is not None:
            try:
                win.destroy()
            except tk.TclError:
                pass

    def set_hotkey(self):
        self.hotkey = self.hotkey_var.get()
        save_settings(hotkey=self.hotkey)
        label, keys = HOTKEYS[self.hotkey]
        self.say(f"이제 {label}로 불러요!" if keys else "단축키를 껐어요. 메뉴의 '말 걸기'로 불러 주세요", 2.5, True)

    # ----- settings to another computer -----

    def export_settings(self):
        self.last_asked = time.time()
        data = load_settings()
        for key in ("lan_friends", "lan_id"):  # the neighbours' keys stay on this computer
            data.pop(key, None)
        data["_뭉치"] = "뭉치 설정 (설정 불러오기로 되살려요)"
        name = time.strftime("뭉치-설정-%Y%m%d.json")
        path = os.path.join(desktop_dir(), name)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except OSError as ex:
            self.say(f"저장을 못 했어요: {ex}", 3, True)
            return
        self.say(f"바탕화면에 '{name}'로 저장했어요", 3, True)

    def import_settings(self, path=None):
        self.last_asked = time.time()
        if path is None:
            from tkinter import filedialog
            box = tk.Toplevel(self.root)
            box.withdraw()
            box.attributes("-topmost", True)
            path = filedialog.askopenfilename(parent=box, title="뭉치 설정 파일 고르기", initialdir=desktop_dir(),
                                              filetypes=[("뭉치 설정", "*.json"), ("모든 파일", "*.*")])
            box.destroy()
            if not path:
                return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("설정 파일이 아니에요")
        except (OSError, ValueError) as ex:
            self.say(f"못 읽었어요: {ex}", 3, True)
            return
        now = time.time()
        todos = [as_todo(x) for x in data.get("todos", [])]
        known = {x["text"] for x in self.todos}
        self.todos += [x for x in todos if x["text"] not in known]
        rems = []
        for r in data.get("reminders", []):
            if not isinstance(r, dict) or "at" not in r:
                continue
            if r.get("repeat"):
                rems.append(dict(r, at=next_repeat(r["repeat"], r["h"], r["m"], now)))
            elif r["at"] > now:
                rems.append(r)
        mine = {(r["at"], r.get("text")) for r in self.reminders}
        self.reminders = sorted(self.reminders + [r for r in rems if (r["at"], r.get("text")) not in mine],
                                key=lambda r: r["at"])
        self.shortcuts.update({str(k): str(v) for k, v in dict(data.get("shortcuts", {})).items()})
        for day, mins in dict(data.get("focus_log", {})).items():
            self.focus_log[day] = max(self.focus_log.get(day, 0), int(mins))
        changes = {"todos": self.todos, "reminders": self.reminders, "shortcuts": self.shortcuts,
                   "focus_log": self.focus_log}
        for key in ("focus_min", "break_min"):
            if isinstance(data.get(key), int):
                changes[key] = data[key]
                setattr(self, key, data[key])
        if data.get("double") in dict(DOUBLE_CHOICES):
            changes["double"] = data["double"]
            self.double_var.set(data["double"])
        if data.get("ai") in AI_NAMES:
            changes["ai"] = data["ai"]
            changes["ai_custom"] = data.get("ai_custom", "")
            self.ai_var.set(data["ai"])
        new_size = data.get("size") if data.get("size") in dict(SIZES) else None
        if data.get("hotkey") in HOTKEYS:
            changes["hotkey"] = self.hotkey = data["hotkey"]
            self.hotkey_var.set(self.hotkey)
        save_settings(**changes)
        skin = data.get("skin")
        if skin and skin != self.skin_name and skin in skin_files():
            self.set_skin(skin, quiet=True)
        if new_size:
            self.set_size(new_size, quiet=True)
        self.say(f"설정을 불러왔어요! 할 일 {len(self.todos)}개, 알림 {len(self.reminders)}개, "
                 f"바로가기 {len(self.shortcuts)}개", 4, True)

    # ----- the help card -----

    def show_help(self, tab=None, query=""):
        """Everything 뭉치 understands, in tabs, with a search box. Clicking a line runs it;
        lines that make something (an alarm, a ○○ blank) go into the talk box instead."""
        self.close_help()
        self.last_asked = time.time()
        bg, row_bg, row_hover, text_fg, dim = T("#2B2522"), T("#2B2522"), T("#3E3531"), T("#F4EDE8"), T("#A89A90")
        seen = load_settings().get("help_seen", "1.0.15")
        is_new = lambda v: version_tuple(v) > version_tuple(seen)
        tabs = [(name, icon, colour, [it for it in items if self.claude_here or "클로드" not in it[0]])
                for name, icon, colour, items in HELP_TABS]
        names = [t[0] for t in tabs]
        if tab not in names:
            tab = next((t[0] for t in tabs if any(is_new(it[2]) for it in t[3])), names[0])
        card = tk.Toplevel(self.root)
        card.overrideredirect(True)
        card.attributes("-topmost", True)
        card.attributes("-alpha", 0.0)  # built out of sight, shown once it is in place
        card.configure(bg=bg, highlightthickness=1, highlightbackground=T("#7A6A60"))
        top = tk.Frame(card, bg=bg)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="뭉치 사용법", bg=bg, fg=text_fg, font=("Malgun Gothic", 12, "bold")).pack(side="left")
        tk.Label(top, text=f"v{VERSION}", bg=bg, fg=dim, font=("Malgun Gothic", 8)).pack(side="left", padx=(6, 0), pady=(4, 0))
        close = tk.Label(top, text="✕", bg=bg, fg=dim, font=("Segoe UI Symbol", 11), cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self.close_help())
        # search
        sbox = tk.Frame(card, bg=T("#3A322E"))
        sbox.pack(fill="x", padx=12, pady=(2, 6))
        tk.Frame(sbox, bg=T("#3A322E"), width=8).pack(side="left")
        search = tk.Entry(sbox, bg=T("#3A322E"), fg=text_fg, insertbackground=text_fg, relief="flat",
                          font=("Malgun Gothic", 10))
        search.pack(side="left", fill="x", expand=True, ipady=4)
        hint = tk.Label(sbox, text="찾기 (예: 옷, 알림, 날씨)", bg=T("#3A322E"), fg="#7D706A", font=("Malgun Gothic", 9))
        hint.place(x=10, rely=0.5, anchor="w")
        # tabs
        tabrow = tk.Frame(card, bg=bg)
        tabrow.pack(fill="x", padx=10, pady=(0, 4))
        tab_labels = {}
        state = {"tab": tab}
        body = tk.Frame(card, bg=bg, width=470, height=11 * 27 + 8)
        body.pack(fill="x", padx=8)
        body.pack_propagate(False)

        def fill():
            for w in body.winfo_children():
                w.destroy()
            q = search.get().strip().lower()
            hint.place_forget() if q else hint.place(x=10, rely=0.5, anchor="w")
            for name, labs in tab_labels.items():
                on = name == state["tab"] and not q
                colour = next(t[2] for t in tabs if t[0] == name)
                for lab in labs[:2] + labs[3:]:
                    lab.config(bg=colour if on else T("#3A322E"))
                labs[2].config(bg=T("#2B2522") if on else colour)
                labs[1].config(fg=T("#2B2522") if on else text_fg)
            if q:
                rows = [(it, t[2]) for t in tabs for it in t[3]
                        if q in it[0].lower() or q in it[1].lower() or q in t[0].lower()][:11]
                if not rows:
                    tk.Label(body, text="찾는 게 없어요. 다른 말로 찾아보거나, 그냥 뭉치에게 말해 보세요!", bg=bg, fg=dim,
                             font=("Malgun Gothic", 9)).pack(anchor="w", padx=8, pady=10)
            else:
                t = next(t for t in tabs if t[0] == state["tab"])
                rows = [(it, t[2]) for it in t[3]]
            for (say, what, ver, runs), colour in rows:
                row = tk.Frame(body, bg=row_bg, cursor="hand2")
                row.pack(fill="x", pady=0)
                chip = tk.Label(row, text=say, bg=T("#3A322E"), fg=colour, font=("Malgun Gothic", 9, "bold"), padx=7, pady=2)
                chip.pack(side="left", padx=(4, 8), pady=2)
                desc = tk.Label(row, text=what, bg=row_bg, fg=text_fg, font=("Malgun Gothic", 9))
                desc.pack(side="left")
                parts = [row, desc]
                if is_new(ver):
                    new = tk.Label(row, text="NEW", bg="#FF6F91", fg="#FFFFFF", font=("Malgun Gothic", 7, "bold"), padx=3)
                    new.pack(side="left", padx=6)
                go = tk.Label(row, text="해 보기" if runs else "입력칸에", bg=row_bg, fg=T("#A89A90"),
                              font=("Malgun Gothic", 9))
                go.pack(side="right", padx=(0, 8))
                mark = tk.Label(row, text="▶" if runs else "✎", bg=row_bg, fg=T("#A89A90"), font=("Segoe UI Symbol", 8))
                mark.pack(side="right", padx=(0, 2))
                parts += [go, mark]

                def enter(e, ps=parts):
                    for w in ps:
                        w.config(bg=row_hover)

                def leave(e, ps=parts):
                    for w in ps:
                        w.config(bg=row_bg)

                def click(e, t=say, r=runs):
                    if r and "○○" not in t:
                        self.close_help()
                        self.run_command(t)
                    else:
                        self.use_example(t)
                for w in parts + [chip]:
                    w.bind("<Enter>", enter)
                    w.bind("<Leave>", leave)
                    w.bind("<Button-1>", click)
            if rows and not state.get("sized"):  # tall enough for the longest tab, so the card never jumps
                body.update_idletasks()
                rh = body.winfo_children()[0].winfo_reqheight()
                body.config(height=max(len(t[3]) for t in tabs) * rh + 6)
                state["sized"] = True

        for name, icon, colour, items in tabs:
            chip = tk.Frame(tabrow, bg=T("#3A322E"), cursor="hand2")
            chip.pack(side="left", padx=2)
            labs = [chip, tk.Label(chip, text=name, bg=T("#3A322E"), fg=text_fg, font=("Malgun Gothic", 9), pady=2)]
            ic = tk.Frame(chip, bg=colour, width=7, height=7)  # a colour dot, not an emoji: emoji fonts load slowly
            ic.pack(side="left", padx=(6, 4))
            labs[1].pack(side="left", padx=(0, 6))
            labs.append(ic)
            if any(is_new(it[2]) for it in items):
                dot = tk.Label(chip, text="●", bg=T("#3A322E"), fg="#FF6F91", font=("Segoe UI Symbol", 6))
                dot.pack(side="left", padx=(0, 5))
                labs.append(dot)
            for w in labs:
                w.bind("<Button-1>", lambda e, n=name: (state.__setitem__("tab", n), search.delete(0, "end"), fill()))
            tab_labels[name] = labs
        search.bind("<KeyRelease>", lambda e: fill())
        tk.Label(card, text="'해 보기'는 누르면 바로 · '입력칸에'는 내용을 채워서 보내요 · 그 밖에도 평소처럼 말 걸어 보세요",
                 bg=bg, fg=T("#C2B6AD"), font=("Malgun Gothic", 9), wraplength=460, justify="left").pack(anchor="w", padx=12, pady=(4, 6))
        # the keys: how to open the box, and what works inside it
        main = self.friend_of or self
        label, held = HOTKEYS.get(main.hotkey, HOTKEYS["ctrl+alt+space"])
        keys_row = tk.Frame(card, bg="#231E1B")
        keys_row.pack(fill="x", side="bottom")
        inner = tk.Frame(keys_row, bg="#231E1B")
        inner.pack(fill="x", padx=12, pady=8)
        tk.Label(inner, text="키", bg="#231E1B", fg="#9FD3C7", font=("Malgun Gothic", 9, "bold")).pack(side="left", padx=(0, 8))

        def key(cap, what):
            tk.Label(inner, text=cap, bg=T("#4E433D"), fg="#FFFFFF", font=("Malgun Gothic", 8, "bold"),
                     padx=5).pack(side="left")
            tk.Label(inner, text=what, bg="#231E1B", fg=text_fg, font=("Malgun Gothic", 8)).pack(side="left", padx=(3, 10))
        key(label if held else "단축키 없음", "말 걸기" if held else "(메뉴의 말 걸기로 열어요)")
        key("Enter", "보내기")
        key("Tab", "자동완성")
        key("↑ ↓", "지난 말")
        change = tk.Label(inner, text="단축키 바꾸기", bg="#231E1B", fg="#9FD3C7", font=("Malgun Gothic", 8, "underline"),
                          cursor="hand2")
        change.pack(side="right")

        def pick_key(e):
            self.close_help()
            main.keys_menu.tk_popup(e.x_root, e.y_root)
        change.bind("<Button-1>", pick_key)
        fill()
        if query:
            search.insert(0, query)
            fill()
        card.bind("<Escape>", lambda e: self.close_help())
        card.bind("<FocusOut>", lambda e: self.root.after(200, self.close_help_if_unfocused))
        self.help_card = card
        card.update_idletasks()
        cw, ch = card.winfo_reqwidth(), card.winfo_reqheight()
        l, t, r, b = self.where()
        x = int(self.x + self.W / 2 - cw / 2)
        y = int(self.y) - ch - 44
        if y < t:
            y = int(self.y + self.H + 6)
        x = max(l + 4, min(r - cw - 4, x))
        y = max(t + 4, min(b - ch - 4, y))
        card.geometry(f"+{x}+{y}")
        card.update_idletasks()

        def fade(a=0.0):
            if self.help_card is card:
                a = min(1.0, a + 0.25)
                card.attributes("-alpha", a)
                if a < 1.0:
                    card.after(16, lambda: fade(a))
        fade()
        self.set_local("happy", 2)
        card.lift()
        take_keyboard(card)
        card.focus_force()
        search.focus_set()
        save_settings(help_seen=VERSION)
        card.after(120000, lambda: self.close_help() if self.help_card is card else None)

    def warm_fonts(self, i=0, win=None):
        """Load the help card's fonts (Korean, emoji) a little at a time, early on: the first time Tk meets
        a font it is slow, and doing them all when the card opens froze everything for half a second."""
        says = " ".join(it[0] for t in HELP_TABS for it in t[3])
        whats = " ".join(it[1] for t in HELP_TABS for it in t[3])
        tabs = " ".join(t[0] for t in HELP_TABS)
        specs = [(("Malgun Gothic", 12, "bold"), "뭉치 사용법"), (("Segoe UI Symbol", 11), "✕"),
                 (("Malgun Gothic", 10), "가나다 옷 알림 날씨"), (("Malgun Gothic", 9), "찾기 (예: 옷, 알림, 날씨) " + tabs),
                 (("Segoe UI Symbol", 8), "▶ ✎"),
                 (("Segoe UI Symbol", 6), "●"),
                 (("Malgun Gothic", 9, "bold"), says[:len(says) // 2]), (("Malgun Gothic", 9, "bold"), says[len(says) // 2:] + " 키"),
                 (("Malgun Gothic", 9), whats[:len(whats) // 2]), (("Malgun Gothic", 9), whats[len(whats) // 2:]),
                 (("Malgun Gothic", 8), "해 보기 입력칸에 '는 누르면 바로 · 내용을 채워서 보내요 · 그 밖에도 평소처럼 말 걸어 보세요 "
                                        "말 걸기 보내기 자동완성 지난 말 v1.0"),
                 (("Malgun Gothic", 8, "bold"), "Ctrl+Alt+Space Enter Tab ↑ ↓ 단축키 없음"),
                 (("Malgun Gothic", 8, "underline"), "단축키 바꾸기"), (("Malgun Gothic", 7, "bold"), "NEW")]
        try:
            if win is None:
                win = tk.Toplevel(self.root)
                win.overrideredirect(True)
                win.attributes("-alpha", 0.0)
                win.geometry("10x10+-4000+-4000")
            if i >= len(specs):
                win.destroy()
                return
            tk.Label(win, text=specs[i][1], font=specs[i][0], wraplength=4000).pack()
            win.update_idletasks()
            self.root.after(150, lambda: self.warm_fonts(i + 1, win))
        except tk.TclError:
            pass

    def use_example(self, text):
        self.close_help()
        self.open_ask()
        entry = self.ask_entry
        entry.delete(0, "end")
        entry.insert(0, text.replace("○○", "○○ "))
        blank = text.find("○○")
        if blank >= 0:  # select the blank so typing replaces it
            entry.selection_range(blank, blank + 3)
            entry.icursor(blank + 3)
        else:
            entry.icursor("end")
        entry.focus_force()

    def close_help_if_unfocused(self):
        card = getattr(self, "help_card", None)
        if card is None:
            return
        try:
            focused = card.focus_get()
        except (KeyError, tk.TclError):
            focused = None
        if focused is None:
            self.close_help()

    def close_help(self):
        card = getattr(self, "help_card", None)
        if card is not None:
            self.help_card = None
            try:
                card.destroy()
            except tk.TclError:
                pass

    def close_if_unfocused(self):
        if self.ask_box is None:
            return
        try:
            focused = self.ask_box.focus_get()
        except (KeyError, tk.TclError):
            focused = None
        if focused is None:
            self.close_ask()

    def close_ask(self):
        if self.ask_box is not None:
            self.ask_box.destroy()
            self.ask_box = None
        if self.pause > 10 ** 5:
            self.pause = 20

    def ask_recall(self, entry, step):
        if not self.ask_history:
            return
        self.ask_pos = max(0, min(len(self.ask_history), self.ask_pos + step))
        entry.delete(0, "end")
        if self.ask_pos < len(self.ask_history):
            entry.insert(0, self.ask_history[self.ask_pos])

    def submit_ask(self, text):
        text = text.strip()
        self.close_ask()
        if not text:
            return
        if not self.ask_history or self.ask_history[-1] != text:
            self.ask_history = (self.ask_history + [text])[-30:]
        self.run_command(text)

    def run_command(self, text):
        """Do what was asked. Returns the action, for tests."""
        self.last_asked = time.time()
        if self.remember(text):
            return "memo"
        if re.search(r"사이\s*(어때|어떄|는\s*어|가\s*어|좋아\?|좋니)|단짝|라이벌|누구랑\s*(제일\s*)?친해", text):
            self.show_pairs(text)
            return "pairs"
        if re.search(r"선물\s*(상자|함|보여|모음|뭐\s*받)|받은\s*선물", text):
            self.show_gifts()
            return "gifts"
        if re.search(r"(뭉치\s*)?집\s*(불러|소환|나와|가자|가서|들어가)|^집$|^뭉치\s*집|자러\s*가|들어가서\s*자", text.strip()):
            self.summon_house(night=False)
            return "house"
        if self.house is not None and re.search(r"일어나|기상|나와|아침이야|깨어", text):
            self.wake_house()
            return "wake"
        if self.small_talk(text):
            return "talk"
        action, arg = parse_command(text)
        friend = self.friend
        def need_friend():
            if friend is None:
                self.say("친구가 없어요. '친구 불러'라고 해 보세요", 3)
            return friend is not None
        if action == "help":
            self.show_help()
        elif action == "remind":
            at, what = arg
            self.add_reminder(at, what)
        elif action == "update":
            self.check_update(by_hand=True)
        elif action == "shutdown":
            if arg is None:
                self.say("언제 끌까요? '30분 뒤에 컴퓨터 꺼', '11시에 컴퓨터 꺼'처럼 말해 주세요", 3.5, True)
            elif arg - time.time() < 90:
                self.say("너무 금방이에요. 2분 뒤부터 예약할 수 있어요", 3, True)
            else:
                self.shutdown_at, self.shutdown_sent = arg, False
                self.say(f"{when_text(arg)}에 컴퓨터를 끌게요. 1분 전에 알려 드려요\n('끄기 취소'라고 하면 멈춰요)", 4, True)
        elif action == "shutdown_cancel":
            if self.shutdown_at is None:
                self.say("예약된 끄기가 없어요", 2, True)
            else:
                if self.shutdown_sent:
                    subprocess.run(["shutdown", "/a"], creationflags=0x08000000)
                self.shutdown_at, self.shutdown_sent = None, False
                self.set_local("happy", 2.5, "컴퓨터 끄기를 취소했어요!")
        elif action == "clip_on":
            self.clip_on = True
            save_settings(clip_history=True)
            self.clip_seq = user32.GetClipboardSequenceNumber()
            self.say("이제 복사한 글 10개를 기억해요 (뭉치를 끄면 잊어요).\n'클립보드'라고 하면 보여 드려요", 4, True)
        elif action == "clip_off":
            self.clip_on, self.clips = False, []
            save_settings(clip_history=False)
            self.say("클립보드 기록을 껐어요. 기억하던 것도 지웠어요", 3, True)
        elif action == "clip_clear":
            self.clips = []
            self.say("클립보드 기록을 지웠어요", 2, True)
        elif action == "clip_show":
            self.show_clips()
        elif action == "media":
            key, times = arg
            press_media(key, times)
            self.set_local("happy", 1.5, {"down": "소리 줄였어요", "up": "소리 키웠어요", "mute": "음소거 바꿨어요",
                                         "next": "다음 곡!", "prev": "이전 곡!", "play": "재생/일시정지!"}[key])
        elif action == "capture":
            if open_url("ms-screenclip:"):
                self.set_local("happy", 2, "찰칵! 캡처할 곳을 끌어 보세요")
            else:
                self.say("캡처 도구를 못 열었어요. Win+Shift+S를 눌러 보세요", 3, True)
        elif action == "search":
            engine, words = arg
            url = search_url(engine, words) if words else "https://www.youtube.com/"
            if open_url(url):
                self.set_local("happy", 2, f"'{words}' 찾아볼게요!" if words else "유튜브 열었어요")
            else:
                self.say("브라우저를 못 열었어요", 2.5, True)
        elif action == "errand":
            self.run_errand(arg)
        elif action == "weather_city":
            self.say(f"'{arg}' 찾아볼게요…", 2, True)
            self.background(lambda: find_city(arg), self.got_city)
        elif action == "weather":
            self.tell_weather(arg)
        elif action == "dday_add":
            what, date = due_in(arg + "까지")
            if not date:
                self.say("이렇게 말해 주세요: D-day 시험 12월 20일\n(내일, 금요일, 3일 뒤도 돼요)", 4, True)
            else:
                self.ddays = sorted(self.ddays + [{"text": what, "date": date}], key=lambda x: x["date"])
                save_settings(ddays=self.ddays)
                self.set_local("happy", 3, f"등록했어요! {dday_text({'text': what, 'date': date})}")
        elif action == "dday_list":
            if not self.ddays:
                self.say("등록한 D-day가 없어요. 'D-day 시험 12월 20일'처럼 말해 주세요", 3, True)
            else:
                lines = [f"{i}. {dday_text(x)}  ({x['date'][5:].replace('-', '/')})" for i, x in enumerate(self.ddays, 1)]
                self.say("\n".join(["D-day"] + lines), 3 + 1.5 * len(lines), True)
        elif action == "dday_del":
            if 1 <= arg <= len(self.ddays):
                gone = self.ddays.pop(arg - 1)
                save_settings(ddays=self.ddays)
                self.say(f"'{gone['text']}' D-day를 지웠어요", 2.5, True)
            else:
                self.say(f"{arg}번 D-day는 없어요", 2, True)
        elif action == "export":
            self.export_settings()
        elif action == "settings":
            self.open_settings()
        elif action == "import":
            self.import_settings()
        elif action == "hide":
            self.hide_for(arg)
        elif action == "unhide":
            self.user_hide_until = 0.0
            self.check_hiding(time.time())
            for f in self.friends:
                f.check_hiding(time.time())
            self.say("여기 있어요!", 2, True)
        elif action == "remind_repeat":
            every, hour, minute, what = arg
            at = next_repeat(every, hour, minute, time.time())
            self.reminders = sorted(self.reminders + [{"at": at, "text": what, "repeat": every, "h": hour, "m": minute}],
                                    key=lambda r: r["at"])
            save_settings(reminders=self.reminders)
            clock = f"{'오전' if hour < 12 else '오후'} {(hour - 1) % 12 + 1}시" + (f" {minute}분" if minute else "")
            self.say(f"{repeat_name(every)} {clock}에 알려 줄게요" + (f": {what}" if what else "")
                     + f"\n(처음은 {when_text(at)})", 4, True)
        elif action == "remind_list":
            self.list_reminders()
        elif action == "remind_cancel":
            if arg == "all":
                self.reminders = []
                self.say("알림을 다 지웠어요", 2, True)
            elif 1 <= arg <= len(self.reminders):
                gone = self.reminders.pop(arg - 1)
                self.say(f"'{gone.get('text') or '알림'}' 알림을 지웠어요", 2.5, True)
            else:
                self.say(f"{arg}번 알림이 없어요", 2, True)
            save_settings(reminders=self.reminders)
        elif action == "todo_add":
            what, due = due_in(arg)
            self.todos.append({"text": what, "due": due, "told": []})
            save_settings(todos=self.todos)
            when = f", {due_text(due)}" if due else ""
            self.set_local("happy", 3, f"적어 뒀어요! ({len(self.todos)}번: {what}{when})")
        elif action == "todo_list":
            self.list_todos()
        elif action == "todo_done":
            if 1 <= arg <= len(self.todos):
                done = self.todos.pop(arg - 1)["text"]
                save_settings(todos=self.todos)
                left = f" 남은 할 일 {len(self.todos)}개" if self.todos else " 할 일 다 끝났어요!"
                self.set_local("party", 3.5, f"'{done}' 끝! 잘했어요.{left}")
                if not self.todos:
                    self.root.after(1500, lambda: self.start_party("할 일 다 끝! 파티다~!", 10))
            else:
                self.say(f"{arg}번 할 일이 없어요", 2, True)
        elif action == "todo_clear":
            self.todos = []
            save_settings(todos=self.todos)
            self.say("할 일 목록을 비웠어요", 2, True)
        elif action == "calc":
            self.set_local("star", 4, arg)
        elif action == "focus_log":
            self.say(self.focus_report(), 4, True)
        elif action == "shortcut_add":
            name, target = arg
            self.shortcuts[name] = target
            save_settings(shortcuts=self.shortcuts)
            self.say(f"'{name} 열어'라고 하면 열게요!", 3, True)
        elif action == "shortcut_del":
            if self.shortcuts.pop(arg, None) is not None:
                save_settings(shortcuts=self.shortcuts)
                self.say(f"'{arg}' 바로가기를 지웠어요", 2.5, True)
            else:
                self.say(f"'{arg}' 바로가기가 없어요", 2.5, True)
        elif action == "shortcut_list":
            names = list(self.shortcuts) + [k for k in DEFAULT_SHORTCUTS if k not in self.shortcuts]
            self.say("열 수 있는 것: " + ", ".join(names) + "\n'바로가기 이름 경로'로 더 넣을 수 있어요", 5, True)
        elif action == "open":
            self.open_target(arg)
        elif action == "ask_claude":
            if has_claude():
                self.ask_claude(arg)
            else:
                self.say("클로드가 이 컴퓨터에 없어요", 2.5, True)
        elif action == "dnd":
            self.set_dnd(arg)  # it answers itself
        elif action == "timer_left":
            self.tell_timer()
        elif action == "timer_more":
            self.extend_timer(arg)
        elif action == "timer_off":
            self.stop_timer()
        elif action == "focus":
            self.start_timer("focus", arg)
        elif action == "rest":
            self.start_timer("break", arg)
        elif action == "friend_off":
            if friend is None:
                self.say("지금 친구가 없어요", 2)
            elif arg:
                who = [f for f in self.friends if f.skin_name == arg]
                if who:
                    self.send_home(who[-1])
                else:
                    self.say(f"{arg[:-4]}는 지금 없어요", 2)
            else:
                self.toggle_friend()
        elif action == "meetups":
            self.show_meetups()
        elif action == "surprises":
            save_settings(surprises=arg)
            if hasattr(self, "surprise_var"):
                self.surprise_var.set(arg)
            self.say("깜짝 이벤트 켰어요! 가끔 뭔가 나타날 거예요~" if arg else "깜짝 이벤트 껐어요. 불러 줄 때만 나올게요", 3)
        elif action == "closet":
            self.summon_closet(arg)
        elif action == "flavour":
            food = next((p for p in self.group() if p.is_food() and arg in FLAVOURS[p.skin_name[:-4]]), None)
            if food is not None:
                self.summon_closet(arg, only=[food])
            elif not any(p.is_food() for p in self.group()):
                self.say("맛 바꾸기는 도넛·식빵·버거만 할 수 있어요~", 3)
            else:
                names = " / ".join(f"{p.skin_name[:-4]}: " + "·".join(FLAVOURS[p.skin_name[:-4]])
                                   for p in self.group() if p.is_food())
                self.say(f"그 맛은 없어요! {names}", 3)
        elif action in ("closet_for", "undress_for"):
            name, key = arg if action == "closet_for" else (arg, None)
            pet = next((p for p in self.group() if p.skin_name == name), None)
            if pet is None:
                self.say(f"{name[:-4]}는 지금 여기 없어요! \"친구 {name[:-4]}\" 하고 불러 줄래요?", 3)
            elif action == "closet_for":
                self.summon_closet(key, only=[pet])
            else:
                pet.take_off()
        elif action == "closet_all":
            self.summon_closet(arg, everyone=True)
        elif action == "undress":
            self.take_off()
        elif action == "persona":
            rows = [f"{p.skin_name[:-4]}: {p.trait('name')}" for p in self.group() if p.trait("name")]
            self.say("\n".join(["성격"] + rows) if rows else "스킨을 입으면 성격이 생겨요~", 3 + 1.2 * len(rows), True)
        elif action == "hearts":
            self.show_hearts()
        elif action == "level":
            self.say(self.level_report(), 4, True)
        elif action == "daily":
            self.show_daily()
        elif action == "birthday":
            save_settings(birthday=arg)
            mo, d = (int(x) for x in arg.split("-"))
            self.set_local("love", 3)
            self.say(f"{mo}월 {d}일! 꼭 기억할게요. 그날은 파티예요 🎂", 3, True)
        elif action == "friend":
            self.call_friend(arg)
        elif action == "skin":
            self.set_skin(arg)
            self.meet_at = time.time() + 5
        elif action == "makeup":
            if self.sulk is not None:
                self.soften()
            elif any(f.sulk is not None for f in self.friends):
                for f in self.friends:
                    if f.sulk is not None:
                        f.soften()
            elif any(q.play and q.play["kind"] == "fight" for q in self.group()):
                self.say("지금 한창 싸우는 중이에요… 조금 이따가요", 2.5)
            else:
                self.say("우린 안 싸웠는데요? 헤헤", 2)
        elif action == "play":
            if need_friend():
                self.start_play(arg, self)  # says so itself when busy
        elif action == "party":
            self.start_party("파티다~!")
        elif action == "treat":
            self.give_treat(arg)
        elif action == "snack":
            self.snack()
        elif action == "ball":
            self.play_ball()
        elif action == "dance":
            if friend is not None and "같이" in text:
                self.start_play("dance", self)
            else:
                self.antic("dance")
        elif action == "follow":
            self.follow()
        elif action == "sleep":
            hour = time.localtime().tm_hour
            if (hour >= 21 or hour < 6) and self.house is None and load_settings().get("house_night", True):
                self.summon_house(night=True, line="잘 자요~ 다 같이 집에 들어갈게요")
            else:
                self.set_local("sleepy", 20, "쿨쿨…")
        elif action == "give_back":
            self.give_back()
        elif action == "prank":
            self.start_prank(arg)
        elif action == "claude":
            self.open_ai("claude")
        elif action == "open_ai":
            self.open_ai(arg or self.ai_var.get())
        elif action == "size":
            self.set_size(arg)
        elif action == "lan":
            main = self.friend_of or self
            if arg == "on":
                main.lan_start()
            elif arg == "off":
                main.lan_stop()
            else:
                main.lan_list()
        elif action == "lan_visit":
            (self.friend_of or self).lan_visit_named(arg)
        elif action == "pat":
            self.pat()
        elif action == "chat_hello":
            self.set_local("happy", 2.5, random.choice(["안녕하세요~!", "안녕! 반가워요", "헤헤 안녕~"]))
        elif action == "chat_thanks":
            self.set_local("love", 2.5, random.choice(["천만에요~", "헤헤, 언제든지!", "저도 고마워요!"]))
        elif action == "chat_time":
            lt = time.localtime()
            ampm = "오전" if lt.tm_hour < 12 else "오후"
            self.say(f"지금 {ampm} {(lt.tm_hour - 1) % 12 + 1}시 {lt.tm_min}분이에요", 3, True)
        elif action == "chat_name":
            self.set_local("happy", 2.5, "저는 뭉치예요!")
        elif action == "chat_doing":
            self.set_local("happy", 2.5, random.choice(["주인님 구경하고 있었어요", "놀 궁리 중이에요~", "그냥 굴러다녀요"]))
        else:
            self.set_local("confused", 3, random.choice(["응? 무슨 말이야~", "음…? 잘 모르겠어요", "갸웃…?"])
                           + "\n(할 수 있는 건 '?'를 쳐 보세요)")
        return action

    def small_talk(self, text):
        """'너네 왜 자니?', '토끼야 배고파?', '나 왔어'… answered by whoever is spoken to."""
        hit = talk_topic(text)
        if hit is None:
            return False
        topic, everyone, name = hit
        main = self.friend_of or self
        group = [p for p in main.group() if getattr(p, "alive", True)]
        if name:
            who = [p for p in group if p.skin_name == name + ".png"]
            if not who:
                self.set_local("confused", 2.5, f"{name}{josa(name, '은', '는')} 지금 여기 없어요")
                return True
        elif everyone:
            who = sorted(group, key=lambda p: (p is not self, random.random()))
        else:
            who = [self]
        main.talk_until = time.time() + 1.5 * min(len(who), 4) + 3.5
        used = set()
        for i, p in enumerate(who[:4]):
            def answer(p=p):
                if not getattr(p, "alive", True):
                    return
                mood, line = talk_line(p, topic, used)
                used.add(line)
                nm = main.memo.get("name")
                if nm and topic in ("home", "morning", "night", "missed", "love", "tired") and random.random() < 0.5:
                    line = f"{nm}{josa(nm, '아', '야')}! " + line
                p.last_asked = time.time()
                p.set_local(mood, 3)
                p.say(line, 3, force=True)
                if topic == "home" and p.state == "walk" and p.platform is not None:
                    p.hop(-8)
                elif topic in ("tired", "missed") and p is not self and self.state == "walk":
                    p.dir = 1 if self.x > p.x else -1  # turns to you
            self.root.after(150 + 1500 * i, answer)
        if topic == "play" and len(group) >= 2:
            kind = random.choice(["tag", "chat", "dance", "boop"] + who[0].trait("plays", []))
            self.root.after(150 + 1500 * min(len(who), 4) + 500,
                            lambda: main.start_play(kind, who[0]) or who[0].say("나중에 놀자~", 1.5, force=True))
        if topic == "tired":
            for p in who:
                p.last_bond = 0
        return True

    # ----- remembering you -----

    def remember(self, text):
        """'내 이름은 ○○', '나 ○○ 좋아해', '나 ○○ 싫어해', '내 이름 뭐야?', '기억 지워'."""
        t = text.strip()
        main = self.friend_of or self
        memo = dict(main.memo)

        def keep():
            main.memo = memo
            save_settings(memo=memo)
        m = (re.match(r"^내\s*이름\s*은\s*(.+?)\s*(?:이야|야|이에요|예요|에요|입니다|이다|라고\s*해)?[.!~ ]*$", t)
             or re.match(r"^(?:나를|날|나)\s*(.+?)\s*(?:이)?라고\s*불러(?:\s*줘)?[.!~ ]*$", t))
        if m and 0 < len(m.group(1)) <= 10:
            memo["name"] = nm = m.group(1)
            keep()
            self.set_local("love", 3, f"{nm}! 이제 그렇게 부를게요~")
            for i, o in enumerate(o for o in main.group() if o is not self and o.free()):
                self.root.after(1500 + 1200 * i, lambda o=o: o.say(f"{nm}{josa(nm, '아', '야')} 안녕~!", 1.6, force=True))
            return True
        m = re.match(r"^(?:나|난|나는|내가)\s+(.+?)\s*(?:진짜|완전|엄청|제일|정말|너무)?\s*"
                     r"(좋아해|좋아|좋아한다|좋아함|싫어해|싫어|싫어한다|싫어함)[.!~ ]*$", t)
        if m:
            item = re.sub(r"\s*(진짜|완전|엄청|제일|정말|너무)$", "", m.group(1)).strip()
            item = re.sub(r"(을|를|가)$", "", item).strip()
            if item and len(item) <= 15 and item not in ("너", "너네", "너희", "뭉치", "널", "니", "다", "그거", "네가", "니가"):
                like = m.group(2).startswith("좋")
                key, other = ("likes", "dislikes") if like else ("dislikes", "likes")
                memo[key] = [x for x in memo.get(key, []) if x != item][-9:] + [item]
                memo[other] = [x for x in memo.get(other, []) if x != item]
                keep()
                if like:
                    self.set_local("love", 3, random.choice([f"{item}{josa(item, '을', '를')} 좋아하는구나! 기억할게요",
                                                              f"오~ {item}! 꼭 기억해 둘게요", f"저도 {item} 좋아해 볼래요!"]))
                else:
                    self.set_local("angry", 3, random.choice([f"{item}{josa(item, '은', '는')} 싫구나… 기억할게요",
                                                               f"{item}{josa(item, '은', '는')} 제가 멀리 쫓아 줄게요!"]))
                return True
        if re.search(r"내\s*이름\s*(이\s*)?(뭐|알아|기억)", t):
            nm = memo.get("name")
            if nm:
                self.set_local("happy", 3, f"{nm}{josa(nm, '이잖아요', '잖아요')}! 헤헤")
            else:
                self.set_local("confused", 3, "아직 몰라요… '내 이름은 ○○'라고 알려 줄래요?")
            return True
        if re.search(r"(내가|나)\s*(뭐|뭘)\s*좋아하는지|내가\s*좋아하는\s*(거|것)|나에\s*대해\s*(뭐|알아|기억)", t):
            likes, dislikes = memo.get("likes", []), memo.get("dislikes", [])
            if not likes and not dislikes:
                self.set_local("confused", 3, "아직 잘 몰라요… '나 ○○ 좋아해'라고 알려 줘요!")
            else:
                rows = []
                if memo.get("name"):
                    rows.append(f"이름: {memo['name']}")
                if likes:
                    rows.append("좋아하는 것: " + ", ".join(likes))
                if dislikes:
                    rows.append("싫어하는 것: " + ", ".join(dislikes))
                self.say("다 기억하고 있어요!\n" + "\n".join(rows), 4 + len(rows), True)
            return True
        if re.search(r"^(기억\s*(다\s*)?지워|다\s*잊어|나에\s*대한\s*거\s*(다\s*)?잊어|기억\s*초기화)", t):
            main.memo = {}
            save_settings(memo={})
            self.set_local("confused", 3, "다 잊었어요… 우리 처음 보는 사이인가요?")
            return True
        return False

    def check_late(self, now):
        """Up past one in the morning: they notice, and say so the next day."""
        lt = time.localtime(now)
        today = time.strftime("%Y-%m-%d", lt)
        st = load_settings()
        if 1 <= lt.tm_hour < 5 and idle_seconds() < 120 and st.get("late_night") != today:
            save_settings(late_night=today)
            if not self.dnd() and self.free():
                self.set_local("sleepy", 3, random.choice(["벌써 새벽이에요… 졸려요", "아직 안 자요? 하암…"]))
        elif (8 <= lt.tm_hour < 15 and st.get("late_night") == today and st.get("late_told") != today
              and idle_seconds() < 60 and not self.dnd() and self.free() and self.state == "walk"):
            save_settings(late_told=today)
            nm = self.memo.get("name")
            self.set_local("cry", 3.5, (f"{nm}{josa(nm, '아', '야')}, " if nm else "")
                           + random.choice(["어제 늦게 잤지? 오늘은 일찍 자요~", "새벽까지 안 자더니… 피곤하죠?"]))
            o = next((o for o in self.friends if o.free()), None)
            if o is not None:
                self.root.after(1800, lambda: o.say(random.choice(["맞아, 나도 봤어!", "오늘은 꼭 일찍 자!"]), 1.8, force=True))

    # ----- best friends and rivals -----

    def note_pair(self, a, b, kind):
        if not (a.skin_name and b.skin_name) or a.skin_name == b.skin_name:
            return
        an, bn = a.skin_name[:-4], b.skin_name[:-4]
        st = load_settings()
        pairs = dict(st.get("pairs", {}))
        key = pair_key(an, bn)
        fun, fight = pairs.get(key, [0, 0])
        before = pair_status(fun, fight)
        if kind == "fight":
            fight += 1
        else:
            fun += 1
        pairs[key] = [fun, fight]
        after = pair_status(fun, fight)
        told = st.get("pairs_told", [])
        tag = key + ":" + after
        if after != before and after in ("단짝", "라이벌") and tag not in told:
            save_settings(pairs=pairs, pairs_told=told + [tag])

            def tell():
                if after == "단짝":
                    for q in (a, b):
                        if getattr(q, "alive", True):
                            q.set_local("love", 3)
                            q.hop(-8)
                    self.say(f"✨ {an}{josa(an, '이랑', '랑')} {bn}{josa(bn, '이', '가')} 단짝이 됐어요!", 3, force=True)
                else:
                    for q in (a, b):
                        if getattr(q, "alive", True):
                            q.set_local("angry", 3)
                    self.say(f"⚡ {an}{josa(an, '이랑', '랑')} {bn}{josa(bn, '은', '는')} 이제 라이벌이래요!", 3, force=True)
            self.root.after(9000, tell)
        else:
            save_settings(pairs=pairs)

    def pair_of(self, a, b):
        if not (a.skin_name and b.skin_name):
            return None
        fun, fight = load_settings().get("pairs", {}).get(pair_key(a.skin_name[:-4], b.skin_name[:-4]), [0, 0])
        return pair_status(fun, fight)

    def pal(self, among=None):
        """The best friend or rival on the screen now and free, if any: (pet, status)."""
        if not self.skin_name:
            return None
        main = self.friend_of or self
        pairs = load_settings().get("pairs", {})
        found = []
        for o in (among or main.group()):
            if o is self or not o.skin_name or o.skin_name == self.skin_name or not getattr(o, "alive", True):
                continue
            st = pair_status(*pairs.get(pair_key(self.skin_name[:-4], o.skin_name[:-4]), [0, 0]))
            if st in ("단짝", "라이벌") and o.free():
                found.append((o, st))
        found.sort(key=lambda x: x[1] != "단짝")
        return found[0] if found else None

    def show_pairs(self, text):
        pairs = load_settings().get("pairs", {})
        names = [n for n in PERSONA if n in text]
        if len(names) >= 2:
            a, b = names[:2]
            fun, fight = pairs.get(pair_key(a, b), [0, 0])
            st = pair_status(fun, fight)
            note = {"단짝": "둘이 단짝이에요! ♥", "라이벌": "둘은 라이벌이에요! ⚡", "친구": "사이좋은 친구예요",
                    "아직 서먹": "아직 서먹한 사이예요"}[st]
            self.say(f"{a} & {b}: {note}\n같이 논 횟수 {fun}번 · 티격태격 {fight}번", 4, True)
            return
        main = self.friend_of or self
        here = [q.skin_name[:-4] for q in main.group() if q.skin_name]
        rows = []
        for key, (fun, fight) in sorted(pairs.items(), key=lambda kv: -kv[1][0]):
            a, b = key.split("|")
            st = pair_status(fun, fight)
            if st in ("단짝", "라이벌") or (a in here and b in here):
                rows.append(f"{'♥' if st == '단짝' else '⚡' if st == '라이벌' else '·'} {a} & {b}: {st}")
        if not rows:
            self.say("아직 단짝도 라이벌도 없어요.\n친구들이 같이 많이 놀면 생겨요!", 3.5, True)
        else:
            self.say("친구들 사이\n" + "\n".join(rows[:7]), 3 + 1.2 * min(7, len(rows)), True)

    # ----- little walks, little presents -----

    def check_gift(self, now):
        if now < self.next_gift:
            return
        self.next_gift = now + 60
        if now - self.last_gift < 900 or random.random() > 0.05:
            return  # about once in 20 minutes
        hour = time.localtime(now).tm_hour
        if (hour >= 23 or hour < 7 or self.dnd() or self.hidden_by or idle_seconds() > 120 or self.items
                or self.closet is not None or self.house is not None or self.partying() or self.focus_until):
            return
        who = [q for q in self.friends if q.free() and q.state == "walk" and q.platform is None]
        if not who or random.random() < 0.3:
            who = [self] if self.free() and self.state == "walk" and self.platform is None else who
        if not who:
            return
        self.last_gift = now
        random.choice(who).go_walkies()

    def go_walkies(self):
        l, t, r, b = self.where()
        d = -1 if self.x + self.W / 2 < (l + r) / 2 else 1
        self.trip = {"phase": "out", "dir": d}
        self.pause = 0
        self.set_local("happy", 2.5, random.choice(["잠깐 산책 다녀올게!", "어디 뭐 없나~", "금방 올게!", "탐험하러 간다!"]))

    def run_trip(self, now, l, r):
        tr = self.trip
        self.dir = tr["dir"] if tr["phase"] == "out" else -tr["dir"]
        self.x += self.dir * 3.0
        if self.tick % 5 == 0:
            self.step += 1
        if tr["phase"] == "out":
            if self.x <= l or self.x >= r - self.W:
                self.state = "trip"
                user32.ShowWindow(self.frame_hwnd(), 0)
                if tr.get("visit"):
                    self.lan_go(tr)
                else:
                    self.root.after(int(random.uniform(20, 45) * 1000), self.trip_back)
        else:
            tr["walked"] = tr.get("walked", 0) + 3.0
            if tr["walked"] >= 140 or not l < self.x < r - self.W:
                self.trip = None
                if tr.get("visit"):
                    self.lan_report(tr)
                else:
                    self.present_gift()

    def trip_back(self):
        if not getattr(self, "alive", True) or self.trip is None or self.state != "trip":
            return
        l, t, r, b = self.where()
        self.x = l if self.trip["dir"] < 0 else r - self.W
        self.state, self.platform, self.vy, self.vx = "walk", None, 0, 0
        self.trip["phase"] = "in"
        self.win_at = None
        if not self.hidden_by:
            user32.ShowWindow(self.frame_hwnd(), 4)
            self.root.attributes("-topmost", True)

    def present_gift(self):
        g = gift_for(self.skin_name)
        box = dict(load_settings().get("gifts", {}))
        first = g not in box
        box[g] = box.get(g, 0) + 1
        save_settings(gifts=box)
        main = self.friend_of or self
        if main is not self:
            self.dir = 1 if main.x > self.x else -1
        self.hop(-8)
        if "벌레" in g:
            self.set_local("mischief", 3, f"선물이야! {g}… 히히, 속았지?")
        else:
            self.set_local("star", 3, random.choice([f"선물 가져왔어요! {g}", f"이거 주웠어! {g}", f"짠! {g} 줄게요"])
                           + ("\n(처음 보는 거! 선물 상자에 넣었어요)" if first else ""))
        others = [o for o in main.group() if o is not self and o.free()][:2]
        for i, o in enumerate(others):
            self.root.after(1500 + 700 * i, lambda o=o: (o.set_local("star", 2), o.say(
                random.choice(["우와~ 좋겠다!", "나도 갖고 싶어!", "어디서 났어?"]), 1.6, force=True)))
        self.bond(1)

    def show_gifts(self):
        box = load_settings().get("gifts", {})
        if not box:
            self.say("선물 상자가 아직 비어 있어요.\n친구들이 가끔 산책 갔다가 선물을 가져와요!", 3.5, True)
            return
        items = sorted(box.items(), key=lambda kv: -kv[1])
        rows = [f"{name} ×{n}" for name, n in items[:10]]
        total = sum(box.values())
        self.say(f"🎁 선물 상자 ({len(box)}종류 · 모두 {total}개)\n" + "\n".join(rows)
                 + (f"\n… 그리고 {len(items) - 10}종류 더" if len(items) > 10 else ""), 4 + 0.8 * len(rows), True)

    # ----- 뭉치 집: bedtime -----

    def check_bedtime(self, now):
        """Late at night with nobody around: the house comes and everyone goes in to sleep."""
        hour = time.localtime(now).tm_hour
        if (not (hour >= 23 or hour < 6) or self.house is not None or self.closet is not None or self.hidden_by
                or idle_seconds() < 15 * 60 or not load_settings().get("house_night", True)
                or not all(q.free() for q in self.group()) or self.state != "walk"):
            return
        self.summon_house(night=True)

    def summon_house(self, night=False, line=None):
        if self.house is not None:
            self.say("집 벌써 나와 있어요~", 2)
            return
        if self.hidden_by:
            return
        if self.closet is not None or self.dress is not None:
            self.say("옷 다 갈아입고 갈게요!", 2)
            return
        l, t, r, b = self.where()
        w = len(HOUSE_ART["closed"][0]) * House.Z
        side = random.choice([-1, 1])
        x = self.x + self.W / 2 + side * random.uniform(150, 260)
        if not l + 80 < x < r - 80:
            x = self.x + self.W / 2 - side * random.uniform(150, 260)
        self.house = h = House(self.root, max(l, min(r - w, x - w / 2)), t - 40)
        h.night, h.since = night, time.time()
        self.next_prank = max(self.next_prank, time.time() + 300)
        self.set_local("sleepy", 3, line or random.choice(["하암~ 졸려…", "이제 집에 가서 잘까?", "뭉치 집이다~"]))

    def run_home(self, now, l, r):
        h = self.home["house"]
        if not h.alive:
            self.home = None
            return
        if not h.landed:
            return
        gap = (h.x + h.w / 2) - (self.x + self.W / 2)
        if abs(gap) > 4:
            if self.platform is not None:
                self.platform, self.state, self.vy, self.vx = None, "fall", -6, (1 if gap > 0 else -1) * 2
                return
            self.dir = 1 if gap > 0 else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * min(2.6, abs(gap))))
            if self.tick % 6 == 0:
                self.step += 1
            return
        h.show("open")  # at the door: in we go
        self.say(random.choice(["잘 자~", "들어간다~", "포근하다…", "내일 또 놀자"]), 1.2, force=True)
        self.state = "home"

        def inside():
            if not getattr(self, "alive", True) or not h.alive or self.state != "home":
                return
            user32.ShowWindow(self.frame_hwnd(), 0)
            main = self.friend_of or self
            h.show("sleep" if all(q.state == "home" for q in main.group() if getattr(q, "alive", True)) else "closed")
        self.root.after(500, inside)

    def tend_house(self, now):
        h = self.house
        if not h.alive:
            self.house = None
            return
        if h.step(*area_at(h.x + h.w / 2, h.y + h.h / 2)):
            self.say("쿵! 뭉치 집이다~", 1.5, force=True)
        if not h.landed or getattr(h, "waking", False):
            return
        everyone = [q for q in self.group() if getattr(q, "alive", True)]
        for q in everyone:  # whoever is around (back from a walk, just called) heads home too
            if (q.home is None and q.trip is None and q.dress is None and q.state == "walk"
                    and not q.exit_dir and q.play is None):
                q.goal, q.tag_target, q.sulk = None, None, None
                q.home = {"house": h}
        asleep = all(q.state == "home" for q in everyone)
        if asleep and h.look != "sleep":
            h.show("sleep")
        if not asleep and now - h.since > 120 and not any(q.state == "home" for q in everyone):
            for q in everyone:
                q.home = None
            h.waking = True
            self.root.after(1000, h.destroy)  # nobody made it in
            return
        if asleep and now - h.since > 20:
            if h.night and idle_seconds() < 3:
                self.wake_house()  # you are back
            elif not h.night and now - h.since > 150:
                self.wake_house()

    def wake_house(self):
        h = self.house
        if h is None or not h.alive or getattr(h, "waking", False):
            return
        h.waking = True
        hour = time.localtime().tm_hour
        sleepers = [q for q in self.group() if getattr(q, "alive", True) and q.state == "home"]
        for q in self.group():
            if q.state != "home":
                q.home = None
        later = self.root.after
        for i, q in enumerate(sleepers):
            def out(q=q):
                if not getattr(q, "alive", True):
                    return
                if h.alive:
                    h.show("open")
                    q.x = h.x + h.w / 2 - q.W / 2
                q.home = None
                q.state, q.platform, q.vy, q.vx, q.win_at = "walk", None, 0, 0, None
                if not q.hidden_by:
                    user32.ShowWindow(q.frame_hwnd(), 4)
                    q.root.attributes("-topmost", True)
                q.dir = random.choice([-1, 1])
                q.pause = 40
                q.set_local("sleepy", 2, "하암~")
                later(1300, lambda: getattr(q, "alive", True) and (q.hop(-6), q.set_local("happy", 2.5, random.choice(
                    ["아직 밤인데… 쿨쿨", "깼다…"] if hour < 5 else ["잘 잤다!", "좋은 아침~", "기지개 쭈욱~", "개운하다!"]))))
                later(500, lambda: h.alive and h.show("closed"))
            later(400 + 1400 * i, out)
        later(600 + 1400 * len(sleepers) + 1800, h.destroy)

    # ----- quarrel, sulk, make up -----

    def quarrel_end(self, o, pusher):
        """The last word comes with a little shove; then both turn away and sulk."""
        self.end_play()
        if not getattr(o, "alive", True):
            return
        pushed = o if pusher is self else self
        away = 1 if pushed.x > pusher.x else -1
        if pushed.state == "walk":
            pushed.state, pushed.platform, pushed.vy, pushed.vx = "fall", None, -7, away * 7
        pushed.set_local("oops", 1.2, "으앗!")
        base = random.uniform(35, 70)
        for a, b in ((self, o), (o, self)):  # the touchy one stays cross longer; the other says sorry first
            a.sulk = {"with": b, "until": time.time() + base * a.trait("sulk", 1), "said": time.time() + random.uniform(6, 10)}
        self.root.after(1300, lambda: (pusher.set_local("angry", 3, "흥!"), pushed.set_local("cry", 3, "치…")))
        self.root.after(2600, lambda: pushed.set_local("angry", 3, random.choice(["너랑 안 놀아!", "흥이다 흥!"])))
        leaver = pushed if pushed.friend_of else pusher if pusher.friend_of else None
        if leaver is not None and random.random() < min(0.6, 0.3 * leaver.trait("sulk", 1)):  # now and then it is too much: off home in a huff
            partner = pusher if leaver is pushed else pushed
            self.root.after(4300, lambda: leaver.storm_off(partner))

    def storm_off(self, partner):
        main = self.friend_of
        if main is None or self not in main.friends or not getattr(self, "alive", True) or self.state != "walk":
            return
        self.sulk = None
        if getattr(partner, "alive", True) and partner.sulk is not None and partner.sulk.get("with") is self:
            partner.sulk = None
        l, t, r, b = self.where()
        self.exit_dir = -1 if self.x + self.W / 2 < (l + r) / 2 else 1
        self.set_local("angry", 4, random.choice(["나 집에 갈 거야! 흥!", "흥! 다시는 안 놀아!", "몰라몰라, 갈 거야!"]))
        self.root.after(1500, lambda: getattr(partner, "alive", True) and partner.set_local(
            "cry", 3.5, random.choice(["가… 가지 마!", "…내가 너무했나", "흥, 가라 가! …진짜 가?"])))
        skin = self.skin_name
        if skin and random.random() < self.trait("sorry", 0.6):  # often it cannot stay cross for long
            main.root.after(int(random.uniform(120, 300) * 1000), lambda: main.sorry_visit(skin, partner))

    def walk_off(self, l, r):
        self.x += self.exit_dir * 4.2
        self.dir = self.exit_dir
        if self.tick % 5 == 0:
            self.step += 1
        if self.x <= l or self.x >= r - self.W:  # out the edge of the screen
            main = self.friend_of
            if main is not None and self in main.friends:
                main.friends.remove(self)
            self.exit_dir = 0
            self.root.after(10, self.destroy)  # not in the middle of its own frame

    def sorry_visit(self, skin, partner):
        """The one who stomped off comes back to say sorry."""
        here = {self.skin_name} | {f.skin_name for f in self.friends}
        if (skin in here or len(self.friends) >= MAX_FRIENDS or self.dnd() or self.hidden_by
                or idle_seconds() > 300 or not os.path.exists(os.path.join(SKIN_DIR, skin))):
            return
        self.sorry_arrival = True
        try:
            self.call_friend(skin)
        finally:
            self.sorry_arrival = False
        self.meet_at = None
        f = self.friends[-1]
        to = partner if getattr(partner, "alive", True) and (partner is self or partner in self.friends) else self
        f.pause = to.pause = 200
        later = self.root.after
        later(1800, lambda: f.set_local("meh", 3, random.choice(["저기… 아까는 미안했어", "(쭈뼛쭈뼛) …미안해", "나 다시 놀러 와도 돼?"])))
        later(3600, lambda: to.set_local("love", 3, random.choice(["나도 미안해!", "기다렸어~!", "당연하지! 다시 놀자"])))
        later(5200, lambda: (f.set_local("love", 3, "헤헤, 다시 친구!"), to.set_local("love", 3), f.hop(-8), to.hop(-8)))
        later(5200, lambda: (f.bond(2), to.bond(1)))

    def run_sulk(self, now, l, r):
        sk = self.sulk
        o = sk["with"]
        if not getattr(o, "alive", True) or o.sulk is None and now < sk["until"]:
            self.sulk = None
            return
        cx, ox = self.x + self.W / 2, o.x + o.W / 2
        if now < sk["until"]:  # keep away, back turned, grumbling now and then
            away = 1 if cx >= ox else -1
            if abs(ox - cx) < 380 and l < self.x + away * 3 < r - self.W:
                self.dir = away
                self.x += away * 2.4
                self.sulk_walking = True
                if self.tick % 6 == 0:
                    self.step += 1
            else:
                self.dir = away
                self.sulk_walking = False
            if now > sk["said"]:
                sk["said"] = now + random.uniform(7, 14)
                self.set_local(random.choice(["meh", "angry", "meh"]), 4,
                               random.choice(["흥…", "칫", "(안 쳐다볼 거야)", "…", "쳇, 혼자 놀 거야"]))
            return
        # sulking is over: the one whose turn came first walks over and says sorry
        if o.sulk is not None and o.sulk.get("going"):
            self.dir = 1 if ox > cx else -1  # wait, a bit shy
            self.sulk_walking = False
            if not sk.get("shy"):
                sk["shy"] = True
                self.set_local("meh", 4, "…")
            return
        sk["going"] = True
        if abs(ox - cx) > 0.8 * (self.W + o.W) / 2:
            self.dir = 1 if ox > cx else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * 2.6))
            self.sulk_walking = True
            if self.tick % 6 == 0:
                self.step += 1
            if not sk.get("note"):
                sk["note"] = True
                self.set_local("meh", 3, random.choice(["저기…", "음…", "(쭈뼛쭈뼛)"]))
            return
        self.make_up(o)

    def make_up(self, o):
        self.sulk = o.sulk = None
        self.sulk_walking = o.sulk_walking = False
        self.pause = o.pause = 170  # stand together for the hug, no antics
        sorry, back = random.choice(MAKEUPS)
        o.dir = -self.dir
        self.set_local("cry", 2.2, sorry)
        later = self.root.after
        later(1600, lambda: o.set_local("love", 3, back))
        later(3200, lambda: (self.set_local("love", 3, "헤헤, 다시 친구!"), o.set_local("love", 3), self.hop(-8), o.hop(-8)))
        self.next_tag = (self.friend_of or self).next_tag = time.time() + random.uniform(20, 40)

    def hop(self, vy):
        if self.state == "walk":
            self.state, self.platform, self.vy, self.vx = "fall", None, vy, 0

    def destroy(self):
        self.alive = False
        self.fold_wings()
        self.put_tail_away()
        self.put_reach_away()
        self.put_side_away()
        self.bubble.destroy()
        self.root.destroy()

    @staticmethod
    def start_tag(tagger, runner):
        if runner is None or tagger.state != "walk" or runner.state not in ("walk", "rest"):
            return
        tagger.tag_target, tagger.tag_until = runner, time.time() + 8
        tagger.say(random.choice(["잡아라~!", "거기 서!", "술래다~"]), 1.5)
        runner.say(random.choice(["꺅! 도망가자", "못 잡지롱~"]), 1.5)
        runner.flee_until = time.time() + 6

    def do_tag(self, now, l, r):
        other = self.tag_target
        if other is None or not other.root.winfo_exists() or now > self.tag_until:
            self.tag_target = None
            self.set_local("meh", 2, "헥헥… 너무 빨라")
            return
        cx, ox = self.x + self.W / 2, other.x + other.W / 2
        if abs(cx - ox) < (self.W + other.W) * 0.3:
            self.tag_target = None
            other.flee_until = 0
            if other.visitor is not None:
                other.hurt_visitor("caught")
                other.visitor["phase"] = "flee"
                self.set_local("angry", 2.5, random.choice(["잡았다! 꿀밤 콩!", "딱 걸렸어! 꿀밤이다!", "잡았다! 다신 오지 마!"]))
                other.set_local("cry", 2.5, random.choice(["아야! 미안해~", "으앙, 잡혔다…", "아얏! 잘못했어요!"]))
                self.pause = 50
                return
            self.set_local("party", 2.5, "잡았다!")
            self.bond(1)
            other.bond(1)
            other.set_local("oops", 2, "으앗, 잡혔다!")
            self.pause = 50
            return
        self.dir = 1 if ox > cx else -1
        self.x = max(l, min(r - self.W, self.x + self.dir * 5.2))
        if self.tick % 4 == 0:
            self.step += 1

    def flee(self, now, l, r):
        chasers = [p for p in self.others() if p.tag_target is self]
        if chasers:
            self.dir = 1 if self.x > chasers[0].x else -1
        self.x += self.dir * 4.6
        if self.x <= l or self.x >= r - self.W:
            self.x = max(l, min(r - self.W, self.x))
            self.dir = -self.dir
        if self.tick % 4 == 0:
            self.step += 1

    # ----- do not disturb: no talking, no pranks, no running about on its own -----

    def dnd(self):
        main = self.friend_of or self
        return time.time() < main.dnd_until

    def dnd_label(self):
        if not self.dnd():
            return "방해 금지"
        if self.dnd_until == math.inf:
            return "방해 금지 (켜짐)"
        left = int(self.dnd_until - time.time()) // 60 + 1
        return f"방해 금지 (켜짐, {left // 60}시간 {left % 60}분 남음)" if left >= 60 else f"방해 금지 (켜짐, {left}분 남음)"

    def set_dnd(self, minutes):
        """minutes: a number, None for until turned off, 0 to turn it off."""
        if minutes == 0:
            self.dnd_until = 0.0
            save_settings(dnd_until=0)
            self.set_local("happy", 2.5, "방해 금지 끝! 다시 놀아요")
            return
        self.dnd_until = math.inf if minutes is None else time.time() + minutes * 60
        save_settings(dnd_until=-1 if minutes is None else self.dnd_until)
        self.release_cursor()
        if self.state in ("chase", "bite", "shove", "stomp", "hide", "follow", "rush"):
            self.state = "fall"
        self.tag_target, self.flee_until, self.play, self.sulk = None, 0.0, None, None
        for f in self.others():
            f.tag_target, f.flee_until, f.play, f.sulk = None, 0.0, None, None
        until = "끌 때까지" if minutes is None else (f"{minutes // 60}시간" if minutes >= 60 else f"{minutes}분")
        self.set_local("sleepy", 3, f"쉿… {until} 조용히 있을게요")

    # ----- announcing: run to the middle of the screen and say it -----

    def announce(self, text, mood="party", urgent=False):
        main = self.friend_of or self
        if main.away_since is not None:
            main.away_log.append(text)
        if self.hidden_by:
            self.missed.append(text)
            if urgent and not self.dnd():
                self.toast(text)
            return
        if mood == "party" and not self.dnd():
            for i, f in enumerate(o for o in self.others() if o.free()):
                self.root.after(1500 + i * 500, lambda f=f, i=i: (
                    f.set_local("party", 4, random.choice(["축하해~!", "수고했어!", "와아~"]) if i == 0 else None), f.hop(-9)))
        if self.dnd():
            if urgent:
                self.set_local(mood, 5, None)
                self.say(text, 6, force=True)  # the person's own timer: tell them, but stay put
            else:
                self.set_local(mood, 3)  # only a happy face, no words
            return
        claude = claude_window()
        if claude and user32.GetForegroundWindow() == claude:
            self.set_local(mood, 4, text)  # they are looking at Claude: no need to run
            self.quiet_until = time.time() + 5
            return
        if self.state in ("held", "bite", "eat"):
            self.set_local(mood, 5, text)
            return
        self.release_cursor()
        self.rush_text, self.rush_mood = text, mood
        self.state, self.platform, self.state_until = "rush", None, time.time() + 6

    def run_rush(self, now):
        l, t, r, b = self.where()
        tx, ty = (l + r) / 2 - self.W / 2, b - self.FOOT - 30
        if self.fly_to(tx, ty, 30) or now > self.state_until:
            self.state, self.vy, self.vx = "fall", -6, 0  # a little hop, soft enough not to get dizzy
            self.set_local(self.rush_mood, 6, self.rush_text)
            self.bubble_until = time.time() + 7
            self.quiet_until = time.time() + 7  # Claude's notes wait until the news is read

    # ----- focus timer and reminders -----

    def start_timer(self, kind, minutes=None):
        self.last_asked = time.time()
        if minutes is None:
            minutes = self.focus_min if kind == "focus" else self.break_min
        minutes = max(1, min(600, int(minutes)))
        if kind == "focus":
            self.focus_min = minutes
            save_settings(focus_min=minutes)
        else:
            self.break_min = minutes
            save_settings(break_min=minutes)
        if self.focus_kind == "focus" and self.focus_until:  # a new timer over a running one
            self.log_focus(time.time())
        self.focus_kind, self.focus_until = kind, time.time() + minutes * 60
        self.focus_started = time.time()
        if kind == "focus":
            self.set_local("star", 3, f"집중 시작! {minutes_text(minutes)} 뒤에 알려 줄게요")
        else:
            self.set_local("happy", 3, f"{minutes_text(minutes)} 쉬어요~ 다 되면 부를게요")

    def ask_timer(self, kind):
        from tkinter import simpledialog
        what = "집중할" if kind == "focus" else "쉴"
        now = self.focus_min if kind == "focus" else self.break_min
        box = tk.Toplevel(self.root)
        box.withdraw()
        box.attributes("-topmost", True)
        minutes = simpledialog.askinteger("뭉치 타이머", f"몇 분 동안 {what}까요? (1~600)", parent=box,
                                          initialvalue=now, minvalue=1, maxvalue=600)
        box.destroy()
        if minutes:
            self.start_timer(kind, minutes)

    def extend_timer(self, minutes):
        self.last_asked = time.time()
        if not self.focus_until:
            self.say("켜진 타이머가 없어요", 2)
            return
        self.focus_until += minutes * 60
        left = int(self.focus_until - time.time())
        self.say(f"{minutes}분 늘렸어요! {left // 60}분 {left % 60}초 남았어요", 2.5)

    def tell_timer(self):
        if not self.focus_until:
            self.say("타이머가 꺼져 있어요", 2)
            return
        left = max(0, int(self.focus_until - time.time()))
        what = "집중" if self.focus_kind == "focus" else "휴식"
        self.say(f"{what} {left // 60}분 {left % 60}초 남았어요", 3)

    def stop_timer(self):
        if self.focus_kind == "focus" and self.focus_until:
            self.log_focus(time.time())
        self.focus_until, self.focus_kind = 0.0, None
        self.say("타이머 껐어요", 2)

    # ----- where it is: monitors, hiding -----

    def where(self):
        """The work area of the monitor the pet is on."""
        return area_at(self.x + self.W / 2, self.y + self.H / 2)

    def area(self):
        """Where it may walk: its monitor, stretched over an edge another monitor touches so it
        can walk across. Asked every frame, so the answer is kept for a second at a time
        (or until the pet moves onto another monitor)."""
        cx, cy = self.x + self.W / 2, self.y + self.H / 2
        kept = getattr(self, "area_kept", None)
        if kept and time.time() < kept[0] and kept[1][0] <= cx < kept[1][2] and kept[1][1] <= cy < kept[1][3] + self.H:
            return kept[2]
        found = self.find_area(cx, cy)
        self.area_kept = (time.time() + 1.0, area_at(cx, cy), found)
        return found

    def find_area(self, cx, cy):
        l, t, r, b = area_at(cx, cy)
        if monitor_at(r + 4, cy, False) or monitor_at(r + 4, b - 4, False):
            r += 2 * self.W
        if monitor_at(l - 5, cy, False) or monitor_at(l - 5, b - 4, False):
            l -= 2 * self.W
        return l, t, r, b

    def frame_hwnd(self):
        return user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()

    def check_hiding(self, now):
        main = self.friend_of or self
        if main.user_hide_until and now >= main.user_hide_until:
            main.user_hide_until = 0.0
        why = "user" if main.user_hide_until else (
            "full" if fullscreen_on(self.x + self.W / 2, self.y + self.H / 2) else None)
        if why and not self.hidden_by:
            self.hide(why)
        elif not why and self.hidden_by:
            self.unhide()
        elif why:
            self.hidden_by = why

    def hide(self, why):
        self.hidden_by = why
        # the Windows call, not Tk's withdraw: deiconify would put a title bar back on the pet
        user32.ShowWindow(self.frame_hwnd(), 0)
        self.bubble.withdraw()
        self.bubble_at, self.bubble_until = None, 0.0
        for item in self.items:
            item.destroy()
        self.items, self.goal = [], None
        if self.closet is not None:
            self.closet.destroy()
        if self.house is not None:
            self.house.destroy()
            self.house = None
        self.home, self.trip = None, None
        self.release_cursor()
        if self.state not in ("walk", "rest"):
            self.state, self.vx, self.vy = "fall", 0, 0
        if self.friend_of is None and self.confetti is not None and self.confetti.poll() is None:
            self.confetti.kill()

    def unhide(self):
        self.hidden_by = None
        self.win_at = None
        user32.ShowWindow(self.frame_hwnd(), 4)  # SW_SHOWNOACTIVATE
        self.root.attributes("-topmost", True)
        if self.missed:
            missed, self.missed = self.missed, []
            text = "숨어 있는 동안: " + " / ".join(dict.fromkeys(missed))
            self.root.after(800, lambda: self.say(text, 4 + 1.5 * len(missed), True))

    def toast(self, text, seconds=6):
        """A small note in the corner while the pet hides (a slideshow, a game): only for what matters."""
        l, t, r, b = self.where()
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.92)
        tk.Label(win, text="뭉치: " + text, bg=T("#2B2522"), fg=T("#F4EDE8"), font=("Malgun Gothic", 9),
                 padx=8, pady=4).pack()
        win.update_idletasks()
        win.geometry(f"+{r - win.winfo_reqwidth() - 12}+{b - win.winfo_reqheight() - 12}")
        win.after(int(seconds * 1000), win.destroy)

    def hide_for(self, minutes):
        self.user_hide_until = time.time() + minutes * 60
        self.say(f"{minutes}분 동안 숨어 있을게요. 트레이의 뭉치 아이콘을 누르면 나와요", 2.5, True)
        self.root.after(2600, lambda: self.check_hiding(time.time()))

    def tray_commands(self, hidden):
        return [("뭉치 불러오기", "come"), ("다시 보이기" if hidden else "30분 숨기기", "show" if hidden else "hide"),
                ("말 걸기", "talk"), ("-", None), ("메뉴 열기", "menu"), ("뭉치 설정", "settings"),
                (f"업데이트 확인 (지금 v{VERSION})", "update"),
                ("-", None), ("뭉치 보내기 (종료)", "quit")]

    # ----- updates from GitHub -----

    # ----- weather, D-day, the morning note -----

    def background(self, work, done):
        """Run slow work (the internet) on a thread; done(result, error) back on the Tk thread."""
        import threading
        box = {}

        def run():
            try:
                box["r"] = work()
            except Exception as ex:
                box["e"] = ex
        threading.Thread(target=run, daemon=True).start()

        def check():
            if "r" in box or "e" in box:
                done(box.get("r"), box.get("e"))
            else:
                self.root.after(200, check)
        self.root.after(200, check)

    def got_city(self, found, error):
        if error is not None:
            self.say("날씨 정보에 못 들어갔어요. 인터넷을 확인해 주세요", 3, True)
        elif not found:
            self.say("그 지역을 못 찾았어요. '날씨 지역 수원'처럼 시·군 이름으로 말해 주세요", 3.5, True)
        else:
            self.city = list(found)
            save_settings(weather_city=self.city)
            self.say(f"날씨 지역을 {found[0]}(으)로 정했어요!", 2.5, True)
            self.tell_weather("today")

    def tell_weather(self, day="today", extra="", quiet=False):
        if not self.city:
            if not quiet:
                self.say("어느 지역 날씨를 볼까요? '날씨 지역 서울'처럼 한 번 알려 주세요", 3.5, True)
            return
        name, lat, lon = self.city

        def done(text, error):
            if error is not None:
                if not quiet:
                    self.say("날씨를 못 가져왔어요. 인터넷을 확인해 주세요", 3, True)
                elif extra:
                    self.say(extra, 5)
                return
            full = text + (("\n" + extra) if extra else "")
            self.say(full, 4 + 1.2 * full.count("\n"), not quiet)
        self.background(lambda: weather_report(name, lat, lon, day), done)

    # ----- special days -----

    def check_event(self, now):
        if self.event_cap is None or self.tick % 1800 == 0:  # once a minute is plenty
            settings = load_settings()
            self.event = season_today(now, settings.get("birthday"))
            self.event_cap = (self.event or {}).get("cap") or ""
            self.event_told = settings.get("event_told", "")
        ev = self.event
        if ev is None or self.dnd() or self.hidden_by or now < self.morning_after:
            return
        today = time.strftime("%Y-%m-%d", time.localtime(now))
        if self.event_told == today + ev["id"] or idle_seconds() > 60:
            return
        self.event_told = today + ev["id"]
        save_settings(event_told=self.event_told)
        if ev["id"] in ("birthday", "newyear", "childrensday"):
            self.start_party(ev["greet"], 15)
        else:
            self.set_local("love" if ev["id"] == "valentine" else "party", 4)
            self.hop(-8)
            self.say(ev["greet"], 4, True)
            if ev["id"] == "halloween":
                for o in self.group():
                    if o.skin_name == "데빌.png":
                        self.root.after(1800, lambda o=o: (o.hop(-10), o.say("내 날이다~!! 크하하", 2.5, force=True)))

    # ----- turning the computer off later -----

    def check_shutdown(self, now):
        if self.shutdown_at is None or self.shutdown_sent:
            return
        if now >= self.shutdown_at - 60:
            # Windows counts the last minute itself, with its own notice; 'shutdown /a' stops it
            self.shutdown_sent = True
            subprocess.run(["shutdown", "/s", "/t", "60", "/c", "뭉치: 예약한 대로 1분 뒤에 컴퓨터를 꺼요"],
                           creationflags=0x08000000)
            self.announce("1분 뒤에 컴퓨터를 꺼요! 멈추려면 '끄기 취소'", "oops", urgent=True)

    # ----- what happened while the person was away -----

    def check_away(self, now):
        idle = idle_seconds()
        if self.away_since is None:
            if idle >= 30 * 60:
                self.away_since, self.away_log = now - idle, []
        elif idle < 5:  # back
            gone, log = now - self.away_since, self.away_log
            self.away_since, self.away_log = None, []
            if log:
                mins = int(gone // 60)
                when = f"{mins // 60}시간 {mins % 60}분" if mins >= 60 else f"{mins}분"
                items = list(dict.fromkeys(log))
                text = f"어서 와요! {when} 동안 있었던 일 {len(log)}개:\n" + "\n".join("· " + x for x in items[:4])
                if len(items) > 4:
                    text += f"\n… 그리고 {len(items) - 4}개 더"
                self.root.after(600, lambda: self.say(text, 5 + 1.5 * min(4, len(items)), True))

    # ----- clipboard history (off unless switched on; kept in memory only) -----

    def check_clipboard(self):
        seq = user32.GetClipboardSequenceNumber()
        if seq == self.clip_seq:
            return
        self.clip_seq = seq
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return  # not text (a picture, files)
        text = text.strip()
        if not text or len(text) > 5000:
            return
        self.clips = [text] + [c for c in self.clips if c != text]
        self.clips = self.clips[:10]

    def show_clips(self):
        if not self.clip_on:
            self.say("클립보드 기록이 꺼져 있어요. '클립보드 기록 켜'라고 하면 복사한 글을 기억해요", 3.5, True)
            return
        if not self.clips:
            self.say("아직 기억한 글이 없어요. 뭔가 복사해 보세요", 2.5, True)
            return
        self.close_help()
        bg, chip_bg, chip_hover, text_fg, dim = T("#2B2522"), T("#3A322E"), T("#4E433D"), T("#F4EDE8"), T("#A89A90")
        card = tk.Toplevel(self.root)
        card.overrideredirect(True)
        card.attributes("-topmost", True)
        card.configure(bg=bg, highlightthickness=1, highlightbackground=T("#7A6A60"))
        top = tk.Frame(card, bg=bg)
        top.pack(fill="x", padx=12, pady=(10, 2))
        tk.Label(top, text="최근에 복사한 글", bg=bg, fg=text_fg, font=("Malgun Gothic", 11, "bold")).pack(side="left")
        close = tk.Label(top, text="✕", bg=bg, fg=dim, font=("Segoe UI Symbol", 11), cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self.close_help())
        tk.Label(card, text="누르면 다시 복사돼요. Ctrl+V로 붙여 넣으세요", bg=bg, fg=T("#C2B6AD"),
                 font=("Malgun Gothic", 9)).pack(anchor="w", padx=12, pady=(0, 6))
        for i, clip in enumerate(self.clips, 1):
            one = " ".join(clip.split())
            shown = one if len(one) <= 46 else one[:45] + "…"
            row = tk.Label(card, text=f"{i}.  {shown}", bg=chip_bg, fg=text_fg, font=("Malgun Gothic", 9),
                           anchor="w", padx=8, pady=3, cursor="hand2", width=50)
            row.pack(fill="x", padx=12, pady=1)
            row.bind("<Enter>", lambda e, c=row: c.config(bg=chip_hover))
            row.bind("<Leave>", lambda e, c=row: c.config(bg=chip_bg))
            row.bind("<Button-1>", lambda e, c=clip: self.copy_back(c))
        tk.Frame(card, bg=bg, height=8).pack()
        card.bind("<Escape>", lambda e: self.close_help())
        card.bind("<FocusOut>", lambda e: self.root.after(200, self.close_help_if_unfocused))
        self.help_card = card
        card.update_idletasks()
        cw, ch = card.winfo_reqwidth(), card.winfo_reqheight()
        l, t, r, b = self.where()
        x = max(l + 4, min(r - cw - 4, int(self.x + self.W / 2 - cw / 2)))
        y = int(self.y) - ch - 44
        if y < t:
            y = int(self.y + self.H + 6)
        card.geometry(f"+{x}+{max(t + 4, min(b - ch - 4, y))}")
        card.lift()
        take_keyboard(card)
        card.focus_force()

    def copy_back(self, text):
        self.close_help()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()  # hand it to Windows now
        self.clip_seq = user32.GetClipboardSequenceNumber()
        self.clips = [text] + [c for c in self.clips if c != text]
        self.set_local("happy", 2, "복사했어요! Ctrl+V로 붙여 넣으세요")

    # ----- quiet frames: a resting pet need not wake 33 times a second -----

    def quiet(self):
        """Standing still or asleep, with nothing going on around it."""
        if self.hidden_by is not None or self.state in ("home", "trip"):
            return True
        if self.state not in ("walk", "rest") or self.items or self.goal is not None or self.play is not None:
            return False
        if self.dress is not None or self.closet is not None or self.home is not None or self.trip is not None:
            return False
        h = self.house
        if h is not None and (not h.landed or getattr(h, "waking", False)):
            return False  # the house is falling or everyone is coming out: every frame counts
        if self.sulk is not None or self.tag_target is not None or time.time() < self.flee_until:
            return False
        if self.ask_box is not None or getattr(self, "help_card", None) is not None or self.partying():
            return False
        return self.state == "rest" or self.pause > 0 or not PACE.get(self.mood(), 0)

    def together(self, now):
        """Each minute someone is at the computer with the pet is worth a little XP."""
        if self.friend_of is not None or now < getattr(self, "next_together", 0):
            return
        self.next_together = now + 60
        if idle_seconds() < 300:
            self.earn("time")

    def daily_hello(self):
        """The first time someone is at the computer each day: a little XP for coming back."""
        if self.friend_of is not None or idle_seconds() > 120:
            return
        today = time.strftime("%Y-%m-%d")
        if load_settings().get("xp_hello") == today:
            return
        save_settings(xp_hello=today)
        self.earn("hello")

    def morning_note(self, now):
        """Once a day, the first time someone is at the computer between 6 and noon:
        today's weather and the D-days coming up."""
        lt = time.localtime(now)
        today = time.strftime("%Y-%m-%d", lt)
        if not (6 <= lt.tm_hour < 12) or now < self.morning_after or idle_seconds() > 300:
            return
        if load_settings().get("morning_told") == today:
            return
        save_settings(morning_told=today)
        kept = [x for x in self.ddays if dday_left(x["date"], now) >= 0]
        if kept != self.ddays:
            self.ddays = kept
            save_settings(ddays=self.ddays)
        soon = [dday_text(x, now) for x in self.ddays if dday_left(x["date"], now) <= 60][:3]
        extra = " · ".join(soon)
        if lt.tm_wday == 0:  # Monday: what this week holds
            week_end = time.strftime("%Y-%m-%d", time.localtime(now + 6 * 86400))
            due = [x for x in self.todos if x.get("due") and today <= x["due"] <= week_end]
            due.sort(key=lambda x: x["due"])
            lines = ["이번 주 할 일: " + ", ".join(
                f"{x['text']}({WEEKDAYS[time.localtime(time.mktime(tuple(int(v) for v in x['due'].split('-')) + (12, 0, 0, 0, 0, -1))).tm_wday]})"
                for x in due[:5])] if due else []
            repeats = [r for r in self.reminders if r.get("repeat")]
            if repeats:
                lines.append(f"반복 알림 {len(repeats)}개가 이번 주에도 울려요")
            if lines:
                extra = "\n".join(lines + ([extra] if extra else []))
        if self.city:
            self.tell_weather("today", extra, quiet=True)
        elif extra:
            self.say(extra, 5)

    def check_update(self, by_hand=False):
        if getattr(self, "updating", False):
            return
        self.updating = True
        if by_hand:
            self.say("새 버전이 있는지 볼게요…", 2, True)
        import threading

        def work():
            self.update_result = (download_update(), by_hand)
            self.updating = False
        threading.Thread(target=work, daemon=True).start()

    def poll_update(self, now):
        if self.update_result is None:
            if (now >= self.next_update_check and self.auto_update_var.get()
                    and not getattr(self, "updating", False)):
                self.next_update_check = now + 6 * 3600
                self.check_update()
            return
        (status, new, notes), by_hand = self.update_result
        self.update_result = None
        if status in ("latest", "skipped"):
            if by_hand:
                self.say(f"지금이 최신이에요 (v{VERSION})", 2.5, True)
        elif status == "failed":
            if by_hand:
                self.say("업데이트를 확인하지 못했어요. 인터넷을 확인해 주세요", 3, True)
            print("update failed:", notes, file=sys.stderr)
        else:
            self.say(f"새 버전 v{new}으로 바뀌어요!" + (f"\n{notes}" if notes else ""), 3, True)
            self.root.after(3200, lambda: self.restart(new))

    def restart(self, new_version="?"):
        """Hand over to the new version. The previous version's file watches it start (see
        watch_update) and puts itself back if the new one does not settle in."""
        with open(TRIAL_FILE, "w", encoding="utf-8") as f:
            json.dump({"from": VERSION, "to": new_version, "at": time.time()}, f)
        script = PREV_PYW if os.path.exists(PREV_PYW) else PET_PYW
        args = ["--watch-update", str(os.getpid()), new_version] if script == PREV_PYW else ["--restart"]
        subprocess.Popen([pythonw_exe(), script] + args, cwd=HERE,
                         creationflags=0x00000008 | 0x00000200)  # detached, own group
        self.quit()

    def settle_in(self):
        """A fresh version that has run a while without trouble tells the watcher it may go."""
        if self.tick_errors < 10 and os.path.exists(TRIAL_FILE):
            try:
                os.remove(TRIAL_FILE)
            except OSError:
                pass

    def start_tray(self):
        try:
            self.tray = Tray(os.path.join(HERE, "bear.ico"), "뭉치 (클릭하면 불러와요)", self.tray_commands,
                             lambda: bool(self.user_hide_until))
        except Exception as ex:
            print("tray failed:", ex, file=sys.stderr)

    def poll_tray(self):
        if self.tray is None:
            return
        import queue
        try:
            cmd = self.tray.queue.get_nowait()
        except queue.Empty:
            return
        self.last_asked = time.time()
        if cmd == "come":
            self.user_hide_until = 0.0
            for pet in self.group():
                if pet.hidden_by == "user":
                    pet.unhide()
            if self.hidden_by:
                return  # something is fullscreen here: stay hidden
            pt = wt.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            l, t, r, b = area_at(pt.x, pt.y)  # come to the screen the person is using
            self.x, self.y = r - self.W - 60, t
            self.state, self.platform, self.vy, self.vx = "fall", None, 0, 0
            self.say(random.choice(["여기 있어요!", "불렀어요?", "짠!"]), 2, True)
        elif cmd == "hide":
            self.hide_for(30)
        elif cmd == "show":
            self.user_hide_until = 0.0
            self.check_hiding(time.time())
        elif cmd == "talk":
            self.open_ask()
        elif cmd == "menu":
            pt = wt.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            self.on_menu_at(pt.x, pt.y)
        elif cmd == "settings":
            self.open_settings()
        elif cmd == "update":
            self.check_update(by_hand=True)
        elif cmd == "quit":
            self.quit()

    # ----- useful things -----

    def check_waiting(self, now):
        """Claude has a question up for the person: come and say so, once at 10 s, again at 2 min."""
        since = self.waiting_since
        if not since:
            return
        waited = now - since / 1000
        told_for, told_times = self.wait_told
        if told_for != since:
            told_times = 0
        if waited >= 10 and told_times == 0 or waited >= 120 and told_times == 1:
            self.wait_told = (since, told_times + 1)
            what = f" ({self.waiting_tool})" if self.waiting_tool else ""
            text = ("클로드가 허락을 기다려요!" if told_times == 0 else "클로드가 아직 기다리고 있어요…") + what
            self.announce(text, "confused", urgent=True)

    def check_deadlines(self, now):
        lt = time.localtime(now)
        today = time.strftime("%Y-%m-%d", lt)
        tomorrow = time.strftime("%Y-%m-%d", time.localtime(now + 86400))
        news, changed = [], False
        for x in self.todos:
            due = x.get("due")
            if due == tomorrow and lt.tm_hour >= 18 and "eve" not in x["told"]:
                x["told"].append("eve")
                news.append(f"내일까지: {x['text']}")
            elif due == today and lt.tm_hour >= 9 and "day" not in x["told"]:
                x["told"] += ["eve", "day"]
                news.append(f"오늘까지예요: {x['text']}")
        if news:
            save_settings(todos=self.todos)
            self.announce(" / ".join(news), "star")

    def check_reminders(self, now):
        due = [r for r in self.reminders if r["at"] <= now]
        if not due:
            return
        keep = [r for r in self.reminders if r["at"] > now]
        for r in due:  # a repeating one goes round again
            if r.get("repeat"):
                keep.append(dict(r, at=next_repeat(r["repeat"], r["h"], r["m"], now)))
        self.reminders = sorted(keep, key=lambda r: r["at"])
        save_settings(reminders=self.reminders)
        for i, r in enumerate(due):
            late = now - r["at"] > 120 and not r.get("repeat")
            what = r.get("text") or "알림 시간이에요!"
            text = f"{'(놓친 알림) ' if late else ''}{what}"
            self.root.after(i * 7000, lambda t=text: self.announce(f"알림: {t}", "star", urgent=True))

    def check_battery(self):
        class SPS(ctypes.Structure):
            _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte),
                        ("saver", ctypes.c_ubyte), ("life", wt.DWORD), ("full", wt.DWORD)]
        st = SPS()
        if not kernel32.GetSystemPowerStatus(ctypes.byref(st)) or st.flag & 128 or st.pct > 100:
            return  # no battery (a desktop) or unknown
        if st.ac == 1:
            self.battery_told = 100  # plugged in: start over
            return
        for level in (20, 10, 5):
            if st.pct <= level < self.battery_told:
                self.battery_told = level
                self.announce(f"배터리가 {st.pct}% 남았어요. 충전기 꽂아 주세요!", "cry", urgent=level <= 10)
                break

    def log_focus(self, now):
        mins = int(round((min(now, self.focus_until or now) - self.focus_started) / 60))
        if mins <= 0 or not self.focus_started:
            return
        day = time.strftime("%Y-%m-%d", time.localtime(now))
        self.focus_log[day] = self.focus_log.get(day, 0) + mins
        keep = sorted(self.focus_log)[-60:]  # two months is plenty
        self.focus_log = {d: self.focus_log[d] for d in keep}
        save_settings(focus_log=self.focus_log)
        self.focus_started = 0.0
        self.earn("focus", mins)

    def focus_report(self):
        now = time.time()
        lt = time.localtime(now)
        today = self.focus_log.get(time.strftime("%Y-%m-%d", lt), 0)
        if self.focus_kind == "focus" and self.focus_until and self.focus_started:
            today_live = int((now - self.focus_started) / 60)
        else:
            today_live = 0
        week = 0
        for back in range(lt.tm_wday + 1):  # Monday to today
            week += self.focus_log.get(time.strftime("%Y-%m-%d", time.localtime(now - back * 86400)), 0)
        hm = lambda m: f"{m // 60}시간 {m % 60}분" if m >= 60 else f"{m}분"
        live = f" (지금 {hm(today_live)}째 집중 중)" if today_live else ""
        if today + week + today_live == 0:
            return "아직 집중 기록이 없어요. '타이머 25'로 시작해 볼까요?"
        return f"오늘 {hm(today)} · 이번 주 {hm(week)} 집중했어요{live}"

    def add_reminder(self, at, what):
        self.reminders = sorted(self.reminders + [{"at": at, "text": what}], key=lambda r: r["at"])
        save_settings(reminders=self.reminders)
        left = at - time.time()
        if left < 60:
            when = f"{max(1, int(round(left)))}초 뒤에"
        elif left < 3600:
            when = f"{int(round(left / 60))}분 뒤에"
        else:
            when = when_text(at) + "에"
        self.say(f"{when} 알려 줄게요" + (f": {what}" if what else ""), 3.5, True)

    def list_reminders(self):
        if not self.reminders:
            self.say("예약된 알림이 없어요", 2.5, True)
            return
        lines = [f"{i}. " + (f"[{repeat_name(r['repeat'])}] 다음 " if r.get("repeat") else "")
                 + f"{when_text(r['at'])}  {r.get('text') or '알림'}" for i, r in enumerate(self.reminders[:8], 1)]
        self.say("\n".join(["알림 목록"] + lines), 3 + 1.5 * len(lines), True)

    def list_todos(self):
        if not self.todos:
            self.say("할 일이 없어요! '할 일 ○○'로 적어 둘 수 있어요", 3, True)
            return
        lines = [f"{i}. {x['text']}" + (f"  ({due_text(x['due'])})" if x.get("due") else "")
                 for i, x in enumerate(self.todos[:10], 1)]
        more = [f"… 그리고 {len(self.todos) - 10}개 더"] if len(self.todos) > 10 else []
        self.say("\n".join(["할 일"] + lines + more), 3 + 1.5 * len(lines), True)

    def open_target(self, name):
        target = self.shortcuts.get(name) or DEFAULT_SHORTCUTS.get(name)
        if target is None and re.match(r"^([a-zA-Z]:[\\/]|\\\\|https?://|www\.)", name):
            target = name
        if target is None:
            close = [k for k in list(self.shortcuts) + list(DEFAULT_SHORTCUTS) if name in k or k in name]
            target = (self.shortcuts.get(close[0]) or DEFAULT_SHORTCUTS.get(close[0])) if close else None
        if target is None:
            self.set_local("confused", 4, f"'{name}'은(는) 모르는 이름이에요. '바로가기 {name} 경로'로 알려 주세요")
            return
        if target.startswith("www."):
            target = "https://" + target
        try:
            os.startfile(target)
            self.set_local("happy", 2.5, random.choice(["열었어요!", "짠! 열었어요", "여기요~"]))
        except OSError:
            self.set_local("cry", 3.5, "열 수가 없어요… 경로를 확인해 주세요")

    def run_errand(self, words):
        """찾기 심부름: think about it a moment with a magnifier, then open the page that has the answer."""
        engine = load_settings().get("errand_site", "naver")
        kind, url = errand_url(words, engine)
        self.set_local("thinking", 2.2, f"🔍 '{words}'\n{ERRAND_SAY[kind]}")
        self.pause = max(self.pause, 50)

        def go():
            if open_url(url):
                self.set_local("happy", 3, random.choice(["찾았어요! 화면에서 골라 보세요~", "여기 있어요! 🔍",
                                                          "심부름 완료! 천천히 보세요~"])
                               + ("\n(가격은 예약 전에 한 번 더 확인해요!)" if kind in ("flight", "hotel", "shop") else ""))
                self.bond(1)
                self.earn("errand")
            else:
                self.say("브라우저를 못 열었어요…", 2.5, True)
        self.root.after(1600, go)

    def set_errand_site(self, key):
        save_settings(errand_site=key)
        self.say({"naver": "이제 네이버에서 찾아올게요!", "google": "이제 구글에서 찾아올게요!"}[key], 2.5, True)

    def ask_claude(self, question):
        """Put the question on the clipboard and in Claude's prompt box; the person presses Enter."""
        self.root.clipboard_clear()
        self.root.clipboard_append(question)
        self.root.update()
        try:
            open_claude()
        except OSError:
            self.say("클로드를 못 찾겠어요. 질문은 복사해 뒀어요 (Ctrl+V)", 3.5, True)
            return

        def paste(tries=0):
            claude = claude_window()
            if claude and user32.GetForegroundWindow() == claude:
                for vk, up in ((0x11, 0), (0x56, 0), (0x56, 2), (0x11, 2)):  # Ctrl+V
                    user32.keybd_event(vk, 0, up, 0)
                self.say("클로드 입력창에 넣었어요. Enter만 누르세요!", 3.5, True)
            elif tries < 8:
                self.root.after(500, lambda: paste(tries + 1))
            else:
                self.say("질문을 복사해 뒀어요. 클로드에 붙여 넣으세요 (Ctrl+V)", 3.5, True)
        self.root.after(700, paste)

    def check_clock(self, now):
        if self.lan is not None:
            self.lan_tick(now)
        self.check_waiting(now)
        self.check_reminders(now)
        self.check_shutdown(now)
        if self.tick % 30 == 0:
            self.check_away(now)
            self.check_event(now)
            self.check_surprise(now)
            self.check_gift(now)
            self.check_bedtime(now)
            if self.tick % 300 == 0:
                self.check_unlocks()
                self.check_rewards()
                self.check_late(now)
            if self.city and now > self.next_weather:
                self.next_weather = now + 30 * 60
                name, lat, lon = self.city
                self.background(lambda: weather_now(lat, lon),
                                lambda r, e: setattr(self, "weather", (weather_kind(*r),) + tuple(r)) if e is None else None)
            if self.clip_on:
                self.check_clipboard()
        if now >= self.next_battery:
            self.next_battery = now + 30
            self.check_battery()
            if idle_seconds() < 300:  # tell about deadlines when someone is there
                self.check_deadlines(now)
            self.morning_note(now)
            self.daily_hello()
            self.together(now)
            self.offer_daily()
        if self.focus_until and now >= self.focus_until:
            kind, self.focus_until = self.focus_kind, 0.0
            if kind == "focus":
                self.log_focus(now)
                self.announce(f"{minutes_text(self.focus_min)} 끝! 수고했어요, {minutes_text(self.break_min)} 쉬어요", urgent=True)
                self.focus_kind = None
            else:
                self.announce("쉬는 시간 끝! 다시 해 볼까요?", "star", urgent=True)
                self.focus_kind = None
        if self.dnd_until and self.dnd_until != math.inf and now >= self.dnd_until:
            self.dnd_until = 0.0
            save_settings(dnd_until=0)
            self.set_local("happy", 3, "방해 금지 끝났어요!")
        if self.dnd():
            self.next_remind = max(self.next_remind, now + 600)
            self.next_hour_check = max(self.next_hour_check, now + 60)
            return
        if self.remind_on.get() and now >= self.next_remind and not self.focus_until:
            if idle_seconds() < 300:  # they are at the computer
                self.announce(random.choice(REMINDERS), "star")
                self.next_remind = now + REMIND_EVERY
            else:
                self.next_remind = now + 300
        if now >= self.next_hour_check:
            self.next_hour_check = now + 60
            lt = time.localtime()
            day, hour = lt.tm_yday, lt.tm_hour
            if hour == 12 and (day, "lunch") not in self.greeted:
                self.greeted.add((day, "lunch"))
                self.say("점심시간이다! 맛있는 거 먹어요", 4)
            elif hour == 18 and (day, "evening") not in self.greeted:
                self.greeted.add((day, "evening"))
                self.say("벌써 저녁이에요. 오늘도 수고했어요!", 4)
            elif (hour >= 23 or hour < 5) and self.state == "walk" and self.mood() == "idle" \
                    and random.random() < 0.15:
                self.set_local("sleepy", 25, random.choice(["이제 자요…", "하암… 졸려요", "내일 해요 우리"]))

    # ----- mood and speech -----

    def mood(self):
        if self.state == "held":
            return "oops"
        if self.state == "bite":
            return "bite"
        if self.state == "eat":
            if self.local_mood == "honey" and time.time() < self.local_until:
                return "honey"  # the bear with its honey pot
            return "eat"
        if self.state == "rush":
            return "star"
        if self.state in ("chase", "shove", "stomp", "hide"):
            return "mischief"
        if self.local_mood and time.time() < self.local_until:
            return self.local_mood
        self.local_mood = None
        return self.file_mood

    def set_local(self, mood, seconds, note=None):
        self.local_mood, self.local_until = mood, time.time() + seconds
        if note:
            self.say(note)

    def read_state(self):
        try:
            m = os.path.getmtime(STATE_FILE)
            if m == self.state_mtime:
                return
            self.state_mtime = m
            with open(STATE_FILE, encoding="utf-8") as f:
                data = json.load(f)
            self.file_mood = data.get("mood", "idle")
            xp = data.get("xp")
            self.code_xp = int(xp) if xp is not None else xp_for(int(data.get("level", 1)))
            self.refresh_level(cheer=getattr(self, "seen_level", None) is not None)
            self.seen_level = self.level
            done, took = data.get("doneAt"), data.get("took", 0)
            if self.friend_of is None and done != self.last_done:
                fresh = self.last_done is not None or (done and time.time() * 1000 - done < 30_000)
                self.last_done = done
                if done and fresh and took >= LONG_TURN:
                    took = int(took)
                    spent = f"{took // 60}분 {took % 60}초" if took >= 60 else f"{took}초"
                    self.announce(f"클로드가 다 했어요! ({spent} 걸렸어요)")
                    return
            self.waiting_since, self.waiting_tool = data.get("waitingSince"), data.get("waitingTool") or ""
            note = data.get("note", "")
            if self.friend_of is not None:
                return  # the friend mirrors the mood, the main pet does the talking
            if note and note != self.last_note:
                self.last_note = note
                if time.time() >= getattr(self, "quiet_until", 0):
                    self.say(note)
        except (OSError, ValueError):
            pass

    def say(self, text, seconds=3.0, force=False):
        if self.hidden_by:
            return
        if not force and self.floor_taken():
            return  # someone else is talking about something else: keep it to itself
        if self.dnd() and not force:
            now = time.time()
            main = self.friend_of or self
            asked = max(self.last_touch, self.last_asked, main.last_asked)
            if now - asked > 15:  # it only answers when spoken to
                return
        self.bubble_label.config(text=text)
        self.bubble_since = time.time()
        self.bubble_until = time.time() + max(seconds, read_time(text))
        self.bubble.update_idletasks()  # measure once per text, not every frame
        self.bubble_size = (self.bubble.winfo_reqwidth(), self.bubble.winfo_reqheight())
        self.bubble_at = None
        self.bubble.deiconify()
        self.place_bubble()

    def place_bubble(self):
        bw, bh = self.bubble_size
        at = (int(self.x + self.W / 2 - bw / 2), max(int(self.y) - bh + 2 * S, 0))
        at = self.make_room(at, bw, bh)
        # keep it on the pet's monitor, so a pet peeking out from the edge of the screen still
        # shows its whole bubble instead of half of it
        l, t, r, b = self.where()
        at = (int(min(max(at[0], l + 2), max(l + 2, r - bw - 2))), int(min(max(at[1], t), max(t, b - bh))))
        if at != self.bubble_at:
            self.bubble_at = at
            self.bubble.geometry(f"+{at[0]}+{at[1]}")

    def make_room(self, at, bw, bh):
        """If the other pet's bubble is in the way, the newer bubble moves: to the side,
        toward its own pet, or else up on top of the other one."""
        x, y = at
        now = time.time()
        for o in self.others():
            if o.bubble_at is None or now >= o.bubble_until or o.bubble_since > self.bubble_since:
                continue  # no bubble there, or ours is older and keeps its place
            ox, oy = o.bubble_at
            ow, oh = o.bubble_size
            gap = 4
            if x + bw + gap <= ox or ox + ow + gap <= x or y + bh + gap <= oy or oy + oh + gap <= y:
                continue  # not touching
            mid = self.x + self.W / 2
            side = ox + ow + gap if mid >= ox + ow / 2 else ox - bw - gap
            l, t, r, b = self.where()
            # to the side if the bubble still hangs over our own pet and stays on screen
            if abs(side + bw / 2 - mid) <= bw / 2 + self.W / 3 and l <= side and side + bw <= r:
                x = side
            elif oy - bh - gap >= t:
                y = oy - bh - gap
            else:
                y = oy + oh + gap
        return (int(x), int(y))

    # ----- touch -----

    def on_press(self, e):
        self.last_touch = time.time()
        self.release_cursor()
        self.press = (e.x_root, e.y_root, e.x_root - self.x, e.y_root - self.y, time.time())
        self.trail = [(time.time(), e.x_root, e.y_root)]

    def on_drag(self, e):
        if not self.press:
            return
        px, py, ox, oy, _ = self.press
        if self.state != "held" and abs(e.x_root - px) + abs(e.y_root - py) < 5:
            return
        if self.state != "held":
            if self.mood() == "sleepy":
                self.grumpy = "자는데 왜 깨워! 흥!"
            self.state, self.platform = "held", None
            self.say(self.line("held", ["으앗! 내려줘~", "어디 가는 거야?", "높다아…"]), 1.5)
        self.x, self.y = e.x_root - ox, e.y_root - oy
        self.trail = (self.trail + [(time.time(), e.x_root, e.y_root)])[-6:]

    def on_release(self, e):
        if self.state == "held":
            t0, x0, y0 = self.trail[0]
            frames = max(time.time() - t0, 0.016) * 1000 / FRAME_MS
            self.vx = max(-45, min(45, (e.x_root - x0) / frames))
            self.vy = max(-45, min(45, (e.y_root - y0) / frames))
            self.state = "fall"
            if self.visitor is not None:
                self.hurt_visitor("thrown" if abs(self.vx) + abs(self.vy) > 18 else "grabbed")
                self.visitor["phase"] = "flee"
                self.say(random.choice(["으아악! 던지지 마~!", "잘못했어요~!!", "꺄악! 집에 갈래!"])
                         if abs(self.vx) + abs(self.vy) > 18 else random.choice(["히익, 내려 줘요…", "자, 잘못했어요…"]), 1.8, True)
            elif abs(self.vx) + abs(self.vy) > 18:
                now = time.time()
                self.throws = [t for t in self.throws if now - t < 30] + [now]
                if len(self.throws) >= 3:
                    self.throws = []
                    self.grumpy = self.line("cross", ["그만 던져!! 흥!", "나 화났어!", "어지럽다고!!"])
                else:
                    self.say(self.line("thrown", ["우와아아~!"]), 1.5)
        elif self.press and time.time() - self.press[4] < 0.35:
            self.on_click()
        self.press = None

    def on_click(self):
        now = time.time()
        if self.state == "hide":
            self.state = "fall"
            self.vy, self.vx = -10, -self.dir * 4
            self.set_local("party", 3, "들켰다! 헤헤")
            return
        self.clicks = [t for t in self.clicks if now - t < 1.5] + [now]
        if len(self.clicks) >= 4:
            self.clicks = []
            self.tickles = [t for t in self.tickles if now - t < 15] + [now]
            if len(self.tickles) >= 3:
                self.tickles = []
                self.set_local("angry", 3, random.choice(["아 진짜! 그만 간지럽혀!", "흥! 삐졌어", "으으으…!"]))
                return
            self.set_local("party", 3, random.choice(["간지러워! 크크크", "그만그만~ 히히", "꺄르르!"]))
            if self.state in ("walk", "rest"):
                self.state, self.vy, self.platform = "fall", -8, None
        else:
            self.pat()

    def on_hover(self, e):
        # rubbing: the cursor going back and forth over the pet
        if self.state not in ("walk", "rest"):
            return
        if self.last_rub_x is not None:
            d = e.x_root - self.last_rub_x
            if abs(d) > 3:
                sign = 1 if d > 0 else -1
                if sign != self.last_rub_dir:
                    now = time.time()
                    self.rubs = [t for t in self.rubs if now - t < 1.5] + [now]
                    self.last_rub_dir = sign
                    self.last_touch = now
                    if len(self.rubs) >= 6:
                        self.rubs = []
                        self.set_local("love", 3, random.choice(["기분 좋아~", "거기 거기!", "골골골…"]))
        self.last_rub_x = e.x_root

    def on_double(self, e):
        """A double click: a hop, then what the person chose (Claude, the talk box, a snack…)."""
        self.last_touch = time.time()
        if self.state in ("walk", "rest"):
            self.state, self.platform = "fall", None
            self.vy, self.vx = -12, 0
        choice = self.double_var.get() if hasattr(self, "double_var") else "auto"
        ai = self.ai_var.get() if hasattr(self, "ai_var") else "claude"
        if choice == "auto":  # their AI, if there is one to open; else the talk box
            missing = ai == "none" or (ai == "claude" and not self.claude_here) or (ai == "custom" and not load_settings().get("ai_custom"))
            choice = "talk" if missing else "claude"
        if choice == "claude" and ai == "none":
            choice = "talk"
        if choice == "talk":
            self.root.after(150, self.open_ask)
        elif choice == "snack":
            self.snack()
        elif choice == "claude":
            self.open_ai(ai)
        else:
            self.set_local("happy", 1.5, random.choice(["폴짝!", "점프~", "헤헤"]))

    def fill_ai_menu(self):
        m = self.ai_menu
        m.delete(0, "end")
        mine = self.ai_var.get()
        custom = load_settings().get("ai_custom") or ""
        for key, name, _ in AIS:
            if key == "none" or (key == "custom" and not custom):
                continue
            m.add_command(label=("● " if key == mine else "") + name, command=lambda k=key: self.open_ai(k))
        m.add_separator()
        m.add_command(label="내가 쓰는 AI 바꾸기는 뭉치 설정에서", state="disabled")

    def pick_ai(self, key):
        """Settings → the AI a double click opens. "직접 고른 것" asks where to go."""
        if key == "custom":
            from tkinter import simpledialog
            old = load_settings().get("ai_custom") or ""
            where = simpledialog.askstring("뭉치", "열 웹 주소나 프로그램 경로를 적어 주세요\n(예: https://… 또는 C:\\…\\프로그램.exe)",
                                           initialvalue=old, parent=self.root)
            if not where or not where.strip():
                self.ai_var.set(load_settings().get("ai", "claude"))
                return
            save_settings(ai="custom", ai_custom=where.strip())
        else:
            save_settings(ai=key)
        self.say("더블클릭하면 말 걸기 칸이 열려요" if key == "none" else f"이제 더블클릭하면 {AI_NAMES[key] if key != 'custom' else '고른 곳'}을(를) 열어요!", 2.5, True)

    def open_ai(self, key):
        """Open one of the AIs: the Claude app if it is here, else each one's web page (or their own pick)."""
        if key == "claude" and self.claude_here:
            self.call_claude()
            return
        if key == "custom":
            where = load_settings().get("ai_custom") or ""
        else:
            where = dict((k, url) for k, _, url in AIS).get(key, "")
        if not where:
            self.root.after(150, self.open_ask)
            return
        try:
            os.startfile(where)
        except OSError as ex:
            print("open ai failed:", ex, file=sys.stderr)
            self.set_local("cry", 3, "열 수가 없어요… 주소나 경로를 확인해 주세요")
            return
        name = AI_NAMES.get(key, "") if key != "custom" else ""
        self.set_local("star", 2.5, f"{name} 불러왔어요!" if name else "열었어요!")

    def call_claude(self):
        if not has_claude():
            self.claude_here = False
            self.set_local("confused", 3.5, "클로드가 이 컴퓨터에 없어요. 더블클릭은 말 걸기로 할게요")
            return
        try:
            shown = open_claude()
        except OSError as ex:
            print("open claude failed:", ex, file=sys.stderr)
            self.set_local("cry", 2.5, "클로드를 못 찾겠어요…")
            return
        self.set_local("star", 2.5, random.choice(["클로드 불러왔어요!", "짠! 클로드예요", "같이 일하자!"])
                       if shown else "클로드 깨우는 중…")

    def on_menu(self, e):
        self.release_cursor()
        self.last_asked = time.time()
        main = self.friend_of or self
        try:
            main.timer_menu.entryconfig(0, label=f"집중 시작 ({minutes_text(main.focus_min)})")
        except (tk.TclError, AttributeError):
            pass
        try:
            for menu in (main.menu, main.timer_menu):
                for i in range(menu.index("end") + 1):
                    if menu.type(i) != "cascade":
                        continue
                    if menu.entrycget(i, "menu") == str(main.dnd_menu):
                        menu.entryconfig(i, label=main.dnd_label())
                    elif menu.entrycget(i, "menu") == str(main.timer_menu):
                        menu.entryconfig(i, label="집중 · 방해 금지" + (" (방해 금지 켜짐)" if main.dnd() else ""))
        except (tk.TclError, AttributeError):
            pass
        if self.friend_of is None:
            try:
                shown = HOTKEYS[self.hotkey][0]
                self.menu.entryconfig(0, label=self.level_line())
                self.menu.entryconfig(1, label="말 걸기…" + (f" ({shown})" if HOTKEYS[self.hotkey][1] else ""))
            except tk.TclError:
                pass
        self.menu.tk_popup(e.x_root, e.y_root)

    def on_menu_at(self, x, y):
        class Spot:
            x_root, y_root = x, y
        self.on_menu(Spot())

    def flap_wings(self, bird):
        """Two little windows at the sides with a wing each, beating up and down."""
        z = self.skin["zoom"]
        wings = getattr(self, "wings", None)
        if wings is None:
            wings = []
            for side in (0, 1):
                w = tk.Toplevel(self.root)
                w.overrideredirect(True)
                w.attributes("-topmost", True)
                w.attributes("-transparentcolor", KEY)
                w.configure(bg=KEY)
                c = tk.Canvas(w, width=5 * z, height=10 * z, bg=KEY, highlightthickness=0)
                c.pack()
                wings.append((w, c))
            self.wings, self.wing_up = wings, None
        up = (self.tick // bird["beat"]) % 2 == 0
        outline, body, light = bird["colours"]
        colour = {"A": "#FFFFFF", "B": outline, "C": body, "D": light}
        if up != self.wing_up:
            self.wing_up = up
            for side, (w, c) in enumerate(wings):
                c.delete("all")
                art = bird.get("art", (WING_UP, WING_DOWN))[0 if up else 1]
                for j, row in enumerate(art):
                    if side:
                        row = row[::-1]
                    for i, ch in enumerate(row):
                        if ch in colour:
                            drop = 0 if up else bird.get("drop", 4)
                            c.create_rectangle(i * z, (j + drop) * z, (i + 1) * z, (j + 1 + drop) * z,
                                               fill=colour[ch], width=0)
        top = int(self.y + SKIN_TOP + 6 * z)
        wings[0][0].geometry(f"{5 * z}x{10 * z}+{int(self.x - 4 * z)}+{top}")
        wings[1][0].geometry(f"{5 * z}x{10 * z}+{int(self.x + self.W - z)}+{top}")

    def wingless(self, frame, bird):
        """The same picture with the folded wing on the body painted over in body colour (kept for next time)."""
        cache = getattr(self, "wingless_cache", None)
        if cache is None:
            cache = self.wingless_cache = {}
        if id(frame) in cache:
            return cache[id(frame)][1]
        z = self.skin["zoom"]
        pic = tk.PhotoImage(width=frame.width(), height=frame.height())
        pic.tk.call(pic, "copy", frame)
        body = bird["colours"][1]
        for y in range(10, 15):  # where the wing sits, facing either way
            for x in range(5, 14):
                if x * z < frame.width() and y * z < frame.height():
                    c = frame.get(x * z + z // 2, y * z + z // 2)
                    if tuple(int(v) for v in (c if isinstance(c, tuple) else str(c).split()))[:3] == bird["fold"]:
                        pic.put(body, to=(x * z, y * z, (x + 1) * z, (y + 1) * z))
        cache[id(frame)] = (frame, pic)  # hold the frame too, so its id is not reused
        return pic

    def strain_face(self, frame, flip, beat):
        """The chicken's struggling face painted on a picture (kept for next time)."""
        cache = self.wingless_cache
        key = ("strain", id(frame), flip, beat)
        if key in cache:
            return cache[key][1]
        z = self.skin["zoom"]
        size = frame.width() // z
        pic = tk.PhotoImage(width=frame.width(), height=frame.height())
        pic.tk.call(pic, "copy", frame)
        body = (250, 246, 240)
        for x, y, colour in STRAIN_FACE + STRAIN_DROPS[beat]:
            if flip:
                x = size - 1 - x
            pic.put(colour, to=(x * z, y * z, (x + 1) * z, (y + 1) * z))
        for x in range(7, 16):  # the forehead goes red
            xx = size - 1 - x if flip else x
            c = frame.get(xx * z + z // 2, 5 * z + z // 2)
            if tuple(int(v) for v in (c if isinstance(c, tuple) else str(c).split()))[:3] == body:
                pic.put("#FF8C96", to=(xx * z, 5 * z, (xx + 1) * z, 6 * z))
        cache[key] = (frame, pic)
        return pic

    def draw_fish(self, beat, flip, top):
        z = self.skin["zoom"]
        size = self.skin["w"] // z
        art = FISH_ART if beat % 4 < 2 else [r[::-1] for r in FISH_ART]
        for j, row in enumerate(art):
            for i, ch in enumerate(row):
                if ch in FISH_COLOURS:
                    x = 8 + i
                    if flip:
                        x = size - 1 - x
                    y = top + (FISH_HIGH[beat] - 8 + j) * z
                    self.canvas.create_rectangle(x * z, y, (x + 1) * z, y + z, fill=FISH_COLOURS[ch], width=0)

    def penguin_fish(self):
        """Tosses a little fish up, watches it, gulps it."""
        self.fish_t0 = time.time()
        self.pause = max(self.pause, 80)
        self.set_local("star", 1.8, random.choice(["물고기다~", "간식 시간!", "던져서 받아 먹기~"]))
        self.root.after(1800, lambda: getattr(self, "alive", True) and (self.set_local("happy", 2), self.say(random.choice(["꿀꺽! 맛있다~", "냠! 바다 맛~"]), 1.6)))

    def penguin_happy(self, seconds=2.5):
        self.flippers_until = time.time() + seconds
        self.set_local("happy", seconds)

    def draw_steam(self, phase, flip, top):
        z = self.skin["zoom"]
        size = self.skin["w"] // z
        colour = {"g": "#CDCDD7", "G": "#A0A0AF", "w": "#FFFFFF"}
        for x0, rise, art in ((4, 5 + phase, STEAM), (12, 6 + (phase + 1) % 3, STEAM),
                              (9, 8 + (phase + 2) % 3, [".g.", "gwG", ".G."])):
            for j, row in enumerate(art):
                for i, ch in enumerate(row):
                    if ch in colour:
                        x = x0 + i
                        if flip:
                            x = size - 1 - x
                        y = top + (j - rise) * z
                        self.canvas.create_rectangle(x * z, y, (x + 1) * z, y + z, fill=colour[ch], width=0)

    def has_tail(self, frame, flip):
        """Does this picture have the cat's curled tail where it should be? (Not when curled up, or held.)"""
        z = self.skin["zoom"]
        size = frame.width() // z
        if size != 23:
            return False
        key = ("hastail", id(frame), flip)
        cache = self.__dict__.setdefault("wingless_cache", {})
        if key not in cache:
            x = size - 1 - 1 if flip else 1
            c = frame.get(x * z + z // 2, 16 * z + z // 2)
            rgb = tuple(int(v) for v in (c if isinstance(c, tuple) else str(c).split()))[:3]
            cache[key] = (frame, rgb == (46, 48, 64))
        return cache[key][1]

    def tailless(self, frame, flip):
        """The picture with the curled tail taken off (the tail is drawn up, in its own window)."""
        cache = self.wingless_cache
        key = ("tailless", id(frame), flip)
        if key in cache:
            return cache[key][1]
        z = self.skin["zoom"]
        size = frame.width() // z
        pic = tk.PhotoImage(width=frame.width(), height=frame.height())
        pic.tk.call(pic, "copy", frame)
        for x, y in CAT_TAIL_OFF:
            xx = size - 1 - x if flip else x
            for i in range(z):
                for j in range(z):
                    pic.tk.call(pic, "transparency", "set", xx * z + i, y * z + j, 1)
        for x, y, colour in CAT_TAIL_EDGE:
            xx = size - 1 - x if flip else x
            pic.put(colour, to=(xx * z, y * z, (xx + 1) * z, (y + 1) * z))
        cache[key] = (frame, pic)
        return pic

    def swish_tail(self, flip, top, beat):
        """The tail up and swishing, in a little window just behind the cat."""
        z = self.skin["zoom"]
        cols, rows = 6, 12  # x -4..1, y 7..18 facing right
        win = getattr(self, "tail_win", None)
        if win is None:
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.attributes("-transparentcolor", KEY)
            w.configure(bg=KEY)
            c = tk.Canvas(w, width=cols * z, height=rows * z, bg=KEY, highlightthickness=0)
            c.pack()
            win = self.tail_win = (w, c)
            self.tail_drawn = None
        w, c = win
        if self.tail_drawn != (beat, flip):
            self.tail_drawn = (beat, flip)
            c.delete("all")
            for (x, y), colour in cat_tail_cells(beat).items():
                col = (x + 4) if not flip else (cols - 1 - (x + 4))
                c.create_rectangle(col * z, (y - 7) * z, (col + 1) * z, (y - 6) * z, fill=colour, width=0)
        left = self.x - 4 * z if not flip else self.x + (23 - 2) * z
        w.geometry(f"{cols * z}x{rows * z}+{int(left)}+{int(self.y + top + 7 * z)}")

    def frog_reach(self, flip, top, k):
        """The tongue's far end and the fly, in a little window just in front of the frog."""
        z = self.skin["zoom"]
        cols, rows = 8, 11  # x 25..32, y 11..21 facing right
        win = getattr(self, "reach_win", None)
        if win is None:
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.attributes("-transparentcolor", KEY)
            w.configure(bg=KEY)
            c = tk.Canvas(w, width=cols * z, height=rows * z, bg=KEY, highlightthickness=0)
            c.pack()
            win = self.reach_win = (w, c)
            self.reach_drawn = None
        w, c = win
        if self.reach_drawn != (k, flip):
            self.reach_drawn = (k, flip)
            c.delete("all")
            for (x, y), colour in frog_reach_cells(k).items():
                col = (x - 25) if not flip else (cols - 1 - (x - 25))
                c.create_rectangle(col * z, (y - 11) * z, (col + 1) * z, (y - 10) * z, fill=colour, width=0)
        left = self.x + self.skin["w"] if not flip else self.x - cols * z
        w.geometry(f"{cols * z}x{rows * z}+{int(left)}+{int(self.y + top + 11 * z)}")

    def put_reach_away(self):
        win = getattr(self, "reach_win", None)
        self.reach_win = None
        if win:
            try:
                win[0].destroy()
            except tk.TclError:
                pass

    def frog_tongue(self):
        """A fly buzzes up; the frog watches, opens wide, and - thwip - gulp."""
        self.act_t0 = time.time()
        self.pause = max(self.pause, 80)
        self.set_local("tongue", 24 * 0.14, random.choice(["어? 날벌레다…", "윙윙 소리가…", "저기 뭐가 날아다녀"]))
        self.root.after(2200, lambda: getattr(self, "alive", True) and self.say(random.choice(["냠!", "낼름! 꿀꺽~", "잡았다! 냠냠"]), 1.6))

    def bear_can(self, act):
        """The bear (the new one, 2026-12) has its own moves: honey, pat, yawn."""
        return self.skin_name == "곰돌이.png" and bool(self.skin) and act in self.skin.get("acts", ())

    def bunny_can(self, act):
        """The bunny's own moves (2026-12): groom (세수), cover (귀로 눈 가리기), carrot (당근 오물오물)."""
        return self.skin_name == "토끼.png" and bool(self.skin) and act in self.skin.get("acts", ())

    def bunny_cover(self, note=True):
        """Startled: ears flopped over the eyes, trembling, then one ear up for a peek."""
        if not self.bunny_can("cover") or self.state not in ("walk", "rest"):
            return False
        self.act_t0 = time.time()
        self.pause = max(self.pause, 60)
        self.set_local("cover", 2.6, random.choice(["히익! 안 보여, 안 보여…", "(귀로 눈 꼭)", "무, 무서워…"]) if note else None)
        self.root.after(1750, lambda: getattr(self, "alive", True) and self.local_mood == "cover"
                        and self.say(random.choice(["…갔어?", "(빼꼼)", "이제 괜찮아…?"]), 1.4, force=True))
        return True

    def frog_croak(self):
        self.act_t0 = time.time()
        self.pause = max(self.pause, 60)
        self.set_local("croak", 3.2, random.choice(["개굴~ 개굴~", "개굴개굴!", "개구울~"]))

    def frog_leap(self):
        """Squash down low, then spring up, stretched long."""
        self.act_t0 = time.time()
        self.pause = max(self.pause, 30)
        self.set_local("crouch", 0.5)
        def go():
            if self.state not in ("walk", "rest") or self.local_mood != "crouch":
                return
            self.state, self.platform = "fall", None
            self.vy, self.vx = -14, self.dir * 4
            self.act_t0 = time.time()
            self.set_local("stretch", 3)
            self.say(random.choice(["개굴!", "폴짝~!", "개굴개굴!"]), 1.2)
        self.root.after(450, go)

    # ----- the devil: two little devils, one on the other's head
    def devil_glance(self):
        """Now and then one of the two looks the other way: 'glance_b' (the one below), 'glance_t' (the top one)."""
        now = time.time()
        if not hasattr(self, "glance_next"):
            self.glance, self.glance_next = None, now + random.uniform(6, 18)
        if self.glance and now < self.glance[1]:
            return self.glance[0]
        self.glance = None
        if now > self.glance_next:
            self.glance = (random.choice(["glance_b", "glance_b", "glance_t"]), now + random.uniform(1.5, 3.2))
            self.glance_next = now + random.uniform(10, 26)
            return self.glance[0]
        return None

    def forkless(self, frame, flip):
        """The picture without the trident (x 16 and on; its dark dots at x 15 become the white rim)."""
        cache = self.__dict__.setdefault("wingless_cache", {})
        key = ("forkless", id(frame))
        if key in cache:
            return cache[key][1]
        z = self.skin["zoom"]
        size = frame.width() // z
        pic = tk.PhotoImage(width=frame.width(), height=frame.height())
        pic.tk.call(pic, "copy", frame)
        for x in range(15, size):
            xx = size - 1 - x if flip else x
            for y in range(frame.height() // z):
                if pic.transparency_get(xx * z + z // 2, y * z + z // 2):
                    continue
                if x >= 16:
                    for i in range(z):
                        for j in range(z):
                            pic.tk.call(pic, "transparency", "set", xx * z + i, y * z + j, 1)
                else:
                    pic.put("#FFFFFF", to=(xx * z, y * z, (xx + 1) * z, (y + 1) * z))
        cache[key] = (frame, pic)
        return pic

    def devil_cells(self, side, frame, flip):
        """The tail and wings with their white rim: (outside the frame, inside it), facing-right dots. Inside, only
        where the picture is empty or its rim: they are behind the body and what it holds."""
        cache = self.__dict__.setdefault("wingless_cache", {})
        key = ("devilcells", side, id(frame))
        if key in cache:
            return cache[key][1]
        z = self.skin["zoom"]
        size = frame.width() // z
        def empty(x, y):
            if x < 0 or x >= size or y < 0 or y >= frame.height() // z:
                return True
            xx = size - 1 - x if flip else x
            if frame.transparency_get(xx * z + z // 2, y * z + z // 2):
                return True
            c = frame.get(xx * z + z // 2, y * z + z // 2)
            return tuple(int(v) for v in (c if isinstance(c, tuple) else str(c).split()))[:3] == (255, 255, 255)
        cells = devil_tail_cells(side[1], side[2])
        out = dict(cells)
        for (x, y) in cells:
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in cells and empty(*q):
                    out[q] = "#FFFFFF"
        outside = {k: v for k, v in out.items() if k[0] < 0}
        inside = {k: v for k, v in out.items() if k[0] >= 0 and empty(*k)}
        cache[key] = (frame, (outside, inside))
        return outside, inside

    def devil_side(self, side, flip, top, frame):
        """What is beside the devil's frame, in a little window: the tail and far wing, or the one fallen off."""
        z = self.skin["zoom"]
        cols, rows = 16, self.skin["h"] // z
        win = getattr(self, "side_win", None)
        if win is None:
            w = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.attributes("-transparentcolor", KEY)
            w.configure(bg=KEY)
            c = tk.Canvas(w, width=cols * z, height=rows * z, bg=KEY, highlightthickness=0)
            c.pack()
            win = self.side_win = (w, c)
            self.side_drawn = None
        w, c = win
        if self.side_drawn != (side, flip, id(frame)):
            self.side_drawn = (side, flip, id(frame))
            c.delete("all")
            if side[0] == "act":
                pics = self.skin["sides"][side[1]]["left" if flip else "right"]
                c.create_image(0, 0, anchor="nw", image=pics[min(side[2], len(pics) - 1)])
            else:
                for (x, y), colour in self.devil_cells(side, frame, flip)[0].items():
                    col = (-1 - x) if flip else (cols + x)
                    c.create_rectangle(col * z, y * z, (col + 1) * z, (y + 1) * z, fill=colour, width=0)
        left = self.x - cols * z if not flip else self.x + self.skin["w"]
        w.geometry(f"{cols * z}x{rows * z}+{int(left)}+{int(self.y + top)}")

    def put_side_away(self):
        win = getattr(self, "side_win", None)
        self.side_win = None
        if win:
            try:
                win[0].destroy()
            except tk.TclError:
                pass

    def devil_move(self, near):
        """The devil's own pranks, now and then instead of a jab: True if it did one."""
        if self.skin_name != "데빌.png" or not self.skin or "revolt" not in self.skin.get("acts", ()):
            return False
        roll = random.random()
        if near and roll < 0.35 and "sneak" in self.skin.get("alts", {}) and "boo" in self.skin.get("acts", ()):
            self.devil_sneak(min(near, key=lambda o: abs(o.x - self.x)))
            return True
        if roll < 0.65:
            self.devil_revolt()
            return True
        return False

    def devil_revolt(self):
        """The one below wobbles and wobbles, the top one slips off, a sigh of relief, and back on it hops."""
        self.act_t0 = time.time()
        self.pause = max(self.pause, 215)
        self.set_local("revolt", 44 * 0.14)
        later = self.root.after
        later(600, lambda: self.say(random.choice(["끄응…", "무, 무거워…", "끙차…"]), 1.2, force=True))
        later(2000, lambda: self.say(random.choice(["휴~ 살았다", "아이고 허리야", "드디어 자유다!"]), 1.4, force=True))
        later(3500, lambda: self.say(random.choice(["히히, 다시 탄다~", "어딜 도망가~", "내 자리야!"]), 1.4, force=True))

    def devil_sneak(self, o):
        """Low and sly, tiptoeing up to a friend…"""
        self.sneak = {"o": o, "t0": time.time()}
        self.pause = 0
        self.dir = 1 if o.x > self.x else -1
        self.say(random.choice(["쉿…", "살금… 살금…", "히히… 조용히…"]), 1.4, force=True)

    def run_sneak(self, now, l, r):
        sn = self.sneak
        o = sn["o"]
        gap = (o.x - self.x - self.W) if self.dir > 0 else (self.x - o.x - o.W)
        if (not getattr(o, "alive", True) or o.state not in ("walk", "rest") or now - sn["t0"] > 9
                or (o.x > self.x) != (self.dir > 0)):
            self.sneak = None  # gone, or it went past: never mind
            return
        if gap > 4 * self.skin["zoom"]:
            self.x += self.dir * 1.1
            if self.tick % 9 == 0:
                self.step += 1
            self.walk_edges(l, r)
            return
        self.sneak = None  # 왁!
        self.act_t0 = now
        self.pause = max(self.pause, 60)
        self.set_local("boo", 12 * 0.14)
        self.say(random.choice(["왁!!", "워!!", "왁! 놀랐지?"]), 1.4, force=True)
        o.dir = -self.dir
        later = self.root.after
        if o.bunny_cover(note=False):  # the bunny hides behind its ears
            later(450, lambda: o.say(random.choice(["히이익!", "안 보여, 안 보여…"]), 1.6, force=True))
        else:
            o.set_local("oops", 2)
            o.hop(-10)
            later(450, lambda: o.say(random.choice(["히익!", "으악! 깜짝이야!", "엄마야!"]), 1.6, force=True))
        later(1900, lambda: self.say(random.choice(["히히히, 놀랐지?", "히히, 성공~"]), 1.4, force=True))

    def put_tail_away(self):
        win = getattr(self, "tail_win", None)
        self.tail_win = None
        if win:
            try:
                win[0].destroy()
            except tk.TclError:
                pass

    def fold_wings(self):
        wings = getattr(self, "wings", None)
        self.wings = None
        for w, _ in wings or ():
            try:
                w.destroy()
            except tk.TclError:
                pass

    def line(self, event, plain):
        """Its own words for what happened, or the plain ones."""
        own = LINES.get(self.skin_name[:-4] if self.skin_name else "", {}).get(event)
        return random.choice(own or plain)

    def trait(self, key, default=None):
        return PERSONA.get(self.skin_name[:-4] if self.skin_name else "", {}).get(key, default)

    def hearts(self):
        if not self.skin_name:
            return 0
        return load_settings().get("affinity", {}).get(self.skin_name[:-4], 0)

    def bond(self, points):
        """Friendship grows with petting, snacks and play; a new heart is a little moment."""
        if not self.skin_name:
            return
        name = self.skin_name[:-4]
        aff = load_settings().get("affinity", {})
        old = aff.get(name, 0)
        aff[name] = old + points
        save_settings(affinity=aff)
        if heart_level(aff[name]) > heart_level(old):
            def moment():
                self.set_local("love", 3.5)
                self.hop(-8)
                self.say(f"♥ {name}{josa(name, '과', '와')} 더 친해졌어요! {hearts_text(aff[name])}", 3.5, True)
            self.root.after(1400, moment)
            if heart_level(aff[name]) >= 4 > heart_level(old):
                main = self.friend_of or self
                self.root.after(5500, lambda: main.closet is None and not main.hidden_by and main.summon_closet(
                    want="베프", only=[self], line="♥ 베프 옷이 생겼어요! 입어 볼래?"))

    def earn(self, kind, points=None):
        """Desktop time counts toward the level too (no daily limit: petting already has its own pause)."""
        main = self.friend_of or self
        if main is not self:
            return main.earn(kind, points)
        points = DESK_XP.get(kind, 1) if points is None else points
        if points <= 0:
            return
        save_settings(desk_xp=int(load_settings().get("desk_xp", 0) or 0) + points)
        self.refresh_level()

    def refresh_level(self, cheer=True):
        level = level_of(self.code_xp + int(load_settings().get("desk_xp", 0) or 0))
        if cheer and self.friend_of is None and level > self.level and not self.dnd():
            if getattr(self, "level_party_job", None):  # two levels at once: one party for the last one
                self.root.after_cancel(self.level_party_job)
            def party(lv=level):
                self.level_party_job = None
                self.start_party(f"레벨 {lv} 달성! 파티다~!")
            self.level_party_job = self.root.after(500, party)
        self.level = level
        if self.friend_of is None:
            for p in self.others():
                p.level = level

    def level_line(self):
        """'Lv.25  ■■■□□  다음 레벨까지 169' for the top of the menu and the settings window."""
        total = self.code_xp + int(load_settings().get("desk_xp", 0) or 0)
        lv = level_of(total)
        lo, hi = xp_for(lv), xp_for(lv + 1)
        filled = max(0, min(5, round(5 * (total - lo) / (hi - lo))))
        return f"Lv.{lv}  {'■' * filled}{'□' * (5 - filled)}  다음 레벨까지 {hi - total}"

    def level_report(self):
        total = self.code_xp + int(load_settings().get("desk_xp", 0) or 0)
        lv = level_of(total)
        left = xp_for(lv + 1) - total
        return f"지금 레벨 {lv}이에요! 다음 레벨까지 경험치 {left} 남았어요\n(쓰다듬고, 간식 주고, 같이 놀면 쌓여요)"

    def show_hearts(self):
        aff = load_settings().get("affinity", {})
        rows = [f"{n} {hearts_text(v)}" for n, v in sorted(aff.items(), key=lambda kv: -kv[1]) if v > 0]
        if not rows:
            self.say("아직 다들 수줍어해요. 쓰다듬고 같이 놀아 주면 하트가 쌓여요", 3.5, True)
            return
        self.say("친밀도\n" + "\n".join(rows[:8]), 4 + 0.6 * min(8, len(rows)), True)

    def knead(self):
        """The cat, happy, pressing its front paws up and down. False for anyone else."""
        if not (self.skin and "knead" in self.skin.get("acts", ())) or self.state not in ("walk", "rest"):
            return False
        self.act_t0 = time.time()
        self.pause = max(self.pause, 90)
        self.set_local("knead", 2.8)
        return True

    def pat(self):
        self.mission("pat")
        self.play_done("pat")
        if self.comfort_until > time.time():
            self.comfort_until = 0.0
            self.set_local("love", 3.5, random.choice(["흑… 고마워요. 이제 괜찮아요!", "헤헤, 위로받으니까 다 나았어요!",
                                                       "토닥토닥 최고… 다음엔 안 잡힐 거야!"]))
            self.hop(-6)
            if time.time() - self.last_bond > 8:
                self.last_bond = time.time()
                self.bond(2)
                self.earn("pat")
            return
        level = heart_level(self.hearts())
        if self.skin_name == "고양이.png" and level < 3 and random.random() < 0.35:  # not in the mood… or is it
            self.set_local("meh", 2, "흥, 그만해…")
            self.root.after(2200, lambda: (self.knead() or self.set_local("love", 2), self.say("…조금만 더 해도 돼")))
        elif self.trait("pat") and random.random() < 0.5:
            self.set_local("love", 2.5, random.choice(self.trait("pat")))
        else:
            self.set_local("love", 2.5, random.choice(PAT_WORDS[level]))
        if self.skin_name == "고양이.png" and self.local_mood == "love" and random.random() < 0.7:
            self.knead()  # happy: kneading
        if self.skin_name == "펭귄.png" and self.local_mood == "love":
            self.penguin_happy()  # happy: flippers going
        if level >= 3 or self.outfit == "러블리":
            self.hop(-5)
        if self.outfit == "러블리" and time.time() - self.last_bond > 8:
            self.bond(1)  # one more heart's worth for the bow
        if time.time() - self.last_bond > 8:
            self.last_bond = time.time()
            self.bond(2)
            self.earn("pat")
        if not self.soften():
            self.maybe_jealous()

    def soften(self):
        if self.sulk is not None:
            t = min(self.sulk["until"], time.time() + 2.5)
            self.sulk["until"] = t
            o = self.sulk["with"]
            if o.sulk is not None:
                o.sulk["until"] = t
            self.root.after(900, lambda: self.say("…조금 풀렸어", 1.6))
            return True
        return False

    def maybe_jealous(self):
        for o in self.others():
            if o.free() and not self.dnd() and random.random() < 0.5:
                o.play = {"kind": "jealous", "partner": self, "phase": "go", "until": time.time() + 8}

    def is_food(self):
        return bool(self.skin_name) and self.skin_name[:-4] in FOOD_SKINS

    def drop_item(self, kind, seconds, on_click=None):
        """Drop a thing from the top of the screen a little way off, and go after it."""
        keep = None
        if self.goal:
            if self.goal.alive and self.goal.kind in ("frisbee", "balloon"):  # mid-game: the frisbee or balloon stays
                keep = (self.goal, self.goal_until)
            else:
                self.goal.destroy()
        l, t, r, b = self.where()
        side = random.choice([-1, 1])
        x = self.x + self.W / 2 + side * random.uniform(120, 320)
        if not l + 20 < x < r - 40:
            x = self.x + self.W / 2 - side * random.uniform(120, 320)
        item = Item(self.root, kind, max(l, min(r - 30, x)), t, on_click)
        self.items.append(item)
        edible = kind not in TOYS
        self.goal, self.goal_until = item, time.time() + seconds
        if keep:
            self.goal, self.goal_until = keep
        friends_of_food = []
        for other in self.others():
            if edible and other.is_food():
                friends_of_food.append(other)
            elif other.state in ("walk", "rest", "fall"):
                if (edible and other.goal is not None and other.goal.alive and other.goal.kind not in TOYS
                        and other.goal is not item):
                    continue  # still going after the last snack: that one first (or it would lie there forever)
                other.goal, other.goal_until, other.kicks = item, time.time() + seconds, 0
        if edible and self.is_food():
            self.goal = None
            friends_of_food.insert(0, self)
        for i, p in enumerate(friends_of_food):  # bread does not eat a snack: it says hello
            self.root.after(900 + i * 1300, lambda p=p: (p.set_local("love", 2.5), p.say(random.choice(FOOD_HELLO), 2.2, force=True)))
        if edible and all(p.is_food() for p in self.group()):  # nobody to eat it: it goes on its way
            def bye(item=item, p=friends_of_food[0] if friends_of_food else self):
                if item.alive:
                    item.destroy()
                    p.set_local("happy", 2.5)
                    p.say("친구야 잘 가~ 또 놀러 와!", 2.2, force=True)
            self.root.after(int(min(seconds, 15) * 1000), bye)
        self.last_touch = time.time()
        if self.state in ("climb", "hang", "rest") and self.goal is not None:
            self.state, self.vy = "fall", 0
        return item

    def remember_items(self):
        """A snack or toy nobody is going after any more (a party, a new snack came in between):
        someone free goes and gets it, so nothing lies on the floor forever."""
        now = time.time()
        pets = self.group()
        for item in [it for q in pets for it in q.items]:
            if not item.alive or not item.resting or item.held_by is not None:
                continue
            if any(q.goal is item for q in pets) or any(q.state == "eat" for q in pets):
                continue
            free = [q for q in pets if q.goal is None and q.state == "walk" and q.free() and not q.partying()
                    and not (item.kind not in TOYS and q.is_food())]
            if free:
                q = min(free, key=lambda q: abs(q.x + q.W / 2 - item.x))
                q.goal, q.goal_until, q.kicks = item, now + 25, 0

    def snack(self):
        self.mission("snack")
        self.play_done("snack")
        new = self.opened_items("snack")
        if new and random.random() < 0.4:
            return self.give_treat(random.choice(new))
        self.drop_item(random.choice(["honey", "cookie", "apple"]), 30)
        if not self.is_food():
            self.set_local("star", 2, random.choice(["앗! 간식이다!", "냄새 난다… 킁킁", "내 거다!"]))

    def play_ball(self):
        self.play_done("ball")
        new = self.opened_items("toy")
        if new and random.random() < 0.4:
            self.earn("ball")
            return self.give_treat(random.choice(new))
        self.drop_item("ball", 45, self.poke_ball)
        self.earn("ball")
        self.kicks = 0
        self.set_local("star", 2, random.choice(["공놀이 하자!", "공이다~!", "던져 줘서 고마워!"]))

    def opened_items(self, kind):
        lv = (self.friend_of or self).level
        return [k for k, (_, need, what, _) in REWARD_ITEMS.items() if what == kind and lv >= need]

    def give_treat(self, kind):
        """One of the new snacks or toys, each in its own way."""
        main = self.friend_of or self
        if main is not self:
            return main.give_treat(kind)
        name, need, what, _ = REWARD_ITEMS[kind]
        if self.level < need:
            self.say(f"{name}? 레벨 {need}이 되면 생겨요! (지금 레벨 {self.level})", 3, True)
            return
        l, t, r, b = self.where()
        if kind == "frisbee":
            item = self.drop_item(kind, 45, self.throw_frisbee)
            self.throw_frisbee(item, first=True)
            self.set_local("star", 2, "원반이다! 던져 줘요~")
        elif kind == "balloon":
            item = self.drop_item(kind, 30)
            item.x = max(l, min(r - item.size, self.x + self.W / 2 + random.choice([-1, 1]) * random.uniform(60, 110)))
            item.y = b - item.size - 6
            item.place()
            self.set_local("star", 2, "풍선이다~ 잡아야지!")
        elif kind == "beachball":
            self.drop_item(kind, 45, self.poke_ball)
            self.kicks = 0
            self.set_local("star", 2, random.choice(["비치볼이다! 통통 튄다~", "해변 놀이다~!"]))
        else:
            self.drop_item(kind, 30)
            if not self.is_food():
                self.set_local("star", 2, "붕어빵이다! 따끈따끈~" if kind == "taiyaki" else "딸기 케이크다~!!")

    def throw_frisbee(self, item, first=False):
        """Off it flies, across the screen, a little wobble; whoever is after it runs and jumps."""
        if not item.alive or item.held_by is not None:
            return
        l, t, r, b = self.where()
        if first:
            item.x, item.y = self.x + self.W / 2 - item.size / 2, self.y + SKIN_TOP
        towards = 1 if item.x + item.size / 2 < (l + r) / 2 else -1
        item.vx, item.vy, item.flying = towards * random.uniform(10, 15), -random.uniform(5, 9), True
        item.home, item.last_throw = item.x + item.size / 2, time.time()
        catcher = self.friend_of or self
        catcher.goal, catcher.goal_until = item, time.time() + 30
        if catcher.state in ("rest",):
            catcher.state = "walk"
        if not first:
            catcher.say(random.choice(["간다~!", "내가 잡을게!", "기다려 원반아!"]), 1.2)

    def bring_back(self, item, l, r):
        """Caught: back to where it was thrown, set it down, ask for another."""
        cx = self.x + self.W / 2
        home = max(l + self.W / 2, min(r - self.W / 2, item.home or cx))
        if abs(home - cx) > 10:
            self.dir = 1 if home > cx else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * 4.0))
            if self.tick % 5 == 0:
                self.step += 1
            return
        item.held_by = None
        item.vx, item.vy = 0.0, 0.0
        self.goal = None
        self.set_local("happy", 2.5, random.choice(["또 던져 줘요~", "한 번 더! 한 번 더!", "원반 놀이 최고!"]))
        thrown = item.last_throw
        self.root.after(40000, lambda: item.destroy() if item.alive and item.held_by is None and item.last_throw == thrown else None)

    def pop_balloon(self, item):
        if not item.alive:
            return
        item.destroy()
        if self.goal is item:
            self.goal = None
        self.set_local("oops", 2.5, self.line("pop", ["펑! 깜짝이야…"]))
        self.hop(-6)
        self.root.after(2800, lambda: self.say("그래도 재밌었다! 둥실둥실~", 2))

    def check_rewards(self):
        """New snacks, toys and themes open with the level: one line says what came."""
        if self.friend_of is not None or self.dnd() or self.hidden_by or not self.free() or idle_seconds() > 120:
            return
        seen = load_settings().get("rewards_opened")
        items = [k for k, v in REWARD_ITEMS.items() if self.level >= v[1]]
        themes = [k for k, v in THEMES.items() if self.level >= v[1] and k != "cocoa"]
        opened = [f"item:{k}" for k in items] + [f"theme:{k}" for k in themes]
        if seen is None:
            seen = []
        new = [x for x in opened if x not in seen]
        if not new:
            return
        save_settings(rewards_opened=seen + new)
        new_items = [x[5:] for x in new if x.startswith("item:")]
        new_themes = [THEMES[x[6:]][0] for x in new if x.startswith("theme:")]
        if len(new_items) == 1 and not new_themes:
            name, _, what, does = REWARD_ITEMS[new_items[0]]
            line = f"✨ 새 {'간식' if what == 'snack' else '장난감'} '{name}'이 생겼어요! {does}"
        else:
            parts = []
            if new_items:
                parts.append("새 간식·장난감 " + ", ".join(REWARD_ITEMS[k][0] for k in new_items))
            if new_themes:
                parts.append("새 테마 " + ", ".join(new_themes) + " (뭉치 설정 → 일반 → 테마)")
            line = "✨ 레벨 보상이 열렸어요!\n" + "\n".join(parts)
        self.set_local("party", 3)
        self.hop(-8)
        self.say(line, 5, True)

    def set_theme(self, key):
        name, need, _ = THEMES.get(key, THEMES["cocoa"])
        if self.level < need:
            self.say(f"'{name}' 테마는 레벨 {need}이 되면 열려요! (지금 레벨 {self.level})", 3, True)
            self.theme_var.set(load_settings().get("theme", "cocoa"))
            return
        save_settings(theme=key)
        self.theme_var.set(key)
        set_ui_theme(key)
        for p in self.group():
            p.bubble_label.config(bg=T("#2B2522"), fg=T("#F4EDE8"))
        if self.ask_box is not None:
            try:
                self.ask_box.destroy()
            except tk.TclError:
                pass
            self.ask_box = None
        self.root.after(80, lambda: self.open_settings("일반"))
        self.root.after(300, lambda: self.say(f"'{name}' 테마 어때요? 반짝반짝~", 3, True))

    def poke_ball(self, ball):
        ball.vx, ball.vy = random.uniform(-9, 9), -random.uniform(12, 18)
        self.last_touch = time.time()
        if self.goal is ball:
            self.say(random.choice(["내 공!", "기다려~!", "어디 가!"]), 1)

    def seek_goal(self, now, l, r, b):
        item = self.goal
        if not item.alive and item.kind not in TOYS and getattr(item, "eaten_by", None) not in (None, self):
            self.goal = None
            winner = item.eaten_by
            if winner.state == "eat" and self.sulk is None and random.random() < 0.6:
                self.play = {"kind": "share", "partner": winner, "phase": "go", "until": now + 6}
                self.say(random.choice(["한 입만~", "나도 줘!"]), 1.2)
            else:
                self.set_local("cry", 2.5, random.choice(["내 거였는데…", "한 입만 주지…", "치사해!"]))
            return
        if item.alive and item.kind == "frisbee" and item.held_by is self:
            return self.bring_back(item, l, r)
        if not item.alive or now > self.goal_until:
            if item.kind == "balloon" and not item.alive:
                self.set_local("cry", 2.5, random.choice(["앗… 풍선이 날아갔다", "내 풍선…!"]))
                self.goal = None
                return
            if item.kind in TOYS:
                if item.held_by is self:
                    item.held_by = None
                self.set_local("happy", 2.5, random.choice(["재밌었다!", "공놀이 최고!", "헥헥… 또 하자"]))
                self.root.after(1500, item.destroy)
            else:
                self.set_local("meh", 2.5, "안 먹을래…")
                item.destroy()
            self.goal = None
            return
        cx, ix = self.x + self.W / 2, item.x + item.size / 2
        d = ix - cx
        if item.kind in BALLS and self.give_way(item, cx, ix, l, r):
            return
        reach = self.W * 0.3 + item.size / 2
        if abs(d) > reach:
            self.dir = 1 if d > 0 else -1
            speed = {"frisbee": 6.5, "balloon": 4.5}.get(item.kind, 5.0 if item.kind in BALLS else 3.6 * self.trait("greedy", 1))
            o = self.in_the_way(self.dir * speed) if item.kind not in ("frisbee", "balloon") else None
            if o is not None and (o.goal is item or o.state == "eat") and abs(ix - (o.x + o.W / 2)) < abs(d):  # a friend got there first: wait beside it
                if getattr(self, "waiting", None) is None or self.waiting[0] is not item:
                    self.waiting = (item, now)
                if now - self.waiting[1] < 3:  # not forever: after a while squeeze in anyway
                    return
            self.x = max(l, min(r - self.W, self.x + self.dir * speed))
            if self.tick % 5 == 0:
                self.step += 1
            return
        if self.platform is not None:  # it is down there: jump
            self.platform, self.state, self.vy, self.vx = None, "fall", -6, self.dir * 2
            self.say("뛰어내린다~!", 1)
            return
        if item.kind == "frisbee":
            if item.held_by is None and item.y > b - item.size - 150 and now - self.last_kick > 0.5:
                self.last_kick = now
                in_air = not item.resting
                item.held_by, item.flying, item.vx, item.vy = self, False, 0.0, 0.0
                self.hop(-13 if in_air else -4)
                self.set_local("star", 1.5)
                self.say(self.line("catch", ["나이스 캐치!"]) if in_air else random.choice(["잡았다!", "찾았다~"]), 1.5)
                self.goal_until = now + 30
            return
        if item.kind == "balloon":
            if item.held_by is None and item.y > b - item.size - 170:
                item.held_by = self
                self.set_local("happy", 7)
                self.say(self.line("balloon", ["둥실~ 날아간다!"]), 1.5)
                self.hop(-14)
                for k in range(1, 5):
                    self.root.after(k * 1300, lambda: self.hop(-16) if item.alive and item.held_by is self else None)
                self.root.after(6800, lambda: self.pop_balloon(item))
            return
        if item.kind in BALLS:
            if item.y > b - item.size * 3 and now - self.last_kick > 0.6:
                self.last_kick = now
                self.kicks += 1
                pal = next((o for o in self.others() if o.goal is item), None)
                if pal is not None:  # pass it to the friend, a gentler kick
                    to = (pal.x + pal.W / 2) - (item.x + item.size / 2)
                    item.vx = (1 if to > 0 else -1) * min(14, max(6, abs(to) / 22))
                    item.vy = -random.uniform(8, 12)
                    words = ["패스~!", "받아!", "너한테 간다~"]
                else:
                    item.vx = self.dir * random.uniform(9, 16)
                    item.vy = -random.uniform(10, 18)
                    words = ((LINES.get(self.skin_name[:-4] if self.skin_name else "", {}).get("kick") or ["뻥!", "슛~!", "받아라!", "얍!"])
                             if item.kind == "ball" else ["통~!", "헤딩!", "높이높이~"])
                self.set_local("star", 1)
                self.say(random.choice(words), 0.8)
                if self.kicks >= 8:
                    self.goal_until = now
        elif item.resting:
            item.eaten_by = self
            item.destroy()
            self.goal = None
            self.state, self.state_until = "eat", now + 2.6
            if item.kind == "taiyaki":  # warm: blown on, eaten slowly, then a little nap
                self.state_until = now + 5
                self.say("호호… 뜨끈뜨끈해~", 2.5)
                self.bond(3)
                self.root.after(5600, lambda: self.set_local("sleepy", 4, "배부르다… 꾸벅"))
            elif item.kind == "honey" and self.bear_can("honey"):  # the bear's honey pot: paw in, lick lick
                self.act_t0 = now
                self.state_until = now + 3.4
                self.set_local("honey", 3.7)  # a touch past the meal, so the chewing face never shows
                self.say(random.choice(["꿀이다! 꿀단지 냠냠~", "꿀! 내가 제일 좋아하는 거!"]), 1.6)
                self.root.after(1500, lambda: getattr(self, "alive", True) and self.state == "eat"
                                and self.say(random.choice(["츄릅~ 달다 달아", "쪽쪽… 꿀맛이야!"]), 1.6))
            elif item.kind == "strawcake":  # sweet: a dance, and the friends come for a bite
                self.say("딸기 케이크다~! 냠!", 2)
                self.earn("snack")
                self.root.after(3000, lambda: (self.say("케이크 최고! 신난다~", 2), self.antic("dance")))
                for i, o in enumerate(o for o in self.others() if not o.is_food()):
                    self.root.after(900 + i * 700, lambda o=o: (o.set_local("star", 2), o.hop(-7),
                                                                o.say(random.choice(["나도 한 입!", "같이 먹자~"]), 1.6, force=True)))
            else:
                self.say(self.line("eat", ["냠냠냠…", "우물우물…", "앙!"]), 2)
            self.bond(3)
            self.earn("snack")
            for i, p in enumerate(o for o in self.others() if o.is_food() and getattr(o, "alive", True)):
                self.root.after(500 + i * 700, lambda p=p: (p.set_local("oops", 2), p.hop(-6),
                                                            p.say(random.choice(FOOD_SHOCK), 2, force=True)))
                self.root.after(2800 + i * 700, lambda p=p: (p.set_local("cry", 4), p.say(random.choice(FOOD_CRY), 2.5, force=True)))

    def give_way(self, item, cx, ix, l, r):
        """Two pets after one ball: the one nearer the ball plays it, the other keeps a body
        apart on its own side and waits for the pass. True while it is waiting."""
        pal = next((o for o in self.others() if o.goal is item and o.state == "walk"), None)
        if pal is None:
            return False
        pc = pal.x + pal.W / 2
        if abs(ix - pc) > abs(ix - cx) or (abs(ix - pc) == abs(ix - cx) and self.friend_of is None):
            return False  # nearer the ball (or a tie, the main pet): it is our turn
        gap = (self.W + pal.W) / 2 * 1.15
        side = 1 if cx > pc else -1 if cx < pc else (1 if ix < pc else -1)
        want = pc + side * gap
        want = max(l + self.W / 2, min(r - self.W / 2, want))
        if abs(want - cx) > 6:
            self.dir = 1 if want > cx else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * 4.2))
            if self.tick % 5 == 0:
                self.step += 1
        else:
            self.dir = 1 if ix > cx else -1  # watch the ball
        return True

    def antic(self, kind=None):
        """Something to do when it stops for a moment."""
        if self.state not in ("walk", "rest"):
            return
        if kind is None and time.time() < (self.friend_of or self).talk_until:
            return  # everyone is listening to the conversation
        if kind is None:
            main = self.friend_of or self
            name = self.skin_name[:-4] if self.skin_name else ""
            weather = main.weather[0] if main.weather else None
            roll = random.random()
            if (heart_level(self.hearts()) >= 3 or self.trait("cuddly")) and roll < 0.15:
                kind = "nuzzle"
            elif weather and roll < 0.3:
                kind = "weather"
            elif self.outfit and roll < 0.42:
                kind = "outfit"
            elif name in QUIRKS and roll < 0.6:
                kind = QUIRKS[name]
            elif self.pal() and roll < 0.68:
                kind = "pal"
            elif main.memo.get("likes") and roll < 0.72:
                kind = "memo"
            elif self.trait("says") and roll < 0.8:
                kind = "persona"
            else:
                kind = random.choice(["sneeze", "dance", "confused", "yawn", "look"])
        if self.quirk(kind):
            return
        self.pause = max(self.pause, 80)
        if kind == "sneeze":
            self.set_local("sneeze", 1.3, "에… 에에…")
            self.root.after(1300, self.sneeze)
        elif kind == "dance":
            self.pause = 120
            self.set_local("star", 3.6, random.choice(["♪ 룰루~", "둠칫둠칫", "신난다~!"]))
        elif kind == "confused":
            self.set_local("confused", 2.5, random.choice(["어라? 여기 어디지?", "뭐 하려고 했더라…", "음…?"]))
        elif kind == "yawn":
            self.set_local("meh", 2.5, random.choice(["하암~", "심심해…", "뭐 재밌는 거 없나"]))

    def wear(self, key):
        if key:
            self.mission("outfit")
            self.play_done("outfit")
        self.outfit = key
        if self.skin_name:
            worn = load_settings().get("outfits", {})
            worn[self.skin_name[:-4]] = key
            save_settings(outfits={k: v for k, v in worn.items() if v})
        self.last_drawn = None

    def set_flavour(self, flav):
        """Every friend with this skin changes to the flavour together (they are the same picture)."""
        root = self.skin_name[:-4] if self.skin_name else ""
        if flav not in FLAVOURS.get(root, ()):
            return
        kept = load_settings().get("flavours", {})
        kept[root] = flav
        save_settings(flavours=kept)
        main = self.friend_of or self
        for p in main.group():
            if p.skin_name == self.skin_name:
                feet = p.y + p.FOOT
                p.set_skin(p.skin_name, quiet=True)
                p.y = feet - p.FOOT
                p.last_drawn = None

    def take_off(self):
        """Clothes off, or back to the first flavour for food."""
        if self.is_food():
            first = FLAVOURS[self.skin_name[:-4]][0]
            if flavour_of(self.skin_name[:-4]) != first:
                self.set_flavour(first)
                self.set_local("happy", 2.5, "원래 맛으로~!")
            else:
                self.say("지금이 원래 맛이에요~", 2, force=True)
        elif self.outfit:
            self.wear(None)
            self.set_local("happy", 2.5, "원래대로~ 가벼워!")
        else:
            self.say("지금 아무것도 안 입었어요~", 2, force=True)

    def closet_choices(self):
        """What the wardrobe can give this one: clothes, or for food a flavour other than now."""
        if self.is_food():
            root = self.skin_name[:-4]
            now = flavour_of(root)
            return [f for f in FLAVOURS[root] if f != now] or FLAVOURS[root]
        return [k for k in self.outfits_for() if k != "냄비"]

    def outfits_for(self):
        """The clothes this one can have now: the first four, and what level, hearts, the day or the weather opened."""
        main = self.friend_of or self
        out = []
        for k in OUTFITS:
            rule = OUTFIT_RULES.get(k)
            if (rule is None or rule[0] == "level" and main.level >= rule[1]
                    or rule[0] == "hearts" and heart_level(self.hearts()) >= rule[1]
                    or rule[0] == "season" and (getattr(main, "event", None) or {}).get("id") == rule[1]
                    or rule[0] == "weather" and main.weather and main.weather[0] == rule[1]):
                out.append(k)
        return out

    @staticmethod
    def locked_note(key):
        kind, value = OUTFIT_RULES.get(key, ("", None))
        return {"level": f"그 옷은 레벨 {value}이 되면 옷장에 들어와요!", "hearts": "그 옷은 하트 4개인 친구만 입을 수 있어요 ♥",
                "season": "그 옷은 특별한 날에만 옷장에 들어와요~",
                "weather": "그 옷은 비 오는 날에만 꺼낼 수 있어요" if value == "rain" else "그 옷은 더운 날에만 꺼낼 수 있어요",
                "prank": "그건… 옷이 아닌데요? 😅"}.get(kind, "그 옷은 아직 없어요")

    def summon_closet(self, want=None, surprise=False, only=None, line=None, everyone=False):
        """The wardrobe drops in; everyone goes in one by one and comes out in something new."""
        reuse = None
        if self.closet is not None and self.closet.alive:
            if not (want or everyone or only):
                self.say("옷장 벌써 나와 있어요~", 2)
                return
            if getattr(self.closet, "leaving", False):  # it is just going: ask again once it has gone
                self.root.after(2500, lambda: self.summon_closet(want, surprise, only, line, everyone))
                return
            reuse = self.closet  # a wish while the wardrobe is out: use the one that is here
        if self.hidden_by:
            return
        target = only[0] if only else self
        if everyone and want and not any(want in p.outfits_for() for p in self.group() if not p.is_food()):
            self.set_local("meh", 3, self.locked_note(want))
            return
        if everyone:
            pass
        elif want and target.is_food() and want not in FLAVOURS[target.skin_name[:-4]]:
            target.say("음식 친구는 옷 대신 맛이 바뀌어요! 옷장에 들어가 볼게요~", 3, force=True)
            want = None
        elif want and not target.is_food() and want not in target.outfits_for():
            target.set_local("meh", 3, self.locked_note(want))
            return
        l, t, r, b = self.where()
        side = random.choice([-1, 1])
        x = target.x + target.W / 2 + side * random.uniform(150, 260)
        if not l + 80 < x < r - 80:
            x = target.x + target.W / 2 - side * random.uniform(150, 260)
        w = len(CLOSET_ART["closed"][0]) * Closet.Z
        if reuse is not None:
            c = reuse
        else:
            self.closet = c = Closet(self.root, max(l, min(r - w, x - w / 2)), t - 40)
            c.surprise = surprise
        now = time.time()
        self.next_prank = max(self.next_prank, now + 120)
        line_up = [p for p in (only or self.group()) if p.skin and p.state != "held" and not (reuse and p.dress)]
        uniform = None
        dressers = [p for p in line_up if not p.is_food()]
        if surprise and len(dressers) >= 3 and random.random() < 0.2:  # now and then: everyone the same
            common = set(dressers[0].outfits_for())
            for p in dressers[1:]:
                common &= set(p.outfits_for())
            common.discard("냄비")
            uniform = random.choice(sorted(common)) if common else None
        until = now + 30 + 12 * len(line_up)
        for p in line_up:
            if p.is_food():
                key = want if want and p is target and not everyone else random.choice(p.closet_choices())
                p.dress = {"closet": c, "outfit": key, "until": until, "prank": False, "flavour": True}
                p.skit_until = until
                p.play, p.goal = None, None
                continue
            avail = [k for k in p.outfits_for() if k != "냄비"]
            special = [k for k in avail if OUTFIT_RULES.get(k, ("",))[0] in ("season", "weather")]
            if want and everyone:
                key = want if want in p.outfits_for() else random.choice(avail)
            elif want and p is target:
                key = want
            elif uniform:
                key = uniform
            elif special and random.random() < 0.6:
                key = random.choice(special)
            else:
                key = random.choice([k for k in avail if k != p.outfit] or avail)
            if (p.skin_name == "곰돌이.png" and not (want and p is target) and not everyone and not uniform
                    and p.outfit != "디바" and random.random() < (0.6 if time.strftime("%m-%d") == "03-09" else 0.04)):
                key = "디바"
            prank = p.skin_name == "데빌.png" and key != want and not uniform and random.random() < 0.25
            p.dress = {"closet": c, "outfit": "냄비" if prank else key, "until": until, "prank": prank}
            p.skit_until = until
            p.play, p.goal = None, None
        close = [p for p in line_up if heart_level(p.hearts()) >= 3 and not p.dress["prank"] and not p.is_food()]
        if not uniform and not only and not everyone and not want and len(close) >= 2 and random.random() < 0.5:  # best friends: matching clothes
            a, b2 = random.sample(close, 2)
            b2.dress["outfit"] = a.dress["outfit"]
            a.dress["pair"], b2.dress["pair"] = b2, a
        words = [line] if line else [f"다 같이 {want} 입자~!", "모두 똑같이 입어 보자!"] if everyone else (["어? 옷장이 나타났다!", "어디서 옷장이 떨어졌지?", "앗, 옷장이다! 들어가 볼까?"]
                                     if surprise else ["옷장이다~!", "옷 갈아입을 시간!", "뭐 입지?"]
                                     if not target.is_food() else ["옷장이다~! 무슨 맛이 될까?", "맛 바꾸러 가자~!"])
        target.set_local("star", 3, random.choice(words))
        for i, p in enumerate(o for o in line_up if o is not target):
            self.root.after(900 + 500 * i, lambda p=p: (p.set_local("star", 2), p.hop(-6),
                                                        p.say(random.choice(["나도 나도!", "두근두근", "내 차례도 있지?",
                                                                             "와아~ 옷 갈아입자!"]), 1.6, force=True)))
        if not line_up and reuse is None:
            self.say("스킨을 입어야 옷을 입을 수 있어요~", 3)
            self.root.after(3000, c.destroy)

    def tend_closet(self, now):
        c = self.closet
        if not c.alive:
            self.closet = None
            return
        if c.step(*area_at(c.x + c.w / 2, c.y + c.h / 2)):
            self.say("쿵!", 1, force=True)
            for p in self.group():
                if p.state in ("walk", "rest") and abs(p.x + p.W / 2 - c.x - c.w / 2) < 320:
                    p.hop(-5)
            if getattr(c, "surprise", False) and random.random() < 0.3:
                self.root.after(700, lambda: self.peekaboo(c))
        if c.landed and c.user is None and not any(p.dress for p in self.group()) and not getattr(c, "leaving", False):
            c.leaving = True
            self.root.after(1500, c.destroy)
            self.root.after(2200, self.check_uniform)

    def peekaboo(self, c):
        """Someone was hiding in the wardrobe all along."""
        if not c.alive or c.user is not None or len(self.friends) >= MAX_FRIENDS or self.hidden_by:
            return
        here = {self.skin_name} | {f.skin_name for f in self.friends}
        names = [n for n in skin_files() if n not in here]
        if not names:
            return
        self.sorry_arrival = True
        try:
            self.call_friend(random.choice(names))
        finally:
            self.sorry_arrival = False
        self.meet_at = None
        f = self.friends[-1]
        f.x, f.y = c.x + c.w / 2 - f.W / 2, c.y + c.h - f.H
        f.state, f.platform, f.vy, f.vx = "fall", None, -9, random.choice([-1, 1]) * 3
        c.show("open")
        self.root.after(700, lambda: c.user is None and c.show("closed"))
        f.set_local("mischief", 2.5, "까꿍!")
        for i, o in enumerate(o for o in self.group() if o is not f):
            self.root.after(500 + 300 * i, lambda o=o: (o.set_local("oops", 1.8), o.hop(-7), o.say(
                random.choice(["깜짝이야!", "으악!", "언제 들어가 있었어?!"]), 1.6, force=True)))
        self.root.after(2600, lambda: f.say(random.choice(["히히, 나도 옷 갈아입을래!", "숨어 있었지롱~"]), 2, force=True))
        f.dress = {"closet": c, "outfit": random.choice(f.closet_choices()), "until": time.time() + 60, "prank": False,
                   "flavour": f.is_food()}
        f.skit_until = time.time() + 60

    def check_uniform(self):
        crew = [p for p in self.group() if p.skin and not p.is_food()]
        keys = {p.outfit for p in crew}
        if len(crew) < 3 or len(keys) != 1:
            return
        egg = next((u for u in UNIFORMS if u["outfit"] in keys), None)
        if egg is None:
            return
        found = load_settings().get("meetups_found", [])
        first = egg["id"] not in found
        if first:
            save_settings(meetups_found=found + [egg["id"]])
        for i, p in enumerate(crew):
            self.root.after(i * 1300, lambda p=p, i=i: (p.set_local("party", 3), p.hop(-8),
                                                         p.say(egg["lines"][i % len(egg["lines"])], 2.2, force=True)))
        self.root.after(len(crew) * 1300 + 400, lambda: self.say(
            f"✨ {egg['name']} 결성!" + (" (모임 도감에 적었어요)" if first else ""), 3, force=True))
        for p in crew:
            p.bond(1)

    def check_unlocks(self):
        """A new outfit opened with the level: the wardrobe brings it."""
        opened = [k for k, rule in OUTFIT_RULES.items() if rule[0] == "level" and self.level >= rule[1]]
        seen = load_settings().get("outfits_opened", [])
        new = [k for k in opened if k not in seen]
        if (not new or self.is_food() or self.dnd() or self.hidden_by or self.closet is not None or not self.free()
                or self.state != "walk" or idle_seconds() > 120):
            return
        save_settings(outfits_opened=seen + new)
        line = (f"✨ 새 옷이 들어왔어요! '{new[-1]}'" if len(new) == 1 else
                f"✨ 새 옷 {len(new)}벌이 들어왔어요! " + ", ".join(f"'{k}'" for k in new))
        self.summon_closet(want=new[-1], only=[self], line=line)

    def check_surprise(self, now):
        """Now and then, by itself: a ball rolls in, something smells good, a wardrobe drops."""
        if now < self.next_surprise:
            return
        self.next_surprise = now + 60
        if not load_settings().get("surprises", True) or now - self.last_surprise < 600 or random.random() > 0.06:
            return  # about once in 20 minutes while someone is around
        hour = time.localtime(now).tm_hour
        if (hour >= 23 or hour < 7 or self.dnd() or self.hidden_by or self.focus_until or idle_seconds() > 120
                or self.items or self.closet is not None or self.partying()
                or not all(p.free() for p in self.group()) or self.state != "walk"):
            return
        self.last_surprise = now
        kinds = ["ball"] * 4 + ["snack"] * 3 + (["closet"] * 3 if self.skin else [])
        self.surprise(random.choice(kinds))

    def surprise(self, kind):
        others = self.others()
        if kind == "closet":
            self.summon_closet(surprise=True)
            return
        if kind == "ball":
            self.drop_item("ball", 45, self.poke_ball)
            self.kicks = 0
            self.set_local("star", 2.5, random.choice(["어? 공이 굴러왔다!", "누구 공이지? 같이 놀자!", "공이다~!!"]))
            cheers = ["나도 할래!", "패스해 줘~!", "공놀이다~!"]
        else:
            self.drop_item(random.choice(["honey", "cookie", "apple"]), 30)
            if not self.is_food():
                self.set_local("star", 2.5, random.choice(["킁킁… 어디서 맛있는 냄새가?", "하늘에서 간식이 떨어졌다!", "앗! 간식이다!"]))
            cheers = ["나도 먹을래!", "같이 먹자~", "우와 맛있겠다!"]
        keen = sorted((o for o in others if not o.is_food() or kind == "ball"), key=lambda o: not o.trait("eager"))
        for i, p in enumerate(keen):
            if p.trait("eager"):
                self.root.after(400, lambda p=p: (p.set_local("party", 2.5), p.hop(-9),
                                                  p.say("와아아 신난다~!!", 1.6, force=True)))
                continue
            self.root.after(700 + 600 * i, lambda p=p: (p.set_local("star", 2), p.hop(-6),
                                                        p.say(random.choice(cheers), 1.6, force=True)))

    def run_dress(self, now, l, r):
        d = self.dress
        c = d["closet"]
        self.dress_walking = False
        if not c.alive or now > d["until"]:
            self.dress = None
            return
        if not c.landed:
            return
        gap = (c.x + c.w / 2) - (self.x + self.W / 2)
        if c.user is not None and c.user is not self and abs(gap) < c.w / 2 + self.W / 2 + 8:
            self.dir = 1 if gap > 0 else -1  # someone is changing: wait by the door
            return
        if c.user is self:
            return
        if abs(gap) > 4:
            if self.platform is not None:  # the wardrobe is down there
                self.platform, self.state, self.vy, self.vx = None, "fall", -6, (1 if gap > 0 else -1) * 2
                return
            self.dir = 1 if gap > 0 else -1
            self.x = max(l, min(r - self.W, self.x + self.dir * min(3.2, abs(gap))))
            self.dress_walking = True
            if self.tick % 5 == 0:
                self.step += 1
            return
        if c.user is None:
            c.user = self
            self.go_in(c)

    def go_in(self, c):
        c.show("open")
        d = self.dress or {}
        mate = d.get("pair")
        mates = [mate] if (mate is not None and getattr(mate, "alive", True) and mate.dress
                           and mate.dress.get("closet") is c and mate.state == "walk"
                           and abs(mate.x + mate.W / 2 - c.x - c.w / 2) < c.w / 2 + mate.W + 40) else []
        self.say("같이 들어가자!" if mates else random.choice(["맛 바꾸고 올게!", "무슨 맛이 될까?", "기대해!"] if d.get("flavour")
                                                              else ["갈아입고 올게!", "잠깐만~", "기대해!"]), 1.2, force=True)

        def inside():
            if not getattr(self, "alive", True) or not c.alive or self.dress is None or self.state != "walk":
                c.user = None
                c.show("closed")
                return
            for p in [self] + mates:
                if p is self or (getattr(p, "alive", True) and p.dress and p.state == "walk"):
                    p.state = "dress"
                    p.x = c.x + c.w / 2 - p.W / 2
                    user32.ShowWindow(p.frame_hwnd(), 0)
            mates[:] = [m for m in mates if m.state == "dress"]
            c.show("closed")
            c.shaking = True
            self.say(random.choice(["조물조물…", "토핑 고르는 중…", "냠… 아니 이건 내 거야"] if d.get("flavour")
                                   else ["부스럭부스럭…", "영차영차…", "이거 어때? 아니 이거!"]) if not mates
                     else random.choice(["우리 뭐 입을까?", "이거 같이 입자!", "(소곤소곤)"]), 2, force=True)
            self.root.after(2200, come_out)

        def step_out(p, key, dx):
            if p.is_food():
                p.set_flavour(key)
            else:
                p.wear(key)
            p.state, p.win_at = "walk", None
            if c.alive:
                p.x = c.x + c.w / 2 - p.W / 2 + dx
            if not p.hidden_by:
                user32.ShowWindow(p.frame_hwnd(), 4)  # SW_SHOWNOACTIVATE
                p.root.attributes("-topmost", True)
            p.dir = -1 if dx < 0 else 1 if dx > 0 else random.choice([-1, 1])
            p.pause = 0
            p.hop(-8)
            p.bond(1)

        def come_out():
            c.shaking = False
            if not getattr(self, "alive", True):
                c.user = None
                return
            key = d.get("outfit", self.outfit)
            self.dress = None
            if c.alive:
                c.show("open")
            together = [m for m in mates if getattr(m, "alive", True)]
            step_out(self, key, -self.W * 0.55 if together else 0)
            for m in together:
                mkey = m.dress["outfit"] if m.dress else key
                m.dress = None
                step_out(m, mkey, m.W * 0.55)
            self.set_local("star", 2.5, "짠!")
            later = self.root.after
            pair = d.get("pair")
            if d.get("prank"):  # the devil comes out in a cooking pot
                later(1000, lambda: self.set_local("mischief", 2.5, random.choice(OUTFIT_SAY["냄비"])))
                for i, o in enumerate(o for o in self.group() if o is not self and o.state in ("walk", "rest") and o.dress is None):
                    later(2000 + 500 * i, lambda o=o: (o.set_local("happy", 2.5), o.hop(-5), o.say(
                        random.choice(["푸하하 그게 뭐야~", "냄비다 냄비!", "배 아파 ㅋㅋㅋ"]), 1.8, force=True)))
            elif together or (pair is not None and getattr(pair, "alive", True) and pair.dress is None and pair.outfit == key):
                buddy = together[0] if together else pair
                later(1000, lambda: (self.set_local("love", 3, random.choice(["우리 커플룩이야~!", "똑같지? 헤헤"])), buddy.hop(-6)))
                later(2300, lambda: buddy.set_local("love", 3, random.choice(["커플룩 최고!", "우리 쌍둥이 같아 ♥"])))
            elif self.is_food():
                later(1100, lambda: self.say(random.choice(FLAVOUR_SAY.get(key, ["어때요? 맛있어 보여요?"])), 2.2, force=True))
                watcher = next((o for o in self.group() if o is not self and o.state in ("walk", "rest") and o.dress is None), None)
                if watcher is not None:
                    later(2300, lambda: (watcher.set_local("love", 2), watcher.say(
                        random.choice(["우와 맛있겠다!", "한 입만~!", "냄새 좋다~"] if not watcher.is_food()
                                      else ["나도 맛 바꿀래!", "그 맛 부럽다~"]), 1.8, force=True)))
            else:
                later(1100, lambda: self.say(random.choice(["어때? 내가 제일 멋지지?", "이 옷은 나를 위해 태어났어!"]
                                                           if self.trait("boast") else OUTFIT_SAY.get(key, ["어때요?"])),
                                             2.2, force=True))
                watcher = next((o for o in self.group() if o is not self and o.state in ("walk", "rest") and o.dress is None), None)
                if watcher is not None:
                    later(2300, lambda: (watcher.set_local("love", 2), watcher.say(
                        random.choice(["잘 어울려~!", "우와 멋지다!", "나도 그거 입을래!"]), 1.8, force=True)))

            def release():
                c.user = None
                c.show("closed")
            later(900, release)
        self.root.after(450, inside)

    def outfit_act(self):
        """What the clothes make it do."""
        k = self.outfit
        main = self.friend_of or self
        w = main.weather[0] if main.weather else None
        near = [o for o in self.others() if o.free() and abs(o.x - self.x) < 260]
        later = self.root.after
        if k == "왕실":
            self.set_local("mischief", 2.5, random.choice(["에헴~", "짐의 나라는 평화롭구나", "다들 인사하거라~"]))
            if near:
                o = random.choice(near)
                later(1200, lambda: (o.hop(-4), o.say(random.choice(["네, 전하!", "(꾸벅)", "만세~!"]), 1.6, force=True)))
        elif k == "겨울":
            if w == "hot":
                self.pause = max(self.pause, 90)
                self.set_local("meh", 3, random.choice(["덥다… 벗고 싶어", "털모자 너무 더워…"]))
            else:
                self.set_local("happy", 3, random.choice(["포근포근~", "따뜻해서 좋아~", "목도리 폭신폭신"]))
        elif k == "똑똑이":
            if getattr(main, "file_mood", "") in ("working", "thinking"):
                self.set_local("thinking", 3, random.choice(["흠흠, 분석 중…", "(안경 고쳐 쓰기)", "클로드랑 같이 생각 중이에요"]))
            else:
                self.set_local("thinking", 3, random.choice(["에헴, 책 읽고 싶다", "1 더하기 1은… 귀여움!", "(안경 반짝)"]))
        elif k == "러블리":
            self.set_local("love", 2.5, random.choice(["꺄~ 예쁘지?", "오늘 나 좀 귀엽지?", "리본 빙글빙글~"]))
        elif k == "별빛":
            self.set_local("star", 2.5, random.choice(["반짝반짝~ ✨", "별님 나라에서 왔어요", "빛이 나는 중"]))
        elif k == "셰프":
            food = [o for o in near if o.is_food()]
            if food:
                o = random.choice(food)
                self.dir = 1 if o.x > self.x else -1
                self.set_local("mischief", 2.5, "오늘의 재료는…?")
                later(1300, lambda: (o.set_local("oops", 2.5), o.hop(-8), o.say(
                    random.choice(["나… 나 요리하지 마!!", "난 친구야 친구!", "히익!"]), 2, force=True)))
            else:
                self.set_local("happy", 2.5, random.choice(["오늘의 메뉴는~?", "맛있는 거 만들어 줄게!", "간 좀 볼까~"]))
        elif k == "베프":
            self.set_local("love", 3, random.choice(["베프 최고!", "우리 평생 친구야 ♥", "꽃왕관 예쁘지?"]))
        elif k == "산타":
            self.set_local("happy", 2.5, random.choice(["착한 어린이 명단 확인 중…", "호호호~", "선물 뭐 받고 싶어요?"]))
        elif k == "마녀":
            self.set_local("mischief", 2.5, random.choice(["수리수리 마수리~", "얍! …아무 일도 안 일어났다", "마법 연습 중"]))
        elif k == "우비":
            self.hop(-6)
            self.set_local("happy", 2, random.choice(["첨벙첨벙!", "비 와도 끄떡없지롱"]))
        elif k == "밀짚모자":
            self.set_local("happy", 2.5, random.choice(["여름이다~!", "수박 먹고 싶다", "모자 그늘 시원해~"]))
        elif k == "디바":
            self.pause = max(self.pause, 110)
            self.set_local("star", 3.6, random.choice(["♪ 라라라~ ♪", "♬ 랄랄라~ 랄라~", "♪ 오늘도 노래해요~", "♬ 하나 둘 셋 넷!"]))
            for i, o in enumerate(near[:3]):
                later(1300 + 600 * i, lambda o=o: (o.set_local("party", 2.4), o.hop(-6), o.say(
                    random.choice(["앵콜! 앵콜!", "꺄아~!", "응원봉 흔들흔들~", "최고야~!"]), 1.6, force=True)))
        elif k == "냄비":
            self.set_local("mischief", 2, random.choice(["덜그럭덜그럭", "냄비 모자 최고 아냐?"]))
            if near:
                o = random.choice(near)
                later(1100, lambda: (o.set_local("happy", 2), o.say(random.choice(["푸하하", "아직도 그거 쓰고 있어?"]), 1.6, force=True)))

    def quirk(self, kind):
        """A skin's own habit, the weather, a close friend's nuzzle. True if it was one."""
        now = time.time()
        z = SKIN_ZOOM
        if kind == "slide" and self.skin_name == "펭귄.png" and random.random() < 0.5:
            self.penguin_fish()
            return True
        if kind in ("slide", "roll"):
            self.pause = 0
            self.slide_until = now + 1.3
            move = "slide" if kind == "slide" else "roll"
            own = bool(self.skin) and move in self.skin.get("acts", ())  # on its tummy; rolling over and over
            if own:
                self.act_t0 = now
            self.set_local(move if own else "star" if kind == "slide" else "happy", 1.4 if own else 1.6,
                           random.choice(["슈우웅~", "배로 미끄럼!"] if kind == "slide" else ["데굴데굴~", "굴러간다~"]))
        elif kind == "poke" and self.devil_move([o for o in self.others() if o.state in ("walk", "rest")
                                                 and 30 < abs(o.x - self.x) < 260]):
            pass
        elif kind == "poke":
            near = [o for o in self.others() if o.state in ("walk", "rest") and abs(o.x - self.x) < 260]
            jab = bool(self.skin) and "poke" in self.skin.get("acts", ())
            if jab:  # up goes the pitchfork, back, and a jab about 0.3s in
                self.act_t0 = now
                self.pause = max(self.pause, 50)
            if near:
                o = min(near, key=lambda o: abs(o.x - self.x))
                self.dir = 1 if o.x > self.x else -1
                self.set_local("poke" if jab else "mischief", 1.1 if jab else 2, "콕!")
                if jab:
                    self.root.after(1100, lambda: self.set_local("mischief", 1.2))
                self.root.after(450 if jab else 500, lambda: (o.set_local("oops", 1.8), o.hop(-6),
                                                              o.say(random.choice(["앗 따가!", "야아~!", "찌르지 마!"]), 1.6, force=True)))
                self.root.after(1500, lambda: self.say("히히히", 1.2, force=True))
            else:
                self.set_local("poke" if jab else "mischief", 1.1 if jab else 2.5,
                               random.choice(["히히… 누구 찌를까", "삼지창 반짝반짝", "얍! 얍!"]))
                if jab:
                    self.root.after(1100, lambda: self.set_local("mischief", 1.4))
        elif kind == "leap":
            frog = self.skin_name == "개구리.png" and self.skin and "tongue" in self.skin.get("acts", ())
            roll = random.random()
            if frog and roll < 0.35:
                self.frog_tongue()
            elif frog and roll < 0.65:
                self.frog_croak()
            elif frog:
                self.frog_leap()
            else:
                self.state, self.platform = "fall", None
                self.vy, self.vx = -14, self.dir * 4
                self.say(random.choice(["개굴!", "폴짝~!", "개굴개굴!"]), 1.2)
        elif kind == "waddle":
            self.pause = 0
            self.bob = (now + 3.5, 5, -z)
            self.set_local("happy", 3.5, random.choice(["뒤뚱뒤뚱~", "꽥꽥 산책 중"]))
        elif kind == "peck":
            self.pause = max(self.pause, 70)
            self.bob = (now + 2, 3, 2 * z)
            self.set_local("mischief", 2, random.choice(["콕콕콕", "모이 어디 있지?"]))
        elif kind == "loaf":
            self.pause = max(self.pause, 160)
            if self.skin and "loaf" in self.skin.get("acts", ()):  # paws tucked in, sitting low, eyes shut
                self.act_t0 = now
                self.set_local("loaf", 5, random.choice(["냐아~ 식빵 굽는 중", "골골골…", "앞발 쏙~ 식빵 완성"]))
            else:
                self.set_local("sleepy", 5, random.choice(["냐아~ 식빵 굽는 중", "골골골…"]))
        elif kind == "sniff" and self.bear_can("yawn") and random.random() < 0.5:  # a big stretch-and-yawn
            self.act_t0 = now
            self.pause = max(self.pause, 50)
            self.set_local("yawn", 3.6, random.choice(["하아아암~", "으아암… 기지개 쭉~", "하암… 졸리다"]))
        elif kind == "sniff":
            self.pause = max(self.pause, 90)
            self.set_local("star", 2.5, random.choice(["킁킁… 꿀 냄새?", "어디서 달콤한 냄새가…"]))
        elif kind == "oink":
            self.hop(-6)
            self.root.after(450, lambda: self.hop(-6))
            self.set_local("happy", 2, random.choice(["꿀꿀!", "꿀꿀꿀~"]))
        elif kind == "bunny_hop" and self.bunny_can("groom") and random.random() < 0.3:  # paws over the face, ears
            self.act_t0 = now
            self.pause = max(self.pause, 50)
            self.set_local("groom", 18 * 0.14 + 0.2, random.choice(["세수 슥슥~", "귀도 깨끗하게 할짝할짝", "단장 중이에요"]))
        elif kind == "bunny_hop" and self.bunny_can("carrot") and random.random() < 0.35:  # its own carrot
            self.act_t0 = now
            self.pause = max(self.pause, 50)
            self.set_local("carrot", 18 * 0.14 + 0.2, random.choice(["숨겨 둔 당근 냠냠~", "당근 오물오물…", "(오물오물)"]))
            self.root.after(2300, lambda: getattr(self, "alive", True) and self.local_mood == "carrot"
                            and self.say(random.choice(["다 먹었다! 헤헤", "당근 최고~"]), 1.4))
        elif kind == "bunny_hop" and random.random() < 0.25 and self.bunny_cover(note=False):  # a sound! hide
            self.say(random.choice(["방금 무슨 소리 났어?!", "히익! 뭐야 뭐야"]), 1.5, force=True)
        elif kind == "bunny_hop":
            for i in range(3):
                self.root.after(i * 420, lambda: self.state in ("walk", "rest") and (
                    setattr(self, "state", "fall"), setattr(self, "platform", None),
                    setattr(self, "vy", -7), setattr(self, "vx", self.dir * 3)))
            self.say(random.choice(["깡총깡총~", "폴짝폴짝"]), 1.5)
        elif kind == "sauce":
            if self.skin and "lid" in self.skin.get("acts", ()):  # lifts its lid to peek at the sauce
                self.act_t0 = now
                self.pause = max(self.pause, 50)
                self.set_local("lid", 1.1, random.choice(["케첩 뿌릴까?", "치즈 추가요~", "뚜껑 열고 소스 확인!"]))
                self.root.after(1100, lambda: self.set_local("mischief", 1.4))
            else:
                self.hop(-5)
                self.set_local("mischief", 2.5, random.choice(["케첩 뿌릴까?", "치즈 추가요~"]))
        elif kind == "toast":
            self.pause = max(self.pause, 140)
            self.set_local("sleepy", 4.5, random.choice(["노릇노릇 구워지는 중~", "따끈따끈…"]))
        elif kind == "outfit":
            self.outfit_act()
        elif kind == "pal":
            pal = self.pal()
            if not pal:
                return False
            o, st = pal
            on = o.skin_name[:-4]
            self.dir = 1 if o.x > self.x else -1
            if st == "단짝":
                self.set_local("love", 3, random.choice(["우리 단짝이지?", f"{on} 최고!", "헤헤, 너랑 노는 게 제일 좋아",
                                                         f"{on}{josa(on, '아', '야')}, 이따 같이 놀자!"]))
                self.root.after(1500, lambda: o.free() and (o.set_local("love", 2.5), o.hop(-6), o.say(
                    random.choice(["당연하지! ♥", "나도 나도!", "평생 단짝!"]), 1.8, force=True)))
            else:
                self.set_local("mischief", 3, random.choice([f"흥, {on}보다 내가 더 빨라!", f"{on}! 오늘은 안 질 거야",
                                                             "라이벌은 라이벌이지!"]))
                self.root.after(1500, lambda: o.free() and (o.set_local("angry", 2.5), o.say(
                    random.choice(["뭐라고? 덤벼!", "흥, 두고 봐!", "어림없지~"]), 1.8, force=True)))
        elif kind == "memo":
            main = self.friend_of or self
            likes = main.memo.get("likes") or []
            if not likes:
                return False
            x = random.choice(likes)
            nm = main.memo.get("name")
            who = f"{nm}{josa(nm, '은', '는')}" if nm else "주인님은"
            self.set_local("happy", 3, random.choice([f"{who} {x} 좋아한다고 했지?", f"요즘도 {x} 좋아해요?",
                                                       f"{x} 생각하니까 기분 좋다~", f"나도 {x} 좋아질 것 같아!"]))
        elif kind == "persona":
            line = random.choice(self.trait("says"))
            mood = {"고양이": "meh", "데빌": "mischief", "토끼": "confused", "돼지": "sleepy", "식빵": "meh",
                    "닭": "happy", "오리": "star", "개구리": "star", "버거": "star"}.get(self.skin_name[:-4], "happy")
            self.set_local(mood, 3, line)
            if self.skin_name == "닭.png":  # it talks to whoever is near
                near = [o for o in self.others() if o.free() and abs(o.x - self.x) < 300]
                if near:
                    o = random.choice(near)
                    self.dir = 1 if o.x > self.x else -1
                    self.root.after(1600, lambda: o.say(random.choice(["응응", "또 시작이다~", "그래서?"]), 1.4, force=True))
        elif kind == "nuzzle":
            mx, _ = cursor()
            self.dir = 1 if mx > self.x + self.W / 2 else -1
            self.pause = max(self.pause, 90)
            self.set_local("love", 3, random.choice(["♥ 부비부비~", "같이 있어서 좋아", "헤헤 나 여기 있어요"]))
        elif kind == "weather":
            w = (self.friend_of or self).weather[0]
            if w == "rain":
                self.set_local("happy", 2.5, random.choice(["비 온다~ 우산 챙겼지롱", "빗소리 좋다…", "토독토독"]))
            elif w == "snow":
                self.hop(-8)
                self.set_local("star", 2.5, random.choice(["눈이다~!", "눈사람 만들고 싶다!"]))
            elif w == "hot":
                self.pause = max(self.pause, 90)
                self.set_local("meh", 3, random.choice(["헥헥… 더워", "녹을 것 같아…", "에어컨 틀어 줘~"]))
            elif w == "cold" and self.outfit in ("겨울", "산타"):
                self.set_local("happy", 2.5, random.choice(["모자 덕분에 하나도 안 추워!", "포근포근~ 따뜻해"]))
            elif w == "cold":
                self.pause = max(self.pause, 80)
                self.bob = (now + 2, 2, z)
                self.set_local("meh", 2.5, random.choice(["으슬으슬… 추워", "덜덜덜", "이불 속 들어가고 싶다"]))
        else:
            return False
        return True

    def sneeze(self):
        if self.state in ("walk", "rest"):
            self.state, self.platform = "fall", None
            self.vy, self.vx = -7, -self.dir * 3
        self.say("에취!", 1.2)

    def follow(self):
        self.state, self.platform = "follow", None
        self.state_until = time.time() + 60  # only a safety net: it runs until it gets there
        self.say("기다려~!", 1.5)

    def give_back(self):
        while self.shoved:
            hwnd = self.shoved.pop()
            if user32.IsWindow(hwnd):
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                self.say("미안… 돌려줄게", 2)
                return
        self.say("돌려줄 창이 없는데?", 2)

    # ----- skins -----

    def fill_skin_menu(self):
        m = self.skin_menu
        m.delete(0, "end")
        for name in skin_files():
            mark = "● " if name == self.skin_name else ""
            tag = " (기본)" if name == DEFAULT_SKIN else ""
            m.add_command(label=mark + name[:-4] + tag, command=lambda n=name: self.set_skin(n))
        m.add_separator()
        m.add_command(label="스킨 폴더 열기", command=lambda: os.startfile(SKIN_DIR))

    def set_skin(self, name, quiet=False):
        if name is None:
            self.skin, self.skin_name = None, None
            self.W, self.H, self.FOOT = DEFAULT_SIZE
        else:
            try:
                skin = load_skin_set(name)
            except Exception as ex:
                if not quiet:
                    self.say(f"그림을 못 읽었어요: {ex}", 4)
                return
            self.skin, self.skin_name = skin, name
            self.W, self.H = skin["w"], skin["h"] + SKIN_TOP
            worn = load_settings().get("outfits", {}).get(name[:-4])
            self.outfit = worn if worn in OUTFITS and name[:-4] not in FOOD_SKINS else None
            self.FOOT = self.H
        self.canvas.config(width=self.W, height=self.H)
        if self.friend_of is None:
            save_settings(skin=self.skin_name, look=self.skin["look"] if self.skin else None)
        if not quiet:
            self.say("변신!" if name else "원래대로!", 2)
            self.state, self.platform, self.vy = "fall", None, -6

    # ----- 이웃 뭉치 -----

    def lan_start(self, quiet=False):
        if self.lan is not None:
            if not quiet:
                self.say("이웃 뭉치는 벌써 켜져 있어요!", 2, True)
            return True
        try:
            self.lan = Lan()
        except OSError as ex:
            self.lan = None
            self.lan_var.set(False)
            save_settings(lan_on=False)
            self.say(f"와이파이 연결을 못 열었어요: {ex}", 4, True)
            return False
        self.lan_var.set(True)
        save_settings(lan_on=True)
        self.lan_next_hello = 0.0
        if not quiet:
            self.say("이웃 뭉치 켰어요! 같은 와이파이의 뭉치를 찾아볼게요.\n"
                     "Windows가 방화벽을 물어보면 '개인 네트워크'만 허용해 주세요.", 7, True)
        return True

    def lan_stop(self, quiet=False):
        if self.lan is not None:
            self.lan.close()
        self.lan = None
        self.lan_near, self.lan_pending = {}, {}
        self.lan_var.set(False)
        save_settings(lan_on=False)
        if not quiet:
            self.say("이웃 뭉치 껐어요. 이제 아무도 못 찾아오고, 아무 신호도 안 보내요.", 3.5, True)

    def lan_tick(self, now):
        if now >= self.lan_next_hello:
            s = load_settings()
            self.lan_next_hello = now + LAN_HELLO_EVERY
            self.lan.shout({"m": LAN_MAGIC, "t": "hi", "id": s["lan_id"], "name": s.get("lan_name"),
                            "skin": (self.skin_name or DEFAULT_SKIN)[:-4], "port": self.lan.port})
            self.lan_near = {k: v for k, v in self.lan_near.items() if now - v["seen"] < LAN_GONE}
            for who, pend in list(self.lan_pending.items()):
                if now > pend["until"]:
                    del self.lan_pending[who]
                    if pend["role"] == "ask":
                        self.say(f"{pend['name']}한테서 대답이 없어요. 다음에 다시 해 봐요!", 3, True)
            self.lan_seen = {n: at for n, at in self.lan_seen.items() if now - at < 2 * LAN_CLOCK}
            self.lan_got = [(w, at) for w, at in self.lan_got if now - at < 3600]
        for msg, addr in self.lan.read():
            try:
                self.lan_heard(msg, addr, now)
            except Exception as ex:  # a strange message never stops the pet
                print("lan:", ex, file=sys.stderr)

    def lan_send(self, who, t, key, **extra):
        """A signed message to one neighbour; returns its one-time number."""
        near = self.lan_near.get(who)
        if self.lan is None or near is None:
            return None
        msg = {"m": LAN_MAGIC, "t": t, "id": load_settings()["lan_id"], "to": who, "ts": int(time.time()),
               "n": secrets.token_hex(8), **extra}
        msg["mac"] = lan_mac(key, msg)
        self.lan.send(near["addr"], msg)
        return msg["n"]

    def lan_signed_ok(self, msg, key, me, now):
        mac = msg.get("mac")
        if not isinstance(mac, str) or not hmac.compare_digest(mac, lan_mac(key, msg)):
            return False
        ts, n = msg.get("ts"), msg.get("n")
        if msg.get("to") != me or not isinstance(ts, int) or abs(now - ts) > LAN_CLOCK:
            return False
        if not isinstance(n, str) or n in self.lan_seen:  # each message works only once
            return False
        self.lan_seen[n] = now
        return True

    def lan_heard(self, msg, addr, now):
        s = load_settings()
        me, who, t = s.get("lan_id"), msg["id"], msg["t"]
        if who == me:
            return
        friends = s.get("lan_friends", {})
        if t == "hi":
            port = msg.get("port")
            if isinstance(port, int) and 1024 <= port <= 65535:
                skin = lan_clean(msg.get("skin"))
                self.lan_near[who] = {"name": lan_clean(msg.get("name")), "addr": (addr[0], port), "seen": now,
                                      "skin": skin if skin + ".png" in skin_files() else DEFAULT_SKIN[:-4]}
            return
        near = self.lan_near.get(who)
        if near is None or near["addr"][0] != addr[0]:  # only from where its hello came from
            return
        pend = self.lan_pending.get(who)
        if t == "pair?":
            self.lan_asked(who, msg, near, now)
        elif t == "pair-pub":
            if pend and pend["role"] == "ask" and "key" not in pend and isinstance(msg.get("pub"), str):
                pend["key"] = lan_key(pend["secret"], msg["pub"])
                pend["until"] = now + 120
                self.set_local("happy", 8, f"{pend['name']} 화면에 확인 코드 {lan_code(pend['key'])}이 떴어요.\n"
                                           f"번호가 같으면 친구 쪽에서 '예'를 누르면 돼요!")
        elif t == "pair-no":
            if pend and pend["role"] == "ask" and msg.get("to") == me:
                del self.lan_pending[who]
                self.set_local("meh", 3, f"{pend['name']}가 지금은 친구 안 한대요…")
        elif t == "pair-ok":
            if pend and pend["role"] == "ask" and "key" in pend and self.lan_signed_ok(msg, pend["key"], me, now):
                del self.lan_pending[who]
                self.lan_befriend(who, pend["name"], pend["key"])
                self.lan_send(who, "pair-done", pend["key"])
        elif t == "pair-done":
            if pend and pend["role"] == "answer" and pend.get("yes") and self.lan_signed_ok(msg, pend["key"], me, now):
                del self.lan_pending[who]
                self.lan_befriend(who, pend["name"], pend["key"])
        elif who in friends and self.lan_signed_ok(msg, friends[who]["key"], me, now):
            key, name = friends[who]["key"], friends[who]["name"]
            if t == "visit":
                why = self.lan_why_not(who, now)
                self.lan_send(who, "visit-no" if why else "visit-ok", key, re=msg["n"], why=why or "")
                if not why:
                    self.lan_got.append((who, now))
                    skin = lan_clean(msg.get("skin"))
                    self.lan_welcome(name, skin + ".png" if skin + ".png" in skin_files() else DEFAULT_SKIN, who)
            elif t in ("visit-ok", "visit-no"):
                tr = self.trip
                if tr and tr.get("visit") == who and tr.get("n") == msg.get("re") and "result" not in tr:
                    tr["result"] = "ok" if t == "visit-ok" else (msg.get("why") if msg.get("why") in ("busy", "limit") else "busy")
                    self.root.after(25000 if t == "visit-ok" else 2500, self.trip_back)
            elif t == "visit-end":
                hurt = [h for h in str(msg.get("hurt", "")).split(",") if h in LAN_HURT][:3]
                tr = self.trip
                if tr and tr.get("visit") == who and "result" in tr:
                    tr["hurt"] = hurt
                    self.root.after(1500, self.trip_back)
                elif hurt:
                    self.root.after(1500, lambda: self.lan_sulk(name, hurt))  # already home: it tells now
            elif t == "bye":
                friends = dict(friends)
                friends.pop(who, None)
                save_settings(lan_friends=friends)
                self.set_local("cry", 3, f"{name}랑 이웃 친구가 끊겼어요…")

    # pairing: A asks, B sees a code and says yes, both keep the key
    def lan_pair(self, who):
        near = self.lan_near.get(who)
        if self.lan is None or near is None:
            self.say("그 뭉치가 지금 안 보여요.", 2.5, True)
            return
        if any(p["role"] == "ask" for p in self.lan_pending.values()):
            self.say("지금 다른 친구 신청을 기다리는 중이에요.", 2.5, True)
            return
        secret = secrets.randbits(256)
        self.lan_pending[who] = {"role": "ask", "secret": secret, "name": near["name"], "until": time.time() + 60}
        s = load_settings()
        self.lan.send(near["addr"], {"m": LAN_MAGIC, "t": "pair?", "id": s["lan_id"], "to": who,
                                     "name": s.get("lan_name"), "pub": format(pow(2, secret, DH_P), "x")})
        self.set_local("happy", 4, f"{near['name']}한테 친구 신청했어요! 친구 화면에 물어보는 창이 떠요.")

    def lan_asked(self, who, msg, near, now):
        me = load_settings().get("lan_id")
        if (msg.get("to") != me or now < self.lan_asks.get(who, 0) or self.lan_dialog or self.dnd()
                or who in self.lan_pending or not isinstance(msg.get("pub"), str)):
            return  # said no lately, another question open, or do-not-disturb: no window pops up
        self.lan_asks[who] = now + 30  # one question at a time from the same pet
        secret = secrets.randbits(256)
        key = lan_key(secret, msg["pub"])
        self.lan_pending[who] = {"role": "answer", "key": key, "name": near["name"], "until": now + 120}
        self.lan.send(near["addr"], {"m": LAN_MAGIC, "t": "pair-pub", "id": me, "to": who,
                                     "pub": format(pow(2, secret, DH_P), "x")})
        self.root.after(200, lambda: self.lan_question(who, near["name"], key))

    def lan_question(self, who, name, key):
        from tkinter import messagebox
        self.lan_dialog = True
        box = tk.Toplevel(self.root)
        box.withdraw()
        box.attributes("-topmost", True)
        try:
            yes = messagebox.askyesno(
                "이웃 뭉치 친구 신청",
                f"같은 와이파이의 '{name}'가 이웃 친구를 하고 싶대요.\n\n확인 코드:  {lan_code(key)}\n\n"
                "상대 화면에 뜬 코드와 같을 때만 '예'를 눌러 주세요.\n"
                "친구가 되면 서로 놀러 가서 장난칠 수 있어요. (한 시간에 몇 번까지만)", parent=box)
        finally:
            box.destroy()
            self.lan_dialog = False
        pend = self.lan_pending.get(who)
        if pend is None or pend["role"] != "answer":
            if yes:
                self.say("시간이 지나서 신청이 사라졌어요. 다시 신청해 달라고 해 주세요.", 3, True)
            return
        if yes:
            pend["yes"], pend["until"] = True, time.time() + 30
            self.lan_send(who, "pair-ok", key)
        else:
            del self.lan_pending[who]
            self.lan_asks[who] = time.time() + 600  # no more asking for 10 minutes
            near = self.lan_near.get(who)
            if near and self.lan is not None:
                self.lan.send(near["addr"], {"m": LAN_MAGIC, "t": "pair-no", "id": load_settings()["lan_id"], "to": who})

    def lan_befriend(self, who, name, key):
        friends = dict(load_settings().get("lan_friends", {}))
        friends[who] = {"name": name, "key": key, "since": int(time.time())}
        save_settings(lan_friends=friends)
        self.hop(-9)
        self.set_local("party", 4, f"{name}랑 이웃 친구가 됐어요!\n우클릭 → 친구 · 이웃 뭉치 → 이웃 뭉치에서 놀러 갈 수 있어요")

    def lan_unfriend(self, who):
        friends = dict(load_settings().get("lan_friends", {}))
        f = friends.pop(who, None)
        if f is None:
            return
        self.lan_send(who, "bye", f["key"])
        save_settings(lan_friends=friends)
        self.lan_asks[who] = time.time() + 86400  # and no asking again today
        self.say(f"{f['name']}랑 이웃 친구를 끊었어요.", 2.5, True)

    def lan_rename(self):
        from tkinter import simpledialog
        box = tk.Toplevel(self.root)
        box.withdraw()
        box.attributes("-topmost", True)
        try:
            name = simpledialog.askstring("이웃 뭉치", "이웃에게 보일 이름 (12자까지)\n진짜 이름 말고 별명을 써 주세요",
                                          initialvalue=load_settings().get("lan_name", ""), parent=box)
        finally:
            box.destroy()
        if name and name.strip():
            save_settings(lan_name=lan_clean(name, 12))
            self.lan_next_hello = 0.0
            self.say(f"이제 이웃에게 '{lan_clean(name, 12)}'(으)로 보여요!", 2.5, True)

    def lan_list(self):
        if self.lan is None:
            self.say("이웃 뭉치가 꺼져 있어요. '이웃 켜'라고 말하면 켜져요.", 3, True)
            return
        friends = load_settings().get("lan_friends", {})
        rows = [f"{f['name']} {'(와이파이에 있어요)' if w in self.lan_near else '(지금 없어요)'}" for w, f in friends.items()]
        others = [n["name"] for w, n in self.lan_near.items() if w not in friends]
        text = ("이웃 친구\n" + "\n".join(rows)) if rows else "아직 이웃 친구가 없어요."
        if others:
            text += "\n\n근처에 켜진 뭉치: " + ", ".join(others) + "\n(우클릭 → 친구 · 이웃 뭉치 → 이웃 뭉치 → 새 친구 맺기)"
        self.say(text, 5 + len(rows), True)

    def fill_lan_menu(self):
        m = self.lan_menu
        m.delete(0, "end")
        self.lan_var.set(self.lan is not None)
        m.add_checkbutton(label="이웃 뭉치 켜기", variable=self.lan_var,
                          command=lambda: self.lan_start() if self.lan_var.get() else self.lan_stop())
        if self.lan is None:
            m.add_command(label="켜면 같은 와이파이의 친구 뭉치랑 서로 놀러 갈 수 있어요", state="disabled")
            return
        s = load_settings()
        friends = s.get("lan_friends", {})
        m.add_separator()
        if not friends:
            m.add_command(label="아직 이웃 친구가 없어요", state="disabled")
        for who, f in sorted(friends.items(), key=lambda kv: kv[1]["name"]):
            here = who in self.lan_near
            m.add_command(label=f"{f['name']}네 놀러 가기 (콩! 하고 도망)" if here else f"{f['name']} (지금 없어요)",
                          state="normal" if here else "disabled", command=lambda w=who: self.lan_visit(w))
        m.add_separator()
        new = tk.Menu(m, tearoff=0)
        others = [(w, n) for w, n in self.lan_near.items() if w not in friends]
        for w, n in others:
            new.add_command(label=f"{n['name']} ({n['skin']})", command=lambda w=w: self.lan_pair(w))
        if not others:
            new.add_command(label="근처에 켜진 뭉치가 없어요", state="disabled")
        m.add_cascade(label="새 친구 맺기", menu=new)
        if friends:
            bye = tk.Menu(m, tearoff=0)
            for who, f in friends.items():
                bye.add_command(label=f["name"], command=lambda w=who: self.lan_unfriend(w))
            m.add_cascade(label="친구 끊기", menu=bye)
        m.add_command(label=f"이웃에게 보일 이름 바꾸기 (지금: {s.get('lan_name')})", command=self.lan_rename)
        m.add_command(label=f"놀러 오기는 친구마다 한 시간에 {LAN_VISITS_FRIEND}번까지, 방해 금지 중엔 안 와요", state="disabled")

    # visiting: walk off the screen, the visit goes over the network, walk back in and tell
    def lan_visit_named(self, name):
        friends = load_settings().get("lan_friends", {})
        if self.lan is None:
            self.say("먼저 이웃 뭉치를 켜 주세요. ('이웃 켜')", 3, True)
            return
        if not friends:
            self.say("아직 이웃 친구가 없어요. 우클릭 → 친구 · 이웃 뭉치 → 이웃 뭉치 → 새 친구 맺기!", 3, True)
            return
        if name:
            hits = [w for w, f in friends.items() if name.lower() in f["name"].lower()]
            if not hits:
                self.say(f"'{name}'라는 이웃 친구는 없어요.", 2.5, True)
                return
        else:
            hits = list(friends)
        here = [w for w in hits if w in self.lan_near]
        self.lan_visit(random.choice(here or hits))

    def lan_visit(self, who):
        f = load_settings().get("lan_friends", {}).get(who)
        if f is None:
            return
        now = time.time()
        if self.lan is None or who not in self.lan_near:
            self.say(f"{f['name']}는 지금 와이파이에 없어요. (꺼져 있거나 다른 곳에 있어요)", 3, True)
            return
        if now < self.lan_sent.get(who, 0):
            self.say(f"방금 다녀왔어요! {int(self.lan_sent[who] - now) + 1}초만 쉬었다 갈게요", 2.5, True)
            return
        if self.trip is not None or self.state != "walk" or not self.free() or self.hidden_by:
            self.say("지금은 바빠요~ 조금 있다 갈게요", 2, True)
            return
        self.lan_sent[who] = now + LAN_SEND_GAP
        l, t, r, b = self.where()
        self.trip = {"phase": "out", "dir": -1 if self.x + self.W / 2 < (l + r) / 2 else 1, "visit": who, "name": f["name"]}
        self.pause = 0
        self.set_local("mischief", 2.5, random.choice([f"{f['name']}네 놀러 갔다 올게! 히히", "몰래 다녀올게~ 쉿!", "콩! 하고 올게!"]))

    def lan_go(self, tr):
        f = load_settings().get("lan_friends", {}).get(tr["visit"])
        tr["n"] = self.lan_send(tr["visit"], "visit", f["key"], skin=(self.skin_name or DEFAULT_SKIN)[:-4], act="bonk") if f else None
        if tr["n"] is None:
            tr["result"] = "none"
            self.root.after(2500, self.trip_back)
            return

        def no_answer():
            if self.trip is tr and "result" not in tr:
                tr["result"] = "none"
                self.trip_back()
        self.root.after(7000, no_answer)

    def lan_report(self, tr):
        name, res = tr["name"], tr.get("result", "none")
        if res == "ok" and tr.get("hurt"):
            self.lan_sulk(name, tr["hurt"])
        elif res == "ok":
            self.hop(-9)
            self.set_local("mischief", 4, random.choice([f"{name}네 뭉치 콩! 하고 도망쳐 왔지롱~ 히히",
                                                         "성공! 엄청 놀라던데? 히히히", "콩! 하고 튀었어요. 안 잡혔다~"]))
            self.bond(1)
        elif res == "limit":
            self.set_local("meh", 3.5, f"{name}네서 '오늘은 그만 좀 와!'래요… 이따가 가요")
        elif res == "busy":
            self.set_local("meh", 3, f"{name}는 지금 바쁘대요. 다음에 갈게요!")
        else:
            self.set_local("confused", 3.5, f"{name}네 갔는데 아무도 안 나왔어요…\n(친구 컴퓨터의 방화벽을 확인해 보세요)")

    def lan_sulk(self, name, hurt):
        """Back from a prank that went wrong: it tells what happened there, and wants comforting."""
        if not getattr(self, "alive", True) or self.dnd():
            return
        first = random.choice(LAN_HURT[hurt[0]]).format(name=name)
        self.set_local("cry", 5, first)
        self.comfort_until = time.time() + 60
        self.hop(-3)
        more = [random.choice(LAN_HURT[h]).format(name=name) for h in hurt[1:2]]
        if more:
            self.root.after(5200, lambda: self.comfort_until > time.time() and self.set_local("cry", 4, "게다가… " + more[0]))
        self.root.after(5200 + 4200 * len(more), lambda: self.comfort_until > time.time() and self.set_local(
            "cry", 4, random.choice(["너무 슬퍼요… 쓰다듬어 줘요 ㅠㅠ", "흑흑… 위로해 줘요…", "다신 안 갈래… 토닥토닥 해 줘요"])))

    # being visited
    def lan_why_not(self, who, now):
        if (self.dnd() or self.hidden_by or self.focus_until or self.house is not None or self.home is not None
                or self.trip is not None or self.dress is not None or self.closet is not None
                or self.state in ("held", "bite", "chase", "shove", "stomp", "hide", "follow", "rush", "dress", "home", "trip")
                or any(f.visitor for f in self.friends)):
            return "busy"
        mine = [at for w, at in self.lan_got if w == who]
        if (len(mine) >= LAN_VISITS_FRIEND or len(self.lan_got) >= LAN_VISITS_ALL
                or (mine and now - max(mine) < LAN_VISIT_GAP)):
            return "limit"
        return None

    def lan_welcome(self, name, skin, who=None):
        l, t, r, b = self.where()
        side = 1 if self.x + self.W / 2 > (l + r) / 2 else -1  # in from the edge nearer to us
        v = Pet(self.root, friend_of=self, skin=skin)
        self.friends.append(v)
        v.visitor = {"name": name, "phase": "in", "until": time.time() + 20, "who": who, "hurt": []}
        v.x = float(r - v.W - 1 if side > 0 else l + 1)
        v.y = float(b - v.FOOT)
        v.state, v.platform, v.vy, v.vx = "walk", None, 0, 0
        v.dir = -side
        v.set_local("mischief", 3, f"({name}네 뭉치) 놀러 왔지롱~")

    def run_visit(self, now, l, r):
        vs = self.visitor
        main = self.friend_of
        if main is None or not getattr(main, "alive", True) or (now > vs["until"] and vs["phase"] != "flee"):
            vs["phase"] = "flee"
        cx = self.x + self.W / 2
        if vs["phase"] == "in":
            mx = main.x + main.W / 2
            self.dir = 1 if mx > cx else -1
            if abs(mx - cx) > (self.W + main.W) * 0.42:
                self.x = max(l, min(r - self.W, self.x + self.dir * 4.6))
                if self.tick % 4 == 0:
                    self.step += 1
            else:
                vs["phase"], vs["until"] = "bonk", now + 20
                self.set_local("mischief", 2, "콩!")
                main.lan_bonked(self, vs["name"])
        elif vs["phase"] == "flee":
            away = vs.setdefault("away", -1 if main is None or cx < main.x + main.W / 2 else 1)
            self.dir = away
            self.x += away * 7.5
            if self.tick % 3 == 0:
                self.step += 1
            if self.x <= l or self.x >= r - self.W:
                if main is not None and self in main.friends:
                    main.friends.remove(self)
                if main is not None and vs.get("who"):
                    main.lan_send_back(vs)
                self.visitor = None
                self.root.after(10, self.destroy)

    def lan_send_back(self, vs):
        """Tell the visitor's home how it went here: thrown, caught, picked up (or nothing)."""
        f = load_settings().get("lan_friends", {}).get(vs["who"])
        if f:
            self.lan_send(vs["who"], "visit-end", f["key"], hurt=",".join(vs.get("hurt", [])[:3]))

    def hurt_visitor(self, what):
        """A visitor that got its comeuppance here: its home hears about it later."""
        if self.visitor is not None and what not in self.visitor["hurt"]:
            self.visitor["hurt"].append(what)

    def lan_bonked(self, v, name):
        self.set_local("dizzy", 2, random.choice(["아얏!", "으악!", "뭐, 뭐야?!"]))
        self.pause = 0

        def run():
            if getattr(v, "alive", True) and v.visitor:
                v.visitor["phase"] = "flee"
                v.say(random.choice(["히히 메롱~", "약오르지~", "잡아 봐라~"]), 1.5)
        self.root.after(700, run)

        def chase():
            if getattr(v, "alive", True) and self.free() and self.state == "walk":
                self.tag_target, self.tag_until = v, time.time() + 3.5
                self.set_local("angry", 3, random.choice([f"야! {name}네 뭉치! 거기 서!", "거기 서~!!", "잡히면 혼난다!"]))
        self.root.after(1500, chase)
        self.root.after(6500, lambda: self.dnd() or self.set_local("angry", 3, random.choice(
            ["흥! 다음엔 내가 놀러 갈 거야!", "두고 보자… 복수할 거야!", f"{name}네 가서 똑같이 해 줄 테다!"])))

    def set_size(self, key, quiet=False):
        if key not in dict(SIZES):
            return
        main = self.friend_of or self
        if hasattr(main, "size_var"):
            main.size_var.set(key)
        same = load_settings().get("size", "normal") == key
        save_settings(size=key)
        if not same:
            for q in main.group():
                if q.skin_name:
                    feet = q.y + q.FOOT
                    q.set_skin(q.skin_name, quiet=True)
                    q.y = feet - q.FOOT  # the window follows on the next tick
        if not quiet:
            line = {"small": ["작아졌어요! 쪼꼬미~", "콩알만 해졌다!"], "normal": ["원래 크기로 돌아왔어요!", "딱 좋아요~"],
                    "big": ["커졌어요! 쿵쿵!", "이만큼 컸어요!"]}[key]
            main.say(("이미 " + dict(SIZES)[key] + "예요!") if same else random.choice(line), 2.5)

    def quit(self):
        if self.tray is not None:
            self.tray.stop()
        self.release_cursor()
        self.close_ask()
        if self.confetti is not None and self.confetti.poll() is None:
            self.confetti.kill()
        if self.lan is not None:
            self.lan.close()
        for f in self.friends:
            f.destroy()
        self.root.destroy()

    # ----- pranks -----

    def start_prank(self, kind=None):
        if self.state in ("held", "bite", "chase", "shove", "stomp", "hide"):
            return
        kind = kind or random.choice(["bite", "bite", "shove", "stomp", "stomp", "hide"])
        now = time.time()
        if kind == "bite":
            cx, cy = cursor()
            l, t, r, b = self.where()
            if not (l <= cx <= r and t <= cy <= b):
                return
            self.state, self.platform = "chase", None
            self.state_until = now + 4
            self.say(random.choice(["저 화살표 맛있겠다…", "냠냠할 시간!", "히히 잡았다~?"]), 2)
        elif kind in ("shove", "stomp"):
            hwnd = user32.GetForegroundWindow()
            if not usable(hwnd):
                wins = app_windows()
                hwnd = wins[0] if wins else None
            if not hwnd:
                return
            self.target = hwnd
            self.state, self.platform = kind, None
            self.state_until = now + 5
            self.prank_phase = "go"
        elif kind == "hide":
            l, t, r, b = self.where()
            self.dir = -1 if self.x < (l + r) / 2 else 1
            self.state = "hide"
            self.prank_phase = "go"
            self.state_until = now + 25
            self.say("숨어야지~", 1.5)

    def release_cursor(self):
        if self.state == "bite":
            self.state, self.platform = "fall", None
            self.bitten_at = None

    def mouth(self):
        mx = self.x + (0.8 if self.dir > 0 else 0.2) * self.W
        return int(mx), int(self.y + self.FOOT * 0.72)

    def fly_to(self, tx, ty, speed):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d <= speed:
            self.x, self.y = tx, ty
            return True
        self.x += dx / d * speed
        self.y += dy / d * speed
        if abs(dx) > 2:
            self.dir = 1 if dx > 0 else -1
        if self.tick % 3 == 0:
            self.step += 1
        return False

    def run_prank(self, now):
        l, t, r, b = self.where()
        if self.state == "chase":
            cx, cy = cursor()
            mx_off = (0.8 if self.dir > 0 else 0.2) * self.W
            if self.fly_to(cx - mx_off, cy - self.FOOT * 0.72, 26):
                self.state = "bite"
                self.state_until = now + random.uniform(2.0, 3.2)
                self.dir = random.choice([-1, 1])
                self.vy = 0
                self.bitten_at = None
                self.say(random.choice(["앙! 물었다!", "내 거야~!", "냠!"]), 2)
            elif now > self.state_until:
                self.state = "fall"
                self.say("칫, 너무 빨라", 2)
        elif self.state == "bite":
            if self.bitten_at:
                cx, cy = cursor()
                if math.hypot(cx - self.bitten_at[0], cy - self.bitten_at[1]) > 60:
                    self.state, self.bitten_at = "fall", None
                    self.set_local("oops", 2, "앗! 뺏겼다…")
                    return
            self.x += self.dir * 16
            self.y += math.sin(self.tick / 3) * 6
            if self.x < l or self.x > r - self.W:
                self.dir = -self.dir
                self.x = max(l, min(r - self.W, self.x))
            self.y = max(t, min(b - self.FOOT, self.y))
            if self.tick % 2 == 0:
                self.step += 1
            mx, my = self.mouth()
            user32.SetCursorPos(mx, my)
            self.bitten_at = (mx, my)
            if now > self.state_until:
                self.state, self.bitten_at = "fall", None
                self.set_local("mischief", 2.5, random.choice(["퉤! 돌려줄게 히히", "재밌었다~", "다음엔 안 놔줄 거야"]))
        elif self.state in ("shove", "stomp"):
            rect = window_rect(self.target) if user32.IsWindow(self.target) else None
            if rect is None or user32.IsIconic(self.target):
                self.state = "fall"
                return
            wl, wt_, wr, wb = rect
            top_y = max(t, wt_) - self.FOOT
            if self.prank_phase == "go":
                if self.fly_to(wl + (wr - wl) / 2 - self.W / 2, top_y, 30):
                    self.prank_phase = "act"
                    self.state_until = now + (1.2 if self.state == "shove" else 1.8)
                    self.say("영차! 영차!" if self.state == "shove" else "쿵! 쿵! 쿵!", 2)
                    self.shake_origin = rect if not user32.IsZoomed(self.target) else None
                elif now > self.state_until:
                    self.state = "fall"
                return
            # act: jump up and down on the title bar, shaking the window
            self.y = top_y - abs(math.sin(self.tick / 2)) * 4 * S
            if self.tick % 4 == 0:
                self.step += 1
            if self.shake_origin:
                ol, ot, _, _ = self.shake_origin
                jig = 8 if (self.tick // 2) % 2 else -8
                user32.SetWindowPos(self.target, 0, ol + jig, ot + (jig // 2), 0, 0, 0x1 | 0x4 | 0x10)
            if now > self.state_until:
                if self.shake_origin:
                    ol, ot, _, _ = self.shake_origin
                    user32.SetWindowPos(self.target, 0, ol, ot, 0, 0, 0x1 | 0x4 | 0x10)
                if self.state == "shove":
                    user32.ShowWindow(self.target, 6)  # SW_MINIMIZE
                    self.shoved = (self.shoved + [self.target])[-10:]
                    self.set_local("party", 3, "히히 내려버렸다~ (메뉴: 창 돌려놔)")
                else:
                    self.set_local("happy", 2, "재밌다!")
                self.state, self.vy, self.vx = "fall", -8, self.dir * 3
        elif self.state == "hide":
            floor = b - self.FOOT
            edge = (l - self.W * 0.62) if self.dir < 0 else (r - self.W * 0.38)
            if self.prank_phase == "go":
                self.y = floor
                self.x += self.dir * 6
                if self.tick % 3 == 0:
                    self.step += 1
                if (self.dir < 0 and self.x <= edge) or (self.dir > 0 and self.x >= edge):
                    self.x = edge
                    self.dir = -self.dir  # peek back at the screen
                    self.prank_phase = "wait"
            elif now > self.state_until:
                self.state = "walk"
                self.x = max(l, min(r - self.W, self.x))
                self.say("아무도 안 찾네… 심심해", 2.5)

    # ----- physics -----

    def refresh_platforms(self):
        """Window tops to stand on: only the part of the top edge you can see. Windows come front first, so a
        window behind a full-screen or maximized one (or behind any other window) is not walked on."""
        plats, above = [], []
        for hwnd in app_windows():
            rect = window_rect(hwnd)
            if not rect:
                continue
            if not user32.IsZoomed(hwnd):
                wl, wt_, wr, wb = rect
                free = [(wl, wr)]
                for al, at, ar, ab in above:
                    if at < wt_ <= ab:  # this window in front hides part of the top edge
                        free = [piece for fl, fr in free
                                for piece in ((fl, min(fr, al)), (max(fl, ar), fr)) if piece[1] - piece[0] > 0]
                if free:
                    fl, fr = max(free, key=lambda f: f[1] - f[0])
                    if fr - fl >= max(80, self.W):
                        plats.append((hwnd, (fl, wt_, fr, wb)))
            ex = user32.GetWindowLongW(hwnd, -20)
            if not ex & 0xA0:  # tool windows and click-through overlays (a monitor app's see-through layer) hide nothing
                above.append(rect)
        self.platforms = plats

    def loop(self):
        if not getattr(self, "alive", True):
            return
        # a resting pet does three frames at a time: the same ticks, a third of the wake-ups
        main = self.friend_of or self
        calm = all(p.quiet() for p in main.group())
        self.quiet_frames = self.quiet_frames + 1 if calm else 0
        frames = 3 if self.quiet_frames > 30 else 1
        if self.friend_of is None:
            set_fine_timer(frames == 1)
        try:
            for _ in range(frames):
                self.step_world()
        except Exception as ex:  # keep the pet alive whatever happens
            print("tick failed:", ex, file=sys.stderr)
            self.tick_errors = getattr(self, "tick_errors", 0) + 1
            self.state = "fall"
        # keep an even beat: aim at the next frame's time, not "30 ms from now"
        now = time.perf_counter()
        self.next_frame += frames * FRAME_MS / 1000
        if self.next_frame < now - 0.1:  # fell far behind (sleep, a stall): start over
            self.next_frame = now
        self.root.after(max(1, round((self.next_frame - now) * 1000)), self.loop)

    def step_world(self):
        self.tick += 1
        now = time.time()
        if self.friend_of is None and self.tick % 2 == 0:
            self.poll_hotkey()
        if self.friend_of is None and self.tick % 3 == 0:
            self.poll_tray()
            self.poll_update(now)
        if self.tick % 15 == 0:
            self.check_hiding(now)
        if self.hidden_by:
            if self.friend_of is None:
                self.check_clock(now)  # timers and reminders keep going while it hides
            return
        l, t, r, b = self.area()
        floor = b - self.FOOT
        if self.tick % 15 == 0:
            self.read_state()
        if self.tick % 17 == 0:
            self.refresh_platforms()
        if self.friend_of is None and self.tick % 60 == 30:
            self.remember_items()
        if self.tick % 1000 == 0 and self.skin_name and self.skin                 and skin_look(self.skin_name)[:-4] != self.skin["look"]:
            self.set_skin(self.skin_name, quiet=True)
            when = self.skin["look"].rsplit("@", 1)[-1]
            self.set_local("star", 3, {"아침": "아침이다! 까망이로 변신", "점심": "점심이다! 갈색으로 변신",
                                       "저녁": "저녁이다! 하양이로 변신"}.get(when, "변신!"))
        if self.closet is not None:
            self.tend_closet(now)
        if self.house is not None:
            self.tend_house(now)
        for item in list(self.items):
            if item.alive:
                item.step(*area_at(item.x + item.size / 2, item.y + item.size / 2))
            else:
                self.items.remove(item)
        if self.friend_of is None:
            self.check_clock(now)
            if self.meet_at and now > self.meet_at and self.tick % 15 == 0:
                if self.start_meetup(first_time=True):
                    self.meet_at = None
                elif now > self.meet_at + 60:
                    self.meet_at = None  # they never got free together
            free = []
            if self.friends and now > self.next_tag and self.tick % 10 == 0 and not self.dnd():
                free = [p for p in self.group() if p.free() and p.platform is None and p.mood() == "idle"]
            if len(free) >= 2:
                self.next_tag = now + random.uniform(20, 45) / (1 + 0.25 * (len(self.group()) - 2))
                hour = time.localtime().tm_hour
                if hour >= 23 or hour < 5 or now - self.last_touch > 1800:
                    kinds = ["nap", "nap", "chat", "boop"]
                else:
                    kinds = ["tag", "tag", "boop", "chat", "chat", "dance", "leap", "fight", "meetup"]
                a, b = random.sample(free, 2)
                pal = a.pal(among=free)
                if pal and pal[1] == "단짝" and random.random() < 0.6:
                    b = pal[0]  # best friends find each other
                status = self.pair_of(a, b)
                kinds += a.trait("plays", []) * 2  # what this one likes best
                if status == "라이벌":
                    kinds += ["fight", "fight", "tag"]
                elif status == "단짝":
                    kinds = [k for k in kinds if k != "fight"] + ["boop", "chat", "dance"]
                if a.trait("peace") and random.random() < 0.8:
                    kinds = [k for k in kinds if k != "fight"] or ["chat"]
                kind = random.choice(kinds)
                if kind == "meetup":
                    self.start_meetup()
                else:
                    self.start_play(kind, a, partner=b)
        if (self.friend_of is None and not self.dnd() and now - self.last_touch > self.trait("lonely", 600) and now > self.next_lonely
                and self.state == "walk" and not self.goal and self.mood() == "idle" and not self.focus_until):
            self.next_lonely = now + self.trait("lonely", 600)
            self.set_local("cry", 4, random.choice(self.trait("alone") or ["심심해… 놀아줘", "나 여기 있어요…", "훌쩍…"]))
        if (self.pranks_on.get() and now > self.next_prank and self.state == "walk"
                and not self.goal and not self.focus_until and not self.dnd() and self.mood() not in ("sleepy",)):
            self.next_prank = now + random.uniform(*PRANK_EVERY)
            self.start_prank()

        if self.state in ("chase", "bite", "shove", "stomp", "hide"):
            self.run_prank(now)
        elif self.state in ("dress", "home", "trip"):
            pass  # changing in the wardrobe, asleep in the house, out for a walk: out of sight
        elif self.state == "rush":
            self.run_rush(now)
        elif self.state == "follow":
            cx, cy = cursor()
            tx, ty = cx - self.W / 2, cy + 10
            far = math.hypot(tx - self.x, ty - self.y)
            # the farther behind, the faster it runs, so a moving cursor can be caught
            if self.fly_to(tx, ty, min(60, max(18, far * 0.2))):
                self.state = "fall"
                self.set_local("happy", 2, "도착!")
            elif now > self.state_until:
                self.state = "fall"
                self.set_local("meh", 2.5, "헥헥… 너무 빨라요, 못 따라가겠어요")
        elif self.state == "fall":
            prev_foot = self.y + self.FOOT
            bird = FLAPPERS.get(self.skin_name) if self.skin and self.dress is None else None
            if bird:  # a bird flaps its wings on the way down
                near = floor - self.y < 90  # the last bit: the duck slows right down, the chicken a little
                cap = bird["soft"] if near else bird["cap"]
                self.vy = min(self.vy + GRAVITY * bird["gravity"], cap) if self.vy > -2 else self.vy + GRAVITY
                self.vx *= 0.97
                if self.vy > 1 and floor - self.y > 40:
                    if not getattr(self, "flapping", False) and floor - self.y > 160:
                        self.flapping = True
                        self.say(self.line("flap", ["파닥파닥~"]), 1.5)
                    self.flap_wings(bird)
                else:
                    self.fold_wings()
            else:
                self.vy = min(self.vy + GRAVITY, 40)
            self.x += self.vx
            self.y += self.vy
            if self.x < l:
                self.x, self.vx = l, abs(self.vx) * 0.7
            if self.x > r - self.W:
                self.x, self.vx = r - self.W, -abs(self.vx) * 0.7
            if self.y < t - self.H:
                self.y, self.vy = t - self.H, max(self.vy, 0)
            # land on a window's top edge
            if self.vy > 0 and self.dress is None:  # on the way to the wardrobe: straight down to it
                cx = self.x + self.W / 2
                for hwnd, (wl, wt_, wr, wb) in self.platforms:
                    if wl + 10 < cx < wr - 10 and prev_foot <= wt_ <= self.y + self.FOOT and wt_ > t + 20:
                        self.y = wt_ - self.FOOT
                        self.land(hwnd)
                        break
            if self.state == "fall" and self.y >= floor:
                self.y = floor
                self.land(None)
        elif self.state == "rest":
            self.stick_to_platform(floor)
            if now > self.state_until:
                self.state = "walk"
        elif self.state == "eat":
            self.stick_to_platform(floor)
            if now > self.state_until:
                self.state = "walk"
                if self.trait("sleepy_after_meal"):
                    self.set_local("sleepy", 6, random.choice(["배부르니까 졸려…", "꿀꿀… 음냐…"]))
                    self.pause = max(self.pause, 200)
                elif self.bear_can("pat"):  # full up: the bear pats its belly, 통통
                    self.act_t0 = now
                    self.pause = max(self.pause, 40)
                    self.set_local("pat", 2.4, random.choice(["배부르다~ 통통", "통통! 배가 빵빵해", "잘 먹었다~ 통통"]))
                else:
                    self.set_local("happy", 2.5, random.choice(self.trait("ate") or ["꿀맛!", "배부르다~", "또 줘!", "맛있었어요!"]))
        elif self.state == "walk":
            self.stick_to_platform(floor)
            if self.state != "walk":
                pass
            elif self.exit_dir:
                self.walk_off(l, r)
            elif self.visitor is not None:
                self.run_visit(now, l, r)
            elif self.trip is not None:
                self.run_trip(now, l, r)
            elif self.home is not None:
                self.run_home(now, l, r)
            elif self.dress is not None:
                self.run_dress(now, l, r)
            elif self.goal:
                self.seek_goal(now, l, r, b)
                if self.state == "walk" and self.goal is not None:
                    self.spread_out(l, r)
            elif self.sulk is not None:
                self.run_sulk(now, l, r)
            elif self.play is not None:
                self.run_play(now, l, r)
            elif self.tag_target is not None:
                self.do_tag(now, l, r)
            elif now < self.flee_until:
                self.flee(now, l, r)
            else:
                pace = PACE.get(self.mood(), 0) * self.trait("speed", 1)
                main = self.friend_of or self
                if main.weather and main.weather[0] == "hot":
                    pace *= 0.7  # too hot to hurry
                if getattr(self, "sneak", None) is not None:
                    self.run_sneak(now, l, r)
                elif now < self.slide_until:
                    self.x += self.dir * 6.5
                    self.walk_edges(l, r)
                elif self.pause > 0:
                    self.pause -= 1
                    if self.mood() in ("star", "party") and self.partying() or self.mood() == "star":
                        if self.pause % 45 == 0 and self.partying():
                            self.hop(-7)
                        if self.pause % 14 == 0:
                            self.dir = -self.dir  # dancing
                    elif self.pause % 20 == 0:
                        mx, my = cursor()
                        if abs(mx - self.x - self.W / 2) < 400 and abs(my - self.y) < 300:
                            self.dir = 1 if mx > self.x + self.W / 2 else -1  # look at the cursor
                        elif random.random() < 0.5:
                            self.dir = -self.dir  # look around
                elif pace:
                    for o in self.others():
                        if (o.state == "walk" and o.play is None and abs((o.x + o.W / 2) - (self.x + self.W / 2))
                                < (self.W + o.W) / 4 and self.tick % 10 == 0):
                            self.dir = 1 if self.x + self.W / 2 >= o.x + o.W / 2 else -1  # step apart
                    if random.random() < 0.006 * self.trait("talk", 1):
                        self.pause = random.randint(40, 120)
                        if random.random() < 0.45 and not self.dnd():
                            self.antic()
                    elif random.random() < 0.004:
                        self.dir = -self.dir
                    if self.in_the_way(self.dir * pace) is None:
                        self.x += self.dir * pace
                    elif random.random() < 0.05:
                        self.dir = -self.dir  # someone is there: turn around
                    if self.tick % 6 == 0:
                        self.step += 1
                    self.walk_edges(l, r)
                if self.state == "walk":
                    self.spread_out(l, r)
        elif self.state == "climb":
            self.y -= 2.5
            if self.tick % 5 == 0:
                self.step += 1
            if self.y <= self.climb_to:
                self.state = "hang"
                self.state_until = now + random.uniform(1.5, 3.5)
                self.say(random.choice(["높다~!", "여기 경치 좋다", "떨어질 것 같아…"]), 2)
        elif self.state == "hang":
            if now > self.state_until:
                self.state = "fall"
                self.vx = -self.dir * 5
                self.vy = -4
                self.dir = -self.dir
                self.say("뛰어내린다~!", 1.5)

        self.draw()
        at = (self.W, self.H, int(self.x), int(self.y))
        if at != self.win_at:  # move the window only when it moved
            self.root.geometry(f"{self.W}x{self.H}+{at[2]}+{at[3]}" if self.win_at is None or self.win_at[:2] != at[:2]
                               else f"+{at[2]}+{at[3]}")
            self.win_at = at
        if now < self.bubble_until:
            self.place_bubble()
        elif self.bubble_at is not None:  # hide it once, not every frame
            self.bubble.withdraw()
            self.bubble_at = None

    def land(self, hwnd):
        self.fold_wings()
        if getattr(self, "flapping", False):
            self.flapping = False
            if self.skin_name == "닭.png":
                self.set_local("meh", 2.5, self.line("softland", ["휴…"]))
            else:
                self.bob = (time.time() + 0.35, 4, SKIN_ZOOM)
                self.set_local("happy", 2, self.line("softland", ["사뿐~"]))
        if self.local_mood == "stretch" and self.skin_name == "개구리.png":  # its own jump: squash on landing, no bounce
            self.vy = min(self.vy, 8)
            self.act_t0 = time.time()
            self.set_local("land", 0.3)
        cross = self.local_mood == "angry" and time.time() < self.local_until
        name = self.skin_name[:-4] if self.skin_name else ""
        if name == "토끼" and self.vy > 7:  # boing, boing, boing
            self.vy *= -0.6
            self.vx *= 0.8
            if not cross and self.vy < -9:
                self.set_local("happy", 1.5, random.choice(["보잉~", "통통!", "뿅!"]))
            return
        if name == "고양이" and self.vy > 14:  # always on its feet, light as anything
            self.bob = (time.time() + 0.35, 4, SKIN_ZOOM)  # a little crouch to soak it up
            if not cross:
                self.set_local("happy", 1.8, self.line("land", ["사뿐~", "착지 성공!"]))
            self.vy = 1
        if self.vy > 14:
            self.vy *= -0.45
            self.vx *= 0.7
            if self.grumpy and not cross:
                self.set_local("angry", 3.5, self.grumpy)
            elif not cross:
                self.set_local("dizzy", 2.5, self.line("dizzy", ["어지러워…", "아야야…", "별이 보여…"]))
            return
        grumpy = self.grumpy
        if self.grumpy:
            if not cross:
                self.set_local("angry", 3.5, self.grumpy)
            self.grumpy = None
        self.vy, self.vx = 0, 0
        self.state = "rest"
        self.state_until = time.time() + 0.5
        self.platform = hwnd
        thrown = self.throws[-1] if self.throws else None
        if (name == "토끼" and not cross and not grumpy and thrown and time.time() - thrown < 8
                and getattr(self, "covered_throw", None) != thrown):  # that was scary: ears over the eyes
            self.covered_throw = thrown
            self.bunny_cover()
        if hwnd and random.random() < 0.3:
            self.say(random.choice(["여기 올라왔다!", "창문 위 산책~", "높은 데 좋아"]), 2)

    def stick_to_platform(self, floor):
        if self.platform is None:
            self.y = floor
            return
        rect = window_rect(self.platform) if user32.IsWindow(self.platform) else None
        if (rect is None or user32.IsIconic(self.platform) or not user32.IsWindowVisible(self.platform)
                or user32.IsZoomed(self.platform)):
            self.platform, self.state, self.vy = None, "fall", 0
            self.say("어? 바닥이 사라졌어!", 1.5)
            return
        wl, wt_, wr, wb = rect
        seen = dict(self.platforms)
        if self.platform not in seen and self.tick % 17 == 1:  # something came in front of it (a full-screen app)
            self.platform, self.state, self.vy = None, "fall", 0
            self.say(random.choice(["앗, 창문이 가려졌어!", "어? 앞이 깜깜해졌어"]), 1.5)
            return
        if self.platform in seen:  # stand only on the part you can see
            fl, _, fr, _ = seen[self.platform]
            wl, wr = max(wl, fl), min(wr, fr)
        self.y = wt_ - self.FOOT  # ride the window when it moves
        cx = self.x + self.W / 2
        if cx < wl or cx > wr:  # walked off the edge
            self.platform, self.state = None, "fall"
            self.vx, self.vy = self.dir * 2, -3

    def walk_edges(self, l, r):
        if self.x <= l or self.x >= r - self.W:
            self.x = max(l, min(r - self.W, self.x))
            if self.platform is None and not self.dnd() and random.random() < 0.35:
                _, t, _, b = self.where()
                self.state = "climb"
                self.climb_to = random.uniform(t + 40, b - self.FOOT - 200)
            else:
                self.dir = -self.dir

    def draw(self):
        penguin_flap = self.skin_name == "펭귄.png" and self.skin and (
            self.state == "held" or (time.time() < getattr(self, "flippers_until", 0) and self.state in ("walk", "rest")))
        if penguin_flap:
            self.flap_wings(dict(PENGUIN_FLIPPERS, beat=1 if self.state == "held" else 2))
        elif getattr(self, "wings", None) and (self.state != "fall" or self.skin_name not in FLAPPERS):  # wings away
            self.fold_wings()
        mood = self.mood()
        arms_up = self.state in ("held", "climb", "hang", "follow") or mood == "party"
        dangling = self.state in ("held", "hang", "chase", "follow")
        blink = (self.tick % 120) < 4
        hop = mood in ("happy", "party", "love", "star") and (self.tick // 8) % 2 == 0 and self.state == "walk"
        dy = -1 if hop else 0
        flip = self.dir < 0
        if not self.skin:
            self.canvas.delete("all")
            self.last_drawn = None
        if self.skin:
            look = "held" if self.state == "held" and "held" in self.skin["moods"] else mood
            straining = bool(getattr(self, "wings", None)) and self.skin_name == "닭.png"
            if self.skin_name == "펭귄.png" and self.state == "held" and "happy" in self.skin["moods"]:
                look = "happy"  # up in the sky: so happy
            if straining:
                look = "idle"  # its own face goes on top: squeezed eyes, sweat
            pic = self.skin["moods"].get(look)
            frames = (pic or self.skin)["left" if flip else "right"]
            devil = self.skin_name == "데빌.png"
            sneaking = devil and getattr(self, "sneak", None) is not None and self.state == "walk"
            if sneaking and (self.goal or self.play or self.dress or self.sulk or self.tag_target or self.exit_dir
                             or self.visitor is not None or self.trip is not None or self.home is not None):
                self.sneak, sneaking = None, False  # something else came up
            if devil and pic is None and self.state in ("walk", "rest"):
                alt = "sneak" if sneaking else self.devil_glance()
                if alt in self.skin.get("alts", {}):
                    frames = self.skin["alts"][alt]["left" if flip else "right"]
            walking = sneaking or self.state == "walk" and (self.goal is not None or self.tag_target is not None
                                                or (self.play is not None and self.play["phase"] == "go")
                                                or (self.sulk is not None and getattr(self, "sulk_walking", False))
                                                or (self.dress is not None and getattr(self, "dress_walking", False))
                                                or self.exit_dir
                                                or time.time() < self.flee_until
                                                or (self.pause == 0 and PACE.get(mood, 0)))
            moving = (walking or self.state in ("chase", "bite", "follow", "climb", "hide", "rush")) and len(frames) > 1
            fi = 1 + self.step % (len(frames) - 1) if moving else 0
            if look == "eat" and pic:
                fi = (self.tick // 6) % len(frames)  # chewing
            acting = pic is not None and look in self.skin.get("acts", ())
            if acting:  # once through, then hold the last picture (or round and round)
                n = int((time.time() - getattr(self, "act_t0", 0)) / (0.1 if look in self.skin.get("loops", ()) else 0.14))
                fi = n % len(frames) if look in self.skin.get("loops", ()) else min(len(frames) - 1, n)
            posing = (not moving and not acting and self.state in ("walk", "rest")
                      and look in self.skin.get("poses", {}))
            if posing:
                frames, fi = self.skin["poses"][look]["left" if flip else "right"], 0
            frame = frames[fi]
            if getattr(self, "wings", None) and self.skin_name in FLAPPERS:
                frame = self.wingless(frame, FLAPPERS[self.skin_name])  # the wings are out: none folded on the body
            if straining:
                frame = self.strain_face(frame, flip, (self.tick // 3) % 2)
            chewing = look == "eat" and pic is not None  # its own pictures, not walking steps: nothing to follow
            if devil and self.outfit:
                frame = self.forkless(frame, flip)  # it holds its outfit's own tool (in the fitted clothes)
            lift = [] if acting or posing or chewing or sneaking else (self.skin.get("lift") or [])
            lift = lift[fi] * self.skin["zoom"] if fi < len(lift) else 0
            shift = [] if acting or posing or chewing or sneaking else (self.skin.get("shift") or [])
            shift = shift[fi] * self.skin["zoom"] if fi < len(shift) else 0
            bounce = 0
            if len(frames) == 1 and self.state == "walk" and PACE.get(mood, 0):
                bounce = -2 * SKIN_ZOOM if self.step % 2 else 0
            if hop:
                bounce -= 2 * SKIN_ZOOM
            if self.state in ("walk", "rest") and not moving and bounce == 0:
                bounce = -SKIN_ZOOM if (self.tick // 25) % 2 else 0  # breathing
            if self.state == "held":
                bounce = SKIN_ZOOM if (self.tick // 3) % 2 else -SKIN_ZOOM
            elif time.time() < self.bob[0] and (self.tick // self.bob[1]) % 2:
                bounce += self.bob[2]  # waddling, pecking, shivering
            cheeks = self.skin["cheeks"]
            if flip:
                cheeks = [(1 - cx, cy) for cx, cy in cheeks]
            marks = tuple(skin_marks(mood, self.tick, self.W, self.skin["h"], SKIN_TOP, bounce,
                                     cheeks, pic is not None))
            hat = None
            hx, hy = self.skin.get("head", (0.5, 0))
            hx, hy = (1 - hx if flip else hx) * self.W, SKIN_TOP + bounce + hy + 2 - lift
            main = self.friend_of or self
            if self.partying():
                hat = ("party", hx, hy, (self.tick // 14) % 2, self.hat)
            elif main.weather and main.weather[0] == "rain" and self.state in ("walk", "rest", "eat") and self.outfit != "우비":
                hat = ("umbrella", hx, hy, 0, None)
            elif main.event_cap and not (self.outfit and OUTFITS[self.outfit][0]):
                hat = (main.event_cap, hx, hy, (self.tick // 14) % 2 if main.event_cap == "party" else 0, self.hat)
            # most frames look exactly like the last one (resting, breathing between beats):
            # then leave the canvas alone instead of clearing and drawing it again
            swish = (self.skin_name == "고양이.png" and self.state in ("walk", "rest") and not acting and not posing
                     and not chewing and look != "held" and self.visitor is None and self.trip is None
                     and self.home is None and not self.exit_dir and self.has_tail(frame, flip))
            if swish:
                frame = self.tailless(frame, flip)
                self.swish_tail(flip, SKIN_TOP + bounce, (self.tick // 10) % 4)
            elif getattr(self, "tail_win", None):
                self.put_tail_away()
            if acting and look == "tongue" and self.skin_name == "개구리.png":
                self.frog_reach(flip, SKIN_TOP + bounce, fi)
            elif getattr(self, "reach_win", None):
                self.put_reach_away()
            side = None  # the devil: what is beside its frame (its tail, a wing, the top one fallen off)
            if devil and acting and look in self.skin.get("sides", {}):
                side = ("act", look, fi)
            elif (devil and self.state in ("walk", "rest") and not acting and not posing and look not in ("held", "sleepy")
                  and self.visitor is None and self.trip is None and self.home is None and not self.exit_dir):
                side = ("tail", (self.tick // 9) % 4, lift // self.skin["zoom"] + (-1 if sneaking else 0))
            if side:
                self.devil_side(side, flip, SKIN_TOP + bounce, frame)
            elif getattr(self, "side_win", None):
                self.put_side_away()
            steam = (self.tick // 4) % 3 if straining else None
            fish_t = time.time() - getattr(self, "fish_t0", -99)
            fish = int(fish_t / 0.11) if 0 <= fish_t < 0.11 * len(FISH_HIGH) and self.state in ("walk", "rest") else None
            if fish is not None:
                steam = (steam, fish)
            look_now = (id(frame), bounce, marks, hat, self.W, self.H, self.outfit, lift, shift, posing, steam, side)
            if look_now == getattr(self, "last_drawn", None):
                return
            self.last_drawn = look_now
            self.canvas.delete("all")
            self.canvas.create_image(0, SKIN_TOP + bounce, anchor="nw", image=frame)
            if side and side[0] == "tail":  # the wing on the near side, behind the body and what it holds
                z = self.skin["zoom"]
                for (x, y), colour in self.devil_cells(side, frame, flip)[1].items():
                    xx = (self.skin["w"] // z - 1 - x) if flip else x
                    self.canvas.create_rectangle(xx * z, SKIN_TOP + bounce + y * z, (xx + 1) * z,
                                                 SKIN_TOP + bounce + (y + 1) * z, fill=colour, width=0)
            if fish is not None:
                steam = steam[0]
                self.draw_fish(fish, flip, SKIN_TOP + bounce)
            if steam is not None:  # steam puffing off its hot head
                self.draw_steam(steam, flip, SKIN_TOP + bounce)
            if self.outfit and not posing and not (acting and look in self.skin.get("bare", ())):
                # curled up or rolling: the clothes would float where the head was
                z = self.skin["zoom"]
                # clothes drawn for this friend frame by frame follow its body themselves; else the shared ones
                col = 0 if (acting or posing or chewing or sneaking) else fi
                if acting and look in self.skin.get("fit_acts", {}):  # the devil's jab, its tool jabbing
                    col = self.skin["fit_acts"][look] + fi
                fitted = fitted_outfit(self.skin, self.outfit, col)
                # a move that covers the neck (the frog's puffed-up throat when it croaks): the neckwear waits
                covered = acting and look in self.skin.get("bare_body", ())
                for layer, pair in enumerate(fitted or outfit_images(self.skin, self.outfit)):
                    if pair and (layer or not hat or hat[0] not in ("party", "umbrella")) and not (layer and covered):
                        self.canvas.create_image(-OUTFIT_PAD * z, SKIN_TOP + bounce - OUTFIT_PAD * z
                                                 - (0 if fitted else (shift if layer else lift)) + (z if sneaking else 0),
                                                 anchor="nw",
                                                 image=pair[1 if flip else 0])
            for x, y, w, h, color in marks:
                self.canvas.create_rectangle(x, y, x + w, y + h, fill=color, width=0)
            if hat:
                self.draw_prop(*hat)
            return
        for x, y, w, h, color in body(self.step, arms_up, dangling) + face(mood, blink):
            if flip:
                x = GW - x - w
            self.rect(x, y + dy, w, h, color)
        for x, y, w, h, color in extras(mood, self.level, self.tick):
            self.rect(x, y + dy, w, h, color)

    def draw_prop(self, kind, cx, base, phase, colors):
        """Something on the head: a party hat, a santa hat, a witch hat, an umbrella."""
        if kind == "party":
            self.party_hat(cx, base)
            return
        u = 3

        def px(x, y, color, w=1, h=1):
            self.canvas.create_rectangle(cx + x * u - u / 2, base + y * u, cx + (x + w) * u - u / 2, base + (y + h) * u,
                                         fill=color, width=0)
        if kind == "santa":
            for j, (x0, w) in enumerate([(0, 2), (-1, 3), (-2, 4), (-2, 5), (-3, 6)]):
                px(x0, -6 + j, "#D7263D", w)
            px(-3, -1, "#FFFFFF", 7)
            px(2, -7, "#FFFFFF", 2, 2)
        elif kind == "witch":
            for j, (x0, w) in enumerate([(0, 1), (-1, 2), (-1, 3), (-2, 4), (-2, 5)]):
                px(x0, -7 + j, "#4B2E83", w)
            px(-2, -2, "#F29C38", 5)
            px(-5, -1, "#2A1B47", 11)
        elif kind == "umbrella":
            px(0, -5, "#5A4636", 1, 5)
            for j, (x0, w) in enumerate([(-1, 3), (-3, 7), (-4, 9)]):
                for i in range(w):
                    px(x0 + i, -8 + j, "#FFFFFF" if (x0 + i) % 3 == 0 and j else "#4FA3E0")

    def party_hat(self, cx, base):
        """A striped cone sitting on the head, with a pompom; leans with the beat."""
        u = 3  # screen pixels per hat pixel
        lean = u if (self.tick // 14) % 2 else -u
        main, stripe = self.hat if self.hat else HAT[0]
        rows = 6
        for j in range(rows):  # top row j=0 is the narrowest
            half = (j + 1) // 2 + (1 if j == rows - 1 else 0)
            y = base - (rows - j) * u
            x0 = cx - half * u - u / 2 + lean * (rows - j) / rows
            for i in range(2 * half + 1):
                col = stripe if (i + j) % 3 == 0 else main
                self.canvas.create_rectangle(x0 + i * u, y, x0 + (i + 1) * u, y + u, fill=col, width=0)
        top = base - rows * u - u
        self.canvas.create_rectangle(cx - u / 2 + lean - u / 2, top - u / 2, cx + u + lean - u / 2, top + u,
                                     fill="#FFFFFF", width=0)

    def rect(self, x, y, w, h, color):
        self.canvas.create_rectangle(x * S, y * S, (x + w) * S, (y + h) * S, fill=color, width=0)


if __name__ == "__main__":
    if WATCH_RUN:
        watch_update(int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "?")
    elif CONFETTI_RUN:
        root = tk.Tk()
        root.withdraw()
        Confetti(root, seconds=float(sys.argv[2]), around=float(sys.argv[3]),
                 around_y=float(sys.argv[4]) if len(sys.argv) > 4 else None)
        root.after(30000, root.destroy)  # never linger
        root.mainloop()
    else:
        drop_retired_skins()
        Pet().root.mainloop()
