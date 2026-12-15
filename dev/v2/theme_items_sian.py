"""Level rewards, round 2: new snacks and toys drawn again, and whole-look themes. python theme_items_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 2
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(size, bold=False): return ImageFont.truetype(F + ("malgunbd.ttf" if bold else "malgun.ttf"), int(size * S))
PAGE, INK, DIM, ACCENT = (250, 246, 240), (32, 32, 40), (120, 120, 132), (224, 123, 83)
BEAR = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA").crop((0, 0, 20, 20))
def P(*v): return [int(x * S) for x in v]
def bear(img, x, y, k=3):
    img.alpha_composite(BEAR.resize((20 * k * S, 20 * k * S), Image.NEAREST), (int(x * S), int(y * S)))
def shadow(img, box, r, a=60):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle(P(x0 + 2, y0 + 4, x1 + 2, y1 + 4), r * S, fill=(0, 0, 0, a))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
def pixel(img, x, y, rows, pal, k):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal:
                d.rectangle(P(x + i * k, y + j * k, x + i * k + k - 0.01, y + j * k + k - 0.01), fill=pal[ch])

# ---------- 1. snacks and toys, again: an outline, a light side, a shadow side
OLD = {  # how the pet draws its snacks now (8x8), to sit next to the new ones
    "꿀": ["..kkkk..", ".kwwwwk.", "..yyyy..", ".oooooo.", "oooYYooo", "ooYooYoo", "oooooooo", ".oooooo."],
    "쿠키": [".cccccc.", "ccdcccdc", "cccccccc", "cdcccdcc", "cccccccc", "ccdcccdc", "cccccccc", ".cccccc."],
    "사과": ["....g...", "...g.ll.", ".rrrrrr.", "rrwrrrrr", "rwrrrrrr", "rrrrrrrr", "rrrrrrrr", ".rrrrrr."],
    "공": ["..bbbb..", ".bbbbbb.", "bbwwwwbb", "wwwwwwww", "wwwwwwww", "bbwwwwbb", ".bbbbbb.", "..bbbb.."],
}
OLD_PAL = {"p": (242, 160, 168), "k": (122, 74, 42), "w": (244, 237, 232), "y": (244, 197, 66), "o": (217, 144, 47),
           "Y": (247, 215, 116), "c": (217, 162, 95), "d": (90, 52, 32), "g": (107, 74, 42), "l": (95, 174, 78),
           "r": (229, 72, 95), "b": (74, 127, 214)}
K = (58, 36, 24)
NEW = [
    (8, "붕어빵", "간식", {"K": K, "y": (232, 169, 81), "Y": (250, 214, 128), "o": (196, 120, 48), "d": (160, 92, 40), "e": (40, 24, 16)}, [
        ".....KKKKK....",
        "...KKYYYyyK..K",
        "..KYYyydyydKKK",
        ".KYyyydyydyyyK",
        "KyeyKyyyyyyyyK",
        "KyyyKydyydyyKK",
        ".KoyyydyydyoKK",
        "..KoyyyyyyoK.K",
        "...KKooooKK...",
        ".....KKKK.....",
    ]),
    (15, "비치볼", "장난감", {"K": K, "r": (229, 72, 95), "R": (180, 44, 70), "w": (250, 248, 240), "W": (255, 255, 255),
                          "b": (74, 140, 230), "B": (48, 96, 180), "y": (247, 205, 70), "Y": (210, 160, 40)}, [
        "....KKKKK....",
        "..KKrrwwwKK..",
        ".KrWrrwwwwbK.",
        ".KWrrrwwwbbK.",
        "KrrrrrwwbbbbK",
        "KyyyyyWbbbbbK",
        "KyyyyyybbbbBK",
        "KyyyyyyBbbbBK",
        ".KYyyyyBbbBK.",
        ".KYYyyyBBBBK.",
        "..KKYYYBBKK..",
        "....KKKKK....",
    ]),
    (25, "딸기 케이크", "간식", {"K": K, "r": (229, 72, 95), "R": (255, 140, 150), "l": (95, 174, 78), "w": (255, 250, 240),
                             "W": (230, 220, 205), "p": (250, 176, 190), "c": (232, 190, 120), "C": (200, 150, 90)}, [
        ".....l.......",
        "....KlK......",
        "...KrRrK.....",
        "...KrrrK.....",
        ".KKKKKKKKKKK.",
        "KwwwwwwwwwwwK",
        "KwwwwwwwwwwWK",
        "KppppppppppWK",
        "KccccccccccCK",
        "KwwwwwwwwwwWK",
        "KccccccccccCK",
        ".KKKKKKKKKKK.",
    ]),
    (35, "원반", "장난감", {"K": K, "g": (80, 190, 150), "G": (150, 230, 200), "d": (40, 130, 100), "L": (120, 215, 180)}, [
        "....KKKK....",
        "..KKGGGgKK..",
        ".KGGgggggdK.",
        ".KGgddddgdK.",
        "KGgdLLLLdgdK",
        "KGgdLLLLdgdK",
        "KggdLLLLdgdK",
        "KggdLLLLdgdK",
        ".KgddddddgK.",
        ".KdgggggddK.",
        "..KKddddKK..",
        "....KKKK....",
    ]),
    (45, "풍선", "장난감", {"K": K, "r": (240, 110, 150), "R": (190, 70, 110), "W": (255, 230, 240), "s": (150, 140, 135)}, [
        "...KKKKK...",
        "..KrrrrrK..",
        ".KrWWrrrrK.",
        "KrrWrrrrrRK",
        "KrrrrrrrrRK",
        "KrrrrrrrrRK",
        ".KrrrrrrRK.",
        "..KrrrrRK..",
        "...KKRKK...",
        "....KKK....",
        ".....s.....",
        "....s......",
        ".....s.....",
        "......s....",
    ]),
]
W1, H1 = 900, 600
img = Image.new("RGBA", (W1 * S, H1 * S), PAGE + (255,))
d = ImageDraw.Draw(img)
d.text(P(28, 22), "새 간식과 장난감 (다시 찍었어요)", font=font(20, True), fill=INK)
d.text(P(28, 56), "지금 뭉치의 간식처럼 진한 테두리를 두르고, 빛 받는 쪽과 그늘 쪽을 나눴어요. 크기도 지금 것과 비슷해요.", font=font(12), fill=DIM)
d.text(P(28, 78), "위: 크게 본 모습   ·   아래: 실제 크기로 책상 위에 놓았을 때", font=font(12), fill=DIM)
x = 40
for lv, name, kind, pal, rows in NEW:
    d.rounded_rectangle(P(x, 110, x + 156, 320), 12 * S, fill=(214, 228, 238))
    k = min(9, 120 // max(len(rows), len(rows[0])))
    pw, ph = len(rows[0]) * k, len(rows) * k
    pixel(img, x + 78 - pw / 2, 120 + 70 - ph / 2 + 10, rows, pal, k)
    d.text(P(x + 14, 262), name, font=font(13, True), fill=INK)
    d.text(P(x + 14, 286), f"{kind} · Lv.{lv}", font=font(10.5), fill=DIM)
    x += 168
# on the desk, real size (the pet draws items 3 pixels a dot)
d.rounded_rectangle(P(28, 340, W1 - 28, 540), 12 * S, fill=(196, 214, 226))
d.rectangle(P(28, 510, W1 - 28, 540), fill=(60, 66, 78))
d.text(P(44, 352), "지금 간식", font=font(10.5, True), fill=(40, 60, 80))
x = 50
for name, rows in OLD.items():
    pixel(img, x, 486 - 8 * 3, rows, OLD_PAL, 3)
    d.text(P(x - 2, 492), name, font=font(9), fill=(40, 60, 80))
    x += 44
bear(img, 232, 450, 3)
d.text(P(330, 352), "새 것", font=font(10.5, True), fill=(40, 60, 80))
x = 330
for lv, name, kind, pal, rows in NEW:
    pixel(img, x, 486 - len(rows) * 3, rows, pal, 3)
    d.text(P(x - 4, 492), name, font=font(9), fill=(40, 60, 80))
    x += 104
d.rounded_rectangle(P(28, H1 - 50, W1 - 28, H1 - 16), 10 * S, fill=(255, 238, 228))
d.text(P(44, H1 - 42), "레벨이 오르면 간식 주기, 공 던져 주기에 섞여 나와요 · 뭉치마다 좋아하는 게 달라요", font=font(12.5, True), fill=ACCENT)
img.convert("RGB").save(os.path.join(OUT, "새간식장난감-다시.png"))

# ---------- 2. themes: the bubble, the menu, the settings window and the talk box change together
THEMES = [  # name, level, panel, box, text, dim, accent, line
    ("코코아 (지금)", 1, (43, 37, 34), (58, 50, 46), (244, 237, 232), (194, 182, 173), (224, 123, 83), (122, 106, 96)),
    ("크림", 10, (255, 246, 230), (245, 232, 210), (80, 58, 40), (150, 120, 95), (214, 140, 70), (230, 205, 165)),
    ("하늘", 20, (226, 240, 255), (205, 226, 250), (30, 58, 100), (90, 120, 160), (70, 140, 230), (160, 195, 235)),
    ("별밤", 30, (30, 32, 66), (46, 48, 92), (240, 236, 255), (170, 168, 210), (250, 215, 110), (90, 90, 150)),
    ("딸기우유", 40, (255, 232, 238), (250, 212, 224), (120, 40, 70), (180, 100, 130), (235, 95, 140), (240, 175, 195)),
    ("숲속", 50, (232, 242, 226), (212, 230, 202), (40, 70, 40), (100, 130, 95), (90, 160, 80), (170, 200, 150)),
]
CW, CH = 420, 300
W2, H2 = 40 + 3 * (CW + 20), 130 + 2 * (CH + 20) + 60
img = Image.new("RGBA", (W2 * S, H2 * S), PAGE + (255,))
d = ImageDraw.Draw(img)
d.text(P(28, 22), "테마: 말풍선만이 아니라 뭉치의 모든 창이 같이 바뀌어요", font=font(20, True), fill=INK)
d.text(P(28, 56), "말풍선, 우클릭 메뉴, 뭉치 설정 창, 말 걸기 칸, 처음 해 볼 일 카드가 한 벌로 바뀌어요.", font=font(12), fill=DIM)
d.text(P(28, 78), "레벨이 오르면 하나씩 열리고, 뭉치 설정 → 일반 → 테마에서 골라요. 미리 보기를 누르면 뭉치가 그 테마로 한마디 해요.", font=font(12), fill=DIM)
for i, (name, lv, panel, box, text, dim, accent, line) in enumerate(THEMES):
    x0, y0 = 30 + (i % 3) * (CW + 20), 110 + (i // 3) * (CH + 20)
    d.rounded_rectangle(P(x0, y0, x0 + CW, y0 + CH), 12 * S, fill=(196, 214, 226))
    d.rectangle(P(x0, y0 + CH - 26, x0 + CW, y0 + CH), fill=(60, 66, 78))
    d.rounded_rectangle(P(x0, y0 + CH - 26, x0 + CW, y0 + CH), 12 * S, fill=(60, 66, 78))
    d.rectangle(P(x0, y0 + CH - 26, x0 + CW, y0 + CH - 14), fill=(60, 66, 78))
    d.text(P(x0 + 14, y0 + 10), f"Lv.{lv}  {name}", font=font(13, True), fill=(30, 40, 60))
    # settings window
    sx, sy = x0 + 14, y0 + 40
    shadow(img, (sx, sy, sx + 200, sy + 150), 8)
    d.rounded_rectangle(P(sx, sy, sx + 200, sy + 150), 8 * S, fill=panel, outline=line, width=S)
    d.text(P(sx + 10, sy + 6), "뭉치 설정", font=font(10, True), fill=text)
    d.text(P(sx + 10, sy + 24), "Lv.23  ■■■□□", font=font(8.5), fill=dim)
    for t, tab in enumerate(("일반", "알림", "장난")):
        tx = sx + 10 + t * 46
        d.rounded_rectangle(P(tx, sy + 44, tx + 40, sy + 62), 5 * S, fill=accent if t == 0 else box)
        d.text(P(tx + 9, sy + 46), tab, font=font(8.5, True), fill=(255, 255, 255) if t == 0 else text)
    for r, (lab, on) in enumerate((("깜짝 이벤트", True), ("밤엔 집에서", False))):
        ry = sy + 76 + r * 30
        d.text(P(sx + 12, ry), lab, font=font(9), fill=text)
        c = accent if on else box
        d.rounded_rectangle(P(sx + 150, ry + 2, sx + 182, ry + 18), 8 * S, fill=c)
        kx = sx + 168 if on else sx + 152
        d.ellipse(P(kx, ry + 4, kx + 12, ry + 16), fill=(255, 255, 255))
    # right-click menu
    mx, my = x0 + 236, y0 + 40
    shadow(img, (mx, my, mx + 168, my + 116), 6)
    d.rectangle(P(mx, my, mx + 168, my + 116), fill=panel, outline=line, width=S)
    for r, t in enumerate(("Lv.23  ■■■□□", "말 걸기…", "간식 주기", "공 던져 주기", "같이 놀기  ›")):
        ry = my + 6 + r * 21
        if r == 2:
            d.rectangle(P(mx + 3, ry - 1, mx + 165, ry + 18), fill=box)
        d.text(P(mx + 12, ry), t, font=font(9), fill=dim if r == 0 else text)
    # Munchi and its bubble
    bear(img, x0 + 250, y0 + 196, 3)
    bx, by = x0 + 60, y0 + 214
    shadow(img, (bx, by, bx + 176, by + 28), 6)
    d.rounded_rectangle(P(bx, by, bx + 176, by + 28), 6 * S, fill=panel, outline=line, width=S)
    d.text(P(bx + 10, by + 5), "새 테마 어때요? 반짝반짝~", font=font(9.5), fill=text)
    d.polygon(P(bx + 176, by + 10, bx + 186, by + 16, bx + 176, by + 20), fill=panel)
    if lv > 23:
        d.rounded_rectangle(P(x0 + CW - 64, y0 + 8, x0 + CW - 12, y0 + 30), 8 * S, fill=(255, 255, 255))
        d.text(P(x0 + CW - 54, y0 + 10), "잠김", font=font(10, True), fill=DIM)
d.rounded_rectangle(P(28, H2 - 50, W2 - 28, H2 - 16), 10 * S, fill=(255, 238, 228))
d.text(P(44, H2 - 42), "10레벨마다 하나씩 열려요 · 이름과 색은 바꿀 수 있어요 · 고른 테마는 이웃 뭉치와 상관없이 내 화면에만 보여요", font=font(12.5, True), fill=ACCENT)
img.convert("RGB").save(os.path.join(OUT, "테마-시안.png"))
print("saved")
