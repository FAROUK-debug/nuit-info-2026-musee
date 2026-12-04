# A real gallery room of the museum (Salle 2, 2016-2025): stone floor with a brass timeline inlaid,
# columns, skylight, a central sculpture behind velvet ropes, glass display cases, benches, visitors,
# paintings in gilt frames under picture lights, and an open door glowing onto the next room.
# Run from the repo root (Blender, or `python` with the bpy module):
#   python blender/museum_hall.py -- <out_dir> [desktop|phone|glb ...]
import bpy, sys, os, math
from mathutils import Vector

ROOT = os.getcwd()
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else os.path.join(ROOT, 'renders')
JOBS = args[1:] or ['desktop', 'phone']
os.makedirs(OUT, exist_ok=True)
IMG = os.path.join(ROOT, 'public', 'assets', 'exhibits')

def rgb(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- helpers ----------
def mat(hexa, rough=0.5, metal=0.0, emit=0.0, glass=0.0, name='m'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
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
    m.use_nodes = True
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
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    c = nt.nodes.new('ShaderNodeTexChecker')
    c.inputs['Scale'].default_value = 14
    c.inputs['Color1'].default_value = (*rgb('2a2522'), 1)
    c.inputs['Color2'].default_value = (*rgb('1f1b19'), 1)
    nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12
    return m

def box(m, loc, size, name='box'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.data.materials.append(m)
    return o

def cyl(m, loc, r, h, verts=32, name='cyl'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    return o

def sphere(m, loc, r, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object
    o.data.materials.append(m)
    return o

def rod(m, p, q, r, verts=10):
    p, q = Vector(p), Vector(q)
    d = q - p
    o = cyl(m, (p + q) / 2, r, d.length, verts)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o

def text(body, m, loc, size, rot=(0, 0, 0), align='CENTER', depth=0.01):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = align
    o.data.extrude = depth
    o.data.materials.append(m)
    return o

# ---------- palette (Salle 2 = violet of the era) ----------
GOLD = mat('c9a45c', 0.3, 0.9, name='gold')
BRASS = mat('b8924f', 0.35, 0.9, name='brass')
STONE = mat('e9e2d4', 0.55, name='stone')
WALL = mat('2e2238', 0.85, name='wall')
WAINSCOT = mat('1f1828', 0.6, name='wainscot')
CEIL = mat('17131c', 0.9, name='ceiling')
WOOD = mat('3a2618', 0.45, name='wood')
LEATHER = mat('5a1e22', 0.55, name='leather')
VELVET = mat('8a1c2b', 0.7, name='velvet')
GLASS = mat('ffffff', 0.02, glass=1.0, name='glass')
PLINTH = mat('efe9df', 0.45, name='plinth')
PEOPLE = mat('2b2a30', 0.7, name='people')
SKY = mat('fff1d6', 0.5, emit=2.2, name='skylight')
GREEN = mat('7fd99a', 0.5, emit=4, name='door-light')
ACCENT = mat('d9c2f7', 0.4, emit=1.2, name='accent')

W, D, H = 14, 26, 7.5          # room: x -7..7, y +2..-24, height
X = W / 2

# ---------- shell ----------
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -11, 0))
fl = bpy.context.object; fl.scale = (W, D + 2, 1); fl.data.materials.append(floor_mat())
box(CEIL, (0, -11, H + 0.1), (W, D + 2, 0.2))
for s in (-1, 1):
    box(WALL, (s * (X + 0.1), -11, H / 2), (0.2, D + 2, H))
    box(WAINSCOT, (s * (X - 0.02), -11, 0.6), (0.06, D + 2, 1.2))
    box(GOLD, (s * (X - 0.05), -11, 1.22), (0.05, D + 2, 0.04))     # chair rail
    box(GOLD, (s * (X - 0.08), -11, H - 0.5), (0.1, D + 2, 0.12))   # crown molding
# skylight: a long glowing lantern in a coffered ceiling
box(SKY, (0, -11, H - 0.02), (3.2, 20, 0.05))
for y in range(-20, 0, 2):
    box(CEIL, (0, y - 0.5, H - 0.15), (3.6, 0.12, 0.3))
for s in (-1, 1):
    box(CEIL, (s * 1.8, -11, H - 0.15), (0.12, 20, 0.3))

# back wall with an open door onto Salle 3
DY = -24
for s in (-1, 1):
    box(WALL, (s * 4.25, DY, H / 2), (5.5, 0.3, H))
box(WALL, (0, DY, 5.85), (3.0, 0.3, 3.3))
box(BRASS, (0, DY + 0.16, 4.2), (3.3, 0.06, 0.16))
for s in (-1, 1):
    box(BRASS, (s * 1.58, DY + 0.16, 2.1), (0.16, 0.06, 4.2))
text('SALLE 3 · 2026–2035', GREEN, (0, DY + 0.2, 4.55), 0.32, rot=(math.pi / 2, 0, math.pi))
text('LES ANNÉES DES GRANDS REGARDS', GOLD, (0, DY + 0.2, 6.2), 0.36, rot=(math.pi / 2, 0, math.pi))
# the next room, seen through the door: green-lit wall and a lone plinth
box(mat('16261c', 0.8), (0, DY - 4, H / 2), (W, 0.2, H))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, DY - 2, 0.001)); o = bpy.context.object; o.scale = (8, 4, 1); o.data.materials.append(floor_mat())
cyl(PLINTH, (0.6, DY - 2.6, 0.5), 0.35, 1.0)
sphere(GREEN, (0.6, DY - 2.6, 1.35), 0.28, 3)

# ---------- columns ----------
def column(x, y):
    cyl(STONE, (x, y, 0.15), 0.52, 0.3)
    cyl(STONE, (x, y, H / 2), 0.36, H - 0.6, 40)
    cyl(STONE, (x, y, H - 0.45), 0.5, 0.3)
    cyl(GOLD, (x, y, 0.32), 0.42, 0.04)
for y in (-3, -9.5, -16, -21.5):
    for s in (-1, 1):
        column(s * 4.7, y)

# ---------- paintings with picture lights ----------
def painting(img, x, y, facing, w=2.6, h=1.95):
    rot = (math.pi / 2, 0, -math.pi / 2 if facing > 0 else math.pi / 2)
    zc = 2.55
    nx = 0.0 if facing == 0 else 0.06 * facing
    fr = box(GOLD, (x + nx, y, zc), (0.12, w + 0.36, h + 0.36))
    box(mat('efe7d6', 0.8), (x + nx * 2, y, zc), (0.06, w + 0.12, h + 0.12))   # mat board
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + nx * 2.7, y, zc), rotation=rot)
    p = bpy.context.object; p.scale = (w, h, 1); p.data.materials.append(image_mat(os.path.join(IMG, img)))
    # brass picture light above the frame
    rod(BRASS, (x + nx, y, zc + h / 2 + 0.25), (x + facing * 0.45, y, zc + h / 2 + 0.4), 0.02)
    box(BRASS, (x + facing * 0.45, y, zc + h / 2 + 0.4), (0.12, 0.9, 0.08))
    bpy.ops.object.light_add(type='AREA', location=(x + facing * 0.5, y, zc + h / 2 + 0.33))
    L = bpy.context.object; L.name = 'LGT_Picture_' + img.split('.')[0]; L.data.energy = 110; L.data.size = 0.9; L.data.color = (1, 0.86, 0.66)
    L.rotation_euler = (0, -facing * math.radians(125), 0)
    # wall label (cartel)
    box(mat('efe7d6', 0.7), (x + nx * 2, y + (w / 2 + 0.55) * (1 if facing > 0 else -1), 1.6), (0.03, 0.42, 0.3))

painting('alphago.webp', -X, -6.3, 1)
painting('trou-noir-image.webp', -X, -13, 1)
painting('vaccins-arn.webp', X, -6.3, -1)
painting('alphafold.webp', X, -13, -1)
painting('jwst-premieres-images.webp', X, -19, -1)

# ---------- the room's sculpture: a gold segmented telescope mirror, off-axis so the door stays in view ----------
SX = 2.0
cyl(PLINTH, (SX, -12.5, 0.4), 1.3, 0.8, 6)
box(BRASS, (SX, -12.5, 1.6), (0.12, 0.12, 1.6))
mirror_m = mat('d9a441', 0.18, 1.0, name='mirror')
cx, cy, cz, r = SX, -12.5, 3.0, 0.4
hexes = [(0, 0)] + [(math.cos(a) * r * 1.75, math.sin(a) * r * 1.75) for a in [i * math.pi / 3 + math.pi / 6 for i in range(6)]]
hexes += [(math.cos(a) * r * 3.5, math.sin(a) * r * 3.5) for a in [i * math.pi / 3 + math.pi / 6 for i in range(6)]]
hexes += [(math.cos(a) * r * 3.03, math.sin(a) * r * 3.03) for a in [i * math.pi / 3 for i in range(6)]]
for hx, hz in hexes:
    o = cyl(mirror_m, (cx + hx, cy, cz + hz), r * 0.97, 0.06, 6)
    o.rotation_euler = (math.pi / 2 - 0.25, 0, math.pi / 2 * 0 + math.radians(30) * 0)
    o.rotation_euler = (math.radians(75), 0, 0)
box(mat('1a1620', 0.6), (cx, cy - 0.35, cz), (2.6, 0.12, 2.6))  # dark backplane behind the segments
bpy.ops.object.light_add(type='SPOT', location=(SX, -7, H - 0.3))
L = bpy.context.object; L.name = 'LGT_Spot_Sculpture'; L.data.energy = 2500; L.data.spot_size = math.radians(34); L.data.color = (1, 0.9, 0.75)
L.rotation_euler = (Vector((SX, -12.5, 2.8)) - Vector((SX, -7, H - 0.3))).to_track_quat('-Z', 'Y').to_euler()
# velvet ropes around it
posts = [(SX + math.cos(a) * 2.1, -12.5 + math.sin(a) * 2.1) for a in [i * math.pi / 4 for i in range(8)]]
for i, (px, py) in enumerate(posts):
    cyl(BRASS, (px, py, 0.03), 0.16, 0.06)
    cyl(BRASS, (px, py, 0.5), 0.03, 1.0, 12)
    sphere(BRASS, (px, py, 1.02), 0.06)
    qx, qy = posts[(i + 1) % len(posts)]
    if i == 2: continue  # opening at the front so it reads as a rope line
    mx, my = (px + qx) / 2, (py + qy) / 2
    rod(VELVET, (px, py, 0.95), (mx, my, 0.78), 0.025)
    rod(VELVET, (mx, my, 0.78), (qx, qy, 0.95), 0.025)

# ---------- display cases ----------
def vitrine(x, y, fill):
    box(PLINTH, (x, y, 0.5), (1.1, 0.8, 1.0))
    box(GOLD, (x, y, 1.01), (1.12, 0.82, 0.02))
    box(GLASS, (x, y, 1.42), (1.05, 0.75, 0.8))
    fill(x, y, 1.02)
    bpy.ops.object.light_add(type='POINT', location=(x, y, 1.75))
    bpy.context.object.name = 'LGT_Practical_Vitrine'
    bpy.context.object.data.energy = 25

def goban(x, y, z):
    box(WOOD, (x, y, z + 0.06), (0.62, 0.62, 0.12))
    line = mat('1a1208', 0.8)
    for i in range(9):
        t = -0.27 + i * 0.0675
        box(line, (x + t, y, z + 0.121), (0.005, 0.54, 0.002))
        box(line, (x, y + t, z + 0.121), (0.54, 0.005, 0.002))
    black, white = mat('101010', 0.25), mat('f4f1ea', 0.25)
    for i, (a, b) in enumerate([(2, 2), (3, 4), (5, 3), (4, 5), (6, 6), (2, 6), (5, 5)]):
        s = sphere(black if i % 2 else white, (x - 0.27 + a * 0.0675, y - 0.27 + b * 0.0675, z + 0.13), 0.03, 2)
        s.scale.z = 0.45

def vial(x, y, z):
    for i, dx in enumerate((-0.25, 0, 0.25)):
        cyl(GLASS, (x + dx, y, z + 0.18), 0.07, 0.34, 24)
        cyl(mat('f2a7c4' if i != 1 else 'a7d8f2', 0.3, emit=0.6), (x + dx, y, z + 0.12), 0.06, 0.2, 24)
        cyl(mat('c94a5c', 0.4), (x + dx, y, z + 0.38), 0.075, 0.06, 24)

def protein(x, y, z):
    m = mat('b48cf2', 0.35, emit=0.6)
    pts = [(x + 0.28 * math.cos(t * 0.9) * (1 - t / 30), y + 0.18 * math.sin(t * 1.3), z + 0.1 + t * 0.017) for t in range(32)]
    for p, q in zip(pts, pts[1:]):
        rod(m, p, q, 0.03)

vitrine(-2.6, -7.2, goban)
vitrine(2.6, -7.2, vial)
vitrine(2.6, -18, protein)

# ---------- benches ----------
def bench(x, y, length=2.4):
    box(LEATHER, (x, y, 0.45), (length, 0.6, 0.12))
    for dx in (-length / 2 + 0.15, length / 2 - 0.15):
        box(WOOD, (x + dx, y, 0.2), (0.08, 0.5, 0.4))
bench(SX, -9.0)
bench(-2.8, -16.8, 1.8)

# ---------- brass timeline inlaid in the floor ----------
box(BRASS, (0, -12, 0.003), (0.06, 23, 0.006))
for i, year in enumerate(range(2016, 2026)):
    y = -1.5 - i * 2.4
    cyl(BRASS, (0, y, 0.004), 0.12, 0.008)
    text(str(year), BRASS, (-0.28, y + 0.08, 0.006), 0.22, rot=(0, 0, math.pi), align='LEFT', depth=0.002)

# ---------- visitors (silhouettes, for scale) ----------
def person(x, y, h=1.72, lean=0.0):
    cyl(PEOPLE, (x, y, h * 0.28), 0.13, h * 0.56, 12)
    cyl(PEOPLE, (x, y, h * 0.68), 0.2, h * 0.32, 14)
    sphere(PEOPLE, (x + lean, y, h * 0.9), 0.11)
person(-3.2, -11.2)
person(-2.7, -11.6, 1.58)
person(-0.9, -20.2, 1.78)

# ---------- light & world ----------
bpy.ops.object.light_add(type='AREA', location=(0, -11, H - 0.1))
L = bpy.context.object; L.name = 'LGT_Key_Skylight'; L.data.shape = 'RECTANGLE'; L.data.size = 3; L.data.size_y = 20; L.data.energy = 900; L.data.color = (1, 0.93, 0.82)
bpy.ops.object.light_add(type='POINT', location=(0, DY - 2.5, 3)); L = bpy.context.object; L.name = 'LGT_Accent_NextRoom'; L.data.energy = 900; L.data.color = rgb('7fd99a')
world = bpy.data.worlds.new('w'); scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*rgb('120e0b'), 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.4
if os.environ.get('HAZE', '1') == '1':
    vol = world.node_tree.nodes.new('ShaderNodeVolumeScatter')
    vol.inputs['Density'].default_value = 0.006
    vol.inputs['Anisotropy'].default_value = 0.5
    world.node_tree.links.new(vol.outputs['Volume'], world.node_tree.nodes['World Output'].inputs['Volume'])

# ---------- camera & render ----------
bpy.ops.object.camera_add(location=(-0.5, 1.2, 1.62))
cam = bpy.context.object; scene.camera = cam
cam.rotation_euler = (math.radians(90), 0, math.radians(184))  # level camera: verticals stay vertical (archviz)
cam.data.shift_y = 0.06

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get('SAMPLES', 48))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.image_settings.file_format = 'PNG'

for job in JOBS:
    if job == 'glb':
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'salle-2016-2025.glb'), export_lights=False, export_cameras=False)
        continue
    if job == 'desktop':
        scene.render.resolution_x, scene.render.resolution_y = 1440, 900
        cam.data.lens = 22
    else:
        scene.render.resolution_x, scene.render.resolution_y = 780, 1688
        cam.data.lens = 15
        cam.data.shift_y = 0.0
        cam.data.sensor_fit = 'VERTICAL'
    scene.render.filepath = os.path.join(OUT, f'salle2-{job}.png')
    bpy.ops.render.render(write_still=True)
    print('wrote', scene.render.filepath)
