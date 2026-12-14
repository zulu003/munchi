"""Right-click menu: today's menu and five simpler drafts, side by side.
python menu_sian.py <output folder>   (reads the bear from ~/.claude/pixel-pet/skins)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2  # drawn at 2x
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
F = "C:/Windows/Fonts/"
def font(size, bold=False): return ImageFont.truetype(F + ("malgunbd.ttf" if bold else "malgun.ttf"), int(size * S))
def emoji(size): return ImageFont.truetype(F + "seguiemj.ttf", int(size * S))
INK, DIM, LINE, BG, PANEL = (32, 32, 40), (120, 120, 132), (228, 228, 234), (250, 246, 240), (255, 255, 255)
ACCENT = (224, 123, 83)
BEAR = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA").crop((0, 0, 20, 20))

def bear(img, x, y, k=5):
    b = BEAR.resize((20 * k * S, 20 * k * S), Image.NEAREST)
    img.alpha_composite(b, (int(x * S), int(y * S)))

def shadow_box(img, x, y, w, h, r=10, fill=PANEL):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([(x + 2) * S, (y + 5) * S, (x + w + 2) * S, (y + h + 5) * S], r * S, fill=(0, 0, 0, 55))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7 * S)))
    ImageDraw.Draw(img).rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S, fill=fill, outline=LINE, width=S)

def menu(img, x, y, rows, w=230, row=27):
    """rows: text | '-' | (text, kind) with kind in 'sub', 'check', 'dim', 'bold', 'hot'"""
    h = 8 + sum(9 if r == "-" else row for r in rows) + 8
    shadow_box(img, x, y, w, h, 8)
    d = ImageDraw.Draw(img)
    cy = y + 8
    for r in rows:
        if r == "-":
            d.line([(x + 10) * S, (cy + 4) * S, (x + w - 10) * S, (cy + 4) * S], fill=LINE, width=S)
            cy += 9
            continue
        text, kind = (r, "") if isinstance(r, str) else r
        if kind == "hot":
            d.rounded_rectangle([(x + 5) * S, cy * S, (x + w - 5) * S, (cy + row - 2) * S], 5 * S, fill=(253, 236, 228))
        icon = text[:2] if text[:1] in "🍪⚽👕🎮⏱️🌙🫂⚙️💬🏠✋🎁💃🧸👋❓🔔" else None
        tx = x + 16
        if icon:
            d.text((tx * S, (cy + 3) * S), text.split(" ")[0], font=emoji(13), embedded_color=True)
            text, tx = text.split(" ", 1)[1], tx + 24
        d.text((tx * S, (cy + 4) * S), text, font=font(12.5, kind == "bold"), fill=DIM if kind == "dim" else INK)
        if kind == "sub":
            d.text(((x + w - 20) * S, (cy + 3) * S), "›", font=font(14), fill=DIM)
        if kind == "check":
            d.text(((x + w - 24) * S, (cy + 4) * S), "✓", font=font(12), fill=ACCENT)
        cy += row
    return h

def card(title, sub, foot, w=620, h=730):
    img = Image.new("RGBA", (w * S, h * S), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((28 * S, 22 * S), title, font=font(22, True), fill=INK)
    yy = 60
    for line in sub:
        d.text((28 * S, yy * S), line, font=font(13), fill=DIM)
        yy += 21
    d.rounded_rectangle([28 * S, (h - 58) * S, (w - 28) * S, (h - 20) * S], 10 * S, fill=(255, 238, 228))
    d.text((44 * S, (h - 49) * S), foot, font=font(13.5, True), fill=ACCENT)
    return img, d

boards = []

# 0. today
img, d = card("지금", ["우클릭하면 23줄이 한꺼번에 나와요.", "놀기, 설정, 장난, 종료가 한데 섞여 있어요."], "23줄 · 하위 메뉴 11개")
bear(img, 40, 150)
menu(img, 160, 112, ["말 걸기…", "할 수 있는 말 보기", ("AI 열기", "sub"), "-", "간식 주기", "공 던져주기", ("옷장", "sub"),
                     "뭉치 집 부르기", "선물 상자", "춤춰!", "쓰다듬기", "따라와!", "재우기", "-", ("집중 타이머", "sub"), "파티하자!",
                     ("방해 금지", "sub"), "30분 숨기 (트레이 아이콘으로 불러와요)", ("친구", "sub"), ("이웃 뭉치 (같은 와이파이)", "sub"),
                     ("장난", "sub"), ("스킨", "sub"), ("설정", "sub"), "창 돌려놔", "-", "뭉치 보내기 (종료)"], w=300, row=21)
boards.append(img)

# A. groups
img, d = card("A. 묶음 메뉴", ["비슷한 것끼리 6묶음으로 모아요. 기능은 하나도 안 빠져요.", "한 번 더 들어가야 하지만 찾기 쉬워요."], "23줄 → 8줄 · 가장 무난해요")
bear(img, 40, 150)
menu(img, 160, 130, [("💬 말 걸기…", "bold"), "-", ("🎮 놀아 주기", "sub"), ("👕 옷장 · 스킨", "sub"), ("🫂 친구 · 이웃 뭉치", "sub"),
                     ("⏱️ 집중 · 방해 금지", "sub"), "-", ("⚙️ 설정 · 도움말", "sub"), "👋 뭉치 보내기"], w=210)
menu(img, 366, 192, [("🍪 간식 주기", "hot"), "⚽ 공 던져 주기", "✋ 쓰다듬기", "💃 춤춰!", "따라와!", "파티하자!", "재우기",
                     "-", ("장난", "sub"), "🏠 뭉치 집 부르기", "🎁 선물 상자"], w=200)
boards.append(img)

# B. favourites + more
img, d = card("B. 자주 쓰는 것만 + 더 보기", ["많이 쓰는 6개만 바로 보여요.", "나머지는 전부 '더 보기' 안에 그대로 있어요."], "23줄 → 8줄 · 손이 제일 덜 가요")
bear(img, 40, 150)
menu(img, 160, 130, [("💬 말 걸기…", "bold"), "-", "🍪 간식 주기", "⚽ 공 던져 주기", ("👕 옷장", "sub"), ("⏱️ 집중 타이머", "sub"),
                     ("🌙 방해 금지", "sub"), "-", ("더 보기", "sub"), "👋 뭉치 보내기"], w=210)
menu(img, 366, 330, [("놀기", "sub"), ("친구 · 이웃 뭉치", "sub"), ("장난", "sub"), ("스킨", "sub"), "뭉치 집 · 선물 상자", "30분 숨기",
                     "창 돌려놔", "-", ("설정", "sub"), "할 수 있는 말 보기"], w=200)
boards.append(img)

# C. icon palette
img, d = card("C. 동그란 아이콘 판", ["메뉴 대신 뭉치 옆에 작은 판이 떠요. 큰 아이콘 9개.", "누르면 바로 하고, 길게 누르면 세부 선택이 나와요."], "글자 메뉴 없음 · 가장 귀여워요")
bear(img, 255, 340)
shadow_box(img, 110, 120, 400, 210, 22)
icons = [("🍪", "간식"), ("⚽", "공"), ("✋", "쓰다듬기"), ("👕", "옷장"), ("⏱️", "집중"), ("🫂", "친구"),
         ("💬", "말 걸기"), ("🏠", "뭉치 집"), ("⚙️", "설정")]
for i, (e, t) in enumerate(icons):
    cx, cy = 110 + 64 + (i % 3) * 128, 120 + 22 + (i // 3) * 60
    d.ellipse([(cx - 20) * S, cy * S, (cx + 20) * S, (cy + 40) * S] if False else [(cx - 44) * S, (cy) * S, (cx - 4) * S, (cy + 40) * S], fill=(253, 236, 228))
    d.text(((cx - 36) * S, (cy + 7) * S), e, font=emoji(18), embedded_color=True)
    d.text(((cx + 2) * S, (cy + 10) * S), t, font=font(13), fill=INK)
d.text((130 * S, 470 * S), "판 아래 작은 글씨:  방해 금지 · 30분 숨기 · 보내기", font=font(12.5), fill=DIM)
shadow_box(img, 170, 520, 280, 120, 14)
d.text((190 * S, 534 * S), "집중을 길게 누르면", font=font(12.5, True), fill=INK)
for i, m in enumerate(["15분", "25분", "45분", "직접…"]):
    d.rounded_rectangle([(190 + i * 62) * S, 568 * S, (240 + i * 62) * S, 598 * S], 15 * S, fill=(253, 236, 228) if i != 1 else ACCENT)
    d.text(((200 + i * 62) * S, 573 * S), m, font=font(12.5), fill=(255, 255, 255) if i == 1 else INK)
boards.append(img)

# D. short menu + settings window
img, d = card("D. 짧은 메뉴 + 설정 창", ["메뉴에는 노는 것만 남기고, 켜고 끄는 건 전부", "탭이 있는 '뭉치 설정' 창으로 옮겨요. (v2 계획과 같아요)"], "23줄 → 9줄 + 설정 창 · 정리가 제일 깔끔해요")
bear(img, 30, 150)
menu(img, 140, 120, [("💬 말 걸기…", "bold"), "-", "🍪 간식 주기", "⚽ 공 던져 주기", ("👕 옷장", "sub"), ("🎮 같이 놀기", "sub"),
                     ("⏱️ 집중 타이머", "sub"), ("🫂 친구", "sub"), "-", "⚙️ 뭉치 설정…", "👋 뭉치 보내기"], w=190)
shadow_box(img, 300, 330, 300, 270, 12)
tabs = ["일반", "알림", "친구", "장난", "업데이트"]
for i, t in enumerate(tabs):
    d.rounded_rectangle([(312 + i * 56) * S, 342 * S, (362 + i * 56) * S, 368 * S], 8 * S, fill=ACCENT if i == 0 else (245, 240, 236))
    d.text(((320 + i * 56) * S, 346 * S), t, font=font(11.5), fill=(255, 255, 255) if i == 0 else INK)
for i, (t, on) in enumerate([("크기", "보통"), ("스킨", "곰돌이"), ("내가 쓰는 AI", "Claude"), ("더블클릭하면", "AI 열기"),
                              ("깜짝 이벤트", True), ("밤엔 집에서 자기", True), ("클립보드 기록", False)]):
    yy = 384 + i * 29
    d.text((318 * S, yy * S), t, font=font(12.5), fill=INK)
    if isinstance(on, bool):
        d.rounded_rectangle([548 * S, (yy + 2) * S, 584 * S, (yy + 20) * S], 9 * S, fill=ACCENT if on else (210, 210, 216))
        kx = 566 if on else 550
        d.ellipse([(kx + 1) * S, (yy + 4) * S, (kx + 15) * S, (yy + 18) * S], fill=(255, 255, 255))
    else:
        d.rounded_rectangle([500 * S, yy * S, 584 * S, (yy + 22) * S], 6 * S, outline=LINE, width=S, fill=(255, 255, 255))
        d.text((508 * S, (yy + 2) * S), on, font=font(11.5), fill=INK)
        d.polygon([(570 * S, (yy + 9) * S), (578 * S, (yy + 9) * S), (574 * S, (yy + 14) * S)], fill=DIM)
boards.append(img)

# E. what fits now
img, d = card("E. 지금 상황에 맞춘 메뉴", ["늘 5~6줄. 지금 하는 일에 맞는 것만 보여요.", "나머지는 '전부 보기'에 있어요."], "늘 6줄 안팎 · 가장 똑똑하지만 익숙해지는 데 시간이 걸려요")
labels = [("평소", 105), ("집중하는 중", 300), ("밤 · 잘 시간", 495)]
for t, yy in labels:
    d.text((30 * S, (yy + 6) * S), t, font=font(13, True), fill=ACCENT)
menu(img, 150, 105, [("💬 말 걸기…", "bold"), "🍪 간식 주기", "⚽ 공 던져 주기", ("👕 옷장", "sub"), "-", ("전부 보기", "sub"), "👋 보내기"], w=200, row=23)
menu(img, 150, 300, [("⏱️ 남은 시간 18분", "bold"), "5분 더", "타이머 끄기", "🌙 집중 끝날 때까지 조용히", "-", ("전부 보기", "sub"), "👋 보내기"], w=230, row=23)
menu(img, 150, 495, [("🌙 재우기", "bold"), "🏠 뭉치 집 부르기", "🔔 내일 아침 알림 보기", "-", ("전부 보기", "sub"), "👋 보내기"], w=200, row=23)
bear(img, 430, 140, 4); bear(img, 430, 335, 4); bear(img, 430, 530, 4)
boards.append(img)

os.makedirs(OUT, exist_ok=True)
names = ["0-지금", "A-묶음", "B-자주쓰는것", "C-아이콘판", "D-설정창", "E-상황맞춤"]
for b, n in zip(boards, names):
    b.convert("RGB").save(os.path.join(OUT, f"메뉴시안-{n}.png"))
W, H = boards[0].size
sheet = Image.new("RGB", (W * 3 + 40 * S, H * 2 + 20 * S), (236, 230, 222))
for i, b in enumerate(boards):
    sheet.paste(b.convert("RGB"), ((i % 3) * (W + 20 * S), (i // 3) * (H + 20 * S)))
sheet = sheet.resize((sheet.width * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS)
sheet.save(os.path.join(OUT, "메뉴시안-한눈에.png"))
print("saved", OUT)
