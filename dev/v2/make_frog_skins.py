"""The frog's acts, made from the drafts in frog_sian.py: 개구리_tongue (24 pictures: watch the fly, mouth open, tongue out,
munch), 개구리_croak (16, looped), 개구리_crouch (3: squashing down before the jump), 개구리_stretch (1: in the air),
개구리_land (1: squashed on landing). Only what is inside the frog's own square goes in the pictures: the far end of the
tongue and the fly are drawn by the pet beside it (FROG_REACH)."""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["frog_sian.py", os.path.join(HERE, "_tmp")]
g = {"__file__": os.path.join(HERE, "frog_sian.py"), "__name__": "frog"}
exec(open(os.path.join(HERE, "frog_sian.py"), encoding="utf-8").read().split("Z = 6")[0], g)
N, PADL, PADT = g["N"], g["PADL"], g["PADT"]
SKINS = os.path.expanduser("~/.claude/pixel-pet/skins")
def inside(pic):
    return pic.crop((PADL, PADT, PADL + N, PADT + N))
def sheet(name, pics):
    out = Image.new("RGBA", (N * len(pics), N))
    for i, p in enumerate(pics):
        out.alpha_composite(p, (i * N, 0))
    out.save(os.path.join(SKINS, f"개구리_{name}.png"))
    print(name, len(pics))
sheet("tongue", [inside(g["tongue"](k)) for k in range(24)])
sheet("croak", [inside(g["croak"](k)) for k in range(16)])
base = g["base"]
sheet("crouch", [base, g["squash"](base, -1), g["squash"](base, -2)])
sheet("stretch", [g["squash"](base, 2)])
sheet("land", [g["squash"](base, -1)])
p = os.path.join(SKINS, "개구리.json")
spec = json.load(open(p, encoding="utf-8"))
spec["acts"] = ["tongue", "croak", "crouch", "stretch", "land"]
spec["loops"] = ["croak"]
json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False)
