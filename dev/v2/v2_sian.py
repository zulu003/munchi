"""v2.0.0 방향 시안: 네 방향 비교 그림 + 기본 다지기 그림"""
import json, os, colorsys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# 사용법: python v2_sian.py [출력 폴더] [한글 굵은 글꼴 경로]
# 그림 재료는 저장소 안(desktop/skins, desktop/desktop_pet.pyw)에서만 읽어서 어느 컴퓨터에서나 돌아가요.
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SK = os.path.join(REPO, "desktop", "skins")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
_FONTS = [sys.argv[2] if len(sys.argv) > 2 else "", "C:/Windows/Fonts/malgunbd.ttf",
          "C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]
FONT = next(f for f in _FONTS if f and os.path.exists(f))
CREAM, BROWN, PINK, SAND = (255,246,229), (74,42,23), (255,199,190), (227,200,147)
MID = (122,82,54)
WHITE = (255,255,255)
_src = open(os.path.join(REPO, "desktop", "desktop_pet.pyw"), encoding="utf-8").read()
_i = _src.index("HOUSE_COLORS ="); _j = _src.index("\n\n", _src.index("HOUSE_ART ="))
exec(_src[_i:_j])  # 펫 코드에 있는 집 그림을 그대로 씀
random.seed(7)

def hexc(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_name(weight)   # Noto Sans KR 같은 가변 글꼴만
    except Exception: pass
    return f

def text(d, xy, s, size, color=BROWN, weight="Bold", anchor="la"):
    d.text(xy, s, font=font(size, weight), fill=color, anchor=anchor)

def tw(s, size, weight="Bold"):
    l, t, r, b = font(size, weight).getbbox(s); return r - l

def up(im, k): return im.resize((im.width*k, im.height*k), Image.NEAREST)
def trim(im): return im.crop(im.getbbox())

FOOD = {"도넛", "식빵", "버거"}
def zoom(name):
    return json.load(open(os.path.join(SK, name.split("@")[0] + ".json"), encoding="utf-8")).get("zoom", 3)

def frames(file):
    im = Image.open(os.path.join(SK, file + ".png")).convert("RGBA")
    h = im.height
    return [im.crop((i*h, 0, i*h+h, h)) for i in range(max(1, im.width // h))]

def ring(im, px):
    a = im.split()[3].point(lambda v: 255 if v else 0)
    big = Image.new("RGBA", (im.width + 2*px, im.height + 2*px), (0,0,0,0))
    mask = Image.new("L", big.size, 0); mask.paste(a, (px, px))
    mask = mask.filter(ImageFilter.MaxFilter(2*px+1))
    big.paste((255,255,255,255), (0,0), mask)
    big.alpha_composite(im, (px, px))
    return big

M = 2  # 화면 배율: 동물 1픽셀 = 3*M 화면 픽셀
CELL = 3 * M

def pet(name, pose=None, frame=0, flip=False, raw=False):
    base = name.split("@")[0]
    file = name + ("_" + pose if pose else "")
    f = frames(file)[frame]
    if flip: f = f.transpose(Image.FLIP_LEFT_RIGHT)
    if raw: return f
    im = up(trim(f), zoom(base) * M)
    return im if base in FOOD else ring(im, 2*M)

def grid(rows, colors, s=CELL):
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w, h), (0,0,0,0))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in colors: im.putpixel((x, y), colors[c] + (255,) if len(colors[c]) == 3 else colors[c])
    return up(im, s)

HC = {k: hexc(v) for k, v in HOUSE_COLORS.items()}
ROOFS = {  # R, r, S, q
    "red":   ("#E0605A", "#B8433F", "#F58C80", "#7E2A27"),
    "blue":  ("#6F9BE0", "#4C73BD", "#A9C4F2", "#2E4A85"),
    "pink":  ("#F29AB8", "#D2708F", "#FBC6D8", "#93415E"),
    "green": ("#74C25E", "#4E9443", "#A8E08F", "#2F5F28"),
    "yellow":("#F4C542", "#D09A22", "#FBE38A", "#8A6110"),
}
def house(kind="closed", roof="red"):
    c = dict(HC)
    for k, v in zip("RrSq", ROOFS[roof]): c[k] = hexc(v)
    return grid(HOUSE_ART[kind], c)

def paste(canvas, im, x, y, anchor="bottom"):
    """x = 가운데, y = 바닥"""
    if anchor == "bottom": canvas.alpha_composite(im, (int(x - im.width/2), int(y - im.height)))
    else: canvas.alpha_composite(im, (int(x), int(y)))

def bubble(canvas, x, y, s, size=26, tail="left"):
    d = ImageDraw.Draw(canvas)
    w, h = tw(s, size) + 40, size + 30
    d.rounded_rectangle((x, y, x + w, y + h), 16, fill=WHITE, outline=BROWN, width=4)
    tx = x + 26 if tail == "left" else x + w - 46
    d.polygon([(tx, y + h - 2), (tx + 20, y + h - 2), (tx + 4, y + h + 16)], fill=BROWN)
    d.polygon([(tx + 4, y + h - 5), (tx + 15, y + h - 5), (tx + 6, y + h + 7)], fill=WHITE)
    text(d, (x + w/2, y + h/2 + 1), s, size, anchor="mm")
    return w, h

def panel(w, h, bg):
    im = Image.new("RGBA", (w, h), bg + (255,))
    return im

def frame_panel(im, r=26):
    """둥근 갈색 테두리로 감싸기"""
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w-1, h-1), r, fill=255)
    out = Image.new("RGBA", (w, h), (0,0,0,0)); out.paste(im, (0,0), mask)
    ImageDraw.Draw(out).rounded_rectangle((0, 0, w-1, h-1), r, outline=BROWN, width=6)
    return out

def taskbar(canvas, y, dark=False):
    d = ImageDraw.Draw(canvas)
    W = canvas.width
    d.rectangle((0, y, W, canvas.height), fill=(46,52,66) if not dark else (22,24,34))
    for i in range(5):
        d.rounded_rectangle((W/2 - 110 + i*46, y + 10, W/2 - 78 + i*46, y + 30), 6, fill=(96,106,128))

def gift(s=CELL):
    rows = ["..y.y..", "...y...", "rrryrrr", "rrryrrr", "pppyppp", "pppyppp", "pppyppp"]
    return grid(rows, {"y": (244,197,66), "r": (224,96,90), "p": (242,160,168)}, s)

def tree(s=CELL):
    rows = ["...ggg...", ".gggGggg.", "ggGgggggg", "gggggGggg", ".ggGgggg.", "..ggggg..", "....t....", "....t....", "...ttt..."]
    return grid(rows, {"g": (124,196,106), "G": (78,148,67), "t": (122,69,36)}, s)

def mailbox(s=CELL):
    rows = [".rrrrr", "rrrrrr", "rwwwrr", "rrrrrr", "..t...", "..t...", "..t...", ".ttt.."]
    return grid(rows, {"r": (224,96,90), "w": (255,246,222), "t": (122,69,36)}, s)

def sign(label, s=CELL):
    im = Image.new("RGBA", (tw(label, 22) + 36, 110), (0,0,0,0))
    d = ImageDraw.Draw(im)
    w = im.width
    d.rectangle((w/2 - 5, 30, w/2 + 5, 110), fill=(122,69,36))
    d.rounded_rectangle((0, 0, w - 1, 44), 8, fill=(201,136,80), outline=BROWN, width=4)
    text(d, (w/2, 23), label, 22, anchor="mm")
    return im

# ---------------------------------------------------------------- A. 뭉치 마을
def scene_village(W, H):
    im = panel(W, H, (196,226,246))
    d = ImageDraw.Draw(im)
    split = int(W * 0.66)
    # 밤 하늘
    d.rectangle((split, 0, W, H), fill=(40,46,84))
    for _ in range(26):
        x, y = random.randint(split + 10, W - 10), random.randint(10, H - 200)
        d.rectangle((x, y, x + 5, y + 5), fill=(255,236,170))
    d.ellipse((W - 120, 40, W - 50, 110), fill=(255,232,150)); d.ellipse((W - 100, 30, W - 40, 95), fill=(40,46,84))
    # 낮 구름
    for cx, cy in [(120, 70), (470, 50)]:
        for dx, dy, r in [(0, 0, 30), (34, -10, 36), (70, 0, 28)]:
            d.ellipse((cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r), fill=WHITE)
    ground = H - 64
    taskbar(im, ground)
    d.rectangle((split, ground, W, H), fill=(22,24,34))
    # 낮: 집 세 채
    paste(im, house("closed", "red"), 140, ground + 8)
    paste(im, house("open", "blue"), 490, ground + 8)
    paste(im, mailbox(), 625, ground)
    # 곰돌이가 고양이 집에 선물 들고 놀러 감
    b = pet("곰돌이", None, 1)
    paste(im, b, 296, ground)
    paste(im, gift(), 296 + b.width/2 + 4, ground - 30)
    c = pet("고양이", "happy", 0, flip=True)
    paste(im, c, 455, ground)
    bubble(im, 250, ground - 330, "놀러 왔어!", 24)
    # 밤: 자는 집
    paste(im, house("sleep", "pink"), split + (W - split)/2, ground + 8)
    d = ImageDraw.Draw(im)
    text(d, (24, 18), "낮", 30, BROWN); text(d, (split + 22, 18), "밤", 30, (255,236,170))
    return im

# ---------------------------------------------------------------- B. 키우는 재미
def polaroid(img, caption, rot):
    w, h = 156, 196
    p = Image.new("RGBA", (w, h), (0,0,0,0))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, w-1, h-1), fill=WHITE, outline=(214,196,170), width=3)
    d.rectangle((12, 12, w-13, 150), fill=(255,236,214))
    p.alpha_composite(img, (int(w/2 - img.width/2), int(150 - img.height - 8)))
    text(d, (w/2, 172), caption, 18, MID, anchor="mm")
    return p.rotate(rot, resample=Image.BICUBIC, expand=True)

def scene_grow(W, H):
    im = panel(W, H, (255,240,222))
    d = ImageDraw.Draw(im)
    # 앨범
    d.rounded_rectangle((26, 26, 560, H - 26), 20, fill=(240,214,180), outline=BROWN, width=5)
    text(d, (52, 44), "뭉치 앨범", 28)
    def small(file, k=4):
        n = file.split("_")[0]; parts = file.split("_")
        return ring(up(trim(frames(file)[0]), k), k)
    duo = Image.new("RGBA", (124, 80), (0,0,0,0))
    paste(duo, small("곰돌이_party", 3), 34, 80); paste(duo, small("고양이_party", 3), 88, 80)
    pics = [(small("곰돌이_sleep"), "처음 낮잠", -4), (small("곰돌이_eat"), "첫 간식", 3), (duo, "100일 파티", -2),
            (small("곰돌이_star"), "첫 칭찬", 2), (small("곰돌이_happy"), "첫눈 온 날", -3)]
    for i, (img, cap, r) in enumerate(pics):
        p = polaroid(img, cap, r)
        x = [48, 214, 380, 130, 300][i]; y = [96, 104, 92, 300, 296][i]
        im.alpha_composite(p, (x, y))
    # 프로필 카드
    x0 = 590
    d.rounded_rectangle((x0, 26, W - 26, H - 26), 20, fill=WHITE, outline=BROWN, width=5)
    bear = pet("곰돌이", "love")
    paste(im, bear, x0 + 80, 170)
    text(d, (x0 + 160, 60), "곰돌이", 32)
    text(d, (x0 + 160, 108), "함께한 지 100일째", 22, MID, "Medium")
    # 하트
    for i in range(5):
        hx, hy = x0 + 40 + i * 52, 210
        heart = [".rr.rr.", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."]
        col = (224,96,90) if i < 4 else (230,214,200)
        im.alpha_composite(grid(heart, {"r": col}, 6), (hx, hy))
    text(d, (x0 + 40, 270), "성격", 22, MID)
    cx = x0 + 40
    for tag, col in [("잠꾸러기", (198,214,250)), ("먹보", (255,214,170)), ("애교쟁이", (255,199,210))]:
        w = tw(tag, 22) + 30
        d.rounded_rectangle((cx, 304, cx + w, 346), 20, fill=col, outline=BROWN, width=3)
        text(d, (cx + w/2, 325), tag, 22, anchor="mm"); cx += w + 10
    text(d, (x0 + 40, 372), "다음 기념일", 22, MID)
    text(d, (x0 + 40, 404), "200일 · 생일 · 첫눈 온 날", 22, BROWN, "Medium")
    return im

# ---------------------------------------------------------------- C. 계절과 날씨
def scarf(img_raw, name, col=(224,96,90)):
    w = json.load(open(os.path.join(SK, name + ".json"), encoding="utf-8")).get("wear", {})
    nx, ny = w.get("neck", [9, 13]); nw = w.get("neck_w", 7)
    f = img_raw.copy(); d = ImageDraw.Draw(f)
    d.rectangle((nx - nw//2, ny, nx + nw//2, ny + 1), fill=col)
    d.rectangle((nx + nw//2 - 1, ny + 2, nx + nw//2, ny + 4), fill=col)
    d.point((nx - nw//2 + 1, ny), fill=WHITE + (255,)); d.point((nx, ny + 1), fill=WHITE + (255,))
    return ring(up(trim(f), zoom(name) * M), 2*M)

def umbrella(s=CELL):
    rows = ["....yyyyy....", "..yyyyyyyyy..", ".yyYyyyyYyyy.", "yyyYyyyyYyyyy", "y.y.y.y.y.y.y", "......k......",
            "......k......", "......k......", "......k......", "......k......", "....k.k......", ".....k......."]
    return grid(rows, {"y": (244,197,66), "Y": (208,154,34), "k": (74,42,23)}, s)

def scene_season(W, H):
    im = panel(W, H, CREAM)
    seasons = [("봄", (255,226,236), "토끼"), ("여름 · 비", (170,190,214), "오리"),
               ("가을", (255,222,186), "고양이"), ("겨울 · 눈", (214,226,246), "곰돌이")]
    sw = W // 4
    ground = H - 64
    for i, (label, sky, who) in enumerate(seasons):
        x0 = i * sw
        s = panel(sw, H, sky); d = ImageDraw.Draw(s)
        taskbar(s, ground)
        if i == 0:   # 벚꽃잎
            for _ in range(22):
                x, y = random.randint(0, sw), random.randint(60, ground - 20)
                d.ellipse((x, y, x + 12, y + 8), fill=(246,160,190))
            p = pet(who, "happy")
        elif i == 1:  # 비 + 우산
            for _ in range(40):
                x, y = random.randint(0, sw), random.randint(50, ground - 20)
                d.line((x, y, x - 6, y + 22), fill=(90,110,160), width=3)
            p = pet(who, None, 1)
            u = umbrella(); paste(s, u, sw/2 + 6, ground - p.height + 20)
            d = ImageDraw.Draw(s)
            # 물웅덩이
            d.ellipse((sw/2 - 90, ground - 12, sw/2 + 90, ground + 6), fill=(120,150,200))
        elif i == 2:  # 낙엽
            for _ in range(16):
                x, y = random.randint(0, sw), random.randint(60, ground - 20)
                c = random.choice([(224,120,60), (240,180,60), (190,80,50)])
                d.rectangle((x, y, x + 10, y + 10), fill=c); d.rectangle((x + 4, y + 10, x + 6, y + 15), fill=(122,69,36))
            for k in range(7):
                d.rectangle((sw/2 - 110 + k*30, ground - 10, sw/2 - 86 + k*30, ground), fill=random.choice([(224,120,60), (240,180,60)]))
            p = pet(who, "curl")
        else:  # 눈 + 목도리 + 쌓인 눈
            for _ in range(50):
                x, y = random.randint(0, sw), random.randint(40, ground - 20)
                d.rectangle((x, y, x + 6, y + 6), fill=WHITE)
            d.rectangle((0, ground - 14, sw, ground), fill=WHITE)
            d.ellipse((30, ground - 30, 110, ground + 2), fill=WHITE)
            p = scarf(frames(who)[0], who)
        paste(s, p, sw/2, ground - (14 if i == 3 else 0))
        d = ImageDraw.Draw(s)
        text(d, (sw/2, 34), label, 28, anchor="mm")
        if i < 3: d.line((sw - 1, 0, sw - 1, H), fill=BROWN, width=3)
        im.alpha_composite(s, (x0, 0))
    return im

# ---------------------------------------------------------------- D. 나만의 뭉치
def recolor(f, hue, sat=1.0, light=1.0):
    f = f.copy(); px = f.load()
    for y in range(f.height):
        for x in range(f.width):
            r, g, b, a = px[x, y]
            if not a: continue
            h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
            if s < 0.15 or l < 0.18 or l > 0.92: continue   # 눈, 테두리, 흰자는 그대로
            r2, g2, b2 = colorsys.hls_to_rgb(hue, min(1, l * light), min(1, s * sat))
            px[x, y] = (int(r2*255), int(g2*255), int(b2*255), a)
    return f

def cheeks(f, name, col=(246,140,160)):
    w = json.load(open(os.path.join(SK, name + ".json"), encoding="utf-8")).get("wear", {})
    f = f.copy(); d = ImageDraw.Draw(f)
    for ex, ey in w.get("eyes", []):
        d.point((round(ex) - 1 if ex < 10 else round(ex) + 1, round(ey) + 2), fill=col + (255,))
    return f

def scene_maker(W, H):
    im = panel(W, H, (234,238,250))
    d = ImageDraw.Draw(im)
    # 창
    d.rounded_rectangle((26, 26, W - 26, H - 26), 20, fill=WHITE, outline=BROWN, width=5)
    d.rectangle((29, 29, W - 29, 80), fill=(255,226,214)); d.line((29, 80, W - 29, 80), fill=BROWN, width=4)
    text(d, (52, 54), "나만의 뭉치 만들기", 24, anchor="lm")
    # 미리보기
    d.rounded_rectangle((52, 104, 380, H - 52), 18, fill=(255,246,229), outline=(214,196,170), width=3)
    base = frames("곰돌이")[0]
    mine = cheeks(recolor(base, 0.45, 0.9, 1.15), "곰돌이")
    big = ring(up(trim(mine), 3 * M * 2), 3 * M)
    paste(im, big, 216, H - 150)
    text(d, (216, H - 104), "이름: 민트콩", 24, anchor="mm")
    # 옵션
    x = 420
    text(d, (x, 104), "바탕 친구", 22, MID)
    for i, n in enumerate(["곰돌이", "고양이", "토끼", "돼지", "펭귄"]):
        t = up(trim(frames(n)[0]), 2)
        bx = x + i * 92
        d.rounded_rectangle((bx, 138, bx + 80, 210), 12, fill=(255,226,214) if i == 0 else (246,242,236),
                            outline=BROWN if i == 0 else (214,196,170), width=4 if i == 0 else 2)
        im.alpha_composite(t, (int(bx + 40 - t.width/2), int(174 - t.height/2)))
    d = ImageDraw.Draw(im)
    text(d, (x, 222), "몸 색", 22, MID)
    hues = [None, 0.45, 0.92, 0.6, 0.13, 0.78]
    for i, h in enumerate(hues):
        bx = x + i * 66
        col = (160,104,64) if h is None else tuple(int(v*255) for v in colorsys.hls_to_rgb(h, 0.62, 0.55))
        d.ellipse((bx, 254, bx + 50, 304), fill=col, outline=BROWN, width=6 if h == 0.45 else 2)
    text(d, (x, 318), "꾸미기", 22, MID)
    cx = x
    for tag, on in [("볼터치", True), ("점박이", False), ("줄무늬", False), ("리본", False)]:
        w = tw(tag, 20) + 28
        d.rounded_rectangle((cx, 350, cx + w, 390), 20, fill=(255,199,210) if on else (246,242,236),
                            outline=BROWN if on else (214,196,170), width=3)
        text(d, (cx + w/2, 370), tag, 20, anchor="mm"); cx += w + 10
    # 만들어진 친구들
    text(d, (x, 446), "예시", 20, MID, "Medium", anchor="lm")
    for i, (n, h) in enumerate([("고양이", 0.92), ("토끼", 0.6), ("돼지", 0.13), ("펭귄", 0.78)]):
        t = ring(up(trim(recolor(frames(n)[0], h, 1.0, 1.05)), 3), 3)
        im.alpha_composite(t, (int(x + 80 + i * 100), int(H - 40 - t.height)))
    return im

# ---------------------------------------------------------------- 합치기
def header(W, num, title, pitch, tag=None):
    im = Image.new("RGBA", (W, 128), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 6, 60, 66), fill=BROWN); text(d, (30, 36), num, 30, CREAM, anchor="mm")
    text(d, (78, 36), title, 34, anchor="lm")
    if tag:
        tx = 78 + tw(title, 34) + 18
        w = tw(tag, 20) + 28
        d.rounded_rectangle((tx, 18, tx + w, 56), 19, fill=(255,199,190), outline=BROWN, width=3)
        text(d, (tx + w/2, 37), tag, 20, anchor="mm")
    text(d, (2, 98), pitch, 22, MID, "Medium", anchor="lm")
    return im

def main_sheet():
    PW, PH = 1000, 520
    blocks = [
        ("A", "뭉치 마을", "친구마다 집이 생기고, 밤엔 각자 집에서 자요. 서로 놀러 가고 선물을 주고받아요.", "추천", scene_village),
        ("B", "함께 자라는 뭉치", "함께한 날을 세고, 앨범에 순간을 남기고, 지내다 보면 성격이 생겨요.", None, scene_grow),
        ("C", "계절과 날씨", "날짜에 맞춰 벚꽃·장마·낙엽·눈이 오고, 친구들이 계절 옷을 입어요.", None, scene_season),
        ("D", "나만의 뭉치 만들기", "바탕 친구를 고르고 색과 꾸미기를 바꿔 세상에 하나뿐인 뭉치를 만들어요.", None, scene_maker),
    ]
    G, TOP = 50, 190
    W = G * 3 + PW * 2
    H = TOP + 2 * (128 + 16 + PH) + G * 2 + 40
    sheet = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(sheet)
    text(d, (W/2, 74), "뭉치 v2.0.0 · 어느 쪽으로 갈까요?", 50, anchor="mm")
    text(d, (W/2, 136), "네 가지 큰 방향 시안이에요. 하나를 고르거나 섞을 수 있어요.", 26, MID, "Medium", anchor="mm")
    for i, (num, title, pitch, tag, fn) in enumerate(blocks):
        cx = G + (i % 2) * (PW + G)
        cy = TOP + (i // 2) * (128 + 16 + PH + G)
        sheet.alpha_composite(header(PW, num, title, pitch, tag), (cx, cy))
        sc = frame_panel(fn(PW, PH))
        # 그림자
        d.rounded_rectangle((cx + 8, cy + 144 + 8, cx + PW + 8, cy + 144 + PH + 8), 26, fill=BROWN)
        sheet.alpha_composite(sc, (cx, cy + 144))
    sheet.convert("RGB").save(f"{OUT}/1-방향-비교.png")

# ---------------------------------------------------------------- 기본 다지기
NOW_MENU = ["말 걸기…", "할 수 있는 말 보기", "AI 열기  >", "간식 주기", "공 던져주기", "옷장 >", "뭉치 집 부르기",
            "선물 상자", "춤춰!", "쓰다듬기", "따라와!", "재우기", "집중 타이머 >", "파티하자!", "방해 금지 >",
            "30분 숨기 (트레이 아이콘으로…)", "친구 >", "이웃 뭉치 (같은 와이파이) >", "장난 >", "스킨 >", "설정 >",
            "창 돌려놔", "뭉치 보내기 (종료)"]
NEW_MENU = ["말 걸기…", "간식 주기", "쓰다듬기", "같이 놀기 >", "집중 타이머 >", "방해 금지 >", "뭉치 설정 열기…", "뭉치 보내기 (종료)"]

def menu_img(items, w, hl=None):
    ih = 34
    im = Image.new("RGBA", (w, len(items) * ih + 16), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, im.height - 1), fill=(250,250,250), outline=(160,160,160), width=2)
    for i, it in enumerate(items):
        y = 8 + i * ih
        if hl is not None and i == hl: d.rectangle((4, y, w - 5, y + ih - 2), fill=(214,230,250))
        text(d, (22, y + ih/2), it, 18, (40,40,40), "Regular", anchor="lm")
    return im

def settings_window(W, H):
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 20, fill=WHITE, outline=BROWN, width=5)
    d.rectangle((3, 3, W - 4, 60), fill=(255,226,214)); d.line((3, 60, W - 4, 60), fill=BROWN, width=4)
    text(d, (26, 32), "뭉치 설정", 24, anchor="lm")
    tabs = ["친구", "옷장", "놀이", "AI·심부름", "기본"]
    for i, t in enumerate(tabs):
        y = 84 + i * 62
        if i == 0: d.rounded_rectangle((16, y, 196, y + 50), 14, fill=(255,199,190), outline=BROWN, width=3)
        text(d, (40, y + 25), t, 22, anchor="lm")
    d.line((212, 76, 212, H - 20), fill=(230,214,200), width=3)
    x = 236
    text(d, (x, 82), "바탕화면에 있는 친구", 20, MID)
    for i, n in enumerate(["곰돌이", "고양이", "도넛", "펭귄"]):
        bx = x + i * 112
        d.rounded_rectangle((bx, 116, bx + 100, 216), 14, fill=(255,246,229), outline=(214,196,170), width=2)
        t = pet(n); t = t.resize((t.width * 2 // 3, t.height * 2 // 3), Image.NEAREST)
        im.alpha_composite(t, (int(bx + 50 - t.width/2), int(204 - t.height)))
        d = ImageDraw.Draw(im)
    d.rounded_rectangle((x + 4 * 112, 116, x + 4 * 112 + 100, 216), 14, fill=WHITE, outline=(214,196,170), width=2)
    text(d, (x + 4 * 112 + 50, 166), "+", 44, MID, anchor="mm")
    rows = [("크기", "보통"), ("더블클릭하면", "말 걸기"), ("말 걸기 단축키", "Ctrl + Alt + Space")]
    for i, (k, v) in enumerate(rows):
        y = 246 + i * 58
        text(d, (x, y + 20), k, 20, BROWN, "Medium", anchor="lm")
        d.rounded_rectangle((x + 230, y, x + 470, y + 40), 10, fill=(246,242,236), outline=(214,196,170), width=2)
        text(d, (x + 246, y + 20), v, 18, MID, "Medium", anchor="lm")
        d.polygon([(x + 440, y + 16), (x + 456, y + 16), (x + 448, y + 26)], fill=MID)
    return im

def guide_card(W, H):
    im = Image.new("RGBA", (W, H), (210,228,244,255)); d = ImageDraw.Draw(im)
    ground = H - 50
    taskbar(im, ground)
    b = pet("곰돌이", "happy")
    paste(im, b, 110, ground)
    bubble(im, 30, ground - b.height - 80, "안녕! 나는 뭉치야.", 22)
    d = ImageDraw.Draw(im)
    # 안내 카드
    cx, cy, cw, ch = 290, 30, W - 320, 236
    d.rounded_rectangle((cx, cy, cx + cw, cy + ch), 18, fill=WHITE, outline=BROWN, width=4)
    text(d, (cx + 24, cy + 22), "처음 만났네요  (1 / 4)", 22)
    for i, s in enumerate(["• 나를 우클릭하면 할 수 있는 게 나와요", "• 끌어서 원하는 곳에 데려다 놓아요", "• 친구를 더 부르고 싶으면 + 를 눌러요"]):
        text(d, (cx + 24, cy + 66 + i * 36), s, 19, MID, "Medium")
    d.rounded_rectangle((cx + cw - 150, cy + ch - 56, cx + cw - 20, cy + ch - 16), 20, fill=(255,199,190), outline=BROWN, width=3)
    text(d, (cx + cw - 85, cy + ch - 36), "다음  →", 20, anchor="mm")
    for i in range(4):
        d.ellipse((cx + 24 + i * 22, cy + ch - 42, cx + 36 + i * 22, cy + ch - 30), fill=BROWN if i == 0 else (214,196,170))
    return im

def basics_sheet():
    W, H = 2050, 1240
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "어느 방향이든 같이 하면 좋은 것", 46, anchor="mm")
    text(d, (W/2, 128), "긴 우클릭 메뉴를 설정 창으로 정리하고, 처음 쓰는 사람에게 안내를 보여 줘요.", 24, MID, "Medium", anchor="mm")
    # 지금 메뉴
    text(d, (60, 200), "지금: 우클릭 메뉴 약 23줄", 28)
    m1 = menu_img(NOW_MENU, 380)
    sh.alpha_composite(m1, (60, 250))
    # 화살표
    text(d, (500, 560), "→", 80, MID, anchor="mm")
    # 바뀐 메뉴 + 설정 창
    text(d, (580, 200), "바꾸면: 메뉴 8줄 + 설정 창", 28)
    m2 = menu_img(NEW_MENU, 300, hl=6)
    sh.alpha_composite(m2, (580, 250))
    sw = settings_window(840, 440)
    d.rounded_rectangle((920 + 8, 250 + 8, 920 + 840 + 8, 250 + 440 + 8), 20, fill=BROWN)
    sh.alpha_composite(sw, (920, 250))
    d.line((880, 250 + 8 + 6 * 34 + 17, 920, 330), fill=BROWN, width=4)
    # 첫 실행 안내
    text(d, (580, 740), "첫 실행 안내", 28)
    g = frame_panel(guide_card(1180, 340), 20)
    sh.alpha_composite(g, (580, 790))
    text(d, (60, 1180), "README 새 단장은 고른 방향이 정해진 뒤 그 기능을 중심으로 그림을 다시 그려요.", 22, MID, "Medium")
    sh.convert("RGB").save(f"{OUT}/2-기본-다지기.png")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main_sheet()
    basics_sheet()
    print("ok")
