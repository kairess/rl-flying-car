import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from common import *
views = sys.argv[1].split(','); out = sys.argv[2]; res = (1120, 630)
sc = reset(res, 48); me = load_car(); r, b, W = add_car(me); r.location.z = CG
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; g.data.materials.append(mat('fl', (.11, .11, .115), .55))
world((.012, .013, .016)); area((8, -3, 3.6), (0, 0, .3), 2.0, 420); area((-1, 1.5, 6), (0, 0, 0), 5, 330, sy=2); area((-8, 3, 2.6), (0, 0, .5), 2.5, 200)
C = dict(side=((.35, 60, .8), (.35, 0, .55), 330), q=((7.2, 4.6, 1.35), (.25, 0, .50), 60), front=((9.5, 0, 1.3), (0, 0, .55), 95), rear=((-8.5, 0, 1.75), (0, 0, .62), 90), rq=((-6.6, 4.4, 1.2), (-.2, 0, .52), 52), top=((.3, .01, 14), (.3, 0, 0), 80), under=((4.2, 4.6, -1.2), (.2, 0, .3), 42), noseq=((4.6, 1.7, .75), (2.0, .5, .42), 60), tailq=((-4.2, 1.2, .62), (-1.7, .1, .50), 55), pil=((5.2, 2.6, 1.5), (1.5, .7, .85), 95), whl=((2.9, 3.4, .5), (1.6, .8, .38), 75))
for v in views:
    l, t, f = C[v]; cam(l, t, f)
    if v == 'side': area((.35, 9, 6), (0, 0, .4), 7, 700, name='s')
    if v == 'under': r.location.z = 3; look(sc.camera, (4.2, 4.6, 1.0), (.2, 0, 2.95)); area((0, 0, -.0), (0, 0, 3), 8, 500)
    render(f'{out}/car_{v}.png')
