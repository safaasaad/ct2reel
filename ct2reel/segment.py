"""Step 1 – segment a CT/MR scan with TotalSegmentator.

Accepts a DICOM folder, .nii or .nii.gz. Writes:
  <work>/scan.nii.gz   the volume (DICOM is converted; NIfTI carries no patient name/ID)
  <work>/seg.nii.gz    one multi-label map
"""
import os
import shutil
from pathlib import Path


def to_nifti(src: str, work: Path) -> Path:
    out = work / "scan.nii.gz"
    if out.exists():
        return out
    src_p = Path(src)
    if src_p.is_dir():
        import dicom2nifti
        import dicom2nifti.settings as s
        s.disable_validate_slice_increment()
        tmp = work / "_dicom"
        tmp.mkdir(exist_ok=True)
        dicom2nifti.convert_directory(str(src_p), str(tmp), compression=True, reorient=True)
        vols = sorted(tmp.glob("*.nii.gz"), key=lambda p: p.stat().st_size, reverse=True)
        if not vols:
            raise SystemExit("لم يتم العثور على سلسلة DICOM صالحة داخل المجلد")
        shutil.move(str(vols[0]), out)  # largest series = the main volume
        shutil.rmtree(tmp, ignore_errors=True)
    elif src_p.suffix in (".nii", ".gz"):
        shutil.copy(src_p, out)
    else:
        raise SystemExit("الإدخال لازم يكون مجلد DICOM أو ملف .nii / .nii.gz")
    return out


def segment(scan: Path, work: Path, fast=False, mr=False, device="gpu", full=False) -> Path:
    seg = work / "seg.nii.gz"
    if seg.exists():
        return seg
    from totalsegmentator.python_api import totalsegmentator
    if device == "gpu":
        try:
            import torch
            if not torch.cuda.is_available():
                print("! لا يوجد كرت شاشة CUDA — التشغيل على المعالج (أبطأ). يُنصح بـ --fast")
                device = "cpu"
        except Exception:
            device = "cpu"
    if device == "cpu" and not fast and not full:
        print("! على المعالج: تفعيل --fast تلقائياً (استخدم --full للنموذج الكامل)")
        fast = True
    task = "total_mr" if mr else "total"
    print(f"• TotalSegmentator  task={task}  fast={fast}  device={device}")
    totalsegmentator(str(scan), str(seg), ml=True, fast=fast, task=task, device=device,
                     nr_thr_saving=1, quiet=True)
    return seg
