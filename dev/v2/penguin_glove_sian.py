"""펭귄 옷 시안 2 (2026-12-21): 악당 펭귄 오마주. 빨간 고무장갑을 머리에 써서 닭인 척 변장, 눈엔 모자이크.
손가락 네 개가 볏처럼 서고 엄지는 옆으로. 걸을 때 손가락이 차례로 까딱, 들면 장갑이 비뚤, 미끄럼 땐 뒤로 펄럭,
졸면 손가락이 축 늘어져요. 캐릭터 이름은 쓰지 않아요.
    python penguin_glove_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
C = runpy.run_path(os.path.join(HERE, "penguin_crown_sian.py"), run_name="lib")
sys.argv = saved
N, PAL, put = C["N"], C["PAL"], C["put"]
PAL.update({"g": (226, 46, 52), "G": (160, 24, 36), "h": (255, 120, 110), "c": (250, 236, 220)})
# the glove on the head: fingers up like a comb, the cuff round the head, the thumb out to one side
GLOVE = {
    0: ["g.g.g.g..", "g.g.g.g..", "ghghghg..", "ggggggggG", "cGGGGGGc."],
    1: [".......", "g...g.g..", "g.g.g.g..", "ghghghg..", "ggggggggG", "cGGGGGGc."],
}
FINGERS = [(0, 0), (2, 0), (4, 0), (6, 0)]


def glove(g, t, droop=False, dx=0, dy=0):
    y0, cx = C["head"](g)
    x0 = int(round(cx - 4)) + dx
    rows = [list(r) for r in ["g.g.g.g..", "g.g.g.g..", "ghghghg..", "ggggggggG", "cGGGGGGc."]]
    if droop:  # sleepy: the fingers flop over to the side
        rows = [list(r) for r in [".........", "..gggg...", "gggghg...", "ggggggggG", "cGGGGGGc."]]
    else:  # one finger at a time bends down a dot as it walks
        f = t % 4
        rows[0][FINGERS[f][0]] = "."
    put(g, x0, y0 - 3 + dy, ["".join(r) for r in rows])


def walk(i, look=""):
    g = C["grid_of"](C["cell"](C["sheet"](look), i))
    glove(g, i, dx=(0, 0, -1, 0, 1)[i % 5] if look == "" else 0)
    C["mosaic"](g, i)
    return g


def held(i):
    g = C["grid_of"](C["cell"](C["sheet"]("_held"), i))
    glove(g, i, dx=1 + (i % 2), dy=1)
    C["mosaic"](g, i)
    return g


def sleepy(i):
    g = C["grid_of"](C["cell"](C["sheet"]("_sleepy"), i))
    glove(g, i, droop=True, dy=i % 2)
    C["mosaic"](g, i)
    return g


def slide(i):
    g = C["grid_of"](C["cell"](C["sheet"]("_slide"), i))
    ys = [y for y in range(N) if any(c == C["OUTLINE"] for c in g[y][10:])]
    y0 = ys[0] if ys else 5
    xs = [x for x in range(10, N) if g[y0][x] == C["OUTLINE"]]
    x0 = min(xs) if xs else 11
    flap = i % 2
    put(g, x0 - 3, y0 - 2 + flap, ["gg.g.g..", "hgggggg.", ".gggggcG", "....GGc."])  # fingers stream back
    C["mosaic"](g, i)
    return g


if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    COLS = [("걷기", "손가락이 차례로 까딱"), ("기쁨", "변장 성공!"), ("들어 올리기", "장갑이 비뚤"),
            ("미끄럼", "손가락이 뒤로 펄럭"), ("졸림", "손가락이 축")]
    Z, CW = 8, 270
    W, H = CW * len(COLS), 130 + (N + 12) * Z + 10
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "펭귄 옷 시안 2: 고무장갑 변장 (눈엔 모자이크)", font=F, fill=(40, 60, 80))
        pics = [walk(i), walk(i, "_happy"), held(i), slide(i % 4), sleepy(i)]
        for k, ((a, b), g) in enumerate(zip(COLS, pics)):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(220, 225, 235), width=2)
            d.text((CW * k + 14, 60), a, font=FM, fill=(40, 60, 80))
            d.text((CW * k + 14, 88), b, font=FS, fill=(100, 120, 140))
            p = C["render"](g)
            big = p.resize((p.width * Z, p.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 118), big)
        frames.append(im)
    frames[0].save(os.path.join(OUT, "펭귄-고무장갑-시안.gif"), save_all=True, append_images=frames[1:], duration=140, loop=0)
    frames[0].save(os.path.join(OUT, "펭귄-고무장갑-시안.png"))
    print("saved")
