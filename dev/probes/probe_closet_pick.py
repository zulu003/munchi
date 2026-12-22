# Each friend's own clothes (2026-12-21): 곰돌이's 멜빵바지 is drawn into its pictures (곰돌이@멜빵바지*.png);
# a friend with no clothes of its own yet gets no wardrobe.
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
    BEAR = ["멜빵바지", "꿀벌", "빨간티", "봉제인형", "점프슈트", "볼빨간곰", "반반곰"]
    check("no shared clothes left", set(g["OUTFITS"]) == set(BEAR) | {"왕관", "산타", "헬창", "잠수부", "하와이안", "우주비행사", "상자", "마네키네코", "마녀", "구름망토", "하치와레", "비둘기", "치킨버켓", "멍한수탉", "무지개새", "매운닭", "티라노", "흰오리", "오리너구리", "목욕오리", "북경오리", "달토끼", "마술모자", "당근", "시계토끼", "경찰", "저금통", "멧돼지", "황금돼지", "얼룩돼지", "리본돼지", "갑옷돼지", "디바"} | {"웰시코기", "비글", "푸들", "리트리버", "바둑이"}, list(g["OUTFITS"]))
    check("the bear has its own seven", p.closet_choices() == BEAR, p.closet_choices())
    import os
    for k in BEAR:  # every one is drawn into the bear's pictures, for every face and move
        missing = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("곰돌이") and "@" not in f and f.endswith(".png")
                   and not os.path.exists(os.path.join(g["SKIN_DIR"], f"곰돌이@{k}" + f[len("곰돌이"):]))]
        check(f"{k}: all pictures", g["dressed_look"]("곰돌이.png", k) and not missing, missing)
    for k in ("왕관", "산타", "헬창", "잠수부", "하와이안", "우주비행사"):
        pen = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("펭귄") and "@" not in f and f.endswith(".png")
               and not os.path.exists(os.path.join(g["SKIN_DIR"], f"펭귄@{k}" + f[len("펭귄"):]))]
        check(f"penguin's {k}: all pictures", g["dressed_look"]("펭귄.png", k) and not pen, pen)
    s = g["load_skin_set"]("펭귄@산타.png")
    check("the santa hat stands up off the frame (rise), the frame stays penguin-wide", s["rise"] == 3 * s["zoom"] and s["w"] == s["h"], (s["rise"], s["w"], s["h"]))
    for k in ("상자", "마네키네코", "마녀", "구름망토", "하치와레"):
        cat = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("고양이") and "@" not in f and f.endswith(".png")
               and not os.path.exists(os.path.join(g["SKIN_DIR"], f"고양이@{k}" + f[len("고양이"):]))]
        check(f"cat's {k}: all pictures", g["dressed_look"]("고양이.png", k) and not cat, cat)
    for k in ("비둘기", "치킨버켓", "멍한수탉", "무지개새", "매운닭", "티라노"):
        hen = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("닭") and "@" not in f and f.endswith(".png")
               and not os.path.exists(os.path.join(g["SKIN_DIR"], f"닭@{k}" + f[len("닭"):]))]
        check(f"chicken's {k}: all pictures", g["dressed_look"]("닭.png", k) and not hen, hen)
    for k in ("달토끼", "마술모자", "당근", "시계토끼", "경찰"):
        bun = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("토끼") and "@" not in f and "_옷_" not in f and f.endswith(".png")
               and not os.path.exists(os.path.join(g["SKIN_DIR"], f"토끼@{k}" + f[len("토끼"):]))]
        check(f"bunny's {k}: all pictures", g["dressed_look"]("토끼.png", k) and not bun, bun)
    for k in ("저금통", "멧돼지", "황금돼지", "얼룩돼지", "리본돼지", "갑옷돼지"):
        pig = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("돼지") and "@" not in f and f.endswith(".png")
               and not os.path.exists(os.path.join(g["SKIN_DIR"], f"돼지@{k}" + f[len("돼지"):]))]
        check(f"pig's {k}: all pictures", g["dressed_look"]("돼지.png", k) and not pig, pig)
    for k in ("흰오리", "오리너구리", "목욕오리", "북경오리"):
        duck = [f for f in os.listdir(g["SKIN_DIR"]) if f.startswith("오리") and "@" not in f and f.endswith(".png")
                and not os.path.exists(os.path.join(g["SKIN_DIR"], f"오리@{k}" + f[len("오리"):]))]
        check(f"duck's {k}: all pictures", g["dressed_look"]("오리.png", k) and not duck, duck)
    check("the dressed duck's wings match its feathers", g["bird_of"]("오리.png", "북경오리")["colours"] != g["FLAPPERS"]["오리.png"]["colours"])
    s = g["load_skin_set"]("닭@티라노.png")
    check("the dino hood stands a row up (rise)", s["rise"] == s["zoom"] and s["w"] == s["h"], (s["rise"], s["w"], s["h"]))
    check("the dressed chicken's wings match its feathers", g["bird_of"]("닭.png", "티라노")["colours"] != g["bird_of"]("닭.png", None)["colours"]
          and g["bird_of"]("닭.png", "치킨버켓") == g["FLAPPERS"]["닭.png"])
    s = g["load_skin_set"]("고양이@마녀.png")
    check("the witch's big hat stands 6 rows up (rise)", s["rise"] == 6 * s["zoom"] and s["w"] == s["h"], (s["rise"], s["w"], s["h"]))
    check("the white cats' tail is white", g["cat_tail_cells"](0, "하치와레") != g["cat_tail_cells"](0))
    s = g["load_skin_set"]("펭귄@우주비행사.png")
    check("the space helmet stands 2 rows up (rise)", s["rise"] == 2 * s["zoom"] and s["w"] == s["h"], (s["rise"], s["w"], s["h"]))
    check("the crown is the penguin's", g["outfit_owner"]("왕관") == "펭귄")
    for t, want in [("왕관 써", "왕관"), ("산타 모자 써", "산타"), ("헬창 옷 입어", "헬창"), ("잠수부 옷 입어", "잠수부"), ("물안경 써", "잠수부"), ("선글라스 써", "하와이안"), ("상자 옷 입어", "상자"), ("비둘기 옷 입어", "비둘기"), ("경찰 옷 입어", "경찰"), ("저금통 입어", "저금통"), ("멧돼지 옷 입어", "멧돼지"), ("금돼지 입혀", "황금돼지"), ("얼룩 돼지 옷 입어", "얼룩돼지"), ("리본 달아 줘", "리본돼지"), ("갑옷 입어", "갑옷돼지"), ("마술 모자 써", "마술모자"), ("당근 옷 입어", "당근"), ("오리너구리 옷 입어", "오리너구리"), ("고무 오리 입어", "목욕오리"), ("북경오리 옷 입어", "북경오리"), ("공룡 옷 입어", "티라노"), ("치킨버켓 입어", "치킨버켓"), ("마녀 모자 써", "마녀"), ("닌자 옷 입어", "구름망토"), ("하치와레 옷 입어", "하치와레"), ("마네키네코 옷 입어", "마네키네코"), ("우주복 입어", "우주비행사"), ("꿀벌 옷 입어", "꿀벌"), ("빨간 티 입어", "빨간티"), ("봉제인형 옷 입혀 줘", "봉제인형"),
                    ("점프슈트 입어", "점프슈트"), ("볼빨간곰 옷 입어", "볼빨간곰"), ("반반곰 옷 입어", "반반곰")]:
        got = g["parse_command"](t)
        check(f"'{t}'", got == ("closet", want), got)
    p.call_friend("돼지.png")
    p.root.after(6000, step1)
def step1():
    cat = by("돼지")
    check("everyone has clothes of their own", cat.closet_choices() and {v[1] for k, v in g["OUTFIT_RULES"].items() if v[0] == "own"} == {f[:-4] for f in g["skin_files"]()}, g["skin_files"]())
    p.fill_closet_menu(); m = p.closet_menu
    labels = []
    for i in range(m.index("end") + 1):
        if m.type(i) == "cascade":
            sub = m.nametowidget(m.entrycget(i, "menu"))
            labels.append((m.entrycget(i, "label"), [sub.entrycget(j, "label") for j in range(sub.index("end") + 1) if sub.type(j) != "separator"]))
    print("   menu:", labels)
    check("pig's menu: its own six, not the bear's", any("돼지" in a and any("저금통" in x for x in b) and not any("멜빵바지" in x for x in b) for a, b in labels))
    check("no 'everyone the same' (nothing in common)", not any("똑같이" in a for a, _ in labels))
    cat.say = lambda text, *a, **k: said.append(text)
    p.summon_closet("멜빵바지", only=[cat])
    check("the pig can't wear the bear's", cat.dress is None and p.closet is None)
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
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.after(60000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
