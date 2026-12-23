# joshuasol "First Light": 20 s perfume film, built and rendered by Blender (Cycles).
#   blender -b -P scene.py -- --frames 1-20 --scale 100 --samples 96 --out out --assets assets
# Units are metres, real sizes, so depth of field behaves like a real macro lens.
import bpy, bmesh, math, sys, os, argparse, time
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='')
ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--out', default='out')
ap.add_argument('--assets', default='assets')
ap.add_argument('--save', default='')
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
FPS, END = 24, 480
S.render.fps = FPS
S.frame_start, S.frame_end = 1, END
SHOTS = [(1, 96, 'cam1'), (97, 204, 'cam2'), (205, 300, 'cam3'), (301, 480, 'cam4')]

# ---------------------------------------------------------------- helpers
def link(obj):
    S.collection.objects.link(obj)
    return obj

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))

def box(name, w, d, h, z0, flip=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= w; v.co.y *= d; v.co.z = v.co.z * h + z0 + h / 2
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    return mesh_obj(name, bm)

def bevel(obj, width, seg):
    m = obj.modifiers.new('bevel', 'BEVEL')
    m.width, m.segments, m.limit_method = width, seg, 'NONE'
    m.harden_normals = True
    return m

def principled(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items():
        if k in b.inputs: b.inputs[k].default_value = v
    return m

def key(owner, path, frame, value, index=-1):
    if index >= 0:
        getattr(owner, path)[index] = value
        owner.keyframe_insert(path, index=index, frame=frame)
    else:
        setattr(owner, path, value)
        owner.keyframe_insert(path, frame=frame)

def empty(name, loc):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; return e

def aim(obj, target):
    c = obj.constraints.new('TRACK_TO')
    c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'

# ---------------------------------------------------------------- materials
GLASS = principled('glass', **{'Base Color': (1, 1, 1, 1), 'Roughness': 0.0, 'IOR': 1.5,
                               'Transmission Weight': 1.0})
GOLD = principled('gold', **{'Base Color': (1.0, 0.70, 0.36, 1), 'Metallic': 1.0, 'Roughness': 0.13})
FOIL = principled('foil', **{'Base Color': (1.0, 0.74, 0.42, 1), 'Metallic': 1.0, 'Roughness': 0.28})
LIQ = principled('perfume', **{'Base Color': (1.0, 0.62, 0.22, 1), 'Roughness': 0.0, 'IOR': 1.36,
                               'Transmission Weight': 1.0})
nt = LIQ.node_tree
vol = nt.nodes.new('ShaderNodeVolumeAbsorption')
vol.inputs['Color'].default_value = (1.0, 0.50, 0.12, 1)
vol.inputs['Density'].default_value = 22.0
nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
FLOOR = principled('lacquer', **{'Base Color': (0.006, 0.0055, 0.005, 1), 'Roughness': 0.35,
                                 'Coat Weight': 1.0, 'Coat Roughness': 0.04})
SUN = bpy.data.materials.new('sun'); SUN.use_nodes = True
sn = SUN.node_tree.nodes; sn.remove(sn['Principled BSDF'])
em = sn.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.52, 0.18, 1)
SUN.node_tree.links.new(em.outputs[0], sn['Material Output'].inputs['Surface'])
SUN_STRENGTH = em.inputs['Strength']

# ---------------------------------------------------------------- the bottle
W, D, H = 0.068, 0.040, 0.082        # body
T, BASE, TOP = 0.0085, 0.020, 0.012   # wall, base and shoulder thickness
LIFT = 0.0002                          # off the floor, no shared faces
outer = box('glass_outer', W, D, H, LIFT); bevel(outer, 0.0065, 12); outer.data.materials.append(GLASS)
cav_h = H - BASE - TOP
inner = box('glass_inner', W - 2 * T, D - 2 * T, cav_h, LIFT + BASE, flip=True)
bevel(inner, 0.0038, 10); inner.data.materials.append(GLASS)
fill = cav_h * 0.86
liquid = box('perfume', W - 2 * T - 0.0006, D - 2 * T - 0.0006, fill, LIFT + BASE + 0.0003)
bevel(liquid, 0.0035, 10); liquid.data.materials.append(LIQ)

def cylinder(name, r, h, z0, mat, seg=96):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    for v in bm.verts: v.co.z += z0 + h / 2
    for f in bm.faces: f.smooth = True
    o = mesh_obj(name, bm); bevel(o, 0.0006, 4); o.data.materials.append(mat); return o

TOPZ = LIFT + H
cylinder('neck', 0.0085, 0.006, TOPZ - 0.0005, GLASS)
cylinder('collar', 0.0125, 0.0075, TOPZ + 0.0055, GOLD)
CAP_R = 0.0185
CAP_Z = TOPZ + 0.013 + CAP_R * 0.92
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=CAP_R)
for f in bm.faces: f.smooth = True
cap = mesh_obj('cap', bm); cap.location = (0, 0, CAP_Z); cap.data.materials.append(GOLD)

# gold-foil print on the front face
font_path = os.path.join(a.assets, 'font.ttf')
font = bpy.data.fonts.load(font_path) if os.path.exists(font_path) else None
def foil_text(body, size, spacing, z):
    cu = bpy.data.curves.new(body, 'FONT'); cu.body = body
    if font: cu.font = font
    cu.size, cu.space_character, cu.align_x, cu.align_y = size, spacing, 'CENTER', 'CENTER'
    cu.extrude = 0.00008
    o = link(bpy.data.objects.new(body, cu))
    o.rotation_euler = (math.radians(90), 0, 0)
    o.location = (0, -D / 2 - 0.00012, LIFT + z)
    o.data.materials.append(FOIL); return o
foil_text('JOSHUASOL', 0.0062, 1.55, 0.050)
foil_text('EAU DE PARFUM', 0.0023, 2.1, 0.0425)

# ---------------------------------------------------------------- set
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0)
floor = mesh_obj('floor', bm); floor.location = (0, -1.2, 0); floor.data.materials.append(FLOOR)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=128, radius=0.30)
sun = mesh_obj('sun', bm); sun.rotation_euler = (math.radians(90), 0, 0)
sun.data.materials.append(SUN)
sun.visible_shadow = False

# world: studio HDRI for reflections only, the camera sees black
wd = bpy.data.worlds.new('world'); S.world = wd; wd.use_nodes = True
wn = wd.node_tree.nodes; wl = wd.node_tree.links
bg = wn['Background']; bg.inputs['Strength'].default_value = 0.18
hdr = os.path.join(a.assets, 'studio.hdr')
if os.path.exists(hdr):
    env = wn.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
    wl.new(env.outputs[0], bg.inputs['Color'])
lp = wn.new('ShaderNodeLightPath'); black = wn.new('ShaderNodeBackground')
black.inputs['Color'].default_value = (0, 0, 0, 1)
mix = wn.new('ShaderNodeMixShader')
wl.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
wl.new(bg.outputs[0], mix.inputs[1]); wl.new(black.outputs[0], mix.inputs[2])
wl.new(mix.outputs[0], wn['World Output'].inputs['Surface'])

# ---------------------------------------------------------------- lights
CENTER = empty('t_bottle', (0, 0, LIFT + 0.045))
def area(name, sx, sy, loc, color, target=CENTER):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy
    l.color = color; l.energy = 0
    o = link(bpy.data.objects.new(name, l)); o.location = loc; aim(o, target); return o
WARM = (1.0, 0.80, 0.60)
strip = area('strip', 0.9, 0.006, (0.20, 0.25, 0.02), (1.0, 0.86, 0.70))
keyl = area('key', 0.35, 0.35, (-0.35, -0.30, 0.25), WARM)
back = area('back', 0.22, 0.22, (0.0, 0.30, 0.05), (1.0, 0.72, 0.45))
rim_l = area('rim_l', 0.03, 0.5, (-0.22, 0.12, 0.06), (1.0, 0.92, 0.84))
rim_r = area('rim_r', 0.03, 0.5, (0.22, 0.12, 0.06), (1.0, 0.92, 0.84))
topl = area('top', 0.2, 0.2, (0.0, 0.02, 0.45), (1.0, 0.95, 0.9))

def energy(o, pairs):
    for f, v in pairs: key(o.data, 'energy', f, v)

energy(strip,  [(1, 0), (34, 70), (96, 70), (97, 0), (204, 0), (205, 45), (300, 45), (301, 0)])
energy(keyl,   [(1, 0), (60, 3), (96, 4), (97, 5), (204, 6), (205, 6), (300, 8), (301, 0), (380, 2), (480, 4)])
energy(back,   [(1, 0), (96, 8), (97, 30), (204, 38), (205, 6), (300, 6), (301, 4), (480, 14)])
energy(rim_l,  [(1, 0), (50, 14), (96, 18), (97, 18), (480, 18)])
energy(rim_r,  [(1, 0), (50, 14), (96, 18), (97, 18), (480, 18)])
energy(topl,   [(1, 0), (96, 2), (97, 3), (204, 3), (205, 7), (300, 7), (301, 3), (480, 4)])
# shot 1: the dawn line climbs the glass; shot 3: it sweeps across the cap
for f, loc in [(1, (0.20, 0.25, 0.0)), (96, (0.20, 0.25, 0.22)),
               (205, (-0.25, 0.05, 0.30)), (300, (0.25, 0.05, 0.30))]:
    key(strip, 'location', f, loc)

# shot 4: the sun rises behind the horizon and brightens
for f, z, s in [(300, -0.34, 0.0), (301, -0.34, 0.0), (330, -0.30, 2.0), (430, 0.035, 26.0), (480, 0.045, 30.0)]:
    key(sun, 'location', f, (0, 2.3, z))
    SUN_STRENGTH.default_value = s; SUN_STRENGTH.keyframe_insert('default_value', frame=f)

# ---------------------------------------------------------------- cameras
def camera(name, lens, fstop, focus):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.focus_object = focus; cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = 9
    return link(bpy.data.objects.new(name, cd))

# 1: macro on the shoulder and collar
t1 = empty('t1', (0.022, -0.012, TOPZ + 0.002))
c1 = camera('cam1', 100, 2.2, t1); aim(c1, t1)
key(c1, 'location', 1, (0.080, -0.165, TOPZ + 0.030)); key(c1, 'location', 96, (0.060, -0.135, TOPZ + 0.020))
key(t1, 'location', 1, (0.024, -0.010, TOPZ + 0.000)); key(t1, 'location', 96, (0.016, -0.012, TOPZ + 0.004))
# 2: slow track at liquid height across the gold-foil print
f2 = empty('f2', (0, -D / 2, LIFT + 0.048)); t2 = empty('t2', (0, 0, LIFT + 0.046))
c2 = camera('cam2', 85, 2.8, f2); aim(c2, t2)
key(c2, 'location', 97, (-0.085, -0.175, LIFT + 0.040)); key(c2, 'location', 204, (0.070, -0.170, LIFT + 0.052))
key(t2, 'location', 97, (-0.018, 0, LIFT + 0.045)); key(t2, 'location', 204, (0.014, 0, LIFT + 0.048))
key(f2, 'location', 97, (-0.016, -D / 2, LIFT + 0.048)); key(f2, 'location', 204, (0.012, -D / 2, LIFT + 0.048))
# 3: orbit around the gold sphere
t3 = empty('t3', (0, 0, CAP_Z - 0.002))
c3 = camera('cam3', 100, 2.0, t3); aim(c3, t3)
for i, f in enumerate(range(205, 301, 8)):
    ang = math.radians(-125 + 55 * (f - 205) / 95)
    key(c3, 'location', f, (0.13 * math.cos(ang), 0.13 * math.sin(ang), CAP_Z + 0.022))
# 4: hero, slow push in while the sun rises
f4 = empty('f4', (0, -D / 2, LIFT + 0.05)); t4 = empty('t4', (0, 0, LIFT + 0.060))
c4 = camera('cam4', 60, 4.0, f4); aim(c4, t4)
key(c4, 'location', 301, (0, -0.70, LIFT + 0.052)); key(c4, 'location', 480, (0, -0.58, LIFT + 0.050))

for fc_owner in [o for o in bpy.data.objects if o.animation_data] + [l for l in bpy.data.lights]:
    ad = fc_owner.animation_data
    if not ad or not ad.action: continue
    for fc in ad.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'

for f0, f1, cam in SHOTS:
    m = S.timeline_markers.new(cam, frame=f0); m.camera = bpy.data.objects[cam]
S.camera = bpy.data.objects['cam1']

# ---------------------------------------------------------------- render settings
R = S.render
R.engine = 'CYCLES'
R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, a.scale
R.use_motion_blur = True; R.motion_blur_shutter = 0.35
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'
C = S.cycles
C.device = 'CPU'; C.samples = a.samples; C.use_adaptive_sampling = True; C.adaptive_threshold = 0.015
C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 16; C.transmission_bounces = 16; C.glossy_bounces = 8; C.diffuse_bounces = 3
C.volume_bounces = 2; C.transparent_max_bounces = 8
C.caustics_reflective = False; C.caustics_refractive = False
C.sample_clamp_indirect = 8.0; C.blur_glossy = 0.5
S.view_settings.view_transform = 'AgX'
try: S.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass

# soft bloom so the sun and gold highlights breathe like a lens, no more
S.use_nodes = True
cn = S.node_tree.nodes; cl = S.node_tree.links
rl, comp = cn['Render Layers'], cn['Composite']
g = cn.new('CompositorNodeGlare'); g.glare_type = 'FOG_GLOW'; g.quality = 'HIGH'
g.mix, g.threshold, g.size = -0.82, 1.2, 8
cl.new(rl.outputs['Image'], g.inputs['Image']); cl.new(g.outputs['Image'], comp.inputs['Image'])

if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))

# ---------------------------------------------------------------- render
def frames(spec):
    out = []
    for part in spec.split(','):
        if not part: continue
        if '-' in part:
            x, y = part.split('-'); out += list(range(int(x), int(y) + 1))
        else: out.append(int(part))
    return out

def cam_for(f):
    for f0, f1, cam in SHOTS:
        if f0 <= f <= f1: return bpy.data.objects[cam]

os.makedirs(a.out, exist_ok=True)
for f in frames(a.frames):
    t = time.time()
    S.frame_set(f); S.camera = cam_for(f)
    R.filepath = os.path.join(os.path.abspath(a.out), 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('RENDERED frame %d in %.1f s' % (f, time.time() - t), flush=True)
