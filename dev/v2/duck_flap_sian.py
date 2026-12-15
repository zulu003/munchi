"""The duck flapping on the way down: two ways. python duck_flap_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
sheet = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/오리.png")).convert("RGBA")
base = sheet.crop((0, 0, 19, 19))
A, B, C, D, E = (255, 255, 255, 255), (74, 53, 14, 255), (255, 204, 75, 255), (255, 230, 138, 255), (211, 166, 53, 255)
PAL = {"A": A, "B": B, "C": C, "D": D, "E": E}
def put(img, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in PAL and 0 <= x + i < img.width and 0 <= y + j < img.height:
                img.putpixel((x + i, y + j), PAL[ch])
def body_without_wing():
    b = base.copy()
    # the folded wing (rows 11-13, the E outline) is painted over with body colour
    for y in range(11, 14):
        for x in range(5, 12):
            if b.getpixel((x, y))[:3] == E[:3]:
                b.putpixel((x, y), C)
    return b
# A: both wings out at the sides (a wider picture, 27 px)
def wings_out(up):
    img = Image.new("RGBA", (27, 19), (0, 0, 0, 0))
    img.alpha_composite(body_without_wing(), (4, 0))
    left_up = ["..AA", ".ABB", "ABCB", "ABCB", ".ABB", "..AA"] if up else []
    if up:
        put(img, 0, 6, ["...AA", "..ABB", ".ABDB", "ABCCB", "ABCBA", ".AA.."])
        put(img, 22, 6, ["AA...", "BBA..", "BDBA.", "BCCBA", "ABCBA", "..AA."])
    else:
        put(img, 0, 10, [".AA..", "ABCBA", "ABCCB", ".ABDB", "..ABB", "...AA"])
        put(img, 22, 10, ["..AA.", "ABCBA", "BCCBA", "BDBA.", "BBA..", "AA..."])
    return img
# B: the near wing flaps inside the round body (same size as now)
def wing_inside(up):
    """The folded wing itself lifts up and drops back, with a tip that sticks out when up."""
    img = body_without_wing()
    wing = [(x, y) for y in range(11, 14) for x in range(5, 12) if base.getpixel((x, y))[:3] == E[:3]]
    dy = -3 if up else 0
    for x, y in wing:
        img.putpixel((x, y + dy), E)
    if up:
        put(img, 3, 7, ["B", "B"])
        img.putpixel((4, 8), D)
    return img
Z = 6
W, H = 520, 300
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 20)
frames = []
for t in range(36):
    im = Image.new("RGB", (W * 2, H * 2), (196, 214, 226))
    d = ImageDraw.Draw(im)
    d.rectangle((0, H * 2 - 60, W * 2, H * 2), fill=(60, 66, 78))
    d.line((W, 0, W, H * 2 - 60), fill=(170, 190, 205), width=4)
    d.text((30, 20), "가. 양쪽 날개를 펼쳐 파닥", font=font, fill=(32, 32, 40))
    d.text((W + 30, 20), "나. 몸 안에서 날개만 파닥", font=font, fill=(32, 32, 40))
    d.text((30, 60), "더 잘 보여요 · 그림이 조금 넓어져요", font=small, fill=(90, 100, 120))
    d.text((W + 30, 60), "지금 크기 그대로 · 조금 덜 보여요", font=small, fill=(90, 100, 120))
    y = 110 + (t % 36) * 11
    landed = y > H * 2 - 60 - 19 * Z
    y = min(y, H * 2 - 60 - 19 * Z)
    up = (t // 2) % 2 == 0 and not landed
    for col, pic in ((0, wings_out(up) if not landed else wings_out(False)), (1, wing_inside(up) if not landed else base)):
        if landed and col == 0:
            p = Image.new("RGBA", (27, 19), (0, 0, 0, 0)); p.alpha_composite(base, (4, 0)); pic = p
        big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
        x = col * W + W // 2 - big.width // 2
        im.paste(big, (x, int(y)), big)
    if not landed:
        for col in (0, 1):
            d.text((col * W + W // 2 + 90, int(y) - 10), "파닥파닥~", font=small, fill=(40, 60, 80))
    frames.append(im)
frames += [frames[-1]] * 8
frames[0].save(os.path.join(OUT, "오리-파닥.gif"), save_all=True, append_images=frames[1:], duration=90, loop=0)
# a still: both frames side by side, big
still = Image.new("RGB", (4 * 27 * 8 + 100, 19 * 8 + 40), (214, 228, 238))
for i, pic in enumerate((wings_out(True), wings_out(False))):
    big = pic.resize((27 * 8, 19 * 8), Image.NEAREST); still.paste(big, (20 + i * (27 * 8 + 20), 20), big)
for i, pic in enumerate((wing_inside(True), wing_inside(False))):
    big = pic.resize((19 * 8, 19 * 8), Image.NEAREST); still.paste(big, (2 * (27 * 8 + 20) + 40 + i * (19 * 8 + 20), 20), big)
still.save(os.path.join(OUT, "오리-파닥-장면.png"))
print("saved")
