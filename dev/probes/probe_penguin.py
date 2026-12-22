# The penguin: waddles (tipped walking pictures), flaps when petted, flaps hard and beams when lifted, tosses a fish.
# python probe_penguin.py [picture folder] -> pictures of the penguin window and its flippers only
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None  # no Christmas/New Year party in the middle of the test
g["SETTINGS_FILE"] = "probe-peng.json"; g["STATE_FILE"] = "probe-peng-state.json"
json.dump({"skin": "펭귄.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-peng.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
OUT = sys.argv[1] if len(sys.argv) > 1 else None
errs, results, said, fish_seen = [], [], [], set()
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def shot(name):
    if not OUT:
        return
    from PIL import ImageGrab
    p.draw(); p.root.update()
    z = p.skin["zoom"]
    ImageGrab.grab(bbox=(int(p.x - 6 * z), int(p.y), int(p.x + p.W + 6 * z), int(p.y + p.H)), all_screens=True).save(os.path.join(OUT, name + ".png"))
def step1():
    p.platforms = []
    from PIL import Image
    sheet = Image.open(os.path.join(g["SKIN_DIR"], "펭귄.png")).convert("RGBA")
    orig = Image.open(os.path.expanduser("~/.claude/munchi-repo/dev/v2/penguin_orig/펭귄.png")).convert("RGBA")
    check("walking pictures are tipped (standing one is not)", sheet.crop((0, 0, 19, 19)).tobytes() == orig.crop((0, 0, 19, 19)).tobytes()
          and sheet.crop((19, 0, 38, 19)).tobytes() != orig.crop((19, 0, 38, 19)).tobytes())
    g["heart_level"] = lambda h: 4
    p.pat()
    p.root.after(300, step2)
def step2():
    check("petted: flippers out", getattr(p, "wings", None) is not None)
    shot("peng-pat")
    p.root.after(3000, step3)
def step3():
    check("a little later: flippers away", getattr(p, "wings", None) is None)
    p.state = "held"
    p.on_drag_start = None
    p.root.after(400, step4)
def step4():
    check("lifted: flapping", getattr(p, "wings", None) is not None)
    check("lifted: the happy face", p.skin["moods"].get("happy") is not None)
    shot("peng-held")
    p.state, p.vy = "fall", 0
    p.root.after(3000, step5)
def step5():
    check("dropped and landed: flippers away", getattr(p, "wings", None) is None, p.state)
    p.state = "walk"; p.local_until = 0
    p.quirk("slide") if False else p.penguin_fish()
    watch_fish()
    p.root.after(900, lambda: shot("peng-fish"))
    p.root.after(3500, step6)
def watch_fish():
    t = time.time() - getattr(p, "fish_t0", -99)
    if t < 2:
        fish_seen.add(int(t / 0.11))
        p.root.after(60, watch_fish)
def step6():
    check("the fish went up and down", len(fish_seen) >= 8, sorted(fish_seen))
    check("gulp", any(w in t for t in said for w in ("꿀꺽", "냠")), said[-3:])
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(40000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
