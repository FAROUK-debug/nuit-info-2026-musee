# One symbolic low-poly scene per exhibit, rendered with Cycles on the GPU.
# Run from the repo root:
#   blender --background --python blender/render_exhibits.py -- [exhibit-id ...]
# Writes public/assets/exhibits/<id>.webp and blender/alt.json (the alt text of each image).
import bpy, sys, os, json, math, random
from mathutils import Vector

ROOT = os.getcwd()
OUT = os.path.join(ROOT, 'public', 'assets', 'exhibits')
os.makedirs(OUT, exist_ok=True)
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

ACCENT = {'2006-2015': '6fc3df', '2016-2025': 'b48cf2', '2026-2035': '7fd99a', '2036-2046': 'f28c6f', 'temporaire': 'f2e46f'}
def rgb(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))  # sRGB hex -> linear

# ---------- helpers ----------
def mat(rgb_, rough=0.5, metal=0.0, emit=0.0, glass=0.0, alpha=1.0):
    m = bpy.data.materials.new('m')
    b = m.node_tree.nodes['Principled BSDF'] if m.use_nodes else None
    if b is None:
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb_, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb_, 1)
        b.inputs['Emission Strength'].default_value = emit * 0.35  # AgX washes strong glow to white
    if glass:
        b.inputs['Transmission Weight'].default_value = glass
    b.inputs['Alpha'].default_value = alpha
    return m

def add(kind, m, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(**kw)
    o = bpy.context.object
    o.data.materials.append(m)
    return o

def rod(p, q, r, m):  # cylinder from point p to point q
    p, q = Vector(p), Vector(q)
    d = q - p
    o = add('cylinder', m, vertices=8, radius=r, depth=d.length, location=(p + q) / 2)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o

def bumpy(o, strength):
    tex = bpy.data.textures.new('n', 'CLOUDS')
    tex.noise_scale = 0.4
    mod = o.modifiers.new('d', 'DISPLACE')
    mod.texture, mod.strength = tex, strength

def figure(x, y, face, m):  # simple person: body + head, facing angle `face`
    add('cylinder', m, vertices=10, radius=0.13, depth=0.5, location=(x, y, 0.55))
    add('uv_sphere', m, segments=12, ring_count=8, radius=0.11, location=(x, y, 0.92))

def globe(z=1.25, r=0.7):
    add('ico_sphere', mat(rgb('2a6fb0'), 0.6), subdivisions=3, radius=r, location=(0, 0, z))
    random.seed(3)
    land = mat(rgb('5fa35a'), 0.8)
    for _ in range(14):
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 0.3), random.uniform(-0.8, 0.9))).normalized()
        o = add('ico_sphere', land, subdivisions=1, radius=random.uniform(0.12, 0.22), location=Vector((0, 0, z)) + v * r * 0.93)
        o.scale.z = 0.45
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = v.to_track_quat('Z', 'Y')
    return z, r

# ---------- motifs ----------
def helix(acc, cut=False):
    a, b, rung = mat(acc, 0.3, emit=0.4), mat(rgb('efe8da'), 0.4), mat(rgb('bdb5a6'), 0.5)
    for i in range(34):
        t, z = i * 0.36, 0.45 + i * 0.045
        if cut and 15 <= i <= 18: continue
        p = (math.cos(t) * 0.38, math.sin(t) * 0.38, z)
        q = (math.cos(t + math.pi) * 0.38, math.sin(t + math.pi) * 0.38, z)
        add('ico_sphere', a, subdivisions=1, radius=0.06, location=p)
        add('ico_sphere', b, subdivisions=1, radius=0.06, location=q)
        if i % 2 == 0: rod(p, q, 0.015, rung)
    if cut:
        blade = add('cube', mat(rgb('f2b544'), 0.2, emit=6), location=(0, 0, 1.2))
        blade.scale = (0.75, 0.01, 0.07)
        blade.rotation_euler = (0, math.radians(12), math.radians(20))

def comet(acc):
    o = add('ico_sphere', mat(rgb('4a4643'), 0.9), subdivisions=4, radius=0.62, location=(0, 0, 1.2))
    o.scale = (1.25, 0.9, 0.85)
    bumpy(o, 0.22)
    gold = mat(rgb('d9a441'), 0.3, metal=1)
    body = add('cube', gold, location=(0.35, -0.25, 1.85))
    body.scale = (0.13, 0.13, 0.09)
    for dx, dy in ((-0.15, -0.1), (0.15, -0.1), (0, 0.17)):
        rod((0.35, -0.25, 1.8), (0.35 + dx * 2, -0.25 + dy * 2, 1.62), 0.012, gold)
    for k in range(10):  # faint dust trail
        add('ico_sphere', mat(acc, emit=2), subdivisions=1, radius=0.03, location=(-1.0 - k * 0.12, 0.3, 1.5 + k * 0.03))

def higgs(acc):
    metal = mat(rgb('9aa3ad'), 0.3, metal=1)
    for r in (0.35, 0.65, 0.95):
        o = add('cylinder', metal, vertices=16, radius=r, depth=0.9, location=(0, 0.3, 1.25))
        o.rotation_euler = (math.radians(90), 0, 0)
        w = o.modifiers.new('w', 'WIREFRAME'); w.thickness = 0.018
    random.seed(7)
    beam = mat(acc, emit=8)
    add('ico_sphere', mat(rgb('ffffff'), emit=20), subdivisions=2, radius=0.06, location=(0, 0, 1.25))
    for _ in range(16):
        v = Vector((random.uniform(-1, 1), random.uniform(-0.3, 0.3), random.uniform(-1, 1))).normalized()
        rod((0, 0, 1.25), Vector((0, 0, 1.25)) + v * random.uniform(0.6, 1.1), 0.01, beam)

def ripples(acc):
    glow = mat(acc, emit=4)
    for i, r in enumerate((0.45, 0.7, 0.95, 1.2, 1.45)):
        o = add('torus', glow, major_radius=r, minor_radius=0.012, location=(0, 0, 1.0 + i * 0.01))
    dark = mat(rgb('cfd6de'), 0.3)
    add('uv_sphere', dark, radius=0.14, location=(-0.2, 0, 1.25))
    add('uv_sphere', dark, radius=0.11, location=(0.2, 0.05, 1.22))
    add('torus', mat(rgb('f2b544'), emit=6), major_radius=0.28, minor_radius=0.01, location=(0, 0, 1.24))

def globe_band(acc):
    z, r = globe()
    t = add('torus', mat(acc, emit=4), major_radius=r + 0.18, minor_radius=0.025, location=(0, 0, z))
    t.rotation_euler = (math.radians(70), 0, math.radians(20))

def globe_ocean(acc):
    z, r = globe()
    for k, tilt in enumerate((60, 80, 100)):
        t = add('torus', mat(acc, emit=2.5), major_radius=r + 0.12 + k * 0.08, minor_radius=0.018, location=(0, 0, z))
        t.rotation_euler = (math.radians(tilt), math.radians(k * 25), 0)

def globe_lights(acc):
    z, r = globe()
    random.seed(11)
    bulb = mat(rgb('ffd36b'), emit=12)
    for _ in range(26):
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 0.2), random.uniform(-1, 1))).normalized()
        add('ico_sphere', bulb, subdivisions=1, radius=0.03, location=Vector((0, 0, z)) + v * (r + 0.02))

def globe_shield(acc):
    z, r = globe()
    add('uv_sphere', mat(rgb('a8d8ff'), 0.1, emit=1.2, alpha=0.22), segments=32, ring_count=16, radius=r + 0.2, location=(0, 0, z))

def go_board(acc):
    add('cube', mat(rgb('c9a06a'), 0.6), location=(0, 0, 0.95)).scale = (0.85, 0.85, 0.07)
    line = mat(rgb('3b2a17'), 0.8)
    for i in range(9):
        x = -0.72 + i * 0.18
        add('cube', line, location=(x, 0, 1.025)).scale = (0.004, 0.72, 0.002)
        add('cube', line, location=(0, x, 1.025)).scale = (0.72, 0.004, 0.002)
    random.seed(19)
    black, white = mat(rgb('151515'), 0.2), mat(rgb('f0f0ea'), 0.3)
    spots = random.sample([(i, j) for i in range(9) for j in range(9)], 26)
    for n, (i, j) in enumerate(spots):
        s = add('uv_sphere', black if n % 2 else white, segments=16, ring_count=8, radius=0.08, location=(-0.72 + i * 0.18, -0.72 + j * 0.18, 1.05))
        s.scale.z = 0.4
    add('ico_sphere', mat(acc, emit=5), subdivisions=2, radius=0.05, location=(0.18, -0.36, 1.35))

def black_hole(acc):
    add('uv_sphere', mat(rgb('000000'), 1.0), radius=0.42, location=(0, 0, 1.3))
    ring = add('torus', mat(rgb('ff9a3c'), emit=9), major_radius=0.75, minor_radius=0.13, location=(0, 0, 1.3))
    ring.rotation_euler = (math.radians(14), 0, 0)  # accretion disk, nearly edge-on
    halo = add('torus', mat(rgb('ffcf7a'), emit=4), major_radius=0.55, minor_radius=0.03, location=(0, 0.05, 1.3))
    halo.rotation_euler = (math.radians(90), 0, 0)  # light bent around the hole, facing us

def vial(acc, liquid):
    add('cylinder', mat(rgb('e8f4ff'), 0.05, glass=1), vertices=24, radius=0.3, depth=1.0, location=(0, 0, 1.0))
    add('cylinder', mat(rgb(liquid), 0.3, emit=1.5), vertices=24, radius=0.26, depth=0.6, location=(0, 0, 0.82))
    add('cylinder', mat(rgb('b9bec4'), 0.3, metal=1), vertices=24, radius=0.32, depth=0.18, location=(0, 0, 1.58))
    strand = mat(acc, emit=3)
    for i in range(16):  # a floating single strand
        t = i * 0.45
        add('ico_sphere', strand, subdivisions=1, radius=0.04, location=(0.75 + math.cos(t) * 0.12, math.sin(t) * 0.12, 0.7 + i * 0.07))

def jwst(acc):
    gold = mat(rgb('e3b04b'), 0.12, metal=1)
    for q in range(-2, 3):
        for r in range(-2, 3):
            s = -q - r
            if max(abs(q), abs(r), abs(s)) > 2 or (q, r) == (0, 0): continue
            x = 0.36 * (q + r / 2)
            y = 0.36 * (r * math.sqrt(3) / 2)
            h = add('cylinder', gold, vertices=6, radius=0.19, depth=0.05, location=(x, 0, 1.45 + y))
            h.rotation_euler = (math.radians(80), 0, math.radians(30))
    for k in range(3):  # sunshield layers
        o = add('cube', mat(rgb('c7b6e6') if k % 2 else acc, 0.3, metal=0.6), location=(0, 0.3, 0.55 + k * 0.05))
        o.scale = (1.1 - k * 0.12, 0.6 - k * 0.06, 0.01)
        o.rotation_euler = (0, 0, math.radians(45))

def protein(acc):
    random.seed(5)
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.05; cu.bevel_resolution = 3
    sp = cu.splines.new('NURBS')
    pts, p = [], Vector((0, 0, 1.2))
    for i in range(60):
        if i % 20 < 8:  # helix segment
            t = i * 1.1
            p = p + Vector((math.cos(t) * 0.12, math.sin(t) * 0.12, 0.05))
        else:
            p = p + Vector((random.uniform(-0.18, 0.18), random.uniform(-0.18, 0.18), random.uniform(-0.15, 0.12)))
        p.x, p.y, p.z = max(-0.8, min(0.8, p.x)), max(-0.6, min(0.6, p.y)), max(0.6, min(1.9, p.z))
        pts.append(p.copy())
    sp.points.add(len(pts) - 1)
    for pt, v in zip(sp.points, pts): pt.co = (*v, 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    o = bpy.data.objects.new('protein', cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(acc, 0.35, emit=0.6))
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY')
    o.location = (0, 0, 1.3); o.scale = (1.7, 1.7, 1.7)

def moon(acc, color='9a9a9a', dome=False):
    o = add('ico_sphere', mat(rgb(color), 0.95), subdivisions=4, radius=0.72, location=(0, 0, 1.15))
    bumpy(o, 0.08)
    if dome:
        d = add('uv_sphere', mat(rgb('dff3ff'), 0.05, glass=1), radius=0.2, location=(0.15, -0.35, 1.72))
        d.scale.z = 0.7
        for dx in (-0.12, 0.42):
            add('cylinder', mat(rgb('efe8da')), vertices=8, radius=0.03, depth=0.12, location=(dx, -0.42, 1.78))
    else:
        rod((0.2, -0.3, 1.78), (0.2, -0.3, 2.2), 0.01, mat(rgb('dddddd'), metal=1))
        f = add('cube', mat(acc, emit=1.5), location=(0.32, -0.3, 2.12)); f.scale = (0.12, 0.005, 0.07)
        add('ico_sphere', mat(rgb('2a6fb0'), 0.5, emit=0.6), subdivisions=3, radius=0.16, location=(-1.1, 1.2, 2.3))

def dialogue(acc):
    person = mat(rgb('efe8da'), 0.5)
    figure(-0.55, 0, 90, person); figure(0.55, 0, -90, person)
    glow = mat(acc, emit=6)
    for k, r in enumerate((0.15, 0.25, 0.35)):
        t = add('torus', glow, major_radius=r, minor_radius=0.012, location=(0, 0, 0.95))
        t.rotation_euler = (math.radians(90), 0, 0)  # face the camera

def round_table(acc):
    add('cylinder', mat(rgb('8a6a4a'), 0.6), vertices=32, radius=0.45, depth=0.06, location=(0, 0, 0.75))
    add('cylinder', mat(rgb('8a6a4a'), 0.6), vertices=12, radius=0.05, depth=0.45, location=(0, 0, 0.52))
    for k in range(4):
        a = math.radians(45 + k * 90)
        figure(math.cos(a) * 0.75, math.sin(a) * 0.75, 0, mat(rgb(['e7413c', 'efe8da', 'e7413c', 'efe8da'][k]), 0.5))
    m = add('cylinder', mat(rgb('e3b04b'), 0.3, emit=1.5), vertices=32, radius=0.2, depth=0.03, location=(0, 0, 1.25))
    m.rotation_euler = (math.radians(90), 0, 0)

def lasers(acc):
    add('ico_sphere', mat(rgb('fff4d0'), emit=40), subdivisions=2, radius=0.08, location=(0, 0, 1.25))
    beam = mat(rgb('6fa8ff'), emit=10)
    for k in range(24):
        a, b = k * 2.399, math.acos(1 - 2 * (k + 0.5) / 24)  # spread evenly on a sphere
        v = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        rod(Vector((0, 0, 1.25)) + v * 0.15, Vector((0, 0, 1.25)) + v * 1.1, 0.008, beam)
    add('cylinder', mat(rgb('e3b04b'), 0.2, metal=1), vertices=16, radius=0.07, depth=0.16, location=(0, 0, 1.25))

def tokamak(acc):
    shell = add('torus', mat(rgb('8c96a0'), 0.35, metal=1), major_radius=0.75, minor_radius=0.3, location=(0, 0, 1.15))
    shell.rotation_euler = (math.radians(20), 0, 0)
    w = shell.modifiers.new('w', 'WIREFRAME'); w.thickness = 0.025
    plasma = add('torus', mat(rgb('ff6fd8'), emit=12), major_radius=0.75, minor_radius=0.12, location=(0, 0, 1.15))
    plasma.rotation_euler = (math.radians(20), 0, 0)

def book(acc):
    page = mat(rgb('efe8da'), 0.6)
    for side in (-1, 1):
        p = add('cube', page, location=(side * 0.42, 0, 0.98)); p.scale = (0.4, 0.55, 0.02)
        p.rotation_euler = (0, math.radians(-side * 12), 0)
    add('cube', mat(acc, 0.5), location=(0, 0, 0.92)).scale = (0.86, 0.58, 0.02)
    random.seed(23)
    glyph = mat(acc, emit=5)
    for _ in range(26):
        c = add('cube', glyph, location=(random.uniform(-0.6, 0.6), random.uniform(-0.3, 0.3), random.uniform(1.15, 2.1)))
        c.scale = (0.035, 0.005, 0.035)
        c.rotation_euler = (0, random.uniform(0, 3), 0)

def tablets(acc):
    for k in range(6):
        t = add('cube', mat(acc if k % 2 else rgb('efe8da'), 0.3, emit=2.5 if k % 2 else 0.3), location=(math.cos(k) * 0.25, math.sin(k) * 0.15, 0.7 + k * 0.22))
        t.scale = (0.45, 0.3, 0.025)
        t.rotation_euler = (0, 0, k * 0.5)
    random.seed(29)
    dot = mat(acc, emit=6)
    for _ in range(40):
        add('ico_sphere', dot, subdivisions=1, radius=0.018, location=(random.uniform(-0.9, 0.9), random.uniform(-0.3, 0.6), random.uniform(0.6, 2.2)))

# ---------- motifs des réussites peu connues (ajoutées pour la mascotte, équipe C) ----------
def scaled(kind, m, loc, scale, rot=(0, 0, 0), **kw):
    o = add(kind, m, location=loc, **kw)
    o.scale, o.rotation_euler = scale, tuple(math.radians(r) for r in rot)
    return o

def m_pesa(acc):
    body = mat(rgb('2b2f36'), 0.4)
    scaled('cube', body, (-0.35, 0, 1.0), (0.22, 0.08, 0.42), (0, 0, 10))
    scaled('cube', mat(acc, 0.2, emit=3), (-0.33, -0.09, 1.2), (0.16, 0.005, 0.12), (0, 0, 10))
    key = mat(rgb('bdb5a6'), 0.5)
    for i in range(3):
        for j in range(4):
            scaled('cube', key, (-0.45 + i * 0.1, -0.1, 0.92 - j * 0.08), (0.03, 0.01, 0.025), (0, 0, 10))
    gold = mat(rgb('e3b04b'), 0.25, metal=1)
    for k in range(6):  # coins flying out of the phone
        c = add('cylinder', gold, vertices=24, radius=0.12, depth=0.025, location=(-0.05 + k * 0.17, -0.05, 1.45 + math.sin(k * 0.6) * 0.3))
        c.rotation_euler = (math.radians(70 + k * 8), math.radians(k * 15), 0)

def svalbard(acc):
    snow = mat(rgb('eef3f7'), 0.8)
    m = add('cone', snow, vertices=7, radius1=1.15, radius2=0.1, depth=1.5, location=(0, 0.35, 1.05)); bumpy(m, 0.12)
    scaled('cube', mat(rgb('6b7480'), 0.4, metal=0.8), (0, -0.4, 0.75), (0.28, 0.25, 0.4))
    scaled('cube', mat(acc, 0.3, emit=5), (0, -0.66, 0.75), (0.2, 0.005, 0.32))
    seed = mat(rgb('d9a441'), 0.5)
    random.seed(31)
    for _ in range(12):
        s = add('uv_sphere', seed, segments=10, ring_count=6, radius=0.05, location=(random.uniform(-0.8, 0.8), -0.95, 0.34))
        s.scale = (1, 0.6, 0.6)

def raspberry(acc):
    tilt = (60, 0, 0)
    scaled('cube', mat(rgb('2f8a4a'), 0.5), (0, 0, 1.15), (0.85, 0.55, 0.025), tilt)
    for x, y, s in ((-0.2, 0.05, 0.18), (0.25, -0.15, 0.12)):
        c = scaled('cube', mat(rgb('1a1a1a'), 0.3), (x, -0.05 + y * 0.5, 1.15 + y * 0.87), (s, s, 0.03), tilt)
    pin = mat(rgb('e3b04b'), 0.2, metal=1)
    for i in range(14):
        scaled('cube', pin, (-0.7 + i * 0.1, -0.22, 1.55), (0.015, 0.015, 0.06), tilt)
    for k in range(2):
        scaled('cube', mat(rgb('c9ced4'), 0.2, metal=1), (0.75, 0.05 - k * 0.15, 0.92 + k * 0.26), (0.12, 0.1, 0.07), tilt)
    add('ico_sphere', mat(acc, emit=6), subdivisions=1, radius=0.04, location=(-0.6, -0.3, 0.88))

def foldscope(acc):
    paper = mat(rgb('f1ead8'), 0.7)
    scaled('cube', paper, (-0.25, 0, 1.2), (0.45, 0.02, 0.3), (0, 0, 8))
    scaled('cube', paper, (0.3, -0.1, 1.2), (0.25, 0.02, 0.3), (0, 0, 40))
    scaled('cube', mat(acc, 0.5), (-0.25, -0.025, 1.2), (0.42, 0.005, 0.02), (0, 0, 8))
    add('uv_sphere', mat(rgb('dff3ff'), 0.02, glass=1), segments=24, ring_count=12, radius=0.07, location=(-0.25, -0.06, 1.3))
    rod((-0.25, -0.1, 1.3), (-0.25, -1.4, 1.5), 0.02, mat(rgb('fff1c0'), emit=8))
    random.seed(37)
    cell = mat(acc, 0.4, emit=2)
    for _ in range(7):
        add('ico_sphere', cell, subdivisions=2, radius=random.uniform(0.04, 0.09), location=(random.uniform(-0.9, 0.9), 0.4, random.uniform(1.6, 2.1)))

def future_library(acc):
    random.seed(41)
    for k in range(11):
        a = k / 11 * math.tau
        x, y = math.cos(a) * 0.95, math.sin(a) * 0.65 + 0.15
        add('cylinder', mat(rgb('6b4a2b'), 0.8), vertices=6, radius=0.03, depth=0.25, location=(x, y, 0.42))
        add('cone', mat(rgb('3f8a4f'), 0.7), vertices=7, radius1=0.16, radius2=0, depth=random.uniform(0.45, 0.7), location=(x, y, 0.78))
    scaled('cube', mat(acc, 0.5), (0, -0.1, 0.95), (0.3, 0.42, 0.07), (70, 0, 15))
    scaled('cube', mat(rgb('f1ead8'), 0.6), (0.02, -0.12, 0.95), (0.28, 0.4, 0.06), (70, 0, 15))
    scaled('cube', mat(rgb('e3b04b'), 0.2, metal=1, emit=1), (0, -0.14, 0.95), (0.05, 0.43, 0.08), (70, 0, 15))

def upi(acc):
    scaled('cube', mat(rgb('22262c'), 0.3), (-0.35, 0, 1.15), (0.25, 0.03, 0.5), (0, 0, 18))
    scaled('cube', mat(rgb('ffffff'), 0.4, emit=1), (-0.34, -0.035, 1.18), (0.21, 0.005, 0.42), (0, 0, 18))
    random.seed(43)
    black = mat(rgb('111111'), 0.5)
    for i in range(7):
        for j in range(7):
            if random.random() < 0.5 or (i in (0, 6) and j in (0, 6)):
                scaled('cube', black, (0.35 + (i - 3) * 0.07, -0.05, 1.25 + (j - 3) * 0.07), (0.033, 0.01, 0.033))
    scaled('cube', mat(rgb('ffffff'), 0.4), (0.35, 0, 1.25), (0.28, 0.01, 0.28))
    rod((-0.2, -0.08, 1.3), (0.1, -0.1, 1.27), 0.012, mat(acc, emit=8))
    add('ico_sphere', mat(rgb('7fd99a'), emit=6), subdivisions=2, radius=0.08, location=(-0.32, -0.1, 0.95))

def whanganui(acc):
    water = mat(rgb('3d9fd6'), 0.1, emit=1.2)
    for i in range(40):
        t = i / 39
        x = -1.15 + t * 2.3
        s = scaled('cube', water, (x, math.sin(t * 7) * 0.35, 0.32), (0.07, 0.17, 0.01), (0, 0, math.degrees(math.cos(t * 7) * 0.6)))
    hill = mat(rgb('3f7a4a'), 0.8)
    for x, y, r in ((-0.6, 0.75, 0.45), (0.5, 0.8, 0.55)):
        h = add('uv_sphere', hill, radius=r, location=(x, y, 0.3)); h.scale.z = 0.7
    figure(0.25, -0.55, 0, mat(acc, 0.5, emit=1))

def dart(acc):
    rock = mat(rgb('7b746c'), 0.9)
    big = add('ico_sphere', rock, subdivisions=4, radius=0.55, location=(0.35, 0.3, 1.25)); bumpy(big, 0.15)
    small = add('ico_sphere', rock, subdivisions=3, radius=0.17, location=(-0.45, -0.1, 1.55)); bumpy(small, 0.06)
    scaled('cube', mat(rgb('d9a441'), 0.3, metal=1), (-0.85, -0.3, 1.75), (0.07, 0.07, 0.07))
    scaled('cube', mat(rgb('2a3a6a'), 0.3, metal=0.5), (-0.85, -0.3, 1.75), (0.32, 0.01, 0.05))
    rod((-1.3, -0.45, 1.95), (-0.9, -0.31, 1.77), 0.01, mat(acc, emit=4))
    add('ico_sphere', mat(rgb('fff1c0'), emit=25), subdivisions=2, radius=0.07, location=(-0.6, -0.17, 1.62))

def scroll(acc):
    o = scaled('cylinder', mat(rgb('1b1714'), 0.95), (0, 0, 0.75), (1, 1, 1), (0, 90, 15), vertices=24, radius=0.22, depth=1.6)
    bumpy(o, 0.04)
    purple = mat(rgb('9b4dd6'), 0.3, emit=7)
    for k in range(8):  # the word « πορφύρας » glowing above the scroll
        scaled('cube', purple, (-0.55 + k * 0.155, -0.2, 1.45 + math.sin(k) * 0.03), (0.05, 0.008, 0.07 + (k % 3) * 0.02))

def brain_points(acc, seed, n, lobes, link=0.33):
    random.seed(seed)
    pts = []
    for cx, cz, rx, ry, rz in lobes:
        for _ in range(n):
            v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() * random.random() ** 0.4
            pts.append(Vector((cx + v.x * rx, v.y * ry, cz + v.z * rz)))
    dot, line = mat(acc, emit=7), mat(acc, emit=2.5)
    for p in pts: add('ico_sphere', dot, subdivisions=1, radius=0.025, location=p)
    for i, p in enumerate(pts):
        for q in pts[i + 1:i + 6]:
            if (p - q).length < link: rod(p, q, 0.005, line)

def fly_brain(acc):
    brain_points(acc, 47, 55, [(-0.45, 1.25, 0.38, 0.3, 0.32), (0.45, 1.25, 0.38, 0.3, 0.32), (0, 1.05, 0.25, 0.25, 0.2)])

def mouse_brain(acc):
    shell = add('uv_sphere', mat(rgb('cfd6de'), 0.4), segments=20, ring_count=12, radius=0.7, location=(0, 0, 1.2))
    shell.scale = (1.3, 0.85, 0.7)
    w = shell.modifiers.new('w', 'WIREFRAME'); w.thickness = 0.008
    brain_points(acc, 53, 90, [(0, 1.2, 0.8, 0.5, 0.42)], link=0.25)

def wooden_sat(acc):
    wood = mat(rgb('a8743f'), 0.8)
    add('cube', wood, location=(0, 0, 1.25)).scale = (0.22, 0.22, 0.22)
    for z in (1.08, 1.25, 1.42):
        scaled('cube', mat(rgb('7a5230'), 0.9), (0, -0.225, z), (0.22, 0.003, 0.012))
    panel = mat(rgb('1f3b70'), 0.2, metal=0.6)
    for side in (-1, 1):
        scaled('cube', panel, (side * 0.62, 0, 1.25), (0.35, 0.01, 0.18))
        rod((side * 0.22, 0, 1.25), (side * 0.28, 0, 1.25), 0.015, mat(rgb('c9ced4'), metal=1))
    rod((0, 0, 1.47), (0.1, 0, 1.75), 0.01, mat(rgb('c9ced4'), metal=1))
    add('ico_sphere', mat(rgb('2a6fb0'), 0.5, emit=0.6), subdivisions=3, radius=0.22, location=(-1.1, 1.4, 2.2))

def whale(acc):
    skin = mat(rgb('4a5260'), 0.6)
    head = add('cube', skin, location=(-0.4, 0, 1.2)); head.scale = (0.45, 0.25, 0.28)
    bpy.ops.object.modifier_add(type='BEVEL'); head.modifiers[-1].width = 0.12; head.modifiers[-1].segments = 3
    body = add('uv_sphere', skin, radius=0.4, location=(0.35, 0, 1.15)); body.scale = (1.4, 0.6, 0.6)
    tail = add('cone', skin, vertices=4, radius1=0.25, radius2=0, depth=0.4, location=(1.05, 0, 1.15)); tail.scale = (1, 0.15, 1); tail.rotation_euler = (0, math.radians(-90), 0)
    glow = mat(acc, emit=5)
    for k, r in enumerate((0.15, 0.27, 0.39)):
        t = add('torus', glow, major_radius=r, minor_radius=0.012, location=(-1.0, -0.1, 1.25))
        t.rotation_euler = (math.radians(90), 0, math.radians(80))

def debris(acc):
    joint, arm = mat(rgb('dcdfe3'), 0.3, metal=0.5), mat(rgb('efe8da'), 0.4)
    pts = [(-1.0, 0.2, 0.4), (-0.85, 0, 1.2), (-0.3, -0.1, 1.55), (0.05, -0.1, 1.35)]
    for p, q in zip(pts, pts[1:]): rod(p, q, 0.05, arm)
    for p in pts: add('uv_sphere', joint, radius=0.08, location=p)
    old = mat(rgb('8a8f96'), 0.7, metal=0.6)
    sat = add('cube', old, location=(0.4, 0, 1.25)); sat.scale = (0.2, 0.2, 0.25); sat.rotation_euler = (0.3, 0.5, 0.2)
    scaled('cube', mat(rgb('3a3f4a'), 0.5), (0.75, 0.1, 1.5), (0.3, 0.01, 0.12), (20, 0, 35))
    random.seed(59)
    for _ in range(8):
        add('ico_sphere', old, subdivisions=1, radius=random.uniform(0.02, 0.05), location=(random.uniform(-0.2, 1.1), random.uniform(-0.2, 0.4), random.uniform(1.6, 2.1)))
    add('ico_sphere', mat(acc, emit=6), subdivisions=1, radius=0.04, location=(0.05, -0.12, 1.35))

def e_plane(acc):
    white = mat(rgb('eef1f4'), 0.3)
    yaw = -40  # three-quarter view, nose toward the camera's right
    rad = math.radians(yaw)
    def at(x, y, z): return (x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad), z)
    f = add('cylinder', white, vertices=20, radius=0.14, depth=1.5, location=at(0, 0, 1.2)); f.rotation_euler = (0, math.radians(90), rad)
    n = add('uv_sphere', white, radius=0.14, location=at(0.75, 0, 1.2)); n.scale = (1.6, 1, 1); n.rotation_euler = (0, 0, rad)
    scaled('cube', white, at(0.05, 0, 1.22), (0.22, 1.0, 0.02), (0, 0, yaw))
    scaled('cube', white, at(-0.68, 0, 1.42), (0.12, 0.015, 0.2), (0, 0, yaw))
    scaled('cube', white, at(-0.68, 0, 1.25), (0.08, 0.32, 0.015), (0, 0, yaw))
    win = mat(rgb('2a3a5a'), 0.1)
    for i in range(6): add('uv_sphere', win, radius=0.035, location=at(0.45 - i * 0.16, -0.13, 1.27))
    prop = mat(acc, 0.3, emit=2)
    for side in (-1, 1):
        add('cylinder', mat(rgb('9aa3ad'), 0.3, metal=1), vertices=12, radius=0.05, depth=0.25, location=at(0.25, side * 0.55, 1.2)).rotation_euler = (0, math.radians(90), rad)
        d = add('cylinder', prop, vertices=24, radius=0.17, depth=0.01, location=at(0.39, side * 0.55, 1.2)); d.rotation_euler = (0, math.radians(90), rad)
    bolt = mat(acc, emit=9)
    z = [(0.1, 2.2), (-0.05, 1.95), (0.08, 1.95), (-0.08, 1.65)]
    for p, q in zip(z, z[1:]): rod((p[0], -0.3, p[1]), (q[0], -0.3, q[1]), 0.025, bolt)

def enzymes(acc):
    glass = mat(rgb('cfe8ff'), 0.05, glass=1)
    add('cylinder', glass, vertices=20, radius=0.22, depth=0.75, location=(-0.5, 0, 0.75))
    add('cone', glass, vertices=20, radius1=0.22, radius2=0.08, depth=0.25, location=(-0.5, 0, 1.25))
    add('cylinder', mat(acc, 0.4), vertices=20, radius=0.09, depth=0.08, location=(-0.5, 0, 1.41))
    random.seed(61)
    cube = mat(acc, 0.3, emit=3)
    for k in range(18):
        t = k / 17
        c = add('cube', cube, location=(-0.2 + t * 1.2, random.uniform(-0.2, 0.2), 0.9 + t * 0.6 + random.uniform(-0.1, 0.1)))
        c.scale = (0.05, 0.05, 0.05); c.rotation_euler = (random.random() * 3, random.random() * 3, 0)
    add('ico_sphere', mat(rgb('f2e46f'), emit=4), subdivisions=2, radius=0.09, location=(-0.15, -0.1, 1.15))

def library(acc):
    wood = mat(rgb('6b4a2b'), 0.8)
    for z in (0.55, 1.05, 1.55):
        scaled('cube', wood, (0, 0.35, z), (1.0, 0.25, 0.03))
    scaled('cube', wood, (0, 0.6, 1.1), (1.0, 0.02, 0.62))
    random.seed(67)
    dark, lit = mat(rgb('2a2320'), 0.9), mat(rgb('f28c6f'), 0.4, emit=3)
    for z in (0.67, 1.17, 1.67):
        for i in range(9):
            s = add('cylinder', lit if random.random() < 0.6 else dark, vertices=10, radius=0.08, depth=0.45, location=(-0.85 + i * 0.21, 0.35, z))
            s.rotation_euler = (math.radians(90), 0, 0)

def coral(acc):
    random.seed(71)
    colors = ['f28c6f', 'f2b544', 'e86fb0', 'ff9a3c']
    def branch(p, d, n, m):
        if n == 0: return
        q = p + d * random.uniform(0.18, 0.28)
        rod(p, q, 0.025 + n * 0.008, m)
        for _ in range(2):
            nd = (d + Vector((random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0, 0.4)))).normalized()
            branch(q, nd, n - 1, m)
    for k, x in enumerate((-0.6, 0, 0.6)):
        branch(Vector((x, 0, 0.3)), Vector((0, 0, 1)), 4, mat(rgb(colors[k]), 0.5, emit=1.2))
    for k in range(5):
        f = add('uv_sphere', mat(rgb(colors[(k + 1) % 4]), 0.3, emit=0.6), segments=12, ring_count=6, radius=0.06, location=(random.uniform(-0.9, 0.9), -0.4, random.uniform(1.2, 2.0)))
        f.scale = (1.8, 0.6, 0.9)

def river_rights(acc):
    metal = mat(rgb('e3b04b'), 0.25, metal=1)
    rod((0, 0, 0.3), (0, 0, 1.6), 0.03, metal)
    rod((-0.75, 0, 1.6), (0.75, 0, 1.6), 0.025, metal)
    for x in (-0.65, 0.65):
        rod((x, 0, 1.6), (x, 0, 1.25), 0.006, metal)
        scaled('cylinder', metal, (x, 0, 1.22), (1, 1, 1), vertices=24, radius=0.25, depth=0.03)
    drop = add('uv_sphere', mat(rgb('3d9fd6'), 0.05, emit=2), radius=0.14, location=(-0.65, 0, 1.38)); drop.scale.z = 1.3
    add('cone', mat(rgb('3d9fd6'), 0.05, emit=2), vertices=16, radius1=0.12, radius2=0, depth=0.2, location=(-0.65, 0, 1.6))
    leaf = add('uv_sphere', mat(rgb('5fa35a'), 0.5, emit=0.8), radius=0.16, location=(0.65, -0.05, 1.42)); leaf.scale = (0.7, 0.15, 1.2); leaf.rotation_euler = (0, math.radians(25), 0)

def hope(acc):
    mars = add('ico_sphere', mat(rgb('b5532e'), 0.95), subdivisions=4, radius=0.6, location=(0.2, 0.3, 1.1)); bumpy(mars, 0.05)
    o = add('torus', mat(acc, emit=3), major_radius=0.95, minor_radius=0.008, location=(0.2, 0.3, 1.1)); o.rotation_euler = (math.radians(75), 0, math.radians(10))
    probe = add('cylinder', mat(rgb('e3b04b'), 0.3, metal=1), vertices=6, radius=0.12, depth=0.2, location=(-0.7, -0.4, 1.55))
    for side in (-1, 1):
        scaled('cube', mat(rgb('1f3b70'), 0.2, metal=0.6), (-0.7 + side * 0.33, -0.4, 1.55), (0.2, 0.01, 0.1))

# id -> (motif, alt text)
EXHIBITS = {
    'm-pesa': (m_pesa, "Illustration 3D : un vieux téléphone à touches d'où s'envolent des pièces dorées."),
    'reserve-graines-svalbard': (svalbard, "Illustration 3D : une montagne enneigée percée d'une porte lumineuse bleue, avec des graines dorées devant."),
    'raspberry-pi': (raspberry, "Illustration 3D : une petite carte électronique verte avec ses puces noires et sa rangée de broches dorées."),
    'foldscope': (foldscope, "Illustration 3D : un microscope en papier plié avec une minuscule lentille, et des cellules bleues qui flottent au-dessus."),
    'future-library': (future_library, "Illustration 3D : un cercle de jeunes sapins autour d'un livre fermé, scellé par un ruban doré."),
    'upi-inde': (upi, "Illustration 3D : un téléphone qui scanne un QR code noir et blanc, relié par un trait de lumière violette."),
    'fleuve-whanganui': (whanganui, "Illustration 3D : un fleuve bleu qui serpente entre des collines vertes, avec une petite personne violette sur la rive."),
    'dart-asteroide': (dart, "Illustration 3D : une petite sonde dorée qui percute un caillou en orbite autour d'un astéroïde gris, dans un éclair de lumière."),
    'rouleaux-herculanum': (scroll, "Illustration 3D : un rouleau de papyrus noir et carbonisé, au-dessus duquel brillent des lettres pourpres."),
    'cerveau-mouche': (fly_brain, "Illustration 3D : un nuage de points lumineux violets reliés par des fils fins, en forme de cerveau de mouche."),
    'satellites-en-bois': (wooden_sat, "Illustration 3D : un satellite cube en bois avec deux panneaux solaires bleus, et la Terre au loin."),
    'dictionnaire-cachalots': (whale, "Illustration 3D : un cachalot gris à la grosse tête carrée, devant lequel partent des cercles de son verts."),
    'debris-spatiaux': (debris, "Illustration 3D : un bras robot blanc qui attrape un vieux satellite gris, entouré de petits débris."),
    'avion-electrique': (e_plane, "Illustration 3D : un petit avion blanc à hélices, avec un éclair vert lumineux au-dessus."),
    'recyclage-enzymes': (enzymes, "Illustration 3D : une bouteille en plastique transparente qui se défait en petits cubes verts lumineux."),
    'cerveau-souris': (mouse_brain, "Illustration 3D : la forme d'un cerveau en fils gris, remplie de points lumineux orange reliés entre eux."),
    'bibliotheque-herculanum': (library, "Illustration 3D : une étagère en bois remplie de rouleaux, dont beaucoup brillent d'une lumière orange."),
    'coraux-resistants': (coral, "Illustration 3D : des coraux branchus orange, jaune et rose, avec de petits poissons colorés autour."),
    'fleuves-ont-des-droits': (river_rights, "Illustration 3D : une balance de la justice dorée, avec une goutte d'eau bleue d'un côté et une feuille verte de l'autre."),
    'sonde-hope-mars': (hope, "Illustration 3D : une sonde dorée aux panneaux bleus en orbite autour de la planète Mars, rouge et bosselée."),
    'crispr-cas9': (lambda a: helix(a, cut=True), "Illustration 3D : une double hélice d'ADN bleue et blanche, coupée en son milieu par une lame de lumière dorée."),
    'rosetta-philae': (comet, "Illustration 3D : un petit atterrisseur doré, posé sur ses trois pieds au-dessus d'une comète grise et bosselée."),
    'boson-de-higgs': (higgs, "Illustration 3D : des anneaux métalliques de détecteur emboîtés, avec des traits de lumière bleue qui jaillissent d'un point central."),
    'ondes-gravitationnelles': (ripples, "Illustration 3D : deux petites sphères côte à côte au centre de cercles de lumière bleue de plus en plus grands, comme des ondes."),
    'accord-de-paris': (globe_band, "Illustration 3D : la Terre en bleu et vert, entourée d'un anneau lumineux qui la protège."),
    'alphago': (go_board, "Illustration 3D : un plateau de go en bois avec des pierres noires et blanches, et un point lumineux violet au-dessus d'une intersection."),
    'trou-noir-image': (black_hole, "Illustration 3D : une sphère noire entourée d'un anneau orange brillant, comme la première image du trou noir de M87."),
    'vaccins-arn': (lambda a: vial(a, 'b48cf2'), "Illustration 3D : un flacon de vaccin en verre au liquide violet, à côté d'un brin d'ARN en spirale lumineuse."),
    'jwst-premieres-images': (jwst, "Illustration 3D : le miroir doré du télescope James Webb, fait de 18 hexagones, au-dessus de son pare-soleil en couches."),
    'alphafold': (protein, "Illustration 3D : une chaîne de protéine violette repliée en spirales et en boucles."),
    'retour-lune': (moon, "Illustration 3D : la Lune grise avec un petit drapeau planté sur le dessus, et la Terre bleue au loin."),
    'traduction-langue-des-signes': (dialogue, "Illustration 3D : deux personnes face à face, reliées par des cercles de lumière verte, comme une conversation traduite."),
    'oceans-proteges': (globe_ocean, "Illustration 3D : la Terre entourée de trois anneaux verts lumineux qui représentent les zones marines protégées."),
    'paludisme-recul': (lambda a: vial(a, '7fd99a'), "Illustration 3D : un flacon de vaccin en verre au liquide vert, à côté d'une spirale lumineuse."),
    'electricite-pour-tous': (globe_lights, "Illustration 3D : la Terre parsemée de petites lumières jaunes, une par village enfin éclairé."),
    'humains-sur-mars': (lambda a: moon(a, 'b5532e', dome=True), "Illustration 3D : la planète Mars rouge avec un petit dôme de verre et deux minuscules silhouettes posés sur le dessus."),
    'couche-ozone': (globe_shield, "Illustration 3D : la Terre protégée par une bulle de verre bleu clair, comme la couche d'ozone."),
    'ecole-toutes-langues': (book, "Illustration 3D : un livre ouvert d'où s'envolent de petits signes lumineux orange."),
    'fusion-electricite': (tokamak, "Illustration 3D : un réacteur à fusion en forme d'anneau métallique, traversé par un anneau de plasma rose."),
    'memoire-commune': (tablets, "Illustration 3D : une pile de tablettes lumineuses orange et blanches qui s'élève, entourée de points de lumière."),
    'quartet-tunisien': (round_table, "Illustration 3D : quatre personnages en rouge et blanc autour d'une table ronde, avec une médaille dorée au centre."),
    'fusion-ignition': (lasers, "Illustration 3D : des dizaines de faisceaux laser bleus qui convergent vers un point lumineux central."),
}

def setup(acc):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    add('cylinder', mat(rgb('262d38'), 0.7), vertices=48, radius=1.25, depth=0.3, location=(0, 0, 0.15))
    add('plane', mat(rgb('12161c'), 0.5), size=60)
    bpy.ops.object.light_add(type='AREA', location=(2.5, -3, 4)); L = bpy.context.object
    L.data.energy, L.data.size = 500, 3; L.rotation_euler = (math.radians(40), 0, math.radians(40))
    bpy.ops.object.light_add(type='AREA', location=(-2, 2.5, 3)); R = bpy.context.object
    R.data.energy, R.data.color = 350, acc; R.rotation_euler = (math.radians(-50), 0, math.radians(-140))
    bpy.ops.object.empty_add(location=(0, 0, 1.2)); target = bpy.context.object
    bpy.ops.object.camera_add(location=(0, -4.6, 2.0)); cam = bpy.context.object
    cam.data.lens = 50
    c = cam.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    sc.camera = cam
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (*rgb('12161c'), 1)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = d.type != 'CPU'
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
    sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1024, 768
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.quality = 82

content = json.load(open(os.path.join(ROOT, 'content', 'exhibits.json'), encoding='utf8'))
for e in content['exhibits']:
    if e['id'] not in EXHIBITS or (only and e['id'] not in only): continue
    motif, alt = EXHIBITS[e['id']]
    acc = rgb(ACCENT[e['room']])
    setup(acc)
    motif(acc)
    bpy.context.scene.render.filepath = os.path.join(OUT, e['id'] + '.webp')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', e['id'], flush=True)

json.dump({k: v[1] for k, v in EXHIBITS.items()}, open(os.path.join(ROOT, 'blender', 'alt.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=2)
