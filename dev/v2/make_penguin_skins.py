"""The penguin's waddle, baked into its walking pictures: frames 1-4 of 펭귄.png and of each mood sheet are tipped
a few degrees toward the foot that is down. The untouched pictures are kept in penguin_orig/ (made the first time),
so this can run again and again."""
import os, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(HERE, "penguin_orig")
SKINS = os.path.expanduser("~/.claude/pixel-pet/skins")
LEAN = [-4, 0, 4, 0]
N = 19
os.makedirs(ORIG, exist_ok=True)
names = [n for n in os.listdir(SKINS) if n.startswith("펭귄") and n.endswith(".png") and "_slide" not in n]
for n in names:
    if not os.path.exists(os.path.join(ORIG, n)):
        shutil.copy(os.path.join(SKINS, n), os.path.join(ORIG, n))
for n in names:
    sheet = Image.open(os.path.join(ORIG, n)).convert("RGBA")
    if sheet.width != N * 5 or sheet.height != N:
        continue
    out = sheet.copy()
    for i in range(1, 5):
        frame = sheet.crop((i * N, 0, i * N + N, N))
        tipped = frame.rotate(LEAN[i - 1], resample=Image.NEAREST, center=(N / 2, N - 0.5))
        out.paste(Image.new("RGBA", (N, N)), (i * N, 0))
        out.alpha_composite(tipped, (i * N, 0))
    out.save(os.path.join(SKINS, n))
    print("tipped", n)
