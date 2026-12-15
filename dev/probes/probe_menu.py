# The short right-click menu (v1.0.51) and the 뭉치 설정 window: every item still there, every tab opens.
# python probe_menu.py [picture folder]  -> also saves each settings tab (the window only, nothing behind it)
import json, os, sys, time, traceback
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-menu.json"; g["STATE_FILE"] = "probe-menu-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-menu.json", "w", encoding="utf-8"))
g["open_url"] = lambda u: True
OUT = sys.argv[1] if len(sys.argv) > 1 else None
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(name, ok, extra=""):
    results.append(ok); print("ok  " if ok else "FAIL", name, extra)
def labels(m):
    out = []
    for i in range(m.index("end") + 1):
        out.append("-" if m.type(i) == "separator" else m.entrycget(i, "label"))
    return out
def sub(m, label):
    for i in range(m.index("end") + 1):
        if m.type(i) == "cascade" and m.entrycget(i, "label").startswith(label):
            return p.root.nametowidget(m.entrycget(i, "menu"))
def go():
    try:
        steps()
    except Exception:
        errs.append(traceback.format_exc())
    p.root.after(500, done)
shots = []
def steps():
    top = labels(p.menu)
    print("   menu:", top)
    lines = [x for x in top if x != "-" and not x.startswith("Lv.")]
    check("level on the first line", top[0].startswith("Lv.") and ("■" in top[0] or "□" in top[0]), top[0])
    check("short menu: 9 lines", len(lines) == 9, len(lines))
    want = ["말 걸기", "간식 주기", "공 던져 주기", "옷장", "같이 놀기", "집중 · 방해 금지", "친구 · 이웃 뭉치", "뭉치 설정…", "뭉치 보내기 (종료)"]
    check("the nine lines", all(any(x.startswith(w) for x in lines) for w in want))
    play = labels(sub(p.menu, "같이 놀기")); print("   같이 놀기:", play)
    check("play has everything that moved", all(w in play for w in ["쓰다듬기", "춤춰!", "따라와!", "파티하자!", "재우기", "뭉치 집 부르기", "선물 상자", "장난", "창 돌려놔"]))
    timer = labels(p.timer_menu); print("   집중:", timer)
    check("timer menu has do-not-disturb and hiding", any(x.startswith("방해 금지") for x in timer) and any(x.startswith("30분 숨기") for x in timer))
    p.fill_friend_menu(); fr = labels(p.friend_menu)
    check("friends menu ends with the neighbours", fr[-1].startswith("이웃 뭉치"), fr[-3:])
    check("no easter-egg word on the menu", not any("이스터에그" in x for x in fr))
    check("tray has the settings", ("뭉치 설정", "settings") in p.tray_commands(False))
    check("a long bubble stays long enough", g["read_time"]("가" * 60) > 4 and g["read_time"]("안녕") < 2)
    p.set_dnd(30)
    class E: x_root, y_root = -5000, -5000
    p.menu.tk_popup = lambda x, y: None
    p.on_menu(E())
    check("do-not-disturb shows on the top line", any("방해 금지 켜짐" in x for x in labels(p.menu)), [x for x in labels(p.menu) if "집중" in x])
    check("and on its own line", any(x.startswith("방해 금지 (켜짐") for x in labels(p.timer_menu)))
    p.set_dnd(0)
    check("'설정' opens the settings", g["parse_command"]("설정")[0] == "settings" and g["parse_command"]("설정 열어 줘")[0] == "settings"
          and g["parse_command"]("설정 내보내기")[0] == "export", [g["parse_command"](w)[0] for w in ("설정", "설정 열어 줘", "설정 내보내기")])
    p.open_settings()
    win = p.settings_win
    check("settings window opens", win is not None and win.winfo_exists())
    tabrow = next(w for w in win.winfo_children() if w.winfo_class() == "Frame" and [c.cget("text") for c in w.winfo_children()][:1] == ["일반"])
    tabs = tabrow.winfo_children()
    check("level shown in the window", any(w.winfo_class() == "Label" and w.cget("text").startswith("Lv.") for w in win.winfo_children()))
    check("four tabs", [t.cget("text") for t in tabs] == ["일반", "알림", "장난", "업데이트"], [t.cget("text") for t in tabs])
    body = win.winfo_children()[win.winfo_children().index(tabrow) + 1]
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
    pages = {}
    for t in tabs:
        t.event_generate("<Button-1>"); win.update()
        pages[t.cget("text")] = texts(body)
        if OUT:
            shots.append((t.cget("text"), win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()))
            snap(t.cget("text"), win)
    print("   일반:", pages["일반"])
    check("일반: size, skin, AI, double click, hotkey, errands, open AI",
          all(any(w in x for x in pages["일반"]) for w in ["크기", "스킨", "내가 쓰는 AI", "더블클릭하면", "말 걸기 단축키", "찾기 심부름", "AI 열기"]))
    check("알림: four switches", all(any(w in x for x in pages["알림"]) for w in ["물·스트레칭", "깜짝 이벤트", "뭉치 집에서", "클립보드"]))
    check("업데이트: update, help, export, import", all(any(w in x for x in pages["업데이트"]) for w in ["자동 업데이트", "지금 확인", "할 수 있는 말", "내보내기", "불러오기"]))
    # a switch really changes the setting
    tabs[1].event_generate("<Button-1>"); win.update()
    before = p.surprise_var.get()
    canvases = [c for c in body.winfo_children() for c in c.winfo_children() if c.winfo_class() == "Canvas"]
    canvases[1].event_generate("<Button-1>"); win.update()
    check("a switch flips and saves", p.surprise_var.get() != before and json.load(open("probe-menu.json", encoding="utf-8")).get("surprises") == p.surprise_var.get())
    # a dropdown really changes the setting
    tabs[0].event_generate("<Button-1>"); win.update()
    mbs = [c for r in body.winfo_children() for c in r.winfo_children() if c.winfo_class() == "Menubutton"]
    size_menu = p.root.nametowidget(mbs[0].cget("menu"))
    size_menu.invoke(2); win.update()
    check("size dropdown works", json.load(open("probe-menu.json", encoding="utf-8")).get("size") == "big" and "크게" in mbs[0].cget("text"), mbs[0].cget("text"))
    size_menu.invoke(1); win.update()
    p.close_settings()
    check("closes", p.settings_win is None)
def snap(name, win):
    from PIL import ImageGrab
    win.lift(); win.update(); time.sleep(0.25)
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(os.path.join(OUT, f"settings-{name}.png"))
def done():
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(1500, go); p.root.after(40000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
