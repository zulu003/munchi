"""The friends' packs on a real Windows (2026-12-23): a v-old pet updates itself to a packed version from a small server on
this computer, the new pet starts for real, a broken version is taken back, and the installer is built and installed.
Everything happens in one temporary folder with its own user folder, its own single-instance name and no neighbours, so
the pet that lives on this computer goes on as it is. A second 뭉치 is on the screen for about a minute.

    python dev/probes/probe_packs.py            (from the repository, before the first packed release)
"""
import functools, hashlib, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, zipfile
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "setup"))
import packs
T = tempfile.mkdtemp(prefix="munchi-probe-packs-")
HOME, PUB = os.path.join(T, "home"), os.path.join(T, "repo")
PET = os.path.join(HOME, ".claude", "pixel-pet")
MOD = os.path.join(HOME, ".claude", "mods", "pixel-pet")
NEXT_PYW = os.path.join(REPO, "dev", "next", "desktop_pet.pyw")
ENV = dict(os.environ, USERPROFILE=HOME, HOME=HOME, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
ok, asked = [], []


def check(name, good, extra=""):
    ok.append(bool(good))
    print("ok  " if good else "FAIL", name, extra)


class Server(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        asked.append(urllib.parse.unquote(self.path))


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Server, directory=PUB))
BASE = f"http://127.0.0.1:{server.server_port}/"


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def test_copy(src, dst, version, extra=""):
    """the pet's program as it is, except: where it updates from, its single-instance name, its version"""
    text = read(src)
    for a, b in ((r'^UPDATE_BASE = .*$', f'UPDATE_BASE = "{BASE}"' + extra), (r'^VERSION = "[^"]*"', f'VERSION = "{version}"')):
        text, n = re.subn(a, lambda m: b, text, count=1, flags=re.M)
        assert n == 1, a
    assert text.count('"pixel-pet-munchi"') == 1
    text = text.replace('"pixel-pet-munchi"', f'"{os.path.basename(T)}"')
    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def publish(version, before):
    files = {}
    for top in ("desktop", "mod"):
        for root, _, names in os.walk(os.path.join(PUB, top)):
            for n in names:
                p = os.path.join(root, n)
                files[os.path.relpath(p, PUB).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    with open(os.path.join(PUB, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"version": version, "notes": "시험", "files": files, "remove": before.get("remove", [])}, f, ensure_ascii=False)


def pictures(folder):
    return {n: open(os.path.join(folder, n), "rb").read() for n in os.listdir(folder) if packs.is_picture(n)}


def update():
    """the installed pet's own download_update(), as it runs it"""
    code = ("import sys; p = sys.argv[1]; sys.argv = [p]\n"
            "s = open(p, encoding='utf-8-sig').read().replace('if __name__ == \"__main__\":', 'if False:')\n"
            "g = {'__name__': 'probe', '__file__': p}; exec(compile(s, 'pet', 'exec'), g)\n"
            "print('RESULT', g['download_update']())")
    asked.clear()
    r = subprocess.run([sys.executable, "-c", code, os.path.join(PET, "desktop_pet.pyw")], env=ENV, cwd=PET, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    return (r.stdout + r.stderr).strip()[-300:], [a for a in asked if "version.json" not in a]


def running():
    """our own test pets only: python processes whose command line names the temporary folder"""
    cmd = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
           "? { $_.Name -like 'python*' -and $_.CommandLine -like '*" + os.path.basename(T) + "*' } | % { \"$($_.ProcessId) $($_.CommandLine)\" }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, encoding="utf-8").stdout
    return [l for l in out.splitlines() if l.strip()]


def stop():
    for line in running():
        subprocess.run(["taskkill", "/F", "/PID", line.split()[0]], capture_output=True)
    time.sleep(1)


def hand_over(version):
    """what Pet.restart() does after an update: the old file watches the new one start"""
    trial = os.path.join(PET, "update_trial.json")
    json.dump({"to": version}, open(trial, "w"))
    t = time.time()
    subprocess.Popen([PYW, os.path.join(PET, "desktop_pet.prev.pyw"), "--watch-update", "999999", version], env=ENV, cwd=PET)
    while os.path.exists(trial) and time.time() - t < 90:
        time.sleep(0.5)
    time.sleep(3)
    return time.time() - t


def main():
    want = pictures(os.path.join(REPO, "desktop", "skins"))
    # the version out now, installed
    shutil.copytree(os.path.join(REPO, "desktop"), PET)
    shutil.copytree(os.path.join(REPO, "mod", "pixel-pet"), MOD)
    old = json.load(open(os.path.join(REPO, "version.json"), encoding="utf-8"))
    test_copy(os.path.join(REPO, "desktop", "desktop_pet.pyw"), os.path.join(PET, "desktop_pet.pyw"), old["version"])
    mine = {"skin": "고양이.png", "surprises": False, "guide_seen": True, "guide_done": True, "help_seen": True, "auto_update": False,
            "dnd_until": -1}
    json.dump(mine, open(os.path.join(PET, "settings.json"), "w", encoding="utf-8"), ensure_ascii=False)
    # the next version, packed as release.py does it
    os.makedirs(os.path.join(PUB, "desktop"))
    shutil.copytree(os.path.join(REPO, "mod"), os.path.join(PUB, "mod"))
    shutil.copy(os.path.join(REPO, "desktop", "bear.ico"), os.path.join(PUB, "desktop"))
    packs.pack(os.path.join(REPO, "desktop", "skins"), os.path.join(PUB, "desktop", "skins"))
    test_copy(NEXT_PYW, os.path.join(PUB, "desktop", "desktop_pet.pyw"), "91.0.0")
    publish("91.0.0", old)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    print("== 1. update from", old["version"], flush=True)
    said, got = update()
    check("the old pet takes the update", "('updated', '91.0.0'" in said, said)
    check("few files: the program and 8 packs", len(got) == 9, len(got))
    check("the old pictures stay until the packs are open", pictures(os.path.join(PET, "skins")) == want)
    for n in ("고양이.png", "펭귄@왕관.png"):  # so the packs must be opened to get these back
        os.remove(os.path.join(PET, "skins", n))
    took = hand_over("91.0.0")
    live = running()
    check("the new pet runs and settles in", len(live) == 1 and not os.path.exists(os.path.join(PET, "update_trial.json")), (round(took), live))
    check("every picture is there and the same", pictures(os.path.join(PET, "skins")) == want, len(want))
    done = json.load(open(os.path.join(PET, "skins-unpacked.json"), encoding="utf-8"))
    check("8 packs noted as open", len(done) == 8, sorted(done))
    s = json.load(open(os.path.join(PET, "settings.json"), encoding="utf-8"))
    check("the picked friend is kept, nothing rolled back", s.get("skin") == "고양이.png" and not s.get("skip_version"), s.get("skin"))
    stop()

    print("== 2. a broken version is taken back", flush=True)
    test_copy(NEXT_PYW, os.path.join(PUB, "desktop", "desktop_pet.pyw"), "92.0.0", "\nraise SystemExit(3)  # broken on purpose")
    src = os.path.join(T, "changed"); packs.unpack(os.path.join(PUB, "desktop", "skins"), src)
    with open(os.path.join(src, "돼지.json"), "ab") as f:
        f.write(b"\n")
    packs.pack(src, os.path.join(PUB, "desktop", "skins"))
    publish("92.0.0", old)
    said, got = update()
    check("only the program and the changed friend are fetched", sorted(got) == ["/desktop/desktop_pet.pyw", "/desktop/skins/돼지.zip"], got)
    hand_over("92.0.0")
    time.sleep(5)
    check("the working version is back and running", 'VERSION = "91.0.0"' in read(os.path.join(PET, "desktop_pet.pyw")) and len(running()) == 1, running())
    check("no picture is missing", set(pictures(os.path.join(PET, "skins"))) == set(want))
    stop()

    print("== 3. the installer", flush=True)
    for n in ("Setup.cs", "app.manifest", "install.ps1", "uninstall.ps1", "build.py"):
        os.makedirs(os.path.join(PUB, "setup"), exist_ok=True)
        shutil.copy(os.path.join(REPO, "setup", n), os.path.join(PUB, "setup"))
    sys.path.insert(0, os.path.join(PUB, "setup"))
    import build
    assert build.REPO == PUB, build.REPO
    build.payload(os.path.join(T, "payload.zip"))
    inside = {n[14:] for n in zipfile.ZipFile(os.path.join(T, "payload.zip")).namelist() if n.startswith("desktop/skins/")}
    check("loose pictures inside", inside == set(want), len(inside))
    exe, home2 = build.main(), os.path.join(T, "home2")
    os.makedirs(home2)
    r = subprocess.run([exe, "--test-root", home2, "--auto", "토끼,none"], timeout=300)
    pet2 = os.path.join(home2, ".claude", "pixel-pet")
    there = pictures(os.path.join(pet2, "skins")) if os.path.isdir(os.path.join(pet2, "skins")) else {}
    want2 = pictures(src)
    check("installed in the test folder with every picture", there == want2, (r.returncode, len(there)))
    s = json.loads(read(os.path.join(pet2, "settings.json"))) if there else {}
    check("the friend picked in the installer", s.get("skin") == "토끼.png", s.get("skin"))


try:
    main()
except Exception as ex:
    import traceback
    traceback.print_exc()
    ok.append(False)
finally:
    stop()
    server.shutdown()
    left = running()
    shutil.rmtree(T, ignore_errors=True)
    print("left running:", left or "none", "| folder removed:", not os.path.exists(T))
    print("passed", sum(ok), "/", len(ok))
    os._exit(0 if ok and all(ok) else 1)
