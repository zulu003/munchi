"""고양이 전용 옷을 고양이의 모든 그림에 입혀요: 고양이@<옷>.png 와 고양이@<옷>_<표정·동작>.png.
시안 cat_outfits_sian.py (2026-12-22 사용자가 고름): 상자, 마네키네코, 마녀(검은 고양이, 큰 모자라 그림이 위로 6줄 커요:
펫의 skin["rise"]), 구름망토(닌자), 하치와레. 옷은 몸에 붙어 같이 움직여요(따로 들썩이지 않게).
고양이 그림을 다시 만들거나 고치면(fix_cat_ear.py 등) 이것도 다시 돌려요.
    python make_cat_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
C = runpy.run_path(os.path.join(HERE, "cat_outfits_sian.py"), run_name="lib")
sys.argv = saved
N = C["N"]
OUTFITS = {"상자": C["box"], "마네키네코": C["maneki"], "마녀": C["witch"], "구름망토": C["ninja"], "하치와레": C["hachiware"]}
KINDS = {"": "walk", "_happy": "happy", "_held": "held", "_knead": "knead", "_curl": "curl", "_loaf": "loaf",
         "_sleepy": "sleepy"}


def frame(g):
    """the grid as a picture the pet's size, with the white sticker ring like the friend's own pictures"""
    pad = 1
    img = C["render"](g, pad=pad)
    return img.crop((pad, pad, pad + N, pad + len(g)))


def make(key):
    draw = OUTFITS[key]
    n = 0
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("고양이") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("고양이"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        kind = KINDS.get(name, "mood")
        frames = [frame(draw(C["grid_of"](s.crop((i * N, 0, i * N + N, N))), kind, i)) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"고양이@{key}{name}.png"))
        n += 1
    print("saved", key, n)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
