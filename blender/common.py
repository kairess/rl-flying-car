import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector, Quaternion
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); CG = .42
WHEELS = [(1.695, .820, 1), (1.695, -.820, -1), (-1.13, .835, 1), (-1.13, -.835, -1)]; WHEEL_Z = -.075

def reset(res=(1920, 1080), spp=64, fps=30):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == ('CPU' if os.environ.get('ON_CPU') else 'METAL')
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU' if os.environ.get('ON_CPU') else 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = not os.environ.get('ON_CPU'); c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.volume_bounces = 0; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_light_tree = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.fps = fps; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15; return sc

def load_car():
    with bpy.data.libraries.load(ROOT + '/assets/car.blend') as (a, b): b.meshes = ['CAR_body', 'CAR_wheel']
    for m in bpy.data.materials:      # the floor is one big flat plate: glossy, it flashes white for a single frame whenever a tumbling car mirrors a lamp
        if m.name.startswith('underbody') and not os.environ.get('OLD_UNDER'):
            B = m.node_tree.nodes['Principled BSDF']; B.inputs['Metallic'].default_value = .30
            for l in list(B.inputs['Roughness'].links): m.node_tree.links.remove(l)
            B.inputs['Roughness'].default_value = .66
        if os.environ.get('SOFT') and m.name.split('.')[0] in ('steel', 'trim_satin', 'trim_black', 'dark_metal'):      # for re-rendering single frames in which nozzle rings and diffuser mirror a lamp
            B = m.node_tree.nodes['Principled BSDF']; B.inputs['Coat Weight'].default_value = 0; B.inputs['Roughness'].default_value = .62
    return b.meshes

def add_car(meshes, name='car', col=None):
    col = col or bpy.context.scene.collection; root = bpy.data.objects.new(name, None); root.empty_display_size = .1; col.objects.link(root); root.rotation_mode = 'QUATERNION'
    b = bpy.data.objects.new(name + '_body', meshes[0]); b.parent = root; col.objects.link(b); W = []
    for i, (x, y, s) in enumerate(WHEELS):
        w = bpy.data.objects.new(f'{name}_w{i}', meshes[1]); w.parent = root; w.location = (x, y, WHEEL_Z); w.rotation_mode = 'XYZ'; w.rotation_euler = (0, 0, 0 if s > 0 else math.pi); col.objects.link(w); W.append(w)
    return root, b, W

def cam(loc, tgt, lens=50, fstop=None, name='cam'):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.lens = lens; c.clip_end = 2000; o.rotation_mode = 'QUATERNION'; look(o, loc, tgt); bpy.context.scene.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    return o

def look(o, loc, tgt, roll=0):
    o.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)

def area(loc, tgt, size, energy, col=(1, 1, 1), sy=None, spread=180, name='area', vis=False):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.color = col; l.size = size; l.spread = math.radians(spread)
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_transmission = vis; return o

def spot(loc, tgt, energy, angle=40, blend=.4, col=(1, 1, 1), r=.2, name='spot'):
    l = bpy.data.lights.new(name, 'SPOT'); l.energy = energy; l.color = col; l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = r; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def world(col, s=1): 
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s; return w

def mat(name, col=(.5, .5, .5), rough=.5, metal=0, coat=0, emit=None, es=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; B = m.node_tree.nodes['Principled BSDF']; B.inputs['Base Color'].default_value = (*col, 1); B.inputs['Roughness'].default_value = rough; B.inputs['Metallic'].default_value = metal; B.inputs['Coat Weight'].default_value = coat
    if emit: B.inputs['Emission Color'].default_value = (*emit, 1); B.inputs['Emission Strength'].default_value = es
    return m

def render(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
