# Pets do not pile up on each other: snacks dropped with three friends around, then plain walking.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.environ.get("PET") or os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-apart.json"; g["STATE_FILE"] = "probe-apart-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-apart.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18; p.meet_at = 1e18
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
worst = {"snack": 0, "walk": 0}
phase = ["snack"]
def piled():
    """Ticks where two pets on the ground stand almost on top of each other (centres closer than a third of a body)."""
    pets = [q for q in p.group() if q.state in ("walk", "rest") and q.platform is None and q.play is None]  # sharing a bite: close on purpose
    for i, a in enumerate(pets):
        for b in pets[i + 1:]:
            if abs((a.x + a.W / 2) - (b.x + b.W / 2)) < min(a.W, b.W) / 3 and abs(a.y - b.y) < 12:
                return True
    return False
trace = []
def watch():
    if os.environ.get("DBG"):
        for n, it in enumerate(eaten):
            if it and it.alive:
                who = tuple(q.skin_name[:2] + ":" + q.state for q in p.group() if q.goal is it)
                if not trace or trace[-1][1:] != (n, who):
                    trace.append((round(time.time() - T0, 1), n, who))
    if piled():
        worst[phase[0]] += 1
        if os.environ.get("DBG"):
            print("   piled", round(time.time() - T0, 1), [(q.skin_name[:2], int(q.x), q.state, q.pause, bool(q.goal), q.play and q.play["kind"], q.partying()) for q in p.group()])
    p.root.after(40, watch)
T0 = time.time()
def go():
    for n in ("고양이.png", "오리.png", "펭귄.png"):
        p.call_friend(n)
    for q in p.group():
        q.platforms = []; q.next_tag = 1e18; q.meet_at = 1e18
    p.root.after(5000, drop)
eaten = []
def drop():
    for q in p.group():
        q.x = p.x  # everyone bunched together, the worst start
    for k in range(3):
        p.root.after(k * 9000, lambda: (p.snack(), eaten.append(p.goal)))
    p.root.after(40000, walk)
def walk():
    phase[0] = "walk"
    for q in p.group():
        q.goal = None; q.x = p.x; q.state = "walk"; q.pause = 0
    p.root.after(15000, done)
def done():
    for it in eaten:
        if it and it.alive:
            [print("   ", t) for t in trace if t[1] == eaten.index(it)]
            print("   left:", it.kind, int(it.x), int(it.y), it.resting, [(q.skin_name, int(q.x), q.state, q.goal is it, q.play and q.play["kind"]) for q in p.group()])
    print("   piled-up samples:", worst)
    check("snack rush: no pets piled up for long", worst["snack"] < 25, worst["snack"])
    check("walking about: they spread out", worst["walk"] < 25, worst["walk"])
    check("the snacks still got eaten", all(not it.alive for it in eaten if it), [it and it.alive for it in eaten])
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(3000, go); p.root.after(3000, watch); p.root.after(85000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
