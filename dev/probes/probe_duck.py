# The duck flaps its wings and comes down slowly; the bear falls as before.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-duck.json"; g["STATE_FILE"] = "probe-duck-state.json"
json.dump({"skin": "오리.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-duck.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said, times = [], [], [], {}
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.platforms = []
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def drop(tag, then):
    l, t, r, b = p.where()
    p.platforms = []
    p.x, p.y, p.vx, p.vy, p.state = (l + r) / 2, t + 20, 0, 0, "fall"
    start = time.time()
    def watch():
        if p.state != "fall":
            times[tag] = time.time() - start
            p.root.after(500, then)
        else:
            p.platforms = []
            p.root.after(30, watch)
    watch()
def go():
    drop("duck", bear)
def bear():
    p.skin_name = "곰돌이.png"
    drop("bear", done)
def done():
    print("   duck", round(times["duck"], 1), "s  bear", round(times["bear"], 1), "s")
    check("the duck comes down much slower", times["duck"] > times["bear"] * 2.5)
    check("it says it is flapping", any(w in t for t in said for w in ("파닥", "날개")), said[:3])
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, go); p.root.after(40000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
