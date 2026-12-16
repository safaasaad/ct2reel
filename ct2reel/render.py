"""Step 4 – run blender/scene.py in a background Blender process."""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCENE = Path(__file__).resolve().parent.parent / "blender" / "scene.py"


def find_blender(hint=None):
    if hint and Path(hint).exists():
        return hint
    env = os.environ.get("BLENDER")
    if env and Path(env).exists():
        return env
    exe = shutil.which("blender")
    if exe:
        return exe
    pats = [r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
            r"D:\blender*\blender.exe", r"D:\Blender*\blender.exe", r"C:\blender*\blender.exe",
            "/Applications/Blender.app/Contents/MacOS/Blender", "/usr/bin/blender", "/snap/bin/blender"]
    for p in pats:
        hits = sorted(glob.glob(p), reverse=True)
        if hits:
            return hits[0]
    raise SystemExit("ما لگيت Blender. مرره بـ --blender \"المسار\\blender.exe\" أو بمتغير البيئة BLENDER")


def render(blender, meshes: Path, slice_png: Path, frames: Path, n=300, fps=30, samples=48, res=100, save_blend=None):
    if frames.exists() and len(list(frames.glob("f_*.png"))) >= n:
        return frames
    cmd = [blender, "-b", "--factory-startup", "-P", str(SCENE), "--",
           "--meshes", str(meshes), "--slice", str(slice_png), "--out", str(frames),
           "--frames", str(n), "--fps", str(fps), "--samples", str(samples), "--res", str(res)]
    if save_blend:
        cmd += ["--save", str(save_blend)]
    print("• Blender:", blender)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace")
    for line in p.stdout:
        if "[ct2reel]" in line or "Error" in line or ("Fra:" in line and "Rendering 1 /" in line):
            sys.stdout.write("  " + line.split("|")[-1].strip() + "\n")
            sys.stdout.flush()
    if p.wait() != 0:
        raise SystemExit("Blender فشل بالرندر — شوف الرسائل فوق")
    return frames
