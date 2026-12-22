"""고양이 오른쪽 귀 고치기 (2026-12-22 사용자): 고양이는 오른쪽으로 살짝 돈 모습이라 오른쪽 귀는 뒤쪽이 보여요.
그런데 그림마다 그 귀 안에 분홍 점(속귀)이 찍혀 있었어요. 칸마다 오른쪽 절반의 분홍 속귀 점을 털 색으로 바꿔요.
    python fix_cat_ear.py [skins 폴더]   (기본: 펫의 skins 폴더)"""
import os, sys
from PIL import Image
SK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/pixel-pet/skins")
N = 23
EAR_IN, FUR = (242, 166, 184), (158, 163, 181)
done = 0
for f in sorted(os.listdir(SK)):
    if not (f.startswith("고양이") and f.endswith(".png")) or "@" in f:
        continue
    im = Image.open(os.path.join(SK, f)).convert("RGBA")
    n = 0
    for y in range(min(im.height, 12)):  # the ears are in the top rows only
        for x in range(im.width):
            p = im.getpixel((x, y))
            if p[3] and p[:3] == EAR_IN and x % N >= 12:
                im.putpixel((x, y), FUR + (255,))
                n += 1
    if n:
        im.save(os.path.join(SK, f))
        done += 1
        print(f, n)
print("fixed", done, "pictures")
