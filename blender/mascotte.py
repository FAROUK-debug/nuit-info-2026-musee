# Mnémo, the museum's archivist owl (original character), low-poly.
# Run from the repo root:  blender --background --python blender/mascotte.py -- [pose ...]
# Writes public/assets/mascotte/<pose>.webp (transparent) and mnemo.glb.
import bpy, sys, os, math

ROOT = os.getcwd()
OUT = os.path.join(ROOT, 'public', 'assets', 'mascotte')
os.makedirs(OUT, exist_ok=True)
POSES = ['repos', 'parle', 'montre', 'content', 'reflechit']
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

def rgb(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))

def mat(hexc, rough=0.6, metal=0.0, emit=0.0):
    m = bpy.data.materials.new('m'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb(hexc), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb(hexc), 1)
        b.inputs['Emission Strength'].default_value = emit
    return m

def add(kind, m, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(**kw)
    o = bpy.context.object; o.data.materials.append(m); return o

def build(pose):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    feather, belly, dark = mat('3b4a63'), mat('d9cbb0'), mat('1d232c')
    amber, ring = mat('f2b544', 0.3, emit=4), mat('c9a46a', 0.3, metal=1)
    body = add('ico_sphere', feather, subdivisions=2, radius=0.55, location=(0, 0, 0.75)); body.scale = (1, 0.9, 1.15)
    b2 = add('ico_sphere', belly, subdivisions=2, radius=0.42, location=(0, -0.3, 0.7)); b2.scale = (0.85, 0.55, 1.0)
    head = add('ico_sphere', feather, subdivisions=2, radius=0.45, location=(0, 0, 1.45)); head.scale = (1.15, 0.95, 0.9)
    for s in (-1, 1):  # ear tufts
        t = add('cone', feather, vertices=4, radius1=0.12, depth=0.3, location=(s * 0.33, 0, 1.85)); t.rotation_euler = (0, s * -0.4, 0)
    happy = pose == 'content'
    for s in (-1, 1):  # eyes: brass ring + amber light (closed arcs when happy)
        r = add('torus', ring, major_radius=0.15, minor_radius=0.03, location=(s * 0.2, -0.38, 1.48)); r.rotation_euler = (math.radians(90), 0, 0)
        if happy:
            arc = add('torus', amber, major_radius=0.09, minor_radius=0.025, location=(s * 0.2, -0.4, 1.44)); arc.rotation_euler = (math.radians(90), 0, 0); arc.scale.z = 0.5
        else:
            add('uv_sphere', amber, segments=16, ring_count=8, radius=0.11, location=(s * 0.2, -0.38, 1.48))
            add('uv_sphere', dark, segments=12, ring_count=6, radius=0.045, location=(s * 0.2 + (0.03 if pose == 'reflechit' else 0), -0.48, 1.5 + (0.04 if pose == 'reflechit' else 0)))
    beak = add('cone', mat('e39b3a', 0.4), vertices=4, radius1=0.07, depth=0.16 if pose != 'parle' else 0.12, location=(0, -0.46, 1.33)); beak.rotation_euler = (math.radians(-100), 0, 0)
    if pose == 'parle':
        low = add('cone', mat('e39b3a', 0.4), vertices=4, radius1=0.05, depth=0.1, location=(0, -0.44, 1.24)); low.rotation_euler = (math.radians(-80), 0, 0)
    dial = add('cylinder', ring, vertices=16, radius=0.15, depth=0.04, location=(0, -0.53, 0.8)); dial.rotation_euler = (math.radians(90), 0, 0)
    add('cylinder', amber, vertices=16, radius=0.11, depth=0.05, location=(0, -0.545, 0.8)).rotation_euler = (math.radians(90), 0, 0)
    for s in (-1, 1):  # wings
        up = (s == 1 and pose == 'montre') or (pose == 'content')
        w = add('ico_sphere', feather, subdivisions=1, radius=0.3, location=(s * 0.55, 0.02, 0.95 if up else 0.75))
        w.scale = (0.35, 0.6, 1.0); w.rotation_euler = (0, s * (-1.0 if up else 0.15), 0)
        if pose == 'reflechit' and s == 1: w.location = (0.35, -0.35, 1.1); w.rotation_euler = (0.8, 0, -0.6)
    for s in (-1, 1):  # feet
        add('cone', mat('e39b3a', 0.5), vertices=3, radius1=0.09, depth=0.06, location=(s * 0.18, -0.15, 0.06))
    sc = bpy.context.scene
    bpy.ops.object.light_add(type='AREA', location=(2, -3, 3.5)); L = bpy.context.object; L.data.energy = 300; L.data.size = 3
    L.rotation_euler = (math.radians(45), 0, math.radians(35))
    bpy.ops.object.light_add(type='AREA', location=(-2, 2, 2.5)); R = bpy.context.object; R.data.energy = 200; R.data.color = rgb('6fc3df')
    R.rotation_euler = (math.radians(-55), 0, math.radians(-140))
    bpy.ops.object.empty_add(location=(0, 0, 1.0)); tgt = bpy.context.object
    bpy.ops.object.camera_add(location=(0.9, -4.2, 1.6)); cam = bpy.context.object; cam.data.lens = 55
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    sc.camera = cam
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (*rgb('12161c'), 1)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = d.type != 'CPU'
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 85

for pose in POSES:
    if only and pose not in only: continue
    build(pose)
    bpy.context.scene.render.filepath = os.path.join(OUT, pose + '.webp')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', pose, flush=True)
    if pose == 'repos':
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'mnemo.glb'), export_format='GLB', export_cameras=False, export_lights=False)
