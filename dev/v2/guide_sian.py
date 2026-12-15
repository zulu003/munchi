"""First-run guide: three ways to show a new person around. python guide_sian.py <output folder>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 2
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
F = "C:/Windows/Fonts/"
def font(size, bold=False): return ImageFont.truetype(F + ("malgunbd.ttf" if bold else "malgun.ttf"), int(size * S))
def emoji(size): return ImageFont.truetype(F + "seguiemj.ttf", int(size * S))
PAGE, INK, DIM = (250, 246, 240), (32, 32, 40), (120, 120, 132)
CARD, CTEXT, CDIM, BOX, ACCENT = (43, 37, 34), (244, 237, 232), (194, 182, 173), (58, 50, 46), (224, 123, 83)
DESK = (196, 214, 226)
BEAR = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA").crop((0, 0, 20, 20))
def P(*v): return [int(x * S) for x in v]
def bear(img, x, y, k=4):
    img.alpha_composite(BEAR.resize((20 * k * S, 20 * k * S), Image.NEAREST), (int(x * S), int(y * S)))
def shadow(img, x, y, w, h, r):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(P(x + 2, y + 5, x + w + 2, y + h + 5), r * S, fill=(0, 0, 0, 70))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * S)))
def card(img, x, y, w, h, r=10):
    shadow(img, x, y, w, h, r)
    ImageDraw.Draw(img).rounded_rectangle(P(x, y, x + w, y + h), r * S, fill=CARD, outline=(122, 106, 96), width=S)
def bubble(img, x, y, text, w=None):
    d = ImageDraw.Draw(img)
    lines = text.split("\n")
    tw = max(d.textlength(l, font=font(10.5)) for l in lines) / S
    w = w or tw + 20
    h = 10 + 19 * len(lines)
    shadow(img, x, y, w, h, 6)
    d.rounded_rectangle(P(x, y, x + w, y + h), 6 * S, fill=CARD)
    for i, l in enumerate(lines):
        d.text(P(x + 10, y + 5 + 19 * i), l, font=font(10.5), fill=CTEXT)
    return w, h
def desk(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(P(x, y, x + w, y + h), 8 * S, fill=DESK)
    d.rectangle(P(x, y + h - 22, x + w, y + h), fill=(60, 66, 78))
    d.rounded_rectangle(P(x, y + h - 22, x + w, y + h), 8 * S, fill=(60, 66, 78))
def board(title, sub, foot, w=620, h=640):
    img = Image.new("RGBA", (w * S, h * S), PAGE + (255,))
    d = ImageDraw.Draw(img)
    d.text(P(28, 22), title, font=font(21, True), fill=INK)
    for i, l in enumerate(sub):
        d.text(P(28, 58 + 21 * i), l, font=font(12.5), fill=DIM)
    d.rounded_rectangle(P(28, h - 56, w - 28, h - 20), 10 * S, fill=(255, 238, 228))
    d.text(P(44, h - 48), foot, font=font(13, True), fill=ACCENT)
    return img, d
boards = []

# A. Munchi says it, step by step
img, d = board("A. 뭉치가 말로 알려 주기", ["창 없이 뭉치가 말풍선으로 한 가지씩 알려 줘요.", "해 보면 다음으로 넘어가요. 아무 때나 '그만'으로 끝내요."],
               "가장 자연스러워요 · 새로 만들 게 적어요")
steps = [("1", "안녕! 나는 뭉치예요.\n나를 한 번 쓰다듬어 줄래요? (클릭)", "쓰다듬으면 다음"),
         ("2", "고마워요! 이번엔 나를\n오른쪽 버튼으로 눌러 봐요", "메뉴를 열면 다음"),
         ("3", "Ctrl+Alt+Space를 누르면\n언제든 나한테 말 걸 수 있어요", "말 걸기 칸을 열면 끝")]
for i, (n, say, done) in enumerate(steps):
    y = 120 + i * 150
    desk(img, 40, y, 540, 130)
    d.ellipse(P(52, y + 10, 76, y + 34), fill=ACCENT)
    d.text(P(59, y + 12), n, font=font(12, True), fill=(255, 255, 255))
    bear(img, 120, y + 28, 4)
    bubble(img, 210, y + 20, say)
    d.text(P(214, y + 82), "→ " + done, font=font(11), fill=(40, 60, 80))
boards.append(img)

# B. three cards
img, d = board("B. 세 장짜리 안내 카드", ["처음 켜면 카드가 하나 떠요. 그림과 한 줄 설명, 다음 버튼.", "설정 창의 '업데이트' 탭에서 다시 볼 수 있어요."],
               "가장 친절해요 · 그림이 세 장 필요해요")
pages = [("🖱️", "우클릭하면 메뉴", "간식, 공, 옷장, 친구는\n전부 여기 있어요"),
         ("💬", "말 걸기", "Ctrl+Alt+Space를 누르고\n'간식', '타이머 25'처럼 말해요"),
         ("⚙️", "뭉치 설정", "크기, 스킨, 알림은\n설정 창에서 바꿔요")]
for i, (e, t, body) in enumerate(pages):
    x, y = 36 + i * 186, 140
    card(img, x, y, 172, 300, 14)
    d.rounded_rectangle(P(x + 12, y + 12, x + 160, y + 130), 10 * S, fill=BOX)
    d.text(P(x + 64, y + 46), e, font=emoji(30), embedded_color=True)
    d.text(P(x + 14, y + 146), t, font=font(13.5, True), fill=CTEXT)
    for j, l in enumerate(body.split("\n")):
        d.text(P(x + 14, y + 176 + 20 * j), l, font=font(10.5), fill=CDIM)
    for k in range(3):
        d.ellipse(P(x + 64 + k * 16, y + 236, x + 72 + k * 16, y + 244), fill=ACCENT if k == i else (90, 80, 74))
    d.rounded_rectangle(P(x + 14, y + 258, x + 158, y + 286), 8 * S, fill=ACCENT if i == 2 else BOX)
    d.text(P(x + (66 if i < 2 else 50), y + 262), "다음" if i < 2 else "시작하기!", font=font(11, True), fill=(255, 255, 255))
bear(img, 270, 462, 3)
d.text(P(36, 530), "첫 장 위에 뭉치가 서 있고, 넘길 때마다 콩콩 뛰어요.", font=font(11.5), fill=DIM)
boards.append(img)

# C. first missions
img, d = board("C. 처음 해 볼 일 (미션)", ["화면 구석에 작은 체크리스트가 떠요. 하나씩 하면 체크되고", "경험치를 받아요. 다 하면 파티를 열고 사라져요."],
               "가장 재미있어요 · 레벨과 바로 이어져요")
desk(img, 40, 120, 540, 400)
bear(img, 150, 400, 4)
bubble(img, 110, 340, "쓰다듬어 줘서 고마워요! +10")
card(img, 330, 150, 230, 250, 12)
d.text(P(346, 164), "처음 해 볼 일  2/5", font=font(13, True), fill=CTEXT)
d.rounded_rectangle(P(346, 192, 544, 200), 4 * S, fill=BOX)
d.rounded_rectangle(P(346, 192, 346 + 198 * 2 // 5, 200), 4 * S, fill=ACCENT)
items = [(True, "뭉치 쓰다듬기"), (True, "간식 주기 (우클릭)"), (False, "말 걸기 (Ctrl+Alt+Space)"), (False, "옷 입혀 보기"),
         (False, "친구 한 명 부르기")]
for i, (done, t) in enumerate(items):
    y = 214 + i * 34
    d.rounded_rectangle(P(346, y, 364, y + 18), 4 * S, fill=ACCENT if done else BOX)
    if done:
        d.line(P(350, y + 9, 354, y + 14, 361, y + 4), fill=(255, 255, 255), width=2 * S)
    d.text(P(374, y - 1), t, font=font(11), fill=CDIM if done else CTEXT)
    d.text(P(520, y), "+10", font=font(9.5, True), fill=ACCENT)
d.text(P(346, 382), "숨기기  ·  다시 안 보기", font=font(9.5), fill=CDIM)
boards.append(img)

os.makedirs(OUT, exist_ok=True)
for b, n in zip(boards, ["A-말로", "B-카드", "C-미션"]):
    b.convert("RGB").save(os.path.join(OUT, f"첫실행-{n}.png"))
W, H = boards[0].size
sheet = Image.new("RGB", (W * 3 + 40 * S, H), (236, 230, 222))
for i, b in enumerate(boards):
    sheet.paste(b.convert("RGB"), (i * (W + 20 * S), 0))
sheet = sheet.resize((sheet.width * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS)
sheet.save(os.path.join(OUT, "첫실행-한눈에.png"))
print("saved")
