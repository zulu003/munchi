# 강아지: it lives here again (not swept away as a retired skin), its two moves (꼬리 살랑, 꼬리잡기), the five other
# breeds as its clothes, going back to 시바, and what you can say for all that. Other friends: none of it.
import json, os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8")
PET = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["season_today"] = lambda *a, **k: None
g["SETTINGS_FILE"] = "probe-dog.json"; g["STATE_FILE"] = "probe-dog-state.json"
json.dump({"skin": "강아지.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-dog.json", "w", encoding="utf-8"))
BREEDS = ["웰시코기", "비글", "푸들", "리트리버", "바둑이"]
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, ok, said = [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = p.say
p.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))[1]
p.refresh_platforms = lambda: setattr(p, "platforms", [])
p.mission = lambda k: None; p.play_done = lambda k: None; p.earn = lambda *a, **k: None
R = g["random"]; real_random = R.random
def check(n, c, extra=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, extra)
def calm():
    R.random = real_random
    p.state = "rest"; p.local_until = 0; p.local_mood = None; p.pause = 0; p.goal = None
def go():
    parse = g["parse_command"]
    check("not a retired skin", "강아지" not in g["RETIRED_SKINS"])
    check("one friend, not six", [f for f in g["skin_files"]() if "강아지" in f] == ["강아지.png"])
    check("nature, habit, lines", all("강아지" in g[t] for t in ("PERSONA", "QUIRKS", "LINES", "GIFTS_SKIN")))
    for text, want in {"친구 강아지": ("friend", "강아지.png"), "멍멍이 친구": ("friend", "강아지.png"), "친구 개 불러": ("friend", "강아지.png"),
                       "강아지로 변신": ("skin", "강아지.png"), "개로 변신": ("skin", "강아지.png"), "비글로 바꿔": ("closet_for", ("강아지.png", "비글")),
                       "코기로 변신": ("closet_for", ("강아지.png", "웰시코기")), "푸들 옷 입어": ("closet", "푸들"),
                       "시바로 바꿔": ("undress_for", "강아지.png"), "강아지 옷 벗어": ("undress_for", "강아지.png"),
                       "친구 두 개": ("friend", None), "개구리 친구": ("friend", "개구리.png" if "개구리.png" in g["skin_files"]() else None),
                       "고양이로 변신": ("skin", "고양이.png")}.items():
        got = parse(text); check(f"'{text}'", got == want, got)
    check("five breeds to change into", p.outfits_for() == BREEDS, p.outfits_for())
    check("moves", p.skin["acts"] == ["wag", "chase"] and len(p.skin["moods"]["wag"]["right"]) == 2
          and len(p.skin["moods"]["chase"]["right"]) == 20)
    size = p.skin["right"][0].width()
    for b in [None] + BREEDS:
        p.wear(b)
        check(f"{b or '시바'}: its own pictures, all the faces, asleep", p.skin.get("dressed") == (f"강아지@{b}.png" if b else None)
              and all(m in p.skin["moods"] for m in g["MOODS"] if m not in ("idle", "thinking", "working"))
              and "sleepy" in p.skin["poses"] and p.skin["acts"] == ["wag", "chase"] and p.skin["right"][0].width() == size)
        calm(); p.outfit and p.outfit_act()
    p.take_off(); check("back to 시바", p.outfit is None and p.skin.get("dressed") is None and "다시 시바로~ 멍!" in said)
    p.fill_closet_menu(); p.fill_friend_menu()
    calm(); R.random = lambda: 0.1; p.quirk("chase"); R.random = real_random
    check("chasing its tail", p.mood() == "chase", p.mood())
    p.root.after(3200, wag)
def wag():
    check("dizzy words after", any("꼬리가" in s or "놓쳤" in s or "다음엔" in s for s in said))
    calm(); R.random = lambda: 0.1; p.pat(); R.random = real_random
    check("patted: tail going", p.local_mood == "wag", p.local_mood)
    p.root.after(600, cat)
def cat():
    calm(); p.set_skin("고양이.png", quiet=True); calm()
    check("the cat has no wag, no breeds", not p.dog_wag() and not set(p.outfits_for()) & set(BREEDS))
    p.set_skin("강아지.png", quiet=True); calm()
    p.set_local("sleepy", 3); p.root.after(800, end)
def end():
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.after(30000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
