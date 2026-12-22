# 도넛·버거·식빵·데빌 are gone (2026-12-22): not in the list, and someone who had picked one gets the penguin.
import json, os, sys, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")  # or another copy, its skins beside it
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None
g["SETTINGS_FILE"] = "probe-nofood.json"; g["STATE_FILE"] = "probe-nofood-state.json"
WAS = sys.argv[2] if len(sys.argv) > 2 else "데빌"  # the friend they had picked
json.dump({"skin": WAS + ".png", "surprises": False, "guide_seen": True, "guide_done": True, "flavours": {"도넛": "초코"},
           "affinity": {"도넛": 99, "데빌": 99, "토끼": 99}, "pairs": {"도넛|토끼": [30, 0], "데빌|토끼": [0, 30], "고양이|토끼": [30, 0]}},
          open("probe-nofood.json", "w", encoding="utf-8"))
GONE = {"도넛", "버거", "식빵", "데빌", "개구리", WAS}
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, ok, said = [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(n, c, extra=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, extra)
def go():
    files = g["skin_files"]()
    check("none of the gone ones; everyone has a nature and a habit", not any(f[:-4] in GONE for f in files) and all(
        f[:-4] in g["PERSONA"] and f[:-4] in g["QUIRKS"] for f in files), files)
    saved = json.load(open("probe-nofood.json", encoding="utf-8")).get("skin")
    check(f"whoever had {WAS} has the penguin", p.skin_name == "펭귄.png" == saved, (p.skin_name, saved))
    say, p.say = p.say, lambda text, *a, **k: said.append(text)
    p.show_hearts(); p.show_pairs("단짝 누구야")
    check("hearts and pairs: only who lives here", "토끼" in said[0] and "고양이" in said[1] and not any(x in s for s in said for x in GONE), said)
    p.say = say
    for t in ("친구 도넛", "스킨 버거", "스킨 악마", "초코 맛으로 바꿔", "원래 맛으로"):
        got = g["parse_command"](t); check(f"'{t}'", got[0] != "flavour" and not str(got[1]).endswith(".png"), got)
    for f in files:  # every friend's habit and menus
        p.set_skin(f, quiet=True); p.quirk(g["QUIRKS"][f[:-4]]); p.quirk("persona"); p.fill_closet_menu(); p.fill_friend_menu()
    p.call_friend("오리.png"); p.call_friend("닭.png")
    p.root.after(4000, eat)
def eat():
    p.snack(); check("a snack to go after", any(q.goal for q in p.group()))
    p.root.after(12000, end)
def end():
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.after(40000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
