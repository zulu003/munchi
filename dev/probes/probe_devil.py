# The devil (2026-12-16): fitted clothes with a tool of the outfit's own (the trident taken off), the jab with that
# tool; the tail and wings beside it; now and then one of the two looks the other way; 끙차… 털썩 (the top one
# falls off to the side, in a window of its own); 살금살금 왁! (tiptoeing up to a friend, who jumps).
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-devil.json"; g["STATE_FILE"] = "probe-devil-state.json"
json.dump({"skin": "데빌.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-devil.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said, seen = [], [], [], {"side": set(), "moods": [], "sneakx": [], "glance": set()}
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
keys = [k for k in g["OUTFITS"] if k not in g.get("SECRET_OUTFITS", ()) and k != "디바"]
def watch():
    if getattr(p, "side_win", None) and p.side_drawn:
        seen["side"].add(p.side_drawn[0][0])
    if not seen["moods"] or seen["moods"][-1] != p.local_mood:
        seen["moods"].append(p.local_mood)
    if getattr(p, "sneak", None):
        seen["sneakx"].append(p.x)
    if getattr(p, "glance", None):
        seen["glance"].add(p.glance[0])
    p.root.after(40, watch)
def step1():
    p.platforms = []
    sk = p.skin
    check("moves loaded", all(a in sk["acts"] for a in ("poke", "revolt", "boo")) and set(sk["alts"]) == {"glance_b", "glance_t", "sneak"}
          and "revolt" in sk["sides"], (sk["acts"], list(sk["alts"]), list(sk["sides"])))
    fitted = {k: g["fitted_outfit"](sk, k, 2) for k in keys}
    check("fitted clothes for every outfit", all(fitted.values()), [k for k, v in fitted.items() if not v])
    check("columns for the jab", g["fitted_outfit"](sk, "겨울", 7) is not g["fitted_outfit"](sk, "겨울", 2))
    fr = sk["right"][0]
    nf = p.forkless(fr, False)
    z = sk["zoom"]
    check("no trident with clothes on", not fr.transparency_get(17 * z + 1, 10 * z + 1) and nf.transparency_get(17 * z + 1, 10 * z + 1))
    p.state = "rest"; p.pause = 0; watch()
    p.root.after(1500, step2)
def step2():
    check("tail and wings beside it", "tail" in seen["side"], seen["side"])
    p.glance, p.glance_next = None, 0
    seen["glance"].add(p.devil_glance())
    p.root.after(1200, step3)
def step3():
    check("now and then one looks the other way", seen["glance"] & {"glance_b", "glance_t"}, seen["glance"])
    seen["moods"].clear(); seen["side"].clear()
    p.state = "rest"; p.devil_revolt()
    p.root.after(7000, step4)
def step4():
    check("끙차… 털썩: the top one off to the side", "revolt" in seen["moods"] and "act" in seen["side"], (seen["moods"][:4], seen["side"]))
    check("its sighs", any("휴" in t or "허리" in t or "자유" in t for t in said), said[-3:])
    p.call_friend("펭귄.png")
    p.root.after(4000, step5)
def step5():
    o = [q for q in p.group() if q is not p][0]
    for q in (p, o):
        q.platforms = []; q.next_tag = 1e18; q.meet_at = 1e18; q.state = "rest"; q.goal = None; q.play = None
    o.x = p.x + 160; o.pause = 10 ** 6
    seen["moods"].clear(); said.clear(); seen["sneakx"].clear()
    p.state = "walk"; p.pause = 0; p.devil_sneak(o)
    seen["friend"] = o
    real_o = o.say
    o.say = lambda text, *a, **k: (said.append(text), real_o(text, *a, **k))[1]
    p.root.after(8000, step6)
def step6():
    o = seen["friend"]
    xs = seen["sneakx"]
    check("살금살금: it crept up", len(xs) > 10 and abs(xs[-1] - xs[0]) > 40, (len(xs), xs[:1], xs[-1:]))
    check("왁!", "boo" in seen["moods"] and any(w in t for t in said for w in ("왁", "워")), (seen["moods"], said))
    check("the friend jumped", any(w in t for t in said for w in ("히익", "깜짝", "엄마")), said)
    p.outfit = "겨울"; p.state = "rest"; p.devil_revolt()
    p.root.after(1500, step7)
def step7():
    p.local_until = 0; p.quirk("poke")
    p.root.after(1500, step8)
def step8():
    check("still in its clothes", p.outfit == "겨울")
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(4000, step1); p.root.after(60000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
