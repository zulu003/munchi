# Each friend's own clothes (2026-12-21): 곰돌이's 멜빵바지 is drawn into its pictures (곰돌이@멜빵바지*.png);
# a friend with no clothes of its own yet gets no wardrobe; food still changes flavour.
import json, sys, traceback
sys.stdout.reconfigure(encoding="utf-8")  # the menu has ✓, which the Korean console can't print
src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-closetpick.json"; g["STATE_FILE"] = "probe-closetpick-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "guide_seen": True, "guide_done": True}, open("probe-closetpick.json", "w", encoding="utf-8"))
g["season_today"] = lambda *a, **k: None
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, ok, said = [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(n, c, extra=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, extra)
def by(n): return next(q for q in p.group() if q.skin_name == n + ".png")
def go():
    check("no shared clothes left", set(g["OUTFITS"]) == {"멜빵바지", "디바"}, list(g["OUTFITS"]))
    check("the bear has its overalls", p.closet_choices() == ["멜빵바지"], p.closet_choices())
    for n in ("고양이", "도넛"): p.call_friend(n + ".png")
    p.root.after(6000, step1)
def step1():
    cat = by("고양이")
    check("the cat has none yet", cat.closet_choices() == [])
    p.fill_closet_menu(); m = p.closet_menu
    labels = []
    for i in range(m.index("end") + 1):
        if m.type(i) == "cascade":
            sub = m.nametowidget(m.entrycget(i, "menu"))
            labels.append((m.entrycget(i, "label"), [sub.entrycget(j, "label") for j in range(sub.index("end") + 1) if sub.type(j) != "separator"]))
    print("   menu:", labels)
    check("cat's menu: none yet", any("고양이" in a and any("아직 내 옷이 없어요" in x for x in b) for a, b in labels))
    check("no 'everyone the same' (nothing in common)", not any("똑같이" in a for a, _ in labels))
    cat.say = lambda text, *a, **k: said.append(text)
    p.summon_closet("멜빵바지", only=[cat])
    check("the cat can't wear the bear's", cat.dress is None and p.closet is None)
    p.run_command("곰돌이한테 멜빵바지 입혀")
    check("bear goes in", p.dress and p.dress["outfit"] == "멜빵바지" and not cat.dress)
    p.root.after(20000, step2)
def step2():
    check("bear in 멜빵바지", p.outfit == "멜빵바지")
    check("its pictures are the dressed ones", p.skin.get("dressed") == "곰돌이@멜빵바지.png" and all(a in p.skin["acts"] for a in ("honey", "pat", "yawn"))
          and "sleepy" in p.skin["poses"], (p.skin.get("dressed"), p.skin["acts"]))
    check("look stays the bear's", p.skin["look"] == "곰돌이")
    p.set_skin("곰돌이.png", quiet=True)
    check("still dressed after the skin is set again", p.skin.get("dressed") == "곰돌이@멜빵바지.png")
    p.run_command("옷 벗어")
    check("off: plain pictures", p.outfit is None and not p.skin.get("dressed"))
    p.run_command("크림 맛으로 바꿔"); check("cream goes to the donut", by("도넛").dress is not None)
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.after(60000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
