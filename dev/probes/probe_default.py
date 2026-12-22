# The default friend: a new 뭉치 (no settings yet) is the penguin; someone who has had 뭉치 since the bear was the default
# and never picked keeps the bear; a picked friend stays.
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
PET = os.path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")
src = open(PET, encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
results = []
def run(settings):
    g = {"__name__": "probe", "__file__": PET}; exec(compile(src, "pet", "exec"), g)
    g["season_today"] = lambda *a, **k: None  # no Christmas/New Year party in the middle of the test
    g["SETTINGS_FILE"] = "probe-default.json"; g["STATE_FILE"] = "probe-default-state.json"
    if os.path.exists("probe-default.json"):
        os.remove("probe-default.json")
    if settings is not None:
        json.dump(settings, open("probe-default.json", "w", encoding="utf-8"))
    p = g["Pet"](); name = p.skin_name
    saved = json.load(open("probe-default.json", encoding="utf-8")).get("skin") if os.path.exists("probe-default.json") else None
    p.root.after(300, p.quit); p.root.mainloop()
    try:
        p.root.destroy()
    except Exception:
        pass
    return name, saved
def check(n, ok, extra=""):
    results.append(bool(ok)); print("ok  " if ok else "FAIL", n, extra)
r = run(None); check("brand new: the penguin", r[0] == "펭귄.png", r)
r = run({"surprises": False}); check("had 뭉치, never picked: keeps the bear (and it is saved)", r == ("곰돌이.png", "곰돌이.png"), r)
r = run({"skin": "토끼.png"}); check("picked the bunny: the bunny", r[0] == "토끼.png", r)
print("passed", sum(results), "/", len(results))
