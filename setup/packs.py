"""The friends' pictures travel as one file per friend (곰돌이.zip: everything named 곰돌이.*, 곰돌이_*, 곰돌이@*).
The pet unpacks them when it starts (unpack_skins in desktop_pet.pyw), so on a computer they are loose files as always.

    python setup/packs.py                     unpack desktop/skins/*.zip right there, for the picture scripts in dev/
                                              (the loose files are in .gitignore)
    python setup/packs.py <from> <to>         unpack every pack in one folder into another

release.py packs them: work on the loose pictures in ~/.claude/pixel-pet/skins, never on a pack.
"""
import os
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def friend_of(name):
    return name.split("@")[0].split("_")[0].split(".")[0]


def is_picture(name):
    return name.lower().endswith((".png", ".json"))


def pack(src, dst):
    """One zip per friend from the loose pictures in src. The same pictures always give the same bytes
    (no compression, a fixed date), so a friend who did not change is not downloaded again."""
    friends = {}
    for name in sorted(os.listdir(src)):
        if is_picture(name):
            friends.setdefault(friend_of(name), []).append(name)
    os.makedirs(dst, exist_ok=True)
    for friend, names in friends.items():
        with zipfile.ZipFile(os.path.join(dst, friend + ".zip"), "w", zipfile.ZIP_STORED) as z:
            for name in names:
                info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                info.create_system = 0
                with open(os.path.join(src, name), "rb") as f:
                    z.writestr(info, f.read())
    return friends


def names_in(folder):
    """Every picture in a skins folder, loose or packed."""
    found = set()
    for name in os.listdir(folder) if os.path.isdir(folder) else []:
        if name.endswith(".zip"):
            with zipfile.ZipFile(os.path.join(folder, name)) as z:
                found |= set(z.namelist())
        elif is_picture(name):
            found.add(name)
    return found


def unpack(src, dst):
    os.makedirs(dst, exist_ok=True)
    n = 0
    for name in sorted(os.listdir(src)):
        if name.endswith(".zip"):
            with zipfile.ZipFile(os.path.join(src, name)) as z:
                for member in z.namelist():
                    with open(os.path.join(dst, os.path.basename(member)), "wb") as f:
                        f.write(z.read(member))
                    n += 1
    return n


if __name__ == "__main__":
    if len(sys.argv) not in (1, 3) or "-h" in sys.argv or "--help" in sys.argv:
        sys.exit(__doc__)
    here = os.path.join(REPO, "desktop", "skins")
    a, b = sys.argv[1:] or (here, here)
    print(f"그림 {unpack(a, b)}개를 풀었어요: {b}")
