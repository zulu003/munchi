"""Writes the cat's new pictures into the pet's skins: 고양이_loaf.png (1 frame), 고양이_knead.png (6 frames)."""
import os
from PIL import Image
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cat_sian.py"), encoding="utf-8").read()
ns = {"__name__": "cat", "sys": __import__("sys")}
exec(src[:src.index("Z = 7")].replace("OUT = sys.argv[1] if len(sys.argv) > 1 else \".\"", "OUT = \".\"").replace("os.makedirs(OUT, exist_ok=True)", ""), ns)
skins = os.path.expanduser("~/.claude/pixel-pet/skins")
ns["loaf"](0).save(os.path.join(skins, "고양이_loaf.png"))
N = ns["N"]
sheet = Image.new("RGBA", (N * 6, N))
for i, t in enumerate((0, 0, 0, 3, 3, 3)):
    sheet.paste(ns["knead"](t), (i * N, 0))
sheet.save(os.path.join(skins, "고양이_knead.png"))
print("written")
