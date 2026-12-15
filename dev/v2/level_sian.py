"""Level rewards: four ways. python level_sian.py <output folder>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 2
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
F = "C:/Windows/Fonts/"
def font(size, bold=False): return ImageFont.truetype(F + ("malgunbd.ttf" if bold else "malgun.ttf"), int(size * S))
PAGE, INK, DIM = (250, 246, 240), (32, 32, 40), (120, 120, 132)
CARD, CTEXT, CDIM, BOX, ACCENT = (43, 37, 34), (244, 237, 232), (194, 182, 173), (58, 50, 46), (224, 123, 83)
DESK = (196, 214, 226)
BEAR = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA").crop((0, 0, 20, 20))
def P(*v): return [int(x * S) for x in v]
def bear(img, x, y, k=3):
    img.alpha_composite(BEAR.resize((20 * k * S, 20 * k * S), Image.NEAREST), (int(x * S), int(y * S)))
def shadow(img, x, y, w, h, r):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(P(x + 2, y + 4, x + w + 2, y + h + 4), r * S, fill=(0, 0, 0, 60))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
def bubble(img, x, y, text, fill=CARD, fg=CTEXT, outline=None, w=None):
    d = ImageDraw.Draw(img)
    tw = d.textlength(text, font=font(10)) / S
    w = w or tw + 20
    shadow(img, x, y, w, 26, 6)
    d.rounded_rectangle(P(x, y, x + w, y + 26), 6 * S, fill=fill, outline=outline, width=2 * S if outline else 0)
    d.text(P(x + 10, y + 5), text, font=font(10), fill=fg)
def pixel(img, x, y, rows, colors, k=4):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in colors:
                d.rectangle(P(x + i * k, y + j * k, x + i * k + k - 1, y + j * k + k - 1), fill=colors[ch])
W, H = 700, 520
def board(title, sub, foot):
    img = Image.new("RGBA", (W * S, H * S), PAGE + (255,))
    d = ImageDraw.Draw(img)
    d.text(P(28, 22), title, font=font(20, True), fill=INK)
    for i, l in enumerate(sub):
        d.text(P(28, 56 + 20 * i), l, font=font(12), fill=DIM)
    d.rounded_rectangle(P(28, H - 54, W - 28, H - 20), 10 * S, fill=(255, 238, 228))
    d.text(P(44, H - 46), foot, font=font(12.5, True), fill=ACCENT)
    return img, d
boards = []

# A. a road of rewards
img, d = board("A. 레벨 길: 5레벨마다 하나씩", ["레벨마다 무엇이 열리는지 길처럼 보여요. 설정 창의 새 탭 '레벨'에 있어요.",
               "옷, 간식, 장난감, 말풍선, 춤이 골고루 섞여 있어요."], "가장 한눈에 보여요 · 다음 목표가 늘 보여요")
d.rounded_rectangle(P(28, 110, W - 28, H - 70), 12 * S, fill=CARD)
d.text(P(48, 124), "Lv.23  ■■■□□  다음 레벨까지 64", font=font(12, True), fill=CTEXT)
stops = [(5, "새 간식", "붕어빵", True), (10, "말풍선", "크림색", True), (15, "장난감", "비치볼", True), (20, "옷", "별빛", True),
         (25, "새 춤", "빙글빙글", False), (30, "옷", "셰프", False), (40, "발자국", "반짝이", False), (50, "칭호", "전설의 뭉치", False)]
y0 = 230
d.line(P(70, y0, W - 70, y0), fill=(90, 80, 74), width=4 * S)
d.line(P(70, y0, 70 + (W - 140) * 3.5 / 7, y0), fill=ACCENT, width=4 * S)
for i, (lv, kind, name, got) in enumerate(stops):
    x = 70 + (W - 140) * i / 7
    d.ellipse(P(x - 11, y0 - 11, x + 11, y0 + 11), fill=ACCENT if got else BOX, outline=(122, 106, 96), width=S)
    d.text(P(x - 7 if lv < 10 else x - 9, y0 - 8), str(lv), font=font(9, True), fill=(255, 255, 255) if got else CDIM)
    top = i % 2 == 0
    ty = y0 - 62 if top else y0 + 22
    d.text(P(x - 24, ty), kind, font=font(9), fill=CDIM)
    d.text(P(x - 24, ty + 16), name, font=font(10.5, True), fill=CTEXT if got else (140, 128, 120))
bear(img, 70 + (W - 140) * 3.5 / 7 - 30, y0 + 66, 3)
bubble(img, 70 + (W - 140) * 3.5 / 7 + 32, y0 + 80, "다음은 새 춤이에요! 2레벨만 더~")
boards.append(img)

# B. speech bubble looks
img, d = board("B. 말풍선 꾸미기", ["레벨이 오르면 말풍선 모양이 하나씩 열려요. 우클릭 → 뭉치 설정에서 골라요.",
               "매일 보는 거라 바뀐 게 바로 느껴져요."], "가장 자주 보여요 · 그림이 적게 들어요")
looks = [(1, "기본", CARD, CTEXT, None), (10, "크림", (255, 244, 225), (80, 60, 40), (230, 200, 160)),
         (20, "하늘", (214, 236, 255), (30, 60, 100), (150, 190, 230)), (30, "별밤", (30, 34, 70), (240, 236, 255), (120, 120, 200)),
         (40, "딸기우유", (255, 226, 234), (120, 40, 70), (240, 160, 190)), (50, "황금", (255, 236, 170), (110, 80, 10), (220, 170, 40))]
for i, (lv, name, fill, fg, line) in enumerate(looks):
    col, row = i % 2, i // 2
    x, y = 48 + col * 320, 120 + row * 110
    bear(img, x, y + 30, 3)
    bubble(img, x + 66, y + 18, "오늘도 같이 놀아요~", fill=fill, fg=fg, outline=line, w=170)
    d.text(P(x + 66, y + 54), f"Lv.{lv}  {name}", font=font(10.5, True), fill=INK if lv <= 20 else DIM)
    if lv > 20:
        d.text(P(x + 170, y + 54), "잠김", font=font(10), fill=DIM)
    if name == "별밤":
        for sx, sy in ((x + 222, y + 22), (x + 228, y + 36)):
            d.polygon(P(sx, sy - 4, sx + 3, sy, sx, sy + 4, sx - 3, sy), fill=(255, 230, 120))
boards.append(img)

# C. new snacks and toys
img, d = board("C. 새 간식과 장난감", ["레벨이 오르면 간식 주기, 공 던져 주기에 새 것이 섞여 나와요.",
               "뭉치마다 좋아하는 게 달라서 반응도 달라요."], "놀이가 다양해져요 · 픽셀 그림이 몇 개 필요해요")
items = [(1, "꿀·쿠키·사과", None), (8, "붕어빵", ["..XXXX..", ".XXYYXX.", "XXYYYYXX", "XYYZZYYX", "XXYYYYXX", ".XXYYXX.", "..XXXX.."]),
         (15, "비치볼", ["..RRWW..", ".RRRWWW.", "RRRRWWWB", "YYYYBBBB", "YYYYBBBB", ".YYYBBB.", "..YYBB.."]),
         (25, "케이크", ["...R....", "..WWWW..", ".WWWWWW.", "PPPPPPPP", "WWWWWWWW", "PPPPPPPP", "WWWWWWWW"]),
         (35, "원반", ["........", "..GGGG..", ".GLLLLG.", "GLLLLLLG", ".GLLLLG.", "..GGGG..", "........"]),
         (45, "생일 풍선", ["..RRR...", ".RRRRR..", ".RRRRR..", "..RRR...", "...R....", "...K....", "....K..."])]
pal = {"X": (170, 110, 50), "Y": (220, 160, 80), "Z": (120, 60, 40), "R": (230, 80, 80), "W": (250, 250, 245), "B": (80, 140, 230),
       "P": (240, 160, 190), "G": (60, 160, 120), "L": (120, 210, 170), "K": (80, 80, 80)}
d.rounded_rectangle(P(28, 110, W - 28, H - 70), 12 * S, fill=DESK)
d.rectangle(P(28, H - 100, W - 28, H - 70), fill=(60, 66, 78))
for i, (lv, name, rows) in enumerate(items):
    x = 50 + i * 104
    d.rounded_rectangle(P(x, 128, x + 92, 250), 10 * S, fill=CARD)
    if rows:
        pixel(img, x + 30, 148, rows, pal, 4)
    else:
        d.text(P(x + 14, 156), "기본", font=font(11, True), fill=CDIM)
    d.text(P(x + 10, 196), name, font=font(10.5, True), fill=CTEXT)
    d.text(P(x + 10, 220), f"Lv.{lv}", font=font(10), fill=ACCENT if lv <= 23 else CDIM)
bear(img, 260, 328, 3)
pixel(img, 330, 360, items[2][2], pal, 4)
bubble(img, 300, 290, "비치볼이다! 통통 튄다~")
boards.append(img)

# D. titles
img, d = board("D. 칭호 (이름표)", ["10레벨마다 칭호가 바뀌어요. 메뉴 맨 위, 설정 창, 친구 뭉치가 놀러 올 때 보여요.",
               "이웃 뭉치에게도 보여서 살짝 자랑할 수 있어요."], "가장 간단해요 · 이웃과 이어져요")
titles = [(1, "아기 뭉치"), (10, "새싹 친구"), (20, "단짝"), (30, "놀이 대장"), (40, "베테랑"), (50, "전설의 뭉치")]
d.rounded_rectangle(P(28, 110, 330, H - 70), 12 * S, fill=CARD)
for i, (lv, t) in enumerate(titles):
    y = 128 + i * 46
    got = lv <= 23
    d.rounded_rectangle(P(46, y, 312, y + 36), 8 * S, fill=ACCENT if lv == 20 else BOX)
    d.text(P(60, y + 8), f"Lv.{lv}", font=font(10.5, True), fill=(255, 255, 255) if got else CDIM)
    d.text(P(124, y + 7), t, font=font(12, True), fill=(255, 255, 255) if got else (140, 128, 120))
d.rounded_rectangle(P(350, 110, W - 28, H - 70), 12 * S, fill=DESK)
d.rectangle(P(350, H - 100, W - 28, H - 70), fill=(60, 66, 78))
bear(img, 420, 330, 3)
d.rounded_rectangle(P(404, 400, 512, 420), 6 * S, fill=CARD)
d.text(P(414, 401), "단짝 · Lv.23", font=font(9.5, True), fill=(255, 220, 160))
bubble(img, 380, 140, "우클릭 맨 위:  Lv.23 단짝  ■■■□□", w=260)
bubble(img, 470, 250, "이웃 뭉치: 오! 단짝이네?")
boards.append(img)

os.makedirs(OUT, exist_ok=True)
names = ["A-레벨길", "B-말풍선", "C-간식장난감", "D-칭호"]
for b, n in zip(boards, names):
    b.convert("RGB").save(os.path.join(OUT, f"레벨보상-{n}.png"))
sheet = Image.new("RGB", (W * 2 * S + 20 * S, H * 2 * S + 20 * S), (236, 230, 222))
for i, b in enumerate(boards):
    sheet.paste(b.convert("RGB"), ((i % 2) * (W + 20) * S, (i // 2) * (H + 20) * S))
sheet = sheet.resize((sheet.width * 3 // 5, sheet.height * 3 // 5), Image.LANCZOS)
sheet.save(os.path.join(OUT, "레벨보상-한눈에.png"))
print("saved")
