import sys, os, json
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
LOOKS = ["happy", "love", "oops", "sleepy", "angry", "cry", "star", "meh", "confused", "sneeze", "eat"]
WALKING = {"base", "happy", "meh"}
def frames_of(path, keep_all):
    im = Image.open(path).convert("RGBA"); size = im.height
    out = []
    for i in range(im.width // size if keep_all else 1):
        paths = {}
        for y in range(size):
            x = 0
            while x < size:
                p = im.getpixel((i * size + x, y))
                if p[3] == 0:
                    x += 1; continue
                run = 1
                while x + run < size and im.getpixel((i * size + x + run, y)) == p:
                    run += 1
                paths.setdefault(f"#{p[0]:02x}{p[1]:02x}{p[2]:02x}", []).append(f"M{x} {y}h{run}v1h-{run}z")
                x += run
        out.append("".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in paths.items()))
    return size, out
def by_time(n):
    try: return [look for _, look in json.load(open(os.path.join(src, n + ".json"), encoding="utf-8")).get("by_time", [])]
    except (OSError, ValueError, AttributeError): return []
skins = {}
for n in sorted(f[:-4] for f in os.listdir(src) if f.endswith(".png") and "_" not in f):
    if n in skip: continue
    # the panel shows the friend itself, never its clothes (the pet writes look = the plain one): only looks by the hour
    if "@" in n and n not in [b[:-4] if b.endswith(".png") else b for b in by_time(n.split("@")[0])]: continue
    size, base = frames_of(os.path.join(src, n + ".png"), True)
    looks = {"base": base}
    for m in LOOKS:
        p = os.path.join(src, f"{n}_{m}.png")
        if os.path.exists(p):
            looks[m] = frames_of(p, m in WALKING or (m == "eat" and n == "곰돌이"))[1]
    skins[n] = {"size": size, "looks": looks}
with open(dst, "w", encoding="utf-8") as f:
    f.write("// Generated from the desktop pet's skins (~/.claude/pixel-pet/skins), faces added.\n")
    f.write("// Art: every friend drawn for 뭉치 (곰돌이·강아지 since 2026-12, no assets), in the style of CazBee's animals.\n")
    f.write("export type Skin = { size: number; looks: Record<string, string[]> }\n")
    f.write("export const SKINS: Record<string, Skin> = " + json.dumps(skins, ensure_ascii=False) + "\n")
print(len(skins), "skins", os.path.getsize(dst))
