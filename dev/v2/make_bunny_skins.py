"""Writes the bunny's own moves into the pet's skins (drawn in bunny_sian.py):
토끼_groom.png (세수), 토끼_cover.png (귀로 눈 가리기), 토끼_carrot.png (당근 오물오물). 25x25 frames.
munchi-secret/v2/make_wear_fit.py 토끼 uses act_frames() too: where the bunny is in each frame and which dots are its ears
(they come out through any hat) and its paws and carrot (in front of any neckwear)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bunny_sian as b
from PIL import Image
N = b.N
SKINS = os.path.expanduser("~/.claude/pixel-pet/skins")
# act: (drawing, its moments, sat up a row from when to when)
ACTS = {
    # sit up, paws over the cheek by turns, then the ear down to the paws: lick, lick; a happy face at the end
    "groom": (b.groom, (2, 2, 4, 4, 6, 6, 8, 8, 10, 10, 12, 14, 16, 14, 16, 14, 16, 22), (2, 22)),
    # !, ears over the eyes (trembling), then one ear up for a peek: "…갔어?"
    "cover": (b.hide, (3, 3, 4, 5, 4, 5, 4, 5, 4, 5, 4, 5, 13, 13, 13, 13, 13, 13), (0, 0)),
    # its own carrot, nibbled from the tip, cheeks puffing; all gone and a happy face
    "carrot": (b.munch, (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 20), (2, 20)),
}


def crop(g):
    """Every picture is one 25x25 frame, the bunny where it stands when walking."""
    return [list(r[:N]) for r in g[:N]]


def drawn(fn, t, skip=()):
    saved = {k: getattr(b, k) for k in skip}
    try:
        for k in skip:
            setattr(b, k, lambda *a, **kw: None)
        r = fn(t)
    finally:
        for k, v in saved.items():
            setattr(b, k, v)
    g = crop(r[0])
    dx = r[1] if fn is b.hide else 0  # trembling
    return b.shear(g, [dx] * N) if dx else g, dx


def diff(g, h):
    return {(x, y) for y in range(N) for x in range(N) if g[y][x] != h[y][x]}


def act_frames(act):
    """[(grid, dx, dy, ear dots, paw-and-carrot dots)] for each frame of the move."""
    fn, moments, (s0, s1) = ACTS[act]
    out = []
    for t in moments:
        g, dx = drawn(fn, t)
        ears = diff(g, drawn(fn, t, ("ear",))[0])
        front = diff(g, drawn(fn, t, ("paw", "carrot"))[0])
        out.append((g, dx, 1 if s0 <= t < s1 else 0, ears, front))  # sitting up: the head a row lower (sit_up)
    return out


def sheet(frames):
    im = Image.new("RGBA", (N * len(frames), N))
    for i, f in enumerate(frames):
        im.alpha_composite(b.image(f[0]), (i * N, 0))
    return im


def main():
    for act in ACTS:
        sheet(act_frames(act)).save(os.path.join(SKINS, f"토끼_{act}.png"))
    print("written", ", ".join(ACTS))


if __name__ == "__main__":
    main()
