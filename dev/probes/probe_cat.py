# The cat: tail up and swishing while it walks or rests, a loaf now and then, kneading when petted.
# python probe_cat.py [picture folder] -> pictures of the cat window and its tail only
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None  # no Christmas/New Year party in the middle of the test
g["SETTINGS_FILE"] = "probe-cat.json"; g["STATE_FILE"] = "probe-cat-state.json"
json.dump({"skin": "고양이.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-cat.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
OUT = sys.argv[1] if len(sys.argv) > 1 else None
errs, results, said, beats = [], [], [], set()
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def shot(name):
    if not OUT:
        return
    from PIL import ImageGrab
    p.draw(); p.root.update()
    z = p.skin["zoom"]
    l, t = int(p.x - 6 * z), int(p.y)
    ImageGrab.grab(bbox=(l, t, int(p.x + p.W + 6 * z), int(p.y + p.H)), all_screens=True).save(os.path.join(OUT, name + ".png"))
def watch():
    if getattr(p, "tail_win", None):
        beats.add(p.tail_drawn)
    p.root.after(50, watch)
def step1():
    p.platforms = []
    check("the cat's new pictures load", "loaf" in p.skin["acts"] and "knead" in p.skin["acts"] and "knead" in p.skin["loops"])
    check("its tail is up, in its own window", getattr(p, "tail_win", None) is not None)
    check("and it swishes (several beats seen)", len({b[0] for b in beats if b}) >= 3, beats)
    shot("cat-tail")
    p.dir = -p.dir
    p.root.after(800, step1b)
def step1b():
    check("facing the other way, the tail follows", getattr(p, "tail_win", None) is not None and p.tail_drawn[1] == (p.dir < 0))
    shot("cat-tail-left")
    p.quirk("loaf")
    p.root.after(1200, step2)
def step2():
    check("loaf: sitting as a loaf", p.mood() == "loaf", p.mood())
    check("no tail window while it is a loaf", getattr(p, "tail_win", None) is None)
    check("says something cosy", any(w in t for t in said for w in ("식빵", "골골")), said[-2:])
    shot("cat-loaf")
    p.local_until = 0; p.pause = 0
    p.root.after(1000, step3)
def step3():
    import random
    random.seed(3)
    g["heart_level"] = lambda h: 4
    p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
    p.pat()
    p.root.after(500, step4)
def step4():
    check("petted: kneading", p.mood() == "knead", p.mood())
    shot("cat-knead")
    p.root.after(3500, step5)
def step5():
    check("after kneading, the tail is up again", getattr(p, "tail_win", None) is not None, p.mood())
    p.state = "held"; p.draw()
    check("held: no tail window", getattr(p, "tail_win", None) is None)
    p.state = "fall"
    p.root.after(2500, done)
def done():
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(1000, watch); p.root.after(5000, step1); p.root.after(40000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
