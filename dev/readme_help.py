"""The help card picture of the README (docs/help.png), drawn by the pet's own show_help, without a desktop behind it.

Runs on Linux too (Windows calls are stubbed), so no screenshot of anyone's desktop is needed:
  xvfb-run -a -s "-screen 0 1600x1100x24" python readme_help.py ../docs/help.png
Needs tkinter, ImageMagick's import, and a font answering to "Malgun Gothic" (a fontconfig alias to Noto Sans CJK KR will do).
"""
import ctypes, os, subprocess, sys
import tkinter as tk
from unittest.mock import MagicMock

if sys.platform != "win32":
    ctypes.windll, ctypes.WINFUNCTYPE, ctypes.WinError = MagicMock(), MagicMock(), OSError
    sys.modules["winreg"] = sys.modules["winsound"] = MagicMock()
PET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "desktop", "desktop_pet.pyw")
OUT = sys.argv[1] if len(sys.argv) > 1 else "help.png"
TAB = sys.argv[2] if len(sys.argv) > 2 else "대화"
src = open(PET, encoding="utf-8-sig").read()
src = src.replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', "if False:")
g = {"__name__": "readme_help", "__file__": PET}
exec(compile(src, "pet", "exec"), g)
g["load_settings"] = lambda *a: {"help_seen": g["VERSION"]}  # no NEW marks
g["save_settings"] = lambda **k: None
g["take_keyboard"] = lambda *a: None

root = tk.Tk()
root.tk.call("tk", "scaling", 2.0)
root.option_add("*Entry.highlightThickness", 0)
root.geometry("200x100+1390+980")


class Owner:  # just enough of a Pet for the card
    friend_of, claude_here, hotkey, help_card = None, True, "ctrl+alt+space", None
    x, y, W, H = 600, 1000, 60, 60
    def where(self): return 0, 0, 1600, 1100
    def close_help(self): pass
    def close_help_if_unfocused(self): pass
    def set_local(self, *a): pass


owner = Owner()
owner.root = root
root.update()
root.event_generate("<Motion>", warp=True, x=100, y=50)  # the pointer away from the card: no line lit up
root.update()
g["Pet"].show_help(owner, TAB)


def shoot():
    c = owner.help_card
    box = f"{c.winfo_width()}x{c.winfo_height()}+{c.winfo_rootx()}+{c.winfo_rooty()}"
    subprocess.run(["import", "-window", "root", "-crop", box, "+repage", OUT], check=True)
    root.destroy()


root.after(1500, shoot)
root.mainloop()
