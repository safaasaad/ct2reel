"""Build and render the reel scene inside Blender (no add-ons needed).

blender -b -P blender/scene.py -- --meshes work/meshes --slice work/ct_slice.png --out work/frames
       [--frames 300] [--fps 30] [--samples 48] [--res 100] [--save work/reel.blend] [--no-render]
"""
import argparse
import json
import math
import os
import sys

import bpy
import mathutils

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--meshes", required=True)
ap.add_argument("--slice", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--frames", type=int, default=300)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--res", type=int, default=100, help="resolution percentage")
ap.add_argument("--save", default="")
ap.add_argument("--no-render", action="store_true")
a = ap.parse_args(argv)

SPREAD = {"bones": 0.55, "muscles": 1.4, "organs": 1.0, "lungs": 0.9,
          "heart": 0.7, "arteries": 0.35, "veins": 0.35, "brain": 0.6}
S = 0.01  # mm -> Blender units
N = a.frames
def fr(x): return max(1, int(round(x * N)))  # timeline as fraction of the reel

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
meta = json.load(open(os.path.join(a.meshes, "meta.json"), encoding="utf-8"))
ctr = mathutils.Vector(meta["center"])
# RAS (mm) -> Blender: centre, rotate 180° about Z (patient faces camera, right side on viewer's left), scale
M = mathutils.Matrix.Scale(S, 4) @ mathutils.Matrix.Rotation(math.pi, 4, "Z") @ mathutils.Matrix.Translation(-ctr)


def node(nt, idname):
    return next(n for n in nt.nodes if n.bl_idname == idname)


def hex_lin(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)


def load_obj(path):
    V, F = [], []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                V.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("f "):
                F.append(tuple(int(t.split("/")[0]) - 1 for t in line.split()[1:]))
    return V, F


# ---------- organs ----------
cols, mats, obs = {}, {}, []
for s in meta["structures"]:
    g = s["group"]
    if g not in cols:
        cols[g] = bpy.data.collections.new(g)
        sc.collection.children.link(cols[g])
    V, F = load_obj(os.path.join(a.meshes, s["name"] + ".obj"))
    me = bpy.data.meshes.new(s["name"])
    me.from_pydata(V, [], F)
    me.transform(M)
    c = sum((v.co for v in me.vertices), mathutils.Vector()) / max(len(me.vertices), 1)
    me.transform(mathutils.Matrix.Translation(-c))
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(s["name"], me)
    ob.location = c
    ob["group"] = g
    cols[g].objects.link(ob)
    if s["color"] not in mats:
        mt = bpy.data.materials.new("M_" + s["color"])
        mt.use_nodes = True
        b = node(mt.node_tree, "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = hex_lin(s["color"])
        b.inputs["Roughness"].default_value = 0.45
        mats[s["color"]] = mt
    me.materials.append(mats[s["color"]])
    obs.append(ob)

bmin = mathutils.Vector((1e9,) * 3); bmax = -bmin
for ob in obs:
    for corner in ob.bound_box:  # mesh data is unrotated & unscaled, so world = local + location
        w = mathutils.Vector(corner) + ob.location
        bmin = mathutils.Vector(map(min, bmin, w)); bmax = mathutils.Vector(map(max, bmax, w))
size = bmax - bmin
ztop, zbot = bmax.z + 0.05, bmin.z - 0.05

# ---------- render settings ----------
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
for attr, val in (("taa_render_samples", a.samples), ("use_raytracing", True)):
    try:
        setattr(sc.eevee, attr, val)
    except Exception:
        pass
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = a.res
sc.render.fps = a.fps
sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"
sc.render.image_settings.file_format = "PNG"
os.makedirs(a.out, exist_ok=True)
sc.render.filepath = os.path.join(os.path.abspath(a.out), "f_")

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
bg = node(world.node_tree, "ShaderNodeBackground")
bg.inputs[0].default_value = (0.004, 0.006, 0.012, 1)

# ---------- camera & lights ----------
piv = bpy.data.objects.new("CamPivot", None)
sc.collection.objects.link(piv)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.lens = 55
sc.collection.objects.link(cam)
cam.parent = piv
sc.camera = cam
tc = cam.constraints.new("TRACK_TO"); tc.target = piv; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
D = max(3.2 * max(size.x, size.y), 2.0 * size.z)  # fits width (orbit) and height (9:16)
R = D * 0.45
for name, loc, energy, col, sz in (("Key", (-0.45, -0.55, 0.35), 1500, (1, .95, .9), 4),
                                    ("RimL", (0.55, 0.45, 0.25), 2500, (.3, .6, 1), 3),
                                    ("RimR", (-0.55, 0.45, -0.1), 1800, (.2, 1, .9), 3),
                                    ("Fill", (0.35, -0.55, -0.25), 500, (1, .8, .8), 5)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy * (R / 5.4) ** 2; ld.color = col; ld.size = sz * R / 5.4
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = mathutils.Vector(loc) * (R / 0.8) * 1.6
    t = lo.constraints.new("TRACK_TO"); t.target = piv; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"


def emissive(name, color=None, image=None, strength=1.2, alpha=1.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = strength
    if image:
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = image
        nt.links.new(tx.outputs[0], em.inputs[0])
    else:
        em.inputs[0].default_value = color
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.name = "Fade"; mix.inputs[0].default_value = alpha
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    try:
        mt.surface_render_method = "BLENDED"
    except Exception:
        mt.blend_method = "BLEND"
    return mt, mix


def quad(name, verts):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


def key_hide(ob, show_from, show_to):
    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=1)
    ob.hide_render = False; ob.keyframe_insert("hide_render", frame=show_from)
    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=show_to + 1)


# ---------- CT slice plane (opening shot) ----------
si = json.load(open(os.path.splitext(a.slice)[0] + ".json"))
p0 = M @ mathutils.Vector((si["x_max"], si["y"], si["z_min"]))
p1 = M @ mathutils.Vector((si["x_min"], si["y"], si["z_max"]))
ct = quad("CTslice", [(p0.x, p0.y, p0.z), (p1.x, p0.y, p0.z), (p1.x, p0.y, p1.z), (p0.x, p0.y, p1.z)])
ctmat, ctmix = emissive("CTmat", image=bpy.data.images.load(os.path.abspath(a.slice)))
ct.data.materials.append(ctmat)
ctmix.inputs[0].keyframe_insert("default_value", frame=fr(0.30))
ctmix.inputs[0].default_value = 0; ctmix.inputs[0].keyframe_insert("default_value", frame=fr(0.45))
key_hide(ct, 1, fr(0.45))

# ---------- scan line + organ reveal ----------
F0, F1 = fr(0.15), fr(0.383)
sw, sd = size.x * 0.65 + 0.3, size.y * 0.7 + 0.3
scan = quad("ScanLine", [(-sw, -sd, 0), (sw, -sd, 0), (sw, sd, 0), (-sw, sd, 0)])
smat, _ = emissive("ScanMat", color=(0.1, 0.9, 1, 1), strength=3, alpha=0.35)
scan.data.materials.append(smat)
scan.location.z = ztop; scan.keyframe_insert("location", frame=F0)
scan.location.z = zbot; scan.keyframe_insert("location", frame=F1)
key_hide(scan, F0, F1)


def zframe(z):
    return F0 + (ztop - z) / max(ztop - zbot, 1e-3) * (F1 - F0)


E0, E1, E2 = fr(0.60), fr(0.75), fr(0.883)
for ob in obs:
    f = int(zframe(ob.location.z + ob.dimensions.z * 0.3))
    ob.scale = (0.001,) * 3; ob.keyframe_insert("scale", frame=max(1, f - 1))
    ob.scale = (1,) * 3; ob.keyframe_insert("scale", frame=f + 12)
    base = ob.location.copy()
    v = mathutils.Vector((base.x, base.y, base.z * 0.35))
    if v.length < 0.05:
        v = mathutils.Vector((0, -1, 0))
    far = base + v.normalized() * SPREAD.get(ob["group"], 1.0) * (0.9 + v.length * 0.5) * (R / 5.4)
    for frame, p in ((E0, base), (E1, far), (E2, far), (N, base)):
        ob.location = p; ob.keyframe_insert("location", frame=frame)
    ob.location = base

# BACK easing on the pop-in (works with legacy and layered actions)
for ob in obs:
    act = ob.animation_data.action
    try:
        fcs = list(act.fcurves)
    except AttributeError:
        fcs = [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        if fc.data_path == "scale":
            for kp in fc.keyframe_points:
                kp.interpolation = "BACK"; kp.easing = "EASE_OUT"

# ---------- camera move ----------
piv.rotation_euler = (0, 0, 0); piv.keyframe_insert("rotation_euler", frame=fr(0.367))
piv.rotation_euler = (0, 0, math.radians(360)); piv.keyframe_insert("rotation_euler", frame=N)
for frame, dist, h in ((1, 0.91, 0.03), (fr(0.367), 1.0, 0.07), (E1, 1.43, 0.10), (N, 1.0, 0.07)):
    cam.location = (0, -D * dist, D * h); cam.keyframe_insert("location", frame=frame)

if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
print(f"[ct2reel] scene ready: {len(obs)} structures, size {tuple(round(x, 2) for x in size)}")
if not a.no_render:
    bpy.ops.render.render(animation=True)
    print("[ct2reel] render done")
