"""Step 2 – turn every label into a smooth OBJ mesh (millimetres, RAS) + meta.json."""
import json
from pathlib import Path

import nibabel as nib
import numpy as np
import trimesh
from scipy import ndimage
from skimage import measure

from .anatomy import info

MAX_FACES = 60000  # per structure, keeps Blender light


def class_names(mr=False):
    from totalsegmentator.map_to_binary import class_map
    return class_map["total_mr" if mr else "total"]


def build(seg_path: Path, out: Path, mr=False, min_voxels=60) -> dict:
    meta_file = out / "meta.json"
    if meta_file.exists():
        return json.loads(meta_file.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    img = nib.as_closest_canonical(nib.load(str(seg_path)))
    seg = np.asarray(img.dataobj).astype(np.int16)
    aff = img.affine
    spacing = np.array(img.header.get_zooms()[:3], dtype=float)
    names = class_names(mr)
    up = 2 if spacing.max() >= 2.0 else 1  # upsample coarse scans for smoother surfaces
    sigma = 1.2 if up == 2 else 0.9

    items, lo, hi = [], np.full(3, 1e9), np.full(3, -1e9)
    for lab in [int(i) for i in np.unique(seg) if i]:
        name = names.get(lab, f"label_{lab}")
        m = seg == lab
        if m.sum() < min_voxels:
            continue
        sl = ndimage.find_objects(m.astype(np.uint8))[0]
        sl = tuple(slice(max(s.start - 3, 0), s.stop + 3) for s in sl)
        sub = m[sl].astype(np.float32)
        if up > 1:
            sub = ndimage.zoom(sub, up, order=1)
        sub = ndimage.gaussian_filter(sub, sigma)
        if sub.max() < 0.5:
            continue
        v, f, _, _ = measure.marching_cubes(sub, 0.5)
        v = v / up + np.array([s.start for s in sl])
        mesh = trimesh.Trimesh(nib.affines.apply_affine(aff, v), f[:, ::-1], process=True)
        if len(mesh.faces) > MAX_FACES:
            try:
                mesh = mesh.simplify_quadric_decimation(face_count=MAX_FACES)
            except Exception:
                pass
        trimesh.smoothing.filter_taubin(mesh, iterations=10)
        grp, col, ar = info(name)
        mesh.export(out / f"{name}.obj")
        lo, hi = np.minimum(lo, mesh.bounds[0]), np.maximum(hi, mesh.bounds[1])
        items.append(dict(name=name, group=grp, color=col, ar=ar, faces=len(mesh.faces)))
        print(f"  {name:32s} {grp:9s} {len(mesh.faces):6d} faces")

    meta = dict(structures=items, center=((lo + hi) / 2).tolist(),
                bounds_min=lo.tolist(), bounds_max=hi.tolist())
    meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta
