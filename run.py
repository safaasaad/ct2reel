"""CT2Reel — من صورة مفراس إلى ريل ثلاثي الأبعاد بأمر واحد.

python run.py --input <DICOM folder | scan.nii.gz> --out work [--fast] [--mr] [--cpu]
              [--blender "D:\\blender\\blender.exe"] [--frames 300] [--samples 48] [--preview]
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="CT/MR scan → segmented 3D anatomy → vertical reel")
    ap.add_argument("--input", "-i", required=True, help="مجلد DICOM أو ملف .nii/.nii.gz")
    ap.add_argument("--out", "-o", default="work", help="مجلد العمل والنتائج")
    ap.add_argument("--fast", action="store_true", help="نموذج 3mm أسرع (مناسب للمعالج)")
    ap.add_argument("--mr", action="store_true", help="صورة رنين MRI بدل المفراس")
    ap.add_argument("--cpu", action="store_true", help="إجبار التشغيل على المعالج")
    ap.add_argument("--full", action="store_true", help="النموذج الكامل حتى على المعالج (بطيء جداً)")
    ap.add_argument("--blender", default=None, help="مسار blender.exe")
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--preview", action="store_true", help="رندر سريع بنصف الدقة للتجربة")
    ap.add_argument("--captions", default=str(ROOT / "config" / "captions.json"))
    ap.add_argument("--font", default=str(ROOT / "assets" / "fonts" / "Cairo.ttf"))
    ap.add_argument("--name", default="reel.mp4")
    a = ap.parse_args()

    from ct2reel import ct_slice, meshes, music, overlay, render, segment

    work = Path(a.out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    print("1/6  تجهيز الصورة")
    scan = segment.to_nifti(a.input, work)
    print("2/6  تقطيع الأعضاء بـ TotalSegmentator")
    seg = segment.segment(scan, work, fast=a.fast, mr=a.mr, device="cpu" if a.cpu else "gpu", full=a.full)
    print("3/6  بناء النماذج ثلاثية الأبعاد")
    meta = meshes.build(seg, work / "meshes", mr=a.mr)
    if not meta["structures"]:
        raise SystemExit("ما انلگى أي تركيب تشريحي بالصورة")
    print(f"     {len(meta['structures'])} تركيب")
    sl = ct_slice.build(scan, seg, work / "ct_slice.png", mr=a.mr)
    print("4/6  الرندر بـ Blender")
    frames = render.render(render.find_blender(a.blender), work / "meshes", work / "ct_slice.png",
                           work / "frames", n=a.frames, fps=a.fps, samples=16 if a.preview else a.samples,
                           res=50 if a.preview else 100, save_blend=work / "scene.blend")
    print("5/6  الموسيقى")
    wav = music.make(work / "music.wav", T=a.frames / a.fps)
    print("6/6  الكتابة العربية والترميز")
    if a.preview:
        _upscale_preview(frames, a.frames)
    out = overlay.compose(frames, a.frames, a.fps, Path(a.font), Path(a.captions), meta, wav, work / a.name)
    print(f"\n✔ تم: {out}   ({time.time() - t0:.0f} ثانية)")


def _upscale_preview(frames: Path, n: int):
    from PIL import Image
    for i in range(1, n + 1):
        p = frames / f"f_{i:04d}.png"
        im = Image.open(p)
        if im.size != (1080, 1920):
            im.resize((1080, 1920), Image.BILINEAR).save(p)


if __name__ == "__main__":
    main()
