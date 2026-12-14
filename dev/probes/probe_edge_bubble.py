import json, traceback
src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
g["SETTINGS_FILE"] = "probe-edge.json"; json.dump({"skin": "곰돌이.png", "surprises": False}, open("probe-edge.json", "w", encoding="utf-8"))
p = g["Pet"](); p.pranks_on.set(False); p.next_tag = 1e18
errs, ok = [], []
p.root.report_callback_exception = lambda *a: errs.append("".join(traceback.format_exception(*a)))
def check(n, c): ok.append(bool(c)); print("ok  " if c else "FAIL", n)
TEXT = "아무도 나 못 찾을걸~ 여기 숨어 있어야지 히히"
def run(side):
    l, t, r, b = p.where()
    p.x = (l + 200) if side < 0 else (r - 200 - p.W)
    p.dir = side
    p.start_prank("hide")
    p.dir = side
    def wait(k=0):
        if p.state == "hide" and p.prank_phase == "wait":
            p.say(TEXT, 3, True)
            p.root.after(300, lambda: look(side))
        elif k < 80:
            p.root.after(100, lambda: wait(k + 1))
        else:
            check(f"reached the edge ({side})", False); nxt(side)
    wait()
def look(side):
    l, t, r, b = p.where()
    bx, by = p.bubble.winfo_rootx(), p.bubble.winfo_rooty()
    bw = p.bubble.winfo_width()
    print(f"   side {side}: pet x {int(p.x)} W {p.W} | screen {l}..{r} | bubble {bx}..{bx + bw}")
    check(f"pet is half off the screen ({side})", p.x < l or p.x + p.W > r)
    check(f"whole bubble on screen ({side})", bx >= l and bx + bw <= r)
    nxt(side)
def nxt(side):
    if side < 0:
        p.state = "walk"; p.root.after(500, lambda: run(1))
    else:
        p.root.after(300, done)
def done():
    print("errors:", errs[0][-600:] if errs else "none", "| passed", sum(ok), "/", len(ok))
    p.root.destroy()
p.root.after(2500, lambda: run(-1))
p.root.mainloop()
