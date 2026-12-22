"""새 친구 개 시안: 여섯 종류를 한 칸씩 직접 찍은 그림. 저장소 안 파일만 읽어요.
    python dog_sian.py <출력 폴더>   (개-시안.png, 개-시안.gif)
글자: B 테두리, D 털, E 그늘, C 밝은 털, W 흰 털, V 흰 털 그늘, X 귀·무늬, Y 귀·무늬 그늘, I 귀 속. 눈·코·입은 stamp()가 찍고 흰 테두리는 저절로 둘러요."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..", "..", "desktop", "skins")
N = 25
BASE = {"G": (0, 0, 0), "S": (255, 255, 255), "A": (255, 255, 255), "T": (240, 122, 138), "N": (46, 30, 32)}
# 다리: 두 줄. 서 있기 / 한 발 들기 / 반대 발 들기
DOGS = {
"시바": dict(pal=dict(B=(92, 48, 28), D=(226, 138, 72), E=(190, 104, 50), C=(244, 172, 106), W=(255, 242, 222), V=(230, 206, 180), I=(246, 180, 160), P=(244, 128, 112)), top=4, art=[
".....BB.........BB",
"....BDDB.......BDDB",
"....BDIDB.....BDIDB",
"....BDIIDBBBBBDIIDDB",
"....BEDDCCDDDDDDDDDB",
"....BEDCDDDDDDDDDDDDB",
"....BEDDDDDWWDDDDWWDB",
"....BEDDDDDDDDDDDDDDDB",
"....BEDDDDDDDDDDDDDDDB",
"....BEDDDWWDWWWWWWDWWB",
"....BEEDWWWWWWWWWWWWWB",
".....BEEVWWWWWWWWWWWB",
".BBB.BEEDVVWWWWWWWDB",
"BDDDBBEDDDDWWWWWWDDB",
"BDWDDBEDDDDWWWWWWDDB",
"BDWWBEEDDDDDWWWWDDDDB",
".BDDBEEDDDDDDWWDDDDDB",
"..BBBEEDDDDDDDDDDDEB"], leg="W"),
"웰시코기": dict(pal=dict(B=(88, 52, 34), D=(236, 164, 88), E=(202, 126, 62), C=(250, 194, 126), W=(255, 250, 242), V=(226, 212, 204), I=(248, 184, 176), P=(246, 140, 126)), top=2, art=[
"....BBB..........BBB",
"...BDDDB........BDDDB",
"...BDIIDB......BDIIDB",
"...BDIIIDB....BDIIIDB",
"...BEDIIIDBBBBDIIIDDB",
"....BEDIIDDDWWDIIDDB",
"....BEEDDDDDWWWDDDDDB",
"....BEDCDDDDWWWDDDDDB",
"....BEDDDDDDDWWDDDDDDB",
"....BEDDDDDDDWWDDDDDDB",
"....BEDDDDDDDWWWDDDDDB",
"....BEDDDDDWWWWWWWWDDB",
"....BEEDDDWWWWWWWWWWDB",
".....BEEDDWWWWWWWWWWB",
".....BVVWWWWWWWWWWWWB",
"....BEVVWWWWWWWWWWWWVB",
"...BEEDDVWWWWWWWWWWDDB",
"..BCEEDDDWWWWWWWWWDDDB",
"..BDEEDDDDWWWWWWWDDDEB",
"...BBEEDDDDDWWWDDDDEB"], leg="W", short=True),
"비글": dict(pal=dict(B=(66, 38, 30), D=(214, 146, 92), E=(178, 112, 68), C=(234, 174, 122), W=(255, 250, 242), V=(222, 208, 202), X=(150, 86, 52), Y=(118, 64, 42), K=(84, 62, 62), P=(244, 150, 140)), top=5, art=[
"........BBBBBBBBBB",
"......BBCCDDDDWWDDBB",
"....BBXXBDDDDDWWDDDDBB",
"...BXXXXXBDDDDWWDDDDBXB",
"...BXXXXXBDDDDWWDDDDDBXB",
"...BYXXXXBDDDDWWDDDDDBXB",
"...BYXXXXBDDDDDWDDDDDBXB",
"...BYXXXXBDDDDWWWDDDDBXB",
"...BYYXXXBDDWWWWWWWWDBYB",
"....BYYXXBDWWWWWWWWWWBB",
".BB..BBBBEDDWWWWWWWWB",
"BWWB.BKKKDDVWWWWWWWB",
"BWWB.BKKKKDWWWWWWWDB",
".BKBBKKKKKDWWWWWWDDDB",
".BKKBKKKKDDDWWWWDDDDB",
"..BKKKKKKDDDDWWDDDDDB",
"...BBKKKDDDDDDDDDDEB"], leg="W"),
"푸들": dict(pal=dict(B=(74, 36, 30), D=(178, 106, 78), E=(144, 80, 60), C=(204, 134, 102), W=(226, 170, 138), V=(200, 140, 110), X=(160, 90, 66), Y=(126, 68, 52), P=(240, 128, 122)), top=2, art=[
".........BBB.BBB",
".......BBCCCBDCDB",
"......BCCCDDCCDDDB",
"......BCCDDCCDDCDDB",
".....BECDDDDDDDDDDB",
"...BBBEDDCDDDDCDDEBBB",
"..BXXXBEDDDDDDDDDDBXXB",
".BXXXXXBDDDDDDDDDDDBXXB",
".BYXXXXBDDDDDDDDDDDBXXB",
"..BYXXXBDDDDDDDDDDDDBXB",
".BXXXXXXBDDDDDDDDDDDBXXB",
".BYXXXXXBDDDWWWWWWWDBXXB",
".BYYXXXBDDDWWWWWWWWDBYB",
"..BYYYBEDDDDWWWWWWDBBB",
".BBBBBBEDDDDDDDDDDDB",
"BCDDBBEDCDDDCDDDCDDB",
"BDDDBEDDDDCDDDCDDDDDB",
"BEDBBEEDCDDDDDDDCDDDB",
".BBBBEEDDDDCDDDDDDDEB",
"....BEEEDDDDDDDDDDEB"], leg="C"),
"리트리버": dict(pal=dict(B=(104, 70, 40), D=(248, 218, 160), E=(222, 182, 118), C=(255, 236, 194), W=(255, 246, 224), V=(236, 212, 170), X=(228, 178, 106), Y=(196, 142, 78), P=(248, 158, 138)), top=5, art=[
".......BBBBBBBBBBB",
".....BBCCCDDDDDDDDBB",
"....BXXBCDDDDDDDDDDDB",
"...BXXXXBDDDDDDDDDDDBB",
"...BXXXXBDDDDDDDDDDDDBB",
"...BXXXXBDDDDDDDDDDDDBXB",
"...BYXXXBDDDDDDDDDDDDBXB",
"...BYXXXBDDDDDDDDDDDDBXB",
"...BYYXXBDDDWWWWWWWWDBYB",
"....BYYBDDDWWWWWWWWWDBB",
".....BBEDDDDWWWWWWWDB",
".....BEEDDDDDWWWWWDB",
".BBB.BEDDDCWCWWCWDDB",
"BCDDBBEDDDDWWWWWWDDDB",
"BDDDDBEDDDDWWWWWDDDDB",
".BEDDBEEDDDDWCWDDDDDB",
"..BEEBEEDDDDDDDDDDEB",
], leg="D"),
"바둑이": dict(pal=dict(B=(48, 42, 52), D=(255, 252, 246), E=(214, 206, 214), C=(255, 255, 255), W=(255, 255, 255), V=(214, 206, 214), X=(92, 86, 100), Y=(66, 60, 74), P=(248, 160, 160)), top=5, art=[
"....BBB.BBBBBBBBB",
"...BXXXBXXXDDDDDDBB",
"..BXXXXXBXXXDDDDDDDDBB",
"..BXXXXXBXXXXDDDDDDDBEB",
"..BYXXXXBXXXXXDDDDDDDBEB",
"..BYXXXBXXXXXXXDDDDDDBEB",
"...BYYXBXXXXXXXDDDDDDBEB",
"....BBBYXXXXXXXDDDDDDBEB",
"....BEDXXXXXXXDDDDDDDBB",
"....BEEDDXXXDDDDDDDDDB",
".BB..BEEDDDDDDDDDDDDB",
"BDDB.BEEEDDDDDDDDDDB",
"BEDDBBEDDDDDDDDDDDDB",
".BEDBBEDDDDDDDXXXDDB",
"..BDBEDDDDDDDXXXXXDDB",
"..BBBEEDDDDDDXXXXXDDB",
"....BEEEDDDDDDXXXDEB"], leg="D"),
}
LEGS = {0: ["....BEEEDBBBBBBBDDEEB", "....BLLLB......BLLLB", ".....BBB........BBB"],
        1: ["....BEEEDBBBBBBBDDEEB", "....BLLLB......BLLB", ".....BBB........BB"],
        2: ["....BEEEDBBBBBBBDDEEB", ".....BLLB......BLLLB", "......BB........BBB"]}
SHORT = {k: [v[0].replace("BEEED", "BLLLD").replace("DDEEB", "DLLLB"), "." * 4 + v[2][4:]] for k, v in LEGS.items()}
def dog(name, face="idle", step=0, lift=0, wag=0):
    k = DOGS[name]; g = [["."] * N for _ in range(N)]
    rows = k["art"] + [r.replace("L", k["leg"]) for r in (SHORT if k.get("short") else LEGS)[step]]
    for i, r in enumerate(rows):
        assert len(r) <= 24, (name, i, len(r))
        for x, ch in enumerate(r):
            g[k["top"] + i][x] = ch
    def put(cs, ch):
        for x, y in cs:
            g[y][x] = ch
    # 얼굴: 눈은 다른 친구들과 같은 자리(12-13, 18-19칸)
    if face == "idle":
        for x in (12, 18):
            put([(x, 11), (x + 1, 11), (x, 12)], "G"); put([(x + 1, 12)], "S")
    else:
        for x in (12, 18):
            put([(x - 1, 12), (x, 11), (x + 1, 11), (x + 2, 12)], "G")
    put([(15, 13), (16, 13)], "N")
    put([(11, 14 if face != "idle" else 13), (20, 14 if face != "idle" else 13)], "P")
    if face == "idle":
        put([(14, 14), (15, 15), (16, 15), (17, 14)], "N")
    else:
        put([(14, 14), (15, 14), (16, 14), (17, 14)], "N"); put([(15, 15), (16, 15), (15, 16), (16, 16)], "T")
    if wag:  # 꼬리만 한 칸 위로: 몸통 왼쪽 칸(0~3)
        tail = [[g[y][x] for x in range(4)] for y in range(15, 23)]
        if not k.get("short"):
            for y in range(15, 22):
                for x in range(4):
                    g[y - 1][x] = tail[y - 15][x] if y < 21 else g[y - 1][x]
            for x in range(4):
                g[20][x] = "."
    if lift:
        g = g[lift:] + [["."] * N for _ in range(lift)]
    pal = dict(BASE); pal.update(k["pal"])
    im = Image.new("RGBA", (N, N)); px = im.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] != ".":
                px[x, y] = pal[g[y][x]] + (255,)
            elif any(0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] != "." for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (255, 255, 255, 255)
    return im
def font(size):
    for f in ("C:/Windows/Fonts/malgunbd.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
def friend(name):
    im = Image.open(os.path.join(SK, name + ".png")).convert("RGBA")
    return im.crop((0, 0, im.height, im.height))
def paste(board, im, x, foot, z):
    im = im.crop((0, 0, im.width, im.getbbox()[3])); im = im.resize((im.width * z, im.height * z), 0)
    board.paste(im, (x, foot - im.height), im)
BG, FLOOR, INK = (214, 228, 238), (60, 66, 78), (32, 32, 40)
def board(out):
    Z = 9; W, H = 500, 320
    im = Image.new("RGB", (W * 3, H * 2 + 230), BG); d = ImageDraw.Draw(im)
    for i, n in enumerate(DOGS):
        x, y = i % 3 * W, i // 3 * H
        d.rectangle((x, y, x + W - 3, y + H - 3), outline=(180, 196, 210), width=2)
        d.text((x + 18, y + 12), f"{i + 1}. {n}", font=font(28), fill=INK)
        paste(im, dog(n), x + 18, y + H - 20, Z); paste(im, dog(n, "happy"), x + 255, y + H - 20, Z)
    y = H * 2
    d.text((18, y + 10), "지금 친구들과 나란히", font=font(24), fill=INK)
    d.rectangle((0, y + 210, W * 3, y + 230), fill=FLOOR)
    row = [friend(n) for n in ("곰돌이", "고양이", "토끼", "돼지")] + [dog(n) for n in DOGS]
    for i, p in enumerate(row):
        paste(im, p, 20 + i * 147, y + 210, 5)
    im.save(os.path.join(out, "개-시안.png"))
def gif(out):
    Z = 6; W, H = 260, 230; frames = []
    for t in range(32):
        im = Image.new("RGB", (W * 3, H * 2), BG); d = ImageDraw.Draw(im)
        for i, n in enumerate(DOGS):
            x, y = i % 3 * W, i // 3 * H
            d.rectangle((x, y + H - 22, x + W, y + H), fill=FLOOR)
            d.text((x + 10, y + 8), f"{i + 1}. {n}", font=font(20), fill=INK)
            if t < 20:
                step, lift = ((1, 0), (0, 1), (2, 0), (0, 1))[t // 1 % 4]; p = dog(n, "idle", step, lift, t // 2 % 2)
                dx = t * 3
            else:
                p = dog(n, "happy", 0, 0, t % 2); dx = 57
            pic = p.resize((N * Z, N * Z), 0)
            im.paste(pic, (x + 20 + dx, y + H - 22 - 24 * Z), pic)
        frames.append(im)
    frames[0].save(os.path.join(out, "개-시안.gif"), save_all=True, append_images=frames[1:], duration=140, loop=0)
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True); board(out); gif(out)
