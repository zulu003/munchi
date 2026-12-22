"""돼지 전용 옷을 돼지의 모든 그림에 입혀요: 돼지@<옷>.png 와 돼지@<옷>_<표정·동작>.png.
시안 pig_outfits_sian.py (2026-12-22 사용자가 고름): 돼지 저금통, 멧돼지, 황금 돼지, 얼룩돼지(피글린 느낌: 얼룩 피부, 금귀걸이, 엄니, 가죽 옷; 이름은 쓰지 않아요),
리본 돼지(목에 감은 빨간 리본, 목 뒤 큰 리본, 심드렁한 눈), 갑옷 돼지(강철 투구와 판금, 큰 눈, 튀어나온 코).
돼지 그림은 23칸이고 잠 그림은 거꾸로 뒤집혀 있어요. 돼지 그림을 다시 만들면 이것도 다시 돌려요.
    python make_pig_outfits.py [skins 폴더] [옷 이름 ...]   (기본: 펫의 skins 폴더, 모든 옷)"""
import os, runpy, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
ONLY = sys.argv[2:]
saved, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, "옷-시안")]
D = runpy.run_path(os.path.join(HERE, "pig_outfits_sian.py"), run_name="lib")
sys.argv = saved
N = D["N"]
OUTFITS = {"저금통": D["bank"], "멧돼지": D["boar"], "황금돼지": D["gold"], "얼룩돼지": D["piglin"],
           "리본돼지": D["ribbon"], "갑옷돼지": D["armour"]}
KINDS = {"": "walk", "_happy": "happy", "_held": "held", "_sleep": "sleep"}


def picture(g):
    """the grid as a picture the pet's size, with the white sticker ring like the friend's own pictures"""
    pad = 1
    img = D["render"](g, pad=pad)
    return img.crop((pad, pad, pad + N, pad + len(g)))


def make(key):
    n = 0
    for f in sorted(os.listdir(SK)):
        if not (f.startswith("돼지") and f.endswith(".png")) or "@" in f:
            continue
        name = f[len("돼지"):-4]
        s = Image.open(os.path.join(SK, f)).convert("RGBA")
        kind = KINDS.get(name, "mood")
        frames = [picture(OUTFITS[key](D["grid_of"](s.crop((i * N, 0, i * N + N, N))), kind, i)) for i in range(s.width // N)]
        out = Image.new("RGBA", (s.width, frames[0].height), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            out.alpha_composite(fr, (i * N, 0))
        out.save(os.path.join(SK, f"돼지@{key}{name}.png"))
        n += 1
    print("saved", key, n)


if __name__ == "__main__":
    for key in ONLY or list(OUTFITS):
        make(key)
