"""Every picture of the three food friends in all their flavours, drawn from code.
python food_art.py OUT_DIR   -> OUT_DIR/도넛.png, 도넛_happy.png, ..., 도넛@초코.png, 도넛@초코_happy.png, ...
Base flavour files have no @; the others are name@flavour. 26x26 frames, zoom 3."""
import os
import sys
import numpy as np
from PIL import Image

S = 30                   # the frame (room above for the hop)
D = 32                   # the drawing board (a little room round the frame while drawing)
INK = (20, 14, 18)
WHITE = (255, 255, 255)
BLUSH = (255, 140, 160)
TONGUE = (255, 120, 140)
TEAR = (110, 190, 255)
RED = (232, 50, 84)
STAR = (255, 226, 90)


def ell(cx, cy, rx, ry):
    return {(x, y) for x in range(D) for y in range(D) if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def near4(p):
    return ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1))


def depth(mask):
    d, ring, n = {}, {p for p in mask if any(q not in mask for q in near4(p))}, 1
    while ring:
        for p in ring:
            d[p] = n
        n += 1
        ring = {p for p in mask if p not in d and any(q in d for q in near4(p))}
    return d


class Pic:
    def __init__(self, outline):
        self.px, self.outline = {}, outline

    def vol(self, mask, base, shade, deep, hi, gloss=None, top_light=True):
        if not mask:
            return self
        d = depth(mask)
        ys = [y for _, y in mask]
        y0, y1 = min(ys), max(ys)
        for (x, y) in mask:
            c = base
            below, above = (x, y + 1) not in mask, (x, y - 1) not in mask
            left, right = (x - 1, y) not in mask, (x + 1, y) not in mask
            if d[(x, y)] == 1:
                c = deep if below or (right and y > (y0 + y1) / 2) else shade if (left or right or below) else (hi if above and top_light else base)
            elif d[(x, y)] == 2 and ((x, y + 2) not in mask or (x + 2, y) not in mask and y > (y0 + y1) / 2):
                c = shade
            self.px[(x, y)] = c
        if gloss:
            tops = sorted((p for p in mask if d[p] == 2 and p[1] <= y0 + (y1 - y0) * 0.35), key=lambda p: (p[0] + p[1]))
            for p in tops[:3]:
                self.px[p] = gloss
        return self

    def flat(self, mask, c):
        for p in mask:
            self.px[p] = c
        return self

    def dots(self, pts, c):
        for p in pts:
            self.px[p] = c
        return self

    def moved(self, dx, dy):
        self.px = {(x + dx, y + dy): c for (x, y), c in self.px.items()}
        return self

    def image(self):
        body = set(self.px)
        out = dict(self.px)
        for p in body:
            for q in near4(p):
                if q not in body:
                    out[q] = self.outline
        im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        for (x, y), c in out.items():
            if 0 <= x < D and 0 <= y + 2 < D:  # two rows lower: headroom for lids and flags
                im.putpixel((x, y + 2), tuple(c) + (255,))
        return im


# ---------------- faces ----------------
def eye(p, x, y, kind, right=False):
    if kind == "dot":
        p.dots([(x, y), (x, y + 1), (x + 1, y + 1)], INK).dots([(x + 1, y)], WHITE)
    elif kind == "wide":  # surprised: two shines
        p.dots([(x, y + 1), (x + 1, y)], INK).dots([(x + 1, y + 1)], INK).dots([(x, y)], WHITE)
        p.dots([(x, y - 1), (x + 1, y - 1)], INK)
    elif kind == "happy":  # ^
        p.dots([(x - 1, y + 1), (x, y), (x + 1, y), (x + 2, y + 1)], INK)
    elif kind == "closed":
        p.dots([(x, y + 1), (x + 1, y + 1)], INK)
    elif kind == "sleepy":
        p.dots([(x - 1, y + 1), (x, y + 1), (x + 1, y + 1), (x + 2, y + 1)], INK)
    elif kind == "squint":  # > <
        if right:
            p.dots([(x + 1, y - 1), (x, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 2)], INK)
        else:
            p.dots([(x, y - 1), (x + 1, y), (x + 2, y + 1), (x + 1, y + 1), (x, y + 2)], INK)
    elif kind == "x":
        p.dots([(x - 1, y - 1), (x + 1, y - 1), (x, y), (x - 1, y + 1), (x + 1, y + 1)], INK)
    elif kind == "heart":
        p.dots([(x - 1, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1), (x, y + 2)], RED).dots([(x - 1, y)], (255, 170, 190))
    elif kind == "star":
        p.dots([(x, y), (x, y + 1), (x + 1, y + 1), (x + 1, y)], INK).dots([(x + 1, y)], WHITE).dots([(x, y + 1)], WHITE)
        p.dots([(x + 2, y - 1)], STAR)
    elif kind == "angry":
        p.dots([(x, y), (x, y + 1), (x + 1, y + 1), (x + 1, y)], INK)
        p.dots([(x + 1, y - 1), (x + 2, y - 2)] if right else [(x, y - 1), (x - 1, y - 2)], INK)
    elif kind == "cry":
        p.dots([(x, y), (x + 1, y)], INK)
    elif kind == "half":  # unimpressed: a heavy lid
        p.dots([(x, y), (x + 1, y)], INK).dots([(x, y + 1)], INK).dots([(x + 1, y + 1)], INK)


def mouth(p, x, y, kind, f):
    if kind == "small":
        p.dots([(x, y), (x + 1, y)], INK)
    elif kind == "smile":
        p.dots([(x - 1, y), (x + 2, y), (x, y + 1), (x + 1, y + 1)], INK)
    elif kind == "open":
        p.dots([(x, y), (x + 1, y)], INK).dots([(x, y + 1), (x + 1, y + 1)], TONGUE)
    elif kind == "big":
        p.dots([(x - 1, y), (x, y), (x + 1, y), (x + 2, y), (x - 1, y + 1), (x + 2, y + 1), (x, y + 2), (x + 1, y + 2)], INK)
        p.dots([(x, y + 1), (x + 1, y + 1)], TONGUE)
    elif kind == "o":
        p.dots([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], INK)
    elif kind == "flat":
        p.dots([(x - 1, y), (x, y), (x + 1, y), (x + 2, y)], INK)
    elif kind == "frown":
        p.dots([(x, y), (x + 1, y), (x - 1, y + 1), (x + 2, y + 1)], INK)
    elif kind == "wavy":
        p.dots([(x - 1, y + 1), (x, y), (x + 1, y + 1), (x + 2, y)], INK)
    elif kind == "smirk":
        p.dots([(x, y + 1), (x + 1, y + 1), (x + 2, y)], INK)
    elif kind == "teeth":
        p.dots([(x - 1, y), (x, y), (x + 1, y), (x + 2, y), (x - 1, y + 1), (x + 2, y + 1), (x - 1, y + 2), (x, y + 2), (x + 1, y + 2), (x + 2, y + 2)], INK)
        p.dots([(x, y + 1), (x + 1, y + 1)], WHITE)
    elif kind == "chew":
        mouth(p, x, y, "o" if f % 2 == 0 else "smile", f)


# mood -> (left eye, right eye, mouth, blush)
MOODS = {
    "base": ("dot", "dot", "small", True), "happy": ("happy", "happy", "smile", True), "party": ("happy", "happy", "big", True),
    "star": ("star", "star", "open", True), "love": ("heart", "heart", "smile", True), "angry": ("angry", "angry", "frown", False),
    "cry": ("cry", "cry", "wavy", True), "dizzy": ("x", "x", "wavy", False), "sleepy": ("sleepy", "sleepy", "small", True),
    "meh": ("half", "half", "flat", False), "confused": ("dot", "closed", "wavy", True), "oops": ("wide", "wide", "o", True),
    "mischief": ("dot", "closed", "smirk", True), "sneeze": ("squint", "squint", "o", True), "eat": ("happy", "happy", "chew", True),
    "bite": ("angry", "angry", "teeth", False), "held": ("wide", "wide", "o", True),
}


def put_face(p, mood, f, L, R, M):
    le, re_, mo, blush = MOODS[mood]
    if blush:
        p.dots([(L[0] - 2, M[1]), (L[0] - 1, M[1]), (R[0] + 2, M[1]), (R[0] + 3, M[1])], BLUSH)
    eye(p, L[0], L[1], le)
    eye(p, R[0], R[1], re_, right=True)
    mouth(p, M[0], M[1], mo, f)
    if mood == "cry":  # tears running, one drop lower each frame
        for (x, y) in (L, R):
            for k in range(1 + f % 3):
                p.px[(x + (0 if (x, y) == L else 1), y + 1 + k)] = TEAR
    if mood == "oops":  # a sweat drop
        p.dots([(R[0] + 4, R[1] - 2), (R[0] + 4, R[1] - 1), (R[0] + 3, R[1] - 1)], TEAR)


def add_feet(p, xs, top, ground, f, mood, colour, dark):
    """Two little feet from the body down to the ground; one lifts in frames 1 and 3; dangling when held."""
    for i, x in enumerate(xs):
        if mood == "held":
            x += -1 if i == 0 else 1
            g = ground + 1
        else:
            g = ground - (1 if (f == 1 and i == 0) or (f == 3 and i == 1) else 0)
        for y in range(top, g + 1):
            p.dots([(x, y), (x + 1, y)], dark if y == g else colour)


# ---------------- the foods ----------------
DOUGH = ((236, 178, 112), (206, 140, 80), (170, 104, 56), (250, 206, 150))
GLAZES = {"말차": ((150, 200, 110), (116, 168, 80), (96, 146, 64), (196, 230, 160), WHITE),
          "레몬": ((255, 226, 100), (236, 190, 60), (220, 170, 40), (255, 244, 176), WHITE),
          "블루베리": ((168, 128, 222), (136, 98, 196), (112, 78, 170), (206, 182, 246), WHITE),
          "딸기": ((255, 140, 190), (226, 98, 152), (200, 70, 130), (255, 190, 218), WHITE),
          "초코": ((124, 72, 48), (96, 52, 34), (80, 42, 28), (168, 108, 76), (214, 170, 140))}
SPRINKLES_PINK = [((5, 7), WHITE), ((15, 6), (120, 210, 255)), ((8, 5), (255, 225, 90)), ((13, 8), (120, 210, 255)),
                  ((3, 9), (255, 225, 90)), ((16, 9), WHITE), ((11, 5), WHITE)]
SPRINKLES_RAINBOW = [((4, 7), (255, 90, 90)), ((7, 6), (255, 225, 90)), ((13, 6), (120, 210, 255)), ((16, 8), (130, 230, 140)),
                     ((10, 5), (255, 160, 220)), ((5, 6), (130, 230, 140)), ((15, 6), (255, 90, 90)), ((12, 8), (255, 225, 90))]


def glazed(p, body, glaze_mask, glaze, sprinkles):
    p.vol(body, *DOUGH)
    base, shade, deep, hi, gloss = glaze
    p.vol(glaze_mask, base, shade, shade, hi, gloss=gloss)
    for (x, y) in body - glaze_mask:
        if (x, y - 1) in glaze_mask:
            p.px[(x, y)] = DOUGH[1]
    for (x, y), c in sprinkles:
        if (x, y) in glaze_mask and p.px.get((x, y)) != gloss:
            p.px[(x, y)] = c


def donut(flavour):
    if flavour == "딸기":
        p = Pic((88, 34, 48))
        body = ell(10, 11, 9, 6.8)
        glaze = {(x, y) for (x, y) in body if y <= 9 or (y == 10 and x % 4 in (1, 2)) or (y == 11 and x % 8 == 2)}
        glazed(p, body, glaze, GLAZES["딸기"], SPRINKLES_PINK)
        return p, (6, 9), (12, 9), (9, 11), (6, 12), 17
    if flavour in ("말차", "레몬", "블루베리"):
        p = Pic({"말차": (52, 70, 30), "레몬": (96, 70, 20), "블루베리": (60, 36, 90)}[flavour])
        body = ell(10, 11, 9, 6.8)
        glaze = {(x, y) for (x, y) in body if y <= 8 or (y == 9 and x % 4 in (1, 2)) or (y == 10 and x % 8 == 2)}
        tops = {"말차": [((4, 6), WHITE), ((5, 5), WHITE), ((8, 6), WHITE), ((9, 5), WHITE), ((12, 6), WHITE), ((13, 5), WHITE),
                         ((16, 7), WHITE), ((15, 6), WHITE)],  # a white drizzle zigzag
                "레몬": [((5, 6), (130, 200, 90)), ((9, 5), WHITE), ((13, 6), (130, 200, 90)), ((16, 8), WHITE), ((3, 8), WHITE),
                         ((11, 7), (130, 200, 90))],  # zest
                "블루베리": [((4, 7), (70, 60, 150)), ((5, 7), (70, 60, 150)), ((9, 5), (70, 60, 150)), ((13, 6), (70, 60, 150)),
                             ((14, 6), (70, 60, 150)), ((16, 8), WHITE), ((7, 6), WHITE), ((11, 7), (70, 60, 150))]}[flavour]
        glazed(p, body, glaze, GLAZES[flavour], tops)
        return p, (6, 10), (12, 10), (9, 12), (6, 12), 17
    if flavour == "크림":
        p = Pic((96, 44, 34))
        body = ell(10, 11, 8.6, 7.2)
        p.vol(body, *DOUGH, gloss=(255, 230, 190))
        sugar = {(x, y) for (x, y) in body if y <= 6 or (y == 7 and x % 3 != 0) or (y == 8 and x % 4 == 1)}
        p.vol(sugar, (255, 252, 246), (236, 226, 216), (236, 226, 216), WHITE)
        cream = {(16, 10), (17, 10), (16, 11), (17, 11), (18, 11), (16, 12), (17, 12)}
        p.vol(cream, (255, 150, 180), (230, 100, 140), (210, 80, 120), (255, 200, 216))
        p.dots([(18, 10)], (255, 200, 216))
        return p, (5, 10), (11, 10), (8, 12), (6, 12), 17
    p = Pic((56, 28, 22))  # 초코
    body = ell(10, 11.5, 8.7, 6.6)
    glaze = {(x, y) for (x, y) in body if y <= 7 or (y == 8 and x % 5 in (1, 2, 3)) or (y == 9 and x % 5 == 2)}
    glazed(p, body, glaze, GLAZES["초코"], SPRINKLES_RAINBOW)
    return p, (6, 10), (12, 10), (9, 12), (6, 12), 17


def slice_mask(x0, x1, top, bottom):
    m = rect(x0, top + 3, x1, bottom)
    w = x1 - x0 + 1
    m |= ell(x0 + w * 0.3, top + 3.5, w * 0.36, 3.5) | ell(x0 + w * 0.7, top + 3.5, w * 0.36, 3.5)
    return {(x, y) for (x, y) in m if x0 - 1 <= x <= x1 + 1}


CRUMB = ((252, 228, 182), (236, 204, 150), (222, 186, 130), (255, 244, 216))
CRUST = ((200, 124, 60), (176, 102, 44), (150, 84, 34), (224, 152, 86))


def toast(flavour):
    if flavour == "토스트":
        crumb = ((242, 172, 82), (220, 142, 58), (198, 118, 44), (255, 208, 130))
        crust = ((164, 88, 34), (140, 70, 26), (118, 56, 20), (196, 118, 52))
        side = ((150, 80, 30), (110, 54, 18))
    else:
        crumb, crust, side = CRUMB, CRUST, ((186, 112, 50), (140, 78, 30))
    p = Pic((74, 38, 18))
    face = slice_mask(2, 15, 2, 16)
    back = {(x + 2, y + 1) for (x, y) in face}
    p.flat(back - face, side[0])
    for (x, y) in back - face:
        if (x + 1, y) not in back or (x, y + 1) not in back:
            p.px[(x, y)] = side[1]
    p.vol(face, *crust)
    d = depth(face)
    inner = {q for q in face if d[q] >= 2}
    p.vol(inner, *crumb)
    if flavour == "버터":
        p.vol(rect(7, 2, 11, 4), (255, 222, 100), (236, 190, 60), (220, 170, 40), (255, 244, 180), gloss=WHITE)
    elif flavour == "토스트":
        butter = rect(6, 4, 11, 6) | {(6, 7), (11, 7), (9, 7)}
        p.vol(butter, (255, 234, 140), (240, 206, 96), (230, 190, 80), (255, 250, 210), gloss=WHITE)
    elif flavour == "계란":  # a fried egg on top
        white = ell(9, 4.6, 5.6, 2.9) | {(4, 6), (13, 6), (5, 7)}
        p.vol(white, (255, 255, 250), (232, 228, 220), (214, 208, 200), WHITE)
        p.vol(ell(9.5, 4.5, 2.1, 1.7), (255, 184, 40), (236, 150, 20), (220, 130, 10), (255, 220, 120), gloss=WHITE)
    elif flavour in ("초코잼", "꿀"):
        jam = {(x, y) for (x, y) in inner if y <= 5 or (y == 6 and x in (4, 5, 8, 9, 13)) or (y == 7 and x in (5, 9))}
        if flavour == "꿀":
            jam |= {(13, 7), (13, 8)}  # one long drip
            p.vol(jam, (246, 186, 48), (222, 150, 30), (200, 126, 20), (255, 226, 130), gloss=WHITE)
        else:
            p.vol(jam, (112, 62, 36), (88, 46, 26), (72, 36, 20), (150, 96, 64), gloss=(206, 160, 130))
    else:  # 딸기잼
        jam = {(x, y) for (x, y) in inner if y <= 5 or (y == 6 and x in (4, 5, 8, 9, 13)) or (y == 7 and x in (5, 9))}
        p.vol(jam, (226, 48, 80), (190, 30, 62), (160, 20, 50), (255, 110, 132), gloss=(255, 210, 220))
    return p, (5, 9), (11, 9), (8, 11), (5, 11), 18


BUN = ((234, 158, 72), (206, 126, 48), (176, 100, 34), (250, 198, 124))


def band(p, y, h, x0, x1, tone, wave=None):
    base, shade, deep, hi = tone
    for x in range(x0, x1 + 1):
        for j in range(h):
            c = hi if j == 0 else (deep if j == h - 1 else base)
            if x in (x0, x1) and j > 0:
                c = shade
            p.px[(x, y + j)] = c
    if wave:
        for x in range(x0, x1 + 1):
            if wave(x):
                p.px[(x, y + h)] = deep


def burger(flavour):
    """Two parts: the lid (top bun, with the face) and the rest, so the lid can lift."""
    layers = {"치즈": ["lettuce", "cheese", "patty"], "토마토": ["lettuce", "tomato", "patty"],
              "더블": ["lettuce", "patty", "cheese", "patty"], "베이컨": ["lettuce", "bacon", "cheese", "patty"],
              "새우": ["lettuce", "shrimp", "mayo"], "불고기": ["lettuce", "mayo", "bulgogi"]}[flavour]
    top = 3 if flavour == "치즈" else 4
    lid = Pic((64, 32, 18))
    bun = {(x, y) for (x, y) in ell(10, top + 3.8, 8.6, 4.3) if y <= top + 5}
    lid.vol(bun, *BUN, gloss=(255, 230, 180))
    if flavour != "토마토":
        lid.dots([(6, top + 1), (10, top), (14, top + 1), (16, top + 3)], (255, 246, 214))
    if flavour == "더블":
        lid.dots([(10, top - 1), (10, top - 2), (10, top - 3)], (170, 126, 80))
        lid.dots([(11, top - 3), (12, top - 3), (11, top - 2)], (232, 70, 60))
    rest = Pic((64, 32, 18))
    y = top + 6
    for kind in layers:
        if kind == "lettuce":
            band(rest, y, 2, 1, 18, ((112, 200, 70), (80, 160, 50), (60, 130, 40), (170, 232, 110)), wave=lambda x: x % 3 == 1)
            y += 2
        elif kind == "cheese":
            band(rest, y, 1, 2, 17, ((255, 204, 56), (230, 170, 30), (230, 170, 30), (255, 230, 130)), wave=lambda x: x in (5, 6, 13))
            y += 1
        elif kind == "tomato":
            band(rest, y, 1, 2, 17, ((234, 72, 60), (196, 46, 40), (196, 46, 40), (255, 130, 110)))
            y += 1
        elif kind == "bacon":  # wavy strips, red and fat-pink
            for x in range(1, 19):
                yy = y + (x // 2) % 2
                rest.px[(x, yy)] = (200, 70, 60) if x % 4 < 2 else (250, 176, 160)
                rest.px[(x, y + 1 - (x // 2) % 2)] = (170, 50, 44)
            y += 2
        elif kind == "mayo":
            band(rest, y, 1, 2, 17, ((255, 250, 232), (236, 228, 200), (236, 228, 200), WHITE), wave=lambda x: x in (4, 10, 15))
            y += 1
        elif kind == "shrimp":  # a crispy orange patty, crumbs on top
            band(rest, y, 3, 2, 17, ((240, 150, 70), (214, 118, 46), (190, 96, 34), (255, 196, 120)))
            rest.dots([(4, y + 1), (8, y + 1), (12, y + 1), (15, y + 1), (6, y), (11, y)], (255, 210, 150))
            rest.dots([(14, y + 1), (15, y + 2)], (255, 140, 120))  # a pink tail peeking out
            y += 3
        elif kind == "bulgogi":  # dark glossy meat, sesame and green onion
            band(rest, y, 2, 2, 17, ((110, 52, 30), (86, 38, 22), (66, 28, 16), (156, 84, 50)))
            rest.dots([(4, y), (9, y), (14, y)], (255, 240, 200)).dots([(6, y), (12, y), (16, y)], (110, 190, 70))
            y += 2
        elif kind == "patty":
            band(rest, y, 2, 2, 17, ((116, 62, 38), (90, 46, 28), (72, 36, 22), (150, 86, 56)))
            rest.dots([(5, y + 1), (11, y + 1), (15, y)], (90, 46, 28))
            y += 2
    rest.vol(rect(3, y, 16, y + 1) | rect(4, y + 2, 15, y + 2), *BUN, top_light=False)
    return lid, rest, (6, top + 2), (12, top + 2), (9, top + 4), (6, 12), y + 3


FOODS = {"도넛": (["딸기", "크림", "초코", "말차", "레몬", "블루베리"], "roll"),
         "식빵": (["버터", "토스트", "딸기잼", "계란", "초코잼", "꿀"], "sleep"),
         "버거": (["치즈", "토마토", "더블", "베이컨", "새우", "불고기"], "lid")}
WALK = 5
FEET = {"도넛": ((180, 110, 70), (120, 66, 40)), "식빵": ((150, 90, 44), (100, 56, 26)), "버거": ((150, 86, 40), (100, 54, 26))}
FEET_DARK_FLAVOUR = {("식빵", "토스트"): ((140, 76, 30), (96, 48, 18)), ("도넛", "초코"): ((150, 90, 56), (100, 56, 34))}


def frame(food, flavour, mood, f, lid_up=0, feet=False):
    bob = -1 if feet and f in (1, 3) and mood != "held" else 0
    fc = FEET_DARK_FLAVOUR.get((food, flavour), FEET[food])
    if food == "버거":
        lid, rest, L, R, M, fx, ground = burger(flavour)
        put_face(lid, mood, f, L, R, M)
        if feet:
            bottom = max(y for _, y in rest.px)
            add_feet(rest, fx, bottom + 1 + bob, bottom + 2, f, mood, *fc)  # feet before the bob, so they stay on the ground
        rest.moved(0, 0)
        im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        base = rest.image()
        if bob:
            body_part = Pic(rest.outline)
            body_part.px = {k: v for k, v in rest.px.items() if k[1] <= bottom}
            feet_part = Pic(rest.outline)
            feet_part.px = {k: v for k, v in rest.px.items() if k[1] > bottom}
            base = feet_part.image()
            base.alpha_composite(body_part.moved(0, bob).image())
        im.alpha_composite(base)
        im.alpha_composite(lid.moved(0, bob - lid_up).image())
        return im
    p, L, R, M, fx, ground = (donut if food == "도넛" else toast)(flavour)
    put_face(p, mood, f, L, R, M)
    body = p.image()
    if not feet:
        return body
    bottom = max(y for _, y in p.px)
    legs = Pic(p.outline)
    add_feet(legs, fx, bottom + 1 + bob, bottom + 2, f, mood, *fc)
    im = legs.image()
    moved = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    moved.alpha_composite(body, (0, bob))
    im.alpha_composite(moved)
    return im


HOP = [0, 0, 4, 7, 3]  # how high each walking frame is off the ground: stand, squashed, going up, top, coming down


def hop(im, f, mood):
    """Slime hop: frame 0 stands, 1 squashed flat on the ground, 2 stretched up off it, 3 at the top, 4 coming down."""
    a = np.array(im)
    ys, xs = np.nonzero(a[:, :, 3])
    if not len(ys) or mood == "held":
        return im
    top, bottom, left, right = ys.min(), ys.max(), xs.min(), xs.max()
    r = bottom - 3                      # a row low in the body, under the face
    c1, c2 = left + 3, right - 3        # a column in each side
    if f == 1:                          # squash: one row out, a column more on each side
        a = np.delete(a, r, axis=0)
        a = np.insert(a, 0, 0, axis=0)
        a = np.insert(a, c2, a[:, c2], axis=1)
        a = np.insert(a, c1, a[:, c1], axis=1)
        a = np.delete(a, [0, a.shape[1] - 1], axis=1)
    elif f in (2, 4):                   # stretch: a row more, a column less on each side
        a = np.insert(a, r, a[r], axis=0)
        a = np.delete(a, 0, axis=0)
        a = np.delete(a, [c1, c2], axis=1)
        a = np.insert(a, 0, 0, axis=1)
        a = np.insert(a, a.shape[1], 0, axis=1)
    up = HOP[f] if f < len(HOP) else 0
    if up:
        a = np.roll(a, -up, axis=0)
        a[-up:] = 0
    return Image.fromarray(a, "RGBA")


def fit(images, ref):
    """Into the 22x22 frame: the reference picture's feet on the bottom row, centred left to right."""
    bb = ref.getbbox()
    dx = (S - (bb[2] - bb[0])) // 2 - bb[0]
    dy = (S - 2) - (bb[3] - 1)  # one row left under the feet for the white ring
    out = []
    for im in images:
        f = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        f.alpha_composite(im, (dx, dy)) if dx >= 0 and dy >= 0 else f.paste(im.crop((max(0, -dx), max(0, -dy), D, D)), (max(0, dx), max(0, dy)))
        out.append(f)
    return out


def ringed(f):
    """The white ring round the outline that every skin has, baked into the picture."""
    out = f.copy()
    for y in range(S):
        for x in range(S):
            if f.getpixel((x, y))[3] == 0 and any(0 <= q[0] < S and 0 <= q[1] < S and f.getpixel(q)[3]
                                                  for q in near4((x, y))):
                out.putpixel((x, y), (255, 255, 255, 255))
    return out


def strip(frames):
    im = Image.new("RGBA", (S * len(frames), S), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        im.alpha_composite(ringed(f), (i * S, 0))
    return im


def make(out):
    os.makedirs(out, exist_ok=True)
    made = []
    spots = {}
    for food, (flavours, act) in FOODS.items():
        for k, flavour in enumerate(flavours):
            stem = food if k == 0 else f"{food}@{flavour}"
            ref = frame(food, flavour, "base", 0)
            bb = ref.getbbox()
            dx, dy = (S - (bb[2] - bb[0])) // 2 - bb[0], (S - 2) - (bb[3] - 1)
            if food == "버거":
                _, _, L, R, M, _, _ = burger(flavour)
            else:
                _, L, R, M, _, _ = (donut if food == "도넛" else toast)(flavour)
            top = bb[1] + dy + 1
            if food == "버거" and flavour == "더블":
                top += 3  # under the flag
            spots[(food, flavour)] = {"head": [S // 2 - (1 if food == "식빵" else 0), top], "head_w": 16,
                                      "eyes": [[L[0] + 1 + dx, L[1] + 3 + dy], [R[0] + 1 + dx, R[1] + 3 + dy]],
                                      "neck": [S // 2 - (1 if food == "식빵" else 0), M[1] + 5 + dy], "neck_w": 14}
            for mood in MOODS:
                frames = [hop(fr, f, mood) for f, fr in enumerate(fit([frame(food, flavour, mood, f) for f in range(WALK)], ref))]
                name = stem + ("" if mood == "base" else "_" + mood) + ".png"
                strip(frames).save(os.path.join(out, name))
                made.append(name)
            if act == "roll":  # tumbling over: the body turned a quarter each frame
                body = frame(food, flavour, "happy", 0, feet=False)
                turns = [body, body.transpose(Image.Transpose.ROTATE_270), body.transpose(Image.Transpose.ROTATE_180),
                         body.transpose(Image.Transpose.ROTATE_90)]
                frames = []
                for t in turns:  # each on the ground
                    bb = t.getbbox()
                    f = Image.new("RGBA", (S, S), (0, 0, 0, 0))
                    f.alpha_composite(t.crop(bb), ((S - (bb[2] - bb[0])) // 2, S - 1 - (bb[3] - bb[1])))
                    frames.append(f)
            elif act == "lid":  # the top bun lifts to peek, then settles
                ups = [0, 1, 2, 3, 3, 3, 2, 1]
                frames = fit([frame(food, flavour, "mischief" if u >= 2 else "base", 0, lid_up=u) for u in ups], ref)
            else:  # sleep: sat down flat on the ground, feet tucked in, eyes shut
                body = frame(food, flavour, "sleepy", 0, feet=False)
                bb = body.getbbox()
                f = Image.new("RGBA", (S, S), (0, 0, 0, 0))
                f.alpha_composite(body.crop(bb), ((S - (bb[2] - bb[0])) // 2, S - 1 - (bb[3] - bb[1])))
                frames = [f]
            name = f"{stem}_{act}.png"
            strip(frames).save(os.path.join(out, name))
            made.append(name)
    import json
    lift = [0, -1] + HOP[2:]
    for food, (flavours, act) in FOODS.items():
        spec = {"zoom": 2, "wear": spots[(food, flavours[0])], "lift": lift, "shift": [0, -1] + HOP[2:],
                "flavours": {f: {"wear": spots[(food, f)]} for f in flavours[1:]}}
        if act == "roll":
            spec.update(acts=["roll"], loops=["roll"], bare=["roll"])
        elif act == "lid":
            spec.update(acts=["lid"], bare=["lid"])
        else:
            spec["poses"] = {"sleepy": "sleep"}
        with open(os.path.join(out, food + ".json"), "w", encoding="utf-8") as fh:
            json.dump(spec, fh, ensure_ascii=False)
    return made


if __name__ == "__main__":
    made = make(sys.argv[1])
    print(len(made), "pictures")
