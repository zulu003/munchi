"""펭귄 전용 옷을 펭귄의 모든 그림에 입혀요: 펭귄@<옷>.png 와 펭귄@<옷>_<표정·동작>.png.
왕관(시안 penguin_crown_sian.py), 산타(penguin_santa_sian.py, 그림이 위로 3줄 더 커요: 펫의 skin["rise"]). 헬창(penguin_gym_sian.py), 잠수부(penguin_diver_sian.py), 하와이안(penguin_hawaii_sian.py), 우주비행사(penguin_space_sian.py, 위로 2줄 더 커요), 2026-12-22. 2026-12-21 사용자가 고름. 펭귄 그림을 다시 만들면 이것도 다시 돌려요.
    python make_penguin_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
SANTA = runpy.run_path(os.path.join(HERE, "penguin_santa_sian.py"), run_name="lib")
GYM = runpy.run_path(os.path.join(HERE, "penguin_gym_sian.py"), run_name="lib")
DIVER = runpy.run_path(os.path.join(HERE, "penguin_diver_sian.py"), run_name="lib")
HAWAII = runpy.run_path(os.path.join(HERE, "penguin_hawaii_sian.py"), run_name="lib")
SPACE = runpy.run_path(os.path.join(HERE, "penguin_space_sian.py"), run_name="lib")
sys.argv = saved
N = C["N"]



def crown_frame(name, i, img):
    g = C["grid_of"](img)
    if name == "_held":
        C["crown"](g, "tilt", dx=1, dy=0 if i % 2 else 1)
    elif name == "_sleepy":
        C["crown"](g, "slip", dx=2, dy=3 + (i % 2))
    elif name == "_slide":
        ys = [y for y in range(N) if any(c == C["OUTLINE"] for c in g[y][10:])]
        y0 = ys[0] if ys else 5
        xs = [x for x in range(10, N) if g[y0][x] == C["OUTLINE"]]
        C["put"](g, (min(xs) if xs else 11) + 1, y0 - 3 + (i % 2), C["CROWN"]["tilt"])
    else:
        C["crown"](g, dx=(0, 0, -1, 0, 1)[i % 5] if name == "" else 0)
    return g


def santa_frame(name, i, img):
    """3 rows taller than the penguin (the hat's tip): the pet draws it with its bottom on the ground (skin["rise"])"""
    kind = {"_held": "held", "_sleepy": "sleepy", "_slide": "slide", "": "walk"}.get(name, "mood")
    return SANTA["dress"](img, kind, i)


def gym_frame(name, i, img):
    kind = {"_held": "held", "_sleepy": "sleepy", "_slide": "slide", "": "walk", "_happy": "happy"}.get(name, "mood")
    return GYM["dress"](img, kind, i)


def diver_frame(name, i, img):
    kind = {"_held": "held", "_sleepy": "sleepy", "_slide": "slide", "": "walk", "_happy": "happy"}.get(name, "mood")
    return DIVER["dress"](img, kind, i)


KINDS = {"_held": "held", "_sleepy": "sleepy", "_slide": "slide", "": "walk", "_happy": "happy"}


def hawaii_frame(name, i, img):
    return HAWAII["dress"](img, KINDS.get(name, "mood"), i)


def space_frame(name, i, img):
    """2 rows taller than the penguin (the helmet and its antenna): skin["rise"] in the pet"""
    return SPACE["dress"](img, KINDS.get(name, "mood"), i)


OUTFITS = {"왕관": crown_frame, "산타": santa_frame, "헬창": gym_frame, "잠수부": diver_frame,
           "하와이안": hawaii_frame, "우주비행사": space_frame}


def frame(g):
    return C["render"](g, pad=0).crop((0, 0, N, len(g))) if len(g) == N else SANTA["render"](g, pad=0).crop((0, 0, N, len(g)))


def make(key):
    draw = OUTFITS[key]
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("펭귄") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("펭귄"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        frames = [frame(draw(name, i, s.crop((i * N, 0, i * N + N, N)))) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"펭귄@{key}{name}.png"))
    print("saved", key)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
