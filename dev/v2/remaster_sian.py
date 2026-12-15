"""The old snacks and ball, drawn again in the style of the new ones. python remaster_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
S = 2
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(size, bold=False): return ImageFont.truetype(F + ("malgunbd.ttf" if bold else "malgun.ttf"), int(size * S))
PAGE, INK, DIM, ACCENT = (250, 246, 240), (32, 32, 40), (120, 120, 132), (224, 123, 83)
BEAR = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA").crop((0, 0, 20, 20))
def P(*v): return [int(x * S) for x in v]
def pixel(img, x, y, rows, pal, k):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal:
                d.rectangle(P(x + i * k, y + j * k, x + i * k + k - 0.01, y + j * k + k - 0.01), fill=pal[ch])
OLD_PAL = {"p": (242, 160, 168), "k": (122, 74, 42), "w": (244, 237, 232), "y": (244, 197, 66), "o": (217, 144, 47),
           "Y": (247, 215, 116), "c": (217, 162, 95), "d": (90, 52, 32), "g": (107, 74, 42), "l": (95, 174, 78),
           "r": (229, 72, 95), "b": (74, 127, 214)}
OLD = [("꿀", ["..kkkk..", ".kwwwwk.", "..yyyy..", ".oooooo.", "oooYYooo", "ooYooYoo", "oooooooo", ".oooooo."]),
       ("쿠키", [".cccccc.", "ccdcccdc", "cccccccc", "cdcccdcc", "cccccccc", "ccdcccdc", "cccccccc", ".cccccc."]),
       ("사과", ["....g...", "...g.ll.", ".rrrrrr.", "rrwrrrrr", "rwrrrrrr", "rrrrrrrr", "rrrrrrrr", ".rrrrrr."]),
       ("공", ["..bbbb..", ".bbbbbb.", "bbwwwwbb", "wwwwwwww", "wwwwwwww", "bbwwwwbb", ".bbbbbb.", "..bbbb.."]),
       ("케이크", ["...r....", "...y....", ".pppppp.", "pwpwpwpw", "cccccccc", "pppppppp", "cccccccc", "kkkkkkkk"])]
K = "#3A2418"
NEW = {
    "honey": ("꿀", {"K": K, "c": "#8A5A34", "C": "#B07A4A", "w": "#F4EDE8", "o": "#E39A2E", "O": "#B86E1C", "Y": "#FFD86A",
                    "y": "#F4B93C", "h": "#FFF2B8"}, [
        "...KKKKKK...",
        "..KCCCCCCK..",
        "..KccccccK..",
        "...KKKKKK...",
        "..KwwwwwwK..",
        ".KoYhYYyyoK.",
        "KoYhyyyyyyOK",
        "KoYwwwwwwyOK",
        "KoywwwwwwyOK",
        "KoyyyyyyyOOK",
        ".KooooooOOK.",
        "..KKKKKKKK..",
    ]),
    "cookie": ("쿠키", {"K": K, "c": "#E0A866", "C": "#F2C88A", "s": "#B97A3E", "d": "#4A2A18"}, [
        "...KKKKKK...",
        "..KCCCCcccK.",
        ".KCCcdccccsK",
        "KCCcccccdcsK",
        "KCcdccccccsK",
        "KcccccdcccsK",
        "KccccccccdsK",
        "KcdccccccssK",
        ".KcccdccsssK",
        "..KsssssssK.",
        "...KKKKKKK..",
    ]),
    "apple": ("사과", {"K": K, "r": "#E5485F", "R": "#B42E46", "W": "#FFB4BE", "g": "#6B4A2A", "l": "#5FAE4E", "L": "#3F8A34"}, [
        ".....K.KK...",
        "....KgKlLK..",
        "....KgKKK...",
        "..KKKgKKK...",
        ".KrrWrrrrRK.",
        "KrWWrrrrrrRK",
        "KrWrrrrrrrRK",
        "KrrrrrrrrrRK",
        "KrrrrrrrrRRK",
        ".KrrrrrrRRK.",
        "..KRRKKRRK..",
        "...KK..KK...",
    ]),
    "ball": ("공", {"K": K, "b": "#4A7FD6", "B": "#2F5BAA", "w": "#FAF8F0", "W": "#FFFFFF", "s": "#D8D4CC"}, [
        "...KKKKKK...",
        "..KbbbbbbK..",
        ".KbWbbbbbBK.",
        "KwwwwwwwwwsK",
        "KwWwwwwwwwsK",
        "KwwwwwwwwssK",
        "KbbbbbbbbbBK",
        "KbbbbbbbbBBK",
        ".KbbbbbbBBK.",
        "..KBBBBBBK..",
        "...KKKKKK...",
    ]),
    "cake": ("케이크", {"K": K, "f": "#F7D774", "F": "#FF9A3C", "r": "#E5485F", "w": "#FFFAF0", "W": "#E6DCCD",
                      "p": "#F2A0A8", "P": "#D9788A", "c": "#E8BE78", "C": "#C8965A"}, [
        "......F.....",
        ".....FfF....",
        "......K.....",
        "......r.....",
        "..KKKKrKKK..",
        ".KwpwwpwwpK.",
        "KppPppPppPPK",
        "KccccccccCCK",
        "KwwwwwwwwWWK",
        "KppppppppPPK",
        "KccccccccCCK",
        ".KKKKKKKKKK.",
    ]),
}
W1, H1 = 900, 560
img = Image.new("RGBA", (W1 * S, H1 * S), PAGE + (255,))
d = ImageDraw.Draw(img)
d.text(P(28, 22), "원래 간식·공 리마스터 (지금 → 새로)", font=font(20, True), fill=INK)
d.text(P(28, 56), "새 간식·장난감처럼 진한 테두리, 빛 받는 쪽과 그늘 쪽, 작은 반짝임을 넣었어요. 실제 크기도 새 것들과 맞췄어요.", font=font(12), fill=DIM)
for i, (key, (name, pal, rows)) in enumerate(NEW.items()):
    x = 36 + i * 170
    d.rounded_rectangle(P(x, 92, x + 158, 330), 12 * S, fill=(214, 228, 238))
    d.text(P(x + 14, 102), name, font=font(13, True), fill=INK)
    pixel(img, x + 16, 140 + 48 - 8 * 6 / 2 - 8, OLD[i][1], OLD_PAL, 6)
    d.text(P(x + 22, 238), "지금", font=font(9.5), fill=DIM)
    d.polygon(P(x + 70, 182, x + 80, 188, x + 70, 194), fill=ACCENT)
    pixel(img, x + 88, 140, rows, {k: v for k, v in pal.items()}, 5.5)
    d.text(P(x + 104, 238), "새로", font=font(9.5, True), fill=ACCENT)
    d.text(P(x + 14, 270), {"honey": "뚜껑과 이름표 달린 꿀단지", "cookie": "초코칩 쿠키", "apple": "잎과 반짝임",
                          "ball": "줄무늬 공", "cake": "촛불 켠 케이크"}[key], font=font(10), fill=DIM)
    d.text(P(x + 14, 292), {"honey": "간식", "cookie": "간식", "apple": "간식", "ball": "장난감", "cake": "모임 마무리"}[key],
           font=font(10), fill=DIM)
# real size on the desk with the new ones
d.rounded_rectangle(P(28, 350, W1 - 28, 520), 12 * S, fill=(196, 214, 226))
d.rectangle(P(28, 492, W1 - 28, 520), fill=(60, 66, 78))
d.text(P(44, 360), "실제 크기 (새 간식·장난감과 함께)", font=font(10.5, True), fill=(40, 60, 80))
x = 60
for key, (name, pal, rows) in NEW.items():
    pixel(img, x, 492 - len(rows) * 2.5, rows, pal, 2.5)
    x += 60
img.alpha_composite(BEAR.resize((60 * S, 60 * S), Image.NEAREST), P(380, 432))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.expanduser("~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
a = src.index("ITEM_ART.update({"); b = src.index("ITEM_Z = ", a)
ns = {}; exec(src[a:b].replace("ITEM_ART.update(", "NEWART = dict("), ns)
x = 470
for k in ("taiyaki", "beachball", "strawcake", "frisbee", "balloon"):
    rows = ns["NEWART"][k]; pal = {c: v for c, v in ns["ITEM_PAL"][k].items()}
    pixel(img, x, 492 - len(rows) * 2.5, rows, pal, 2.5)
    x += 80
img.convert("RGB").save(os.path.join(OUT, "원래간식-리마스터.png"))
print("saved")
