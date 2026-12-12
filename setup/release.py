"""Publish a new version of the pet: everyone's pet picks it up by itself within a few hours.

    python setup/release.py "무엇이 바뀌었는지 한 줄"          (1.0.3 -> 1.0.4)
    python setup/release.py "큰 변화" --version 1.1.0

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


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"):
        sys.exit(__doc__)
    notes = args[0]
    with open(os.path.join(REPO, "version.json"), encoding="utf-8") as f:
        before = json.load(f)
    old = before["version"]
    if "--version" in args:
        version = args[args.index("--version") + 1]
    else:
        major, minor, patch = (int(x) for x in old.split("."))
        version = f"{major}.{minor}.{patch + 1}"

    # 1. the pet as it runs here
    desk = os.path.join(REPO, "desktop")
    shutil.copyfile(os.path.join(LIVE_PET, PET_FILE), os.path.join(desk, PET_FILE))
    shutil.copyfile(os.path.join(LIVE_PET, "bear.ico"), os.path.join(desk, "bear.ico"))
    shutil.rmtree(os.path.join(desk, "skins"))
    shutil.copytree(os.path.join(LIVE_PET, "skins"), os.path.join(desk, "skins"))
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
    remove = sorted((set(before.get("remove", [])) | set(before.get("files", {}))) - set(files))
    with open(os.path.join(REPO, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"version": version, "notes": notes, "files": files, "remove": remove}, f,
                  ensure_ascii=False, indent=1)

    # 4. publish
    subprocess.run(["git", "add", "-A"], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"v{version}: {notes}"], cwd=REPO, check=True)
    subprocess.run(["git", "push", "-q"], cwd=REPO, check=True)
    print(f"v{old} -> v{version} 올렸어요: {notes}")

    # 5. the installer (Munchi-Setup.exe) on the release page: the README's download button points at the latest one
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    exe = build.main()
    gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
    subprocess.run([gh, "release", "create", f"v{version}", exe, "--title", f"뭉치 {version}", "--notes", notes,
                    "--latest"], cwd=REPO, check=True)
    print("설치 프로그램도 올렸어요")


if __name__ == "__main__":
    main()
