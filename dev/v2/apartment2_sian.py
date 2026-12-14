"""v2.0.0 단면 아파트 다음 시안: 놀러 가는 길 2가지(엘리베이터, 바깥 계단), 밤 모습과 새 층
사용법: python apartment2_sian.py [출력 폴더] [한글 굵은 글꼴 경로]
9-놀러-가는-길.png, 10-밤과-새-층.png"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2_sian as V
from v2_sian import *
from apartment_sian import dollhouse, small_mode, clip_into, ORDER, D
from PIL import Image, ImageDraw

OUT = V.OUT
RW, RH = 120, 96

def roof(im, W):
    d = ImageDraw.Draw(im)
    d.polygon([(0, 60), (W/2, 0), (W, 60)], fill=(224,96,90), outline=D)
    d.rectangle((0, 54, W - 1, 66), fill=(184,67,63), outline=D, width=3)
    d.rounded_rectangle((W/2 - 70, 22, W/2 + 70, 50), 8, fill=CREAM, outline=D, width=3)
    text(d, (W/2, 36), "뭉치 아파트", 17, anchor="mm")

def small(n, pose=None):
    p = pet(n, pose); return p.resize((p.width * 2 // 3, p.height * 2 // 3), Image.NEAREST)

def with_elevator(base, car_floor, rider, rows=3):
    SW = 66
    split = 12 + 2 * RW - 3
    W, H = base.width + SW, base.height
    im = Image.new("RGBA", (W, H), (0,0,0,0))
    im.alpha_composite(base.crop((0, 66, split, H)), (0, 66))
    im.alpha_composite(base.crop((split, 66, base.width, H)), (split + SW, 66))
    d = ImageDraw.Draw(im)
    d.rectangle((split, 66, split + SW - 1, H - 1), fill=(120,128,150), outline=D, width=3)
    for r in range(rows):
        y0 = 72 + r * RH
        d.rectangle((split + 6, y0 + 4, split + SW - 7, y0 + 12), fill=(90,96,116))   # 층 표시
        d.ellipse((split + SW/2 - 4, y0 + 5, split + SW/2 + 4, y0 + 11), fill=(255,214,90) if r == car_floor else (60,64,80))
    y0 = 72 + car_floor * RH
    box = (split + 6, y0 + 16, split + SW - 7, y0 + RH - 9)
    d.rectangle(box, fill=(240,220,170), outline=D, width=3)
    if rider:
        clip_into(im, small(rider, "happy"), box, (box[0] + box[2]) / 2, box[3] - 2)
        d = ImageDraw.Draw(im)
    d.rectangle((split + 3, 66, split + SW - 4, 70), fill=D)
    roof(im, W)
    return im, split + SW / 2, y0

def with_stairs(base, walker, rows=3):
    SW = 84
    W, H = base.width + SW, base.height
    im = Image.new("RGBA", (W, H), (0,0,0,0))
    im.alpha_composite(base, (0, 0))
    d = ImageDraw.Draw(im)
    x0 = base.width - 2
    # 기둥
    d.rectangle((x0 + SW - 10, 72, x0 + SW - 4, H - 1), fill=(150,90,50), outline=D, width=2)
    for r in range(rows):
        fl = 72 + (r + 1) * RH - 9
        d.rectangle((x0, fl - 6, x0 + SW - 4, fl), fill=(201,136,80), outline=D, width=2)      # 층 발판
        d.rectangle((x0 - 6, fl - 40, x0 + 2, fl - 6), fill=(122,69,36), outline=D, width=2)   # 문
        if r < rows - 1:   # 아래층으로 내려가는 계단
            nfl = fl + RH
            steps = 8
            for k in range(steps):
                if r % 2 == 0: sx = x0 + 6 + k * 8
                else: sx = x0 + SW - 18 - k * 8
                sy = fl + (nfl - fl - 6) * (k + 1) / steps
                d.rectangle((sx, sy - 4, sx + 10, sy), fill=(214,170,120), outline=D, width=1)
    # 계단 위 친구 (2층 → 3층 사이)
    fl1 = 72 + 1 * RH - 9
    p = small(walker)
    paste(im, p, x0 + 46, fl1 + RH / 2 + 6)
    return im

def desktop_panel(bld, PW=780, PH=560, night=False):
    sc = Image.new("RGBA", (PW, PH), ((40,46,84) if night else (206,226,240)) + (255,))
    ground = PH - 40
    paste(sc, bld, PW / 2, ground)
    taskbar(sc, ground, dark=night)
    return frame_panel(sc, 20)

def heading(d, x, y, num, title, rec=False):
    d.ellipse((x, y, x + 52, y + 52), fill=BROWN); text(d, (x + 26, y + 26), num, 26, CREAM, anchor="mm")
    text(d, (x + 68, y + 26), title, 30, anchor="lm")
    if rec:
        w = tw("추천", 18) + 24; tx = x + 68 + tw(title, 30) + 14
        d.rounded_rectangle((tx, y + 8, tx + w, y + 44), 18, fill=PINK, outline=BROWN, width=3)
        text(d, (tx + w/2, y + 26), "추천", 18, anchor="mm")

def visit_sheet():
    small_mode()
    PW, PH, G = 780, 560, 50
    W = G * 3 + PW * 2; H = 1000
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "뭉치 아파트 · 서로 놀러 가는 길", 46, anchor="mm")
    text(d, (W/2, 128), "곰돌이가 선물을 들고 고양이 방에 놀러 갔어요. 다른 층 친구는 어떻게 오갈까요?", 24, MID, "Medium", anchor="mm")
    # 가. 엘리베이터: 토끼가 타고 내려오는 중
    base = dollhouse(away=(0, 2), guests=((1, "곰돌이"),))
    elev, ex, ey = with_elevator(base, 1, "토끼")
    p1 = desktop_panel(elev)
    # 나. 바깥 계단: 펭귄이 계단을 내려오는 중
    base2 = dollhouse(away=(0, 3), guests=((1, "곰돌이"),))
    st = with_stairs(base2, "펭귄")
    p2 = desktop_panel(st)
    opts = [("가", "가운데 엘리베이터", True, p1, ["띵! 하고 문이 열리면 친구가 내려요.", "건물 가운데에 있어서 어느 방이든 가까워요."]),
            ("나", "옆 바깥 계단", False, p2, ["친구들이 계단을 통통 오르내려요.", "건물이 조금 더 넓어지고 걷는 모습이 보여요."])]
    for i, (num, title, rec, pnl, lines) in enumerate(opts):
        x0 = G + i * (PW + G); y0 = 190
        heading(d, x0, y0, num, title, rec)
        d.rounded_rectangle((x0 + 7, y0 + 80 + 7, x0 + PW + 7, y0 + 80 + PH + 7), 20, fill=BROWN)
        sh.alpha_composite(pnl, (x0, y0 + 80))
        d = ImageDraw.Draw(sh)
        if i == 0:
            # 엘리베이터 말풍선 (판 안 좌표 → 시트 좌표)
            bx = x0 + (PW - elev.width) / 2 + ex - 20
            by = y0 + 80 + PH - 40 - elev.height + ey - 50
            bubble(sh, int(bx), int(by), "띵!", 20)
        for k, ln in enumerate(lines):
            text(d, (x0 + 4, y0 + 80 + PH + 30 + k * 38), ln, 22, MID, "Medium")
    sh.convert("RGB").save(f"{OUT}/9-놀러-가는-길.png")

def night_sheet():
    small_mode()
    PW, PH, G = 780, 640, 50
    W = G * 3 + PW * 2; H = 1080
    sh = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(sh)
    text(d, (W/2, 70), "뭉치 아파트 · 밤 모습과 새 친구", 46, anchor="mm")
    text(d, (W/2, 128), "밤에는 각자 방에서 자고, 새 친구가 오면 층이 하나 올라가요.", 24, MID, "Medium", anchor="mm")
    night = dollhouse(night=True, sleep=True)
    p1 = desktop_panel(night, PW, PH, night=True)
    who = ORDER + [None] * 4
    four = dollhouse(who=who, rows=4, empty_plain=True)
    # 새 층이 위에 오도록: 맨 아래 빈 층을 잘라 위로 올리기
    top, body = four.crop((0, 0, four.width, 66)), four.crop((0, 66, four.width, four.height))
    floors = [body.crop((0, 6 + r * RH, body.width, 6 + (r + 1) * RH)) for r in range(4)]
    new = Image.new("RGBA", four.size, (0,0,0,0))
    new.alpha_composite(top, (0, 0))
    new.alpha_composite(body.crop((0, 0, body.width, 6)), (0, 66))
    for k, r in enumerate([3, 0, 1, 2]):
        new.alpha_composite(floors[r], (0, 72 + k * RH))
    new.alpha_composite(body.crop((0, 6 + 4 * RH, body.width, body.height)), (0, 72 + 4 * RH))
    nd = ImageDraw.Draw(new)
    for c in range(4):
        x0 = 12 + c * RW
        text(nd, (x0 + (RW - 6) / 2, 72 + RH / 2 - 4), "빈 방", 16, (170,150,130), anchor="mm")
    p2 = desktop_panel(new, PW, PH)
    opts = [("1", "밤: 다 같이 쿨쿨", p1, ["밤이 되면 아파트가 저절로 올라와요.", "불 켜진 방, 꺼진 방, 자는 친구들이 보여요."]),
            ("2", "새 친구가 오면 한 층 더", p2, ["친구가 12마리를 넘으면 위로 한 층 생겨요.", "빈 방은 새 친구가 오면 그 친구 방으로 꾸며져요."])]
    for i, (num, title, pnl, lines) in enumerate(opts):
        x0 = G + i * (PW + G); y0 = 190
        heading(d, x0, y0, num, title)
        d.rounded_rectangle((x0 + 7, y0 + 80 + 7, x0 + PW + 7, y0 + 80 + PH + 7), 20, fill=BROWN)
        sh.alpha_composite(pnl, (x0, y0 + 80))
        d = ImageDraw.Draw(sh)
        for k, ln in enumerate(lines):
            text(d, (x0 + 4, y0 + 80 + PH + 30 + k * 38), ln, 22, MID, "Medium")
    # 밤 말풍선
    bubble(sh, G + 40, 190 + 80 + 40, "모두 잘 자~", 22)
    sh.convert("RGB").save(f"{OUT}/10-밤과-새-층.png")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    visit_sheet()
    night_sheet()
    print("ok")
