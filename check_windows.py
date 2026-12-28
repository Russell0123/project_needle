"""Read-only dependency inventory. No installers, GUI, or external commands."""

import importlib
import os
import shutil
import sys
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError


def probe(name, modules, package=None):
    try:
        for module in modules:
            importlib.import_module(module)
    except Exception as exc:
        print(name, "unavailable:", exc)
        return False
    try:
        print(name, version(package) if package else "import OK")
    except PackageNotFoundError:
        print(name, "import OK, version unknown")
    return True


if __name__ == "__main__":
    print("Interpreter:", sys.executable, sys.version.split()[0])
    tk = probe("Tk", ["tkinter"])
    pillow = probe(
        "Pillow",
        [
            "PIL." + m
            for m in ("Image", "ImageTk", "ImageOps", "ImageDraw", "ImageFont")
        ],
        "Pillow",
    )
    pe = probe("pyembroidery", ["pyembroidery"], "pyembroidery")
    cli = os.environ.get("INKSTITCH_CLI") or "inkstitch"
    path = shutil.which(cli)
    print("Ink/Stitch CLI:", path or "not found: " + cli)
    print("Desktop imports:", "OK" if tk else "missing")
    print("Studio imports:", "OK" if tk and pillow else "missing")
    print(
        "Recompute dependencies:",
        "detected" if tk and pillow and pe and path else "incomplete",
    )
    print("No GUI or CLI launched. Check versions against WINDOWS.md.")
    if os.name == "nt":
        base = os.getenv("APPDATA")
        if base:
            ext = Path(base) / "inkscape" / "extensions"
            if ext.is_dir():
                for item in ext.rglob("inkstitch.exe"):
                    print("Candidate only:", item)
