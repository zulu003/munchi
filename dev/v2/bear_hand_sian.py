"""The new bear, dotted by hand: chubby and round, big shiny eyes, a short round snout, 3/4 view facing right with
light from the top left like the other 뭉치 friends. python bear_hand_sian.py <out>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
N = 23
# Same bones as the cat and the pig (head and body one round lump), with round ears, a cream snout and tummy.
BEAR = [
    ".......................",
    ".......................",
    ".......................",
    ".....AAA.......AAA.....",
    "....ABBBA.....ABBBA....",
    "...ABEIDBA...ABDIDBA...",
    "...ABEDDBBBBBBBDDDDBA..",
    "..ABECCCDDDDDDDDDDDDBA.",
    "..ABEDCDDDDDDDDDDDDDBA.",
    "..ABEDDDDDDGGDDDDGGDBA.",
    "..ABEDDDDDDGWDDDDGWDBA.",
    "..ABEDDDDPPDDDDDDDDDBA.",
    "..ABEDDDDDDHHHNNHHDDBA.",
    "..ABEEDDDDDHHHBHHHDDBA.",
    "..AABEEDDDDDHHHHHDDBA..",
    "....ABEEDDDDDDDDEBBA...",
    "...ABEDDDHHHHHDDDDDBA..",
    "..ABEDDDBHHHHHHBDDDBA..",
    "..ABEEDDDHHHHHDDDDDBA..",
    "...ABEEEDDDDDDDDEEBA...",
    "...AAABEEBBBBBBEEBA....",
    ".....ABBBAAAAAABBBA....",
    "......AAA......AAA.....",
]
LOOKS = {
    "가. 갈색": {"A": (255, 255, 255), "B": (66, 36, 22), "D": (176, 112, 74), "C": (206, 150, 108), "E": (140, 86, 56), "H": (238, 202, 162),
               "I": (228, 150, 130), "G": (0, 0, 0), "W": (255, 255, 255), "N": (52, 30, 20), "P": (242, 146, 150)},
    "나. 꿀빛": {"A": (255, 255, 255), "B": (92, 52, 22), "D": (220, 156, 72), "C": (242, 192, 112), "E": (184, 118, 48), "H": (252, 230, 182),
               "I": (244, 176, 140), "G": (0, 0, 0), "W": (255, 255, 255), "N": (76, 42, 20), "P": (246, 140, 124)},
    "다. 초코": {"A": (255, 255, 255), "B": (48, 28, 20), "D": (120, 76, 54), "C": (152, 102, 76), "E": (92, 56, 40), "H": (222, 186, 150),
               "I": (212, 140, 126), "G": (0, 0, 0), "W": (255, 255, 255), "N": (40, 22, 16), "P": (232, 130, 140)},
}
def make(pal, face="idle", step=0):
    rows = [r.ljust(N, ".")[:N] for r in BEAR]
    g = [list(r) for r in rows]
    if face == "happy":  # ^ ^
        for y in (9, 10):
            for x in (11, 12, 17, 18):
                g[y][x] = "D"
        for x, y in ((10, 10), (11, 9), (12, 9), (13, 10), (16, 10), (17, 9), (18, 9), (19, 10)):
            g[y][x] = "B"
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = img.load()
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if ch in pal:
                px[x, y] = pal[ch] + (255,)
    out = img.copy(); o = out.load()
    for y in range(0 if False else N, N):  # the white outline is dotted in already
        for x in range(N):
            if px[x, y][3] == 0 and any(0 <= x + dx < N and 0 <= y + dy < N and px[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = (255, 255, 255, 255)
    if step % 2:
        s = Image.new("RGBA", (N, N), (0, 0, 0, 0)); s.alpha_composite(out.crop((0, 0, N, N - 1)), (0, 1)); out = s
    return out
if __name__ == "__main__":
    Z = 8
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    W, H2 = 330, 300
    old = Image.open(os.path.expanduser("~/.claude/pixel-pet/skins/곰돌이.png")).convert("RGBA")
    frames = []
    for t in range(16):
        im = Image.new("RGB", (W * 4, H2), (214, 228, 238)); d = ImageDraw.Draw(im)
        d.rectangle((0, H2 - 40, W * 4, H2), fill=(60, 66, 78))
        pics = [old.crop(((t // 2 % 5) * 20, 0, (t // 2 % 5) * 20 + 20, 20))]
        pics += [make(p, "happy" if t >= 12 else "idle", (t // 2) % 4) for p in LOOKS.values()]
        for i, (pic, name) in enumerate(zip(pics, ["지금 곰"] + list(LOOKS))):
            if i:
                d.line((W * i, 0, W * i, H2 - 40), fill=(180, 196, 210), width=3)
            d.text((W * i + 20, 14), name, font=font, fill=(32, 32, 40))
            big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
            im.paste(big, (W * i + W // 2 - big.width // 2, H2 - 40 - big.height), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "새곰-시안.gif"), save_all=True, append_images=frames[1:], duration=160, loop=0)
    still = Image.new("RGB", (W * 4, 210), (214, 228, 238))
    x = 10
    for p in LOOKS.values():
        for face in ("idle", "happy"):
            big = make(p, face).resize((N * 8, N * 8), Image.NEAREST)
            still.paste(big, (x, 15), big); x += N * 8 + 6
        x += 24
    still.save(os.path.join(OUT, "새곰-시안-장면.png"))
    print("saved")
