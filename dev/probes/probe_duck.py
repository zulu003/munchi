# The duck flaps its wings and floats down at its ease; the chicken flaps hard and comes down faster; the bear falls as before.
# python probe_duck.py [picture folder] -> a picture of the duck with its wings out (that window and the wings only)
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None  # no Christmas/New Year party in the middle of the test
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
OUT = sys.argv[1] if len(sys.argv) > 1 else None
wings_seen = {}
def drop2(tag, then):
    drop(tag, then)
    def look():
        if getattr(p, "wings", None):
            wings_seen[tag] = True
            p.draw()
            fold = g["FLAPPERS"][p.skin_name]["fold"]
            frame = p.canvas.itemcget(p.canvas.find_all()[0], "image")
            img = p.root.nametowidget(".") and p.canvas.tk.call(frame, "data")
            pics = [p.canvas.tk.call(frame, "get", x * 3 + 1, y * 3 + 1) for y in range(10, 15) for x in range(5, 14)]
            folded = any(tuple(int(v) for v in (c if isinstance(c, tuple) else str(c).split()))[:3] == fold for c in pics)
            wings_seen[tag + " folded"] = wings_seen.get(tag + " folded", False) or folded
            if OUT and not os.path.exists(os.path.join(OUT, tag + "-wings.png")):
                from PIL import ImageGrab
                p.root.update()
                l = int(p.x - 30); t = int(p.y); r = int(p.x + p.W + 30); b = int(p.y + p.H + 10); p.draw(); p.root.update()
                ImageGrab.grab(bbox=(l, t, r, b), all_screens=True).save(os.path.join(OUT, tag + "-wings.png"))
        if p.state == "fall":
            p.root.after(200, look)
    p.root.after(600, look)
def go():
    drop2("duck", chicken)
def chicken():
    p.set_skin("닭.png") if hasattr(p, "set_skin") else None
    p.skin_name = "닭.png"
    drop2("chicken", bear)
def bear():
    p.skin_name = "곰돌이.png"
    drop("bear", done)
def done():
    print("   duck", round(times["duck"], 1), "s  chicken", round(times["chicken"], 1), "s  bear", round(times["bear"], 1), "s")
    check("the duck comes down much slower", times["duck"] > times["bear"] * 2.5)
    check("the chicken is quicker than the duck, slower than the bear", times["bear"] < times["chicken"] < times["duck"])
    check("both flap their wings", wings_seen.get("duck") and wings_seen.get("chicken"), wings_seen)
    check("no folded wing left on the body while flapping", not wings_seen.get("duck folded") and not wings_seen.get("chicken folded"), wings_seen)
    check("wings are put away after landing", getattr(p, "wings", None) is None)
    check("they say something about it", any(w in t for t in said for w in ("파닥", "날개")), said[:6])
    check("a soft landing line", any(w in t for t in said for w in ("사뿐", "착지", "바람", "살았다", "후들", "안 날")), said[-6:])
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, go); p.root.after(40000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
