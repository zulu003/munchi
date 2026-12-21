"""곰돌이만의 옷 시안 (2026-12-21): 꿀단지 멜빵바지.
공통 옷을 위에 얹는 대신, 곰의 몸(통통한 배, 짧은 다리, 꼬리, 앞발)에 맞춰 칸마다 다시 찍고,
동작마다 옷이 다르게 움직여요(걷기: 밑단·손수건 흔들, 들기: 바지가 처짐, 꿀 냠냠: 앞판에 꿀 뚝,
배 통통: 단추 들썩, 기지개: 멜빵이 툭 풀렸다 다시 걸기, 잠: 엎드린 등에 멜빵).
    python bear_overalls_sian.py [out folder]     (저장소의 desktop/skins 그림만 읽어요)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
os.makedirs(OUT, exist_ok=True)
N = 25
# the bear's own moves (honey, pat, yawn) are drawn by bear_moves_sian.py on its base picture: reuse them,
# reading the pictures from this repository instead of the pet's folder
def _moves():
    src = open(os.path.join(HERE, "bear_moves_sian.py"), encoding="utf-8").read()
    src = src.replace('os.path.expanduser("~/.claude/pixel-pet/skins")', repr(SK))
    head, tail = src.split("if __name__ ==", 1)
    lib = head + "# ----- the pictures the pet uses" + tail.split("# ----- the pictures the pet uses", 1)[1]
    g = {"__name__": "bear_moves", "sys": sys}
    saved, sys.argv = sys.argv, [sys.argv[0], OUT]
    try:
        exec(lib, g)
    finally:
        sys.argv = saved
    return g


MV = _moves()

FUR_OUT = (96, 56, 24)
WHITE = (255, 255, 255)
# denim, a little soft so it sits well with the honey fur
DEN = {"n": (44, 56, 104), "k": (70, 100, 164), "d": (98, 138, 204), "l": (150, 186, 236), "c": (196, 220, 248),
       "y": (255, 214, 90), "Y": (232, 160, 40), "s": (255, 236, 170),
       "r": (230, 70, 80), "R": (150, 36, 48), "p": (255, 170, 170)}


def legrow(img):
    """the row where the two legs part (a run of outline between them)"""
    for y in range(N - 1, 0, -1):
        run = best = 0
        for x in range(4, 21):
            run = run + 1 if img.getpixel((x, y))[:3] == FUR_OUT and img.getpixel((x, y))[3] else 0
            best = max(best, run)
        if best >= 5:
            return y
    return 22


def solid(img, x, y):
    return 0 <= x < img.width and 0 <= y < img.height and img.getpixel((x, y))[3] > 0 and img.getpixel((x, y))[:3] != WHITE


def ring(img):
    """the white sticker edge again, round the bear and its clothes together"""
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3] == 0 and any(solid(img, x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), WHITE + (255,))
    return out


def strip_ring(img):
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[:3] == WHITE and img.getpixel((x, y))[3]:
                if not any(solid(img, x + a, y + b) and img.getpixel((x + a, y + b))[:3] != WHITE
                           for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < img.width and 0 <= y + b < img.height) or True:
                    # the outer white ring only: white cells that touch the outside
                    if any(not (0 <= x + a < img.width and 0 <= y + b < img.height) or img.getpixel((x + a, y + b))[3] == 0
                           for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        out.putpixel((x, y), (0, 0, 0, 0))
    return out


def put(img, x, y, ch):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), DEN[ch] + (255,))


# a little red bandana poking out of the back pocket, under the tail: x, y from where the legs part
HANKY = {"swing": {0: {(3, -1): "R", (2, -1): "r", (1, -1): "r", (0, -1): "r", (2, 0): "r", (1, 0): "p", (1, 1): "R"},
                   1: {(3, -1): "R", (2, -1): "r", (1, -1): "r", (2, 0): "p", (1, 0): "r", (2, 1): "r", (2, 2): "R"},  # swung in
                   -1: {(3, -1): "R", (2, -1): "r", (1, -1): "p", (0, -1): "r", (1, 0): "r", (0, 0): "R", (0, 1): "R"}},  # flung out
         "hang": {(3, -1): "R", (2, -1): "r", (2, 0): "p", (1, 0): "r", (2, 1): "r", (2, 2): "r", (2, 3): "R"}}
BIB = ["yllllllY",  # gold buttons at the corners, a light hem
       "nddkkddn",  # the honey-drop pocket
       "ndkyykdn",
       "nddkYddn"]


def dress(frame, sway=0, tall=0, held=False, strap_off=None, buttons_up=False, drips=(), bulge=False):
    """꿀단지 멜빵바지 on one 25x25 bear frame (facing right). Everything is placed from where its legs part (R),
    so it follows the bob of each step; the bib sits between the two front paws (x 9 and 18), under the chin,
    and grows when the bear stretches."""
    img = strip_ring(frame.convert("RGBA"))
    R = legrow(img)
    src = img.copy()
    # short pants: two rows over the tummy and hips (not the tail), rolled-up cuffs on the leg row
    for y in (R - 2, R - 1, R):
        xs = [x for x in range(4, N) if solid(src, x, y)]
        if not xs:
            continue
        x0, x1 = min(xs), max(xs)
        for x in xs:
            c = src.getpixel((x, y))[:3]
            if y == R:
                put(img, x, y, "n" if c == FUR_OUT else "c")
            elif c == FUR_OUT:
                put(img, x, y, "n")
            else:  # shade like the fur: darker toward the back, a shine on the round tummy
                put(img, x, y, "k" if x <= x0 + 2 or x == x1 - 1 else ("l" if (x, y) in ((x1 - 3, R - 2), (x1 - 2, R - 2)) else "d"))
        if bulge and y < R:  # 배 통통: the full tummy pushes the pants out a dot
            put(img, x1 + 1, y, "n"); put(img, x1, y, "k")
    if held:  # hanging in the air: the pants slip down over the feet a little
        for x in range(4, 21):
            if solid(src, x, R + 1) and solid(src, x, R):
                put(img, x, R + 1, "n" if src.getpixel((x, R))[:3] == FUR_OUT else "c")
    # the bib: under the chin to the waist, as tall as the stretch
    rows = BIB[:1] + [BIB[1].replace("kk", "dd")] * tall + BIB[1:]
    top = R - 3 - len(rows) + 1
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            x, y = 10 + i, top + j
            if j == 0 and buttons_up and ch in "yY":
                put(img, x, y, "l"); put(img, x, y - 1, "y")
            elif j == 0 and strap_off is not None and i == 7:
                put(img, x, y, "l")
            else:
                put(img, x, y, ch)
    # straps up over the shoulders, then behind the big head
    put(img, 10, top - 1 - (1 if buttons_up else 0), "k")
    if strap_off is not None:  # stretched too far: the front strap pops and hangs down the side, button and all
        swing = strap_off
        for j in range(3):
            put(img, 19 + (swing if j == 2 else 0), top + j, "k")
        put(img, 19 + swing, top + 3, "y")
    else:
        put(img, 18, top - 1 - (1 if buttons_up else 0), "k")
    for x, y in drips:  # honey dripped on the bib: a runny drop with a shine
        put(img, x, R + y, "Y"); put(img, x, R + y + 1, "y")
    for (x, y), ch in (HANKY["hang"] if held else HANKY["swing"][sway]).items():
        if not solid(src, x, R + y) or x >= 3:
            put(img, x, R + y, ch)
    return ring(img)


def dress_sleep(frame):
    """the bear asleep on its tummy, head to the right: the back of the overalls, one strap across its back"""
    img = strip_ring(frame.convert("RGBA"))
    src = img.copy()
    for y in range(14, 24):
        for x in range(0, 12):
            if solid(src, x, y):
                c = src.getpixel((x, y))[:3]
                if c == FUR_OUT:
                    put(img, x, y, "n")
                else:
                    put(img, x, y, "k" if y >= 20 else ("l" if y == 15 or (y == 16 and x < 5) else "d"))
    for x, y in ((12, 15), (13, 16), (14, 17)):  # one strap over its back
        put(img, x, y, "k")
    put(img, 6, 17, "y")  # the back pocket's honey drop
    put(img, 7, 17, "y"); put(img, 6, 18, "Y"); put(img, 7, 18, "y")
    for (x, y), ch in {(1, 21): "r", (0, 22): "R", (1, 22): "p", (2, 22): "r"}.items():  # the hanky, flat
        if not solid(src, x, y):
            put(img, x, y, ch)
    return ring(img)


# ----- what the pet does now: the shared winter clothes put on top (for the comparison)
PET = open(os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "desktop_pet.pyw")), encoding="utf-8").read()
SH = {}
exec(PET[PET.index("def _rect("):PET.index("# name: (on the head")], SH)
SPEC = {"head": (13, 7), "head_w": 14, "eyes": [(12.5, 11.5), (18.5, 11.5)], "neck": (13, 15), "neck_w": 14}
PAD = 6


def shared(frame, lift=0, bare=False):
    img = Image.new("RGBA", (N + 2 * PAD, N + 2 * PAD), (0, 0, 0, 0))
    img.alpha_composite(frame, (PAD, PAD))
    if bare:
        return img
    px = {}
    for f in (SH["wear_beanie"], SH["wear_scarf"]):
        px.update(f(SPEC))
    for (x, y) in list(px):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in px and not (0 <= q[0] < N and 0 <= q[1] < N and frame.getpixel(q)[3]):
                px[q] = "#FFFFFF"
    for (x, y), c in px.items():
        x, y = int(x) + PAD, int(y) + PAD - lift
        if 0 <= x < img.width and 0 <= y < img.height:
            img.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return img


def padded(frame):
    img = Image.new("RGBA", (N + 2 * PAD, N + 2 * PAD), (0, 0, 0, 0))
    img.alpha_composite(frame, (PAD, PAD))
    return img


def sheet(name):
    return Image.open(os.path.join(SK, f"곰돌이{name}.png")).convert("RGBA")


def cell(s, i):
    return s.crop((i * N, 0, i * N + N, N))


WALK, HELD = sheet(""), sheet("_held")
HONEY, PAT, YAWN, SLEEP = sheet("_honey"), sheet("_pat"), sheet("_yawn"), sheet("_sleep")
LIFT = [0, 0, 1, 0, 1]
SWAY = [0, 1, 0, -1, 0]
BASE0 = MV["base"]


def new_honey(k):
    """the honey pot: the dripping paw leaves honey on the bib, a drop more each time it goes back"""
    drips = [(11, -5), (15, -5), (12, -4)][:0 if k < 10 else 1 if k < 14 else 2 if k < 18 else 3]
    MV["base"] = dress(BASE0, drips=drips, sway=0)
    try:
        return MV["frame"](MV["honey_in"](k))
    finally:
        MV["base"] = BASE0


def new_pat(k):
    land = k % 2 == 0
    MV["base"] = dress(BASE0, buttons_up=land, bulge=land, sway=(1 if k % 4 < 2 else -1))
    try:
        return MV["frame"](MV["belly"](k))
    finally:
        MV["base"] = BASE0


def new_yawn(k):
    tall = [0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1] + [0] * 14
    t = tall[k]
    # pops at the top of the stretch, swings a little, hangs, and is put back once the bear settles
    off = {6: 1, 7: 1, 8: -1}.get(k, 0) if 6 <= k < 20 else None
    up = -t
    img = MV["canvas"]()
    img.alpha_composite(dress(MV["stretch_tall"](BASE0, t), tall=t, strap_off=off, sway=(k // 3) % 3 - 1), (MV["PADL"], MV["PADT"]))
    if k in (6, 7):  # 툭!
        MV["put"](img, 21, 12 + up - (k - 6), ["K.K", ".K.", "K.K"] if k == 6 else [".K.", "K.K", ".K."])
    if 2 <= k < 12:
        MV["squeeze_eyes"](img, up)
        MV["mouth"](img, [2, 2, 3, 3, 4, 4, 4, 4, 3, 2][k - 2], up)
        if k >= 6:
            MV["put"](img, 10, 13 + up, ["W"])
    elif 12 <= k < 20:
        MV["sleepy_eyes"](img)
        MV["mouth"](img, 0 if k % 2 else 1)
    elif 20 <= k < 24:
        MV["happy_eyes"](img)
    return MV["frame"](img)


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(16)
    Z = 6
    COLS = [("걷기", "밑단이 발 따라, 손수건 살랑"), ("들어 올리기", "바지가 스르륵, 손수건 축"),
            ("꿀 냠냠", "앞판에 꿀이 뚝뚝"), ("배 통통", "배가 불룩, 단추 들썩"),
            ("기지개 하품", "앞판이 늘다가 멜빵 툭!"), ("엎드려 잠", "등에 멜빵, 뒷주머니")]
    CW, ROWH, TOP = 250, (N + 2 * PAD) * Z + 46, 120
    W, H = CW * len(COLS), TOP + 2 * ROWH
    frames = []
    for t in range(52):
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 14), "곰돌이 전용 옷 시안: 꿀단지 멜빵바지", font=F, fill=(90, 55, 30))
        for i, (a, b) in enumerate(COLS):
            if i:
                d.line((CW * i, 60, CW * i, H), fill=(235, 220, 200), width=2)
            d.text((CW * i + 16, 62), a, font=FM, fill=(90, 55, 30))
            d.text((CW * i + 16, 90), b, font=FS, fill=(150, 110, 80))
        w = (t // 3) % 5
        k_h, k_p, k_y = min(t % 26, 19), t % 16, min(t % 30, 23)
        rows = [("지금: 모두 같은 겨울옷을 위에 얹어요 (하품·잠은 옷이 사라짐)",
                 [shared(cell(WALK, w), LIFT[w]), shared(cell(HELD, w)), shared(cell(HONEY, k_h)),
                  shared(cell(PAT, k_p)), shared(cell(YAWN, k_y), bare=True), padded(cell(SLEEP, 0))]),
                ("새 시안: 곰 몸에 맞춰 칸마다 찍고, 동작마다 다르게 움직여요",
                 [padded(dress(cell(WALK, w), sway=SWAY[w])), padded(dress(cell(HELD, w), held=True)),
                  padded(new_honey(k_h)), padded(new_pat(k_p)), padded(new_yawn(k_y)),
                  padded(dress_sleep(cell(SLEEP, 0)))])]
        for r, (label, pics) in enumerate(rows):
            y0 = TOP + r * ROWH
            d.rectangle((0, y0, W, y0 + 30), fill=(244, 230, 206) if r == 0 else (226, 236, 250))
            d.text((16, y0 + 5), label, font=FS, fill=(90, 55, 30))
            for i, pic in enumerate(pics):
                big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
                dy = -10 if i == 1 and (t // 4) % 2 else 0  # held up: a little jiggle
                im.paste(big, (CW * i + (CW - big.width) // 2, y0 + 30 + dy), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "곰-멜빵바지-시안.gif"), save_all=True, append_images=frames[1:], duration=120, loop=0)
    # still pictures, big, for looking closely
    picks = [dress(cell(WALK, 0)), dress(cell(WALK, 1), sway=1), dress(cell(HELD, 0), held=True), new_honey(16),
             new_pat(0), new_yawn(9), dress_sleep(cell(SLEEP, 0))]
    Z2 = 12
    still = Image.new("RGB", (len(picks) * (N + 2 * PAD) * Z2, (N + 2 * PAD) * Z2), (255, 248, 236))
    for i, p in enumerate(picks):
        big = padded(p).resize(((N + 2 * PAD) * Z2,) * 2, Image.NEAREST)
        still.paste(big, (i * big.width, 0), big)
    still.save(os.path.join(OUT, "곰-멜빵바지-확대.png"))
    print("saved", OUT)
