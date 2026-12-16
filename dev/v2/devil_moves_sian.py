"""The devil's own moves (2026-12-16 시안): two little devils, one sitting on the other.
가. 끙차… 털썩: the one below wobbles, the top one slips off, the one below sighs, the top one climbs back.
나. 꼬리와 날개: a spade tail swishing behind, tiny bat wings flapping as it hops.
다. 살금살금 왁!: hunched, shifty eyes, tiptoeing up to a friend, then 왁!
    python devil_moves_sian.py <out folder>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
N = 23
walk = Image.open(os.path.join(SK, "데빌.png")).convert("RGBA")
WALK = [walk.crop((i * N, 0, i * N + N, N)) for i in range(walk.width // N)]
WHITE = (255, 255, 255)
PAL = {"O": (51, 16, 16), "c": (90, 28, 28), "d": (255, 107, 90), "e": (232, 39, 39), "f": (181, 22, 47),
       "g": (0, 0, 0), "h": (250, 115, 62), "i": (126, 16, 48), "j": (143, 211, 255), "W": WHITE, "p": (255, 150, 170)}

def strip(img, box):
    """a part of the picture without its white rim: {(x, y): colour}"""
    x0, y0, x1, y1 = box
    return {(x - x0, y - y0): img.getpixel((x, y))[:3] for x in range(x0, x1) for y in range(y0, y1)
            if img.getpixel((x, y))[3] and img.getpixel((x, y))[:3] != WHITE}
# the lifted frame has the two apart: the top devil rows 0-10, the one below rows 12-22, the trident x 16-22
TOP = strip(WALK[2], (0, 0, 16, 11))
BOT = strip(WALK[2], (0, 12, 16, 23))
FORK = strip(WALK[2], (16, 0, 23, 23))
# sparkles of white inside the eyes and the fang are white too: put them back
TOP.update({(6, 7): WHITE, (11, 7): WHITE, (9, 9): WHITE})

class Pic:
    def __init__(self, w, h):
        self.w, self.h, self.px = w, h, {}
    def add(self, part, x, y):
        for (a, b), c in part.items():
            self.px[(a + x, b + y)] = c
    def put(self, x, y, rows):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in PAL:
                    self.px[(x + i, y + j)] = PAL[ch]
    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        rim = set()
        for (x, y), c in self.px.items():
            if c == WHITE:
                continue
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in self.px:
                    rim.add(q)
        for (x, y) in rim:
            if 0 <= x < self.w and 0 <= y < self.h:
                img.putpixel((x, y), WHITE + (255,))
        for (x, y), c in self.px.items():
            if 0 <= x < self.w and 0 <= y < self.h:
                img.putpixel((x, y), c + (255,))
        return img

# faces, drawn on a part that sits at (x, y): the top devil's eyes are x 5-6 and 10-11, rows 6-7
def top_face(p, x, y, kind):
    p.put(x + 4, y + 5, ["eeeeeeee", "eeeeeeee", "eeeeeeee", "eeeeeeee"])
    p.put(x + 3, y + 8, ["h"]); p.put(x + 12, y + 8, ["h"])
    if kind == "oops":  # > <, a little o
        p.put(x + 5, y + 5, ["g....g", ".g..g.", "g....g"])
        p.put(x + 7, y + 8, ["OO", "OO"])
    elif kind == "sly":  # half-shut, looking to the side, a smirk
        p.put(x + 5, y + 6, ["OOO..OOO", ".gg...gg"])
        p.put(x + 7, y + 8, ["...O", "OOO."])
    elif kind == "boo":  # wide eyes, big open mouth
        p.put(x + 5, y + 5, ["gg...gg", "gg...gg", "gW...gW"])
        p.put(x + 6, y + 8, ["OOOO", "OiiO", "OppO", ".OO."])
    elif kind == "grin":  # ^ ^ and the fang
        p.put(x + 5, y + 6, [".g...g.", "g.g.g.g"])
        p.put(x + 7, y + 8, ["OOO", "..W"])
def bot_face(p, x, y, kind):
    p.put(x + 4, y + 2, ["eeeeeeee"] * 5)
    if kind == "phew":  # ^ ^, a small smile, no sweat
        p.put(x + 4, y + 3, [".O....O.", "O.O..O.O"])
        p.put(x + 6, y + 5, ["O..O", ".OO."])
        p.put(x + 3, y + 4, ["h"]); p.put(x + 12, y + 4, ["h"])
    elif kind == "worn":  # - -, puffing
        p.put(x + 4, y + 3, ["OO...OO"])
        p.put(x + 7, y + 5, ["OO", "OO"])
        p.put(x + 12, y + 2, ["j", "j"])
    elif kind == "strain+":  # the usual > < and gritted teeth, an extra drop flying off
        p.put(x + 4, y + 2, ["O......O", ".O....O.", "O......O"])
        p.put(x + 6, y + 5, [".O.O", "O.O.O"])
        p.put(x + 12, y + 2, ["j", "j"])

W, H = 64, 36     # one scene, in dots
GX, GY = 22, 12   # where the devil's own 23x23 frame sits in it
def devil(p, dx=0, top=(0, 0), bot=(0, 0), fork=(0, 0), tf=None, bf=None, feet=2):
    """the two devils and the trident; top/bot/fork: (dx, dy) from where they stand"""
    bx, by = GX + dx + bot[0], GY + 12 + bot[1]
    p.add(BOT if feet == 2 else strip(WALK[feet], (0, 12, 16, 23)), bx, by)
    if bf:
        bot_face(p, bx, by, bf)
    if fork is not None:
        p.add(FORK, GX + dx + 16 + fork[0], GY + fork[1])
    if top is not None:
        tx, ty = GX + dx + top[0], GY + 2 + top[1]
        p.add(TOP, tx, ty)
        if tf:
            top_face(p, tx, ty, tf)

# ----- 가. 끙차… 털썩
def revolt(t):
    k = t % 44
    p = Pic(W, H)
    if k < 10:  # wobbling more and more, the top one swaying further
        s = [0, 1, 0, -1, 0, 1, 2, 1, -1, -2][k]
        devil(p, bot=(s // 2, 0), top=(s, 0), bf="strain+" if k >= 5 else None, tf="oops" if k >= 7 else None)
    elif k < 14:  # off it slips, to the left, and lands on its bottom
        path = [(-4, 1), (-8, 4), (-12, 9), (-14, 11)][k - 10]
        devil(p, top=None, bf="worn")
        p.add(TOP, GX + path[0], GY + 2 + path[1]); top_face(p, GX + path[0], GY + 2 + path[1], "oops")
    elif k < 24:  # free: the one below stretches up and sighs
        up = [-1, -2, -2, -2, -2, -1, 0, 0, 0, 0][k - 14]
        devil(p, top=None, bot=(0, up), bf="phew")
        p.add(TOP, GX - 14, GY + 13); top_face(p, GX - 14, GY + 13, "oops" if k < 18 else "sly")
    elif k < 32:  # the top one hops back on
        path = [(-14, 11), (-13, 6), (-11, 1), (-8, -3), (-5, -4), (-2, -2), (0, 0), (0, 0)][k - 24]
        devil(p, top=None, bf="phew" if k < 30 else "strain+")
        p.add(TOP, GX + path[0], GY + 2 + path[1]); top_face(p, GX + path[0], GY + 2 + path[1], "grin")
    else:
        devil(p, tf="grin" if k < 38 else None, bf="strain+" if k < 36 else None)
    return p.image()

# ----- 나. 꼬리와 날개
TAILS = [["..O..", ".OeO.", "OeeeO", ".OOO.", "..O..", "..O..", "...O.", "....O"],   # up
         ["......", "......", ".O....", "OeO...", "OeeOO.", "OeO..O", ".O....", "......"],  # back
         ["...O.", "..OeO", ".OeeeO", "..OOO.", "...O..", "...O..", "....O.", "....O."]]
WINGS = {"up": (["O....", "OOO..", "OeeOO", ".OeeO", "..O.O"], ["....O", "..OOO", "OOeeO", "OeeO.", "O.O.."]),
         "down": ([".....", "...OO", ".OOeO", "OeeeO", "O.O.O"], [".....", "OO...", "OeOO.", "OeeeO", "O.O.O"])}
def tail_wings(t):
    k = t % 20
    i = k // 2 % 5
    lift = [0, 1, 2, 1, 0][i]
    p = Pic(W, H)
    devil(p, dx=0, top=(0, 2 - lift), feet=i)
    # the tail comes out of the lower one's back (left side, row 18), swishing up, back, up, over
    tp = [0, 0, 1, 1, 0, 0, 2, 2, 0, 0][k // 2 % 10]
    p.put(GX - 4 + (1 if tp == 2 else 0), GY + 11, TAILS[tp])
    # the wings sit on the top one's sides, up while it is up
    w = WINGS["up" if lift >= 1 else "down"]
    ty = GY + 2 + 2 - lift
    p.put(GX - 3, ty + 3, w[0]); p.put(GX + 14, ty + 3, w[1])
    p.add(FORK, GX + 16, GY)  # the trident stays in front of the wing
    return p.image()

# ----- 다. 살금살금 왁!  (a little friend stands to the right)
def friend_pic():
    peng = Image.open(os.path.join(SK, "펭귄.png")).convert("RGBA")
    n = peng.height
    return peng.crop((0, 0, n, n)), Image.open(os.path.join(SK, "펭귄_oops.png")).convert("RGBA").crop((0, 0, n, n))
def sneak(t):
    k = t % 40
    p = Pic(W, H)
    if k < 18:  # tiptoe, tiptoe: hunched (top sunk a dot), eyes to the side, step by step
        step = k // 3
        dx = -10 + step * 2
        devil(p, dx=dx, top=(0, 1), fork=(0, 1), tf="sly", feet=[1, 3][step % 2])
    elif k < 22:  # a breath in…
        devil(p, dx=2, top=(0, 1), fork=(0, 1), tf="sly")
    elif k < 30:  # 왁!
        jump = [-4, -6, -6, -5, -4, -3, -2, -1][k - 22]
        devil(p, dx=2, top=(0, jump), fork=(0, jump // 2), tf="boo", bf="strain+")
    else:  # 히히
        devil(p, dx=2, tf="grin")
    return p.image(), k

if __name__ == "__main__":
    Z = 6
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    small = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
    PW, PH = W * Z, 120 + H * Z
    titles = [("가. 끙차… 털썩", "아래 데빌이 힘들어서 휘청,|위 데빌이 미끄러졌다가 다시 올라타요"),
              ("나. 꼬리와 날개", "뾰족 꼬리가 살랑살랑,|통통 뛸 때 작은 박쥐 날개가 파닥"),
              ("다. 살금살금 왁!", "몸을 낮추고 살금살금 다가가서|친구를 왁! 놀래 줘요")]
    peng, peng_oops = friend_pic()
    frames = []
    for t in range(88):
        im = Image.new("RGB", (PW * 3, PH), (255, 244, 240)); d = ImageDraw.Draw(im)
        d.rectangle((0, PH - 26, PW * 3, PH), fill=(225, 190, 180))
        for i, (a, b) in enumerate(titles):
            if i:
                d.line((PW * i, 0, PW * i, PH - 26), fill=(235, 210, 200), width=3)
            d.text((PW * i + 16, 12), a, font=font, fill=(120, 30, 30))
            for j, line in enumerate(b.split("|")):
                d.text((PW * i + 16, 46 + 22 * j), line, font=small, fill=(150, 80, 70))
        pics = [revolt(t), tail_wings(t)]
        sp, k = sneak(t)
        for i, pic in enumerate(pics + [sp]):
            if i == 2:  # the friend, startled at 왁
                f = peng_oops if 22 <= k < 32 else peng
                fy = -3 if 22 <= k < 26 else 0
                sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                sc.alpha_composite(f, (W - f.width - 1, H - f.height + fy))
                sc.alpha_composite(pic)
                pic = sc
            big = pic.resize((W * Z, H * Z), Image.NEAREST)
            im.paste(big, (PW * i, PH - 26 - big.height + 2 * Z), big)
        k1 = t % 44
        if 6 <= k1 < 12:
            d.text((PW * 0 + 150, 100), "끄응…", font=small, fill=(120, 60, 60))
        if 14 <= k1 < 22:
            d.text((PW * 0 + 210, 100), "휴~ 살았다", font=small, fill=(120, 60, 60))
        if 26 <= k1 < 36:
            d.text((PW * 0 + 160, 100), "히히, 다시 탄다~", font=small, fill=(120, 60, 60))
        if k < 18:
            d.text((PW * 2 + 40, 100), "살금… 살금…", font=small, fill=(120, 60, 60))
        if 22 <= k < 30:
            d.text((PW * 2 + 120, 96), "왁!!", font=font, fill=(200, 30, 30))
            d.text((PW * 2 + 300, 120), "히익!", font=small, fill=(60, 80, 140))
        frames.append(im)
    frames[0].save(os.path.join(OUT, "데빌-동작-시안.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
    still = [revolt(7), revolt(12), revolt(16), revolt(28), tail_wings(0), tail_wings(4), sneak(9)[0], sneak(23)[0]]
    sw = Image.new("RGB", (len(still) * (W * 4 + 8), H * 4 + 16), (255, 244, 240))
    for i, pic in enumerate(still):
        big = pic.resize((W * 4, H * 4), Image.NEAREST)
        sw.paste(big, (8 + i * (W * 4 + 8), 8), big)
    sw.save(os.path.join(OUT, "데빌-동작-장면.png"))
    print("saved")
