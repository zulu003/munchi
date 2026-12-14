import json, traceback
src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-errand.json"; json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-errand.json", "w", encoding="utf-8"))
opened = []
g["open_url"] = lambda u: (opened.append(u), True)[1]   # never really opens a browser
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs = []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def go():
    p.run_command("제주도 항공권 최저가 찾아줘")
    print("   says:", p.bubble_text if hasattr(p, "bubble_text") else "")
    p.root.after(2200, two)
def two():
    p.set_errand_site("google")
    p.run_command("강남역 맛집 찾아줘")
    p.root.after(2200, done)
def done():
    print("opened:", opened)
    ok = len(opened) == 2 and "travel/flights" in opened[0] and "google.com/maps" in opened[1]
    print("settings:", json.load(open("probe-errand.json", encoding="utf-8")).get("errand_site"))
    print("ok" if ok else "FAIL", "| errors:", errs or "none"); p.quit()
p.root.after(1500, go); p.root.mainloop()
