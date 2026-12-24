"""Convert Microsoft Rocketbox (MIT) avatars / mocap into game-ready GLBs.
usage: build_characters.py <rocketbox repo> <out dir> char <name> <Group/Avatar>
       build_characters.py <rocketbox repo> <out dir> clips <clip> [<clip> ...]"""
import bpy, sys, os, glob, json
import numpy as np
from PIL import Image

repo, out, mode, *rest = sys.argv[1:]
A = os.path.join(repo, 'Assets')
KEEP = ['Pelvis','Spine','Spine1','Spine2','Neck','Head'] + [f'{s} {b}' for s in 'LR' for b in
        ['Clavicle','UpperArm','Forearm','Hand','Thigh','Calf','Foot','Toe0'] + [f'Finger{i}{j}' for i in range(5) for j in ('','1')]]

def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=p)

def clean(arm):
    """Remove face/nub bones, returning {removed: kept ancestor}; rename the rest."""
    ren = {}
    for b in arm.data.bones:
        p = b
        while p and p.name.replace('Bip01 ', '') not in KEEP: p = p.parent
        if p != b: ren[b.name] = p.name if p else 'Bip01 Pelvis'
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for n in ren: arm.data.edit_bones.remove(arm.data.edit_bones[n])
    bpy.ops.object.mode_set(mode='OBJECT')
    return ren

def short(n): return n.replace('Bip01 ', '').replace(' ', '')

def export(path, anim):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_animations=anim,
        export_materials='PLACEHOLDER', export_skins=True, export_normals=True, export_tangents=False,
        export_force_sampling=True, export_optimize_animation_size=False, export_def_bones=False)

def character(name, src):
    base = f'{A}/Avatars/{src}'
    load(f'{base}/Export/{os.path.basename(src)}.fbx')
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
    arm.animation_data_clear()
    ren = clean(arm)
    # merge weights of removed bones
    names = {g.index: g.name for g in mesh.vertex_groups}
    for old, new in ren.items():
        if old not in mesh.vertex_groups: continue
        gi = mesh.vertex_groups[old].index
        tgt = mesh.vertex_groups.get(new) or mesh.vertex_groups.new(name=new)
        for v in mesh.data.vertices:
            for g in v.groups:
                if g.group == gi: tgt.add([v.index], g.weight, 'ADD')
        mesh.vertex_groups.remove(mesh.vertex_groups[old])
    for b in arm.data.bones: b.name = short(b.name)   # also renames vertex groups
    for g in mesh.vertex_groups: g.name = short(g.name)
    # atlas
    mats = [m.name for m in mesh.data.materials]
    def find(m, kind):
        key = m.split('_', 1)[1].split('.')[0].lower().replace('equpiment', 'equipment')
        pre = m.split('_')[0]
        for f in glob.glob(f'{base}/Textures/*'):
            if os.path.basename(f).lower() == f'{pre}_{key}_{kind}.tga'.lower(): return f
        print('MISSING', m, kind); return None
    body = next((i for i, m in enumerate(mats) if 'body' in m), 0)
    others = [i for i in range(len(mats)) if i != body]
    cols = 1 if len(others) <= 2 else 2
    W, H = 1024 + 512 * cols, 1024
    slot = {body: (0, 0, 1024)}
    for k, i in enumerate(others): slot[i] = (1024 + 512 * (k // 2), 512 * (k % 2), 512)
    col = Image.new('RGBA', (W, H), (128, 128, 128, 255)); nrm = Image.new('RGB', (W, H), (128, 128, 255))
    for i, (x, y, s) in slot.items():
        c, n = find(mats[i], 'color'), find(mats[i], 'normal')
        if c:
            im = Image.open(c).convert('RGBA').resize((s, s), Image.LANCZOS)
            if 'opacity' not in mats[i]: im.putalpha(255)
            col.paste(im, (x, y))
        if n: nrm.paste(Image.open(n).convert('RGB').resize((s, s), Image.LANCZOS), (x, y))
    # flat RGB under transparent texels is kept (exact) so hair edges do not fringe
    col.save(f'{out}/{name}_c.webp', quality=82, method=6, exact=True)
    nrm.resize((W // 2, H // 2), Image.LANCZOS).save(f'{out}/{name}_n.webp', quality=80, method=6)
    uv = mesh.data.uv_layers[0].data
    for p in mesh.data.polygons:
        x, y, s = slot[p.material_index]
        for li in p.loop_indices:
            u, v = uv[li].uv
            u = min(max(u, 0.002), 0.998); v = min(max(v, 0.002), 0.998)
            uv[li].uv = ((x + u * s) / W, 1 - (y + (1 - v) * s) / H)
        p.material_index = 0
        p.use_smooth = True
    while len(mesh.data.materials) > 1: mesh.data.materials.pop()
    for o in list(bpy.data.objects):
        if o not in (arm, mesh): bpy.data.objects.remove(o)
    lo = mesh.copy(); lo.data = mesh.data.copy(); bpy.context.collection.objects.link(lo)
    mesh.name, lo.name = 'hi', 'lo'
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    for o, target in ((mesh, 7500), (lo, 1900)):
        if tris > target:
            m = o.modifiers.new('d', 'DECIMATE'); m.ratio = target / tris
            bpy.context.view_layer.objects.active = o
            while o.modifiers[0] != m: bpy.ops.object.modifier_move_up(modifier='d')
            bpy.ops.object.modifier_apply(modifier='d')
    print('CHAR', name, tris, [len(o.data.polygons) for o in (mesh, lo)], len(arm.data.bones), mats)
    export(f'{out}/{name}.glb', False)

def clip(n):
    p = glob.glob(f'{A}/Animations/*/{n}.max.fbx')
    if not p: print('NOCLIP', n); return
    load(p[0])
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    speed = 0
    h = bpy.data.objects.get('MotionExtractionHelper')
    sc = bpy.context.scene
    f0, f1 = map(int, arm.animation_data.action.frame_range)
    f1 = min(f1, f0 + 260)
    if h:
        sc.frame_set(f0); a = h.matrix_world.translation.copy()
        sc.frame_set(f1); b = h.matrix_world.translation.copy()
        speed = (b - a).length / ((f1 - f0) / sc.render.fps)
    sc.frame_start, sc.frame_end = f0, f1
    clean(arm)
    for b in arm.data.bones: b.name = short(b.name)
    for o in list(bpy.data.objects):
        if o != arm: bpy.data.objects.remove(o)
    print('CLIP', n, f1 - f0, sc.render.fps, round(speed, 3))
    json.dump({'speed': speed, 'fps': sc.render.fps}, open(f'{out}/{n}.json', 'w'))
    export(f'{out}/{n}.glb', True)

if mode == 'char': character(rest[0], rest[1])
else:
    for n in rest: clip(n)
