import json, traceback
src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-closetpick.json"; g["STATE_FILE"] = "probe-closetpick-state.json"; json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-closetpick.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, ok = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(n, c): ok.append(bool(c)); print("ok  " if c else "FAIL", n)
def by(n): return next(q for q in p.group() if q.skin_name == n + ".png")
def go():
    for n in ("고양이", "도넛", "토끼"): p.call_friend(n + ".png")
    p.root.after(6000, step1)
def step1():
    print("   group:", [q.skin_name for q in p.group()])
    p.fill_closet_menu(); n = p.closet_menu.index("end"); print("   menu:", [p.closet_menu.entrycget(i, "label") for i in range(n + 1) if p.closet_menu.type(i) != "separator"])
    p.run_command("고양이한테 왕관 씌워")
    check("only cat goes in", by("고양이").dress and not any(q.dress for q in p.group() if q.skin_name != "고양이.png"))
    p.root.after(20000, step2)
def step2():
    check("cat in 왕실", by("고양이").outfit == "왕실")
    print("   before all:", p.closet, [(q.skin_name, q.dress is not None, q.state) for q in p.group()])
    p.run_command("다 같이 러블리 입어")
    print("   after:", p.closet, [(q.skin_name, q.dress and q.dress["outfit"]) for q in p.group()])
    p.root.after(80000, step3)
def step3():
    print("   outfits:", {q.skin_name: q.outfit for q in p.group()}, json.load(open("probe-closetpick.json", encoding="utf-8")).get("flavours"))
    check("everyone 러블리", all(q.outfit == "러블리" for q in p.group() if not q.is_food()))
    check("donut no clothes", by("도넛").outfit is None)
    p.run_command("토끼 옷 벗겨"); check("bunny undressed", by("토끼").outfit is None and by("고양이").outfit == "러블리")
    p.run_command("크림 맛으로 바꿔"); check("cream goes to the donut", by("도넛").dress is not None)
    print("errors:", errs or "none", "| passed", sum(ok), "/", len(ok)); p.quit()
p.root.after(1500, go); p.root.mainloop()
