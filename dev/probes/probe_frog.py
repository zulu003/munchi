# The frog: catches a fly with its tongue (the far end in a window beside it), croaks with a puffed throat,
# squashes before its jump, stretches in the air, squashes on landing without a bounce.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-frog.json"; g["STATE_FILE"] = "probe-frog-state.json"
json.dump({"skin": "개구리.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-frog.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said, seen = [], [], [], {"reach": set(), "croak": set(), "moods": []}
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def watch():
    if getattr(p, "reach_win", None):
        seen["reach"].add(p.reach_drawn[0])
    if p.local_mood == "croak":
        seen["croak"].add(int((time.time() - p.act_t0) / 0.1) % 16)
    if not seen["moods"] or seen["moods"][-1] != (p.local_mood, p.state):
        seen["moods"].append((p.local_mood, p.state))
    p.root.after(40, watch)
def step1():
    p.platforms = []
    check("frog has its acts", all(a in p.skin["acts"] for a in ("tongue", "croak", "crouch", "stretch", "land")))
    p.state = "rest"; p.frog_tongue(); watch()
    p.root.after(4200, step2)
def step2():
    check("fly and tongue beside it", len(seen["reach"]) >= 10, sorted(seen["reach"]))
    check("window gone after", getattr(p, "reach_win", None) is None)
    check("gulp", any(w in t for t in said for w in ("냠", "꿀꺽")), said[-2:])
    p.frog_croak()
    p.root.after(3500, step3)
def step3():
    check("croak: throat puffing round and round", len(seen["croak"]) >= 12, len(seen["croak"]))
    seen["moods"].clear()
    p.state = "rest"; p.local_until = 0; p.frog_leap()
    p.root.after(4500, step4)
def step4():
    m = seen["moods"]
    order = [x for x in m if x[0] in ("crouch", "stretch", "land")]
    check("crouch -> stretch in the air -> land", [o[0] for o in order][:1] == ["crouch"]
          and ("stretch", "fall") in order and any(o[0] == "land" for o in order), order[:8])
    check("no dizzy bounce", not any(x[0] == "dizzy" for x in m))
    check("back on its feet", p.state not in ("fall", "held"), p.state)  # (it may have gone straight for a snack)
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(40000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
