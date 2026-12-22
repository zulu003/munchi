import ast, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
if not os.path.isdir(SK):  # no pet installed here: the pictures of the last release
    SK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "desktop", "skins")
OUT = "out"
CREAM, BROWN, PINK, SAND, PEACH = (255,246,229), (74,42,23), (255,199,190), (227,200,147), (247,201,160)
FB = r"C:/Windows/Fonts/malgunbd.ttf"
if not os.path.exists(FB):  # a name label looks nearly the same in Noto; pixel_text is meant for Malgun
    FB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
ORDER = ["곰돌이","고양이","토끼","강아지","돼지","펭귄","닭","오리"]

def frames(name, file=None):
    im = Image.open(os.path.join(SK, (file or name) + ".png")).convert("RGBA")
    w = h = im.height
    if file and "@" in file:  # clothes may be taller than the friend (a hat); the cells stay as wide as the friend's
        w = Image.open(os.path.join(SK, name + ".png")).height
    return [im.crop((i*w, 0, i*w+w, h)) for i in range(im.width // w)]

def zoom(name):
    return json.load(open(os.path.join(SK, name + ".json"), encoding="utf-8")).get("zoom", 3)

def ring(im, px, name=None):
    """white outline around the pet like on the desktop"""
    a = im.split()[3].point(lambda v: 255 if v else 0)
    big = Image.new("RGBA", (im.width + 2*px, im.height + 2*px), (0,0,0,0))
    mask = Image.new("L", big.size, 0); mask.paste(a, (px, px))
    mask = mask.filter(ImageFilter.MaxFilter(2*px+1))
    big.paste((255,255,255,255), (0,0), mask)
    big.alpha_composite(im, (px, px))
    return big

def up(im, k): return im.resize((im.width*k, im.height*k), Image.NEAREST)

def pixel_text(text, size, color, scale):
    f = ImageFont.truetype(FB, size)
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (r - l + 2, b - t + 2), (0,0,0,0))
    d = ImageDraw.Draw(im); d.fontmode = "1"
    d.text((-l+1, -t+1), text, font=f, fill=color)
    return up(im, scale)

def trim(im):
    return im.crop(im.getbbox())

def card(w, h, r=36, border=8, shadow=10, bg=CREAM):
    im = Image.new("RGBA", (w + shadow, h + shadow), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((shadow, shadow, w + shadow - 1, h + shadow - 1), r, fill=BROWN)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=bg, outline=BROWN, width=border)
    return im

# 1. banner: big pixel title, the friends in a row standing on a dashed ground line
def banner():
    W, H = 1600, 600
    im = card(W, H)
    d = ImageDraw.Draw(im)
    title = pixel_text("뭉치", 34, BROWN, 5)
    im.alpha_composite(title, ((W - title.width)//2, 50))
    sub = pixel_text("바탕화면에서 함께 사는 작은 픽셀 친구들", 18, (122,82,54), 2)
    im.alpha_composite(sub, ((W - sub.width)//2, 50 + title.height + 22))
    ground = H - 70
    for x in range(60, W - 60, 28): d.rectangle((x, ground, x + 14, ground + 5), fill=SAND)
    pets = []
    for n in ORDER:
        f = trim(frames(n)[0]); k = zoom(n) * 2
        pets.append(ring(up(f, k), 4, n))
    total = sum(p.width for p in pets); gap = (W - 120 - total) / (len(pets) - 1)
    x = 60
    for p in pets:
        im.alpha_composite(p, (int(x), ground - p.height + 6)); x += p.width + gap
    # little speech bubble over the bear
    b = pixel_text("안녕!", 14, BROWN, 2)
    bw, bh = b.width + 36, b.height + 22
    bx, by = 70, ground - pets[0].height - bh - 14
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 18, fill=(255,255,255), outline=BROWN, width=5)
    d.polygon([(bx + 40, by + bh - 2), (bx + 62, by + bh - 2), (bx + 44, by + bh + 16)], fill=BROWN)
    d.polygon([(bx + 44, by + bh - 4), (bx + 58, by + bh - 4), (bx + 46, by + bh + 8)], fill=(255,255,255))
    im.alpha_composite(b, (bx + 18, by + 12))
    # stars
    for (sx, sy, c) in [(330, 120, (224,96,90)), (1250, 110, (242,181,58)), (1330, 210, (111,138,208)), (250, 230, (242,181,58))]:
        s = pixel_text("★", 12, c, 4); im.alpha_composite(s, (sx, sy))
    im.save(f"{OUT}/banner.png")

# 2. a parade: friends walking left to right on a loop (the penguin slides)
def parade():
    W, H, k = 760, 104, 1
    cast = [("곰돌이", None), ("고양이", None), ("펭귄", "펭귄_slide"), ("토끼", None), ("오리", None), ("돼지", None), ("닭", None), ("강아지", None)]
    sprites = []
    for n, special in cast:
        z = zoom(n)
        walk = frames(n)[1:] or frames(n)
        seq = [ring(up(f, z), 2, n) for f in (frames(n, special) if special else walk)]
        lift = json.load(open(os.path.join(SK, n + ".json"), encoding="utf-8")).get("lift")
        sprites.append((seq, [v * z for v in lift[1:]] if lift and not special else None))
    N = 60  # frames, 80 ms each
    spacing = (W + 200) / len(cast)  # evenly round the loop
    out = []
    for t in range(N):
        fr = Image.new("RGBA", (W, H), CREAM + (255,))
        d = ImageDraw.Draw(fr)
        for x in range(0, W, 24): d.rectangle((x, H - 16, x + 12, H - 12), fill=SAND)
        for i, (seq, lift) in enumerate(sprites):
            x = (i * spacing + t * (W + 200) / N) % (W + 200) - 140
            s = seq[(t // 2) % len(seq)]
            bob = lift[(t // 2) % len(lift)] if lift else (0 if cast[i][1] else (t // 2) % 2 * 3)
            fr.alpha_composite(s, (int(x), H - 14 - s.height + 3 - bob))
        d.rectangle((0, 0, W - 1, H - 1), outline=BROWN, width=4)
        out.append(fr.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=128))
    out[0].save(f"{OUT}/parade.gif", save_all=True, append_images=out[1:], duration=80, loop=0, optimize=True)

# 3. download button like the installer's: pink pill, brown border, hard shadow, the bear peeking
def button():
    W, H = 860, 150
    im = card(W, H, r=60, border=8, shadow=10, bg=PINK)
    bear = ring(up(trim(frames("곰돌이", "곰돌이_happy")[0]), 5), 4)
    im.alpha_composite(bear, (44, (H - bear.height)//2 + 4))
    t = pixel_text("뭉치 설치 프로그램 받기", 22, BROWN, 2)
    s = pixel_text("Windows 10 · 11 · 무료 · Munchi-Setup.exe", 12, (122,82,54), 2)
    x = 44 + bear.width + 34
    im.alpha_composite(t, (x, 30)); im.alpha_composite(s, (x, 30 + t.height + 12))
    arrow = pixel_text("↓", 22, BROWN, 3)
    im.alpha_composite(arrow, (W - arrow.width - 50, (H - arrow.height)//2))
    im.save(f"{OUT}/download.png")

# 4. small round icons for headings: a face of each friend
def icons():
    for n, tag in [("고양이","friends"),("토끼","talk"),("곰돌이_love","wardrobe"),("펭귄","helper"),("닭","play"),("오리","install"),("강아지","secret")]:
        base = n.split("_")[0]
        f = trim(frames(base, n)[0])
        p = ring(up(f, 3), 2)
        size = 96
        im = Image.new("RGBA", (size, size), (0,0,0,0))
        d = ImageDraw.Draw(im); d.ellipse((2, 2, size - 3, size - 3), fill=PEACH, outline=BROWN, width=5)
        sc = min((size - 34) / p.width, (size - 30) / p.height)
        p = p.resize((max(1, int(p.width * sc)), max(1, int(p.height * sc))), Image.NEAREST)
        im.alpha_composite(p, ((size - p.width)//2, (size - p.height)//2 + 4))
        im.save(f"{OUT}/icon-{tag}.png")

# 5. badges in the same colours (static ones; the version badge comes from shields.io)
def badges():
    for tag, left, right, color in [("windows", "Windows", "10 · 11", (255,199,190)), ("free", "가격", "무료", (201,232,192)),
                                    ("friends", "친구", "8마리", (255,227,168)), ("ai", "AI", "Claude · ChatGPT · Gemini", (217,204,242))]:
        L = pixel_text(left, 11, (255,246,229), 2); R = pixel_text(right, 11, BROWN, 2)
        h = 44; lw = L.width + 30; rw = R.width + 36
        im = Image.new("RGBA", (lw + rw + 4, h + 4), (0,0,0,0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, lw + rw + 3, h + 3), 14, fill=BROWN)
        d.rounded_rectangle((0, 0, lw + rw - 1, h - 1), 14, fill=color, outline=BROWN, width=4)
        d.rounded_rectangle((0, 0, lw + 10, h - 1), 14, fill=BROWN); d.rectangle((lw - 6, 0, lw, h - 1), fill=BROWN)
        im.alpha_composite(L, (14, (h - L.height)//2)); im.alpha_composite(R, (lw + 14, (h - R.height)//2))
        im.save(f"{OUT}/badge-{tag}.png")

# 4. the 8 friends in two rows with their names
def skins():
    rows = [["곰돌이","고양이","토끼","펭귄"], ["오리","닭","강아지","돼지"]]
    W, H, cw = 920, 440, 150
    im = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FB, 22)
    for r, row in enumerate(rows):
        base = 165 + r * 210
        for c, n in enumerate(row):
            p = ring(up(trim(frames(n)[0]), zoom(n) * 2), 4, n)
            cx = (W - len(row) * cw) // 2 + c * cw + cw // 2
            im.alpha_composite(p, (cx - p.width // 2, base - p.height))
            tw = d.textlength(n, font=f); d.text((cx - tw / 2, base + 12), n, font=f, fill=BROWN)
    im.save(f"{OUT}/skins.png")

# 6. the friends in their own clothes: one each for the README, and all of them for the fold-out
WEAR = [("곰돌이", "멜빵바지"), ("고양이", "상자"), ("토끼", "당근"), ("펭귄", "우주비행사"),
        ("오리", "목욕오리"), ("닭", "티라노"), ("강아지", "비글"), ("돼지", "저금통")]
LABELS = {"멍한수탉": "멍한 수탉", "구름망토": "구름 망토", "빨간티": "빨간 티"}

def own_clothes():
    """{friend: [clothes]} as the wardrobe menu lists them"""
    pet = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "desktop", "desktop_pet.pyw")
    for node in ast.parse(open(pet, encoding="utf-8-sig").read()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "OUTFIT_RULES":
            out = {}
            for key, (kind, who) in ast.literal_eval(node.value).items():
                if kind == "own": out.setdefault(who, []).append(key)
            return out

def dressed(name, key, k):
    return ring(up(trim(frames(name, f"{name}@{key}")[0]), zoom(name) * k), 2 * k, name)

def outfits():
    W, H, cw = 920, 460, 200
    im = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FB, 22)
    for i, (n, key) in enumerate(WEAR):
        cx = (W - 4 * cw) // 2 + i % 4 * cw + cw // 2; base = 178 + i // 4 * 215
        p = dressed(n, key, 2)
        im.alpha_composite(p, (cx - p.width // 2, base - p.height))
        t = LABELS.get(key, key); d.text((cx - d.textlength(t, font=f) / 2, base + 8), t, font=f, fill=BROWN)
    im.save(f"{OUT}/outfits.png")

def wardrobe():
    clothes = own_clothes()
    left, cw, rh = 110, 118, 142
    W, H = left + cw * max(map(len, clothes.values())) + 20, rh * len(ORDER) + 20
    im = Image.new("RGBA", (W, H), CREAM + (255,)); d = ImageDraw.Draw(im)
    big, small = ImageFont.truetype(FB, 24), ImageFont.truetype(FB, 18)
    for r, n in enumerate(ORDER):
        base = 10 + r * rh + 104
        if r: d.line((20, 10 + r * rh, W - 20, 10 + r * rh), fill=SAND, width=2)
        d.text((24, base - 60), n, font=big, fill=BROWN)
        for c, key in enumerate(clothes[n]):
            p = dressed(n, key, 1)
            cx = left + c * cw + cw // 2
            im.alpha_composite(p, (cx - p.width // 2, base - p.height))
            t = LABELS.get(key, key); d.text((cx - d.textlength(t, font=small) / 2, base + 4), t, font=small, fill=BROWN)
    im.save(f"{OUT}/outfits-all.png")

if __name__ == "__main__":
    import sys
    os.makedirs(OUT, exist_ok=True)
    for job in (sys.argv[1:] or ["banner", "parade", "button", "icons", "badges", "skins", "outfits", "wardrobe"]):
        globals()[job]()
    for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
