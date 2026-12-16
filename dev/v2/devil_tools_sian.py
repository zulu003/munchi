"""The devil's tools (2026-12-16 시안): the user wants the trident to change with its clothes, and the devil below
to look the way they walk (now and then the other way).
    python devil_tools_sian.py <out folder>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
N, P = 23, 12
WHITE = (255, 255, 255, 255)
walk = Image.open(os.path.join(SK, "데빌.png")).convert("RGBA")
LIFT = [0, 1, 2, 1, 0]
SHAFT_X, GROUND = 18, 22  # the trident's shaft, and the lowest row (its foot)

def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
O = "#331010"
# each tool: (art at the top, its colours, the shaft: one colour or (outline, colour) for a fat one,
#             art at the foot or None); the art is centred on the shaft, its top on row 1 (+ the hop)
TOOLS = {
    "러블리": ([".oo.oo.", "oPPoPPo", "oPWPPPo", "oPPPPPo", ".oPPPo.", "..oPo..", "...o..."],
              {"o": O, "P": "#F27BA8", "W": "#FFFFFF"}, "#D39A2A", None, "하트 요술봉"),
    "겨울": (["ooooo", "o...o", "ooooo"], {"o": "#5A3A20"}, "#8A5A3A",
             ([".ooo.", "oBBBo", "oBWBo", "oBBBo", "ooooo"], {"o": "#1F3B66", "B": "#6FA8DC", "W": "#DDEBF7"}), "눈삽"),
    "똑똑이": ([".o.", "oPo", "oPo", "oso", "oso"] + ["oYo"] * 12 + ["oyo", "owo", ".o."],
              {"o": O, "P": "#F29CB4", "s": "#C8CED8", "Y": "#F4C542", "y": "#D39A2A", "w": "#F2D6A2"}, None, None, "큰 연필"),
    "왕실": (["...o...", "..oGo..", ".oGRGo.", "oGRRRGo", ".oGRGo.", "..oGo..", "...o..."],
             {"o": "#8A5A10", "G": "#F4C542", "R": "#E05050"}, "#D39A2A", None, "왕홀"),
    "별빛": (["...o...", "..oYo..", "ooYYYoo", "oYYWYYo", ".oYYYo.", ".oYoYo.", ".oo.oo."],
             {"o": "#8A5A10", "Y": "#FFE27A", "W": "#FFFFFF"}, "#9B7BE0", None, "별 지팡이"),
    "셰프": (["ooooo", "ossso", "oswso", "ossso", "ooooo", "..o.."],
             {"o": "#4A4F5A", "s": "#C8CED8", "w": "#F4F6FA"}, "#8A5A3A", None, "뒤집개"),
    "베프": ([".ooo.", "oPYPo", "oYOYo", "oPYPo", ".ooo.", "..o.."], {"o": "#7A2E4A", "P": "#F7A8C8", "Y": "#FFE27A", "O": "#F29C38"},
             "#4E9443", None, "꽃 한 송이"),
    "산타": ([".oooo.", "oRWRWo", "oWooRo", "oRo...", "oWo...", "oRo..."] + ["oWo...", "oRo..."] * 7 + [".o...."],
             {"o": "#5E1414", "R": "#E05050", "W": "#FFFFFF"}, None, None, "지팡이 사탕"),
    "마녀": (["o"], {"o": "#5A3A20"}, "#8A5A3A",
             ([".oyo.", "ooooo", "oYyYo", "oyYyo", "YyYyY"], {"o": "#5A3A20", "Y": "#F2B53A", "y": "#C98A2A"}), "빗자루"),
    "우비": (["...ooo...", ".ooYYYoo.", "oYYYYYYYo", "oYoYoYoYo", "....o...."], {"o": "#8A6A12", "Y": "#F4C542"}, O,
             (["o..o", ".oo."], {"o": O}), "우산"),
    "밀짚모자": ([".ooo.", "oWWWo", "oWwWo", "oWWWo", ".oWo.", "..o.."], {"o": "#3F6E3A", "W": "#FFFFFF", "w": "#E4EEF2"},
               "#C9A24A", None, "잠자리채"),
    "냄비": (["ooooo", "ossso", ".ooo.", "..o.."], {"o": "#4A4F5A", "s": "#C8CED8"}, "#4A4F5A", None, "국자"),
}

def solid(img, x, y):
    if not (0 <= x < img.width and 0 <= y < img.height):
        return False
    p = img.getpixel((x, y))
    return p[3] > 0 and p[:3] != (255, 255, 255)

def forkless(fr):
    """the devil without its trident: everything right of its body goes"""
    out = fr.copy()
    for x in range(16, N):
        for y in range(N):
            out.putpixel((x, y), (0, 0, 0, 0))
    return out

# ----- the devil below: its face moved toward where it walks, or the other way
# its face on the walking frames: > < eyes rows 14-16, the gritted mouth rows 17-18, cheeks row 17, a drop at x 12
def bottom_turned(fr, dx):
    out = fr.copy()
    src = fr.copy()
    face = {}
    for y in range(14, 19):
        for x in range(3, 14):
            c = src.getpixel((x, y))[:3]
            if c in ((51, 16, 16), (250, 115, 62), (143, 211, 255)):  # the eyes and mouth, the cheeks, the drop
                face[(x, y)] = src.getpixel((x, y))
                out.putpixel((x, y), (232, 39, 39, 255))
    for (x, y), c in face.items():
        if c[:3] == (143, 211, 255):  # the drop goes to the back of its head
            nx = 3 if dx > 0 else 12
            out.putpixel((nx, y), c)
            continue
        nx = x + dx
        if 3 <= nx <= 13:
            out.putpixel((nx, y), c)
    return out

def top_turned(fr, dx):
    """the devil on top looking where it walks (dx > 0) or behind (dx < 0): its face moved over, the shine in
    its eyes on the side away from where it looks"""
    out = fr.copy()
    t = min(y for y in range(N) for x in range(16) if solid(fr, x, y))  # the horn tips
    ey = t + 5  # the eyes' top row
    face = {}
    for y in range(ey, ey + 4):
        for x in range(3, 14):
            c = fr.getpixel((x, y))
            if c[3] and c[:3] in ((0, 0, 0), (255, 255, 255), (51, 16, 16), (250, 115, 62)) and (c[:3] != (51, 16, 16) or y > ey + 1):
                face[(x, y)] = c
                out.putpixel((x, y), (232, 39, 39, 255))
    for (x, y), c in face.items():
        if c[:3] in ((0, 0, 0),) or (c[:3] == (255, 255, 255) and y < ey + 2):
            continue  # the eyes are drawn again below
        nx = min(13, max(3, x + dx))
        out.putpixel((nx, y), c)
    g, w = (0, 0, 0, 255), (255, 255, 255, 255)
    for ex in (5, 10):  # 2x2 eyes, the shine on the back side
        x0 = ex + dx
        back = x0 if dx > 0 else x0 + 1
        for yy in (ey, ey + 1):
            for xx in (x0, x0 + 1):
                out.putpixel((xx, yy), w if (xx == back and yy == ey) else g)
    return out

def tool_px(key, lift):
    """{(x, y): colour} of the tool in a frame whose top devil is lifted by `lift`"""
    top, pal, shaft, foot, _ = TOOLS[key]
    px = {}
    y0 = 1 - lift
    w = len(top[0])
    for j, r in enumerate(top):
        for i, c in enumerate(r):
            if c != ".":
                px[(SHAFT_X - w // 2 + i, y0 + j)] = hexc(pal[c])
    fy = GROUND + 1
    if foot:
        rows, fpal = foot
        fy = GROUND - len(rows) + 1
        fw = len(rows[0])
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c != ".":
                    px[(SHAFT_X - fw // 2 + i, fy + j)] = hexc(fpal[c])
    if shaft:
        for y in range(y0 + len(top), fy):
            px.setdefault((SHAFT_X, y), hexc(shaft))
    return px

def with_rim(img, px):
    for (x, y), c in px.items():
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in px and 0 <= q[0] < img.width and 0 <= q[1] < img.height and img.getpixel(q)[3] == 0:
                img.putpixel(q, WHITE)
    for (x, y), c in px.items():
        if 0 <= x < img.width and 0 <= y < img.height:
            img.putpixel((x, y), c)
    return img

def dressed(fi, key, face=2, top=1):
    fr = walk.crop((fi * N, 0, fi * N + N, N))
    if face:
        fr = bottom_turned(fr, face)
    if top:
        fr = top_turned(fr, top)
    cell = Image.new("RGBA", (N + 2 * P, N + 2 * P), (0, 0, 0, 0))
    if key is None:
        cell.alpha_composite(fr, (P, P))
        return cell
    body = forkless(fr)
    big = Image.new("RGBA", (N + 2 * P, N + 2 * P), (0, 0, 0, 0)); big.alpha_composite(body, (P, P))
    sheet = os.path.join(SK, f"데빌_옷_{key}.png")
    if os.path.exists(sheet):
        s = Image.open(sheet).convert("RGBA"); c = N + 2 * P
        big.alpha_composite(s.crop((fi * c, 0, fi * c + c, c))); big.alpha_composite(s.crop((fi * c, c, fi * c + c, 2 * c)))
    # the tool in its hand, in front of the clothes
    tp = {(x + P, y + P): c for (x, y), c in tool_px(key, LIFT[fi]).items()}
    rim = {q for (x, y) in tp for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if q not in tp}
    for q in rim:
        if big.getpixel(q)[3] == 0 or big.getpixel(q)[:3] == (255, 255, 255):
            big.putpixel(q, WHITE)
    for q, c in tp.items():
        big.putpixel(q, c)
    return big

if __name__ == "__main__":
    Z = 6
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
    sm = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 16)
    keys = list(TOOLS)
    cw, ch = (N + 10) * Z, (N + 14) * Z + 30
    cols = 6
    rows = (len(keys) + cols - 1) // cols
    top_h = ch + 40
    W = cols * cw + 20
    im = Image.new("RGB", (W, top_h + rows * ch + 50), (255, 244, 240)); d = ImageDraw.Draw(im)
    def paste(cell, x, y):
        c = cell.crop((P - 5, P - 9, P + N + 5, P + N + 1))
        big = c.resize((c.width * Z, c.height * Z), Image.NEAREST)
        im.paste(big, (x, y), big)
    d.text((14, 8), "위·아래 데빌이 보는 쪽", font=font, fill=(120, 30, 30))
    for i, (face, top, label) in enumerate(((0, 0, "지금"), (2, 1, "기본: 둘 다 가는 쪽(→)"),
                                           (-2, 1, "가끔: 밑의 애만 딴 데"), (2, -1, "가끔: 위의 애만 뒤돌아봄"))):
        paste(dressed(0, None, face, top), 14 + int(i * cw * 1.4), 40)
        d.text((14 + int(i * cw * 1.4), 40 + ch - 40), label, font=sm, fill=(150, 80, 70))
    y0 = top_h + 10
    d.text((14, y0 - 30), "옷마다 드는 도구 (위 데빌이 들어요, 걷는 칸 0)", font=font, fill=(120, 30, 30))
    for i, k in enumerate(keys):
        r, c = divmod(i, cols)
        x, y = 14 + c * cw, y0 + r * ch
        paste(dressed(0, k), x, y)
        d.text((x + 10, y + ch - 40), f"{k}: {TOOLS[k][4]}", font=sm, fill=(150, 80, 70))
    im.save(os.path.join(OUT, "데빌-도구-시안.png"))
    # a little walk, to see the tools hop with the top devil and the face turn
    frames = []
    pick = ["러블리", "겨울", "왕실", "산타", "마녀", "우비"]
    for t in range(20):
        fi = t // 2 % 5
        g = Image.new("RGB", (len(pick) * cw, ch), (255, 244, 240)); gd = ImageDraw.Draw(g)
        for i, k in enumerate(pick):
            face = -2 if (t // 10) % 2 and i % 2 == 1 else 2
            top = -1 if (t // 10) % 2 and i % 3 == 0 else 1
            cell = dressed(fi, k, face, top).crop((P - 5, P - 9, P + N + 5, P + N + 1))
            big = cell.resize((cell.width * Z, cell.height * Z), Image.NEAREST)
            g.paste(big, (i * cw + 8, 8), big)
            gd.text((i * cw + 14, ch - 34), TOOLS[k][4], font=sm, fill=(150, 80, 70))
        frames.append(g)
    frames[0].save(os.path.join(OUT, "데빌-도구-시안.gif"), save_all=True, append_images=frames[1:], duration=130, loop=0)
    print("saved")
