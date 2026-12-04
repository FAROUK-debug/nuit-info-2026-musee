# One studio photo per exhibit (realistic look: HDRI studio light, seamless backdrop, stone plinth,
# 85 mm lens with depth of field, bevelled smooth shapes), rendered with Cycles on the GPU.
# Studio light: Poly Haven "studio_small_09" (CC0), downloaded next to the repo:
#   curl -L -o ../hdri/studio_small_09_2k.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_09_2k.hdr
# (without it the renders still work, with plain studio lights only).
# Run from the repo root:
#   blender --background --python blender/render_exhibits.py -- [exhibit-id ...]
# Writes public/assets/exhibits/<id>.webp and blender/alt.json (the alt text of each image).
import bpy, sys, os, json, math, random
from mathutils import Vector

ROOT = os.getcwd()
OUT = os.path.join(ROOT, 'public', 'assets', 'exhibits')
os.makedirs(OUT, exist_ok=True)
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

HDRI = os.path.join(ROOT, '..', 'hdri', 'studio_small_09_2k.hdr')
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
    if not glass and not emit:  # real surfaces are never perfectly even: a little roughness noise
        nt = m.node_tree
        noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 60.0; noise.inputs['Detail'].default_value = 8.0
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.inputs['To Min'].default_value = max(0.02, rough - 0.12); ramp.inputs['To Max'].default_value = min(1.0, rough + 0.12)
        nt.links.new(noise.outputs['Fac'], ramp.inputs['Value']); nt.links.new(ramp.outputs['Result'], b.inputs['Roughness'])
        if not metal and rough < 0.45:  # plastics and lacquers get a clear coat
            b.inputs['Coat Weight'].default_value = 0.4
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb_, 1)
        b.inputs['Emission Strength'].default_value = emit * 0.35  # AgX washes strong glow to white
    if glass:
        b.inputs['Transmission Weight'].default_value = glass
        b.inputs['IOR'].default_value = 1.47
    b.inputs['Alpha'].default_value = alpha
    return m

def add(kind, m, **kw):
    # Smooth curves for a photo look (the motifs were written low-poly)
    if kind in ('cylinder', 'cone') and 8 <= kw.get('vertices', 32) < 48: kw['vertices'] = 48  # 3-7 sides are real shapes (hexagons...)
    if kind == 'torus': kw.setdefault('major_segments', 96); kw.setdefault('minor_segments', 24)
    if kind == 'uv_sphere': kw['segments'], kw['ring_count'] = max(kw.get('segments', 32), 48), max(kw.get('ring_count', 16), 24)
    if kind == 'ico_sphere': kw['subdivisions'] = max(kw.get('subdivisions', 2), 3)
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

# ---------- realistic hero models (built from reference photos of the real objects) ----------
def group(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Parent objects to an empty, then place and turn the whole model at once."""
    bpy.ops.object.empty_add(location=(0, 0, 0)); e = bpy.context.object
    for o in objs: o.parent = e
    e.location = loc; e.rotation_euler = tuple(math.radians(v) for v in rot); e.scale = (scale,) * 3
    return e

def box(m, loc, size, rot=(0, 0, 0)):
    return scaled('cube', m, loc, tuple(v / 2 for v in size), rot)

GOLD = lambda: mat((1.0, 0.71, 0.29), 0.14, metal=1)
STEEL = lambda r=0.3: mat((0.8, 0.8, 0.82), r, metal=1)

def foil(rgb_):  # crinkled insulation foil (spacecraft)
    m = mat(rgb_, 0.22, metal=1)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 45
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    nt.links.new(v.outputs['Distance'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def solar_cells():  # dark blue photovoltaic cells
    return mat((0.015, 0.03, 0.09), 0.12, metal=0.3)

def jwst_real(acc):
    gold, parts = GOLD(), []
    back = mat((0.03, 0.03, 0.035), 0.5)
    for q in range(-2, 3):  # 18 hexagonal segments: two rings around an empty centre
        for rr in range(-2, 3):
            if max(abs(q), abs(rr), abs(-q - rr)) > 2 or (q, rr) == (0, 0): continue
            x, z = 0.3 * (q + rr / 2), 0.3 * rr * math.sqrt(3) / 2
            y = 0.06 * (x * x + z * z)  # slightly concave, like the real mirror
            h = add('cylinder', gold, vertices=6, radius=0.165, depth=0.03, location=(x, y, z))
            h.rotation_euler = (math.radians(90), 0, math.radians(30))
            b = add('cylinder', back, vertices=6, radius=0.172, depth=0.06, location=(x, y + 0.045, z))
            b.rotation_euler = h.rotation_euler
            parts += [h, b]
    sec = add('cylinder', STEEL(0.1), vertices=48, radius=0.07, depth=0.03, location=(0, -0.95, 0)); sec.rotation_euler = (math.radians(90), 0, 0)
    parts.append(sec)
    for a in (90, 210, 330):  # three struts holding the secondary mirror
        p = (math.cos(math.radians(a)) * 0.62, 0.02, math.sin(math.radians(a)) * 0.62)
        parts.append(rod(p, (0, -0.94, 0), 0.012, mat((0.1, 0.1, 0.11), 0.4)))
    mirror = group(parts, (0, 0, 1.55), (-12, 0, 0))
    shield = []
    for k in range(5):  # five-layer sunshield, silvery Kapton with a violet tint
        o = add('cylinder', mat((0.78, 0.7, 0.88), 0.18 + k * 0.03, metal=0.85), vertices=4, radius=1.25 - k * 0.04, depth=0.006, location=(0, 0, k * 0.045))
        o.scale = (1.0, 0.62, 1)
        shield.append(o)
    shield.append(box(foil((0.75, 0.55, 0.25)), (0, 0, -0.16), (0.42, 0.42, 0.26)))  # spacecraft bus under the shield
    group(shield, (0, 0.25, 0.72), (0, 0, 0))
    rod((0, 0.05, 0.78), (0, 0.05, 1.2), 0.035, mat((0.08, 0.08, 0.09), 0.4))  # tower to the mirror

def raspberry_real(acc):
    parts = []
    pcb = mat((0.03, 0.28, 0.09), 0.32)
    parts.append(box(pcb, (0, 0, 0), (0.85, 0.56, 0.016)))
    parts.append(box(STEEL(0.35), (-0.1, 0.02, 0.022), (0.15, 0.15, 0.025)))  # processor under its metal lid
    parts.append(box(mat((0.02, 0.02, 0.02), 0.35), (0.12, 0.05, 0.016), (0.12, 0.1, 0.014)))  # memory chip
    parts.append(box(mat((0.02, 0.02, 0.02), 0.5), (-0.13, 0.245, 0.025), (0.51, 0.05, 0.03)))  # 40-pin header
    pin = GOLD()
    for i in range(20):
        for j in range(2):
            parts.append(box(pin, (-0.37 + i * 0.0254, 0.233 + j * 0.0254, 0.06), (0.0064, 0.0064, 0.06)))
    port, hole = STEEL(0.25), mat((0.01, 0.01, 0.01), 0.6)
    for k in range(2):  # two double USB stacks, then the Ethernet jack, on the short edge
        y = -0.17 + k * 0.17
        parts.append(box(port, (0.36, y, 0.085), (0.18, 0.135, 0.155)))
        for dz in (0.045, 0.125):
            parts.append(box(mat((0.1, 0.3, 0.8) if k else (0.02, 0.02, 0.02), 0.4), (0.452, y, dz), (0.01, 0.1, 0.04)))
    parts.append(box(port, (0.355, 0.17, 0.075), (0.2, 0.16, 0.135)))
    parts.append(box(hole, (0.457, 0.17, 0.07), (0.01, 0.12, 0.09)))
    for x in (-0.33, -0.2):  # micro-HDMI and USB-C on the long edge
        parts.append(box(port, (x, -0.27, 0.02), (0.07, 0.05, 0.03)))
    parts.append(box(port, (-0.06, -0.27, 0.022), (0.09, 0.06, 0.034)))
    for x, y in ((-0.385, -0.235), (0.195, -0.235), (-0.385, 0.255), (0.195, 0.255)):  # mounting holes
        h = add('torus', GOLD(), major_radius=0.02, minor_radius=0.006, location=(x, y, 0.009))
        parts.append(h)
    group(parts, (0, 0, 1.05), (38, 0, -20), 1.9)

def philae_real(acc):
    rock = mat((0.03, 0.028, 0.027), 0.92)  # comet 67P is darker than charcoal
    nt = rock.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18; n.inputs['Detail'].default_value = 12
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6
    nt.links.new(n.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    for loc, rad, sc_ in (((-0.2, 0.25, 0.85), 0.55, (1.2, 1, 0.85)), ((0.45, 0.35, 0.92), 0.42, (1, 1, 1))):  # two-lobed nucleus
        c = add('ico_sphere', rock, subdivisions=6, radius=rad, location=loc); c.scale = sc_
        for kind, size, strength in (('VORONOI', 0.35, 0.22), ('CLOUDS', 0.12, 0.05)):
            tex = bpy.data.textures.new('t', kind); tex.noise_scale = size
            d = c.modifiers.new('d', 'DISPLACE'); d.texture, d.strength = tex, strength
    parts = []
    parts.append(box(solar_cells(), (0, 0, 0.12), (0.34, 0.3, 0.2)))  # body with solar cells
    parts.append(box(foil((0.85, 0.62, 0.25)), (0, 0, 0.0), (0.36, 0.32, 0.05)))  # gold foil base plate
    leg = STEEL(0.35)
    for a in (90, 210, 330):  # three legs ending in round feet
        ax, ay = math.cos(math.radians(a)), math.sin(math.radians(a))
        parts.append(rod((ax * 0.12, ay * 0.12, -0.02), (ax * 0.32, ay * 0.32, -0.24), 0.012, leg))
        f = add('cylinder', leg, vertices=24, radius=0.05, depth=0.015, location=(ax * 0.33, ay * 0.33, -0.25)); parts.append(f)
    parts.append(rod((0.1, 0.1, 0.22), (0.18, 0.12, 0.5), 0.006, STEEL(0.2)))  # antenna
    group(parts, (-0.2, 0.1, 1.55), (6, -8, 25))

# ---------- shared realistic surfaces (procedural, object coordinates: no UV needed) ----------
def _nodes(m):
    nt = m.node_tree
    return nt, nt.nodes['Principled BSDF'], nt.nodes, nt.links

def _coord(nt, scale=1.0):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector']

def _ramp(nt, fac, stops):
    cr = nt.nodes.new('ShaderNodeValToRGB')
    els = cr.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = els.new(p); e.color = (*c, 1)
    nt.links.new(fac, cr.inputs['Fac'])
    return cr.outputs['Color']

def _noise(nt, vec, scale, detail=8, rough=0.55):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = scale, detail, rough
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']

def _bump(nt, b, height, strength):
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    nt.links.new(height, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def surface(stops, scale, rough=0.85, bump=0.3, craters=0.0):
    """Colour from noise through a colour ramp, matching bump; optional craters (Voronoi)."""
    m = bpy.data.materials.new('s'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    v = _coord(nt)
    fac = _noise(nt, v, scale)
    l.new(_ramp(nt, fac, stops), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    height = fac
    if craters:
        vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = craters
        l.new(v, vo.inputs['Vector'])
        mr = n.new('ShaderNodeMapRange'); mr.inputs['From Max'].default_value = 0.35
        l.new(vo.outputs['Distance'], mr.inputs['Value'])
        mx = n.new('ShaderNodeMath'); mx.operation = 'ADD'
        l.new(fac, mx.inputs[0]); l.new(mr.outputs['Result'], mx.inputs[1])
        height = mx.outputs[0]
    _bump(nt, b, height, bump)
    return m

MOON = lambda: surface([(0.3, (0.07, 0.07, 0.07)), (0.55, (0.2, 0.2, 0.19)), (0.75, (0.33, 0.32, 0.3))], 3.5, 0.95, 0.45, craters=9)
MARS = lambda: surface([(0.3, (0.12, 0.04, 0.02)), (0.5, (0.38, 0.12, 0.04)), (0.7, (0.55, 0.24, 0.1))], 3.0, 0.92, 0.35, craters=7)
ROCK = lambda: surface([(0.35, (0.025, 0.024, 0.023)), (0.65, (0.09, 0.085, 0.08))], 6.0, 0.93, 0.7, craters=5)
CONCRETE = lambda: surface([(0.3, (0.12, 0.12, 0.12)), (0.7, (0.2, 0.2, 0.19))], 25.0, 0.8, 0.15)
VELVET = lambda c: (lambda m: (m.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].__setattr__('default_value', 1.0), m)[1])(mat(c, 0.9))

def wood(c1=(0.35, 0.2, 0.09), c2=(0.18, 0.09, 0.04)):
    m = bpy.data.materials.new('wood'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14)
    tc = n.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    w = n.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'
    w.inputs['Scale'].default_value, w.inputs['Distortion'].default_value, w.inputs['Detail'].default_value = 6, 8, 4
    l.new(mp.outputs['Vector'], w.inputs['Vector'])
    l.new(_ramp(nt, w.outputs['Fac'], [(0.2, c2), (0.8, c1)]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    _bump(nt, b, w.outputs['Fac'], 0.08)
    return m

def earth(lights=False):
    """Ocean and continents from noise, ice at the poles, optional city lights on land."""
    m = bpy.data.materials.new('earth'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    v = _coord(nt)
    land = _noise(nt, v, 1.6, 10, 0.6)
    mask = n.new('ShaderNodeMapRange'); mask.inputs['From Min'].default_value, mask.inputs['From Max'].default_value = 0.5, 0.53
    l.new(land, mask.inputs['Value'])
    landcol = _ramp(nt, _noise(nt, v, 6), [(0.4, (0.025, 0.07, 0.015)), (0.65, (0.08, 0.1, 0.035)), (0.85, (0.28, 0.24, 0.13))])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (0.005, 0.025, 0.09, 1)
    l.new(mask.outputs['Result'], mix.inputs['Factor']); l.new(landcol, mix.inputs['B'])
    sep = n.new('ShaderNodeSeparateXYZ'); l.new(v, sep.inputs['Vector'])
    ab = n.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; l.new(sep.outputs['Z'], ab.inputs[0])
    ice = n.new('ShaderNodeMapRange'); ice.inputs['From Min'].default_value, ice.inputs['From Max'].default_value = 0.8, 0.86
    l.new(ab.outputs[0], ice.inputs['Value'])
    mix2 = n.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.inputs['B'].default_value = (0.85, 0.88, 0.9, 1)
    l.new(ice.outputs['Result'], mix2.inputs['Factor']); l.new(mix.outputs['Result'], mix2.inputs['A'])
    l.new(mix2.outputs['Result'], b.inputs['Base Color'])
    rough = n.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value, rough.inputs['To Max'].default_value = 0.25, 0.85
    l.new(mask.outputs['Result'], rough.inputs['Value']); l.new(rough.outputs['Result'], b.inputs['Roughness'])
    if lights:  # many small lights on land: a village each
        city = n.new('ShaderNodeTexVoronoi'); city.inputs['Scale'].default_value = 40; l.new(v, city.inputs['Vector'])
        dot = n.new('ShaderNodeMapRange'); dot.inputs['From Min'].default_value, dot.inputs['From Max'].default_value = 0.12, 0.05
        l.new(city.outputs['Distance'], dot.inputs['Value'])
        mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        l.new(dot.outputs['Result'], mul.inputs[0]); l.new(mask.outputs['Result'], mul.inputs[1])
        b.inputs['Emission Color'].default_value = (1.0, 0.7, 0.3, 1)
        x8 = n.new('ShaderNodeMath'); x8.operation = 'MULTIPLY'; x8.inputs[1].default_value = 8
        l.new(mul.outputs[0], x8.inputs[0]); l.new(x8.outputs[0], b.inputs['Emission Strength'])
    return m

def clouds():
    m = bpy.data.materials.new('clouds'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    v = _coord(nt)
    c = n.new('ShaderNodeMapRange'); c.inputs['From Min'].default_value, c.inputs['From Max'].default_value = 0.52, 0.72
    l.new(_noise(nt, v, 2.5, 12, 0.65), c.inputs['Value'])
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.9
    l.new(c.outputs['Result'], b.inputs['Alpha'])
    return m

def planet(m, loc, r, tilt=(20, 0, 30), cloud=False):
    p = add('uv_sphere', m, radius=r, location=loc); p.rotation_euler = tuple(math.radians(a) for a in tilt)
    if cloud:
        c = add('uv_sphere', clouds(), radius=r * 1.015, location=loc); c.rotation_euler = p.rotation_euler
    return p

def text(body, loc, size, m, rot=(90, 0, 0), align='CENTER', extrude=0.0):
    bpy.ops.object.text_add(location=loc); t = bpy.context.object
    t.data.body, t.data.size, t.data.align_x, t.data.extrude = body, size, align, extrude
    t.rotation_euler = tuple(math.radians(a) for a in rot)
    t.data.materials.append(m)
    return t

def screen(c, strength=2.5):
    m = mat(c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def rbox(m, loc, size, radius, rot=(0, 0, 0), seg=6):
    """Box with rounded edges (phones, cases): a bevel modifier on a scaled cube."""
    o = box(m, loc, size, rot)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('round', 'BEVEL'); bv.width, bv.segments = radius, seg
    return o

# ---------- realistic versions of the symbolic motifs ----------
def globe_r(z=1.25, r=0.7, lights=False):
    planet(earth(lights), (0, 0, z), r, (23, 0, 200), cloud=not lights)
    return z, r

def globe_shield_r(acc):
    z, r = globe_r()
    g = add('uv_sphere', mat((0.75, 0.88, 1.0), 0.02, glass=1), radius=r + 0.16, location=(0, 0, z))
    g.modifiers.new('s', 'SOLIDIFY').thickness = 0.01

def globe_lights_r(acc):
    globe_r(lights=True)

def moon_r(acc):
    planet(MOON(), (0, 0, 1.12), 0.72, (10, 0, 0))
    rod((0.18, -0.38, 1.7), (0.18, -0.38, 2.12), 0.006, STEEL(0.25))  # flag on its horizontal rod, like on the Moon
    rod((0.18, -0.38, 2.1), (0.42, -0.38, 2.1), 0.004, STEEL(0.25))
    box(mat((0.92, 0.92, 0.9), 0.7), (0.3, -0.38, 2.03), (0.24, 0.004, 0.14))
    planet(earth(), (-0.95, 1.8, 1.95), 0.18, cloud=True)

def mars_r(acc):
    planet(MARS(), (0, 0, 1.12), 0.72, (25, 0, 0))
    d = add('uv_sphere', mat((0.9, 0.95, 1.0), 0.03, glass=1), radius=0.16, location=(0.05, -0.42, 1.68)); d.scale.z = 0.75
    box(mat((0.9, 0.9, 0.88), 0.4), (0.3, -0.38, 1.72), (0.14, 0.1, 0.1))  # habitat module
    for dx in (-0.1, 0.2):  # astronauts: small white suits with gold visors
        add('cylinder', mat((0.92, 0.92, 0.9), 0.6), vertices=24, radius=0.025, depth=0.08, location=(dx, -0.58, 1.66))
        add('uv_sphere', GOLD(), radius=0.02, location=(dx, -0.58, 1.72))

def hope_r(acc):
    planet(MARS(), (0.25, 0.4, 1.1), 0.65, (25, 0, 40))
    parts = [add('cylinder', foil((0.85, 0.62, 0.25)), vertices=6, radius=0.13, depth=0.22, location=(0, 0, 0))]
    for a in (0, 120, 240):  # three solar wings
        ax, ay = math.cos(math.radians(a)), math.sin(math.radians(a))
        p = box(solar_cells(), (ax * 0.34, ay * 0.34, 0), (0.36, 0.14, 0.01), (0, 0, a))
        parts.append(p)
    dish = add('uv_sphere', mat((0.92, 0.92, 0.9), 0.3), radius=0.12, location=(0, 0, 0.14)); dish.scale.z = 0.3
    parts.append(dish)
    group(parts, (-0.75, -0.55, 1.75), (60, 10, 20))

def helix_r(acc):
    """DNA: two smooth backbones and coloured base pairs, cut in the middle by a thin beam (Cas9)."""
    for phase, col in ((0, (0.85, 0.88, 0.92)), (math.pi, (0.12, 0.35, 0.7))):
        cu = bpy.data.curves.new('dna', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.035; cu.bevel_resolution = 6
        sp = cu.splines.new('NURBS'); pts = []
        for i in range(70):
            t = i * 0.18 + phase
            pts.append((math.cos(t) * 0.36, math.sin(t) * 0.36, 0.42 + i * 0.022))
        sp.points.add(len(pts) - 1)
        for pt, v in zip(sp.points, pts): pt.co = (*v, 1)
        sp.use_endpoint_u, sp.order_u = True, 4
        o = bpy.data.objects.new('dna', cu); bpy.context.collection.objects.link(o)
        o.data.materials.append(mat(col, 0.25))
    pairs = [(0.85, 0.3, 0.25), (0.95, 0.75, 0.2), (0.3, 0.7, 0.4), (0.35, 0.45, 0.85)]
    for i in range(0, 70, 3):
        if 31 <= i <= 37: continue  # the cut
        t, z = i * 0.18, 0.42 + i * 0.022
        p, q = (math.cos(t) * 0.36, math.sin(t) * 0.36, z), (-math.cos(t) * 0.36, -math.sin(t) * 0.36, z)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z)
        rod(p, mid, 0.016, mat(pairs[i % 4], 0.35)); rod(mid, q, 0.016, mat(pairs[(i + 2) % 4], 0.35))
    blade = box(screen((1.0, 0.75, 0.3), 6), (0, 0, 1.17), (1.3, 0.006, 0.012), (0, 8, 20))

def black_hole_r(acc):
    """Like the EHT image: a black shadow inside a glowing orange ring, brighter on one side."""
    add('uv_sphere', mat((0, 0, 0), 1.0), radius=0.38, location=(0, 0, 1.3))
    m = bpy.data.materials.new('disk'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    v = _coord(nt)
    sep = n.new('ShaderNodeSeparateXYZ'); l.new(v, sep.inputs['Vector'])
    side = n.new('ShaderNodeMapRange'); side.inputs['From Min'].default_value, side.inputs['From Max'].default_value = 1, -1
    side.inputs['To Min'].default_value, side.inputs['To Max'].default_value = 0.6, 6.0
    l.new(sep.outputs['X'], side.inputs['Value'])
    sw = n.new('ShaderNodeMath'); sw.operation = 'MULTIPLY'
    l.new(side.outputs['Result'], sw.inputs[0]); l.new(_noise(nt, v, 4, 6), sw.inputs[1])
    b.inputs['Base Color'].default_value = (0.01, 0.005, 0.0, 1)  # all its light is its own glow
    b.inputs['Emission Color'].default_value = (1.0, 0.35, 0.05, 1)
    l.new(sw.outputs[0], b.inputs['Emission Strength'])
    ring = add('torus', m, major_radius=0.6, minor_radius=0.11, location=(0, 0, 1.3)); ring.scale = (1, 1, 0.45)
    ring.rotation_euler = (math.radians(80), 0, math.radians(8))

def glasses_r(acc):
    """Translation glasses on a display stand, with live subtitles floating in front of the lenses."""
    frame, lens = mat((0.02, 0.02, 0.025), 0.3), mat((0.6, 0.75, 0.7), 0.02, glass=1)
    parts = []
    for side in (-1, 1):
        parts.append(rbox(frame, (side * 0.27, 0, 0), (0.44, 0.05, 0.3), 0.1))
        parts.append(rbox(lens, (side * 0.27, -0.03, 0), (0.38, 0.01, 0.24), 0.08))
        parts.append(box(frame, (side * 0.49, 0.38, 0.06), (0.03, 0.76, 0.04)))  # temples
    parts.append(box(frame, (0, 0, 0.06), (0.12, 0.04, 0.04)))
    parts.append(box(STEEL(0.2), (0.49, 0.02, 0.05), (0.035, 0.08, 0.06)))  # tiny camera that sees the hands
    group(parts, (0, 0, 1.05), (-8, 0, 12))
    add('cylinder', mat((0.85, 0.83, 0.8), 0.4), vertices=48, radius=0.05, depth=0.7, location=(0, 0.25, 0.65))  # stand
    holo = screen((0.45, 1.0, 0.65), 3)
    text('Bonjour, tu vas bien ?', (0, -0.35, 1.45), 0.11, holo)
    box(mat((0.45, 1.0, 0.65), 0.1, glass=0.6), (0, -0.33, 1.49), (1.3, 0.004, 0.22))

def medal_r(acc):
    """The Nobel Peace Prize medal in its open case, for the Tunisian Quartet."""
    velvet = pbr('velour_velvet', 3.0, (0.6, 0.05, 0.08))
    rbox(mat((0.03, 0.02, 0.02), 0.35), (0, 0, 0.42), (1.0, 0.8, 0.22), 0.03)  # case base (lacquered)
    box(velvet, (0, 0, 0.535), (0.92, 0.72, 0.02))
    lid = rbox(mat((0.03, 0.02, 0.02), 0.35), (0, 0.48, 0.9), (1.0, 0.1, 0.8), 0.03)
    box(velvet, (0, 0.425, 0.9), (0.92, 0.02, 0.72))
    gold = GOLD()
    med = add('cylinder', gold, vertices=96, radius=0.3, depth=0.04, location=(0, 0, 0))
    rim = add('torus', gold, major_radius=0.3, minor_radius=0.018, location=(0, 0, 0.02))
    face = add('uv_sphere', mat((1.0, 0.71, 0.29), 0.3, metal=1), radius=0.2, location=(0, 0, 0)); face.scale.z = 0.12  # relief
    t = text('PRO PACE', (0, -0.12, 0.045), 0.07, mat((0.6, 0.4, 0.15), 0.3, metal=1), rot=(0, 0, 0), extrude=0.003)
    group([med, rim, face, t], (0, -0.05, 0.85), (72, 0, 0))  # standing in the case, facing the visitor
    text('Quartet du dialogue national · 2015', (0, 0.36, 0.95), 0.055, mat((0.85, 0.7, 0.4), 0.3, metal=1), rot=(90, 0, 0))

def m_pesa_r(acc):
    """A basic keypad phone showing an M-Pesa payment, with coins."""
    parts = [rbox(mat((0.05, 0.05, 0.06), 0.35), (0, 0, 0), (0.48, 0.12, 1.0), 0.05)]
    parts.append(rbox(mat((0, 0, 0), 0.05), (0, -0.061, 0.22), (0.38, 0.01, 0.34), 0.015))
    parts.append(box(screen((0.35, 0.75, 0.3), 1.5), (0, -0.067, 0.22), (0.34, 0.004, 0.3)))
    parts.append(text('M-PESA', (0, -0.071, 0.27), 0.08, mat((1, 1, 1), 0.3), rot=(90, 0, 0)))
    parts.append(text('Envoyé : 500 KSh', (0, -0.071, 0.14), 0.042, mat((1, 1, 1), 0.3), rot=(90, 0, 0)))
    key = mat((0.75, 0.75, 0.72), 0.45)
    for i in range(3):
        for j in range(4):
            parts.append(rbox(key, (-0.12 + i * 0.12, -0.065, -0.07 - j * 0.09), (0.09, 0.02, 0.06), 0.012))
    group(parts, (-0.3, 0, 1.15), (0, 0, 14))
    gold = mat((0.95, 0.7, 0.3), 0.25, metal=1)
    for k in range(5):
        c = add('cylinder', gold, vertices=64, radius=0.11, depth=0.02, location=(0.25 + k * 0.13, -0.1, 1.35 + math.sin(k * 0.7) * 0.25 + k * 0.05))
        c.rotation_euler = (math.radians(70 + k * 10), math.radians(k * 18), 0)
        t = add('torus', gold, major_radius=0.11, minor_radius=0.008, location=c.location); t.rotation_euler = c.rotation_euler

def svalbard_r(acc):
    """The seed vault: a concrete wedge coming out of a snowy mountain, its roof lit by the artwork."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=2.4, location=(0, 0.35, 0.3))
    m = bpy.context.object; m.data.materials.append(pbr('snow_02', 1.5))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(m.data)
    random.seed(5)
    for v in bm.verts:  # a mountain slope rising behind the entrance
        d = math.hypot(v.co.x * 0.7, (v.co.y - 0.4))
        v.co.z = max(0.0, 1.0 - d) * 1.1 + (v.co.y + 1.2) * 0.12
    bm.to_mesh(m.data); bm.free()
    tex = bpy.data.textures.new('t', 'CLOUDS'); tex.noise_scale = 0.18
    d = m.modifiers.new('d', 'DISPLACE'); d.texture, d.strength = tex, 0.08
    for f in m.data.polygons: f.use_smooth = True
    wedge = box(pbr('brushed_concrete', 2.0, (0.55, 0.55, 0.55)), (0, -0.45, 0.62), (0.4, 1.0, 0.62), (12, 0, 0))
    box(screen((0.35, 0.85, 0.95), 2.0), (0, -0.53, 0.95), (0.36, 0.86, 0.02), (12, 0, 0))  # the light artwork on the roof
    box(mat((0.02, 0.02, 0.02), 0.4), (0, -0.96, 0.52), (0.18, 0.01, 0.3))  # steel door
    gold = mat((0.75, 0.5, 0.2), 0.5)
    random.seed(31)
    for _ in range(14):
        s = add('uv_sphere', gold, radius=0.035, location=(random.uniform(-0.6, 0.6), -1.05 + random.uniform(-0.1, 0.1), 0.34)); s.scale = (1, 0.6, 0.6)

def upi_r(acc):
    """A smartphone paying by scanning the QR code of a street seller."""
    import bmesh
    img = bpy.data.images.new('qr', 29, 29)
    random.seed(9); px = []
    for y in range(29):
        for x in range(29):
            finder = any(fx <= x < fx + 7 and fy <= y < fy + 7 for fx, fy in ((0, 0), (22, 0), (0, 22)))
            if finder:
                lx, ly = (x % 22 if x >= 22 else x), (y % 22 if y >= 22 else y)
                on = not (lx in (1, 5) and 1 <= ly <= 5 or ly in (1, 5) and 1 <= lx <= 5)
            else:
                on = random.random() < 0.5
            px += [0.0, 0.0, 0.0, 1.0] if on else [1.0, 1.0, 1.0, 1.0]
    img.pixels = px
    qm = bpy.data.materials.new('qr'); qm.use_nodes = True
    nt, b, n, l = _nodes(qm)
    t = n.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
    l.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.5
    card = box(mat((0.95, 0.95, 0.93), 0.6), (0.45, 0.2, 1.05), (0.55, 0.02, 0.75), (0, 0, -15))
    bpy.ops.mesh.primitive_plane_add(size=0.44, location=(0.45, 0.188, 1.08), rotation=(math.radians(90), 0, math.radians(-15)))
    q = bpy.context.object; q.data.materials.append(qm)
    text('Payer par UPI', (0.45, 0.188, 1.36), 0.06, mat((0.2, 0.15, 0.4), 0.5), rot=(90, 0, -15))
    parts = [rbox(mat((0.03, 0.03, 0.035), 0.2), (0, 0, 0), (0.42, 0.05, 0.86), 0.05)]
    parts.append(rbox(screen((0.95, 0.95, 0.97), 0.8), (0, -0.026, 0), (0.38, 0.004, 0.8), 0.04))
    parts.append(text('Paiement réussi', (0, -0.03, 0.12), 0.04, mat((0.1, 0.5, 0.25), 0.4), rot=(90, 0, 0)))
    parts.append(text('₹ 250', (0, -0.03, 0.0), 0.08, mat((0.05, 0.05, 0.08), 0.4), rot=(90, 0, 0)))
    ok = add('cylinder', screen((0.2, 0.75, 0.4), 1.5), vertices=48, radius=0.06, depth=0.004, location=(0, -0.03, 0.25)); ok.rotation_euler = (math.radians(90), 0, 0)
    parts.append(ok)
    group(parts, (-0.4, -0.25, 1.15), (0, 0, 20))

def whanganui_r(acc):
    """A diorama: green hills of New Zealand cut by the Whanganui river."""
    import bmesh
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=100, size=1, location=(0, 0, 0))
    g = bpy.context.object; g.scale = (2.0, 1.4, 1); bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(g.data)
    for v in bm.verts:
        river = 0.18 * math.sin(v.co.x * 3.2) - 0.05
        dist = abs(v.co.y - river)
        hill = 0.22 + 0.12 * math.sin(v.co.x * 5 + v.co.y * 3) + 0.08 * math.cos(v.co.x * 9 - v.co.y * 7)
        edge = max(0.0, min(1.0, (1.0 - abs(v.co.x)) / 0.12, (0.7 - abs(v.co.y)) / 0.12))  # flat at the border: sits on its block
        v.co.z = 0.02 + min(1.0, dist / 0.25) ** 1.5 * hill * edge
    bm.to_mesh(g.data); bm.free()
    for f in g.data.polygons: f.use_smooth = True
    g.data.materials.append(pbr('aerial_grass_rock', 1.2))
    g.location = (0, 0, 0.62)
    water = mat((0.02, 0.08, 0.1), 0.05, glass=0.3)
    box(water, (0, 0, 0.66), (2.0, 1.4, 0.04))
    rbox(surface([(0.3, (0.15, 0.09, 0.05)), (0.7, (0.28, 0.18, 0.1))], 12, 0.9, 0.2), (0, 0, 0.46), (2.04, 1.44, 0.32), 0.02)  # soil block
    for x in (-0.6, 0.1, 0.75):  # a few trees on the banks
        add('cone', mat((0.03, 0.1, 0.03), 0.8), vertices=24, radius1=0.06, radius2=0, depth=0.22, location=(x, 0.45, 0.98))

def dart_r(acc):
    rock = ROCK()
    big = add('ico_sphere', rock, subdivisions=6, radius=0.55, location=(0.35, 0.3, 1.2))
    small = add('ico_sphere', rock, subdivisions=5, radius=0.16, location=(-0.4, -0.1, 1.55))
    for o, s in ((big, 0.15), (small, 0.05)):
        tex = bpy.data.textures.new('t', 'VORONOI'); tex.noise_scale = 0.3 if o is big else 0.12
        d = o.modifiers.new('d', 'DISPLACE'); d.texture, d.strength = tex, s
    parts = [box(foil((0.85, 0.62, 0.25)), (0, 0, 0), (0.13, 0.13, 0.13))]
    for side in (-1, 1):  # roll-out solar arrays
        disc = add('cylinder', solar_cells(), vertices=48, radius=0.17, depth=0.006, location=(side * 0.3, 0, 0)); disc.rotation_euler = (math.radians(90), 0, 0)
        parts.append(disc)
    group(parts, (-0.75, -0.5, 1.6), (10, 0, 25), 0.8)
    add('ico_sphere', screen((1.0, 0.85, 0.6), 12), subdivisions=3, radius=0.05, location=(-0.55, -0.16, 1.6))  # the impact flash

def scroll_r(acc):
    char = surface([(0.3, (0.012, 0.01, 0.009)), (0.7, (0.06, 0.045, 0.035))], 20, 0.95, 0.9)
    o = scaled('cylinder', char, (0, 0, 0.75), (1, 1, 1), (0, 90, 15), vertices=64, radius=0.22, depth=1.6)
    tex = bpy.data.textures.new('t', 'CLOUDS'); tex.noise_scale = 0.08
    d = o.modifiers.new('d', 'DISPLACE'); d.texture, d.strength = tex, 0.05
    text('ΠΟΡΦΥΡΑΣ', (0, -0.3, 1.32), 0.16, screen((0.62, 0.3, 0.9), 3), rot=(90, 0, 15))

def library_r(acc):
    w = pbr('oak_veneer_01', 2.0)
    for z in (0.55, 1.05, 1.55):
        box(w, (0, 0.35, z), (2.0, 0.5, 0.06))
    box(w, (0, 0.6, 1.1), (2.0, 0.04, 1.24))
    random.seed(67)
    char = surface([(0.3, (0.015, 0.012, 0.01)), (0.7, (0.07, 0.05, 0.04))], 20, 0.95, 0.8)
    papyrus = surface([(0.3, (0.55, 0.42, 0.25)), (0.7, (0.75, 0.62, 0.42))], 30, 0.8, 0.2)
    for z in (0.67, 1.17, 1.67):
        for i in range(9):
            s = add('cylinder', papyrus if random.random() < 0.55 else char, vertices=32, radius=0.08, depth=0.45, location=(-0.85 + i * 0.21, 0.35, z))
            s.rotation_euler = (math.radians(90), 0, 0)

def wooden_sat_r(acc):
    w = wood((0.55, 0.36, 0.18), (0.38, 0.22, 0.1))
    parts = [box(w, (0, 0, 0), (0.44, 0.44, 0.44))]
    for side in (-1, 1):
        parts.append(box(solar_cells(), (side * 0.6, 0, 0), (0.7, 0.02, 0.36)))
        parts.append(rod((side * 0.22, 0, 0), (side * 0.26, 0, 0), 0.015, STEEL()))
    parts.append(rod((0, 0, 0.22), (0.1, 0, 0.5), 0.008, STEEL(0.2)))
    group(parts, (0, 0, 1.25), (10, 0, -15))
    planet(earth(), (-0.9, 1.8, 1.85), 0.22, cloud=True)

def protein_r(acc):
    """AlphaFold-style ribbon, coloured by confidence: deep blue (sure) to orange (unsure)."""
    protein(acc)
    o = [x for x in bpy.data.objects if x.name.startswith('protein')][-1]
    m = bpy.data.materials.new('plddt'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sep.inputs['Vector'])
    l.new(_ramp(nt, sep.outputs['Z'], [(0.0, (0.0, 0.08, 0.5)), (0.4, (0.1, 0.45, 0.9)), (0.7, (0.95, 0.85, 0.15)), (1.0, (0.95, 0.4, 0.1))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.25; b.inputs['Coat Weight'].default_value = 0.6
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.bevel_depth = 0.045

def spruce(x, y, h, w):
    add('cylinder', pbr('bark_brown_01', 8.0), vertices=16, radius=0.025, depth=0.2, location=(x, y, 0.4))
    green = surface([(0.3, (0.01, 0.05, 0.02)), (0.7, (0.04, 0.12, 0.05))], 30, 0.8, 0.6)
    for k in range(4):  # tiers of branches, smaller towards the top
        r = w * (1 - k * 0.22)
        c = add('cone', green, vertices=32, radius1=r, radius2=r * 0.15, depth=h * 0.38, location=(x, y, 0.48 + k * h * 0.2 + h * 0.19))
        tex = bpy.data.textures.new('t', 'CLOUDS'); tex.noise_scale = 0.05
        d = c.modifiers.new('d', 'DISPLACE'); d.texture, d.strength = tex, 0.025

def future_library_r(acc):
    random.seed(41)
    for k in range(11):
        a = k / 11 * math.tau
        spruce(math.cos(a) * 0.95, math.sin(a) * 0.65 + 0.15, random.uniform(0.6, 0.85), 0.15)
    box_ = rbox(pbr('oak_veneer_01', 3.0), (0, -0.15, 0.55), (0.5, 0.35, 0.45), 0.02)
    box(mat((0.9, 0.7, 0.35), 0.25, metal=1), (0, -0.33, 0.62), (0.26, 0.005, 0.08))  # brass plaque
    text('2114', (0, -0.34, 0.6), 0.06, mat((0.15, 0.1, 0.05), 0.4), rot=(90, 0, 0))
    mss = rbox(mat((0.93, 0.9, 0.82), 0.7), (0, -0.15, 0.81), (0.32, 0.24, 0.07), 0.005)  # the manuscript, sealed
    box(mat((0.55, 0.08, 0.08), 0.5), (0, -0.15, 0.85), (0.04, 0.26, 0.004))

def coral_r(acc):
    random.seed(71)
    colors = [(0.85, 0.35, 0.25), (0.95, 0.65, 0.25), (0.85, 0.35, 0.6)]
    def cm(c):
        m = mat(c, 0.6); b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Subsurface Weight'].default_value = 0.4; b.inputs['Subsurface Radius'].default_value = (0.1, 0.05, 0.03)
        return m
    def branch(p, d, n, m):
        if n == 0:
            add('uv_sphere', m, radius=0.03, location=p); return
        q = p + d * random.uniform(0.16, 0.24)
        rod(p, q, 0.022 + n * 0.008, m); add('uv_sphere', m, radius=0.022 + n * 0.008, location=q)
        for _ in range(2):
            nd = (d + Vector((random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0, 0.4)))).normalized()
            branch(q, nd, n - 1, m)
    rock = add('ico_sphere', pbr('coast_sand_01', 2.0), subdivisions=4, radius=0.9, location=(0, 0.1, 0.3)); rock.scale = (1.15, 0.75, 0.12)  # sand
    for k, x in enumerate((-0.6, 0, 0.6)):
        branch(Vector((x, 0, 0.38)), Vector((0, 0, 1)), 4, cm(colors[k]))
    for k in range(5):  # small reef fish
        c = colors[k % 3]
        f = add('uv_sphere', mat((0.95, 0.75, 0.2) if k % 2 else (0.2, 0.5, 0.9), 0.3), radius=0.045, location=(random.uniform(-0.9, 0.9), -0.4, random.uniform(1.2, 1.9)))
        f.scale = (1.8, 0.6, 1)
        t = add('cone', f.data.materials[0], vertices=16, radius1=0.035, radius2=0, depth=0.06, location=(f.location.x + 0.09, -0.4, f.location.z)); t.rotation_euler = (0, math.radians(-90), 0)

def e_plane_r(acc):
    white = mat((0.92, 0.93, 0.95), 0.25)
    parts = []
    body = add('uv_sphere', white, radius=0.16, location=(0, 0, 0)); body.scale = (5.5, 1, 1.05); parts.append(body)
    parts.append(rbox(white, (0.05, 0, 0.02), (0.4, 2.0, 0.04), 0.015))  # wing
    parts.append(rbox(white, (-0.78, 0, 0.2), (0.22, 0.03, 0.36), 0.015))  # fin
    parts.append(rbox(white, (-0.78, 0, 0.05), (0.16, 0.6, 0.025), 0.01))  # tailplane
    parts.append(box(mat((0.1, 0.12, 0.15), 0.1), (0.1, -0.155, 0.05), (1.0, 0.01, 0.04)))  # window strip
    parts.append(box(screen((0.35, 0.9, 0.55), 0.6), (-0.1, -0.16, -0.04), (1.2, 0.01, 0.02)))  # green livery line
    parts.append(box(mat((0.05, 0.06, 0.08), 0.1), (0.78, -0.06, 0.08), (0.12, 0.1, 0.05), (0, 0, 20)))  # cockpit glass
    for side in (-1, 1):  # electric motors with two-blade propellers
        mot = add('uv_sphere', STEEL(0.3), radius=0.05, location=(0.25, side * 0.55, 0)); mot.scale = (2.2, 1, 1); parts.append(mot)
        for a in (20, 110):
            parts.append(box(mat((0.08, 0.08, 0.09), 0.4), (0.37, side * 0.55, 0), (0.01, 0.03, 0.36), (a, 0, 0)))
    group(parts, (0, 0, 1.25), (6, -4, -32))

def debris_r(acc):
    white, joint = mat((0.88, 0.88, 0.86), 0.35), mat((0.15, 0.15, 0.17), 0.4, metal=0.6)
    pts = [(-1.0, 0.2, 0.32), (-0.85, 0, 1.15), (-0.3, -0.1, 1.5), (0.05, -0.1, 1.33)]
    for p, q in zip(pts, pts[1:]): rod(p, q, 0.055, white)
    for p in pts:
        j = add('cylinder', joint, vertices=32, radius=0.085, depth=0.14, location=p); j.rotation_euler = (math.radians(90), 0, 0)
    for k in (-1, 1):  # gripper fingers
        rod((0.05, -0.1, 1.33), (0.18, -0.1 + k * 0.06, 1.3), 0.015, joint)
    parts = [box(foil((0.75, 0.6, 0.3)), (0, 0, 0), (0.4, 0.4, 0.5))]
    parts.append(box(solar_cells(), (0.45, 0, 0.1), (0.5, 0.02, 0.24)))
    parts.append(rod((0, 0, 0.25), (0, 0, 0.45), 0.012, STEEL()))
    group(parts, (0.45, 0, 1.25), (15, 25, 10))
    random.seed(59)
    for _ in range(8):
        add('ico_sphere', STEEL(0.5), subdivisions=1, radius=random.uniform(0.015, 0.04), location=(random.uniform(-0.2, 1.1), random.uniform(-0.2, 0.4), random.uniform(1.6, 2.1)))

def lasers_r(acc):
    gold = GOLD()
    h = add('cylinder', gold, vertices=64, radius=0.1, depth=0.24, location=(0, 0, 1.25))  # the hohlraum
    for z in (1.13, 1.37):
        add('torus', gold, major_radius=0.1, minor_radius=0.012, location=(0, 0, z))
    add('uv_sphere', screen((1.0, 0.95, 0.8), 20), radius=0.035, location=(0, -0.11, 1.25))
    beam = screen((0.35, 0.55, 1.0), 6)
    for k in range(32):
        a, b = k * 2.399, math.acos(1 - 2 * (k + 0.5) / 32)
        v = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b) * 0.6))
        rod(Vector((0, 0, 1.25)) + v * 0.18, Vector((0, 0, 1.25)) + v * 1.2, 0.004, beam)

def whale_r(acc):
    """A sperm whale: big square head, narrow jaw, wrinkled grey skin (metaballs: one smooth organic body)."""
    mb = bpy.data.metaballs.new('whale'); mb.resolution = 0.02; mb.threshold = 0.2
    o = bpy.data.objects.new('whale', mb); bpy.context.collection.objects.link(o)
    for k in range(31):  # body: one smooth taper from the square head to the tail stock
        t = k / 30
        x = -0.75 + t * 1.8
        r = 0.36 * (1 - t) ** 0.8 + 0.04 if t > 0.25 else 0.36
        e = mb.elements.new(); e.co, e.radius = (x, 0, 0.02 - t * 0.05), r
    for dz in (-0.12, 0.12):  # the huge square forehead of the sperm whale
        for dx in (-0.78, -0.62):
            e = mb.elements.new(); e.co, e.radius = (dx, 0, dz), 0.3
    for k in range(9):  # narrow lower jaw
        e = mb.elements.new(); e.co, e.radius = (-0.72 + k * 0.05, 0, -0.26), 0.07
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object
    o.data.materials.append(surface([(0.3, (0.06, 0.06, 0.07)), (0.7, (0.17, 0.17, 0.18))], 18, 0.5, 0.6))
    for f in o.data.polygons: f.use_smooth = True
    skin = o.data.materials[0]
    extra = []
    for side in (-1, 1):  # broad tail flukes and small pectoral fins (flattened ellipsoids)
        f = add('uv_sphere', skin, radius=1, location=(1.2, side * 0.2, -0.03)); f.scale = (0.14, 0.24, 0.025); f.rotation_euler = (0, 0, math.radians(side * -25))
        p = add('uv_sphere', skin, radius=1, location=(-0.3, side * 0.3, -0.2)); p.scale = (0.14, 0.06, 0.02); p.rotation_euler = (math.radians(side * 30), 0, math.radians(side * 30))
        extra += [f, p]
    o.scale = (1, 0.8, 0.85)
    group([o] + extra, (0.1, 0.15, 1.2), (-28, -4, -24))
    for k, r in enumerate((0.16, 0.26, 0.36)):  # clicks: thin rings of sound in front of the head
        t = add('torus', mat((0.6, 1.0, 0.75), 0.1, emit=2), major_radius=r, minor_radius=0.005, location=(-0.95 - k * 0.1, -0.25, 1.24))
        t.rotation_euler = (0, math.radians(90), math.radians(-20))

# ---------- real assets: NASA models and maps (public domain), Poly Haven textures (CC0) ----------
# Downloaded next to the repo (not shipped in the site, only the rendered images are):
#   ../assets-3d/nasa/       from github.com/nasa/NASA-3D-Resources and svs.gsfc.nasa.gov/4720 (Moon kit)
#   ../assets-3d/polyhaven/  <id>_diff/_nor/_rough.jpg (2K) from polyhaven.com
from mathutils import Matrix
ASSETS = os.path.join(ROOT, '..', 'assets-3d')
def asset(*p): return os.path.join(ASSETS, *p)

def nasa_model(name, fit, loc, rot=(0, 0, 0), material=None):
    """Import a NASA glTF, centre it, scale its largest side to `fit` metres, then place and turn it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=asset('nasa', name))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre, size = (lo + hi) / 2, max(hi - lo)
    if len(new) == 1:  # one mesh: bake the scale into it, so object-space materials stay in metres
        o = new[0]; o.data.transform(Matrix.Scale(fit / size, 4) @ Matrix.Translation(-centre) @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4); centre, size = Vector(), fit
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()  # the file's normals render black
    bpy.ops.object.empty_add(location=loc); pivot = bpy.context.object
    pivot.rotation_euler = tuple(math.radians(a) for a in rot); pivot.scale = (fit / size,) * 3
    for o in new:
        o['asset'] = True  # finish() leaves real models as they are
        if o.parent is None:
            mw = Matrix.Translation(-centre) @ o.matrix_world
            o.parent = pivot; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = mw
    if material:
        for o in meshes: o.data.materials.clear(); o.data.materials.append(material)
    for o in meshes:
        for f in o.data.polygons: f.use_smooth = True
    return pivot

def image_mat(path, rough=0.9, bump=0.0, coords='UV'):
    m = bpy.data.materials.new('img'); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    if coords != 'UV':
        tc = n.new('ShaderNodeTexCoord'); l.new(tc.outputs[coords], t.inputs['Vector'])
    l.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if bump: _bump(nt, b, t.outputs['Color'], bump)
    return m, t

def planet_tex(path, loc, r, rot=(0, 0, 0), rough=0.9, bump=0.0):
    m, _ = image_mat(asset('nasa', path), rough, bump)
    p = add('uv_sphere', m, segments=128, ring_count=64, radius=r, location=loc)
    p.rotation_euler = tuple(math.radians(a) for a in rot)
    p['asset'] = True
    for f in p.data.polygons: f.use_smooth = True
    return p

def pbr(id_, scale=1.0, tint=None, rough_mul=1.0):
    """A Poly Haven texture set, box-projected in object space (no UV needed)."""
    m = bpy.data.materials.new(id_); m.use_nodes = True
    nt, b, n, l = _nodes(m)
    vec = _coord(nt, scale)
    def tex(kind, colour):
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(asset('polyhaven', f'{id_}_{kind}.jpg'))
        t.projection, t.projection_blend = 'BOX', 0.25
        if not colour: t.image.colorspace_settings.name = 'Non-Color'
        l.new(vec, t.inputs['Vector'])
        return t
    d = tex('diff', True)
    col = d.outputs['Color']
    if tint:
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        mx.inputs['B'].default_value = (*tint, 1); l.new(col, mx.inputs['A']); col = mx.outputs['Result']
    l.new(col, b.inputs['Base Color'])
    r = tex('rough', False)
    rm = n.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul
    l.new(r.outputs['Color'], rm.inputs[0]); l.new(rm.outputs[0], b.inputs['Roughness'])
    nm = n.new('ShaderNodeNormalMap'); l.new(tex('nor', False).outputs['Color'], nm.inputs['Color']); l.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def earth_tex(lights=False):
    m, t = image_mat(asset('nasa', 'Earth (A).jpg'), 0.6)
    if lights:  # small lights on land (land = less blue than sea in the map)
        nt, b, n, l = _nodes(m)
        sep = n.new('ShaderNodeSeparateColor'); l.new(t.outputs['Color'], sep.inputs['Color'])
        land = n.new('ShaderNodeMath'); land.operation = 'GREATER_THAN'
        l.new(sep.outputs['Green'], land.inputs[0]); l.new(sep.outputs['Blue'], land.inputs[1])
        city = n.new('ShaderNodeTexVoronoi'); city.inputs['Scale'].default_value = 45
        tc = n.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'], city.inputs['Vector'])
        dot = n.new('ShaderNodeMapRange'); dot.inputs['From Min'].default_value, dot.inputs['From Max'].default_value = 0.1, 0.04
        l.new(city.outputs['Distance'], dot.inputs['Value'])
        mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; l.new(dot.outputs['Result'], mul.inputs[0]); l.new(land.outputs[0], mul.inputs[1])
        x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = 25
        l.new(mul.outputs[0], x.inputs[0]); l.new(x.outputs[0], b.inputs['Emission Strength'])
        b.inputs['Emission Color'].default_value = (1.0, 0.7, 0.3, 1)
    return m

def earth_planet(loc, r, lights=False, cloud=True):
    p = add('uv_sphere', earth_tex(lights), segments=128, ring_count=64, radius=r, location=loc)
    p.rotation_euler = (math.radians(15), 0, math.radians(-100)); p['asset'] = True
    for f in p.data.polygons: f.use_smooth = True
    if cloud:
        c = add('uv_sphere', clouds(), radius=r * 1.012, location=loc); c['asset'] = True
        for f in c.data.polygons: f.use_smooth = True
    return p

def ground(material):
    """A disc of ground on the plinth (top at z = 0.32)."""
    g = add('cylinder', material, vertices=128, radius=1.2, depth=0.04, location=(0, 0, 0.32))
    return g

# ---------- exhibits rebuilt with real assets ----------
def jwst_nasa(acc):
    nasa_model('James Webb Space Telescope (A).glb', 2.6, (0, 0.1, 1.25), (0, 0, 200))  # gold mirror towards the camera

def plane_nasa(acc):
    paint = mat((0.86, 0.87, 0.9), 0.3)
    nasa_model('X-57.glb', 2.4, (0, 0, 1.25), (0, 0, 0), paint)

def dart_nasa(acc):
    rock = ROCK()
    nasa_model('1999 RQ36 asteroid.glb', 1.15, (0.35, 0.3, 1.2), (10, 0, 30), rock)
    nasa_model('1999 RQ36 asteroid.glb', 0.32, (-0.4, -0.1, 1.6), (40, 20, 0), rock)
    parts = [box(foil((0.85, 0.62, 0.25)), (0, 0, 0), (0.13, 0.13, 0.13))]
    for side in (-1, 1):
        parts.append(box(solar_cells(), (side * 0.42, 0, 0), (0.6, 0.012, 0.13)))  # the two roll-out arrays
    group(parts, (-0.55, -0.5, 1.75), (10, 0, 25), 0.75)
    add('ico_sphere', screen((1.0, 0.85, 0.6), 12), subdivisions=3, radius=0.05, location=(-0.58, -0.17, 1.62))

def rosetta_nasa(acc):
    philae_real(acc)
    nasa_model('Rosetta.glb', 1.3, (-0.55, 1.4, 1.85), (0, 0, 20))

def moon_walk(acc):
    """An astronaut back on the Moon: real lunar ground, the flag, the Earth in a black sky."""
    nasa_model('Astronaut.glb', 1.15, (0.1, 0.05, 0.92), (0, 0, -20))
    rod((-0.55, 0.1, 0.34), (-0.55, 0.1, 1.45), 0.008, STEEL(0.25))
    rod((-0.55, 0.1, 1.43), (-0.2, 0.1, 1.43), 0.005, STEEL(0.25))
    box(mat((0.92, 0.92, 0.9), 0.7), (-0.38, 0.1, 1.33), (0.34, 0.004, 0.2))
    earth_planet((-0.8, 1.8, 2.0), 0.22)

def mars_walk(acc):
    """The first crew on Mars: rusty ground, an astronaut, the habitat module behind."""
    nasa_model('Habitat Demonstration Unit (part 1).glb', 1.4, (0.35, 0.5, 0.75), (0, 0, 200))
    nasa_model('Astronaut.glb', 1.0, (-0.35, -0.25, 0.85), (0, 0, 25))

def earth_lights_nasa(acc):
    earth_planet((0, 0, 1.25), 0.72, lights=True, cloud=False)
    for o in bpy.context.scene.objects:  # light from the side: half day, half night, where the lights show
        if o.type == 'LIGHT': o.rotation_euler = (math.radians(90), 0, math.radians(100)) if o.data.type == 'SUN' else o.rotation_euler
        if o.type == 'LIGHT' and o.data.type == 'AREA': o.data.energy = 0

def ozone_nasa(acc):
    earth_planet((0, 0, 1.25), 0.7)
    g = add('uv_sphere', mat((0.75, 0.88, 1.0), 0.02, glass=1), radius=0.86, location=(0, 0, 1.25))
    g.modifiers.new('s', 'SOLIDIFY').thickness = 0.01

def hope_nasa(acc):
    planet_tex('Mars.jpg', (0.25, 0.4, 1.1), 0.65, (25, 0, 160), bump=0.3)
    parts = [add('cylinder', foil((0.85, 0.62, 0.25)), vertices=6, radius=0.13, depth=0.22, location=(0, 0, 0))]
    for a in (0, 120, 240):
        ax, ay = math.cos(math.radians(a)), math.sin(math.radians(a))
        parts.append(box(solar_cells(), (ax * 0.34, ay * 0.34, 0), (0.36, 0.14, 0.01), (0, 0, a)))
    dish = add('uv_sphere', mat((0.92, 0.92, 0.9), 0.3), radius=0.12, location=(0, 0, 0.14)); dish.scale.z = 0.3
    parts.append(dish)
    group(parts, (-0.75, -0.55, 1.75), (60, 10, 20))

def wooden_sat_tex(acc):
    w = pbr('oak_veneer_01', 3.0)
    parts = [box(w, (0, 0, 0), (0.44, 0.44, 0.44))]
    for side in (-1, 1):
        parts.append(box(solar_cells(), (side * 0.6, 0, 0), (0.7, 0.02, 0.36)))
        parts.append(rod((side * 0.22, 0, 0), (side * 0.26, 0, 0), 0.015, STEEL()))
    parts.append(rod((0, 0, 0.22), (0.1, 0, 0.5), 0.008, STEEL(0.2)))
    group(parts, (0, 0, 1.25), (10, 0, -15))
    earth_planet((-0.9, 1.8, 1.85), 0.22)


# ---------- real settings instead of the studio: space, Moon, Mars, sky, a wooden table, under the sea ----------
def world_nodes(camera_color, light_strength=0.0, light_color=(0, 0, 0)):
    """Background the camera sees (a socket-making function) and a separate, weak light for the scene."""
    w = bpy.context.scene.world; nt = w.node_tree; n, l = nt.nodes, nt.links
    for x in list(n):
        if x.type != 'OUTPUT_WORLD': n.remove(x)
    out = [x for x in n if x.type == 'OUTPUT_WORLD'][0]
    cam_bg = n.new('ShaderNodeBackground'); cam_bg.inputs['Strength'].default_value = 1
    l.new(camera_color(nt), cam_bg.inputs['Color'])
    lit = n.new('ShaderNodeBackground'); lit.inputs['Color'].default_value = (*light_color, 1); lit.inputs['Strength'].default_value = light_strength
    lp = n.new('ShaderNodeLightPath'); mix = n.new('ShaderNodeMixShader')
    l.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); l.new(lit.outputs[0], mix.inputs[1]); l.new(cam_bg.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs['Surface'])

def stars(nt):
    n, l = nt.nodes, nt.links
    tc = n.new('ShaderNodeTexCoord')
    v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 260; l.new(tc.outputs['Generated'], v.inputs['Vector'])
    dot = n.new('ShaderNodeMapRange'); dot.inputs['From Min'].default_value, dot.inputs['From Max'].default_value = 0.06, 0.0
    l.new(v.outputs['Distance'], dot.inputs['Value'])
    keep = n.new('ShaderNodeMath'); keep.operation = 'GREATER_THAN'; keep.inputs[1].default_value = 0.82  # only some cells hold a star
    l.new(v.outputs['Color'], keep.inputs[0])
    m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; l.new(dot.outputs['Result'], m1.inputs[0]); l.new(keep.outputs[0], m1.inputs[1])
    m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.9; l.new(m1.outputs[0], m2.inputs[0])
    return m2.outputs[0]

def gradient_sky(top, horizon):
    def f(nt):
        n, l = nt.nodes, nt.links
        tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sep.inputs[0])
        r = n.new('ShaderNodeValToRGB'); l.new(sep.outputs['Z'], r.inputs['Fac'])
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.0, (*horizon, 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.45, (*top, 1)
        return r.outputs['Color']
    return f

def sun(rot, energy, angle=0.5, color=(1, 0.97, 0.92)):
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object
    s.data.energy, s.data.angle, s.data.color = energy, math.radians(angle), color
    s.rotation_euler = tuple(math.radians(a) for a in rot)
    return s

def terrain(material, size=40, rough=0.12):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=size, location=(0, 4, 0.3))
    g = bpy.context.object; g.data.materials.append(material); g['asset'] = True
    t = bpy.data.textures.new('t', 'CLOUDS'); t.noise_scale = 1.6; t.noise_depth = 4
    d = g.modifiers.new('d', 'DISPLACE'); d.texture, d.strength, d.mid_level = t, rough, 0.6
    for f in g.data.polygons: f.use_smooth = True
    return g

def rocks(tint, spots):
    """Real scanned rocks (Poly Haven moon_rock_*, CC0) scattered on the ground."""
    names = ['moon_rock_01', 'moon_rock_03', 'moon_rock_05', 'moon_rock_07']
    for k, (x, y, s) in enumerate(spots):
        p = ph(names[k % 4], s, (x, y, 0.3 + s * 0.2), (0, 0, k * 67))
        if tint:
            for o in p.children_recursive:
                if o.type == 'MESH':
                    for m in o.data.materials:
                        b = m.node_tree.nodes.get('Principled BSDF')
                        if b and b.inputs['Base Color'].links:
                            src = b.inputs['Base Color'].links[0].from_socket
                            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
                            mx.inputs['B'].default_value = (*tint, 1)
                            m.node_tree.links.new(src, mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])

def ph(id_, fit, loc, rot=(0, 0, 0), material=None):
    return nasa_model(os.path.join('..', 'polyhaven', 'models', id_, f'{id_}_2k.gltf'), fit, loc, rot, material)

def staging(kind, acc):
    """Turn the default studio into the setting this exhibit belongs to."""
    if kind == 'studio': return
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.type in ('MESH', 'LIGHT'): bpy.data.objects.remove(o)  # sweep, plinth and softboxes
    if kind == 'space':
        world_nodes(stars, 0.02, (0.6, 0.7, 1.0))
        sun((50, 10, 40), 4.5)
        bpy.ops.object.light_add(type='AREA', location=(-5, -3, 1)); f = bpy.context.object  # faint earthshine from below-left
        f.data.size, f.data.energy, f.data.color = 6, 120, (0.5, 0.65, 1.0); f.rotation_euler = (math.radians(70), 0, math.radians(-60))
    elif kind == 'moon':
        world_nodes(stars, 0.01, (0.6, 0.7, 1.0))
        sun((72, 0, 55), 5.0, 0.5)  # low sun: long, hard shadows as in the Apollo photos
        terrain(MOON(), rough=0.15)
        rocks(None, [(1.3, 0.4, 0.45), (-1.6, 1.2, 0.3), (0.9, 2.5, 0.6), (-0.8, -0.6, 0.18), (2.4, 3.5, 0.8), (-2.6, 3.0, 0.5)])
    elif kind == 'mars':
        world_nodes(gradient_sky((0.42, 0.26, 0.17), (0.78, 0.56, 0.38)), 0.6, (0.8, 0.55, 0.38))
        sun((60, 0, 40), 3.5, 1.0, (1, 0.9, 0.78))
        terrain(MARS(), rough=0.2)
        rocks((0.85, 0.45, 0.28), [(1.4, 0.3, 0.4), (-1.6, 0.9, 0.3), (0.8, 2.6, 0.6), (-0.9, -0.7, 0.16), (2.6, 3.2, 0.9), (-2.4, 2.8, 0.55)])
    elif kind == 'sky':
        world_nodes(gradient_sky((0.012, 0.07, 0.3), (0.3, 0.5, 0.82)), 0.8, (0.5, 0.65, 1.0))
        sun((40, 0, 30), 3.0, 0.6)
    elif kind == 'table':
        hd = os.path.join(ROOT, '..', 'hdri', 'reading_room_2k.hdr')
        world_nodes(lambda nt: _env(nt, hd, 1.0), 0.0)
        w = sc.world.node_tree; [x for x in w.nodes if x.type == 'MIX_SHADER'][0].inputs[0].default_value = 1  # camera and light both see the room
        w.links.remove([x for x in w.nodes if x.type == 'MIX_SHADER'][0].inputs[0].links[0])
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1, 0.3)); t = bpy.context.object
        t.scale = (12, 7, 1); t.data.materials.append(pbr('oak_veneer_01', 0.8)); t['asset'] = True
        bpy.ops.object.light_add(type='AREA', location=(3, -3, 4)); k = bpy.context.object
        k.data.size, k.data.energy = 3, 350; k.rotation_euler = (math.radians(45), 0, math.radians(45))
    elif kind == 'sea':
        world_nodes(gradient_sky((0.0, 0.03, 0.08), (0.0, 0.12, 0.2)), 0.3, (0.1, 0.35, 0.5))
        sun((15, 0, 10), 6.0, 3.0, (0.75, 0.95, 1.0))
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 4, 0.3)); g = bpy.context.object
        g.data.materials.append(pbr('coast_sand_01', 0.7, (0.7, 0.85, 0.9))); g['asset'] = True
        bpy.ops.mesh.primitive_cube_add(size=30, location=(0, 0, 5)); v = bpy.context.object  # sea water: blue haze
        m = bpy.data.materials.new('water'); m.use_nodes = True; nt = m.node_tree
        nt.nodes.remove(nt.nodes['Principled BSDF']); vs = nt.nodes.new('ShaderNodeVolumePrincipled')
        vs.inputs['Color'].default_value = (0.1, 0.45, 0.6, 1); vs.inputs['Density'].default_value = 0.045
        vs.inputs['Absorption Color'].default_value = (0.4, 0.75, 0.85, 1)
        nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume']); v.data.materials.append(m); v['asset'] = True
        bpy.ops.object.light_add(type='SPOT', location=(0, -1, 7)); s = bpy.context.object
        s.data.energy, s.data.spot_size = 2500, math.radians(50); s.data.color = (0.7, 0.95, 1.0)

def _env(nt, path, strength):
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(path)
    return e.outputs['Color']

SCENE = {
    'space': ['jwst-premieres-images', 'dart-asteroide', 'rosetta-philae', 'sonde-hope-mars', 'satellites-en-bois', 'debris-spatiaux',
              'trou-noir-image', 'ondes-gravitationnelles', 'electricite-pour-tous', 'couche-ozone', 'accord-de-paris', 'oceans-proteges'],
    'moon': ['retour-lune'], 'mars': ['humains-sur-mars'], 'sky': ['avion-electrique'],
    'table': ['raspberry-pi', 'foldscope', 'rouleaux-herculanum', 'traduction-langue-des-signes', 'quartet-tunisien',
              'vaccins-arn', 'paludisme-recul', 'ecole-toutes-langues', 'alphago', 'bibliotheque-herculanum'],
    'sea': ['coraux-resistants', 'dictionnaire-cachalots'],
}
MACRO = {'m-pesa', 'upi-inde'}
MACRO_CAM = {'upi-inde': ((0.0, -0.5, 0.6), (0.01, 0.03, 0.33))}
KIND = {i: k for k, ids in SCENE.items() for i in ids}


# ---------- real-size objects on a table, shot close like a product photo (sizes in metres) ----------
def macro_staging(cam_loc=(0.0, -0.34, 0.56), target=(0.0, 0.015, 0.305)):
    global BEVEL
    BEVEL = 0.0004
    sc = bpy.context.scene; cam = sc.camera
    tgt = cam.constraints[0].target
    cam.location, tgt.location = cam_loc, target
    cam.data.lens, cam.data.dof.aperture_fstop = 85, 9.0
    for x in sc.world.node_tree.nodes:
        if x.type == 'BACKGROUND': x.inputs['Strength'].default_value = 0.3
    for o in sc.objects:  # finer wood grain at this distance
        if o.type == 'MESH' and o.get('asset'): o.data.materials[0] = pbr('oak_veneer_01', 5.0)
    for o in list(sc.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    def soft(loc, size, energy, color=(1, 0.97, 0.93)):
        bpy.ops.object.light_add(type='AREA', location=loc); l = bpy.context.object
        l.data.size, l.data.energy, l.data.color = size, energy, color
        d = Vector((0, 0, 0.31)) - Vector(loc); l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    soft((0.35, -0.25, 0.75), 0.5, 5)   # key: big soft window light
    soft((-0.4, 0.35, 0.55), 0.3, 2.5, (0.85, 0.9, 1.0))  # cool rim from behind

def coin(loc, rot, value, r=0.0125, h=0.0019, metal=(0.83, 0.62, 0.3)):
    """A coin: reeded edge, raised rim, the value struck in relief on the face."""
    import bmesh
    m = mat(metal, 0.32, metal=1)
    me = bpy.data.meshes.new('coin'); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=160, radius1=r, radius2=r, depth=h)
    for v in bm.verts:  # reeding: every other edge point a little further in
        a = math.atan2(v.co.y, v.co.x); k = round(a / (2 * math.pi / 160)) % 2
        v.co.x *= 1 - 0.012 * k; v.co.y *= 1 - 0.012 * k
    bm.to_mesh(me); bm.free()
    c = bpy.data.objects.new('coin', me); bpy.context.collection.objects.link(c); me.materials.append(m)
    rim = add('torus', m, major_radius=r * 0.94, minor_radius=h * 0.18, location=(0, 0, h / 2))
    t1 = text(str(value), (0, 0.0012, h / 2), r * 0.62, m, rot=(0, 0, 0), extrude=h * 0.12); t1.data.align_y = 'CENTER'
    t2 = text('SHILINGI', (0, -r * 0.72, h / 2), r * 0.17, m, rot=(0, 0, 0), extrude=h * 0.08)
    for o in (rim, t1, t2): o.parent = c
    c.location = loc; c.rotation_euler = tuple(math.radians(a) for a in rot)
    return c

def feature_phone(loc, rot, lines):
    """A basic keypad phone of the 2000s (about 105 x 46 x 18 mm): grey shell, small green-lit screen, rubber keys."""
    shell = mat((0.018, 0.019, 0.022), 0.35); shell.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.5
    face = mat((0.11, 0.115, 0.125), 0.3)
    rubber = mat((0.55, 0.56, 0.57), 0.62)
    ink = mat((0.02, 0.02, 0.02), 0.5)
    W, H, D = 0.046, 0.106, 0.017
    P = [rbox(shell, (0, 0, 0), (W, H, D), 0.006, seg=8)]
    P.append(rbox(face, (0, 0, D / 2 - 0.0005), (W - 0.004, H - 0.004, 0.002), 0.004, seg=6))
    # screen: black glass window, green backlit LCD, dark text like a real monochrome display
    P.append(rbox(mat((0.005, 0.005, 0.006), 0.05), (0, 0.026, D / 2 + 0.0006), (0.036, 0.03, 0.0012), 0.002))
    lcd = mat((0.42, 0.55, 0.3), 0.4); b = lcd.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (0.45, 0.75, 0.3, 1); b.inputs['Emission Strength'].default_value = 0.35
    P.append(box(lcd, (0, 0.026, D / 2 + 0.0012), (0.03, 0.023, 0.0003)))
    for k, (s, size) in enumerate(lines):
        t = text(s, (0, 0.033 - k * 0.0065, D / 2 + 0.0016), size, ink, rot=(0, 0, 0)); P.append(t)
    P.append(box(mat((0.01, 0.01, 0.01), 0.6), (0, 0.047, D / 2 + 0.0003), (0.012, 0.0012, 0.0004)))  # earpiece slot
    # navigation: two soft keys and a wide oval key
    nav = add('cylinder', rubber, vertices=48, radius=0.0075, depth=0.0016, location=(0, 0.0025, D / 2 + 0.0008)); nav.scale.x = 1.5; P.append(nav)
    for sx in (-1, 1):
        P.append(rbox(rubber, (sx * 0.016, 0.0025, D / 2 + 0.0007), (0.008, 0.006, 0.0014), 0.0015))
    labels = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']
    for j in range(4):
        for i in range(3):
            x, y = (i - 1) * 0.0125, -0.0115 - j * 0.0095
            k = rbox(rubber, (x, y, D / 2 + 0.0008), (0.0105, 0.0072, 0.0016), 0.0018); P.append(k)
            t = text(labels[j * 3 + i], (x, y - 0.0013, D / 2 + 0.00165), 0.0042, ink, rot=(0, 0, 0)); P.append(t)
    return group(P, loc, rot)

def m_pesa_macro(acc):
    feature_phone((-0.03, 0.0, 0.3 + 0.0085), (0, 0, 12),
                  [('M-PESA', 0.0055), ('Envoyé : 500 KSh', 0.0032), ('à Wanjiru', 0.0032)])
    coin((0.045, -0.02, 0.301), (0, 0, 20), 20)
    coin((0.075, 0.012, 0.301), (0, 0, -35), 10, r=0.0115, metal=(0.78, 0.78, 0.76))  # nickel-plated
    for k in range(5):  # a small stack
        coin((0.05, 0.045, 0.301 + k * 0.0019), (0, 0, k * 41), 5, r=0.0108, metal=(0.78, 0.78, 0.76) if k % 2 else (0.85, 0.66, 0.36))
    coin((0.068, -0.048, 0.3115), (75, 0, -20), 20)  # one standing up, leaning


def qr_material():
    img = bpy.data.images.new('qr', 29, 29)
    random.seed(9); px = []
    for y in range(29):
        for x in range(29):
            if any(fx <= x < fx + 7 and fy <= y < fy + 7 for fx, fy in ((0, 0), (22, 0), (0, 22))):
                lx, ly = (x % 22 if x >= 22 else x), (y % 22 if y >= 22 else y)
                on = not (lx in (1, 5) and 1 <= ly <= 5 or ly in (1, 5) and 1 <= lx <= 5)
            else:
                on = random.random() < 0.5
            px += [0.0, 0.0, 0.0, 1.0] if on else [1.0, 1.0, 1.0, 1.0]
    img.pixels = px
    qm = bpy.data.materials.new('qr'); qm.use_nodes = True
    nt, b, n, l = _nodes(qm)
    t = n.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
    l.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.45
    return qm

def smartphone(loc, rot, draw_screen):
    """A recent smartphone (about 147 x 72 x 8 mm): aluminium frame, glass front, lit screen."""
    W, H, D = 0.0715, 0.147, 0.0078
    P = [rbox(mat((0.55, 0.56, 0.58), 0.25, metal=1), (0, 0, 0), (W, H, D), 0.009, seg=10)]  # frame
    P.append(rbox(mat((0.01, 0.01, 0.012), 0.05), (0, 0, D / 2 - 0.0002), (W - 0.0012, H - 0.0012, 0.0008), 0.0085, seg=8))  # black glass
    P.append(box(screen((0.92, 0.93, 0.95), 0.55), (0, 0, D / 2 + 0.00022), (W - 0.006, H - 0.006, 0.0001)))
    P.append(add('cylinder', mat((0, 0, 0), 0.1), vertices=32, radius=0.0016, depth=0.0002, location=(0, H / 2 - 0.009, D / 2 + 0.0003)))  # camera hole
    z = D / 2 + 0.0004
    for o in draw_screen(z): P.append(o)
    return group(P, loc, rot)

def upi_screen(z):
    ink = mat((0.06, 0.06, 0.08), 0.4); green = screen((0.1, 0.65, 0.3), 1.2); white = screen((1, 1, 1), 1.2)
    out = [add('cylinder', green, vertices=64, radius=0.011, depth=0.0001, location=(0, 0.03, z))]
    a = box(white, (-0.003, 0.0285, z + 0.0001), (0.006, 0.0016, 0.0001), (0, 0, -45)); b = box(white, (0.0025, 0.031, z + 0.0001), (0.011, 0.0016, 0.0001), (0, 0, 45))
    out += [a, b]
    out.append(text('Paiement réussi', (0, 0.009, z), 0.0052, mat((0.1, 0.5, 0.25), 0.4), rot=(0, 0, 0)))
    out.append(text('₹ 250', (0, -0.008, z), 0.011, ink, rot=(0, 0, 0)))
    out.append(text('à Ravi, Sabzi Mandi', (0, -0.02, z), 0.0036, mat((0.35, 0.35, 0.4), 0.4), rot=(0, 0, 0)))
    out.append(rbox(screen((0.25, 0.2, 0.55), 1.0), (0, -0.05, z), (0.05, 0.009, 0.0001), 0.004))
    out.append(text('Terminé', (0, -0.0515, z + 0.0001), 0.0038, white, rot=(0, 0, 0)))
    return out

def upi_macro(acc):
    smartphone((-0.045, -0.025, 0.3 + 0.0039), (0, 0, 14), upi_screen)
    # the seller's QR card in a clear acrylic stand
    card = [box(mat((0.96, 0.96, 0.94), 0.55), (0, 0, 0), (0.08, 0.0008, 0.12))]
    bpy.ops.mesh.primitive_plane_add(size=0.06, location=(0, -0.0006, -0.008), rotation=(math.radians(90), 0, 0)); q = bpy.context.object
    q.data.materials.append(qr_material()); card.append(q)
    card.append(text('Payer par UPI', (0, -0.0006, 0.04), 0.0085, mat((0.2, 0.15, 0.45), 0.5), rot=(90, 0, 0)))
    card.append(box(mat((0.9, 0.95, 1.0), 0.02, glass=1), (0, -0.002, 0), (0.084, 0.003, 0.124)))
    card.append(box(mat((0.9, 0.95, 1.0), 0.02, glass=1), (0, 0.006, -0.062), (0.084, 0.03, 0.005)))
    group(card, (0.06, 0.07, 0.3 + 0.0645), (-8, 0, -18))

# id -> (motif, alt text)
EXHIBITS = {
    'm-pesa': (m_pesa_macro, "Illustration 3D : un téléphone à touches dont l'écran affiche « M-PESA, Envoyé : 500 KSh », avec des pièces dorées qui s'envolent."),
    'reserve-graines-svalbard': (svalbard_r, "Illustration 3D : une montagne enneigée d'où sort l'entrée en béton de la réserve, son toit éclairé de bleu, avec des graines dorées devant la porte."),
    'raspberry-pi': (raspberry_real, "Illustration 3D : une carte Raspberry Pi verte avec son processeur sous un capot métallique, ses 40 broches dorées et ses prises USB et Ethernet."),
    'foldscope': (foldscope, "Illustration 3D : un microscope en papier plié avec une minuscule lentille, et des cellules bleues qui flottent au-dessus."),
    'future-library': (future_library_r, "Illustration 3D : un cercle de jeunes sapins autour d'une boîte en bois marquée 2114, avec un manuscrit scellé d'un ruban rouge."),
    'upi-inde': (upi_macro, "Illustration 3D : un smartphone qui affiche « Paiement réussi, ₹ 250 », à côté d'un panneau « Payer par UPI » avec un QR code noir et blanc."),
    'fleuve-whanganui': (whanganui_r, "Illustration 3D : une maquette de collines vertes de Nouvelle-Zélande, traversées par un fleuve, avec quelques sapins."),
    'dart-asteroide': (dart_nasa, "Illustration 3D : la petite sonde DART et ses deux longs panneaux solaires fonce vers un petit astéroïde en orbite autour d'un plus gros, avec un éclair d'impact."),
    'rouleaux-herculanum': (scroll_r, "Illustration 3D : un rouleau de papyrus noir et carbonisé, au-dessus duquel brille en violet le mot grec ΠΟΡΦΥΡΑΣ, « pourpre »."),
    'cerveau-mouche': (fly_brain, "Illustration 3D : un nuage de points lumineux violets reliés par des fils fins, en forme de cerveau de mouche."),
    'satellites-en-bois': (wooden_sat_tex, "Illustration 3D : un petit satellite cube en bois veiné avec deux panneaux solaires bleu nuit, et la Terre au loin."),
    'dictionnaire-cachalots': (whale_r, "Illustration 3D : un cachalot gris à la grosse tête, avec sa queue et ses nageoires, devant lequel partent des cercles de son."),
    'debris-spatiaux': (debris_r, "Illustration 3D : un bras robot blanc qui attrape un vieux satellite doré en panne, entouré de petits débris."),
    'avion-electrique': (plane_nasa, "Illustration 3D d'après le modèle de la NASA : l'avion électrique X-57, blanc, aux ailes fines et aux hélices en bout d'aile."),
    'recyclage-enzymes': (enzymes, "Illustration 3D : une bouteille en plastique transparente qui se défait en petits cubes verts lumineux."),
    'cerveau-souris': (mouse_brain, "Illustration 3D : la forme d'un cerveau en fils gris, remplie de points lumineux orange reliés entre eux."),
    'bibliotheque-herculanum': (library_r, "Illustration 3D : une étagère en bois remplie de rouleaux, les uns noirs et carbonisés, les autres couleur papyrus, déjà lus."),
    'coraux-resistants': (coral_r, "Illustration 3D : des coraux branchus corail, orange et rose sur un fond de sable, avec de petits poissons jaunes et bleus."),
    'fleuves-ont-des-droits': (river_rights, "Illustration 3D : une balance de la justice dorée, avec une goutte d'eau bleue d'un côté et une feuille verte de l'autre."),
    'sonde-hope-mars': (hope_nasa, "Illustration 3D : la sonde Hope, corps doré et trois panneaux solaires, en orbite autour de la planète Mars rouge orangé."),
    'crispr-cas9': (helix_r, "Illustration 3D : une double hélice d'ADN aux barreaux colorés, coupée en son milieu par un fin trait de lumière dorée."),
    'rosetta-philae': (rosetta_nasa, "Illustration 3D : le petit atterrisseur Philae, corps bleu foncé et trois pieds, posé sur une comète grise à deux lobes ; au-dessus, la sonde Rosetta et ses deux longs panneaux solaires."),
    'boson-de-higgs': (higgs, "Illustration 3D : des anneaux métalliques de détecteur emboîtés, avec des traits de lumière bleue qui jaillissent d'un point central."),
    'ondes-gravitationnelles': (ripples, "Illustration 3D : deux petites sphères côte à côte au centre de cercles de lumière bleue de plus en plus grands, comme des ondes."),
    'accord-de-paris': (globe_band, "Illustration 3D : la Terre en bleu et vert, entourée d'un anneau lumineux qui la protège."),
    'alphago': (go_board, "Illustration 3D : un plateau de go en bois avec des pierres noires et blanches, et un point lumineux violet au-dessus d'une intersection."),
    'trou-noir-image': (black_hole_r, "Illustration 3D : une sphère noire au centre d'un anneau orange lumineux, plus brillant d'un côté, comme la première image du trou noir de M87."),
    'vaccins-arn': (lambda a: vial(a, 'b48cf2'), "Illustration 3D : un flacon de vaccin en verre au liquide violet, à côté d'un brin d'ARN en spirale lumineuse."),
    'jwst-premieres-images': (jwst_nasa, "Illustration 3D d'après le modèle de la NASA : le télescope James Webb, son grand miroir doré à 18 hexagones posé au-dessus de son pare-soleil argenté à cinq couches."),
    'alphafold': (protein_r, "Illustration 3D : une chaîne de protéine repliée en spirales et en boucles, colorée du bleu foncé à l'orange."),
    'retour-lune': (moon_walk, "Illustration 3D : un astronaute en combinaison blanche debout sur le sol gris de la Lune, à côté d'un drapeau blanc, avec la Terre dans le ciel."),
    'traduction-langue-des-signes': (glasses_r, "Illustration 3D : une paire de lunettes noires sur un présentoir, avec devant les verres un sous-titre vert lumineux : « Bonjour, tu vas bien ? »."),
    'oceans-proteges': (globe_ocean, "Illustration 3D : la Terre entourée de trois anneaux verts lumineux qui représentent les zones marines protégées."),
    'paludisme-recul': (lambda a: vial(a, '7fd99a'), "Illustration 3D : un flacon de vaccin en verre au liquide vert, à côté d'une spirale lumineuse."),
    'electricite-pour-tous': (earth_lights_nasa, "Illustration 3D : la Terre, ses océans bleus et ses continents, parsemée de petites lumières orange, une par village éclairé."),
    'humains-sur-mars': (mars_walk, "Illustration 3D : un astronaute en combinaison blanche sur le sol orangé de Mars, devant un module d'habitat blanc."),
    'couche-ozone': (ozone_nasa, "Illustration 3D : la Terre et ses nuages, protégée par une bulle de verre transparente, comme la couche d'ozone."),
    'ecole-toutes-langues': (book, "Illustration 3D : un livre ouvert d'où s'envolent de petits signes lumineux orange."),
    'fusion-electricite': (tokamak, "Illustration 3D : un réacteur à fusion en forme d'anneau métallique, traversé par un anneau de plasma rose."),
    'memoire-commune': (tablets, "Illustration 3D : une pile de tablettes lumineuses orange et blanches qui s'élève, entourée de points de lumière."),
    'quartet-tunisien': (medal_r, "Illustration 3D : la médaille d'or du prix Nobel de la paix, gravée « PRO PACE », debout dans son écrin de velours rouge."),
    'fusion-ignition': (lasers_r, "Illustration 3D : un petit cylindre doré au centre de dizaines de fins faisceaux laser bleus qui convergent vers lui."),
}

def setup(acc):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    # Seamless photo backdrop: floor that curves up into a back wall, warm grey with a hint of the room colour
    tone = tuple(0.035 + 0.03 * c for c in acc)
    bpy.ops.mesh.primitive_plane_add(size=1)
    sweep = bpy.context.object
    import bmesh
    me = sweep.data; bm = bmesh.new()
    rows = []
    for k in range(40):  # profile: flat floor y in [-8, 2], quarter circle r=3, wall up to z=12
        t = k / 39
        if t < 0.35: y, z = -8 + (t / 0.35) * 10, 0
        elif t < 0.7: a = (t - 0.35) / 0.35 * math.pi / 2; y, z = 2 + math.sin(a) * 3, 3 - math.cos(a) * 3
        else: y, z = 5, 3 + (t - 0.7) / 0.3 * 9
        rows.append((bm.verts.new((-12, y, z)), bm.verts.new((12, y, z))))
    for (a1, b1), (a2, b2) in zip(rows, rows[1:]): bm.faces.new((a1, b1, b2, a2))
    bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    me.materials.append(mat(tone, 0.6))
    # Museum plinth: honed dark stone, bevelled edges (motifs stand on it, top at z = 0.3)
    plinth = add('cylinder', mat(rgb('2c2e33'), 0.35), vertices=96, radius=1.25, depth=0.3, location=(0, 0, 0.15))
    bev = plinth.modifiers.new('b', 'BEVEL'); bev.width, bev.segments = 0.02, 4
    # Studio lights: big softbox key, soft fill, rim in the room colour
    def softbox(loc, rot, size, energy, color=(1, 0.98, 0.95)):
        bpy.ops.object.light_add(type='AREA', location=loc); l = bpy.context.object
        l.data.shape, l.data.size, l.data.size_y = 'RECTANGLE', size[0], size[1]
        l.data.energy, l.data.color = energy, color
        l.rotation_euler = tuple(math.radians(v) for v in rot)
    softbox((3.2, -3.2, 4.2), (45, 0, 45), (3, 2), 650)
    softbox((-4, -2.5, 2.2), (70, 0, -60), (3, 3), 160)
    softbox((-1.5, 3.0, 3.6), (-55, 0, -160), (2.5, 0.6), 420, acc)
    bpy.ops.object.empty_add(location=(0, 0, 1.15)); target = bpy.context.object
    bpy.ops.object.camera_add(location=(0, -7.6, 2.3)); cam = bpy.context.object
    cam.data.lens = 95  # portrait lens: no wide-angle distortion, like a product photo
    cam.data.dof.use_dof, cam.data.dof.focus_object, cam.data.dof.aperture_fstop = True, target, 2.8
    c = cam.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    sc.camera = cam
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    nt = sc.world.node_tree; bg = nt.nodes['Background']
    if os.path.exists(HDRI):  # real studio light: soft reflections on metal and glass
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI)
        nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.55
    else:
        bg.inputs[0].default_value = (0.05, 0.05, 0.055, 1)
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = d.type != 'CPU'
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
    sc.cycles.samples = 384; sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.transmission_bounces = 12, 12  # glass needs bounces to look like glass
    sc.render.resolution_x, sc.render.resolution_y = 1024, 768
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.quality = 82

# Every motif object: smooth shading and a small bevel, so edges catch the light like real objects
BEVEL = 0.006
def finish(objs):
    for o in objs:
        if o.get('asset') or (o.parent and o.parent.get('asset')): continue
        for f in o.data.polygons: f.use_smooth = True
        if not any(m.type == 'DISPLACE' for m in o.modifiers) and len(o.data.polygons) < 4000:
            b = o.modifiers.new('bevel', 'BEVEL'); b.width, b.segments, b.limit_method = BEVEL, 2, 'ANGLE'
            b.harden_normals = True

content = json.load(open(os.path.join(ROOT, 'content', 'exhibits.json'), encoding='utf8'))
for e in content['exhibits']:
    if e['id'] not in EXHIBITS or (only and e['id'] not in only): continue
    if e.get('credit'): continue  # a photo or an AI image replaced the render: never overwrite it
    motif, alt = EXHIBITS[e['id']]
    acc = rgb(ACCENT[e['room']])
    setup(acc)
    BEVEL = 0.006
    staging(KIND.get(e['id'], 'studio'), acc)
    if e['id'] in MACRO: staging('table', acc); macro_staging(*MACRO_CAM.get(e['id'], ()))
    n0 = set(bpy.data.objects)
    motif(acc)
    finish([o for o in bpy.data.objects if o not in n0 and o.type == 'MESH'])
    bpy.context.scene.render.filepath = os.path.join(OUT, e['id'] + '.webp')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', e['id'], flush=True)

json.dump({k: v[1] for k, v in EXHIBITS.items()}, open(os.path.join(ROOT, 'blender', 'alt.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=2)
