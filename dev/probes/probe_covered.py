# A window hidden behind a full-screen (or any other) window is not walked on; only the part you can see is.
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-cov.json"; g["STATE_FILE"] = "probe-cov-state.json"
json.dump({"surprises": False, "guide_seen": True, "guide_done": True}, open("probe-cov.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False)
results = []
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def setup(wins):  # front first: (hwnd, rect)
    rects = dict(wins)
    g["app_windows"] = lambda: [h for h, _ in wins]
    g["window_rect"] = lambda h: rects.get(h)
    p.refresh_platforms()
    return dict(p.platforms)
browser = (11, (300, 400, 1300, 1100))
full = (12, (0, 0, 1920, 1080))           # a full-screen app in front
check("alone, the browser top is a platform", 11 in setup([browser]))
check("behind a full-screen app it is not", 11 not in setup([full, browser]))
half = (13, (0, 200, 800, 900))            # a window covering the left part of the browser's top
got = setup([half, browser])
check("half hidden: only the part you can see", got.get(11, (0,))[0] == 800, got.get(11))
small = (14, (1200, 380, 1400, 700))       # one that sits on the right end
got = setup([half, small, browser])
check("hidden at both ends: the middle bit", got.get(11, (0, 0, 0))[0:3:2] == (800, 1200), got.get(11))
below = (15, (300, 600, 1300, 1000))       # in front but lower: the top edge is still in sight
check("a window lower down does not hide it", setup([below, browser]).get(11) == browser[1])
print("passed", sum(results), "/", len(results)); p.quit()
