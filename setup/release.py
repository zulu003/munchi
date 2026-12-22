"""Publish a new version of the pet: everyone's pet picks it up by itself within a few hours.

Changes are saved first and published together, when the person asks for an update:

    python setup/release.py --save "무엇이 바뀌었는지 한 줄"   save it for the next update (nobody gets it yet)
    python setup/release.py --list                             what the next update will carry
    python setup/release.py                                    publish everything saved (1.0.3 -> 1.0.4)
    python setup/release.py "한 줄 더"                          the same, with one more line
    python setup/release.py --version 2.0.0                    a big one
    (dev/next/version, if there, names the next version; otherwise the middle number goes up: 1.1.53 -> 1.2.0,
     and with --fix only the last: 1.1.53 -> 1.1.54)

--save keeps a copy of the pet as it runs here in dev/next/ (pets never download that folder),
so the work is in the repository even before it goes out: on another computer, copy dev/next/
back into ~/.claude before going on (the pictures: python setup/packs.py dev/next/skins ~/.claude/pixel-pet/skins).

It copies the pet as it runs on this computer (~/.claude/pixel-pet and ~/.claude/mods/pixel-pet)
into this folder, writes the new version into the pet, lists every file with its checksum in
version.json (what the pets download and check), then commits and pushes.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packs

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
LIVE_PET = os.path.join(HOME, ".claude", "pixel-pet")
LIVE_MOD = os.path.join(HOME, ".claude", "mods", "pixel-pet")
PET_FILE = "desktop_pet.pyw"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def set_version(path, version):
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    text, n = re.subn(r'^VERSION = "[^"]*"', f'VERSION = "{version}"', text, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"VERSION line not found in {path}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


NEXT = os.path.join(REPO, "dev", "next")
NEXT_NOTES = os.path.join(NEXT, "notes.md")


def check_live_pet():
    """The pictures go out packed (packs.py), so the pet that goes out must know how to unpack them."""
    with open(os.path.join(LIVE_PET, PET_FILE), encoding="utf-8-sig") as f:
        text = f.read()
    if "def unpack_skins(" not in text or "\n        unpack_skins()\n" not in text:
        sys.exit("실제 펫(~/.claude/pixel-pet/desktop_pet.pyw)에 그림 묶음을 푸는 코드(unpack_skins)가 없어요. "
                 "저장소의 dev/next/desktop_pet.pyw에 있는 unpack_skins, UNPACKED_FILE, 맨 아래의 호출을 실제 펫에 먼저 옮겨 주세요.")


def saved_notes():
    if not os.path.exists(NEXT_NOTES):
        return []
    with open(NEXT_NOTES, encoding="utf-8") as f:
        return [l[2:].strip() for l in f if l.startswith("- ")]


def save(note):
    """Keep this change for the next update: a note, and a copy of the running pet in dev/next/."""
    check_live_pet()
    os.makedirs(NEXT, exist_ok=True)
    shutil.copyfile(os.path.join(LIVE_PET, PET_FILE), os.path.join(NEXT, PET_FILE))
    if os.path.isdir(os.path.join(NEXT, "skins")):
        shutil.rmtree(os.path.join(NEXT, "skins"))
    packs.pack(os.path.join(LIVE_PET, "skins"), os.path.join(NEXT, "skins"))
    mod = os.path.join(REPO, "mod", "pixel-pet")
    for root, _, files in os.walk(mod):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), mod)
            live = os.path.join(LIVE_MOD, rel)
            if os.path.exists(live):
                os.makedirs(os.path.dirname(os.path.join(NEXT, "mod", rel)), exist_ok=True)
                shutil.copyfile(live, os.path.join(NEXT, "mod", rel))
    notes = saved_notes() + ([note] if note else [])
    with open(NEXT_NOTES, "w", encoding="utf-8") as f:
        f.write("# 다음 업데이트에 들어갈 것\n\n" + "".join(f"- {n}\n" for n in notes))
    subprocess.run(["git", "add", "-A", NEXT], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"다음 업데이트에 모아 둠: {note or '파일만'}"], cwd=REPO, check=True)
    subprocess.run(["git", "push", "-q"], cwd=REPO, check=True)
    print(f"모아 뒀어요 ({len(notes)}가지). 아직 아무에게도 안 갔어요.")


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        sys.exit(__doc__)
    if "--save" in args:
        i = args.index("--save")
        return save(args[i + 1] if i + 1 < len(args) else "")
    if "--list" in args:
        notes = saved_notes()
        print(f"다음 업데이트 ({len(notes)}가지):" if notes else "모아 둔 게 없어요.")
        for n in notes:
            print(" -", n)
        return
    check_live_pet()
    extra = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--version")]
    lines = saved_notes() + extra
    if not lines:
        sys.exit("올릴 내용이 없어요. 먼저 --save \"메모\"로 모아 두거나 한 줄을 적어 주세요.")
    notes = lines[0] if len(lines) == 1 else "\n".join(f"- {l}" for l in lines)
    title = lines[0] if len(lines) == 1 else f"{len(lines)}가지가 바뀌었어요"
    with open(os.path.join(REPO, "version.json"), encoding="utf-8") as f:
        before = json.load(f)
    old = before["version"]
    planned = os.path.join(NEXT, "version")  # a version name decided ahead (dev/next/version)
    if "--version" in args:
        version = args[args.index("--version") + 1]
    elif os.path.exists(planned):
        version = open(planned, encoding="utf-8").read().strip()
    else:  # a bundle is a middle update (1.1.53 -> 1.2.0); --fix is a small one (1.1.53 -> 1.1.54)
        major, minor, patch = (int(x) for x in old.split("."))
        version = f"{major}.{minor}.{patch + 1}" if "--fix" in args else f"{major}.{minor + 1}.0"
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"버전 모양이 이상해요: {version}")

    # 1. the pet as it runs here
    desk = os.path.join(REPO, "desktop")
    shutil.copyfile(os.path.join(LIVE_PET, PET_FILE), os.path.join(desk, PET_FILE))
    shutil.copyfile(os.path.join(LIVE_PET, "bear.ico"), os.path.join(desk, "bear.ico"))
    had = packs.names_in(os.path.join(desk, "skins"))
    shutil.rmtree(os.path.join(desk, "skins"))
    packs.pack(os.path.join(LIVE_PET, "skins"), os.path.join(desk, "skins"))  # one file per friend
    mod = os.path.join(REPO, "mod", "pixel-pet")
    for root, _, files in os.walk(mod):  # the mod files the repository already carries
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), mod)
            live = os.path.join(LIVE_MOD, rel)
            if os.path.exists(live):
                shutil.copyfile(live, os.path.join(mod, rel))

    # 2. the version, here and in the running copy (so this computer does not "update" to itself)
    set_version(os.path.join(desk, PET_FILE), version)
    set_version(os.path.join(LIVE_PET, PET_FILE), version)
    compile(open(os.path.join(desk, PET_FILE), encoding="utf-8").read(), PET_FILE, "exec")

    # 3. what the pets download
    files = {}
    for top in ("desktop", "mod"):
        for root, _, names in os.walk(os.path.join(REPO, top)):
            for name in sorted(names):
                path = os.path.join(root, name)
                files[os.path.relpath(path, REPO).replace(os.sep, "/")] = sha(path)
    # files taken out: the pets delete them (the list grows, so a pet that skipped versions catches up)
    # a picture that is now inside a pack is not taken out: the pet has it as a loose file
    def loose(names):
        return {f"desktop/skins/{n}" for n in names}
    remove = sorted((set(before.get("remove", [])) | set(before.get("files", {})) | loose(had))
                    - set(files) - loose(packs.names_in(os.path.join(desk, "skins"))))
    with open(os.path.join(REPO, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"version": version, "notes": title, "changes": lines, "files": files, "remove": remove}, f,
                  ensure_ascii=False, indent=1)

    # 4. publish
    if os.path.isdir(NEXT):
        shutil.rmtree(NEXT)  # it is all in this version now
    subprocess.run(["git", "add", "-A"], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"v{version}: {title}\n\n{notes}"], cwd=REPO, check=True)
    subprocess.run(["git", "push", "-q"], cwd=REPO, check=True)
    print(f"v{old} -> v{version} 올렸어요:\n{notes}")

    # 5. the installer (Munchi-Setup.exe) on the release page: the README's download button points at the latest one
    import build
    exe = build.main()
    gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
    subprocess.run([gh, "release", "create", f"v{version}", exe, "--title", f"뭉치 {version}", "--notes", notes,
                    "--latest"], cwd=REPO, check=True)
    print("설치 프로그램도 올렸어요")


if __name__ == "__main__":
    main()
