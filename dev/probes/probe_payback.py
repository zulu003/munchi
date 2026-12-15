# A munchi that pranks a neighbour and gets thrown or caught there tells about it sadly when it is home,
# and a pat makes it better. Both computers are played in one process; nothing is really sent.
import json, os, time, traceback
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
KEY = "ab" * 32
g["SETTINGS_FILE"] = "probe-payback.json"; g["STATE_FILE"] = "probe-payback-state.json"
json.dump({"skin": "곰돌이.png", "surprises": False, "lan_id": "me",
           "lan_friends": {"YH": {"name": "영희", "key": KEY}}}, open("probe-payback.json", "w", encoding="utf-8"))
g["open_url"] = lambda u: True
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
sent, says = [], []
p.lan_send = lambda who, t, key, **extra: sent.append((who, t, extra)) or "n1"
real_local = p.set_local
p.set_local = lambda mood, sec, note=None: (says.append((mood, note)), real_local(mood, sec, note))[1]
errs, results = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(name, ok, extra=""):
    results.append(ok); print("ok  " if ok else "FAIL", name, extra)
class E:  # a mouse event
    def __init__(s, x, y): s.x_root, s.y_root = x, y
def visitor():
    p.lan_welcome("영희", "고양이.png", "YH")
    return p.friends[-1]
def go():
    try:
        steps()
    except Exception:
        errs.append(traceback.format_exc())
    p.root.after(11500, later)
def steps():
    l, t, r, b = p.where()
    # --- on the neighbour's computer: the person throws the visitor
    v = visitor()
    v.state = "held"; v.trail = [(time.time() - 0.05, 100, 500)]
    v.on_release(E(900, 300))
    check("thrown visitor remembers it", v.visitor["hurt"] == ["thrown"], v.visitor["hurt"])
    check("thrown visitor runs home", v.visitor["phase"] == "flee")
    v.state = "walk"; v.visitor["away"] = -1; v.x = l + 2; v.run_visit(time.time(), l, r)
    check("its home is told: thrown", sent and sent[-1][1] == "visit-end" and sent[-1][2]["hurt"] == "thrown", sent[-1:])
    # --- the host pet catches the visitor
    v = visitor()
    v.x = p.x; p.tag_target, p.tag_until = v, time.time() + 5
    p.do_tag(time.time(), l, r)
    check("caught visitor remembers it", v.visitor["hurt"] == ["caught"], v.visitor["hurt"])
    check("the host gives a 꿀밤", any("꿀밤" in (s or "") or "오지 마" in (s or "") for m, s in says[-2:]), says[-2:])
    v.state = "walk"; v.visitor["away"] = -1; v.x = l + 2; v.run_visit(time.time(), l, r)
    check("its home is told: caught", sent[-1][2]["hurt"] == "caught", sent[-1:])
    # --- nothing happened: the home still hears, with nothing to tell
    v = visitor(); v.state = "walk"; v.visitor["phase"] = "flee"; v.visitor["away"] = -1; v.x = l + 2; v.run_visit(time.time(), l, r)
    check("no payback: empty", sent[-1][2]["hurt"] == "", sent[-1:])
    # --- back home: the message arrives while the munchi is still away
    p.lan_near["YH"] = {"name": "영희", "addr": ("192.168.0.9", 5005), "seen": time.time(), "skin": "고양이"}
    p.trip = {"visit": "YH", "name": "영희", "result": "ok", "phase": "in"}
    msg = {"m": g["LAN_MAGIC"], "t": "visit-end", "id": "YH", "to": "me", "ts": int(time.time()), "n": "0123456789abcdef",
           "hurt": "thrown,caught,nonsense"}
    msg["mac"] = g["lan_mac"](KEY, msg)
    p.lan_heard(msg, ("192.168.0.9", 5005), time.time())
    check("home keeps what happened (unknown words dropped)", p.trip["hurt"] == ["thrown", "caught"], p.trip.get("hurt"))
    forged = dict(msg, n="fedcba9876543210", hurt="caught"); forged["mac"] = "00" * 32
    p.trip["hurt"] = []; p.lan_heard(forged, ("192.168.0.9", 5005), time.time())
    check("a forged message is ignored", p.trip["hurt"] == [])
    p.trip["hurt"] = ["thrown", "caught"]
    tr = p.trip; p.trip = None; n = len(says)
    p.lan_report(tr)
    first = says[n][1] if len(says) > n else ""
    check("back home it complains, sadly", says[n][0] == "cry" and any(w in first for w in ("던져", "날아갔", "잡혀서")), says[n:])
    check("and wants comforting", p.comfort_until > time.time())
    print("   says:", first)
def later():
    try:
        lines = [s for m, s in says if m == "cry" and s]
        check("tells the second thing too, then asks for a pat", any("게다가" in s for s in lines) and any("쓰다듬" in s or "위로" in s or "토닥" in s for s in lines), lines[-3:])
        p.last_bond = 0; p.pat()
        check("a pat makes it better", says[-1][0] == "love" and p.comfort_until == 0, says[-1])
        p.pat()
        check("after that, petting is as usual", "고마워" not in (says[-1][1] or ""))
        # a nice visit: the old happy line
        n = len(says); p.lan_report({"name": "영희", "result": "ok"})
        check("no payback: the usual mischief", says[n][0] == "mischief", says[n:])
    except Exception:
        errs.append(traceback.format_exc())
    print("errors:", errs or "none", "| passed", sum(results), "/", len(results)); p.quit()
p.root.after(1500, go); p.root.after(40000, lambda: (print("timeout"), p.quit())); p.root.mainloop()
