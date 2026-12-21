import json, traceback, time
src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-flavour.json"; json.dump({"skin": "도넛.png", "surprises": False}, open("probe-flavour.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs = []; ok = []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(name, cond):
    ok.append(bool(cond)); print(("ok  " if cond else "FAIL"), name)
parse = g["parse_command"] if "parse_command" in g else None
def go():
    check("donut look plain", p.skin["look"] == "도넛")
    check("skin list has no flavours", not any("@" in f for f in g["skin_files"]()))
    for t, want in [("초코 맛으로 바꿔", ("flavour", "초코")), ("크림으로 바꿔 줘", ("flavour", "크림")), ("맛 바꿔", ("closet", None)),
                    ("원래 맛으로", ("undress", None)), ("더블 패티로 변신", None), ("토마토로 변신", ("flavour", "토마토")),
                    ("멜빵바지 입어", ("closet", "멜빵바지")), ("옷장", ("closet", None))]:
        got = g["parse_command"](t)
        print("   ", t, "->", got)
    # wardrobe with an outfit wish on food: becomes a flavour change
    p.summon_closet("멜빵바지")
    check("food dress is a flavour", p.dress and p.dress.get("flavour") and p.dress["outfit"] in g["FLAVOURS"]["도넛"][1:])
    p.root.after(16000, after_closet)
def after_closet():
    s = json.load(open("probe-flavour.json", encoding="utf-8"))
    print("    settings flavours:", s.get("flavours"), "look:", s.get("look"), "outfit:", p.outfit)
    check("flavour changed by wardrobe", s.get("flavours", {}).get("도넛") in g["FLAVOURS"]["도넛"][1:] and p.skin["look"].startswith("도넛@"))
    check("no clothes on food", p.outfit is None)
    p.set_flavour("초코"); check("set_flavour 초코", p.skin["look"] == "도넛@초코" and "roll" in p.skin["acts"])
    check("flavour spots used", p.skin["wear"]["eyes"][0][1] > 0)
    p.run_command("원래 맛으로") if hasattr(p, "run_command") else None
    p.root.after(800, part2)
def part2():
    check("back to plain", p.skin["look"] == "도넛")
    for sk in ("식빵.png", "버거.png"):
        p.set_skin(sk, quiet=True)
        for f in g["FLAVOURS"][sk[:-4]]:
            p.set_flavour(f)
            check(f"{sk} {f}: {p.skin['look']} moods={len(p.skin['moods'])} w={p.W}", len(p.skin["moods"]) >= 16 and "@" * (f != g["FLAVOURS"][sk[:-4]][0]) in p.skin["look"])
    p.set_skin("곰돌이.png", quiet=True)
    p.set_flavour("초코"); check("bear ignores flavour", p.skin["look"] == "곰돌이")
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.mainloop()
