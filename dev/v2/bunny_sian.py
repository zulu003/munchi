"""The bunny's own moves: three drafts + small details. python bunny_sian.py <out>"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else "."
SHEET = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/토끼.png")).convert("RGBA")
N = 25
A, B, C, D = (255, 255, 255, 255), (74, 51, 70, 255), (247, 241, 238, 255), (210, 194, 206, 255)
E, F, G = (244, 163, 188, 255), (0, 0, 0, 255), (232, 112, 143, 255)
PINK = (255, 170, 190, 255)
EMPTY = (0, 0, 0, 0)


def grid(img):
    return [[img.getpixel((x, y)) for x in range(img.width)] for y in range(img.height)]


def blank(w, h):
    return [[EMPTY] * w for _ in range(h)]


def image(g):
    im = Image.new("RGBA", (len(g[0]), len(g)))
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c[3]:
                im.putpixel((x, y), c)
    return im


def strip_white(g):
    """Take off the outer white edge (white touching the outside), keep the white shine inside."""
    h, w = len(g), len(g[0])
    seen, todo = set(), [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        c = g[y][x]
        if c[3] and c != A:
            continue
        seen.add((x, y))
        if c == A:
            g[y][x] = EMPTY
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return g


def outline(g):
    h, w = len(g), len(g[0])
    add = [(x, y) for y in range(h) for x in range(w) if g[y][x][3] == 0 and any(
        0 <= y + dy < h and 0 <= x + dx < w and g[y + dy][x + dx][3] and g[y + dy][x + dx] != A
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in add:
        g[y][x] = A
    return g


def frame(i):
    return strip_white(grid(SHEET.crop((i * N, 0, i * N + N, N))))


def earless(g, top=8):
    """The head without ears: clear above the head top and close it with a dark edge."""
    g = [list(r) for r in g]
    for y in range(top):
        g[y] = [EMPTY] * N
    g[top] = [B if 6 <= x <= 18 else EMPTY for x in range(N)]
    return g


def ear(g, base, angle, length=6.5, front=False, keep=(), leg=False, half=None):
    """An ear as a rounded stroke from base at angle (deg, 90 = straight up)."""
    bx, by = base
    a = math.radians(angle)
    tx, ty = bx + math.cos(a) * length, by - math.sin(a) * length
    half = half or (2.5 if front else 2.0)
    h, w = len(g), len(g[0])
    for y in range(h):
        for x in range(w):
            px, py = x + 0.5, y + 0.5
            vx, vy = tx - bx, ty - by
            t = max(0, min(1, ((px - bx) * vx + (py - by) * vy) / (vx * vx + vy * vy)))
            cx, cy = bx + vx * t, by + vy * t
            d = math.hypot(px - cx, py - cy)
            side = (px - cx) * -vy + (py - cy) * vx  # which side of the middle line
            if d >= half:
                continue
            old = g[y][x]
            if old[3] and old not in (B, A) and (x, y) not in keep:
                continue  # never paint over the face
            if d >= half - 1:
                c = B
            elif leg:
                c = C
            elif front:
                c = E if d < 0.6 and t < 0.85 else C
            else:
                c = D if side < 0 and t < 0.85 else C
            if old == B and c == B:
                continue
            g[y][x] = c
    return g


def bunny(walk=0, ears=(90, 90), eye=None, nose="dot", tail=False, top=8, earlen=(6.5, 6.5)):
    g = frame(walk)
    up = 1 if walk in (2, 4) else 0
    g = earless(g, top - up)
    ear(g, (9.0, 9.0 - up), ears[0], earlen[0])
    ear(g, (16.5, 9.0 - up), ears[1], earlen[1], front=True)
    if eye:
        eyes(g, eye, -up)
    noses(g, nose, -up)
    if tail:
        bob = -1 if walk in (2, 4) else 0
        ear(g, (3.0, 19.5 + bob), 180, 0.4, leg=True, half=2.3)
    return outline(g)


def eyes(g, kind, dy=0):
    spots = ((12, 12), (13, 12), (12, 13), (13, 13), (18, 12), (19, 12), (18, 13), (19, 13))
    for x, y in spots:
        g[y + dy][x] = C
    if kind == "^":
        for x, y in ((11, 13), (12, 12), (13, 13), (17, 13), (18, 12), (19, 13)):
            g[y + dy][x] = B
    elif kind == "-":
        for x, y in ((12, 13), (13, 13), (18, 13), (19, 13)):
            g[y + dy][x] = B
    elif kind == "o":  # wide open, scared
        for x, y in ((12, 11), (13, 11), (12, 12), (13, 12), (12, 13), (13, 13),
                     (18, 11), (19, 11), (18, 12), (19, 12), (18, 13), (19, 13)):
            g[y + dy][x] = F
        g[12 + dy][13] = A
        g[12 + dy][19] = A
    elif kind == "n":  # normal
        for x, y in ((12, 12), (13, 12), (12, 13), (18, 12), (19, 12), (18, 13)):
            g[y + dy][x] = F
        g[13 + dy][13] = A
        g[13 + dy][19] = A


def noses(g, kind, dy=0):
    g[14 + dy][16] = C
    if kind == "dot":
        g[14 + dy][16] = G
    elif kind == "up":  # wiggle: the nose pulls up
        g[13 + dy][16] = G
        g[14 + dy][15] = G
        g[14 + dy][17] = G
    elif kind == "wide":
        g[14 + dy][15] = G
        g[14 + dy][16] = G
        g[14 + dy][17] = G


def cheeks(g, dy=0):
    g[14 + dy][11] = PINK
    g[14 + dy][20] = PINK


def shear(g, shifts):
    """Shift each row sideways: shifts[y] pixels (for a twist)."""
    h, w = len(g), len(g[0])
    out = blank(w, h)
    for y in range(h):
        s = shifts[y]
        for x in range(w):
            if 0 <= x - s < w:
                out[y][x] = g[y][x - s]
    return out


def strip_all(g):
    return strip_white([list(r) for r in g])


def squash(g, n=1, row=15):
    """Lose n rows in the middle (crouch), keeping the feet on the ground."""
    g = [list(r) for r in g]
    for _ in range(n):
        del g[row]
        g.insert(0, [EMPTY] * len(g[0]))
    return g


def pad(g, w, h, x, y):
    out = blank(w, h)
    for yy, row in enumerate(g):
        for xx, c in enumerate(row):
            if c[3] and 0 <= x + xx < w and 0 <= y + yy < h:
                out[y + yy][x + xx] = c
    return out


# ----- 가. 빙키: happy leap, twisting in the air with a kick of the back feet
def widen(g, left=0, right=0):
    return [[EMPTY] * left + list(r) + [EMPTY] * right for r in g]


def kick(g, tip, base=(7.0, 21.5)):
    ear(g, base, math.degrees(math.atan2(base[1] - tip[1], tip[0] - base[0])),
        math.hypot(tip[0] - base[0], tip[1] - base[1]), leg=True, half=2.0)
    return g


def binky(t):
    """t in 0..23 -> (grid, lift in dots, sparkles?). Grids are 29 wide (4 spare on the left)."""
    if t < 2:
        return widen(bunny(eye="n"), 4), 0, []
    if t < 4:  # crouch, ears back
        g = strip_all(bunny(ears=(125, 110), eye="^"))
        return widen(outline(squash(g, 2)), 4), 0, []
    k = t - 4
    lift = [5, 10, 13, 14, 14, 13, 10, 5, 0][k] if k < 9 else 0
    if k < 9:
        flung = [(105, 95), (100, 85), (80, 120), (115, 65), (80, 120), (115, 65), (110, 90), (110, 90), (100, 85)][k]
        g = strip_all(bunny(ears=flung, eye="^"))
        cheeks(g)
        g = widen(g, 4)
        if 2 <= k <= 5:  # the twist: head one way, back feet kicked out the other
            d = 1 if k % 2 == 0 else -1
            g = shear(g, [d] * 13 + [0] * 16)
            kick(g, (4.5, 17.0) if d > 0 else (4.0, 22.5), base=(9.0, 21.0))
        return outline(g), lift, (["✦"] if 2 <= k <= 5 else [])
    if k < 11:  # land
        g = strip_all(bunny(ears=(100, 85), eye="^"))
        return widen(outline(squash(g, 1)), 4), 0, []
    return widen(bunny(eye="^" if k < 14 else "n"), 4), 0, []


# ----- 나. 세수: sits up, rubs its face with both paws, then pulls an ear down and licks it
PAW = [".BB.", "BCCB", "BCCB", "BDDB", ".BB."]


def paw(g, x, y):
    for yy, row in enumerate(PAW):
        for xx, ch in enumerate(row):
            if ch != "." and 0 <= y + yy < len(g) and 0 <= x + xx < len(g[0]):
                g[y + yy][x + xx] = {"B": B, "C": C, "D": D}[ch]


def sit_up(g):
    g = [[EMPTY] * len(g[0])] + [list(r) for r in g[:-1]]
    g[23] = list(g[22])
    return g


def groom(t):
    if t < 2:
        return widen(bunny(eye="n"), 0, 4), []
    if t < 13:  # rubbing the face, paws up and down by turns
        g = sit_up(strip_all(bunny(eye="^", ears=(95, 85))))
        cheeks(g, 1)
        up = (t // 2) % 2
        paw(g, 15, 16)          # the far paw, low
        paw(g, 18, 12 + 2 * up)  # the near paw sweeps over the cheek
        return widen(outline(g), 0, 4), ["슥슥"]
    if t < 22:  # the front ear comes down to the paws: lick, lick
        g = widen(sit_up(strip_all(bunny(eye="-", ears=(95, 90)))), 0, 4)
        g2 = earless(strip_all(bunny(eye="-")))  # redo the head with the ear bent forward
        g2 = sit_up(g2)
        g2 = widen(g2, 0, 4)
        ear(g2, (9.0, 10.0), 95)
        bend = -30 if t % 4 < 2 else -40
        ear(g2, (16.5, 10.0), 40, 3.0, front=True)
        ear(g2, (18.6, 7.9), bend, 4.5, front=True)
        cheeks(g2, 1)
        g2[15][16] = G
        paw(g2, 21, 11 if t % 4 < 2 else 12)
        g2[16][17] = E  # a little tongue
        return outline(g2), ["할짝"]
    return widen(bunny(eye="^"), 0, 4), []


# ----- 다. 납작: flops down flat, back legs stretched out behind, ears laid back
def flat(t):
    if t < 3:
        return widen(bunny(eye="n"), 5), []
    if t < 5:  # going down
        g = strip_all(bunny(eye="-", ears=(120, 110)))
        return widen(outline(squash(g, 2, row=16)), 5), []
    if t < 21:
        g = strip_all(bunny(eye="-", ears=(168, 160), earlen=(7.0, 7.5)))
        cheeks(g)
        breathe = (t // 3) % 2
        g = squash(g, 4 + breathe, row=16)
        g = widen(g, 5)
        ear(g, (11.0, 22.0), 180, 6.0, leg=True, half=1.6)  # back legs, stretched out
        ear(g, (11.0, 20.5), 172, 5.0, leg=True, half=1.6)
        return outline(g), (["털썩~"] if t < 9 else ["(쭉…)"] if t > 12 else [])
    return widen(bunny(eye="^"), 5), []


# ----- small details
def nose_twitch(t):
    k = t % 12
    n = ["up", "dot", "up", "dot"][k] if k < 4 else "dot"
    return bunny(eye="n", nose=n)


def ears_mood(t):
    k = t % 24
    if k < 8:  # listening: one ear swivels
        a = [90, 75, 60, 60, 75, 90, 90, 90][k]
        return bunny(eye="n", ears=(90, a)), 0, "쫑긋?"
    if k < 16:  # startled: ears flat back, eyes wide, trembling
        g = bunny(eye="o", ears=(165, 150))
        return g, (k % 2) * 2 - 1, "히익!"
    return bunny(eye="-", ears=(130, 115)), 0, "(시무룩)"


def tail_walk(t):
    return bunny(walk=t % 5, eye=None, tail=True)


S = 8  # px per dot


def stamp(canvas, g, x, y):
    im = image(g).resize((len(g[0]) * S, len(g) * S), Image.NEAREST)
    canvas.alpha_composite(im, (x, y))


# ----- round 2 (가 빙키 and 다 납작 did not read): 라 당근, 마 귀로 눈 가리기, 바 서서 두리번
OR, OR2, LEAF, LEAF2 = (245, 150, 60, 255), (214, 104, 40, 255), (110, 190, 90, 255), (70, 140, 60, 255)


CARROT = ["BB........",
          "BoBB......",
          ".BooBB....",
          ".BoOooB...",
          "..BooOoB..",
          "..BOoooB..",
          "...BooOBl.",
          "....BBBlLl",
          "......lLl.",
          ".......l.."]


def carrot(g, eaten, x0=15, y0=14):
    """A carrot held slanting, the tip at the mouth; eaten = how far it is nibbled."""
    cut = 2 * eaten
    for y, row in enumerate(CARROT):
        for x, ch in enumerate(row):
            if ch == "." or x + y < cut:
                continue
            c = {"B": B, "o": OR, "O": OR2, "l": LEAF, "L": LEAF2}[ch]
            if eaten and x + y in (cut, cut + 1) and ch in "oO":
                c = B if x + y == cut else c
            g[y0 + y][x0 + x] = c


def munch(t):
    if t < 2:
        return widen(bunny(eye="n"), 0, 6), []
    if t < 20:
        eaten = min(5, (t - 2) // 3)
        chew = t % 2
        g = widen(sit_up(strip_all(bunny(eye="^", ears=(95, 85)))), 0, 6)
        cheeks(g, 1)
        if chew:
            g[15][11] = PINK; g[15][20] = PINK; g[14][20] = PINK  # puffed cheeks
        if eaten < 5:
            carrot(g, eaten)
            paw(g, 17, 16 + chew)
        return outline(g), (["오물오물"] if eaten < 5 else ["냠! 다 먹었다"])
    return widen(bunny(eye="^"), 0, 6), []


def hide(t):
    if t < 3:
        return bunny(eye="n"), 0, []
    if t < 4:
        return bunny(eye="o", ears=(90, 90)), 0, ["!"]
    if t < 20:
        g = earless(strip_all(bunny(eye="-")))
        peek = 13 <= t < 17
        # both ears flop forward over the eyes
        ear(g, (9.5, 9.0), 70, 2.5)
        ear(g, (11.3, 6.9), -70, 6.5, keep={(x, y) for x in range(25) for y in range(9, 16)})
        if not peek:
            ear(g, (16.5, 9.0), 70, 2.5, front=True)
            ear(g, (18.0, 6.8), -75, 7.0, front=True, keep={(x, y) for x in range(25) for y in range(9, 16)})
        else:
            ear(g, (16.5, 9.0), 75, 6.5, front=True)
            for x, y in ((18, 12), (19, 12), (18, 13)):
                g[y][x] = F
            g[13][19] = A
        return outline(g), ((t % 2) * 2 - 1 if not peek else 0), (["(덜덜)"] if not peek else ["…갔어?"])
    return bunny(eye="n"), 0, []


def stand(t):
    if t < 2:
        return bunny(eye="n"), []
    if t < 21:
        g = strip_all(bunny(eye="n", ears=(92, 88), nose="up" if t % 6 == 0 else "dot"))
        row = list(g[18])
        for _ in range(4):
            g.insert(18, list(row))
        g = g[4:] if False else g
        g = [[EMPTY] * N for _ in range(0)] + g
        g = g[-29:]
        for x in range(N):  # tuck the old paw dots away
            for y in range(len(g)):
                pass
        for px in (12, 16):  # little paws dangling at the chest
            for xx, yy, c in ((0, 0, C), (1, 0, C), (-1, 0, B), (2, 0, B), (0, 1, D), (1, 1, D), (-1, 1, B), (2, 1, B), (0, 2, B), (1, 2, B)):
                g[18 + yy][px + xx] = c
        look_back = 9 <= t < 15
        g = outline(g)
        if look_back:
            g = [list(reversed(r)) for r in g]
        return g, (["두리번"] if look_back else ["쫑긋!"] if t < 6 else [])
    return bunny(eye="n"), []


def second():
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
    tiny = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
    PW, PH, GROUND = 300, 420, 380
    BG = (218, 230, 214, 255)
    titles = [("라. 당근 오물오물", ["앞발로 당근을 잡고", "볼 빵빵하게 오물오물"]),
              ("마. 귀로 눈 가리기", ["깜짝 놀라면 귀로 눈을", "가리고 덜덜, 살짝 빼꼼"]),
              ("바. 서서 두리번", ["뒷발로 쭉 서서", "귀 쫑긋, 이쪽저쪽 살피기"])]
    frames = []
    for t in range(24):
        im = Image.new("RGBA", (PW * 3, PH), BG)
        d = ImageDraw.Draw(im)
        for i, (a, lines) in enumerate(titles):
            d.text((PW * i + 16, 10), a, font=font, fill=(70, 60, 90))
            for j, line in enumerate(lines):
                d.text((PW * i + 16, 46 + 22 * j), line, font=small, fill=(100, 95, 120))
            d.line((PW * i + 20, GROUND, PW * i + PW - 20, GROUND), fill=(160, 180, 150), width=3)
        g, fx = munch(t)
        stamp(im, g, 30, GROUND - len(g) * S)
        for s_ in fx:
            d.text((200, 120), s_, font=tiny, fill=(150, 90, 120))
        g, jit, fx = hide(t)
        stamp(im, g, PW + 50 + jit * 3, GROUND - len(g) * S)
        for s_ in fx:
            d.text((PW + 210, 130), s_, font=tiny, fill=(150, 90, 120))
        g, fx = stand(t)
        stamp(im, g, PW * 2 + 50, GROUND - len(g) * S)
        for s_ in fx:
            d.text((PW * 2 + 215, 110), s_, font=tiny, fill=(150, 90, 120))
        frames.append(im.convert("P", palette=Image.ADAPTIVE))
    frames[0].save(os.path.join(OUT, "토끼-동작-시안2.gif"), save_all=True, append_images=frames[1:], duration=130, loop=0)
    print("saved 2")


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 18)
    tiny = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
    PW, PH = 300, 420
    BG = (218, 230, 214, 255)
    GROUND = 360
    titles = [("가. 빙키", ["신나면 공중에서", "몸을 비틀며 뒷발 차기"]),
              ("나. 세수", ["앞발로 얼굴 슥슥,", "귀를 끌어내려 할짝"]),
              ("다. 납작 쭉", ["편안하면 털썩 엎드려", "뒷다리를 쭉 뻗고 쉬기"])]
    frames = []
    for t in range(24):
        im = Image.new("RGBA", (PW * 3, PH), BG)
        d = ImageDraw.Draw(im)
        for i, (a, lines) in enumerate(titles):
            d.text((PW * i + 16, 10), a, font=font, fill=(70, 60, 90))
            for j, line in enumerate(lines):
                d.text((PW * i + 16, 46 + 22 * j), line, font=small, fill=(100, 95, 120))
            d.line((PW * i + 20, GROUND, PW * i + PW - 20, GROUND), fill=(160, 180, 150), width=3)
        g, lift, fx = binky(t)
        y0 = GROUND - len(g) * S - lift * 5
        stamp(im, g, 30, y0)
        if fx:
            for sx, sy in ((40, y0 + 30), (250, y0 + 60), (60, y0 + 170)):
                for dx, dy, w, h in ((-2, -10, 4, 20), (-10, -2, 20, 4)):
                    d.rectangle((sx + dx, sy + dy, sx + dx + w, sy + dy + h), fill=(240, 175, 60))
        g, fx = groom(t)
        stamp(im, g, PW + 50, GROUND - len(g) * S)
        for s in fx:
            d.text((PW + 210, 150), s, font=tiny, fill=(150, 90, 120))
        g, fx = flat(t)
        stamp(im, g, PW * 2 + 20, GROUND - len(g) * S)
        for s in fx:
            d.text((PW * 2 + 150, 170), s, font=tiny, fill=(150, 90, 120))
        frames.append(im.convert("P", palette=Image.ADAPTIVE))
    frames[0].save(os.path.join(OUT, "토끼-동작-시안.gif"), save_all=True, append_images=frames[1:], duration=130, loop=0)

    titles = [("코 씰룩씰룩", ["가만히 있을 때", "코가 씰룩"]),
              ("귀가 말해요", ["궁금하면 쫑긋, 놀라면", "뒤로 착, 시무룩하면 축"]),
              ("솜꼬리", ["뒤에 동그란 꼬리,", "깡충 뛸 때 통통"])]
    frames = []
    for t in range(24):
        im = Image.new("RGBA", (PW * 3, PH), BG)
        d = ImageDraw.Draw(im)
        for i, (a, lines) in enumerate(titles):
            d.text((PW * i + 16, 10), a, font=font, fill=(70, 60, 90))
            for j, line in enumerate(lines):
                d.text((PW * i + 16, 46 + 22 * j), line, font=small, fill=(100, 95, 120))
            d.line((PW * i + 20, GROUND, PW * i + PW - 20, GROUND), fill=(160, 180, 150), width=3)
        stamp(im, nose_twitch(t), 50, GROUND - N * S)
        g, jit, word = ears_mood(t)
        stamp(im, g, PW + 50 + jit * 3, GROUND - N * S)
        d.text((PW + 200, 130), word, font=tiny, fill=(150, 90, 120))
        stamp(im, tail_walk(t), PW * 2 + 50, GROUND - N * S)
        frames.append(im.convert("P", palette=Image.ADAPTIVE))
    frames[0].save(os.path.join(OUT, "토끼-디테일-시안.gif"), save_all=True, append_images=frames[1:], duration=130, loop=0)

    # still scene: key frames side by side
    keys = [binky(1)[0], binky(3)[0], binky(7)[0], groom(5)[0], groom(17)[0], flat(4)[0], flat(14)[0],
            nose_twitch(0), ears_mood(2)[0], ears_mood(10)[0], ears_mood(18)[0], tail_walk(0)]
    sw = Image.new("RGBA", (len(keys) * 27 * 5 + 20, 30 * 5), BG)
    for i, g in enumerate(keys):
        im = image(g).resize((len(g[0]) * 5, len(g) * 5), Image.NEAREST)
        sw.alpha_composite(im, (10 + i * 27 * 5, 30 * 5 - im.height - 5))
    sw.save(os.path.join(OUT, "토끼-시안-장면.png"))
    print("saved")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main()
    second()
