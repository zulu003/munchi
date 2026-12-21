# The bunny's own moves: its quirk is sometimes 세수 (paws over the face, the ear licked), sometimes its own carrot
# (오물오물), sometimes a sound that makes it hide its eyes behind its ears; thrown, or 왁! from the devil, it hides
# behind its ears too (once per throw). Other friends: none of it.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None  # no Christmas/New Year party in the middle of the test
g["SETTINGS_FILE"] = "probe-bunny.json"; g["STATE_FILE"] = "probe-bunny-state.json"
json.dump({"skin": "토끼.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-bunny.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said, seen = [], [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.refresh_platforms = lambda: setattr(p, "platforms", [])
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
R = g["random"]; real_random = R.random
def rolls(*vals):
    it = iter(vals)
    R.random = lambda: next(it, 0.99)
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def watch():
    m = p.mood()
    if not seen or seen[-1] != m:
        seen.append(m)
    p.root.after(40, watch)
def calm():
    R.random = real_random
    p.state = "rest"; p.local_until = 0; p.local_mood = None; p.pause = 0; p.goal = None
def step1():
    p.platforms = []
    check("bunny has its moves", p.skin["acts"] == ["groom", "cover", "carrot"], p.skin["acts"])
    check("18 frames each", [len(p.skin["moods"][a]["right"]) for a in ("groom", "cover", "carrot")] == [18, 18, 18])
    check("frames are bunny-sized", all(f.width() == p.skin["right"][0].width() for a in ("groom", "cover", "carrot")
                                        for f in p.skin["moods"][a]["right"]))
    watch(); calm(); rolls(0.1); p.quirk("groom" if False else "bunny_hop"); R.random = real_random
    check("quirk: 세수", p.local_mood == "groom" and p.state == "rest", (p.local_mood, p.state))
    p.root.after(3200, step2)
def step2():
    check("세수 played and finished", "groom" in seen and seen[-1] != "groom", seen[-3:])
    calm(); said.clear(); rolls(0.5, 0.1); p.quirk("bunny_hop"); R.random = real_random
    check("quirk: 당근", p.local_mood == "carrot", p.local_mood)
    p.root.after(3000, step3)
def step3():
    check("당근: all gone", any("다 먹었" in t or "당근 최고" in t for t in said), said)
    calm(); said.clear(); rolls(0.5, 0.5, 0.1); p.quirk("bunny_hop"); R.random = real_random
    check("quirk: a sound, ears over the eyes", p.local_mood == "cover" and any("소리" in t or "뭐야" in t for t in said), (p.local_mood, said))
    p.root.after(2400, step4)
def step4():
    check("…then a peek", any(w in t for t in said for w in ("갔어", "빼꼼", "괜찮아")), said)
    calm(); rolls(0.5, 0.5, 0.5); p.quirk("bunny_hop"); R.random = real_random
    p.root.after(150, lambda: (check("quirk: or the old hop", p.state == "fall", p.state), step5()))
def step5():
    p.root.after(2500, step6)
def step6():
    calm(); p.throws = [time.time()]; p.state = "fall"; p.vy = 5; p.vx = 0
    p.land(None)
    check("thrown: hides behind its ears on landing", p.local_mood == "cover", p.local_mood)
    p.local_until = 0; p.local_mood = None; p.state = "fall"; p.vy = 5
    p.land(None)
    check("…once per throw", p.local_mood != "cover", p.local_mood)
    calm(); p.throws = [time.time()]; p.grumpy = "흥!"; p.state = "fall"; p.vy = 5
    p.land(None)
    check("too many throws: cross, not hiding", p.local_mood == "angry", p.local_mood)
    calm(); p.throws = []; p.call_friend("데빌.png")
    p.root.after(4000, step7)
def step7():
    o = [q for q in p.group() if q is not p][0]
    for q in (p, o):
        q.platforms = []; q.next_tag = 1e18; q.meet_at = 1e18; q.state = "rest"; q.goal = None; q.play = None
    o.x = p.x + 160; o.pause = 0; o.state = "walk"; p.pause = 10 ** 6
    seen.clear(); said.clear()
    real_o = o.say
    o.say = lambda text, *a, **k: (said.append(text), real_o(text, *a, **k))[1]
    o.devil_sneak(p)
    p.root.after(8000, step8)
def step8():
    check("왁! the devil got it", any(w in t for t in said for w in ("왁", "워")), said)
    check("왁!: the bunny hid behind its ears", "cover" in seen, seen)
    calm(); p.set_skin("펭귄.png", quiet=True)
    check("another friend: no bunny moves", not p.bunny_can("groom") and not p.bunny_cover())
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(70000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
