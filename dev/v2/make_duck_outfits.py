"""오리 전용 옷을 오리의 모든 그림에 입혀요: 오리@<옷>.png 와 오리@<옷>_<표정·동작>.png.
시안 duck_outfits_sian.py (2026-12-22 사용자가 고름): 흰오리, 오리너구리, 목욕오리(고무 오리, 머리에 거품),
북경오리(노릇한 구운 색, 목에 쪽파, 김이 모락모락; 접시는 뺐어요). 날개 안쪽은 옷 색으로 채우고(`WINGS`),
떨어질 때 펴는 날개 색은 펫의 DUCK_WEAR. 오리 그림을 다시 만들면 이것도 다시 돌려요.
    python make_duck_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
D = runpy.run_path(os.path.join(HERE, "duck_outfits_sian.py"), run_name="lib")
sys.argv = saved
N = D["N"]
OUTFITS = {"흰오리": D["white"], "오리너구리": D["platypus"], "목욕오리": D["bath"], "북경오리": D["peking"]}
KINDS = {"": "walk", "_happy": "happy", "_held": "held", "_sleep": "sleep"}


def dress(key, g, kind, i):
    fn = OUTFITS[key]
    inner = D["wing_parts"](g)
    g = fn(g, kind, i)
    for x, y in inner:
        if D["solid"](g[y][x]):
            g[y][x] = D["WINGS"][fn.__name__]
    return g


def picture(g):
    """the grid as a picture the pet's size, with the white sticker ring like the friend's own pictures"""
    pad = 1
    img = D["render"](g, pad=pad)
    return img.crop((pad, pad, pad + N, pad + len(g)))


def make(key):
    n = 0
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("오리") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("오리"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        kind = KINDS.get(name, "mood")
        frames = [picture(dress(key, D["grid_of"](s.crop((i * N, 0, i * N + N, N))), kind, i)) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"오리@{key}{name}.png"))
        n += 1
    print("saved", key, n)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
