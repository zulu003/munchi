# First run: three cards (B), then five things to try (C). Only for someone new.
# python probe_guide.py [picture folder]  -> saves the cards and the checklist (those windows only)
import json, os, sys, time, traceback
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-guide.json"; g["STATE_FILE"] = "probe-guide-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-guide.json", "w", encoding="utf-8"))
g["open_url"] = lambda u: True
OUT = sys.argv[1] if len(sys.argv) > 1 else None
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
parties = []
p.start_party = lambda cheer, seconds=15: parties.append(cheer)
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
settings = lambda: json.load(open("probe-guide.json", encoding="utf-8"))
def check(name, ok, extra=""):
    results.append(ok); print("ok  " if ok else "FAIL", name, extra)
def snap(name, win):
    if not OUT:
        return
    from PIL import ImageGrab
    win.lift(); win.update(); time.sleep(0.3)
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(os.path.join(OUT, f"guide-{name}.png"))
def texts(w):
    out = []
    for c in w.winfo_children():
        try:
            t = c.cget("text")
            if t: out.append(t)
        except Exception:
            pass
        out += texts(c)
    return out
def button(win, text):
    return next(c for c in win.winfo_children() if c.winfo_class() == "Label" and c.cget("text") == text)
def go():
    try:
        steps()
    except Exception:
        errs.append(traceback.format_exc())
    p.root.after(1500, done)
def steps():
    card = p.guide_card
    check("someone new gets the cards", card is not None and card.winfo_exists())
    check("page 1: the menu", "우클릭하면 메뉴" in texts(card))
    snap("1", card)
    check("no missions yet: petting does not count", (p.mission("pat"), settings().get("guide_missions"))[1] is None)
    button(card, "다음").event_generate("<Button-1>"); p.root.update()
    check("page 2: talking", "말 걸기" in texts(p.guide_card), texts(p.guide_card))
    snap("2", p.guide_card)
    button(p.guide_card, "다음").event_generate("<Button-1>"); p.root.update()
    check("page 3: settings, with the start button", "뭉치 설정" in texts(p.guide_card) and "시작하기!" in texts(p.guide_card))
    snap("3", p.guide_card)
    button(p.guide_card, "시작하기!").event_generate("<Button-1>"); p.root.update()
    check("start: cards go, checklist comes", p.guide_card is None and p.mission_card is not None)
    check("checklist 0/5", any("0/5" in t for t in texts(p.mission_card)))
    xp0 = settings().get("desk_xp", 0)
    p.last_bond = 0; p.pat()
    check("pat ticks it, +10 XP", settings()["guide_missions"] == ["pat"] and settings()["desk_xp"] >= xp0 + 10, (settings()["guide_missions"], settings()["desk_xp"]))
    p.snack(); p.snack()
    check("snack ticks once", settings()["guide_missions"] == ["pat", "snack"])
    check("checklist shows 2/5", any("2/5" in t for t in texts(p.mission_card)))
    snap("4", p.mission_card)
    p.open_ask(); p.root.update()
    p.play_ball()
    p.call_friend("고양이.png")
    check("all five done", sorted(settings()["guide_missions"]) == sorted(k for k, _ in g["GUIDE_MISSIONS"]) and settings()["guide_done"])
    xp = settings()["desk_xp"]; p.pat()
    check("after the end nothing more counts", settings()["desk_xp"] <= xp + 3)
def done():
    check("a party at the end, and the checklist goes", parties and p.mission_card is None, parties)
    # someone who has used 뭉치 before: nothing pops up
    s = settings(); s.update(guide_seen=None, guide_missions=None, guide_done=None, help_seen="1.0.40"); json.dump(s, open("probe-guide.json", "w", encoding="utf-8"))
    p.close_guide(); p.maybe_first_run()
    check("an old user sees nothing", p.guide_card is None and p.mission_card is None)
    p.start_guide()
    check("but can see it again from the settings", p.guide_card is not None)
    p.close_guide()
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(6000, go); p.root.after(60000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
