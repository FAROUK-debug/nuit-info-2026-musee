# A realistic museum gallery with its light baked into the textures (the "Matterport" look on any computer).
# Run from the repo root (GPU, a few minutes):
#   blender --background --python blender/build_gallery.py -- [quick]
# Writes public/assets/3d/galerie.glb. Pictures, labels and the room colour are added by src/scene.js.
# Gallery: 22 m long (Blender X), 8 m wide (Y), 4.5 m high (Z). Five picture bays per long wall, at
# x = -7.2, -3.6, 0, 3.6, 7.2 on y = ±4 (three.js: z = ∓4), centre 1.65 m high. Keep in sync with scene.js.
import bpy, os, sys, math

ROOT = os.getcwd()
OUT = os.path.join(ROOT, 'public', 'assets', '3d')
os.makedirs(OUT, exist_ok=True)
QUICK = 'quick' in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else False
L, W, H = 22.0, 8.0, 4.5
BAYS = [-7.2, -3.6, 0.0, 3.6, 7.2]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def node_mat(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    build(nt, bsdf)
    return m

def plain(name, rgb, rough=0.6):
    def b(nt, bsdf):
        bsdf.inputs['Base Color'].default_value = (*rgb, 1)
        bsdf.inputs['Roughness'].default_value = rough
    return node_mat(name, b)

def parquet_build(nt, bsdf):
    n = nt.nodes; l = nt.links
    coord = n.new('ShaderNodeTexCoord'); mapping = n.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    l.new(coord.outputs['Object'], mapping.inputs['Vector'])
    brick = n.new('ShaderNodeTexBrick')  # planks: 1.2 m x 0.15 m, staggered
    brick.offset, brick.squash = 0.5, 1.0
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Brick Width'].default_value = 1.2
    brick.inputs['Row Height'].default_value = 0.15
    brick.inputs['Mortar Size'].default_value = 0.003
    brick.inputs['Color1'].default_value = (0.42, 0.25, 0.13, 1)
    brick.inputs['Color2'].default_value = (0.55, 0.35, 0.19, 1)
    brick.inputs['Mortar'].default_value = (0.12, 0.07, 0.04, 1)
    l.new(mapping.outputs['Vector'], brick.inputs['Vector'])
    wave = n.new('ShaderNodeTexWave')  # grain along the planks
    wave.inputs['Scale'].default_value = 6.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 3.0
    sep = n.new('ShaderNodeMapping'); sep.inputs['Scale'].default_value = (0.15, 3.0, 1.0)
    l.new(mapping.outputs['Vector'], sep.inputs['Vector']); l.new(sep.outputs['Vector'], wave.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.35
    l.new(brick.outputs['Color'], mix.inputs['A'])
    l.new(wave.outputs['Color'], mix.inputs['B'])
    l.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.45

def plaster_build(nt, bsdf):
    n = nt.nodes; l = nt.links
    noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 40.0
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.05
    l.new(noise.outputs['Fac'], bump.inputs['Height']); l.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Base Color'].default_value = (0.86, 0.84, 0.80, 1)
    bsdf.inputs['Roughness'].default_value = 0.9

PARQUET = node_mat('parquet', parquet_build)
PLASTER = node_mat('plaster', plaster_build)
CEIL = plain('ceiling', (0.9, 0.92, 0.96), 0.9)
SKIRT = plain('skirting', (0.08, 0.08, 0.09), 0.5)
WOOD = plain('bench-leather', (0.06, 0.045, 0.04), 0.45)
STEEL = plain('bench-steel', (0.05, 0.05, 0.055), 0.4)

def box(name, size, loc, m):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(m)
    bpy.ops.object.transform_apply(scale=True)
    return o

def plane(name, size, loc, rot, m):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, 1)
    o.data.materials.append(m)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    return o

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    return o

# ---- architecture (thin boxes so walls have a real thickness at the doorway) ----
floor = plane('Floor', (L, W), (0, 0, 0), (0, 0, 0), PARQUET)
# ceiling with two recessed light slots (1 m wide, 0.3 m deep) where the daylight strips are
cw = (W - 2 * 1.0) / 3  # three solid bands between and beside the slots
ceiling = join([
    box('cb1', (L, cw, 0.05), (0, -W / 2 + cw / 2, H + 0.025), CEIL),
    box('cb2', (L, cw, 0.05), (0, 0, H + 0.025), CEIL),
    box('cb3', (L, cw, 0.05), (0, W / 2 - cw / 2, H + 0.025), CEIL),
    # slot sides at |y| = 1 and 2, lids at the top (slot centres: y = ±1.5)
    box('sl1', (L, 0.02, 0.3), (0, -1.01, H + 0.15), CEIL),
    box('sl2', (L, 0.02, 0.3), (0, -1.99, H + 0.15), CEIL),
    box('sl3', (L, 0.02, 0.3), (0, 1.01, H + 0.15), CEIL),
    box('sl4', (L, 0.02, 0.3), (0, 1.99, H + 0.15), CEIL),
    box('lid1', (L, 1.0, 0.02), (0, -1.5, H + 0.31), CEIL),
    box('lid2', (L, 1.0, 0.02), (0, 1.5, H + 0.31), CEIL),
], 'Ceiling')
t = 0.2
walls = [
    box('w1', (L, t, H), (0, W / 2 + t / 2, H / 2), PLASTER),
    box('w2', (L, t, H), (0, -W / 2 - t / 2, H / 2), PLASTER),
    box('w3', (t, W, H), (-L / 2 - t / 2, 0, H / 2), PLASTER),
    # far wall with a 2.4 x 3.2 m doorway
    box('w4a', (t, (W - 2.4) / 2, H), (L / 2 + t / 2, -(W / 2 + 1.2) / 2 - 0.0, H / 2), PLASTER),
    box('w4b', (t, (W - 2.4) / 2, H), (L / 2 + t / 2, (W / 2 + 1.2) / 2, H / 2), PLASTER),
    box('w4c', (t, 2.4, H - 3.2), (L / 2 + t / 2, 0, 3.2 + (H - 3.2) / 2), PLASTER),
]
# baseboards
walls += [
    box('s1', (L, 0.02, 0.12), (0, W / 2 - 0.01, 0.06), SKIRT),
    box('s2', (L, 0.02, 0.12), (0, -W / 2 + 0.01, 0.06), SKIRT),
    box('s3', (0.02, W, 0.12), (-L / 2 + 0.01, 0, 0.06), SKIRT),
]
walls = join(walls, 'Walls')

# cornice along the top of the walls, architrave around the far doorway
TRIM = plain('trim', (0.93, 0.92, 0.89), 0.5)
trims = [
    box('c1', (L, 0.12, 0.18), (0, W / 2 - 0.06, H - 0.09), TRIM),
    box('c2', (L, 0.12, 0.18), (0, -W / 2 + 0.06, H - 0.09), TRIM),
    box('c3', (0.12, W, 0.18), (-L / 2 + 0.06, 0, H - 0.09), TRIM),
    box('c4', (0.12, W, 0.18), (L / 2 - 0.06, 0, H - 0.09), TRIM),
    box('a1', (0.08, 0.16, 3.36), (L / 2 - 0.04, -1.28, 1.68), TRIM),
    box('a2', (0.08, 0.16, 3.36), (L / 2 - 0.04, 1.28, 1.68), TRIM),
    box('a3', (0.08, 2.72, 0.16), (L / 2 - 0.04, 0, 3.28), TRIM),
]
walls = join([walls] + trims, 'Walls')

# benches in the middle, between the bays
props = []
for x in (-5.4, 1.8):
    props.append(box('seat', (1.9, 0.5, 0.1), (x, 0, 0.44), WOOD))  # leather cushion
    for dx in (-0.8, 0.8):  # slim steel frames
        props.append(box('leg', (0.04, 0.44, 0.04), (x + dx, 0, 0.37), STEEL))
        for dy in (-0.2, 0.2):
            props.append(box('post', (0.04, 0.04, 0.37), (x + dx, dy, 0.185), STEEL))
props = join(props, 'Props')

# lit corridor beyond the doorway (its light spills into the gallery)
CX, CL, CW, CH = L / 2 + 0.2 + 1.5, 3.0, 3.0, 3.4  # corridor: centre x, length, width, height
corridor_floor = join([
    plane('CorridorFloor', (CL, CW), (CX, 0, 0), (0, 0, 0), PARQUET),
    box('cw1', (CL, 0.1, CH), (CX, CW / 2 + 0.05, CH / 2), PLASTER),
    box('cw2', (CL, 0.1, CH), (CX, -CW / 2 - 0.05, CH / 2), PLASTER),
    box('cw3', (0.1, CW, CH), (CX + CL / 2 + 0.05, 0, CH / 2), PLASTER),
    box('cc', (CL, CW, 0.1), (CX, 0, CH + 0.05), CEIL),
], 'Corridor')

# ---- lights ----
def area(loc, size, energy, color=(1, 0.97, 0.92), rot=(0, 0, 0)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    li = bpy.context.object.data
    li.shape, li.size, li.size_y = 'RECTANGLE', size[0], size[1]
    li.energy, li.color = energy, color

# two daylight strips in the ceiling (the emissive strips themselves are drawn by scene.js)
for y in (-1.5, 1.5):  # inside the ceiling slots (the glowing diffuser itself is drawn by scene.js)
    area((0, y, H + 0.28), (L - 1, 0.96), 380)
# soft fill so the far corners are not black
area((0, 0, H - 0.5), (L, W), 60, (0.95, 0.97, 1))
# doorway glow
area((CX, 0, CH - 0.05), (2.4, 2.4), 70, (1, 0.94, 0.85))

# one spotlight per picture bay, aimed at the picture centre (1.65 m)
for side in (-1, 1):
    for x in BAYS:
        bpy.ops.object.light_add(type='SPOT', location=(x, side * (W / 2 - 1.3), H - 0.1))
        s = bpy.context.object
        s.data.energy, s.data.spot_size, s.data.spot_blend = 200, math.radians(38), 0.55
        s.data.color = (1, 0.93, 0.82)
        s.data.shadow_soft_size = 0.05
        target = (x, side * W / 2, 1.65)
        d = (target[0] - x, target[1] - side * (W / 2 - 1.3), target[2] - (H - 0.1))
        s.rotation_mode = 'QUATERNION'
        from mathutils import Vector
        s.rotation_quaternion = Vector(d).to_track_quat('-Z', 'Y')

sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.025, 1)

# ---- bake ----
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use = d.type != 'CPU'
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 6, 4

def bake(o, res, samples):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new(o.name + '_bake', res, res)
    for m in o.data.materials:
        node = m.node_tree.nodes.new('ShaderNodeTexImage'); node.image = img
        m.node_tree.nodes.active = node
    sc.cycles.samples = samples
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'}, margin=8, use_clear=True)
    # Replace the procedural materials by the baked picture: three.js shows it as is (no lights to compute)
    baked = bpy.data.materials.new(o.name + '_baked'); baked.use_nodes = True
    nt = baked.node_tree; bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    o.data.materials.clear(); o.data.materials.append(baked)
    print('BAKED', o.name, flush=True)

q = 0.25 if QUICK else 1
bake(floor, int(4096 * (0.5 if QUICK else 1)), int(1024 * q))
bake(walls, int(4096 * (0.5 if QUICK else 1)), int(1536 * q))
bake(ceiling, 2048, int(512 * q))
bake(props, 1024, int(512 * q))
bake(corridor_floor, 1024, int(512 * q))

# ---- export only the meshes (lights are baked in) ----
bpy.ops.object.select_all(action='DESELECT')
for o in (floor, walls, ceiling, props, corridor_floor): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'galerie.glb'), export_format='GLB', use_selection=True,
                          export_image_format='WEBP', export_image_quality=85, export_apply=True)
print('EXPORTED', flush=True)
