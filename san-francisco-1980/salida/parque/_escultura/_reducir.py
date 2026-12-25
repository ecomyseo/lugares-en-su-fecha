
import bpy, sys, numpy as np
for fich in sys.argv[sys.argv.index("--") + 1:]:
    d = dict(np.load(fich))
    V, F, obj = d["V"], d["F"], d["obj"]
    out = {}
    for n, quiero in enumerate(obj):
        me = bpy.data.meshes.new("m")
        me.from_pydata(V.tolist(), [], F.tolist())
        o = bpy.data.objects.new("o", me)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        s = o.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = 2
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1.0, float(quiero) / len(F)); m.use_collapse_triangulate = True
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        e.calc_loop_triangles()
        co = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", co)
        tr = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", tr)
        out["V%d" % n], out["F%d" % n] = co.reshape(-1, 3), tr.reshape(-1, 3)
        bpy.data.objects.remove(o)
    np.savez_compressed(fich.replace("_bruto", ""), **out)
