"""토끼 전용 옷을 토끼의 모든 그림에 입혀요: 토끼@<옷>.png 와 토끼@<옷>_<표정·동작>.png.
시안 bunny_outfits_sian.py (2026-12-22 사용자가 고름): 달토끼(우주비행사: 유리 헬멧, 귀 덮개, 우주복, 산소통),
마술모자(까만 마술 모자에 쏙), 당근(머리부터 발끝까지 당근, 얼굴만 빼꼼, 귀 사이 잎), 시계토끼(빨간 조끼, 나비넥타이,
회중시계), 경찰(남색 제복, 배지, 벨트, 귀가 뚫고 나온 모자). 토끼 그림을 다시 만들면 이것도 다시 돌려요.
    python make_bunny_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
B = runpy.run_path(os.path.join(HERE, "bunny_outfits_sian.py"), run_name="lib")
sys.argv = saved
N = B["N"]
OUTFITS = {"달토끼": B["moon"], "마술모자": B["magic"], "당근": B["carrot"], "시계토끼": B["clock"], "경찰": B["police"]}
KINDS = {"": "walk", "_happy": "happy", "_held": "held", "_groom": "groom", "_sleep": "sleep"}


def picture(g):
    """the grid as a picture the pet's size, with the white sticker ring like the friend's own pictures"""
    pad = 1
    img = B["render"](g, pad=pad)
    return img.crop((pad, pad, pad + N, pad + len(g)))


def make(key):
    n = 0
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("토끼") and f.endswith(".png")) or "@" in f or "_옷_" in f:
            continue
        name = f[len("토끼"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        kind = KINDS.get(name, "mood")
        frames = [picture(OUTFITS[key](B["grid_of"](s.crop((i * N, 0, i * N + N, N))), kind, i)) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"토끼@{key}{name}.png"))
        n += 1
    print("saved", key, n)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
