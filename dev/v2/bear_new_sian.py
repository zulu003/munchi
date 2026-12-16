"""A new bear drawn from scratch: three looks to pick from. python bear_new_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
N = 20
EMPTY = (0, 0, 0, 0)
WHITE = (255, 255, 255, 255)
def inside(cx, cy, rx, ry, x, y):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1
def make(look, face="idle", step=0):
    fur, shade, line, light, inner, cheek, extra = look["fur"], look["shade"], look["line"], look["light"], look["inner"], look["cheek"], look.get("extra")
    g = [[None] * N for _ in range(N)]
    def fill(cx, cy, rx, ry, c, only=False):
        for y in range(N):
            for x in range(N):
                if inside(cx, cy, rx, ry, x, y) and (not only or g[y][x] is not None):
                    g[y][x] = c
    hx, hy, hrx, hry = look["head"]
    bx, by, brx, bry = look["body"]
    bob = 1 if step % 2 else 0
    # feet, body, arms, ears, head (back to front)
    for fx in (bx - brx * 0.5, bx + brx * 0.5):
        lift = 1 if (step == 1 and fx < bx) or (step == 3 and fx > bx) else 0
        fill(fx, N - 1.6 - lift, 1.9, 1.5, shade)
    fill(bx, by, brx, bry, fur)
    fill(bx, by + bry * 0.35, brx * 0.55, bry * 0.6, light, only=True)  # tummy
    for ax in (bx - brx + 0.4, bx + brx - 0.4):
        fill(ax, by - 0.3, 1.5, 1.9, shade)
    ex, ey, er = look["ears"]
    for cx in (hx - ex, hx + ex):
        fill(cx, hy - hry + ey, er, er, fur)
        fill(cx, hy - hry + ey + 0.2, er * 0.5, er * 0.5, inner)
    fill(hx, hy, hrx, hry, fur)
    fill(hx, hy + hry * 0.45, hrx * 0.38, hry * 0.32, light)  # muzzle
    if extra == "bib":
        for x in range(int(bx - 2), int(bx + 2) + 1):
            if g[int(hy + hry)][x] is not None:
                g[int(hy + hry)][x] = (225, 80, 70, 255)
    img = Image.new("RGBA", (N, N), EMPTY)
    for y in range(N):
        for x in range(N):
            if g[y][x] is not None:
                edge = any(not (0 <= x + dx < N and 0 <= y + dy < N) or g[y + dy][x + dx] is None
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                img.putpixel((x, y), line if edge else g[y][x])
    px = img.load()
    # face
    ey0 = int(hy + look["eye_y"])
    lx, rx_ = int(hx - look["eye_gap"]), int(hx + look["eye_gap"] - 0.5)
    if face == "happy":
        for ex_ in (lx, rx_):
            px[ex_ - 1, ey0 + 1] = line; px[ex_, ey0] = line; px[ex_ + 1, ey0 + 1] = line
    else:
        for ex_ in (lx, rx_):
            px[ex_, ey0] = (20, 14, 10, 255); px[ex_, ey0 + 1] = (20, 14, 10, 255)
            if look.get("shine"):
                px[ex_, ey0] = (255, 255, 255, 255) if False else px[ex_, ey0]
    nx, ny = int(hx - 0.5), int(hy + hry * 0.3)
    px[nx, ny] = (40, 25, 18, 255); px[nx + 1, ny] = (40, 25, 18, 255)
    if face == "happy":
        px[nx, ny + 1] = line; px[nx + 1, ny + 1] = line
        px[nx - 1, ny + 1] = line if False else px[nx - 1, ny + 1]
    else:
        px[nx, ny + 1] = line if look.get("mouth_left") else px[nx, ny + 1]
        px[nx + 1, ny + 1] = line
    if cheek:
        for cx in (lx - 1, rx_ + 1):
            if px[cx, ey0 + 2][3]:
                px[cx, ey0 + 2] = cheek
    # white outer outline, like every 뭉치
    out = img.copy(); o = out.load()
    for y in range(N):
        for x in range(N):
            if px[x, y][3] == 0 and any(0 <= x + dx < N and 0 <= y + dy < N and px[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = WHITE
    if bob:
        shifted = Image.new("RGBA", (N, N), EMPTY); shifted.alpha_composite(out.crop((0, 0, N, N - 1)), (0, 1)); out = shifted
    return out
LOOKS = {
    "가. 동글 포근": {"fur": (168, 108, 72, 255), "shade": (128, 78, 50, 255), "line": (62, 34, 20, 255),
                  "light": (222, 178, 138, 255), "inner": (222, 160, 130, 255), "cheek": (240, 140, 140, 255),
                  "head": (10, 7.6, 7.2, 5.8), "body": (10, 15.2, 5.2, 3.6), "ears": (5.0, 1.2, 2.1),
                  "eye_y": 0.2, "eye_gap": 2.8},
    "나. 머리 큰 꼬마": {"fur": (150, 98, 66, 255), "shade": (112, 70, 46, 255), "line": (55, 30, 18, 255),
                    "light": (230, 196, 160, 255), "inner": (236, 170, 150, 255), "cheek": (246, 132, 140, 255),
                    "head": (10, 8.0, 8.0, 6.0), "body": (10, 16.6, 4.2, 2.5), "ears": (5.6, 1.5, 2.0),
                    "eye_y": 0.6, "eye_gap": 3.4},
    "다. 꿀빛 곰": {"fur": (214, 150, 70, 255), "shade": (176, 112, 46, 255), "line": (92, 52, 20, 255),
                 "light": (250, 222, 170, 255), "inner": (246, 196, 150, 255), "cheek": (246, 130, 110, 255),
                 "head": (10, 7.6, 7.0, 5.7), "body": (10, 15.3, 5.0, 3.5), "ears": (4.8, 1.2, 2.0),
                 "eye_y": 0.2, "eye_gap": 2.7, "extra": "bib"},
}
Z = 8
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
W, H2 = 330, 300
frames = []
for t in range(16):
    im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
    d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
    old = Image.open(os.path.expanduser("~/.claude/munchi-repo/dev/v2/penguin_orig/../../../../pixel-pet/skins/곰돌이.png")).convert("RGBA") if False else \
        Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
    pics = [old.crop(((t // 2 % 5) * N, 0, (t // 2 % 5) * N + N, N))]
    names = ["지금 곰"] + list(LOOKS)
    for name in LOOKS:
        pics.append(make(LOOKS[name], "happy" if t % 16 >= 12 else "idle", (t // 2) % 4))
    for i, (pic, name) in enumerate(zip(pics, names)):
        if i:
            d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
        d.text((W * i + 20, 14), name, font=font, fill=(32, 32, 40))
        big = pic.resize((N * Z, N * Z), Image.NEAREST)
        im.paste(big, (W * i + W // 2 - N * Z // 2, H2 - 40 - N * Z), big)
    frames.append(im)
frames[0].save(os.path.join(OUT, "새곰-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
still = Image.new("RGB", (W * 4, 200), (214, 228, 238))
x = 10
for name in LOOKS:
    for face in ("idle", "happy"):
        big = make(LOOKS[name], face).resize((N * 8, N * 8), Image.NEAREST)
        still.paste(big, (x, 20), big); x += N * 8 + 6
    x += 30
still.save(os.path.join(OUT, "새곰-시안-장면.png"))
print("saved")
