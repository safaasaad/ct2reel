"""Step 3 – a coronal slice image of the scan for the opening shot (+ its placement in mm, RAS)."""
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image


def build(scan: Path, seg: Path, out_png: Path, mr=False) -> dict:
    out_json = out_png.with_suffix(".json")
    if out_png.exists() and out_json.exists():
        return json.loads(out_json.read_text())
    im = nib.as_closest_canonical(nib.load(str(scan)))
    vol = np.asarray(im.dataobj).astype(np.float32)
    lab = np.asarray(nib.as_closest_canonical(nib.load(str(seg))).dataobj) > 0
    ys = np.where(lab.any(axis=(0, 2)))[0]
    y = int(ys.mean()) if len(ys) else vol.shape[1] // 2
    sl = vol[:, y, :]  # (x, z)
    if mr:
        a, b = np.percentile(sl, [1, 99.5])
    else:
        a, b = -160.0, 240.0  # soft-tissue window
    w = np.clip((sl - a) / max(b - a, 1e-6), 0, 1)
    img = (w.T[::-1, ::-1] * 255).astype(np.uint8)  # superior on top, patient right on viewer left
    sx, _, sz = im.header.get_zooms()[:3]
    pw, ph = img.shape[1] * sx, img.shape[0] * sz  # physical size in mm
    k = 1000 / max(pw, ph)
    Image.fromarray(img).resize((int(pw * k), int(ph * k)), Image.BICUBIC).save(out_png)
    c0 = nib.affines.apply_affine(im.affine, [0, y, 0])
    c1 = nib.affines.apply_affine(im.affine, [vol.shape[0] - 1, y, vol.shape[2] - 1])
    info = dict(x_min=float(min(c0[0], c1[0])), x_max=float(max(c0[0], c1[0])),
                z_min=float(min(c0[2], c1[2])), z_max=float(max(c0[2], c1[2])), y=float(c0[1]))
    out_json.write_text(json.dumps(info))
    return info
