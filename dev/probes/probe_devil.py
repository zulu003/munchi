# The devil: its own fitted clothes (skins/데빌_옷_*.png) are used, frame by frame, also while it jabs with its trident.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-devil.json"; g["STATE_FILE"] = "probe-devil-state.json"
json.dump({"skin": "데빌.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-devil.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
keys = [k for k in g["OUTFITS"] if k not in g.get("SECRET_OUTFITS", ()) and k != "디바"]
def step1():
    fitted = {k: g["fitted_outfit"](p.skin, k, 2) for k in keys}
    check("fitted clothes for every outfit", all(fitted.values()), [k for k, v in fitted.items() if not v])
    check("a column per walking frame", g["fitted_outfit"](p.skin, "겨울", 3) is not fitted["겨울"])
    p.outfit = "겨울"; p.state = "walk"
    p.root.after(1500, step2)
def step2():
    p.state = "rest"; p.quirk("poke")
    p.root.after(1500, step3)
def step3():
    check("jabbed in its clothes", p.outfit == "겨울")
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(30000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
