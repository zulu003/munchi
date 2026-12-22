"""강아지 그림을 모두 만들어요: 기본은 시바, 나머지 다섯 종은 옷장에서 갈아입는 모습(강아지@비글.png …).
한 칸씩 찍은 몸은 dog_sian.py의 DOGS, 표정·잠자기·꼬리 살랑·꼬리잡기는 여기 있어요.
    python make_dog_skins.py [--out 폴더]   (기본: 펫의 skins 폴더)"""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.expanduser("~/.claude/pixel-pet/skins")
g0 = {"__file__": os.path.join(HERE, "dog_sian.py"), "__name__": "dog"}
exec(open(os.path.join(HERE, "dog_sian.py"), encoding="utf-8").read(), g0)
N, DOGS, LEGS, SHORT = g0["N"], g0["DOGS"], g0["LEGS"], g0["SHORT"]
NAME, FIRST = "강아지", "시바"
MARKS = {"G": (0, 0, 0), "S": (255, 255, 255), "N": (46, 30, 32), "T": (240, 122, 138), "R": (232, 58, 88),
         "Q": (96, 168, 240), "Z": (255, 206, 64), "z": (255, 244, 190)}
# 눈: 왼눈(11~14칸)과 오른눈(17~20칸)이 같은 모양. 줄 10~12.
EYE = {"idle": ["....", ".GG.", ".GS."], "angry": ["G...", ".GG.", ".GG."], "line": ["....", "....", "GGG."],
       "shut": ["....", "....", "GGGG"], "dot": ["....", "....", ".G.."], "cry": ["....", "G..G", ".GG."],
       "x": ["G.G.", ".G..", "G.G."], "arc": ["....", ".GG.", "G..G"], "big": [".GS.", ".GG.", ".GG."],
       "heart": ["....", "R.R.", "RRR.", ".R.."], "squint": [".G..", "..G.", ".G.."], "star": [".Z..", "ZzZ.", ".Z.."]}
# 입: 14~17칸, 줄 14~16 (코는 15~16칸, 줄 13)
MOUTH = {"smile": ["N..N", ".NN."], "open": ["NNNN", ".TT.", ".TT."], "frown": [".NN.", "N..N"], "o": ["....", ".NN."],
         "flat": ["....", "NNN."], "wavy": [".N.N", "N.N."], "chew": ["....", "NNNN"], "side": ["N..N", ".NNT", "...T"]}
FACE = {"idle": ("idle", "idle", "smile"), "angry": ("angry", "angry", "frown"), "bite": ("line", "idle", "open"),
        "confused": ("idle", "dot", "flat"), "cry": ("cry", "cry", "frown"), "dizzy": ("x", "x", "wavy"),
        "eat": ("arc", "arc", "open"), "happy": ("arc", "arc", "open"), "held": ("big", "big", "o"),
        "love": ("heart", "heart", "open"), "meh": ("line", "line", "flat"), "mischief": ("line", "idle", "side"),
        "oops": ("big", "big", "o"), "party": ("arc", "arc", "open"), "sleepy": ("shut", "shut", "smile"),
        "sneeze": ("squint", "squint", "frown"), "star": ("star", "star", "open")}
CHEEK_LOW = {"eat", "happy", "party", "love", "star", "cry"}


def body(k, step, wag=0):
    g = [["."] * N for _ in range(N)]
    rows = k["art"] + [r.replace("L", k["leg"]) for r in (SHORT if k.get("short") else LEGS)[step]]
    for i, r in enumerate(rows):
        for x, ch in enumerate(r):
            g[k["top"] + i][x] = ch
    if wag and k.get("short"):  # 코기는 꼬리가 없어서 엉덩이가 씰룩
        for y in (17, 18, 19):
            g[y][:4] = g[y + 1][:4]
        g[17][3] = "B"; g[20][:4] = list("...B"); g[20][4] = "E"
    elif wag:  # 꼬리(0~3칸)가 한 칸 위로
        for y in range(14, 21):
            g[y][:4] = g[y + 1][:4]
    return g


def face(g, mood, col=0):
    l, r, m = FACE[mood]
    if mood == "eat" and col % 2:
        m = "chew"
    def stamp(rows, x0, y0):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    g[y0 + y][x0 + x] = ch
    low = 14 if mood in CHEEK_LOW else 13
    for x in (11, 20):
        if g[low][x] not in "B.":
            g[low][x] = "P"
    stamp(EYE[l], 11, 10); stamp(EYE[r], 17, 10); stamp(["NN"], 15, 13); stamp(MOUTH[m], 14, 14)
    if mood == "cry":
        for x in (12, 18):
            g[13][x] = g[14][x] = "Q"


def picture(g, k):
    pal = dict(k["pal"]); pal.update(MARKS)
    im = Image.new("RGBA", (N, N)); px = im.load()
    for y in range(N):
        for x in range(N):
            if g[y][x] != ".":
                px[x, y] = pal[g[y][x]] + (255,)
            elif any(0 <= x + a < N and 0 <= y + b < N and g[y + b][x + a] != "." for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (255, 255, 255, 255)
    return im


def frame(name, mood="idle", col=0, wag=None):
    k = DOGS[name]
    g = body(k, {0: 0, 1: 1, 2: 0, 3: 2, 4: 0}[col], (col // 2) % 2 if wag is None else wag)
    face(g, mood, col)
    if col in (2, 4):  # 걸음마다 한 칸 폴짝
        g = g[1:] + [["."] * N]
    return picture(g, k)


def strip(pics):
    s = Image.new("RGBA", (N * len(pics), N))
    for i, p in enumerate(pics):
        s.paste(p, (i * N, 0))
    return s


# 엎드려 자기: 앞발에 턱을 괴고. 12~23줄. 종류마다 한 장씩.
SLEEP = {
"시바": ["............BB.....BB", "..BBB......BDDB...BDDB", ".BDDDB.....BDIDBBBDIDB", ".BDWDB....BEDCDDDDDDDDB", ".BDWWBBBBBBEDDWDDDDWDDB",
        ".BBDDCCDDDBEDGGGDDGGGDB", ".BCDDDDDDDBEWWWWNNWWWWB", ".BDDDDDDDDBEWWWNWWNWWWB", ".BEDDDDDDDDBEWWWNNWWWB",
        ".BEEDDDDDDDDBBBBBBBBB", "..BEEEDDDWWWWBDDWWWWB", "...BBBBBBBBBBBBBBBBB"],
"웰시코기": ["...........BBB.....BBB", "...........BDDB...BDDB", "...........BDIDB.BDIDB", "...........BDIIBBBIIDB", "....BBBBBBBEDDDWWDDDDB",
        "..BBCCDDDDBEDDDWWDDDDDB", ".BCDDDDDDDBEDGGGWWGGGDB", ".BDDDDDDDDBEDWWWNNWWWDB", ".BEDDDDDDDDBWWWNWWNWWB",
        ".BEEDDDDDWWWBBBNNBBBB", "..BEEEDDWWWWWBWWWWWWB", "...BBBBBBBBBBBBBBBBB"],
"비글": ["", "............BBBBBBBB", "..BB......BBDDDWWDDDBB", ".BWWB....BXXBDDWWDDDBXB", ".BWKBBBBBBXXXBDWWDDDBXXB",
       "..BKKKKKKBXXXBGGGDGGGXXB", ".BKKKKKKKBYXXBWWNNWWDBXB", ".BKKKKKKDBYYXBWNWWNWWBYB", ".BDKKKKDDDBYBWWWNNWWWBB",
       ".BEDDDDDDDDBBBBBBBBBB", "..BEEEDDDWWWWBDDWWWWB", "...BBBBBBBBBBBBBBBBB"],
"푸들": [".............BBBBBB", "............BCCDDCDB", ".BBB.......BCDDCDDDDB", "BCDDB....BBBDDDDDCDDBBB", "BDDDBBBBBXXXBDCDDDDDBXXB",
       ".BEBCDDCBXXXXBGGGDGGGXXB", ".BCDDCDDBYXXXBDDNNDDDXXB", ".BDDCDDDBYXXXBWNWWNWWBXB", ".BEDDDDCDBYYBBWWNNWWWBB",
       ".BEEDCDDDDBBBBBBBBBBB", "..BEEEDDDCDCDBDDCDCDB", "...BBBBBBBBBBBBBBBBB"],
"리트리버": ["", "............BBBBBBBB", "..........BBCCDDDDDDBB", "BBB......BXXBCDDDDDDBXB", "BDDBBBBBBXXXBDDDDDDDBXXB",
        "BDDDCCDDBXXXBGGGDDGGGXXB", ".BCDDDDDBYXXBDDDNNDDDBXB", ".BDDDDDDBYYXBWWNWWNWWBYB", ".BEDDDDDDBYBDWWWNNWWWBB",
        ".BEEDDDDDDDBBBBBBBBBB", "..BEEEDDDDDDDBDDDDDDB", "...BBBBBBBBBBBBBBBBB"],
"바둑이": ["", "............BBBBBBBB", "..BB......BBXXXDDDDDBB", ".BDDB....BXXBXXXDDDDBDB", ".BDEBBBBBXXXBXXXDDDDBDDB",
       "..BDDDDDBXXXBGGGXDGGGDDB", ".BDDXXXDBYXXBXXXNNDDDBDB", ".BDXXXXXBYYXBDDNDDNDDBEB", ".BEDXXXDDBYBDDDDNNDDDBB",
       ".BEEDDDDDDDBBBBBBBBBB", "..BEEEDDDDDDDBDDDDDDB", "...BBBBBBBBBBBBBBBBB"],
}


def sleep(name):
    g = [["."] * N for _ in range(N)]
    for y, row in enumerate(SLEEP[name]):
        for x, ch in enumerate(row):
            g[12 + y][x] = ch
    return picture(g, DOGS[name])


def flip(p):
    return p.transpose(Image.FLIP_LEFT_RIGHT)


def sheets(name):
    """{'' | '_표정' | '_동작': 그림}"""
    out = {"": strip([frame(name, "idle", c) for c in range(5)])}
    for mood in FACE:
        if mood != "idle":
            out["_" + mood] = strip([frame(name, mood, c) for c in range(5)])
    out["_sleep"] = sleep(name)
    # 꼬리 살랑살랑 (계속 되풀이)
    out["_wag"] = strip([frame(name, "happy", 0, w) for w in (0, 1)])
    # 꼬리잡기: 이쪽저쪽 뱅글뱅글 돌다가 어질
    a, up, b = frame(name, "star", 1, 1), frame(name, "star", 2, 0), frame(name, "star", 3, 1)
    turn = [a, up, flip(b), flip(up)]
    out["_chase"] = strip(turn * 4 + [frame(name, "dizzy", 0, w) for w in (0, 0, 1, 0)])
    return out


SPEC = {"zoom": 3, "credit": "Puppy, drawn for 뭉치 (2026-12)",
        "wear": {"head": [13, 6], "head_w": 14, "eyes": [[12.5, 11.5], [18.5, 11.5]], "neck": [13, 16], "neck_w": 13},
        "poses": {"sleepy": "sleep"}, "lift": [0, 0, 1, 0, 1], "shift": [0, 0, 1, 0, 1],
        "acts": ["wag", "chase"], "loops": ["wag"]}
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for name in DOGS:
        root = NAME if name == FIRST else f"{NAME}@{name}"
        for tail, im in sheets(name).items():
            im.save(os.path.join(OUT, root + tail + ".png")); n += 1
    json.dump(SPEC, open(os.path.join(OUT, NAME + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("made", n)
