# The new bear: honey from the snack = its honey pot (paw in, lick lick), full up = a belly pat, and its quirk
# sometimes a big stretch-and-yawn. Other snacks: plain chewing, then the pat. Another friend: none of it.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-bear.json"; g["STATE_FILE"] = "probe-bear-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-bear.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said, seen = [], [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.refresh_platforms = lambda: setattr(p, "platforms", [])  # on the floor only: no hopping onto windows
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def watch():
    m = (p.mood(), p.state)
    if not seen or seen[-1] != m:
        seen.append(m)
    p.root.after(40, watch)
def feed(kind):
    seen.clear()
    item = p.drop_item(kind, 30)
    item.x = p.x + p.W / 2 - item.size / 2 + p.dir * 20
    item.place()
    p.goal, p.goal_until = item, time.time() + 30
    if p.state == "rest":
        p.state = "walk"
def step1():
    p.platforms = []
    check("bear has its moves", all(a in p.skin["acts"] for a in ("honey", "pat", "yawn")), p.skin["acts"])
    check("honey 20 frames, pat 16, yawn 24", [len(p.skin["moods"][a]["right"]) for a in ("honey", "pat", "yawn")] == [20, 16, 24])
    watch(); feed("honey")
    p.root.after(12000, step2)
def step2():
    check("honey: the honey pot while eating", ("honey", "eat") in seen, seen[:8])
    upto = next((i for i, m in enumerate(seen) if m[0] == "pat"), len(seen))  # (later on it may find another snack)
    check("honey: no plain chewing face", ("eat", "eat") not in seen[:upto], seen[:upto])
    check("full up: belly pat after", any(m[0] == "pat" for m in seen), seen[-4:])
    check("says something sweet", any("꿀" in t or "츄릅" in t for t in said), said[-3:])
    p.local_until = 0
    feed("cookie")
    p.root.after(12000, step3)
def step3():
    check("cookie: plain chewing", ("eat", "eat") in seen and not any(m[0] == "honey" for m in seen), seen[:6])
    check("cookie: belly pat after too", any(m[0] == "pat" for m in seen))
    p.state = "rest"; p.local_until = 0
    real = g["random"].random
    g["random"].random = lambda: 0.1
    p.quirk("sniff")
    g["random"].random = real
    check("quirk: stretch-and-yawn", p.local_mood == "yawn" and "yawn" in p.skin["bare"], p.local_mood)
    p.root.after(4000, step4)
def step4():
    p.local_until = 0
    g["random"].random = lambda: 0.9
    p.quirk("sniff")
    g["random"].random = __import__("random").Random().random
    check("quirk: or sniffing for honey", p.local_mood == "star", p.local_mood)
    p.set_skin("토끼.png", quiet=True)
    check("another friend: no bear moves", not p.bear_can("honey") and not p.bear_can("pat"))
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(60000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
