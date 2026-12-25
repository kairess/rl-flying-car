"""npz density bricks -> .vdb, using a Volume Cube node that reads a point attribute. usage: to_vdb.py dir [k n]"""
import bpy, numpy as np, sys, os, glob
D = sys.argv[1]; k, n = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1); fs = sorted(glob.glob(D + '/*.npz'))[k::n]
bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); ob = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(ob)
ng = bpy.data.node_groups.new('g', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = ng.nodes, ng.links
gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); vc = N.new('GeometryNodeVolumeCube'); at = N.new('GeometryNodeInputNamedAttribute'); at.data_type = 'FLOAT'; at.inputs['Name'].default_value = 'd'; si = N.new('GeometryNodeSampleIndex'); si.data_type = 'FLOAT'; si.domain = 'POINT'
L.new(gi.outputs[0], si.inputs['Geometry']); L.new(at.outputs['Attribute'], si.inputs['Value']); pos = N.new('GeometryNodeInputPosition'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(pos.outputs[0], sp.inputs[0])
def M(op, a, b): m = N.new('ShaderNodeMath'); m.operation = op; [L.new(v, m.inputs[i]) if hasattr(v, 'links') else setattr(m.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return m
R = [M('ROUND', sp.outputs[i], 0) for i in range(3)]; a = M('MULTIPLY', R[0].outputs[0], 1.); b = M('ADD', a.outputs[0], R[1].outputs[0]); c = M('MULTIPLY', b.outputs[0], 1.); d = M('ADD', c.outputs[0], R[2].outputs[0]); L.new(d.outputs[0], si.inputs['Index']); L.new(si.outputs[0], vc.inputs['Density']); L.new(vc.outputs[0], go.inputs[0]); vc.inputs['Background'].default_value = 0
m = ob.modifiers.new('g', 'NODES'); m.node_group = ng; last = None
for f in fs:
    z = np.load(f); q = z['d']; h = float(z['h']); o = z['o']; w = np.argwhere(q > 1)
    if len(w) == 0: w = np.array([[0, 0, 0], [3, 3, 3]])
    lo = np.maximum(w.min(0) - 1, 0); hi = np.minimum(w.max(0) + 2, q.shape); lo = np.minimum(lo, np.array(q.shape) - 4); hi = np.maximum(hi, lo + 4); q = q[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]].astype(np.float32) / 31.875; q[q < .02] = 0; nx, ny, nz = q.shape
    if last != q.size: me.clear_geometry(); me.vertices.add(q.size); last = q.size; me.attributes.new('d', 'FLOAT', 'POINT')
    me.attributes['d'].data.foreach_set('value', np.ascontiguousarray(q).ravel()); a.inputs[1].default_value = ny; c.inputs[1].default_value = nz
    for i, r in enumerate((nx, ny, nz)): vc.inputs[f'Resolution {"XYZ"[i]}'].default_value = r
    vc.inputs['Min'].default_value = (0, 0, 0); vc.inputs['Max'].default_value = (nx - 1, ny - 1, nz - 1); me.update(); ob.update_tag(); dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); gs = ev.evaluated_geometry(); v = gs.volume; g = v.grids[0]
    g_out = f[:-4] + '.vdb'; v.grids.save(filepath=g_out); np.save(f[:-4] + '.off.npy', np.array([*(o + (lo + .5) * h), h], np.float32))
print('done', len(fs))
