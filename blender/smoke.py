from common import *; from env import noise, ramp; import glob
def smoke_mat(name='smoke', dens=1.0, col=(.86, .92, 1.0), aniso=.35, emit=(.30, .42, .62), glow=0.0, wisp=0.0, rise=1.6):
    """glow: a little light added in proportion to density, standing in for the multiple scattering that is switched off"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); v = N.new('ShaderNodeVolumePrincipled'); v.name = 'VOL'; v.inputs['Color'].default_value = (*col, 1); v.inputs['Density'].default_value = dens; v.inputs['Density Attribute'].default_value = 'density'; v.inputs['Anisotropy'].default_value = aniso
    if glow: a = N.new('ShaderNodeAttribute'); a.attribute_name = 'density'; k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = glow * dens; L.new(a.outputs['Fac'], k.inputs[0]); L.new(k.outputs[0], v.inputs['Emission Strength']); v.inputs['Emission Color'].default_value = (*emit, 1)
    if wisp:      # billows finer than the grid, carried upwards with the air
        a = N.new('ShaderNodeAttribute'); a.attribute_name = 'density'; g = N.new('ShaderNodeNewGeometry').outputs['Position']; mp = N.new('ShaderNodeMapping'); mp.name = 'RISE'; L.new(g, mp.inputs['Vector']); mp['rise'] = rise
        w = noise(N, L, mp.outputs[0], .30, 2, .5, 0); ad = N.new('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; L.new(w, ad.inputs[0]); ad.inputs[1].default_value = (1.8, 1.8, 1.8); L.new(mp.outputs[0], ad.inputs[2])
        n = noise(N, L, ad.outputs[0], .62, 5, .60, 0); r = ramp(N, L, n, [(.36, 1 - wisp), (.50, .75), (.64, 1.9)]); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(a.outputs['Fac'], k.inputs[0]); L.new(r, k.inputs[1]); d = N.new('ShaderNodeMath'); d.operation = 'MULTIPLY'; L.new(k.outputs[0], d.inputs[0]); d.inputs[1].default_value = dens; v.inputs['Density Attribute'].default_value = ''; L.new(d.outputs[0], v.inputs['Density'])
    L.new(v.outputs[0], out.inputs['Volume']); return m
def add_smoke(folder, mat, name='smoke'):
    """returns a function(frame_index) that shows the right VDB"""
    fs = sorted(glob.glob(folder + '/*.vdb')); vols = {}
    ob = bpy.data.objects.new(name, bpy.data.volumes.new(name)); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(mat)
    def show(i):
        i = max(0, min(len(fs) - 1, i)); off = np.load(fs[i][:-4] + '.off.npy'); ob.data.filepath = fs[i]; ob.location = off[:3]; ob.scale = [off[3]] * 3
    ob.data.render.space = 'OBJECT'; return ob, show

def gas_mat(car=None, dens=.10, blue=(.52, .78, 1.0), white=(.90, .93, 1.0), glow=.030, aniso=.35, lit=1.0, day=False):
    """the one nitrogen recipe of the film: thin blue gas at the nozzle that whitens as it mixes with air and billows on the ground"""
    if day: blue, glow = (.70, .85, 1.0), .055
    m = bpy.data.materials.new('gas'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); v = N.new('ShaderNodeVolumePrincipled'); v.inputs['Density Attribute'].default_value = ''; v.inputs['Anisotropy'].default_value = aniso
    def M(op, a, b=0., c=None):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i, q in enumerate((a, b, c)):
            if q is None: continue
            if isinstance(q, (int, float)): k.inputs[i].default_value = q
            else: L.new(q, k.inputs[i])
        return k.outputs[0]
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'density'; a = a.outputs['Fac']; g = N.new('ShaderNodeNewGeometry').outputs['Position']; mp = N.new('ShaderNodeMapping'); mp.name = 'RISE'; L.new(g, mp.inputs['Vector'])
    w = noise(N, L, mp.outputs[0], .9, 2, .5, 0); ad = N.new('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; L.new(w, ad.inputs[0]); ad.inputs[1].default_value = (.7, .7, .7); L.new(mp.outputs[0], ad.inputs[2]); n = noise(N, L, ad.outputs[0], 2.6, 4, .62, 0); r = ramp(N, L, n, [(.34, .05), (.48, .55), (.66, 2.5)])
    d = M('MULTIPLY', M('MULTIPLY', M('POWER', a, 1.3), r), dens); L.new(d, v.inputs['Density'])
    if car is not None:
        tc = N.new('ShaderNodeTexCoord'); tc.object = car; ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; sc = N.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; L.new(tc.outputs['Object'], sc.inputs[0]); sc.inputs[1].default_value = (.62, 1, 1); L.new(sc.outputs[0], ln.inputs[0]); far = ramp(N, L, M('DIVIDE', ln.outputs['Value'], 10), [(.10, 0), (.42, 1)])
    else: far = 0.0
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(g, sp.inputs[0]); low = ramp(N, L, M('DIVIDE', sp.outputs['Z'], 3), [(.0, .85), (.7, 0)]); k = M('MAXIMUM', far, low)
    def C(c0, c1): q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; i = [e for e in q.inputs if e.enabled]; L.new(k, i[0]); i[1].default_value = (*c0, 1); i[2].default_value = (*c1, 1); return [e for e in q.outputs if e.enabled][0]
    L.new(C(blue, white), v.inputs['Color']); L.new(C((.13, .30, .52) if not day else (.55, .72, 1), (.16, .19, .27) if not day else (.8, .88, 1)), v.inputs['Emission Color']); L.new(M('MULTIPLY', d, glow / .10 * lit), v.inputs['Emission Strength']); L.new(v.outputs[0], out.inputs['Volume']); return m
