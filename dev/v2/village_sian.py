"""v2.0.0 뭉치 마을 자세한 시안: 마을 자리 3가지, 집 모양 2가지, 하루 움짤
사용법: python village_sian.py [출력 폴더] [한글 굵은 글꼴 경로]
v2_sian.py와 같은 폴더에 두고 써요. 저장소 안 파일만 읽어요."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2_sian as V
from v2_sian import *   # 그림 도구들 (pet, house, grid, text, bubble ...)
from PIL import Image, ImageDraw

OUT = V.OUT
D = (74,42,23)

def small_mode():
    V.M = 1; V.CELL = 3       # 바탕화면 축소판: 동물 1픽셀 = 화면 3픽셀
def big_mode():
    V.M = 2; V.CELL = 6

def cell(): return V.CELL

def desk(W, H, wall=(206,226,240)):
    im = Image.new("RGBA", (W, H), wall + (255,))
    return im

# ---------------------------------------------------------------- 친구별 집 (테마)
def themed(kind):
    c = Image.new("RGBA", (36, 40), (0,0,0,0)); d = ImageDraw.Draw(c)
    if kind == "log":       # 곰돌이 통나무집
        d.polygon([(2, 18), (18, 4), (34, 18)], fill=(122,69,36), outline=D)
        d.rectangle((25, 6, 29, 14), fill=(150,90,50), outline=D)
        d.rectangle((5, 18, 31, 36), fill=(201,136,80), outline=D)
        for y in range(21, 36, 3): d.line((6, y, 30, y), fill=(168,104,58))
        d.rectangle((15, 25, 21, 36), fill=(122,69,36), outline=D); d.point((20, 31), fill=(244,197,66))
        d.ellipse((7, 22, 12, 27), fill=(159,184,240), outline=D); d.ellipse((24, 22, 29, 27), fill=(159,184,240), outline=D)
    elif kind == "igloo":   # 펭귄 이글루
        d.pieslice((3, 10, 33, 50), 180, 360, fill=(236,244,255), outline=D)
        d.rectangle((3, 30, 33, 36), fill=(236,244,255)); d.line((3, 30, 3, 36), fill=D); d.line((33, 30, 33, 36), fill=D)
        for y, off in [(17, 0), (23, 3), (29, 0)]:
            d.line((6, y, 30, y), fill=(180,200,230))
            for x in range(8 + off, 30, 6): d.line((x, y, x, y + 5), fill=(180,200,230))
        d.pieslice((12, 22, 24, 46), 180, 360, fill=(46,52,80), outline=D)
        d.rectangle((12, 34, 24, 36), fill=(46,52,80))
        d.rectangle((1, 36, 35, 38), fill=WHITE, outline=(180,200,230))
    elif kind == "mushroom":  # 개구리 버섯집
        d.rectangle((9, 18, 27, 36), fill=(255,240,214), outline=D)
        d.pieslice((1, 2, 35, 34), 180, 360, fill=(224,96,90), outline=D)
        d.line((1, 18, 35, 18), fill=D)
        for (x, y, r) in [(9, 9, 3), (19, 6, 2), (27, 11, 3), (15, 13, 2)]:
            d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE)
        d.rectangle((15, 25, 21, 36), fill=(124,196,106), outline=D); d.point((20, 31), fill=(244,197,66))
        d.ellipse((11, 21, 14, 24), fill=(159,184,240), outline=D)
        d.rectangle((2, 36, 34, 38), fill=(124,196,106), outline=(78,148,67))
    elif kind == "bakery":  # 도넛 빵집
        d.rectangle((4, 10, 32, 36), fill=(255,236,214), outline=D)
        d.rectangle((2, 6, 34, 11), fill=(201,136,80), outline=D)
        for i, x in enumerate(range(3, 34, 4)):
            d.rectangle((x, 12, x + 3, 16), fill=(242,160,190) if i % 2 == 0 else WHITE)
        d.line((3, 17, 33, 17), fill=D)
        d.ellipse((14, 1, 22, 9), fill=(242,160,190), outline=D); d.ellipse((17, 4, 19, 6), fill=(201,136,80))
        d.rectangle((6, 21, 17, 31), fill=(198,224,250), outline=D)
        d.ellipse((8, 26, 11, 29), fill=(242,160,190)); d.ellipse((12, 26, 15, 29), fill=(201,136,80))
        d.rectangle((21, 21, 29, 36), fill=(224,96,90), outline=D); d.point((27, 29), fill=(244,197,66))
        d.rectangle((2, 36, 34, 38), fill=(214,196,170), outline=(168,140,110))
    return up(ring(c, 1), cell())

# ---------------------------------------------------------------- 1. 마을 자리 3가지
def layout_sheet():
    small_mode()
    PW, PH = 640, 400
    G = 40
    W = G * 4 + PW * 3; H = 870
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "뭉치 마을 · 마을은 어디에 둘까요?", 46, anchor="mm")
    text(d, (W/2, 128), "바탕화면을 줄인 그림이에요. 셋 중 하나를 고르거나 설정에서 바꿀 수 있게 해도 돼요.", 24, MID, "Medium", anchor="mm")
    opts = [
        ("1", "늘 펼쳐진 마을", ["작업 표시줄 위에 집이 늘 서 있어요.", "가장 마을다워요. 대신 화면 아래가", "조금 가려져요."]),
        ("2", "부를 때만 나오는 마을", ["평소엔 지금처럼 친구들만 있어요.", "우클릭 → 마을 부르기, 또는 밤이 되면", "쑥 올라오고 아침엔 접혀요."]),
        ("3", "구석의 작은 마을", ["화면 오른쪽 아래에 집이 모여 있어요.", "친구들은 거기서 나와 바탕화면을", "돌아다니다 밤에 돌아가요."]),
    ]
    for i, (num, title, lines) in enumerate(opts):
        x0 = G + i * (PW + G); y0 = 190
        d.ellipse((x0, y0, x0 + 52, y0 + 52), fill=BROWN); text(d, (x0 + 26, y0 + 26), num, 28, CREAM, anchor="mm")
        text(d, (x0 + 68, y0 + 26), title, 30, anchor="lm")
        if i == 1:
            w = tw("추천", 18) + 24
            tx = x0 + 68 + tw(title, 30) + 14
            d.rounded_rectangle((tx, y0 + 8, tx + w, y0 + 44), 18, fill=PINK, outline=BROWN, width=3)
            text(d, (tx + w/2, y0 + 26), "추천", 18, anchor="mm")
        sc = desk(PW, PH)
        ground = PH - 40
        taskbar(sc, ground)
        s = ImageDraw.Draw(sc)
        # 바탕화면 아이콘 자리(빈 네모)
        for k in range(3):
            s.rounded_rectangle((20, 20 + k * 70, 70, 70 + k * 70 - 10), 8, fill=(236,244,250), outline=(180,200,220), width=2)
        roofs = ["red", "blue", "pink", "green", "yellow"]
        names = ["곰돌이", "고양이", "토끼", "개구리", "오리"]
        if i == 0:
            for k in range(4):
                paste(sc, house("closed", roofs[k]), 140 + k * 128, ground + 4)
            paste(sc, pet("곰돌이", None, 1), 204, ground - 2)
            paste(sc, pet("토끼", None, 0, flip=True), 590, ground - 2)
        elif i == 1:
            # 반쯤 올라오는 마을 + 화살표
            for k in range(4):
                h = house("closed", roofs[k])
                hh = h.crop((0, 0, h.width, int(h.height * 0.62)))
                sc.alpha_composite(hh, (int(150 + k * 125 - h.width/2), ground - hh.height + 0))
            taskbar(sc, ground)
            s = ImageDraw.Draw(sc)
            for k in range(4):
                ax = 150 + k * 125
                s.polygon([(ax - 10, ground - 112), (ax + 10, ground - 112), (ax, ground - 128)], fill=BROWN)
            paste(sc, pet("곰돌이", "happy"), 580, ground - 2)
            bubble(sc, 440, 170, "마을 부르기!", 20, tail="right")
        else:
            for k, (dx, dy) in enumerate([(580, 0), (500, 0), (420, 0)]):
                h = house("closed", roofs[k])
                h = h.resize((h.width * 2 // 3, h.height * 2 // 3), Image.NEAREST)
                paste(sc, h, dx, ground + 3 + dy)
            paste(sc, pet("곰돌이", None, 1), 200, 260)
            paste(sc, pet("고양이", None, 1, flip=True), 320, 170)
            paste(sc, pet("토끼", None, 0), 360, ground - 2)
            s = ImageDraw.Draw(sc)
            for (a, b) in [((245, 245), (400, 290)), ((340, 160), (430, 250))]:
                for t in range(0, 10, 2):
                    x = a[0] + (b[0] - a[0]) * t / 10; y = a[1] + (b[1] - a[1]) * t / 10
                    s.rectangle((x, y, x + 6, y + 6), fill=(180,150,120))
        pnl = frame_panel(sc, 20)
        d.rounded_rectangle((x0 + 7, y0 + 80 + 7, x0 + PW + 7, y0 + 80 + PH + 7), 20, fill=BROWN)
        sh.alpha_composite(pnl, (x0, y0 + 80))
        for k, ln in enumerate(lines):
            text(d, (x0 + 4, y0 + 80 + PH + 30 + k * 38), ln, 23, MID, "Medium")
    big_mode()
    sh.convert("RGB").save(f"{OUT}/3-마을-자리.png")

# ---------------------------------------------------------------- 2. 집 모양 2가지
def house_sheet():
    big_mode()
    W, H = 2000, 1060
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "뭉치 마을 · 집은 어떤 모양으로 할까요?", 46, anchor="mm")
    text(d, (W/2, 128), "같은 친구 넷의 집을 두 가지 방식으로 그려 봤어요.", 24, MID, "Medium", anchor="mm")
    rows = [
        ("가", "같은 집, 지붕 색만 달리", "그림이 적어서 빨리 만들 수 있고 친구가 늘어도 바로 집이 생겨요.",
         [house("closed", "red"), house("closed", "blue"), house("closed", "green"), house("closed", "pink")]),
        ("나", "친구마다 어울리는 집", "곰돌이 통나무집, 펭귄 이글루, 개구리 버섯집, 도넛 빵집처럼 친구 성격이 보여요. 그림이 더 많이 들어요.",
         [themed("log"), themed("igloo"), themed("mushroom"), themed("bakery")]),
    ]
    who = ["곰돌이", "펭귄", "개구리", "도넛"]
    for r, (num, title, desc, houses) in enumerate(rows):
        y0 = 180 + r * 440
        d.ellipse((60, y0, 112, y0 + 52), fill=BROWN); text(d, (86, y0 + 26), num, 28, CREAM, anchor="mm")
        text(d, (130, y0 + 26), title, 32, anchor="lm")
        if r == 1:
            w = tw("추천", 18) + 24; tx = 130 + tw(title, 32) + 14
            d.rounded_rectangle((tx, y0 + 8, tx + w, y0 + 44), 18, fill=PINK, outline=BROWN, width=3)
            text(d, (tx + w/2, y0 + 26), "추천", 18, anchor="mm")
        text(d, (62, y0 + 76), desc, 22, MID, "Medium", anchor="lm")
        sc = Image.new("RGBA", (W - 120, 300), (206,226,240,255))
        ground = 300 - 40
        taskbar(sc, ground)
        for k, h in enumerate(houses):
            hx = 150 + k * 450
            paste(sc, h, hx, ground + 8)
            paste(sc, pet(who[k]), hx + 165, ground)
        pnl = frame_panel(sc, 20)
        d.rounded_rectangle((60 + 7, y0 + 110 + 7, W - 60 + 7, y0 + 410 + 7), 20, fill=BROWN)
        sh.alpha_composite(pnl, (60, y0 + 110))
    sh.convert("RGB").save(f"{OUT}/4-집-모양.png")

# ---------------------------------------------------------------- 3. 하루 움짤
def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def day_gif():
    small_mode()
    W, H = 900, 300
    ground = H - 40
    N = 140
    homes = {"곰돌이": (130, "red"), "고양이": (450, "blue"), "토끼": (770, "pink")}
    sky_keys = [(0, (196,226,246)), (50, (196,226,246)), (66, (250,190,150)), (80, (40,46,84)),
                (112, (40,46,84)), (126, (250,214,190)), (139, (196,226,246))]
    def sky(t):
        for (t0, c0), (t1, c1) in zip(sky_keys, sky_keys[1:]):
            if t0 <= t <= t1: return lerp(c0, c1, (t - t0) / max(1, t1 - t0))
        return sky_keys[-1][1]
    walk = {n: [pet(n, None, k) for k in range(1, len(frames(n)))] for n in homes}
    walkL = {n: [pet(n, None, k, flip=True) for k in range(1, len(frames(n)))] for n in homes}
    happy = {n: pet(n, "happy") for n in homes}
    stars = [(random.randint(10, W - 10), random.randint(10, 170)) for _ in range(30)]
    hs = {n: {k: house(k, roof) for k in ("closed", "open", "sleep")} for n, (x, roof) in homes.items()}
    g = gift()
    out = []
    for t in range(N):
        c = sky(t)
        fr = Image.new("RGBA", (W, H), c + (255,)); d = ImageDraw.Draw(fr)
        night = 74 <= t <= 118
        if night or 70 <= t < 74 or 118 < t <= 122:
            for (x, y) in stars: d.rectangle((x, y, x + 3, y + 3), fill=(255,236,170))
            d.ellipse((600, 26, 650, 76), fill=(255,232,150)); d.ellipse((614, 18, 658, 66), fill=c)
        else:
            d.ellipse((60, 40, 110, 90), fill=(255,214,90))
        taskbar(fr, ground, dark=night)
        # 집
        for n, (x, roof) in homes.items():
            k = "sleep" if night else ("open" if 122 <= t <= 132 else "closed")
            paste(fr, hs[n][k], x, ground + 6)
        # 친구들
        bx_home, cx_home, rx_home = homes["곰돌이"][0], homes["고양이"][0], homes["토끼"][0]
        if t < 30:      # 곰돌이가 선물 들고 고양이 집으로, 토끼는 제자리에서 통통
            x = bx_home + 70 + (cx_home - 120 - bx_home - 70) * t / 30
            s = walk["곰돌이"][(t // 2) % len(walk["곰돌이"])]
            paste(fr, s, x, ground); paste(fr, g, x + 34, ground - 26)
            paste(fr, walkL["고양이"][0], cx_home + 80, ground)
            paste(fr, walk["토끼"][(t // 3) % len(walk["토끼"])], rx_home - 90, ground - (t // 3) % 2 * 3)
        elif t < 50:    # 만나서 기뻐함
            paste(fr, happy["곰돌이"], cx_home - 120, ground - (t // 3) % 2 * 4)
            paste(fr, g, cx_home - 50, ground - 20)
            paste(fr, happy["고양이"].transpose(Image.FLIP_LEFT_RIGHT), cx_home - 40 + 40, ground - ((t // 3) + 1) % 2 * 4)
            paste(fr, walk["토끼"][(t // 3) % len(walk["토끼"])], rx_home - 90, ground)
            if t < 46: bubble(fr, cx_home - 210, 70, "선물이야!", 20)
        elif t < 74:    # 저녁: 각자 집으로
            u = (t - 50) / 24
            paste(fr, walkL["곰돌이"][(t // 2) % len(walkL["곰돌이"])], cx_home - 120 + (bx_home - cx_home + 120) * u, ground)
            paste(fr, walk["고양이"][(t // 2) % len(walk["고양이"])], cx_home + (cx_home - cx_home) * u, ground) if u < 0.9 else None
            paste(fr, walk["토끼"][(t // 2) % len(walk["토끼"])], rx_home - 90 + 90 * u, ground)
            if 52 <= t < 66: bubble(fr, bx_home + 140, 70, "잘 자!", 20)
        elif t > 122:   # 아침: 문 열고 나옴
            u = (t - 122) / 17
            for n, (x, roof) in homes.items():
                paste(fr, walk[n][(t // 2) % len(walk[n])], x + 20 + 70 * u, ground)
        d = ImageDraw.Draw(fr)
        label = "낮" if t < 50 else ("저녁" if t < 74 else ("밤" if t <= 118 else "아침"))
        text(d, (20, 16), label, 26, (255,236,170) if night else BROWN)
        d.rectangle((0, 0, W - 1, H - 1), outline=BROWN, width=4)
        out.append(fr.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=128))
    dur = [90] * N
    for i in range(80, 112): dur[i] = 60
    out[0].save(f"{OUT}/5-마을의-하루.gif", save_all=True, append_images=out[1:], duration=dur, loop=0)
    big_mode()

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    layout_sheet()
    house_sheet()
    day_gif()
    print("ok")
