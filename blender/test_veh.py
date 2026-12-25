import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from common import *
out = sys.argv[1]; sc = reset((1120, 630), 40)
with bpy.data.libraries.load(ROOT + '/assets/vehicles.blend') as (a, b): b.objects = ['V_semi']
o = b.objects[0]; sc.collection.objects.link(o); o.location = (0, 0, 0)
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; g.data.materials.append(mat('fl', (.11, .11, .115), .55))
world((.012, .013, .016)); area((12, -6, 6), (0, 0, 1.6), 3.0, 1500); area((-1, 1.5, 11), (0, 0, 0), 7, 900, sy=3); area((-10, 7, 5), (0, 0, 1.5), 4, 900); area((2, 14, 5), (0, 0, 1.6), 5, 900)
for v, l, t, f in (('side', (.4, 40, 2.2), (-.1, 0, 1.9), 150), ('q', (13, 9, 1.7), (.2, 0, 1.9), 60), ('front', (30, 0, 1.7), (0, 0, 1.95), 180), ('rq', (-13, 8, 3.2), (-.3, 0, 1.7), 55)): cam(l, t, f); render(f'{out}/semi_{v}.png')
