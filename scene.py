# Epulse One "One basket": a 20 s, 16:9 film, built and rendered by Blender (Cycles).
#   blender -b -P scene.py -- --frames 1-20 --scale 100 --samples 96 --out out
# Soft matte 3D in One's palette: paper #f4f4f1, coral #e4643f, groceries amber #d08c07,
# shop green #45982f, ink #1a1714. Units are metres.
import bpy, bmesh, math, sys, os, argparse, time
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='')
ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--out', default='out')
ap.add_argument('--save', default='')
ap.add_argument('--engine', default='cycles', choices=['cycles', 'eevee'])
ap.add_argument('--gpu', action='store_true')      # Cycles on an Nvidia card (OptiX)
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 24
END = 400                       # the end card covers the picture from 16.6 s, see finish.sh
S.frame_start, S.frame_end = 1, END
CUT = 311                       # plinth set until 310, the gate from 311
SHOTS = [(1, CUT - 1, 'cam_set'), (CUT, END, 'cam_gate')]

# ---------------------------------------------------------------- helpers
def lin(hexs):
    h = hexs.lstrip('#'); out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)

def clay(name, hexs, rough=0.58, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexs)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.35
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m

def link(o):
    S.collection.objects.link(o); return o

def mesh_obj(name, bm, mat=None, smooth=True):
    if smooth:
        for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    if mat: o.data.materials.append(mat)
    return o

def bevel(o, w, seg=6):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method = w, seg, 'ANGLE'
    m.angle_limit = math.radians(30)
    m.harden_normals = True; return o

def subsurf(o, lv=2):
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = lv; return o

def box(name, w, d, h, mat, z0=0.0, bev=0.0, seg=6):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co.x *= w; v.co.y *= d; v.co.z = v.co.z * h + z0 + h / 2
    o = mesh_obj(name, bm, mat, smooth=bev > 0)
    if bev: bevel(o, bev, seg)
    return o

def cyl(name, r1, r2, h, mat, z0=0.0, seg=96, bev=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    for v in bm.verts: v.co.z += z0 + h / 2
    o = mesh_obj(name, bm, mat)
    if bev: bevel(o, bev, 4)
    return o

def sphere(name, r, mat, loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=r)
    o = mesh_obj(name, bm, mat); o.location = loc; return o

def torus(name, R, r, mat, seg=128, rseg=32):
    bm = bmesh.new()
    ring = bmesh.ops.create_circle(bm, segments=rseg, radius=r)['verts']
    bmesh.ops.rotate(bm, verts=ring, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
    bmesh.ops.translate(bm, verts=ring, vec=(R, 0, 0))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat)

def lathe(name, prof, mat, seg=96):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for i in range(len(vs) - 1): bm.edges.new((vs[i], vs[i + 1]))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return subsurf(mesh_obj(name, bm, mat), 1)

def empty(name, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; return e

def group(name, parts):
    root = empty(name)
    for p in parts: p.parent = root
    return root

def aim(o, target):
    c = o.constraints.new('TRACK_TO'); c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'

def key(o, path, f, v):
    setattr(o, path, v); o.keyframe_insert(path, frame=f)

def all_objects(root):
    return [root] + [c for c in root.children_recursive]

# ---------------------------------------------------------------- palette
PAPER   = clay('paper', '#efede8', 0.9)
PLINTH  = clay('plinth', '#efd8ca', 0.75)
CORAL   = clay('coral', '#e4643f', 0.5)
CORAL_D = clay('coral_deep', '#c9532f', 0.55)
WHITE   = clay('white', '#fbf8f3', 0.55)
CREAM   = clay('sack', '#e2cfa9', 0.8)
AMBER   = clay('amber', '#d08c07', 0.5)
OIL     = clay('oil', '#ecb23f', 0.28)
SAGE    = clay('green', '#45982f', 0.5)
INK     = clay('ink', '#2a2420', 0.45)
GROUND  = clay('ground', '#e3ddd3', 0.9)
WALL    = clay('wall', '#f1ece4', 0.85)
LED = bpy.data.materials.new('led'); LED.use_nodes = True
lb = LED.node_tree.nodes['Principled BSDF']
lb.inputs['Base Color'].default_value = (1, 1, 1, 1)
lb.inputs['Emission Color'].default_value = (1, 1, 1, 1); lb.inputs['Emission Strength'].default_value = 3.0

# ---------------------------------------------------------------- studio: paper cyclorama
def cyclorama():
    prof = [(-3.0, 0.0), (0.9, 0.0)]
    R = 0.55
    for i in range(1, 17):
        t = math.radians(90 * i / 16)
        prof.append((0.9 + R * math.sin(t), R - R * math.cos(t)))
    prof.append((0.9 + R, 3.0))
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-4.0, 4.0)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < -0.5 or f.normal.y > 0.5: f.normal_flip()
    return mesh_obj('cyclorama', bm, PAPER)
cyclorama()

# ---------------------------------------------------------------- SET 1: the plinth and the ring
PZ = 0.035
plinth = cyl('plinth', 0.34, 0.34, PZ, PLINTH, bev=0.008)
RING_R, TUBE = 0.27, 0.011
cu = bpy.data.curves.new('ring', 'CURVE'); cu.dimensions = '3D'
sp = cu.splines.new('POLY'); n = 256      # open, ends meet under the bead, so it can draw itself
sp.points.add(n)
for i in range(n + 1):
    t = math.tau * i / n
    sp.points[i].co = (RING_R * math.cos(t), RING_R * math.sin(t), 0, 1)
cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = TUBE, 10, True
cu.bevel_factor_mapping_end = 'SPLINE'
ring = link(bpy.data.objects.new('ring', cu)); ring.data.materials.append(CORAL)
ring.location = (0, 0, PZ + TUBE)
ring.rotation_euler = (0, 0, math.radians(-25))     # where the draw starts and the bead rests
bead = sphere('bead', 0.024, CORAL)
fp = bead.constraints.new('FOLLOW_PATH'); fp.target = ring; fp.use_fixed_location = True
for f, v in [(1, 0.0), (6, 0.0), (46, 1.0)]:
    key(cu, 'bevel_factor_end', f, v); fp.offset_factor = v; fp.keyframe_insert('offset_factor', frame=f)
# second lap of the bead while the bag leaves (on the way); 1.0 and 0.0 are the same point
for f, v in [(295, 1.0), (296, 0.0), (310, 1.0)]:
    fp.offset_factor = v; fp.keyframe_insert('offset_factor', frame=f)
for fc in bead.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        if round(kp.co.x) == 295: kp.interpolation = 'CONSTANT'   # no blur across the wrap

# --- the things in one basket (each is built at the origin and moved by its root)
def food_bowl():
    body = cyl('bowl', 0.052, 0.068, 0.052, WHITE, bev=0.003)
    lid = cyl('lid', 0.071, 0.071, 0.011, CORAL, z0=0.051, bev=0.004)
    knob = cyl('knob', 0.016, 0.014, 0.008, CORAL_D, z0=0.061, bev=0.003)
    return group('food', [body, lid, knob])

def rice_sack():
    s = box('sack', 0.115, 0.075, 0.165, CREAM, bev=0.022, seg=6)
    band = box('sack_band', 0.1165, 0.0765, 0.08, AMBER, z0=0.04, bev=0.022, seg=6)
    tie = box('sack_seam', 0.09, 0.007, 0.02, CREAM, z0=0.16, bev=0.003)      # stitched top edge
    return group('rice', [s, band, tie])

def oil_bottle():
    body = lathe('oil', [(0, 0), (0.030, 0), (0.033, 0.006), (0.033, 0.098), (0.028, 0.118),
                         (0.013, 0.133), (0.012, 0.146), (0, 0.146)], OIL)
    label = cyl('oil_label', 0.0336, 0.0336, 0.042, CREAM, z0=0.03, bev=0.001)
    cap = cyl('oil_cap', 0.0145, 0.0145, 0.018, INK, z0=0.142, bev=0.003)
    return group('oil', [body, label, cap])

def power_bank():
    b = box('powerbank', 0.074, 0.14, 0.019, SAGE, bev=0.008, seg=6)
    dots = [sphere('led%d' % i, 0.0017, LED, (-0.012 + 0.008 * i, -0.058, 0.019)) for i in range(4)]
    return group('powerbank_g', [b] + dots)

items = {
    'food': (food_bowl(), (-0.17, -0.04), 0.0, 48),
    'rice': (rice_sack(), (0.03, 0.15), 12.0, 104),
    'oil':  (oil_bottle(), (0.17, -0.02), 0.0, 128),
    'bank': (power_bank(), (-0.02, -0.17), 108.0, 176),
}

def drop(root, f0, xy, rz, z_rest=PZ, height=0.62, fall=12, bounce=0.016):
    """Gravity fall, one small bounce, settle. Keys every frame, linear between."""
    z0 = z_rest + height
    for t in range(0, fall + 1):
        key(root, 'location', f0 + t, (xy[0], xy[1], z0 - height * (t / fall) ** 2))
    up = 5
    for t in range(1, 2 * up + 1):
        k = t / (2 * up)
        key(root, 'location', f0 + fall + t, (xy[0], xy[1], z_rest + bounce * 4 * k * (1 - k)))
    key(root, 'rotation_euler', f0, (0, 0, math.radians(rz - 14)))
    key(root, 'rotation_euler', f0 + fall + 2 * up, (0, 0, math.radians(rz)))

for name, (root, xy, rz, f0) in items.items():
    drop(root, f0, xy, rz)
    for o in all_objects(root):                     # no shadow from things still waiting above
        key(o, 'hide_render', 1, True); key(o, 'hide_render', f0 - 1, True); key(o, 'hide_render', f0, False)

# --- the bag lands in the middle, everything hops in, the bag leaves
def paper_bag():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co.x *= 0.19; v.co.y *= 0.11; v.co.z = v.co.z * 0.22 + 0.11
    top = [f for f in bm.faces if f.normal.z > 0.5]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    o = mesh_obj('bag', bm, CORAL, smooth=False)
    so = o.modifiers.new('wall', 'SOLIDIFY'); so.thickness = 0.004; so.offset = -1
    bevel(o, 0.002, 2)
    parts = [o]
    for side in (-1, 1):
        hc = bpy.data.curves.new('handle', 'CURVE'); hc.dimensions = '3D'
        s2 = hc.splines.new('BEZIER'); s2.bezier_points.add(1); s2.resolution_u = 48
        y = side * 0.05
        p0, p1 = s2.bezier_points
        p0.co, p0.handle_left, p0.handle_right = (-0.045, y, 0.21), (-0.045, y, 0.17), (-0.045, y, 0.30)
        p1.co, p1.handle_left, p1.handle_right = (0.045, y, 0.21), (0.045, y, 0.30), (0.045, y, 0.17)
        hc.bevel_depth, hc.bevel_resolution = 0.0035, 6
        h = link(bpy.data.objects.new('handle', hc)); h.data.materials.append(INK); parts.append(h)
    # the Epulse mark printed on the front: ring and bead in paper white
    mk = torus('bag_ring', 0.03, 0.0042, WHITE); mk.rotation_euler = (math.radians(90), 0, 0)
    mk.location = (0, -0.0575, 0.12)
    mb = sphere('bag_bead', 0.0085, WHITE, (0.03 * math.cos(math.radians(-25)), -0.0585,
                                            0.12 + 0.03 * math.sin(math.radians(-25))))
    parts += [mk, mb]
    return group('bag_g', parts)

BAG = paper_bag()
BAG_TOP = PZ + 0.22
drop(BAG, 222, (0, 0.0), 0.0, height=0.7)
key(BAG, 'rotation_euler', CUT - 1, (0, 0, 0))
for o in all_objects(BAG):
    key(o, 'hide_render', 1, True); key(o, 'hide_render', 221, True); key(o, 'hide_render', 222, False)

def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def hop(root, f0, start, rz, rz_end, n=16, peak=0.365, small=0.62):
    """Up beside the bag, across above the handles, down to the bottom of the bag."""
    sx, sy = start; z_end = PZ + 0.012
    key(root, 'rotation_euler', f0, (0, 0, math.radians(rz)))
    for t in range(0, n + 1):
        k = t / n; h = smooth((k - 0.22) / 0.48)
        if k <= 0.5: z = PZ + (peak - PZ) * (1 - (1 - 2 * k) ** 2)
        else: z = peak - (peak - z_end) * (2 * k - 1) ** 2
        key(root, 'location', f0 + t, (sx * (1 - h), sy * (1 - h), z))
        c = 1 - (1 - small) * h
        key(root, 'scale', f0 + t, (c, c, c))
    key(root, 'rotation_euler', f0 + 11, (0, 0, math.radians(rz_end)))
    for o in all_objects(root):
        key(o, 'hide_render', f0 + n, False); key(o, 'hide_render', f0 + n + 1, True)

HOP_END = {'food': 0, 'rice': 0, 'oil': 0, 'bank': 90}
for i, (name, (root, xy, rz, _)) in enumerate(items.items()):
    key(root, 'scale', 249, (1, 1, 1))
    hop(root, 250 + 9 * i, xy, rz, HOP_END[name])

# bag lifts and leaves the frame upward
for f, z in [(296, PZ), (299, PZ + 0.02), (310, PZ + 0.9)]:
    key(BAG, 'location', f, (0, 0, z))

SET1 = [plinth, ring, bead] + all_objects(BAG) + sum((all_objects(r) for r, *_ in items.values()), [])

# ---------------------------------------------------------------- SET 2: the gate (delivered)
def gate_set():
    parts = []
    parts.append(box('apron', 3.6, 2.8, 0.012, GROUND, z0=0.0, bev=0.004))
    for side in (-1, 1):
        parts.append(box('wall', 1.4, 0.07, 0.6, WALL, z0=0.0, bev=0.006))
        parts[-1].location = (side * 0.92, 0.32, 0.012)
        parts.append(box('pillar', 0.06, 0.09, 0.64, WALL, z0=0.0, bev=0.006))
        parts[-1].location = (side * 0.21, 0.32, 0.012)
    for side in (-1, 1):
        leaf_x = side * 0.091
        parts.append(box('leaf', 0.176, 0.018, 0.27, INK, z0=0.012, bev=0.003))
        parts[-1].location = (leaf_x, 0.32, 0)
        parts.append(box('rail', 0.176, 0.022, 0.012, INK, z0=0.368, bev=0.002))
        parts[-1].location = (leaf_x, 0.32, 0)
        for b in range(7):
            bx = leaf_x - 0.075 + b * 0.025
            parts.append(cyl('bar', 0.0035, 0.0035, 0.09, INK, z0=0.282, seg=16))
            parts[-1].location = (bx, 0.32, 0)
    parts.append(box('handle', 0.008, 0.02, 0.05, CORAL, z0=0.14, bev=0.002))
    parts[-1].location = (0.012, 0.305, 0)
    return parts

SET2 = gate_set()

def visible(objs, on_from, on_to):
    for o in objs:
        key(o, 'hide_render', 1, not (on_from <= 1 <= on_to))
        if on_from > 1: key(o, 'hide_render', on_from - 1, True); key(o, 'hide_render', on_from, False)
        if on_to < END: key(o, 'hide_render', on_to, False); key(o, 'hide_render', on_to + 1, True)

visible([plinth, ring, bead], 1, CUT - 1)
visible(SET2, CUT, END)

# the bag arrives at the gate after the cut
for f, z in [(CUT, PZ + 0.9)]:
    key(BAG, 'location', f, (-0.12, 0.05, z))
drop(BAG, CUT + 2, (-0.12, 0.05), -8.0, z_rest=0.012, height=0.7)

# ---------------------------------------------------------------- light and world
wd = bpy.data.worlds.new('world'); S.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#f3efe9')
wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5

def area(name, size, loc, energy, color=(1, 1, 1), target=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'SQUARE'; l.size = size; l.energy = energy
    l.color = color
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    aim(o, target or CENTER); return o
CENTER = empty('t_center', (0, 0, 0.08))
area('key', 1.1, (-0.85, -0.65, 1.15), 9, (1.0, 0.95, 0.88))
area('fill', 1.4, (1.0, -0.55, 0.45), 4, (0.96, 0.97, 1.0))
area('back', 2.4, (0, 0.2, 2.2), 10, (1.0, 0.98, 0.95), empty('t_back', (0, 1.45, 0.8)))   # evens the paper wall
area('rim', 0.7, (0.25, 0.95, 0.75), 2.5, (1.0, 0.93, 0.86))

# ---------------------------------------------------------------- cameras
def camera(name, lens, fstop, focus):
    cd = bpy.data.cameras.new(name); cd.lens, cd.sensor_width = lens, 36
    cd.dof.use_dof, cd.dof.focus_object, cd.dof.aperture_fstop = True, focus, fstop
    return link(bpy.data.objects.new(name, cd))

t_set = empty('t_set', (0, 0, 0.1))
cam = camera('cam_set', 40, 8, t_set); aim(cam, t_set)
for f in range(1, CUT + 1, 2):
    k = (f - 1) / (CUT - 2)
    ang = math.radians(-112 + 40 * (k * k * (3 - 2 * k)))
    w = smooth((f - 196) / 40)                      # ease back so the bag and the hops stay in frame
    r, h = 1.08 + 0.22 * w, 0.50
    key(t_set, 'location', f, (0, 0, 0.1 + 0.09 * w))
    key(cam, 'location', f, (r * math.cos(ang), r * math.sin(ang), h))
t_gate = empty('t_gate', (0, 0.12, 0.12))
camg = camera('cam_gate', 40, 8, t_gate); aim(camg, t_gate)
key(camg, 'location', CUT, (0.42, -0.98, 0.22)); key(camg, 'location', END, (0.30, -0.86, 0.20))

for f0, f1, c in SHOTS:
    S.timeline_markers.new(c, frame=f0).camera = bpy.data.objects[c]

# ---------------------------------------------------------------- render settings
R = S.render
R.engine = 'CYCLES'
R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, a.scale
R.use_motion_blur = True; R.motion_blur_shutter = 0.5
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'
C = S.cycles
C.device = 'CPU'; C.samples = a.samples; C.use_adaptive_sampling = True; C.adaptive_threshold = 0.02
C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 6; C.diffuse_bounces = 3; C.glossy_bounces = 2; C.transmission_bounces = 2
C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; C.denoising_prefilter = 'ACCURATE'
C.caustics_reflective = C.caustics_refractive = False
S.view_settings.view_transform = 'Standard'
S.view_settings.exposure = 0.0

if a.gpu:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    on = [d.name for d in pr.devices if d.use]
    print('GPU devices:', on, flush=True)
    if not on: raise SystemExit('no OptiX device, refusing to fall back to the CPU')
    C.device = 'GPU'; C.denoising_use_gpu = True; R.use_persistent_data = True
if a.engine == 'eevee':
    R.engine = 'BLENDER_EEVEE_NEXT'
    S.eevee.taa_render_samples = a.samples; S.eevee.use_raytracing = True

if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))

def frames(spec):
    out = []
    for part in spec.split(','):
        if not part: continue
        if '-' in part:
            x, y = part.split('-'); out += list(range(int(x), int(y) + 1))
        else: out.append(int(part))
    return out

os.makedirs(a.out, exist_ok=True)
for f in frames(a.frames):
    t = time.time()
    S.frame_set(f)
    S.camera = bpy.data.objects['cam_set' if f < CUT else 'cam_gate']
    R.filepath = os.path.join(os.path.abspath(a.out), 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('RENDERED frame %d in %.1f s' % (f, time.time() - t), flush=True)
