# 크리스마스 모자: each friend's own hat (12/20~26), on through every face, asleep, facing left, at every size, in
# clothes; no hat over clothes that have one, none in a slide; the party hat first; the bubble clear of the hat.
#   python probe_xmas_hat.py [desktop_pet.pyw] [그림을 남길 폴더 (canvas 그림, PIL 필요: 리눅스 xvfb에서만)]
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
if sys.platform != "win32":
    import ctypes
    from unittest.mock import MagicMock
    ctypes.windll, ctypes.WINFUNCTYPE, ctypes.WinError = MagicMock(), MagicMock(), OSError
    sys.modules["winreg"] = sys.modules["winsound"] = MagicMock()
import tkinter as tk
PET = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
OUT = sys.argv[2] if len(sys.argv) > 2 else None
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-xmas.json"; g["STATE_FILE"] = "probe-xmas-state.json"
if os.environ.get("MUNCHI_SKINS"):
    g["SKIN_DIR"] = os.environ["MUNCHI_SKINS"]
ok = []
def check(n, c, extra=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, extra if not c else "")
event = g["season_today"](time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1)))
check("12/23 is Christmas time", event and event["cap"] == "santa")
check("12/27 is not", not g["season_today"](time.mktime((2026, 12, 27, 12, 0, 0, 0, 0, -1))))
check("no unknown clothes in HEADWEAR", g["HEADWEAR"] <= set(g["OUTFITS"]), g["HEADWEAR"] - set(g["OUTFITS"]))

root = tk.Tk()
root.geometry("400x300+0+0")
class Stub:  # just enough of a Pet for draw()
    def __getattr__(self, k):
        if k.startswith("__"): raise AttributeError(k)
        f = getattr(g["Pet"], k)          # AttributeError when Pet has none: getattr(self, k, default) keeps working
        return f.__get__(self)
def stub(name, outfit=None, size="normal"):
    json.dump({"skin": name, "size": size}, open("probe-xmas.json", "w", encoding="utf-8"))
    p = Stub(); p.root = root
    look = g["dressed_look"](name, outfit) if outfit else None
    p.skin = g["load_skin_set"](look or name); p.skin_name, p.outfit = name, outfit
    p.W, p.H = p.skin["w"], p.skin["h"] + g["SKIN_TOP"]; p.FOOT = p.H
    p.canvas = tk.Canvas(root, width=p.W, height=p.H, bg="#D6E4EC", highlightthickness=0); p.canvas.pack()
    p.x = p.y = 0.0; p.vx = p.vy = 0; p.dir = 1; p.tick = 10; p.step = 0; p.state = "rest"; p.pause = 0
    p.goal = p.tag_target = p.play = p.sulk = p.dress = p.exit_dir = p.visitor = p.trip = p.home = p.friend_of = None
    p.flee_until = 0; p.bob = (0, 1, 0); p.weather = None; p.event_cap = "santa"; p.hat = None; p.last_drawn = None
    p.wings = p.tail_win = p.reach_win = None; p.platform = None; p.level = 1; p.flippers_until = 0; p.act_t0 = time.time()
    p.face = "idle"; p.mood = lambda: p.face; p.partying = lambda: False
    p.swish_tail = lambda *a: None; p.put_tail_away = lambda: None; p.flap_wings = lambda *a: None; p.fold_wings = lambda: None
    p.props = []
    real = g["Pet"].draw_prop
    p.draw_prop = lambda *a: (p.props.append(a), real(p, *a))[1]
    return p
def drawn(p, **k):
    for a, v in k.items(): setattr(p, a, v)
    p.props.clear(); p.last_drawn = None; p.draw()
    return [a[0] for a in p.props]
pics = []
def snap(p, label):
    if OUT:
        root.update()
        f = os.path.join(OUT, f"{len(pics):03}.png")
        os.system(f"import -window {p.canvas.winfo_id()} '{f}'"); pics.append((label, f))
NAMES = [f + ".png" for f in g["XMAS_HATS"]]
try:
    for name in NAMES:
        r = name[:-4]
        p = stub(name)
        check(f"{r}: its hat", drawn(p) == ["xmas"] and p.hat_on); snap(p, r)
        for face in sorted(p.skin["moods"]):
            acting = face in p.skin["acts"]
            pose = p.skin["poses_of"].get(face)
            want = [] if g["XMAS_MOVES"].get((r, pose or (face if acting else None)), 1) is None else ["xmas"]
            got = drawn(p, face=face, act_t0=time.time())
            if got != want: check(f"{r} {face}", False, got)
            if acting or pose or face == "held": snap(p, f"{r} {face}")
        p.face = "idle"
        for d in (1, -1):
            for step in range(4):
                got = drawn(p, dir=d, state="chase", step=step)
                if got != ["xmas"]: check(f"{r} walking", False, got)
                if step == 1: snap(p, f"{r} walk {d}")
        p.state = "rest"
        z = p.skin["zoom"]
        check(f"{r}: hat inside the window", g["SKIN_TOP"] + (g["XMAS_HATS"][r][1] - 1) * z >= 0)
        check(f"{r}: party hat first", drawn(p, partying=lambda: True) == ["party"]); p.partying = lambda: False
        check(f"{r}: umbrella in the rain", drawn(p, weather=("rain", 0)) == ["umbrella"]); p.weather = None
        check(f"{r}: no hat after Christmas", drawn(p, event_cap="") == [] and not p.hat_on)
        p.canvas.destroy()
        for size in ("small", "big"):
            p = stub(name, size=size); z = p.skin["zoom"]
            check(f"{r} {size}: hat fits", drawn(p) == ["xmas"] and g["SKIN_TOP"] + (g["XMAS_HATS"][r][1] - 1) * z >= 0,
                  g["SKIN_TOP"] + (g["XMAS_HATS"][r][1] - 1) * z)
            if size == "big": snap(p, f"{r} big")
            p.canvas.destroy()
        for key in g["OUTFITS"]:
            if g["outfit_owner"](key) != r: continue
            p = stub(name, key)
            want = [] if key in g["HEADWEAR"] else ["xmas"]
            check(f"{r} in {key}: {'its own headwear only' if not want else 'with the hat'}", drawn(p) == want, p.props)
            snap(p, f"{r} {key}"); p.canvas.destroy()
except Exception:
    check("no errors", False); traceback.print_exc()
print("passed", sum(ok), "/", len(ok))
if OUT: json.dump(pics, open(os.path.join(OUT, "pics.json"), "w"))
root.destroy()
for f in ("probe-xmas.json", "probe-xmas-state.json"):
    if os.path.exists(f): os.remove(f)
