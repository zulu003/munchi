"""v2.0.0 뭉치 마을 → 부르면 올라오는 아파트 시안
사용법: python apartment_sian.py [출력 폴더] [한글 굵은 글꼴 경로]
6-아파트-모양.png (세 가지 비교), 7-아파트-부르기.gif (올라오고, 밤이 되고, 내려가는 움짤)"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2_sian as V
from v2_sian import *
from PIL import Image, ImageDraw

OUT = V.OUT
D = (74,42,23)
ORDER = ["곰돌이", "고양이", "토끼", "펭귄", "오리", "닭", "개구리", "돼지", "데빌", "도넛", "버거", "식빵"]
WALLS = [(255,226,214), (214,232,250), (255,240,200), (222,244,214), (240,224,250), (255,232,240)]
random.seed(3)

def small_mode(): V.M = 1; V.CELL = 3

def sleeping(n):
    for pose in ("sleep", "curl", "sleepy"):
        if os.path.exists(os.path.join(V.SK, f"{n}_{pose}.png")): return pet(n, pose)
    return pet(n)

def clip_into(canvas, im, box, x, y):
    """box 안에서만 보이게 붙이기 (x 가운데, y 바닥)"""
    x0, y0, x1, y1 = box
    tmp = Image.new("RGBA", (x1 - x0, y1 - y0), (0,0,0,0))
    tmp.alpha_composite(im, (int(x - x0 - im.width/2), int(y - y0 - im.height)))
    canvas.alpha_composite(tmp, (x0, y0))

def bed(d, x, y, col):
    d.rectangle((x, y - 15, x + 39, y), fill=col, outline=D, width=3)
    d.rectangle((x + 3, y - 21, x + 15, y - 12), fill=WHITE, outline=D, width=3)

def lamp(d, x, y, on):
    d.rectangle((x + 6, y - 24, x + 9, y), fill=D)
    d.polygon([(x, y - 24), (x + 15, y - 24), (x + 12, y - 36), (x + 3, y - 36)], fill=(255,214,90) if on else (230,214,200), outline=D)


# ---------------------------------------------------------------- 친구마다 어울리는 방
THEME_WALL = {"곰돌이": (222,176,120), "고양이": (214,226,250), "토끼": (255,222,232), "펭귄": (220,240,252),
              "오리": (200,232,250), "닭": (255,240,190), "개구리": (214,240,200), "돼지": (255,214,226),
              "데빌": (150,70,80), "도넛": (255,232,240), "버거": (255,250,240), "식빵": (255,236,200)}
THEME_NAME = {"곰돌이": "통나무 방", "고양이": "캣타워 방", "토끼": "당근밭 방", "펭귄": "얼음 방", "오리": "물놀이 방",
              "닭": "둥지 방", "개구리": "연못 방", "돼지": "진흙 방", "데빌": "촛불 방", "도넛": "도넛 가게",
              "버거": "버거 가게", "식빵": "토스터 방"}

def theme_room(d, n, x0, y0, x1, fl):
    """방 벽과 소품 (x0..x1 방 안쪽, fl 바닥 높이)"""
    if n == "곰돌이":
        for y in range(y0 + 9, fl, 9): d.line((x0, y, x1, y), fill=(190,140,90), width=3)
        d.rectangle((x1 - 30, fl - 21, x1 - 9, fl), fill=(244,197,66), outline=D, width=3)
        d.rectangle((x1 - 33, fl - 27, x1 - 6, fl - 21), fill=(201,136,80), outline=D, width=3)
    elif n == "고양이":
        d.rectangle((x1 - 24, fl - 54, x1 - 18, fl), fill=(214,170,120), outline=D, width=2)
        for yy in (fl - 54, fl - 30): d.rectangle((x1 - 36, yy - 6, x1 - 6, yy), fill=(111,138,208), outline=D, width=2)
        d.ellipse((x1 - 48, fl - 12, x1 - 36, fl), fill=(242,160,168), outline=D, width=2)
    elif n == "토끼":
        for k in range(2):
            cx = x1 - 36 + k * 18
            d.polygon([(cx, fl - 21), (cx + 9, fl - 21), (cx + 4, fl)], fill=(240,140,60), outline=D)
            d.rectangle((cx + 2, fl - 27, cx + 7, fl - 21), fill=(124,196,106))
    elif n == "펭귄":
        for (a, b) in [(x1 - 42, fl - 18), (x1 - 24, fl - 18), (x1 - 33, fl - 33)]:
            d.rectangle((a, b, a + 15, b + 15), fill=(240,250,255), outline=(120,160,210), width=3)
        for k in range(6): d.rectangle((x0 + 6 + k * 15, y0 + 3, x0 + 9 + k * 15, y0 + 9), fill=WHITE)
    elif n == "오리":
        d.rounded_rectangle((x1 - 54, fl - 18, x1 - 6, fl), 6, fill=(120,180,240), outline=D, width=3)
        d.ellipse((x1 - 33, fl - 27, x1 - 21, fl - 15), fill=(244,197,66), outline=D, width=2)
    elif n == "닭":
        d.ellipse((x1 - 51, fl - 15, x1 - 9, fl + 3), fill=(230,190,90), outline=D, width=3)
        d.ellipse((x1 - 36, fl - 24, x1 - 24, fl - 9), fill=WHITE, outline=D, width=2)
    elif n == "개구리":
        d.ellipse((x1 - 57, fl - 9, x1 - 6, fl + 3), fill=(90,160,220), outline=D, width=2)
        d.ellipse((x1 - 45, fl - 12, x1 - 24, fl - 3), fill=(124,196,106), outline=D, width=2)
        d.rectangle((x1 - 12, fl - 30, x1 - 9, fl - 9), fill=(78,148,67))
        d.ellipse((x1 - 15, fl - 36, x1 - 6, fl - 27), fill=(242,160,190))
    elif n == "돼지":
        d.ellipse((x1 - 54, fl - 9, x1 - 6, fl + 3), fill=(150,100,60), outline=D, width=2)
        d.ellipse((x1 - 30, fl - 33, x1 - 9, fl - 15), fill=(246,170,190), outline=D, width=2)
    elif n == "데빌":
        for k in range(2):
            cx = x1 - 36 + k * 18
            d.rectangle((cx, fl - 18, cx + 6, fl), fill=(255,246,229), outline=D, width=2)
            d.ellipse((cx, fl - 27, cx + 6, fl - 18), fill=(255,200,80))
    elif n == "도넛":
        d.rectangle((x1 - 54, fl - 36, x1 - 6, fl - 30), fill=(201,136,80), outline=D, width=2)
        for k in range(3):
            d.ellipse((x1 - 51 + k * 15, fl - 48, x1 - 39 + k * 15, fl - 36), fill=[(242,160,190), (122,69,36), (124,196,106)][k], outline=D, width=2)
        for k in range(0, x1 - x0, 12): d.rectangle((x0 + k, y0, x0 + k + 5, y0 + 9), fill=(242,160,190))
    elif n == "버거":
        for k in range(0, x1 - x0, 12):
            for j in range(0, 12, 6):
                if (k // 6 + j // 6) % 2 == 0: d.rectangle((x0 + k, y0 + j, x0 + k + 5, y0 + j + 5), fill=(224,96,90))
        d.rectangle((x1 - 45, fl - 21, x1 - 9, fl - 15), fill=(201,136,80), outline=D, width=2)
        d.rectangle((x1 - 39, fl - 15, x1 - 36, fl), fill=D); d.rectangle((x1 - 18, fl - 15, x1 - 15, fl), fill=D)
    elif n == "식빵":
        d.rounded_rectangle((x1 - 45, fl - 24, x1 - 9, fl), 4, fill=(200,205,215), outline=D, width=3)
        d.rectangle((x1 - 39, fl - 30, x1 - 30, fl - 21), fill=(230,180,110), outline=D, width=2)
        d.rectangle((x1 - 27, fl - 30, x1 - 18, fl - 21), fill=(230,180,110), outline=D, width=2)

# ---------------------------------------------------------------- 가. 단면 아파트 (인형의 집)
def dollhouse(night=False, who=ORDER, sleep=False, themed=True, rows=3, empty_plain=False, away=(), guests=()):
    """away: 집을 비운 방 번호, guests: (방 번호, 친구 이름) 놀러 온 친구"""
    cols = 4
    rw, rh = 120, 96
    W = cols * rw + 24; H = rows * rh + 84
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    # 지붕
    d.polygon([(0, 60), (W/2, 0), (W, 60)], fill=(224,96,90), outline=D)
    d.rectangle((0, 54, W - 1, 66), fill=(184,67,63), outline=D, width=3)
    d.rounded_rectangle((W/2 - 70, 22, W/2 + 70, 50), 8, fill=CREAM, outline=D, width=3)
    text(d, (W/2, 36), "뭉치 아파트", 17, anchor="mm")
    # 외벽
    d.rectangle((0, 66, W - 1, H - 1), fill=(201,136,80), outline=D, width=3)
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            x0 = 12 + c * rw; y0 = 72 + r * rh
            wall = THEME_WALL[who[i]] if themed and i < len(who) and who[i] else ((246,240,230) if empty_plain else WALLS[i % len(WALLS)])
            if night: wall = tuple(int(v * 0.55) for v in wall) if i % 3 else wall
            d.rectangle((x0, y0, x0 + rw - 6, y0 + rh - 6), fill=wall, outline=D, width=3)
            d.rectangle((x0 + 3, y0 + rh - 18, x0 + rw - 9, y0 + rh - 9), fill=(214,170,120))  # 바닥
            fl = y0 + rh - 18
            if themed and i < len(who) and who[i]:
                theme_room(d, who[i], x0 + 3, y0 + 3, x0 + rw - 9, fl)
                if night and i % 3: d.rectangle((x0 + 3, y0 + 3, x0 + rw - 9, fl), outline=None)
            elif not empty_plain:
                if i % 2 == 0: bed(d, x0 + rw - 52, fl, WALLS[(i + 2) % len(WALLS)])
                else: lamp(d, x0 + rw - 26, fl, night)
                d.rectangle((x0 + 10, y0 + 10, x0 + 34, y0 + 30), fill=(40,46,84) if night else (198,224,250), outline=D, width=3)
            for gi, gn in guests:
                if gi == i:
                    g = pet(gn, "happy"); g = g.resize((g.width * 2 // 3, g.height * 2 // 3), Image.NEAREST)
                    clip_into(im, g, (x0 + 3, y0 + 3, x0 + rw - 9, y0 + rh - 9), x0 + 78, fl + 4)
                    clip_into(im, gift(2), (x0 + 3, y0 + 3, x0 + rw - 9, y0 + rh - 9), x0 + 100, fl + 2)
                    d = ImageDraw.Draw(im)
            if i < len(who) and who[i] and i not in away:
                p = sleeping(who[i]) if sleep else pet(who[i])
                p = p.resize((p.width * 2 // 3, p.height * 2 // 3), Image.NEAREST)
                clip_into(im, p, (x0 + 3, y0 + 3, x0 + rw - 9, y0 + rh - 9), x0 + 40, fl + 4)
                d = ImageDraw.Draw(im)
    if night:   # 불 꺼진 방은 어둡게 (세 방에 하나는 불이 켜져 있어요)
        shade = Image.new("RGBA", im.size, (0,0,0,0)); sd = ImageDraw.Draw(shade)
        for r in range(rows):
            for c in range(cols):
                i = r * cols + c
                x0 = 12 + c * rw; y0 = 72 + r * rh
                if i % 3: sd.rectangle((x0 + 3, y0 + 3, x0 + rw - 9, y0 + rh - 9), fill=(20,24,60,120))
        im.alpha_composite(shade)
    return im

# ---------------------------------------------------------------- 나. 창문 아파트 (앞모습, 높게)
def tower(night=False):
    cols, rows = 3, 4
    ww, wh = 78, 66
    W = cols * (ww + 14) + 26; H = rows * (wh + 18) + 90
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rectangle((10, 0, W - 11, 30), fill=(150,160,180), outline=D, width=3)
    d.rectangle((W/2 - 50, 6, W/2 + 50, 26), fill=CREAM, outline=D, width=2)
    text(d, (W/2, 16), "뭉치 아파트", 13, anchor="mm")
    d.rectangle((0, 30, W - 1, H - 1), fill=(236,226,210), outline=D, width=3)
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            x0 = 20 + c * (ww + 14); y0 = 44 + r * (wh + 18)
            glass = (255,224,140) if night and i % 3 else ((60,66,100) if night else (198,224,250))
            d.rectangle((x0, y0, x0 + ww, y0 + wh), fill=glass, outline=D, width=3)
            p = pet(ORDER[i])
            p = p.resize((p.width * 2 // 3, p.height * 2 // 3), Image.NEAREST)
            clip_into(im, p, (x0 + 3, y0 + 3, x0 + ww - 2, y0 + wh - 2), x0 + ww/2, y0 + wh + 4)
            d = ImageDraw.Draw(im)
            d.rectangle((x0 - 4, y0 + wh, x0 + ww + 4, y0 + wh + 6), fill=(168,140,110), outline=D, width=2)  # 창틀
    d.rectangle((W/2 - 22, H - 44, W/2 + 22, H - 1), fill=(122,69,36), outline=D, width=3)
    return im

# ---------------------------------------------------------------- 다. 낮은 빌라 (옆으로 길게, 베란다)
def villa():
    cols, rows = 6, 2
    uw, uh = 96, 86
    W = cols * uw + 20; H = rows * uh + 50
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, 22), fill=(111,138,208), outline=D, width=3)
    d.rectangle((0, 22, W - 1, H - 1), fill=(255,240,214), outline=D, width=3)
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            x0 = 10 + c * uw; y0 = 30 + r * uh
            d.rectangle((x0 + 6, y0, x0 + uw - 6, y0 + uh - 18), fill=(198,224,250), outline=D, width=3)
            p = pet(ORDER[i]); p = p.resize((p.width * 2 // 3, p.height * 2 // 3), Image.NEAREST)
            clip_into(im, p, (x0 + 9, y0 + 3, x0 + uw - 9, y0 + uh - 6), x0 + uw/2, y0 + uh - 14)
            d = ImageDraw.Draw(im)
            # 베란다 난간
            d.rectangle((x0 + 2, y0 + uh - 30, x0 + uw - 2, y0 + uh - 12), outline=D, width=3)
            for k in range(x0 + 12, x0 + uw - 4, 12): d.line((k, y0 + uh - 30, k, y0 + uh - 12), fill=D, width=3)
            if i % 3 == 0: d.rectangle((x0 + uw - 22, y0 + uh - 40, x0 + uw - 10, y0 + uh - 30), fill=(124,196,106), outline=D, width=2)
    return im

def option_sheet():
    small_mode()
    PW, PH = 640, 560; G = 40
    W = G * 4 + PW * 3; H = 1000
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "뭉치 마을 · 부르면 올라오는 아파트", 46, anchor="mm")
    text(d, (W/2, 128), "평소엔 친구들만 있고, 부르거나 밤이 되면 작업 표시줄 위로 아파트가 쑥 올라와요. 친구 12마리가 한 집씩 살아요.", 24, MID, "Medium", anchor="mm")
    opts = [
        ("가", "단면 아파트", True, dollhouse(), ["벽을 떼어 낸 인형의 집처럼 방 안이 다 보여요.", "방마다 그 친구에게 어울리게 꾸며서", "통나무 방, 얼음 방, 도넛 가게가 한 건물에!"]),
        ("나", "창문 아파트", False, tower(), ["높고 좁은 아파트, 창문으로 얼굴만 보여요.", "자리를 적게 차지해요. 대신 방 안은", "안 보이고 친구들도 작게 보여요."]),
        ("다", "낮은 빌라", False, villa(), ["옆으로 길고 낮아서 화면을 덜 가려요.", "친구들이 베란다에 나와 있어요.", "방 안은 안 보여요."]),
    ]
    for i, (num, title, rec, bld, lines) in enumerate(opts):
        x0 = G + i * (PW + G); y0 = 190
        d.ellipse((x0, y0, x0 + 52, y0 + 52), fill=BROWN); text(d, (x0 + 26, y0 + 26), num, 26, CREAM, anchor="mm")
        text(d, (x0 + 68, y0 + 26), title, 30, anchor="lm")
        if rec:
            w = tw("추천", 18) + 24; tx = x0 + 68 + tw(title, 30) + 14
            d.rounded_rectangle((tx, y0 + 8, tx + w, y0 + 44), 18, fill=PINK, outline=BROWN, width=3)
            text(d, (tx + w/2, y0 + 26), "추천", 18, anchor="mm")
        sc = Image.new("RGBA", (PW, PH), (206,226,240,255))
        ground = PH - 40
        s = ImageDraw.Draw(sc)
        for k in range(3):
            s.rounded_rectangle((20, 20 + k * 70, 70, 60 + k * 70), 8, fill=(236,244,250), outline=(180,200,220), width=2)
        paste(sc, bld, PW/2 + (10 if i == 2 else 30), ground)
        taskbar(sc, ground)
        sc2 = frame_panel(sc, 20)
        d.rounded_rectangle((x0 + 7, y0 + 80 + 7, x0 + PW + 7, y0 + 80 + PH + 7), 20, fill=BROWN)
        sh.alpha_composite(sc2, (x0, y0 + 80))
        for k, ln in enumerate(lines):
            text(d, (x0 + 4, y0 + 80 + PH + 30 + k * 38), ln, 22, MID, "Medium")
    sh.convert("RGB").save(f"{OUT}/6-아파트-모양.png")

# ---------------------------------------------------------------- 움짤: 부르기 → 올라옴 → 밤 → 내려감
def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def call_gif():
    small_mode()
    W, H = 760, 520
    ground = H - 40
    day, night_sleep = dollhouse(), dollhouse(night=True, sleep=True)
    bear = pet("곰돌이", "happy"); walk = [pet("곰돌이", None, k) for k in range(1, len(frames("곰돌이")))]
    stars = [(random.randint(10, W - 10), random.randint(10, 150)) for _ in range(30)]
    bx = 110
    N = 130
    out, dur = [], []
    for t in range(N):
        # 하늘: 0-70 낮, 70-84 저녁, 84-112 밤, 112-130 아침
        if t < 70: sky = (206,226,240)
        elif t < 84: sky = lerp((206,226,240), (40,46,84), (t - 70) / 14)
        elif t < 112: sky = (40,46,84)
        else: sky = lerp((40,46,84), (206,226,240), (t - 112) / 18)
        fr = Image.new("RGBA", (W, H), sky + (255,)); d = ImageDraw.Draw(fr)
        if 80 <= t < 114:
            for (x, y) in stars: d.rectangle((x, y, x + 3, y + 3), fill=(255,236,170))
        # 아파트 높이
        if t < 14: rise = 0
        elif t < 34: rise = (t - 14) / 20
        elif t < 112: rise = 1
        elif t < 128: rise = 1 - (t - 112) / 16
        else: rise = 0
        rise = 1 - (1 - rise) ** 2 if 14 <= t < 34 else rise
        bld = night_sleep if 80 <= t < 114 else day
        if rise > 0:
            y = ground + bld.height * (1 - rise)
            paste(fr, bld, W/2 + 90, y)
        taskbar(fr, ground, dark=80 <= t < 114)
        # 곰돌이
        if t < 14:
            paste(fr, bear, bx, ground)
            if t >= 2: bubble(fr, bx - 40, ground - bear.height - 70, "마을 부르기!", 20)
        elif t < 112:
            paste(fr, walk[(t // 2) % len(walk)] if t < 40 else bear, bx, ground - ((t // 3) % 2 * 3 if 34 <= t < 50 else 0))
            if 40 <= t < 66: bubble(fr, bx - 40, ground - bear.height - 70, "다들 집에 있네!", 20)
            if 86 <= t < 110: bubble(fr, bx - 40, ground - bear.height - 70, "모두 잘 자~", 20)
        else:
            paste(fr, bear, bx, ground)
            if t >= 116: bubble(fr, bx - 40, ground - bear.height - 70, "좋은 아침!", 20)
        d = ImageDraw.Draw(fr)
        d.rectangle((0, 0, W - 1, H - 1), outline=BROWN, width=4)
        out.append(fr.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=128)); dur.append(80)
    out[0].save(f"{OUT}/7-아파트-부르기.gif", save_all=True, append_images=out[1:], duration=dur, loop=0)

def closeup_sheet():
    small_mode()
    b = up(dollhouse(), 2)
    W, H = b.width + 160, b.height + 230
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 64), "가. 단면 아파트 · 방마다 어울리게 꾸미기", 40, anchor="mm")
    text(d, (W/2, 118), "친구에게 어울리는 집을 아파트 방 안으로 옮겼어요. 친구가 늘면 층이 하나씩 올라가요.", 22, MID, "Medium", anchor="mm")
    sh.alpha_composite(b, (80, 170))
    rw, rh = 240, 192
    for i, n in enumerate(ORDER):
        r, c = divmod(i, 4)
        x = 80 + 24 + c * rw + (rw - 12) / 2; y = 170 + 144 + r * rh + 24
        lab = THEME_NAME[n]
        w = tw(lab, 17) + 20
        d.rounded_rectangle((x - w/2, y - 15, x + w/2, y + 15), 14, fill=WHITE, outline=BROWN, width=2)
        text(d, (x, y), lab, 17, anchor="mm")
    sh.convert("RGB").save(f"{OUT}/8-방-꾸미기.png")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    option_sheet()
    closeup_sheet()
    call_gif()
    print("ok")
