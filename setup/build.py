"""Build Munchi-Setup.exe: the pet's files (desktop, mod, install scripts) packed inside a small
Windows program made with the C# compiler every Windows 10/11 already has. No downloads.

    python setup/build.py            -> setup/dist/Munchi-Setup.exe
"""
import io
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "dist")
CSC = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), r"Microsoft.NET\Framework64\v4.0.30319\csc.exe")
WPF = os.path.join(os.path.dirname(CSC), "WPF")


def payload(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for top in ("desktop", "mod"):
            for root, _, names in os.walk(os.path.join(REPO, top)):
                if "__pycache__" in root:
                    continue
                if os.path.basename(root) == "skins" and any(n.endswith(".zip") for n in names):
                    continue  # the friends' packs: below, unpacked (the installer shows some of the pictures)
                for name in sorted(names):
                    full = os.path.join(root, name)
                    z.write(full, os.path.relpath(full, REPO).replace(os.sep, "/"))
        skins = os.path.join(REPO, "desktop", "skins")
        for name in sorted(os.listdir(skins)):
            if name.endswith(".zip"):
                with zipfile.ZipFile(os.path.join(skins, name)) as pack:
                    for member in pack.namelist():
                        z.writestr("desktop/skins/" + member, pack.read(member))
        for name in ("install.ps1", "uninstall.ps1"):
            z.write(os.path.join(HERE, name), name)


def main():
    os.makedirs(OUT, exist_ok=True)
    zpath = os.path.join(OUT, "payload.zip")
    payload(zpath)
    exe = os.path.join(OUT, "Munchi-Setup.exe")
    refs = ["System.dll", "System.Core.dll", "System.Xaml.dll", "System.IO.Compression.dll",
            os.path.join(WPF, "WindowsBase.dll"), os.path.join(WPF, "PresentationCore.dll"),
            os.path.join(WPF, "PresentationFramework.dll"), os.path.join(WPF, "UIAutomationProvider.dll"), os.path.join(WPF, "UIAutomationTypes.dll")]
    cmd = [CSC, "/nologo", "/target:winexe", "/optimize+", "/codepage:65001", f"/out:{exe}",
           f"/win32icon:{os.path.join(REPO, 'desktop', 'bear.ico')}", f"/win32manifest:{os.path.join(HERE, 'app.manifest')}",
           f"/resource:{zpath},payload.zip"] + [f"/reference:{r}" for r in refs] + [os.path.join(HERE, "Setup.cs")]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="cp949", errors="replace")
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    os.remove(zpath)
    print(exe, os.path.getsize(exe) // 1024, "KB")
    return exe


if __name__ == "__main__":
    main()
