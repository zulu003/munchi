# Desktop XP: the level grows on the desktop too (petting, snacks, play, focus, the first hello of a day),
# up to DESK_XP_DAILY a day, and adds to the XP from Claude Code.
import json, os, time, traceback
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-level.json"; g["STATE_FILE"] = "probe-level-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-level.json", "w", encoding="utf-8"))
if os.path.exists("probe-level-state.json"):
    os.remove("probe-level-state.json")
g["open_url"] = lambda u: True
parties = []
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
p.start_party = lambda cheer, seconds=15: parties.append(cheer)
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(name, ok, extra=""):
    results.append(ok); print("ok  " if ok else "FAIL", name, extra)
settings = lambda: json.load(open("probe-level.json", encoding="utf-8"))
def go():
    try:
        steps()
    except Exception:
        errs.append(traceback.format_exc())
    p.root.after(1200, done)
def steps():
    print("   on start (first hello of the day may already count):", settings().get("desk_xp"), "level", p.level)
    s = settings(); s.update(desk_xp=0, desk_xp_day={}, xp_hello=time.strftime("%Y-%m-%d"))
    json.dump(s, open("probe-level.json", "w", encoding="utf-8")); p.level = 1; p.refresh_level(cheer=False)
    check("no Claude Code: starts at level 1", p.level == 1, p.level)
    p.last_bond = 0; p.pat()
    check("petting gives 1 XP", settings().get("desk_xp") == 1, settings().get("desk_xp"))
    p.pat()
    check("petting again right away gives nothing more", settings().get("desk_xp") == 1)
    for _ in range(100):
        p.earn("snack")
    check("daily cap is 60", settings().get("desk_xp") == 60, settings().get("desk_xp"))
    check("level rose to 4 without Claude Code", p.level == 4, p.level)
    # next day: the cap starts over, focus counts 1 per 5 minutes
    s = settings(); s["desk_xp_day"]["date"] = "2000-01-01"; json.dump(s, open("probe-level.json", "w", encoding="utf-8"))
    p.focus_started = time.time() - 25 * 60; p.focus_until = time.time()
    p.log_focus(time.time())
    check("25 minutes of focus gives 5", settings().get("desk_xp") == 65, settings().get("desk_xp"))
    s = settings(); s["xp_hello"] = "2000-01-01"; json.dump(s, open("probe-level.json", "w", encoding="utf-8"))
    g["idle_seconds"] = lambda: 0
    p.daily_hello()
    check("first hello of the day gives 5", settings().get("desk_xp") == 70, settings().get("desk_xp"))
    p.earn("hello"); before = settings().get("desk_xp"); p.daily_hello()
    check("hello only once a day", settings().get("desk_xp") == before)
    # with Claude Code: both add up, and the first read does not throw a party
    n = len(parties)
    json.dump({"mood": "idle", "level": 24, "xp": 2256}, open("probe-level-state.json", "w", encoding="utf-8"))
    p.state_mtime = 0; p.read_state()
    total = 2256 + settings()["desk_xp"]
    check("Claude Code XP and desktop XP add up", p.level == g["level_of"](total), (p.level, total))
    check("first read of Claude Code XP: no party", len(parties) == n)
    p.run_command("레벨")
    check("'레벨' words are understood", all(g["parse_command"](w)[0] == "level" for w in ("레벨", "레벨 몇이야", "몇 레벨이야?", "경험치")), [g["parse_command"](w) for w in ("레벨", "몇 레벨이야?")])
    print("   says:", p.level_report().replace("\n", " / "))
    # outfits: level 20 opens 별빛 for someone without Claude Code
    os.remove("probe-level-state.json"); p.code_xp = 0
    s = settings(); s["desk_xp"] = g["xp_for"](20); json.dump(s, open("probe-level.json", "w", encoding="utf-8")); p.refresh_level(cheer=False)
    check("desktop XP alone can reach 별빛 (level 20)", p.level == 20, p.level)
def done():
    check("level up has a party", any("레벨 4" in c for c in parties), parties)
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(1500, go); p.root.after(30000, done); p.root.mainloop()
