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

# id -> (motif, alt text)
EXHIBITS = {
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
