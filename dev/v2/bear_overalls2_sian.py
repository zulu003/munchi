"""곰돌이 멜빵바지 시안 2 (2026-12-21): 첫 시안은 곰 그림 위에 옷을 덧칠해서 '얹은 느낌'이 나고,
배 통통·하품 때 앞발과 입이 옷과 겹쳐 도트가 깨졌어요. 이번에는 옷 입은 곰의 몸을 한 줄씩 직접 찍었어요.
- 털이 옷을 덮어요: 앞발이 앞판 가장자리를 잡고, 턱 그림자가 앞판에 져요, 둥근 귀·얼굴은 그대로.
- 옷이 실루엣을 바꿔요: 바지는 엉덩이에서 한 칸씩 불룩, 접은 밑단은 다리보다 넓어요. 꼬리는 바지 구멍으로.
- 동작은 옷 입은 채로 다시 그렸어요: 배 통통(앞발이 앞판 위를 번갈아 통통, 바지가 불룩),
  하품(목이 늘고 앞판은 그대로, 입은 앞판에 닿지 않게, 멜빵 한쪽이 툭), 꿀(앞판에 꿀), 들기(바지가 처짐), 잠(등 쪽).
    python bear_overalls2_sian.py [out folder]     (저장소의 desktop/skins 그림만 읽어요)"""
import os, sys, runpy
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.normpath(os.path.join(HERE, "..", "..", "desktop", "skins"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
os.makedirs(OUT, exist_ok=True)
N = 25
PAL = {"a": (255, 255, 255), "B": (96, 56, 24), "D": (222, 160, 78), "E": (186, 122, 52), "F": (244, 196, 118),
       "I": (252, 232, 188), "G": (0, 0, 0), "H": (246, 140, 126), "J": (80, 44, 22),
       "n": (48, 54, 96), "m": (78, 98, 150), "o": (108, 136, 190), "l": (152, 180, 224), "c": (196, 214, 240),
       "y": (255, 214, 90), "Y": (226, 150, 40), "s": (255, 246, 200), "K": (255, 214, 90)}
FUR_OUT = PAL["B"]

# the dressed body, rows R-7 (the chin) .. R (where the legs part), R = 22 on the standing frame.
# Fur: B outline, D fur, E shade, F light, I cream. Denim: n outline, m dark, o mid, l light, c cuff; y/Y gold.
BODY = [
    "....aBEEDDDDDDIIIIDDBa...",  # the chin, as it was
    "....aBEDDDmDDDDDDmDDBa...",  # straps over the shoulders, the head in front of them
    "...aBEEDDEmymmmmymEDDBa..",  # the bib's top under the chin's shadow, gold buttons; the arms beside it
    ".aaBEEDDDDDmoolloDDDDBa..",  # the round tummy shines through the bib
    ".aBFBEDDDEEmoyyooEEDDBa..",  # the honey-drop pocket; the paws' undersides; the tail
    ".aBDnmmoooooooollloomna..",  # the pants over the tummy, the tail through its hole
    "..anmmoooooomoooooommna..",  # a crease down the middle
    "...anccccnnnnnnnccccna...",  # rolled-up cuffs, a dot wider than the legs
]
assert all(len(r) == N for r in BODY), [len(r) for r in BODY]
# small fur paws: on the tummy (over the bib, with an edge toward the denim), lifted (over the fur), dipped in honey
PAW_ON = {"left": ["DDB", "EEB", "BB."], "right": ["BDD", "BEE", ".BB"]}
PAW_UP = [".BB.", "BDDB"]
PAW_HONEY = [".BB.", "BYYB", ".BB."]
# where the paws rest, beside the bib: plain fur when they are busy
REST = {"left": {(9, -4): "D", (10, -4): "D", (9, -3): "D", (10, -3): "D"},
        "right": {(17, -4): "D", (18, -4): "D", (17, -3): "D", (18, -3): "D"}}


def blank(h=N):
    return [["." for _ in range(N)] for _ in range(h)]


def grid_of(img):
    inv = {v: k for k, v in PAL.items() if k not in ("K", "s")}
    g = blank()
    for y in range(N):
        for x in range(N):
            p = img.getpixel((x, y))
            if p[3]:
                g[y][x] = inv.get(p[:3], p[:3])
    return g


def legrow(g):
    for y in range(N - 1, 0, -1):
        run = best = 0
        for x in range(4, 21):
            run = run + 1 if g[y][x] == "B" else 0
            best = max(best, run)
        if best >= 5:
            return y
    return 22


def dressed(frame, paws="both", tall=0, extra=None):
    """the bear in its overalls: the face (and ears) from this frame, the body drawn by hand, the feet from this frame.
    tall: the stretch of a yawn, more chin rows under a face that moves up."""
    g0 = grid_of(frame)
    R = legrow(g0)
    g = blank(N + 2)
    for y in range(0, R - 7):  # the head, moved up when it stretches
        if 0 <= y - tall:
            g[y - tall] = list(g0[y])
    for t in range(tall + 1):  # the chin, again for each dot of stretch
        g[R - 7 - t] = list(BODY[0])
    for j, row in enumerate(BODY[1:], 1):
        g[R - 7 + j] = list(row)
    # feet: this frame's own (a lifted foot is narrower), and each cuff as wide as its foot and a dot more
    for y in (R + 1, R + 2):
        if y < N:
            g[y] = list(g0[y])
    for lo, hi in ((3, 11), (14, 22)):
        xs = [x for x in range(lo, hi) if R + 1 < N and g0[R + 1][x] == "B"]
        if xs:
            for x in range(lo, hi):
                if g[R][x] in "cn" and x not in range(min(xs) - 1, max(xs) + 2) and g[R][x] == "c":
                    g[R][x] = "n"
    for side in ("left", "right"):  # a busy paw: just fur where it rested
        if paws == "none" or (paws == "left" and side == "right"):
            for (x, y), ch in REST[side].items():
                g[R + y][x] = ch
    for (x, y), ch in (extra or {}).items():
        g[R + y][x] = ch
    return g, R


def put(g, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= y + j < len(g) and 0 <= x + i < N:
                g[y + j][x + i] = ch


def render(g, pad=6):
    """a padded picture, with the white sticker edge round the bear and its clothes together"""
    h = len(g)
    img = Image.new("RGBA", (N + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    for y in range(h):
        for x in range(N):
            ch = g[y][x]
            if ch == "a" or ch == ".":
                continue
            img.putpixel((x + pad, y + pad), (ch if isinstance(ch, tuple) else PAL[ch]) + (255,))
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3] == 0 and any(0 <= x + a < img.width and 0 <= y + b < img.height
                                                     and img.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), (255, 255, 255, 255))
    return out


def face(g, kind, up=0, mouth=None):
    """eyes and a mouth on the standing face (eyes x 12-13 and 18-19, rows 11-12; nose row 13)"""
    for x0 in (11, 17):
        put(g, x0, 11 + up, ["DDDD", "DDDD"])
    if kind == "happy":
        put(g, 11, 11 + up, [".GG.", "G..G"]); put(g, 17, 11 + up, [".GG.", "G..G"])
    elif kind == "squeeze":
        put(g, 11, 11 + up, ["GG..", "..GG"]); put(g, 17, 11 + up, ["..GG", "GG.."])
    elif kind == "sleepy":
        put(g, 11, 12 + up, ["GGG"]); put(g, 18, 12 + up, ["GGG"])
    if mouth is not None:
        R_, T_ = (150, 40, 55), (240, 110, 140)
        rows = [["B..B", ".BB."], ["B..B", ".TT."], ["BRRB", ".BB."], [".RR.", "BRRB", "BTTB", ".BB."]][mouth]
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    g[14 + up + j][14 + i] = {"B": "B", "R": R_, "T": T_}[ch]


def sheet(name):
    return Image.open(os.path.join(SK, f"곰돌이{name}.png")).convert("RGBA")


def cell(s, i):
    return s.crop((i * N, 0, i * N + N, N))


WALK, HELD, SLEEP = sheet(""), sheet("_held"), sheet("_sleep")
BASE = cell(WALK, 0)


# ----- 걷기: the walking frames, a button glint that moves with the step
def walk(i, look=WALK):
    glint = {(10, -6): "s"} if i in (1, 2) else {(17, -6): "s"} if i in (3, 4) else {}
    return dressed(cell(look, i), extra=glint)[0]


# ----- 들어 올리기: in the air the pants slip down over the feet
def held(i):
    g, R = dressed(cell(HELD, i))
    g[R] = list("...anmooonnnnnnnooomna...")      # the pant legs, longer
    g[R + 1] = list("...anccccn.....nccccna...")  # the cuffs down over the feet
    g[R + 2] = list("......BBB.......BBB......")  # just the toes peek out
    return g


# ----- 배 통통: paws take turns patting the round tummy; the tummy puffs the pants out a dot as one lands
def pat(k):
    left = k % 4 < 2
    land = k % 2 == 0
    g, R = dressed(BASE, paws="none")
    if land:  # the tummy puffs: the pants a dot rounder, the buttons hop
        for y in (R - 2, R - 1):
            g[y][21], g[y][22] = "m", "n"
        g[R - 5][11] = g[R - 5][16] = "m"
        g[R - 6][11] = g[R - 6][16] = "y"
    lift = 0 if land else -1
    if left:
        put(g, 10, R - 4 + lift, PAW_ON["left"]); put(g, 17, R - 6, PAW_UP)
    else:
        put(g, 15, R - 4 + lift, PAW_ON["right"]); put(g, 7, R - 6, PAW_UP)
    face(g, "happy", mouth=0 if k % 8 < 4 else 1)
    if land:  # 통!
        put(g, 1 if left else 22, R - 7, ["K.", ".K"] if left else [".K", "K."])
    return g


# ----- 기지개 하품: the neck stretches, the bib stays put, the mouth opens only as far as the chin;
# at the top of the stretch the right strap's button pops, the bib's corner flops, the strap hangs; buttoned again after
TALL = [0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1] + [0] * 10
MOUTH = [2, 2, 3, 3, 3, 3, 3, 3, 3, 2]


def yawn(k):
    t = TALL[k]
    g, R = dressed(BASE, tall=t)
    up = -t
    if 6 <= k < 20:
        sw = {6: 1, 7: 1, 8: -1}.get(k, 0)
        g[R - 6][17] = "D"                      # the strap is off the shoulder
        g[R - 5][16], g[R - 5][17] = "l", "D"   # the corner flops, its lining shows
        for j, y in enumerate((R - 4, R - 3)):  # the strap dangles beside the bib, swinging
            g[y][19 + (sw if j else 0)] = "m"
        g[R - 2][19 + sw] = "y"
        if k in (6, 7):  # 툭!
            put(g, 20, R - 10 - t + (k - 6), ["K.K", ".K.", "K.K"] if k == 6 else [".K.", "K.K", ".K."])
    if 2 <= k < 12:
        face(g, "squeeze", up, MOUTH[k - 2])
        if k >= 6:
            g[13 + up][10] = (120, 190, 240)
    elif 12 <= k < 20:
        face(g, "sleepy", up, 0 if k % 2 else 1)
    elif 20 <= k < 24:
        face(g, "happy")
    return g


# ----- 꿀 냠냠: the pot in front; the paw that was in the honey drips on the bib
POT = ["..JJJJ..", ".JKKKKJ.", "JYYYYYYJ", "JYssssYJ", "JYssssYJ", "JYYYYYYJ", ".JJJJJJ."]


def honey(k):
    g, R = dressed(BASE, paws="left" if k >= 3 else "both")
    for (x, y) in [(12, -4), (15, -4), (13, -4)][:0 if k < 10 else 1 if k < 14 else 2 if k < 18 else 3]:
        g[R + y][x], g[R + y + 1][x] = "Y", "y"
    put(g, 16, R - 5, POT)
    if 3 <= k < 5:  # reaching over the pot
        put(g, 18, R - 8, PAW_UP)
    elif 5 <= k < 8:  # paw in the honey
        put(g, 18, R - 6, PAW_HONEY)
    elif 8 <= k < 10:  # up it comes, dripping
        put(g, 18, R - 9, PAW_HONEY); g[R - 6][20] = "y"
    elif 10 <= k < 18:  # at its mouth: lick lick
        face(g, "happy", mouth=1 if k % 2 else 0)
        put(g, 17 + (k % 2), R - 9, PAW_HONEY)
    elif k >= 18:
        face(g, "happy", mouth=0)
        g[R - 7][16] = "y"
    return g


# ----- 엎드려 잠: the back of the overalls, two straps crossing over its back, the back pocket, cuffs at its feet
def sleep():
    g = grid_of(cell(SLEEP, 0))
    src = [list(r) for r in g]
    # the body (x 0-12) in denim, the head (x 10-23) left as it is
    for y in range(14, 24):
        for x in range(0, 11):
            ch = src[y][x]
            if ch == ".":
                continue
            if ch == "a":
                continue
            if ch == "B":
                g[y][x] = "n"
            elif y >= 22:
                g[y][x] = "c" if ch != "B" else "n"
            else:
                g[y][x] = "l" if y <= 16 else ("m" if x <= 2 or y == 21 else "o")
    for x, y in ((3, 17), (4, 16)):  # the tail through its hole
        if src[y][x] not in (".", "a"):
            g[y][x] = "F"
    for (x, y), ch in {(5, 18): "y", (6, 18): "y", (6, 19): "Y", (4, 18): "m", (7, 18): "m", (4, 19): "m", (7, 19): "m", (5, 19): "m"}.items():
        g[y][x] = ch  # the back pocket with its honey drop
    for x, y in ((8, 15), (9, 16), (10, 17), (10, 15), (9, 15)):  # the straps crossing over its back to the shoulders
        g[y][x] = "m"
    return g


if __name__ == "__main__":
    g1 = runpy.run_path(os.path.join(HERE, "bear_overalls_sian.py"), run_name="first")

    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(16)
    Z = 6
    COLS = [("걷기", "밑단이 발 따라, 단추 반짝"), ("들어 올리기", "바지가 발 위로 처져요"),
            ("꿀 냠냠", "앞판에 꿀이 뚝뚝"), ("배 통통", "앞발이 앞판 위를 통통"),
            ("기지개 하품", "목만 늘고, 멜빵이 툭!"), ("엎드려 잠", "등에 엇갈린 멜빵")]
    PADH = N + 2 + 12
    CW, ROWH, TOP = 250, PADH * Z + 40, 120
    W, H = CW * len(COLS), TOP + 2 * ROWH
    frames = []
    for t in range(52):
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 14), "곰돌이 멜빵바지 시안 2: 옷 입은 곰을 한 칸씩 직접 찍었어요", font=F, fill=(90, 55, 30))
        for i, (a, b) in enumerate(COLS):
            if i:
                d.line((CW * i, 60, CW * i, H), fill=(235, 220, 200), width=2)
            d.text((CW * i + 16, 62), a, font=FM, fill=(90, 55, 30))
            d.text((CW * i + 16, 90), b, font=FS, fill=(150, 110, 80))
        w = (t // 3) % 5
        kh, kp, ky = min(t % 26, 19), t % 16, min(t % 30, 23)
        P1 = g1["padded"]
        rows = [("첫 시안: 곰 그림 위에 덧칠 (얹은 느낌, 배 통통·하품 때 도트가 깨짐)",
                 [P1(g1["dress"](cell(WALK, w), sway=g1["SWAY"][w])), P1(g1["dress"](cell(HELD, w), held=True)),
                  P1(g1["new_honey"](kh)), P1(g1["new_pat"](kp)), P1(g1["new_yawn"](ky)), P1(g1["dress_sleep"](cell(SLEEP, 0)))]),
                ("시안 2: 옷 입은 몸을 직접 찍고, 동작도 옷 입은 채로 다시 그림",
                 [render(walk(w)), render(held(w)), render(honey(kh)), render(pat(kp)), render(yawn(ky)), render(sleep())])]
        for r, (label, pics) in enumerate(rows):
            y0 = TOP + r * ROWH
            d.rectangle((0, y0, W, y0 + 30), fill=(240, 232, 220) if r == 0 else (226, 236, 250))
            d.text((16, y0 + 5), label, font=FS, fill=(90, 55, 30))
            for i, pic in enumerate(pics):
                big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
                dy = -10 if i == 1 and (t // 4) % 2 else 0
                im.paste(big, (CW * i + (CW - big.width) // 2, y0 + 34 + dy), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "곰-멜빵바지-시안2.gif"), save_all=True, append_images=frames[1:], duration=120, loop=0)
    picks = [walk(0), walk(2), held(0), honey(12), pat(0), pat(2), yawn(9), yawn(16), sleep()]
    Z2 = 12
    pics = [render(p) for p in picks]
    still = Image.new("RGB", (sum(p.width for p in pics) * Z2, max(p.height for p in pics) * Z2), (255, 248, 236))
    x = 0
    for p in pics:
        big = p.resize((p.width * Z2, p.height * Z2), Image.NEAREST)
        still.paste(big, (x, 0), big); x += big.width
    still.save(os.path.join(OUT, "곰-멜빵바지-시안2-확대.png"))
    print("saved", OUT)
