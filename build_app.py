"""Builds the standalone Windows version of the game.

    python build_app.py

The result is ``dist/ReuinionGCETTB.exe``: one file that runs on any
Windows machine without Python being installed. The high score and the sound
effects are stored in ``%APPDATA%/ReuinionGCETTB``.

Options:

    --onedir     build a folder instead of a single file (starts faster)
    --clean      remove the build folders first
"""

import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(ROOT, "ReuinionGCETTB.ico")
NAME = "ReuinionGCETTB"


def build_icon():
    """Make the Windows icon from the bird sprite."""
    maker = os.path.join(ROOT, "tools", "make_icon.py")
    subprocess.run([sys.executable, maker], check=True, cwd=ROOT)


def build(onefile=True, clean=False):
    """Run PyInstaller and return the path of the built executable."""
    from PyInstaller.__main__ import run

    args = [
        os.path.join(ROOT, "main.py"),
        "--noconfirm",
        "--name",
        NAME,
        "--windowed",
        "--add-data",
        os.path.join(ROOT, "assets") + ";assets",
        "--collect-all",
        "pygame",
        "--distpath",
        os.path.join(ROOT, "dist"),
        "--workpath",
        os.path.join(ROOT, "build"),
        "--specpath",
        os.path.join(ROOT, "build"),
    ]

    if onefile:
        args.append("--onefile")
    else:
        args.append("--onedir")

    if clean:
        args.append("--clean")
        for folder in ("build", "dist"):
            path = os.path.join(ROOT, folder)
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)

    if os.path.exists(ICON):
        args.extend(["--icon", ICON])
    else:
        print("no icon found, building without one")

    os.chdir(ROOT)
    run(args)

    if onefile:
        return os.path.join(ROOT, "dist", NAME + ".exe")
    return os.path.join(ROOT, "dist", NAME, NAME + ".exe")


def make_zip(executable):
    """Pack the standalone executable into a portable Windows zip."""
    zip_path = os.path.splitext(executable)[0] + "-win64.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(executable, arcname=os.path.basename(executable))
    return zip_path


def main():
    args = sys.argv[1:]
    onefile = "--onedir" not in args
    clean = "--clean" in args

    build_icon()
    target = build(onefile=onefile, clean=clean)

    if os.path.exists(target):
        size = os.path.getsize(target) / (1024 * 1024)
        print(f"built {target}  ({size:.1f} MB)")
        if onefile:
            zip_path = make_zip(target)
            print(f"packed {zip_path}")
    else:
        print("build failed -", target, "was not created")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
