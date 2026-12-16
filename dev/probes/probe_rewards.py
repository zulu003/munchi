# Level rewards: themes (every UI colour through T) and the new snacks and toys, each with its own play.
# python probe_rewards.py [picture folder]  -> saves the settings window in each theme and the toys (those windows only)
import json, os, sys, time, traceback, random
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-rewards.json"; g["STATE_FILE"] = "probe-rewards-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "guide_seen": True, "guide_done": True, "outfits_opened": [k for k, v in g["OUTFIT_RULES"].items() if v[0] == "level"],
           "daily_play": {"date": time.strftime("%Y-%m-%d"), "list": [], "done": True, "told": True}},
          open("probe-rewards.json", "w", encoding="utf-8"))
OUT = sys.argv[1] if len(sys.argv) > 1 else None
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18; p.next_surprise = 1e18
errs, results, said = [], [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
real_say = g["Pet"].say
g["Pet"].say = lambda self, text, *a, **k: (said.append(text), real_say(self, text, *a, **k))[1]  # every pet's words
if os.environ.get("DBG"):
    _d = g["Item"].destroy
    def _dd(self):
        if self.kind == "frisbee" and self.alive:
            print("   frisbee destroyed at", int(self.x), int(self.y), "".join(traceback.format_stack(limit=4)[:-1]))
        _d(self)
    g["Item"].destroy = _dd
settings = lambda: json.load(open("probe-rewards.json", encoding="utf-8"))
def check(name, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", name, extra)
def snap(name, win):
    if not OUT:
        return
    from PIL import ImageGrab
    win.lift(); win.update(); time.sleep(0.3)
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(os.path.join(OUT, f"rewards-{name}.png"))
def level(n):  # through the XP, so a pat or a snack does not put it back
    s = settings(); s["desk_xp"] = g["xp_for"](n) - p.code_xp; json.dump(s, open("probe-rewards.json", "w", encoding="utf-8"))
    p.level = n
    for q in p.others():
        q.level = n
def safe(f):
    def run():
        try:
            f()
        except Exception:
            errs.append(traceback.format_exc())
    return run
pc = g["parse_command"]
seen = {"caught": False, "held_balloon": False}
def step1():
    # talk
    check("'원반 줘' gives the frisbee", pc("원반 줘") == ("treat", "frisbee"), pc("원반 줘"))
    check("'케이크 줘' gives the cake", pc("케이크 줘") == ("treat", "strawcake"))
    check("'붕어빵' / '비치볼' / '풍선'", [pc(w)[1] for w in ("붕어빵 줘", "비치볼 던져", "풍선 줘")] == ["taiyaki", "beachball", "balloon"])
    check("old words still work", pc("간식 줘")[0] == "snack" and pc("공 던져 줘")[0] == "ball")
    check("'테마 바꿔' opens the settings", pc("테마 바꿔")[0] == "settings")
    # every new thing can be drawn
    for k in ("honey", "cookie", "apple", "ball", "cake", *g["REWARD_ITEMS"]):
        it = g["Item"](p.root, k, 100, 100); ok = 20 <= it.size <= 40; it.destroy()
        check(f"{k} draws ({it.size}px)", ok)
    # too early
    level(5); said.clear(); p.give_treat("frisbee")
    check("too early: says which level", said and "레벨 35" in said[-1], said[-1:])
    check("too early: no frisbee", not any(i.kind == "frisbee" for i in p.items))
    # themes
    g["set_ui_theme"]("night")
    check("a theme changes the colours", g["T"]("#2B2522") == "#1E2042" and g["T"]("#123456") == "#123456")
    g["set_ui_theme"]("cocoa")
    p.set_theme("night")
    check("a locked theme is refused", settings().get("theme", "cocoa") == "cocoa" and "레벨 30" in said[-1])
    level(50); p.set_theme("night")
    check("an open theme is kept", settings().get("theme") == "night")
    check("the bubble takes the theme", p.bubble_label.cget("bg") == "#1E2042")
    p.root.after(400, step2)
def step2():
    win = p.settings_win
    check("settings window reopens in the theme", win is not None and win.cget("bg") == "#1E2042")
    labels = []
    def walk(w):
        for c in w.winfo_children():
            try:
                labels.append(c.cget("text"))
            except Exception:
                pass
            walk(c)
    walk(win)
    check("a '테마' row", "테마" in labels)
    snap("night", win)
    for k in ("cream", "strawberry", "cocoa"):
        p.set_theme(k); p.root.update(); time.sleep(0.15); p.root.update()
        if k != "cocoa":
            p.root.after(0, lambda: None)
    p.root.after(500, step3)
def step3():
    snap("cocoa", p.settings_win)
    p.close_settings()
    # rewards line at once
    s = settings(); s.pop("rewards_opened", None); json.dump(s, open("probe-rewards.json", "w", encoding="utf-8"))
    level(25); g["idle_seconds"] = lambda: 0; p.free = lambda: True; said.clear()
    p.check_rewards()
    check("opened rewards in one line", said and "붕어빵" in said[-1] and "딸기 케이크" in said[-1] and "크림" in said[-1], said[-1:])
    said.clear(); p.check_rewards()
    check("said only once", not said)
    del p.free
    level(50)
    # frisbee: thrown, chased, caught, brought back
    for i in list(p.items):
        i.destroy()
    p.goal = None; p.state = "walk"
    p.give_treat("frisbee")
    fr = next(i for i in p.items if i.kind == "frisbee")
    check("frisbee flies", fr.flying and abs(fr.vx) > 5)
    def watch():
        if fr.held_by is not None:  # Munchi or a friend
            seen["caught"] = True
        if p.root and fr.alive:
            p.root.after(100, watch)
    watch()
    p.root.after(24000, safe(step4))
def step4():
    fr = next((i for i in p.items if i.kind == "frisbee"), None)
    check("Munchi (or a friend) caught the frisbee", seen["caught"])
    check("and brought it back, ready to throw again (or still on the way, still playing)",
          fr is not None and (fr.held_by is None or fr.held_by.goal is fr), (fr and fr.held_by, p.goal))
    check("someone said something about the catch", any(w in t for t in said for w in ("캐치", "잡았다", "찾았다", "사냥", "내 거다", "봤어")))
    if fr:
        fr.destroy()
    # balloon: grabbed, floats, pops
    p.goal = None; p.state = "walk"; said.clear()
    p.give_treat("balloon")
    bl = next(i for i in p.items if i.kind == "balloon" and i.alive)
    def watch():
        if bl.held_by is not None:  # Munchi or a friend
            seen["held_balloon"] = True
            seen["balloon"] = bl
        if os.environ.get("DBG"):
            print("   dbg", p.state, int(p.x), int(p.y), p.goal is bl, "| balloon", int(bl.x), int(bl.y), bl.alive, type(bl.held_by).__name__, bl.held_by is p, "floor", p.where()[3], round(p.W))
        if bl.alive:
            p.root.after(500 if os.environ.get("DBG") else 100, watch)
    watch()
    p.root.after(11000, safe(step5))
def step5():
    check("Munchi (or a friend) grabbed the balloon", seen["held_balloon"])
    check("and it popped while held", seen.get("balloon") is not None and not seen["balloon"].alive)
    # beach ball
    p.goal = None; p.state = "walk"
    p.give_treat("beachball")
    bb = next(i for i in p.items if i.kind == "beachball" and i.alive)
    check("beach ball is kicked like a ball", p.goal is bb)
    # snacks
    for i in list(p.items):
        i.destroy()
    p.goal = None; p.state = "walk"; said.clear()
    real_random = g["random"].random
    g["random"].random = lambda: 0.0
    p.snack()
    g["random"].random = real_random
    check("snack time sometimes brings a new snack", any(i.kind in ("taiyaki", "strawcake") for i in p.items if i.alive))
    p.root.after(9000, safe(step6))
def step6():
    check("the new snack was eaten", not any(i.kind in ("taiyaki", "strawcake") and i.alive for i in p.items),
          [i.kind for i in p.items if i.alive])
    check("in its own way", any(w in t for t in said for w in ("뜨끈", "딸기 케이크다", "꾸벅", "케이크 최고")), said[-5:])
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(5000, safe(step1)); p.root.after(90000, lambda: (print("timeout", errs), p.quit())); p.root.mainloop()
