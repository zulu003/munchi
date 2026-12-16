"""A new bear drawn from scratch, in the same 3/4 view and light as the other 뭉치 friends (facing right, light from
the top left: a highlight there, a shadow band down the back, darker feet). Three looks. python bear_new_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
N = 22
EMPTY = (0, 0, 0, 0)
WHITE = (255, 255, 255, 255)
def inside(cx, cy, rx, ry, x, y):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1
def make(L, face="idle", step=0):
    reg = [[None] * N for _ in range(N)]   # which part each dot belongs to
    def blob(name, cx, cy, rx, ry, only=None):
        for y in range(N):
            for x in range(N):
                if inside(cx, cy, rx, ry, x, y) and (only is None or reg[y][x] in only):
                    reg[y][x] = name
    hx, hy, hrx, hry = L["head"]
    bx, by, brx, bry = L["body"]
    # back to front: far leg, far ear, body, near leg, head, near ear, muzzle
    legs = [(bx - brx * 0.45, 0), (bx + brx * 0.45, 0)]
    for i, (lx, _) in enumerate(legs):
        up = 1 if (step == 1 and i == 0) or (step == 3 and i == 1) else 0
        blob("leg", lx, N - 2.2 - up, 2.0, 1.7)
    ex, ey, er = L["ears"]
    blob("ear", hx - ex, hy - hry + ey, er, er)
    blob("body", bx, by, brx, bry)
    blob("arm", bx + brx * 0.55, by - 0.2, 1.6, 2.0)
    blob("head", hx, hy, hrx, hry)
    blob("ear", hx + ex * 0.9, hy - hry + ey, er, er)
    for e in (hx - ex, hx + ex * 0.9):
        blob("inner", e + 0.1, hy - hry + ey + 0.3, er * 0.48, er * 0.48, only={"ear"})
    mx, my = hx + hrx * 0.78, hy + hry * 0.38  # the snout pokes out a little past the cheek
    blob("muzzle", mx, my, L["muzzle"][0], L["muzzle"][1])
    blob("tummy", bx + 0.8, by + 0.6, brx * 0.55, bry * 0.6, only={"body"})
    col = L["col"]
    img = Image.new("RGBA", (N, N), EMPTY); px = img.load()
    def solid(x, y):
        return 0 <= x < N and 0 <= y < N and reg[y][x] is not None
    for y in range(N):
        for x in range(N):
            r = reg[y][x]
            if r is None:
                continue
            if not all(solid(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = col["line"]; continue
            # where one part meets another lower in the stack: a soft shadow line (head over body, near leg...)
            below = reg[y - 1][x] if y else None
            base = {"muzzle": "light", "tummy": "light", "inner": "inner"}.get(r, "fur")
            c = col[base]
            left_edge = not solid(x - 2, y) or not solid(x - 1, y)
            top_edge = not solid(x, y - 2)
            if r in ("leg",):
                c = col["shade"]
            elif base == "fur" and (left_edge or (r == "head" and below is None and False)):
                c = col["shade"]
            elif base == "fur" and top_edge and x < hx + 1:
                c = col["hi"]
            if r == "body" and y > 0 and reg[y - 1][x] == "head":
                c = col["shade"]  # under the chin
            if r == "arm":
                c = col["shade"] if not solid(x + 1, y + 1) or reg[y][x - 1] == "body" else col["fur"]
            px[x, y] = c
    # face
    ey0 = int(hy - hry * 0.05)
    eyes = [int(hx - 0.6), int(hx + 3.2)]
    for e in eyes:
        if face == "happy":
            px[e, ey0 + 1] = col["line"]; px[e + 1, ey0] = col["line"]; px[e + 2, ey0 + 1] = col["line"]
        else:
            px[e, ey0] = px[e + 1, ey0] = px[e, ey0 + 1] = (0, 0, 0, 255)
            px[e + 1, ey0 + 1] = WHITE
    nx, ny = int(mx + 1), int(my - 1)
    px[nx, ny] = px[nx + 1, ny] = col["nose"]
    px[nx, ny + 1] = col["line"]
    if face == "happy":
        px[nx - 1, ny + 2] = col["line"]; px[nx, ny + 2] = col["mouth"]
    if col.get("cheek"):
        px[eyes[0] - 1, ey0 + 2] = px[eyes[0], ey0 + 2] = col["cheek"]
    if L.get("bib"):
        for x in range(N):
            for y in range(N):
                if reg[y][x] == "body" and y > 0 and reg[y - 1][x] == "head" and px[x, y] != col["line"]:
                    px[x, y] = (214, 70, 70, 255)
    out = img.copy(); o = out.load()
    for y in range(N):
        for x in range(N):
            if px[x, y][3] == 0 and any(0 <= x + dx < N and 0 <= y + dy < N and px[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = WHITE
    if step % 2:
        s = Image.new("RGBA", (N, N), EMPTY); s.alpha_composite(out.crop((0, 0, N, N - 1)), (0, 1)); out = s
    return out
BROWN = {"line": (70, 38, 24, 255), "fur": (176, 112, 74, 255), "shade": (138, 84, 54, 255), "hi": (204, 146, 104, 255),
         "light": (232, 190, 150, 255), "inner": (226, 150, 128, 255), "nose": (60, 34, 24, 255), "mouth": (200, 90, 100, 255),
         "cheek": (240, 146, 146, 255)}
HONEY = {"line": (96, 54, 22, 255), "fur": (220, 156, 72, 255), "shade": (184, 118, 48, 255), "hi": (240, 190, 110, 255),
         "light": (252, 228, 178, 255), "inner": (244, 178, 140, 255), "nose": (80, 44, 20, 255), "mouth": (210, 90, 90, 255),
         "cheek": (246, 140, 120, 255)}
LOOKS = {
    "가. 동글 포근": {"col": BROWN, "head": (9.6, 8.2, 7.0, 5.6), "body": (9.8, 15.8, 5.8, 3.9), "ears": (4.6, 1.4, 2.2), "muzzle": (2.6, 1.8)},
    "나. 머리 큰 꼬마": {"col": BROWN, "head": (9.4, 8.6, 7.8, 6.4), "body": (9.8, 17.0, 4.8, 2.9), "ears": (5.6, 1.6, 2.2), "muzzle": (2.8, 2.0)},
    "다. 꿀빛 곰": {"col": HONEY, "head": (9.6, 8.2, 7.0, 5.6), "body": (9.8, 15.8, 5.8, 3.9), "ears": (4.6, 1.4, 2.2), "muzzle": (2.6, 1.8), "bib": True},
}
if __name__ == "__main__":
    Z = 8
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    W, H2 = 330, 300
    old = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
    frames = []
    for t in range(16):
        im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
        d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
        pics = [old.crop(((t // 2 % 5) * 20, 0, (t // 2 % 5) * 20 + 20, 20))]
        pics += [make(L, "happy" if t >= 12 else "idle", (t // 2) % 4) for L in LOOKS.values()]
        for i, (pic, name) in enumerate(zip(pics, ["지금 곰"] + list(LOOKS))):
            if i:
                d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
            d.text((W * i + 20, 14), name, font=font, fill=(32, 32, 40))
            big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
            im.paste(big, (W * i + W // 2 - big.width // 2, H2 - 40 - big.height), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "새곰-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    still = Image.new("RGB", (W * 4, 210), (214, 228, 238))
    x = 10
    for L in LOOKS.values():
        for face in ("idle", "happy"):
            big = make(L, face).resize((N * 8, N * 8), Image.NEAREST)
            still.paste(big, (x, 15), big); x += N * 8 + 6
        x += 24
    still.save(os.path.join(OUT, "새곰-시안-장면.png"))
    print("saved")
