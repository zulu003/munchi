"""A board of the bunny's fitted clothes: every outfit on its walk and its moves. python bunny_wear_board.py <fit folder> <out.png>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bunny_skins as M
FIT, OUT = sys.argv[1], sys.argv[2]
SK = os.path.expanduser("~/.claude/pixel-pet/skins")
N, P, Z = 25, 12, 4
walk = Image.open(os.path.join(SK, "토끼.png")).convert("RGBA")
acts = {a: M.sheet(M.act_frames(a)) for a in M.ACTS}
STARTS = {"groom": 5, "cover": 23, "carrot": 41}
COLS = [("걷기", None, 0), ("깡충", None, 2), ("세수", "groom", 6), ("귀 할짝", "groom", 13),
        ("눈 가리기", "cover", 4), ("빼꼼", "cover", 14), ("당근", "carrot", 6)]
outfits = sorted(f[5:-4] for f in os.listdir(FIT) if f.startswith("토끼_옷_"))
C = N + 2 * P
CW, CH = 34 * Z, 40 * Z
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
board = Image.new("RGBA", (120 + CW * len(COLS), 40 + CH * len(outfits)), (218, 230, 214, 255))
d = ImageDraw.Draw(board)
for j, (name, _, _) in enumerate(COLS):
    d.text((120 + j * CW + 20, 6), name, font=font, fill=(70, 60, 90))
for i, key in enumerate(outfits):
    sheet = Image.open(os.path.join(FIT, f"토끼_옷_{key}.png")).convert("RGBA")
    d.text((10, 40 + i * CH + CH // 2 - 12), key, font=font, fill=(70, 60, 90))
    for j, (_, act, k) in enumerate(COLS):
        body = (walk.crop((k * N, 0, k * N + N, N)) if act is None else acts[act].crop((k * N, 0, k * N + N, N)))
        col = k if act is None else STARTS[act] + k
        cell = Image.new("RGBA", (C, C))
        cell.alpha_composite(body, (P, P))
        for layer in (0, 1):
            cell.alpha_composite(sheet.crop((col * C, layer * C, col * C + C, layer * C + C)))
        cell = cell.crop((P - 4, P - 8, P + N + 5, P + N + 2)).resize(((N + 9) * Z, (N + 10) * Z), Image.NEAREST)
        board.alpha_composite(cell, (120 + j * CW, 40 + i * CH))
board.save(OUT)
print("saved", OUT)


def gif(path, keys=("겨울", "똑똑이", "마녀", "왕실")):
    """The outfits on the bunny as it walks, washes its face, hides behind its ears and eats its carrot."""
    seq = [(None, k) for k in (1, 2, 3, 4) * 2] + [("groom", k) for k in range(18)] + \
          [(None, 0)] * 3 + [("cover", k) for k in range(18)] + [(None, 0)] * 3 + [("carrot", k) for k in range(18)]
    sheets = {k: Image.open(os.path.join(FIT, f"토끼_옷_{k}.png")).convert("RGBA") for k in keys}
    W = (N + 10) * Z
    frames = []
    for act, k in seq:
        im = Image.new("RGBA", (W * len(keys), (N + 12) * Z + 34), (218, 230, 214, 255))
        dd = ImageDraw.Draw(im)
        for i, key in enumerate(keys):
            body = walk.crop((k * N, 0, k * N + N, N)) if act is None else acts[act].crop((k * N, 0, k * N + N, N))
            col = k if act is None else STARTS[act] + k
            cell = Image.new("RGBA", (C, C))
            cell.alpha_composite(body, (P, P))
            for layer in (0, 1):
                cell.alpha_composite(sheets[key].crop((col * C, layer * C, col * C + C, layer * C + C)))
            cell = cell.crop((P - 4, P - 9, P + N + 6, P + N + 2)).resize(((N + 10) * Z, (N + 11) * Z), Image.NEAREST)
            im.alpha_composite(cell, (i * W, 34))
            dd.text((i * W + 50, 4), key, font=font, fill=(70, 60, 90))
        frames.append(im.convert("P", palette=Image.ADAPTIVE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=140, loop=0)


if len(sys.argv) > 3:
    gif(sys.argv[3])
