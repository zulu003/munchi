"""곰돌이 전용 옷 '멜빵바지'(시안 2, 2026-12-21 사용자가 고름)를 곰의 모든 그림에 입혀요.
옷은 곰 위에 얹지 않고 옷 입은 곰을 통째로 그린 그림이에요: 곰돌이@멜빵바지.png 와 표정·동작마다
곰돌이@멜빵바지_<표정>.png. 펫은 멜빵바지를 입으면 이 그림들로 바꿔 보여 줘요(dress_skin).
옷 입은 몸·동작 그림은 bear_overalls2_sian.py에 있어요. 곰 그림을 다시 만들었으면 이것도 다시 돌려요.
    python make_bear_overalls.py [skins 폴더]     (기본: 펫의 skins 폴더, 읽고 같은 곳에 써요)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
S = runpy.run_path(os.path.join(HERE, "bear_overalls2_sian.py"), run_name="dress")
sys.argv = saved
N, KEY = S["N"], "멜빵바지"


def sheet(name):
    return Image.open(os.path.join(SK, f"곰돌이{name}.png")).convert("RGBA")


def frame(g):
    """a 25x25 picture with its own white edge, like the bear's"""
    return S["render"](g, pad=0).crop((0, 0, N, N))


def save(name, frames):
    out = Image.new("RGBA", (N * len(frames), N), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * N, 0))
    path = os.path.join(SK, f"곰돌이@{KEY}{name}.png")
    out.save(path)
    print("saved", os.path.basename(path))


# the functions draw from these sheets: the ones in this folder
walk = sheet("")
S["WALK"], S["HELD"], S["SLEEP"] = walk, sheet("_held"), sheet("_sleep")
S["BASE"] = S["cell"](walk, 0)
glint = [{}, {(10, -6): "s"}, {(10, -6): "s"}, {(17, -6): "s"}, {(17, -6): "s"}]
for f in sorted(os.listdir(SK)):
    if not (f.startswith("곰돌이") and f.endswith(".png")) or "@" in f:
        continue
    name = f[len("곰돌이"):-4]  # "" or "_happy"
    if name in ("_honey", "_pat", "_yawn", "_sleep"):
        continue
    s = sheet(name)
    n = s.width // N
    if name == "_held":
        save(name, [frame(S["held"](i)) for i in range(n)])
    else:
        save(name, [frame(S["dressed"](S["cell"](s, i), extra=glint[i % 5])[0]) for i in range(n)])
save("_honey", [frame(S["honey"](k)) for k in range(sheet("_honey").width // N)])
save("_pat", [frame(S["pat"](k)) for k in range(sheet("_pat").width // N)])
save("_yawn", [frame(S["yawn"](k)) for k in range(sheet("_yawn").width // N)])
save("_sleep", [frame(S["sleep"]())])
