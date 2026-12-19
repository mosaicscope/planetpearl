"""
Planet Pearl: liquid-chrome ribbon textures, path traced with Cycles.
  blender -b -P chrome_textures.py -- --variant a --w 1920 --h 1080 --samples 128 --out <dir>
Variants: a = raspberry + silver, b = pink + black chrome, c = pearl white + pink.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(n, d): return argv[argv.index(n) + 1] if n in argv else d
VARIANT = arg('--variant', 'a')
W, H = int(arg('--w', 1920)), int(arg('--h', 1080))
SAMPLES = int(arg('--samples', 128))
SEED = int(arg('--seed', {'a': 3, 'b': 11, 'c': 7}.get(VARIANT, 3)))
OUT = arg('--out', os.path.join(os.path.dirname(__file__), 'chrome_out'))
os.makedirs(OUT, exist_ok=True)

PALETTES = {
    'a': ['#7a0a33', '#d81b60', '#f4f4f8', '#b9bac6', '#e91e63', '#4a0620', '#fbfbfd'],
    'b': ['#f8a7c9', '#c2185b', '#08080a', '#ffffff', '#e0557f', '#17171c', '#ffd0e2'],
    'c': ['#ffffff', '#ffcfe3', '#ff8fc0', '#e7e7f0', '#ffe3f0', '#ff5ca3', '#fbfbff'],
}
pal = PALETTES[VARIANT]
def hex_lin(h):
    h = h.lstrip('#'); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return np.array([f(r), f(g), f(b)])
PAL = np.array([hex_lin(h) for h in pal])

# ------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
cy = sc.cycles
cy.samples = SAMPLES
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 14; cy.glossy_bounces = 12; cy.diffuse_bounces = 2; cy.transmission_bounces = 4
cy.use_adaptive_sampling = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'CUDA')
    cy.device = 'GPU'
    print('CHROME device: GPU (CUDA)')
except Exception as e:
    print('CHROME device: CPU', e)
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
ims = sc.render.image_settings
ims.file_format = 'WEBP'; ims.quality = 90; ims.color_mode = 'RGB'
EXT = 'webp'

# ------------------------------------------------------------ the liquid sheet
rng = np.random.default_rng(SEED)
nx, ny = 560, 320
SX, SY = 8.6, 5.2
xs = np.linspace(-SX / 2, SX / 2, nx); ys = np.linspace(-SY / 2, SY / 2, ny)
X, Y = np.meshgrid(xs, ys)
p = rng.uniform(0, 6.28, 8)
u = X + 0.55 * np.sin(0.9 * Y + p[0]) + 0.2 * np.sin(2.1 * Y + p[1])
v = Y + 0.45 * np.sin(1.1 * X + p[2]) + 0.18 * np.sin(2.3 * X + p[3])
Z = (0.95 * np.sin(1.05 * u + 0.9 * np.sin(0.5 * v + p[4]))
     + 0.62 * np.sin(1.5 * v + 1.2 * np.cos(0.7 * u + p[5]))
     + 0.12 * np.sin(2.2 * (0.7 * u + v) + p[6]))
# colour ribbons that flow with the folds
f = 0.5 + 0.5 * np.sin(1.25 * u + 1.7 * np.sin(0.7 * v + p[1]) + 0.9 * Z)
f = (f + 0.18 * np.cos(2.1 * v + 0.8 * Z + p[2])) % 1.0
t = f * len(PAL); i0 = np.floor(t).astype(int) % len(PAL); k = t - np.floor(t)
k = np.clip((k - 0.35) / 0.3, 0, 1); k = k * k * (3 - 2 * k)       # mostly solid colour, soft seams
col = PAL[i0] * (1 - k[..., None]) + PAL[(i0 + 1) % len(PAL)] * k[..., None]

verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
faces = []
for j in range(ny - 1):
    base = j * nx
    for i in range(nx - 1):
        a = base + i; faces.append((a, a + 1, a + nx + 1, a + nx))
mesh = bpy.data.meshes.new('liquid')
mesh.from_pydata(verts.tolist(), [], faces); mesh.update()
for pl in mesh.polygons: pl.use_smooth = True
ca = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
rgba = np.concatenate([col.reshape(-1, 3), np.ones((nx * ny, 1))], 1).astype(np.float32)
ca.data.foreach_set('color', rgba.ravel())
obj = bpy.data.objects.new('liquid', mesh); sc.collection.objects.link(obj)

mat = bpy.data.materials.new('chrome'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); pb = nt.nodes.new('ShaderNodeBsdfPrincipled'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'
nt.links.new(at.outputs['Color'], pb.inputs['Base Color']); nt.links.new(pb.outputs['BSDF'], out.inputs['Surface'])
def setin(n, v):
    try: pb.inputs[n].default_value = v
    except Exception: pass
setin('Metallic', 1.0); setin('Roughness', 0.045); setin('Coat Weight', 0.25); setin('Coat Roughness', 0.02); setin('Specular IOR Level', 0.7)
obj.data.materials.append(mat)

# ------------------------------------------------------------ studio: softboxes, a magenta bounce, black flags
bg = bpy.data.worlds.new('w'); sc.world = bg; bg.use_nodes = True
wn = bg.node_tree.nodes; wl = bg.node_tree.links
bgn = wn['Background']; bgn.inputs['Strength'].default_value = 1.6
tc = wn.new('ShaderNodeTexCoord'); sp = wn.new('ShaderNodeSeparateXYZ')
mp = wn.new('ShaderNodeMath'); mp.operation = 'MULTIPLY_ADD'
wv = wn.new('ShaderNodeMath'); wv.operation = 'SINE'
cr = wn.new('ShaderNodeValToRGB')
wl.new(tc.outputs['Generated'], sp.inputs['Vector']) if False else None
wl.new(tc.outputs['Window'], sp.inputs['Vector']) if False else None
# direction-based bands: reflection vectors map onto a soft studio dome
wl.new(tc.outputs['Generated'], sp.inputs['Vector'])
mp.inputs[1].default_value = 9.0; mp.inputs[2].default_value = 0.4
wl.new(sp.outputs['Z'], mp.inputs[0]); wl.new(mp.outputs['Value'], wv.inputs[0])
wl.new(wv.outputs['Value'], cr.inputs['Fac']); wl.new(cr.outputs['Color'], bgn.inputs['Color'])
LIGHTS = {'a': ['#ffffff', '#ffd9e6', '#c7c9d6', '#fff5fa'],
          'b': ['#ffe3ef', '#ff9cc4', '#050507', '#f4f4f8'],
          'c': ['#ffffff', '#ffe0ee', '#ffc2dc', '#ffffff']}[VARIANT]
el = cr.color_ramp.elements
el[0].position = 0.15; el[0].color = tuple(list(hex_lin(LIGHTS[0])) + [1])
el[1].position = 0.9; el[1].color = tuple(list(hex_lin(LIGHTS[1])) + [1])
e2 = el.new(0.45); e2.color = tuple(list(hex_lin(LIGHTS[2])) + [1])
e3 = el.new(0.7); e3.color = tuple(list(hex_lin(LIGHTS[3])) + [1])

def area(name, loc, size, energy, color=(1, 1, 1), shape='RECTANGLE', sy=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = color; ld.shape = shape; ld.size = size
    if sy: ld.size_y = sy
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return lo
area('key', (-3.2, -2.4, 4.6), 5.5, 900)
area('fill', (3.6, 2.2, 3.4), 4.0, 520, (1.0, 0.45, 0.75) if VARIANT != 'b' else (1.0, 0.85, 0.92))
area('strip1', (0.4, 3.6, 2.4), 6.0, 700, (1, 1, 1), 'RECTANGLE', 0.5)
area('strip2', (-0.6, -3.8, 2.0), 6.0, 520, (1.0, 0.9, 0.95), 'RECTANGLE', 0.4)
area('top', (0.0, 0.0, 6.5), 3.0, 600)

cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 38
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
cam.location = (0, 0, 6.4); cam.rotation_euler = (0, 0, 0); sc.camera = cam

sc.render.filepath = os.path.join(OUT, 'chrome-%s.%s' % (VARIANT, EXT))
bpy.ops.render.render(write_still=True)
print('CHROME done', sc.render.filepath)
