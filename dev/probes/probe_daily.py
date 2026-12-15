# Today's play (only playing, no focus/timers), one party at a time, several new outfits at once, meetup book.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-daily.json"; g["STATE_FILE"] = "probe-daily-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-daily.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, results, said, parties = [], [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
settings = lambda: json.load(open("probe-daily.json", encoding="utf-8"))
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def go():
    try:
        steps()
    except Exception:
        errs.append(traceback.format_exc())
    p.root.after(9000, later)
def steps():
    d = p.daily_today()
    check("three for today", len(d["list"]) == 3 and len({k for k, *_ in d["list"]}) == 3)
    check("only playing: no focus or timer", all(k in g["DAILY_PLAY"] for k, *_ in d["list"]) and not any(w in "".join(v[0] for v in g["DAILY_PLAY"].values()) for w in ("집중", "타이머", "공부")))
    check("same three all day", p.daily_today()["list"] == d["list"])
    p.show_daily(); check("can see it", any("오늘 같이 하고 싶은" in t for t in said))
    check("talk: 오늘의 놀이", g["parse_command"]("오늘의 놀이")[0] == "daily" if "parse_command" in g else True)
    # do them: force a known three
    d = {"date": time.strftime("%Y-%m-%d"), "list": [["pat", 2, 0], ["ball", 1, 0], ["dance", 1, 0]], "done": False, "told": True}
    json.dump({**settings(), "daily_play": d}, open("probe-daily.json", "w", encoding="utf-8"))
    xp0 = settings().get("desk_xp", 0)
    p.last_bond = 0; p.pat()
    check("one pat of two", settings()["daily_play"]["list"][0][2] == 1)
    p.last_bond = 0; p.pat()
    check("pat done, +15", settings()["daily_play"]["list"][0][2] == 2 and settings()["desk_xp"] >= xp0 + 15, settings()["desk_xp"] - xp0)
    p.play_ball()
    p.play_done("dance")
    check("all three: done", settings()["daily_play"]["done"])
    xp = settings()["desk_xp"]; p.play_done("ball")
    check("after done nothing more counts", settings()["desk_xp"] == xp)
    p.root.after(4000, part2)
def part2():
    try:
        steps2()
    except Exception:
        errs.append(traceback.format_exc())
def steps2():
    for q in p.group():
        q.party_until = 0
    # several level-ups at once: one party
    p.level = 1; p.party_until = 0
    calls = []
    real = p.start_party
    p.start_party = lambda c, s=15: (calls.append(c), real(c, s))
    p.refresh_level(); p.level = 1; p.refresh_level()
    p.root.after(1500, lambda: check("two level-ups, one party", len([c for c in calls if c.startswith("레벨")]) == 1, calls))
    p.root.after(1700, lambda: (p.start_party("또 파티!"), check("a party while partying only stretches it", p.party_until > time.time() and len(calls) == 2)))
    # outfits: several at once in one line
    s = settings(); s["outfits_opened"] = []; json.dump(s, open("probe-daily.json", "w", encoding="utf-8"))
    lines = []
    p.summon_closet = lambda want=None, surprise=False, only=None, line=None, everyone=False: lines.append(line)
    g["idle_seconds"] = lambda: 0
    p.level = 40; p.state = "walk"; p.closet = None; p.free = lambda: True
    p.check_unlocks()
    check("several new outfits in one line", lines and ("벌이 들어왔어요" in lines[0] or "새 옷이 들어왔어요" in lines[0]), lines)
    # meetup book: no total
    s = settings(); s["meetups_found"] = [g["MEETUPS"][0]["id"]]; json.dump(s, open("probe-daily.json", "w", encoding="utf-8"))
    said.clear(); p.show_meetups()
    check("meetup book shows only what was found", said and "/" not in said[-1] and "숨은" not in said[-1], said[-1:])
def later():
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(5000, go); p.root.after(50000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
