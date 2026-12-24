# 아이콘: the new bear.ico reaches a pet of the last release through its own updater, Windows can open it, the new pet
# starts and asks Windows once to look at the icon again. Windows only; everything in a temporary folder.
#   python probe_icon.py <지난 버전 desktop 폴더> <이번 저장소>
import ctypes, functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
sys.stdout.reconfigure(encoding="utf-8")
OLD, REPO = (os.path.abspath(a) for a in sys.argv[1:3])
ok = []
def check(n, c, extra=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, extra if not c else "", flush=True)
def read(p): return open(p, encoding="utf-8-sig").read()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=REPO))
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_port}/"
T = tempfile.mkdtemp(); PET = os.path.join(T, "pet"); shutil.copytree(OLD, PET)
PYW = os.path.join(PET, "desktop_pet.pyw")
json.dump({"skin": "고양이.png", "surprises": False, "guide_seen": True, "guide_done": True, "help_seen": True,
           "auto_update": False, "dnd_until": -1}, open(os.path.join(PET, "settings.json"), "w", encoding="utf-8"), ensure_ascii=False)
info = json.load(open(os.path.join(REPO, "version.json"), encoding="utf-8"))

src = read(PYW)
src = src.replace("pixel-pet-munchi", "probe-icon").replace('if __name__ == "__main__":', "if False:")
g = {"__name__": "probe", "__file__": PYW}; exec(compile(src, PYW, "exec"), g)
g["UPDATE_BASE"] = BASE
g["MOD_DIR"] = os.path.join(T, "no-mod")
said = g["download_update"]()
check("the last release takes the update", said[:2] == ("updated", info["version"]), said)
sha = g["file_sha"](os.path.join(PET, "bear.ico"))
check("the new icon is there", sha == info["files"]["desktop/bear.ico"], sha)
check("the new program is there", g["file_sha"](PYW) == info["files"]["desktop/desktop_pet.pyw"])

u32 = ctypes.WinDLL("user32"); u32.LoadImageW.restype = ctypes.c_void_p
u32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
for size in (0, 16, 24, 32, 48, 64, 128, 256):
    check(f"Windows opens the icon at {size or 'its usual size'}", u32.LoadImageW(None, os.path.join(PET, "bear.ico"), 1, size, size, 0x10 | (0 if size else 0x40)))

new = read(PYW).replace("pixel-pet-munchi", "probe-icon-run")  # not the pet that may be running here
open(PYW, "w", encoding="utf-8", newline="").write(new)
err = open(os.path.join(T, "err.txt"), "w", encoding="utf-8")
pet = subprocess.Popen([sys.executable, PYW], cwd=PET, stderr=err, env=dict(os.environ, PYTHONUTF8="1"))
time.sleep(25)
check("the new pet runs", pet.poll() is None, pet.poll())
s = json.load(open(os.path.join(PET, "settings.json"), encoding="utf-8"))
check("Windows was asked to look at the icon again", s.get("icon_seen") == sha, s.get("icon_seen"))
check("the picked friend is kept", s.get("skin") == "고양이.png", s.get("skin"))
pet.kill(); pet.wait(); err.close()
said = open(os.path.join(T, "err.txt"), encoding="utf-8").read()
check("nothing went wrong on the way", "Traceback" not in said and "icon not refreshed" not in said and "tray failed" not in said, said[-1500:])
server.shutdown(); shutil.rmtree(T, ignore_errors=True)
print(f"{sum(ok)}/{len(ok)}"); sys.exit(0 if all(ok) else 1)
