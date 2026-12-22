"""Take a friend out of the next update but keep everything of theirs, to bring them back one day.

    python dev/retire_friend.py 개구리          pictures -> dev/archive/개구리/skins/, out of the mod, out of old installs
    python dev/retire_friend.py --back 개구리   the pictures back in dev/next/skins (then run make_mod_skins.py)

It only touches the repository (dev/next, setup/install.ps1), never the pet running on this computer. The moves in
desktop_pet.pyw stay as they are: with no pictures they are never used. What is written by hand elsewhere
(installer, README...) is listed in dev/archive/README.md."""
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "setup"))
import packs
SKINS = os.path.join(REPO, "dev", "next", "skins")
MOD = os.path.join(REPO, "dev", "next", "mod", "hooks", "skins.ts")
INSTALL = os.path.join(REPO, "setup", "install.ps1")
LIST = re.compile(r"'\^\(([^)]*)\)\(\[@_\]")  # the friends install.ps1 clears out of an older 뭉치


def read(path):
    with open(path, encoding="utf-8", newline="") as f:  # (the byte order mark and the line ends stay)
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def move(name, src, dst):
    own = re.compile(rf"^{re.escape(name)}([@_].*)?\.(png|json)$")
    files = [f for f in os.listdir(src) if own.match(f)] if os.path.isdir(src) else []
    if name + ".png" not in files:
        sys.exit(f"{name}: {src} 에 그림이 없어요")
    os.makedirs(dst, exist_ok=True)
    for f in files:
        shutil.move(os.path.join(src, f), os.path.join(dst, f))
    return len(files)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    name, back = args[0], "--back" in sys.argv
    kept = os.path.join(REPO, "dev", "archive", name, "skins")
    if os.path.isdir(SKINS):  # the pictures are packed there, one file per friend (setup/packs.py)
        packs.unpack(SKINS, SKINS)
    n = move(name, kept, SKINS) if back else move(name, SKINS, kept)
    for f in os.listdir(SKINS):
        if f.endswith(".zip"):
            os.remove(os.path.join(SKINS, f))
    packs.pack(SKINS, SKINS)
    for f in os.listdir(SKINS):
        if packs.is_picture(f):
            os.remove(os.path.join(SKINS, f))
    text = read(INSTALL)
    gone = LIST.search(text).group(1).split("|")
    gone = [g for g in gone if g != name] + ([] if back else [name])
    write(INSTALL, LIST.sub(lambda m: "'^(" + "|".join(gone) + ")([@_]", text, count=1))
    if not back:
        text = read(MOD)
        at = text.index("> = {") + 4
        skins, end = json.JSONDecoder().raw_decode(text[at:])
        skins = {k: v for k, v in skins.items() if k.split("@")[0] != name}
        write(MOD, text[:at] + json.dumps(skins, ensure_ascii=False) + text[at + end:])
    print(f"{name}: 그림 {n}개를 {'되돌렸어요' if back else 'dev/archive 로 옮겼어요'}")


if __name__ == "__main__":
    main()
