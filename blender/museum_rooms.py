# Every room of the museum as a real gallery, rendered as 360° panoramas (equirectangular) from 3 stops.
# The visitor moves from stop to stop with buttons; paintings, the sculpture and the door are hotspots.
# Rules followed: arjun988/blender-skills (MIT) — archviz (eye 1.6 m, plausible glass, real scale),
# lighting (every light has a visible fixture, named LGT_*), set-dressing (small story clusters, paths clear).
#
# Run from musee/ (Blender, or python with the bpy module):
#   python blender/museum_rooms.py -- <out_dir> <room-id> [stop indexes, default all] [--still]
# Writes <out_dir>/<room>/stop-<i>.png and <out_dir>/<room>/hotspots.json (positions in three.js axes).
import bpy, sys, os, math, json
from mathutils import Vector

ROOT = os.getcwd()
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STILL = '--still' in args
args = [a for a in args if a != '--still']
OUT, ROOM = args[0], args[1]
ONLY = [int(a) for a in args[2:]]
IMG = os.path.join(ROOT, 'public', 'assets', 'exhibits')
DATA = json.load(open(os.path.join(ROOT, 'content', 'exhibits.json')))

def rgb(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))

# room → look, sculpture (= one exhibit), wall text, the door and where it leads
ROOMS = {
    'hall': dict(wall='2b2419', sculpture=None, props=[], title="MUSÉE DES RÉUSSITES DE L'HUMANITÉ",
                 door='SALLE 1 · 2006–2015', door_c='6fc3df', to='2006-2015', shows='temporaire'),
    '2006-2015': dict(wall='1c2a34', sculpture=('helix', 'crispr-cas9'), props=['rock', 'globe'],
                      title='LES ANNÉES DE LA CONNEXION', door='SALLE 2 · 2016–2025', door_c='b48cf2', to='2016-2025'),
    '2016-2025': dict(wall='2e2238', sculpture=('mirror', 'jwst-premieres-images'), props=['goban', 'vial'],
                      title='LES ANNÉES DES GRANDS REGARDS', door='SALLE 3 · 2026–2035', door_c='7fd99a', to='2026-2035'),
    '2026-2035': dict(wall='1c2c23', sculpture=('moon', 'retour-lune'), props=['panel', 'globe'],
                      title='LES ANNÉES DE LA RÉPARATION', door='SALLE 4 · 2036–2046', door_c='f28c6f', to='2036-2046'),
    '2036-2046': dict(wall='34211c', sculpture=('fusion', 'fusion-electricite'), props=['rock', 'book'],
                      title='LES ANNÉES DE LA MÉMOIRE', door='RETOUR AU HALL', door_c='f2b544', to='hall'),
}
ACC = {'hall': 'f2b544', '2006-2015': '6fc3df', '2016-2025': 'b48cf2', '2026-2035': '7fd99a', '2036-2046': 'f28c6f'}
cfg = ROOMS[ROOM]
exhibits = sorted([e for e in DATA['exhibits'] if e['room'] == cfg.get('shows', ROOM)], key=lambda e: e['year'])
sculpt_id = cfg['sculpture'][1] if cfg['sculpture'] else None
hanging = [e for e in exhibits if e['id'] != sculpt_id]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- helpers ----------
def mat(hexa, rough=0.5, metal=0.0, emit=0.0, glass=0.0, name='m'):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb(hexa), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb(hexa), 1)
        b.inputs['Emission Strength'].default_value = emit
    if glass:
        b.inputs['Transmission Weight'].default_value = glass
        b.inputs['IOR'].default_value = 1.45
    return m

def image_mat(path, emit=0.35):
    m = bpy.data.materials.new('img')
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = emit
    b.inputs['Roughness'].default_value = 0.35
    return m

def floor_mat():
    m = bpy.data.materials.new('floor')
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    c = nt.nodes.new('ShaderNodeTexChecker')
    c.inputs['Scale'].default_value = 14
    c.inputs['Color1'].default_value = (*rgb('2a2522'), 1)
    c.inputs['Color2'].default_value = (*rgb('1f1b19'), 1)
    nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12
    return m

def box(m, loc, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = size; o.data.materials.append(m)
    return o

def cyl(m, loc, r, h, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.object; o.data.materials.append(m)
    return o

def sphere(m, loc, r, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object; o.data.materials.append(m)
    return o

def torus(m, loc, R, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=64, minor_segments=20)
    o = bpy.context.object; o.data.materials.append(m)
    return o

def rod(m, p, q, r, verts=10):
    p, q = Vector(p), Vector(q)
    d = q - p
    o = cyl(m, (p + q) / 2, r, d.length, verts)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o

def text(body, m, loc, size, rot=(math.pi / 2, 0, math.pi), align='CENTER', depth=0.01):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body, o.data.size, o.data.align_x, o.data.extrude = body, size, align, depth
    o.data.materials.append(m)
    return o

def light(kind, name, loc, energy, color=(1, 0.9, 0.75), **kw):
    bpy.ops.object.light_add(type=kind, location=loc)
    L = bpy.context.object; L.name = f'LGT_{name}'
    L.data.energy, L.data.color = energy, color
    for k, v in kw.items(): setattr(L.data, k, v)
    return L

def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- palette ----------
GOLD = mat('c9a45c', 0.3, 0.9); BRASS = mat('b8924f', 0.35, 0.9); STONE = mat('e9e2d4', 0.55)
WALL = mat(cfg['wall'], 0.85); WAINSCOT = mat('1a1612', 0.6); CEIL = mat('17131c', 0.9)
WOOD = mat('3a2618', 0.45); LEATHER = mat('5a1e22', 0.55); VELVET = mat('8a1c2b', 0.7)
GLASS = mat('ffffff', 0.02, glass=1.0); PLINTH = mat('efe9df', 0.45); PEOPLE = mat('2b2a30', 0.7)
SKY = mat('fff1d6', 0.5, emit=2.2); DOOR = mat(cfg['door_c'], 0.5, emit=4); ACCENT = mat(ACC[ROOM], 0.35, emit=1.0)

W, H, DY = 14, 7.5, -24
X = W / 2

# ---------- shell ----------
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -11, 0))
fl = bpy.context.object; fl.scale = (W, 28, 1); fl.data.materials.append(floor_mat())
box(CEIL, (0, -11, H + 0.1), (W, 28, 0.2))
for s in (-1, 1):
    box(WALL, (s * (X + 0.1), -11, H / 2), (0.2, 28, H))
    box(WAINSCOT, (s * (X - 0.02), -11, 0.6), (0.06, 28, 1.2))
    box(GOLD, (s * (X - 0.05), -11, 1.22), (0.05, 28, 0.04))
    box(GOLD, (s * (X - 0.08), -11, H - 0.5), (0.1, 28, 0.12))
box(WALL, (0, 2.6, H / 2), (W, 0.2, H))                        # entrance wall behind the visitor
box(mat('0e0c0a', 0.9), (0, 2.48, 2.0), (3.0, 0.05, 4.0))      # the way we came in
box(BRASS, (0, 2.44, 4.2), (3.3, 0.06, 0.16))
for s in (-1, 1):
    box(BRASS, (s * 1.58, 2.44, 2.1), (0.16, 0.06, 4.2))
box(SKY, (0, -11, H - 0.02), (3.2, 22, 0.05))
for y in range(-22, 2, 2):
    box(CEIL, (0, y - 0.5, H - 0.15), (3.6, 0.12, 0.3))
for s in (-1, 1):
    box(CEIL, (s * 1.8, -11, H - 0.15), (0.12, 22, 0.3))
for s in (-1, 1):
    box(WALL, (s * 4.25, DY, H / 2), (5.5, 0.3, H))
box(WALL, (0, DY, 5.85), (3.0, 0.3, 3.3))
box(BRASS, (0, DY + 0.16, 4.2), (3.3, 0.06, 0.16))
for s in (-1, 1):
    box(BRASS, (s * 1.58, DY + 0.16, 2.1), (0.16, 0.06, 4.2))
text(cfg['door'], DOOR, (0, DY + 0.2, 4.55), 0.32)
text(cfg['title'], GOLD, (0, DY + 0.2, 6.2), 0.36 if len(cfg['title']) < 32 else 0.3)
box(mat('0e1210', 0.8), (0, DY - 4, H / 2), (W, 0.2, H))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, DY - 2, 0.001)); o = bpy.context.object; o.scale = (8, 4, 1); o.data.materials.append(floor_mat())
light('POINT', 'Accent_NextRoom', (0, DY - 2.5, 3), 900, rgb(cfg['door_c']))
sphere(DOOR, (0.6, DY - 2.8, 1.35), 0.28, 3); cyl(PLINTH, (0.6, DY - 2.8, 0.5), 0.35, 1.0)

def column(x, y):
    cyl(STONE, (x, y, 0.15), 0.52, 0.3); cyl(STONE, (x, y, H / 2), 0.36, H - 0.6, 40)
    cyl(STONE, (x, y, H - 0.45), 0.5, 0.3); cyl(GOLD, (x, y, 0.32), 0.42, 0.04)
for y in (-3, -9.5, -16, -21.5):
    for s in (-1, 1): column(s * 4.7, y)

hot = []  # hotspots: {kind, id, pos} in Blender world coords (converted at the end)

def painting(e, x, y, facing, w=2.6, h=1.95):
    rot = (math.pi / 2, 0, -math.pi / 2 if facing > 0 else math.pi / 2)
    zc, nx = 2.55, 0.06 * facing
    box(GOLD, (x + nx, y, zc), (0.12, w + 0.36, h + 0.36))
    box(mat('efe7d6', 0.8), (x + nx * 2, y, zc), (0.06, w + 0.12, h + 0.12))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + nx * 2.7, y, zc), rotation=rot)
    p = bpy.context.object; p.scale = (w, h, 1); p.data.materials.append(image_mat(os.path.join(IMG, os.path.basename(e['image']))))
    rod(BRASS, (x + nx, y, zc + h / 2 + 0.25), (x + facing * 0.45, y, zc + h / 2 + 0.4), 0.02)
    box(BRASS, (x + facing * 0.45, y, zc + h / 2 + 0.4), (0.12, 0.9, 0.08))
    L = light('AREA', 'Picture_' + e['id'], (x + facing * 0.5, y, zc + h / 2 + 0.33), 110, (1, 0.86, 0.66), size=0.9)
    L.rotation_euler = (0, -facing * math.radians(125), 0)
    box(mat('efe7d6', 0.7), (x + nx * 2, y + (w / 2 + 0.55) * (1 if facing > 0 else -1), 1.6), (0.03, 0.42, 0.3))
    hot.append({'kind': 'oeuvre', 'id': e['id'], 'pos': (x + nx * 3, y, zc)})

def poster(room_id, x, y, facing):  # hall: one tall banner per era room
    r = next(r for r in DATA['rooms'] if r['id'] == room_id)
    box(mat(ACC[room_id], 0.6, emit=0.25), (x + 0.05 * facing, y, 3.2), (0.04, 2.0, 3.6))
    rz = -math.pi / 2 if facing > 0 else math.pi / 2
    text(r['period'], mat('14100c', 0.6), (x + 0.09 * facing, y, 3.7), 0.34, rot=(math.pi / 2, 0, rz))
    text(r['title'].split('—')[0].strip().upper(), mat('14100c', 0.6), (x + 0.09 * facing, y, 4.4), 0.28, rot=(math.pi / 2, 0, rz))
    L = light('AREA', 'Banner_' + room_id, (x + facing * 1.2, y, 5.6), 160, (1, 0.9, 0.75), size=1.2)
    aim(L, (x, y, 3.2))

slots = [(-X, -6.3, 1), (X, -6.3, -1), (-X, -13, 1), (X, -13, -1)]
for (x, y, f), e in zip(slots, hanging):
    painting(e, x, y, f)
if ROOM == 'hall':
    for (x, y, f), rid in zip([(-X, -13, 1), (X, -13, -1), (-X, -19.5, 1), (X, -19.5, -1)], ['2006-2015', '2016-2025', '2026-2035', '2036-2046']):
        poster(rid, x, y, f)

# ---------- the room's sculpture (one of its exhibits), off-axis so the door stays in view ----------
SX, SY = 2.0, -12.5
def ropes(r=2.1):
    posts = [(SX + math.cos(a) * r, SY + math.sin(a) * r) for a in [i * math.pi / 4 for i in range(8)]]
    for i, (px, py) in enumerate(posts):
        cyl(BRASS, (px, py, 0.03), 0.16, 0.06); cyl(BRASS, (px, py, 0.5), 0.03, 1.0, 12); sphere(BRASS, (px, py, 1.02), 0.06)
        if i == 2: continue
        qx, qy = posts[(i + 1) % 8]; mx, my = (px + qx) / 2, (py + qy) / 2
        rod(VELVET, (px, py, 0.95), (mx, my, 0.78), 0.025); rod(VELVET, (mx, my, 0.78), (qx, qy, 0.95), 0.025)

kind = cfg['sculpture'][0] if cfg['sculpture'] else 'timering'
cyl(PLINTH, (SX, SY, 0.4), 1.3, 0.8, 6)
if kind == 'mirror':
    box(BRASS, (SX, SY, 1.6), (0.12, 0.12, 1.6))
    m, cz, r = mat('d9a441', 0.18, 1.0), 3.0, 0.4
    pts = [(0, 0)] + [(math.cos(a) * r * k, math.sin(a) * r * k) for k, off in ((1.75, math.pi / 6), (3.5, math.pi / 6), (3.03, 0)) for a in [i * math.pi / 3 + off for i in range(6)]]
    for hx, hz in pts:
        o = cyl(m, (SX + hx, SY, cz + hz), r * 0.97, 0.06, 6); o.rotation_euler = (math.radians(75), 0, 0)
    box(mat('1a1620', 0.6), (SX, SY - 0.35, cz), (2.6, 0.12, 2.6))
elif kind == 'helix':
    a_m, b_m, rung = mat(ACC[ROOM], 0.3, emit=0.6), mat('efe8da', 0.35), mat('c9a45c', 0.35, 0.8)
    for i in range(44):
        t, z = i * 0.33, 0.95 + i * 0.075
        p = (SX + math.cos(t) * 0.7, SY + math.sin(t) * 0.7, z); q = (SX - math.cos(t) * 0.7, SY - math.sin(t) * 0.7, z)
        sphere(a_m, p, 0.11); sphere(b_m, q, 0.11)
        if i % 2 == 0 and not 20 <= i <= 23: rod(rung, p, q, 0.03)   # the cut made by the genetic scissors
elif kind == 'moon':
    moon = sphere(mat('bdb8ae', 0.9), (SX, SY, 2.6), 1.3, 4)
    for v in [(0.5, -0.8, 0.3), (-0.4, -0.85, -0.2), (0.1, -0.7, 0.7), (-0.7, -0.6, 0.4), (0.8, -0.4, -0.4)]:
        d = Vector(v).normalized(); s = sphere(mat('8f8a80', 0.95), Vector((SX, SY, 2.6)) + d * 1.22, 0.22, 2); s.scale = (1, 1, 0.35)
        s.rotation_mode = 'QUATERNION'; s.rotation_quaternion = d.to_track_quat('Z', 'Y')
    box(BRASS, (SX, SY, 1.05), (0.1, 0.1, 0.5))
    lander = Vector((SX + 0.3, SY - 0.9, 3.75))
    cyl(GOLD, lander, 0.14, 0.18, 8); rod(BRASS, lander, lander + Vector((0, 0, 0.3)), 0.012)
elif kind == 'fusion':
    torus(mat('9aa3ad', 0.25, 1.0), (SX, SY, 2.6), 1.2, 0.42, (math.pi / 2, 0, 0))
    torus(mat(ACC[ROOM], 0.3, emit=9), (SX, SY, 2.6), 1.2, 0.18, (math.pi / 2, 0, 0))
    for i in range(12):
        a = i * math.pi / 6
        o = torus(mat('c9a45c', 0.3, 0.9), (SX + math.cos(a) * 1.2, SY, 2.6 + math.sin(a) * 1.2), 0.5, 0.05, (0, math.pi / 2 - a, 0))
    box(BRASS, (SX, SY, 1.1), (0.25, 0.25, 0.6))
    light('POINT', 'Plasma', (SX, SY - 0.4, 2.6), 150, rgb(ACC[ROOM]))
else:  # hall: a ring of time, one light per era
    torus(mat('c9a45c', 0.25, 1.0), (SX, SY, 2.9), 1.6, 0.09, (math.pi / 2, 0, 0))
    for i, rid in enumerate(['2006-2015', '2016-2025', '2026-2035', '2036-2046']):
        a = math.pi / 2 - i * math.pi / 2
        sphere(mat(ACC[rid], 0.3, emit=3), (SX + math.cos(a) * 1.6, SY, 2.9 + math.sin(a) * 1.6), 0.22, 3)
    sphere(mat('f2b544', 0.2, 0.8, emit=0.4), (SX, SY, 2.9), 0.45, 3)
    box(BRASS, (SX, SY, 1.15), (0.12, 0.12, 0.7))
ropes()
L = light('SPOT', 'Spot_Sculpture', (SX, -7, H - 0.3), 2500, spot_size=math.radians(34)); aim(L, (SX, SY, 2.8))
if sculpt_id:
    hot.append({'kind': 'oeuvre', 'id': sculpt_id, 'pos': (SX, SY, 2.8)})

# ---------- display cases (a small story cluster each) ----------
def vitrine(x, y, fill):
    box(PLINTH, (x, y, 0.5), (1.1, 0.8, 1.0)); box(GOLD, (x, y, 1.01), (1.12, 0.82, 0.02))
    box(GLASS, (x, y, 1.42), (1.05, 0.75, 0.8)); fill(x, y, 1.02)
    light('POINT', 'Practical_Vitrine', (x, y, 1.75), 25)

def goban(x, y, z):
    box(WOOD, (x, y, z + 0.06), (0.62, 0.62, 0.12))
    black, white = mat('101010', 0.25), mat('f4f1ea', 0.25)
    for i, (a, b) in enumerate([(2, 2), (3, 4), (5, 3), (4, 5), (6, 6), (2, 6), (5, 5)]):
        s = sphere(black if i % 2 else white, (x - 0.27 + a * 0.0675, y - 0.27 + b * 0.0675, z + 0.13), 0.03); s.scale.z = 0.45
def vial(x, y, z):
    for i, dx in enumerate((-0.25, 0, 0.25)):
        cyl(GLASS, (x + dx, y, z + 0.18), 0.07, 0.34, 24)
        cyl(mat('f2a7c4' if i != 1 else 'a7d8f2', 0.3, emit=0.6), (x + dx, y, z + 0.12), 0.06, 0.2, 24)
        cyl(mat('c94a5c', 0.4), (x + dx, y, z + 0.38), 0.075, 0.06, 24)
def rock(x, y, z):
    s = sphere(mat('a5532e' if ROOM == '2036-2046' else '4a4540', 0.95), (x, y, z + 0.2), 0.2, 2); s.scale = (1.3, 1, 0.8)
    cyl(BRASS, (x + 0.3, y, z + 0.02), 0.06, 0.04)
def globe(x, y, z):
    sphere(mat('2a6fb0', 0.5), (x, y, z + 0.28), 0.24, 3); box(BRASS, (x, y, z + 0.02), (0.2, 0.2, 0.04))
def panel(x, y, z):
    o = box(mat('1d3a6b', 0.2, 0.6), (x, y, z + 0.25), (0.6, 0.4, 0.02)); o.rotation_euler = (math.radians(35), 0, 0)
    box(BRASS, (x, y, z + 0.1), (0.04, 0.04, 0.2))
def book(x, y, z):
    for i, c in enumerate(['7a2e2e', '2e4a7a', 'c9a45c']):
        box(mat(c, 0.7), (x, y, z + 0.04 + i * 0.07), (0.42 - i * 0.04, 0.3, 0.06))
PROPS = dict(goban=goban, vial=vial, rock=rock, globe=globe, panel=panel, book=book)
for (x, y), p in zip([(-2.6, -7.2), (2.6, -18)], cfg['props']):
    vitrine(x, y, PROPS[p])

def bench(x, y, length=2.4):
    box(LEATHER, (x, y, 0.45), (length, 0.6, 0.12))
    for dx in (-length / 2 + 0.15, length / 2 - 0.15): box(WOOD, (x + dx, y, 0.2), (0.08, 0.5, 0.4))
bench(SX, -9.0); bench(-2.8, -16.8, 1.8)

def plant(x, y):
    cyl(mat('3a2a1e', 0.6), (x, y, 0.3), 0.3, 0.6, 16)
    for i, (dx, dy, dz, r) in enumerate([(0, 0, 1.0, 0.42), (0.18, 0.1, 1.35, 0.3), (-0.15, -0.1, 1.3, 0.32)]):
        sphere(mat('2f5a32', 0.8), (x + dx, y + dy, dz), r, 2)
plant(-5.9, -22.8); plant(5.9, -22.8)

# timeline in the floor: the years of this room
per = next(r['period'] for r in DATA['rooms'] if r['id'] == ROOM)
years = [int(per[:4]) + i for i in range(10)] if ROOM != 'hall' else [2006, 2016, 2026, 2036, 2046]
box(BRASS, (0, -11.5, 0.003), (0.06, 23, 0.006))
step = 22 / len(years)
for i, yr in enumerate(years):
    y = -1.2 - i * step
    cyl(BRASS, (0, y, 0.004), 0.12, 0.008)
    text(str(yr), BRASS, (-0.28, y + 0.08, 0.006), 0.22, rot=(0, 0, math.pi), align='LEFT', depth=0.002)

def person(x, y, h=1.72):
    cyl(PEOPLE, (x, y, h * 0.28), 0.13, h * 0.56, 12); cyl(PEOPLE, (x, y, h * 0.68), 0.2, h * 0.32, 14); sphere(PEOPLE, (x, y, h * 0.9), 0.11)
person(-5.6, -12.2); person(5.5, -7.0, 1.62)

light('AREA', 'Key_Skylight', (0, -11, H - 0.1), 900, (1, 0.93, 0.82), shape='RECTANGLE', size=3, size_y=22)
world = bpy.data.worlds.new('w'); scene.world = world
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (*rgb('120e0b'), 1); bg.inputs['Strength'].default_value = 0.4
vol = world.node_tree.nodes.new('ShaderNodeVolumeScatter')
vol.inputs['Density'].default_value = 0.006; vol.inputs['Anisotropy'].default_value = 0.5
world.node_tree.links.new(vol.outputs['Volume'], world.node_tree.nodes['World Output'].inputs['Volume'])

# ---------- stops, hotspots, render ----------
STOPS = [(0, 0.0), (0, -8.6), (0, -18.4)]
hot.append({'kind': 'porte', 'id': cfg['to'], 'pos': (0, DY, 2.1)})
def three(p): return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]   # Blender Z-up → three.js Y-up
os.makedirs(os.path.join(OUT, ROOM), exist_ok=True)
json.dump({'room': ROOM, 'eye': 1.6, 'stops': [three((x, y, 1.6)) for x, y in STOPS],
           'hotspots': [{**h, 'pos': three(h['pos'])} for h in hot]},
          open(os.path.join(OUT, ROOM, 'hotspots.json'), 'w'), ensure_ascii=False, indent=1)

bpy.ops.object.camera_add(location=(0, 0, 1.6))
cam = bpy.context.object; scene.camera = cam
cam.rotation_euler = (math.radians(90), 0, math.radians(180))   # level, facing into the room (-Y)
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get('SAMPLES', 24)); scene.cycles.use_denoising = True; scene.cycles.max_bounces = 4
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.image_settings.file_format = 'PNG'
if STILL:
    cam.location = (-0.5, 1.2, 1.62); cam.rotation_euler = (math.radians(90), 0, math.radians(184))
    scene.render.resolution_x, scene.render.resolution_y = 780, 1688
    cam.data.lens = 15; cam.data.sensor_fit = 'VERTICAL'
    scene.render.filepath = os.path.join(OUT, ROOM, 'still-phone.png')
    bpy.ops.render.render(write_still=True); sys.exit(0)
cam.data.type = 'PANO'
cam.data.panorama_type = 'EQUIRECTANGULAR'
RES = int(os.environ.get('RES', 3072))
scene.render.resolution_x, scene.render.resolution_y = RES, RES // 2
for i, (x, y) in enumerate(STOPS):
    if ONLY and i not in ONLY: continue
    cam.location = (x, y, 1.6)
    scene.render.filepath = os.path.join(OUT, ROOM, f'stop-{i}.png')
    bpy.ops.render.render(write_still=True)
    print('wrote', scene.render.filepath, flush=True)
