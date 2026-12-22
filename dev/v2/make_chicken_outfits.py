"""닭 전용 옷을 닭의 모든 그림에 입혀요: 닭@<옷>.png 와 닭@<옷>_<표정·동작>.png.
시안 chicken_outfits_sian.py (2026-12-22 사용자가 고름): 비둘기, 치킨버켓, 멍한수탉(헤이헤이 느낌), 무지개새(칠색조 느낌),
매운닭(불닭 느낌), 티라노(공룡 잠옷: 후드가 위로 1줄 커요, 펫의 skin["rise"]). 이름·로고는 넣지 않아요.
날개 안쪽은 옷 색으로 채우고(원래 닭은 날개를 선으로만 그려서 비어 보였어요), 떨어질 때 펴는 날개 색은 펫의 CHICKEN_WEAR.
닭 그림을 다시 만들면 이것도 다시 돌려요.
    python make_chicken_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
C = runpy.run_path(os.path.join(HERE, "chicken_outfits_sian.py"), run_name="lib")
sys.argv = saved
N = C["N"]
OUTFITS = {"비둘기": C["pigeon"], "치킨버켓": C["bucket"], "멍한수탉": C["derp"], "무지개새": C["rainbow"],
           "매운닭": C["spicy"], "티라노": C["trex"]}
TALL = {"티라노": 1}  # rows added on top for a hood that would not fit when the walk lifts the body a row
KINDS = {"": "walk", "_happy": "happy", "_held": "held", "_sleep": "sleep"}


def dress(key, g, kind, i):
    fn = OUTFITS[key]
    inner, gaps = C["wing_parts"](g)
    up = TALL.get(key, 0)
    g = [[None] * N for _ in range(up)] + g
    g = fn(g, kind, i)
    if fn.__name__ in C["WING"]:
        fill, gap = C["WING"][fn.__name__]
        for x, y in inner:
            if C["solid"](g[y + up][x]):
                g[y + up][x] = fill
        for x, y in gaps:
            if g[y + up][x] == C["RING"]:
                g[y + up][x] = gap
    return g


def picture(g):
    """the grid as a picture the pet's size, with the white sticker ring like the friend's own pictures"""
    pad = 1
    img = C["render"](g, pad=pad)
    return img.crop((pad, pad, pad + N, pad + len(g)))


def make(key):
    n = 0
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("닭") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("닭"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        kind = KINDS.get(name, "mood")
        frames = [picture(dress(key, C["grid_of"](s.crop((i * N, 0, i * N + N, N))), kind, i)) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"닭@{key}{name}.png"))
        n += 1
    print("saved", key, n)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
