"""곰돌이 옷 후보 한 장 비교 (2026-12-21): 꿀벌 옷, 빨간 티셔츠 + 눈 모자이크, 봉제인형, 주황 점프슈트.
멜빵바지 시안 2와 같은 방식(옷 입은 몸을 손으로 찍기)으로 걷는 모습만 그려요. 고른 옷만 동작까지 그려요.
실존 캐릭터는 그리지 않고 떠올리게 하는 옷까지만(작업 노트 규칙): 이름·로고·마크 없음, 털 색은 곰돌이 그대로.
    python bear_outfits_compare_sian.py [out folder]"""
import os, runpy, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "옷-시안")
saved, sys.argv = sys.argv, [sys.argv[0], OUT]
S = runpy.run_path(os.path.join(HERE, "bear_overalls2_sian.py"), run_name="dress")
sys.argv = saved
N = S["N"]
S["PAL"].update({
    "k": (58, 40, 30), "w": (232, 244, 255), "W": (150, 184, 226),              # bee: dark stripe, wings
    "r": (222, 56, 56), "R": (150, 28, 40), "M": (70, 70, 78), "m2": (0, 0, 0),  # red tee; mosaic greys below
    "O": (240, 128, 40), "Q": (190, 86, 24), "q": (255, 176, 96), "Z": (250, 232, 200), "N": (110, 50, 20),
    "X": (255, 255, 250), "J": (80, 44, 22), "u": (236, 120, 150), "U": (170, 70, 100), "p": (120, 160, 220), "P": (80, 110, 180), "wB": (84, 92, 116), "wD": (246, 246, 250), "wE": (204, 210, 226), "wF": (255, 255, 255), "wI": (232, 236, 246), "wJ": (52, 52, 64),
    "K1": (22, 22, 28), "K2": (48, 48, 56), "K3": (78, 78, 88), "b": (52, 62, 120), "c": (104, 124, 196), "h": (236, 232, 220), "f": (196, 90, 120), "F2": (240, 150, 175),
})
FUR = ["....aBEEDDDDDDIIIIDDBa...", "....aBEDDDDDDDDDDDDDBa...", "...aBEEDDEDDIIIIDDEDDBa..",
       ".aaBEEDDDEDIIIIIIDEDDBa..", ".aBFBEDDDDDDIIIIDDDDDBa..", ".aBDBEEDDDDDDDDDDDDDEBa..",
       "..aBBEEDDDDDDDDDDDDEEBa..", "...aBBEEDBBBBBBBDEEBBa..."]
OUTFITS = {
    "꿀벌": ["....aBEEDDDDDDIIIIDDBa...",
            "....aBkkkkkkkkkkkkkkBa...",
            "...aBYyyyYyyyyyyyyYyyBa..",
            ".aaBkkkkkkkkkkkkkkkkkBa..",
            ".aBFBYyyyyyyyyyyyyyyyBa..",
            ".aBDBkkkkkkkkkkkkkkkkBa..",
            "..aBBYyyyyyyyyyyyyyyYBa..",
            "...aBBEEDBBBBBBBDEEBBa..."],
    "빨간 티셔츠": ["....aBEEDDDDDDIIIIDDBa...",
                "....aBrrrrrRRRRrrrrrBa...",
                "...aBRrrrRrrrrrrrrRrrBa..",
                ".aaBRrrrDDrrrrrrrDDrRBa..",
                ".aBFBEDDDDDDIIIIDDDDDBa..",
                ".aBDBEEDDDDDDDDDDDDDEBa..",
                "..aBBEEDDDDDDDDDDDDEEBa..",
                "...aBBEEDBBBBBBBDEEBBa..."],
    "봉제인형": FUR,
    "주황 점프슈트": ["....aBEEDDDDDDIIIIDDBa...",
                  "....aBQOOOOOOZOOOOOQBa...",
                  "...aBQOOOQOOOZOXXOQOOBa..",
                  ".aaBQOOODDOOOZOOODDOQBa..",
                  ".aBFBNNNNNNNNyNNNNNNNBa..",
                  ".aBDBQOOOOOOOZOOOOOOQBa..",
                  "..aBBQOOOOOOOQOOOOOOQBa..",
                  "...aNQOOONNNNNNNOOOQNa..."],
}
for k, rows in OUTFITS.items():
    assert all(len(r) == N for r in rows), (k, [len(r) for r in rows])


def head_bits(name, i, R):
    """what goes on the head and beside the body: (x, y) from the leg row R -> colour letter"""
    d = R - 22  # the head bobs with the step
    out = {}
    if name == "꿀벌":
        for (x, y) in ((10, 5), (9, 4), (9, 3), (8, 2), (11, 5), (12, 4), (12, 3), (13, 2)):  # two feelers, apart at the top
            out[(x, y + d)] = "k"
        for (x, y) in ((7, 1), (8, 1), (13, 1), (14, 1)):  # round yellow tips
            out[(x, y + d)] = "y"
        for (x, y) in ((7, 0), (8, 0), (13, 0), (14, 0), (6, 1), (15, 1)):
            out[(x, y + d)] = "k"
        up = i % 2 == 1  # little wings on its back, buzzing as it walks
        wing = ({(2, -8): "W", (1, -8): "W", (0, -7): "W", (1, -7): "w", (2, -7): "w", (3, -7): "w", (1, -6): "W", (2, -6): "w"} if up else
                {(1, -6): "W", (0, -5): "W", (1, -5): "w", (2, -5): "w", (2, -6): "w", (3, -6): "W", (1, -4): "W"})
        out.update({(x, R + y): c for (x, y), c in wing.items()})
        out[(2, R - 3)] = "k"; out[(1, R - 3)] = "k"  # a tiny stinger where the tail was
    elif name == "빨간 티셔츠":
        tones = ("K1", "K2", "K1", "K3", "K2", "K1", "K3")
        for x in range(9, 24):  # a thick mosaic bar over the eyes: three rows of dark 2-pixel blocks
            for y in (10, 11, 12):
                out[(x, y + d)] = tones[(x // 2 + (y - 10) * 3) % 7]
    elif name == "봉제인형":
        eyes = sorted({x for y in range(9 + d, 14 + d) for x in range(N) if g_now[0][y][x] in ("m2", "G")})
        BTN = [".bb.", "bhcb", "bchb", ".bb."]  # a sewn-on button: rim, two holes with thread
        for x0 in (eyes[0] - 1, eyes[-1] - 2) if eyes else ():
            for yy, row in enumerate(BTN):
                for xx, c in enumerate(row):
                    if c != ".":
                        out[(x0 + xx, 10 + d + yy)] = c
        BIG = [".UU.", "UhfU", "UfhU", ".UU."]  # a big pink button on the tummy
        for yy, row in enumerate(BIG):
            for xx, c in enumerate(row):
                if c != ".":
                    out[(13 + xx, R - 6 + yy)] = c
        for yy, row in enumerate(["pPpP", "PpPp", "pPpP"]):  # a checked cloth patch on the side
            for xx, c in enumerate(row):
                out[(6 + xx, R - 4 + yy)] = c
        for (x, y) in ((6, -5), (8, -5), (10, -4), (10, -2), (7, -1), (9, -1)):  # big stitches round the patch
            out[(x, R + y)] = "J"
        for (x, y) in ((6, 5), (7, 6), (7, 5), (6, 6)):  # a cross stitch on one ear
            out[(x, y + d)] = "J" if (x + y) % 2 == 0 else "U"
        out[(17, 3 + d)] = "J"; out[(18, 2 + d)] = "J"  # a loose thread on the other ear
    return out


def walk(name, frame):
    S["BODY"][:] = OUTFITS[name]
    g, R = S["dressed"](frame)
    g_now[0] = g
    for (x, y), c in head_bits(name, frame_i[0], R).items():
        if 0 <= y < len(g) and 0 <= x < N:
            g[y][x] = c
    if name == "주황 점프슈트":  # a white bear wears this one
        for row in g:
            for x, c in enumerate(row):
                if isinstance(c, str) and c in WHITE:
                    row[x] = WHITE[c]
    return g


WHITE = {"B": "wB", "D": "wD", "E": "wE", "F": "wF", "I": "wI", "J": "wJ"}


frame_i = [0]
g_now = [None]
if __name__ == "__main__":
    def font(size, bold=False):
        for f in (("C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf"),
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
            if os.path.exists(f):
                return ImageFont.truetype(f, size)
        return ImageFont.load_default()
    F, FM, FS = font(26, True), font(20, True), font(15)
    keep = list(S["BODY"])
    names = list(OUTFITS)
    notes = {"꿀벌": "줄무늬 몸통, 더듬이,\n붕붕 날개, 꼬리 대신 작은 침",
             "빨간 티셔츠": "짧은 빨간 티, 배는 쏙,\n눈엔 진한 모자이크",
             "봉제인형": "단추 눈, 배에 큰 단추,\n바느질 자국, 덧댄 천, 삐져나온 실",
             "주황 점프슈트": "흰 곰, 지퍼, 빈 이름표,\n벨트, 발목까지 오는 바지"}
    Z, CW = 7, 300
    W, H = CW * len(names), 140 + (N + 14) * Z + 20
    walkimg = S["WALK"]
    frames = []
    for t in range(20):
        i = (t // 2) % 5
        frame_i[0] = i
        im = Image.new("RGB", (W, H), (255, 248, 236)); d = ImageDraw.Draw(im)
        d.text((18, 12), "곰돌이 옷 후보 (걷기만, 고른 옷은 동작까지 그려요)", font=F, fill=(90, 55, 30))
        for k, name in enumerate(names):
            if k:
                d.line((CW * k, 56, CW * k, H), fill=(235, 220, 200), width=2)
            d.text((CW * k + 16, 60), f"{k + 1}. {name}", font=FM, fill=(90, 55, 30))
            for j, line in enumerate(notes[name].split("\n")):
                d.text((CW * k + 16, 90 + j * 20), line, font=FS, fill=(150, 110, 80))
            pic = S["render"](walk(name, S["cell"](walkimg, i)), pad=7)
            big = pic.resize((pic.width * Z, pic.height * Z), Image.NEAREST)
            im.paste(big, (CW * k + (CW - big.width) // 2, 140), big)
        frames.append(im)
    S["BODY"][:] = keep
    frames[0].save(os.path.join(OUT, "곰-옷후보.gif"), save_all=True, append_images=frames[1:], duration=130, loop=0)
    frames[0].save(os.path.join(OUT, "곰-옷후보.png"))
    print("saved")
