# GDD §19.7 · meshes whose quads are placed by the vertex shader (one draw call, no simulation):
#   SM_RainVolume (7000 streaks), SM_RainSplash (2600 splashes), SM_Downwash (1100 sprites of a landing helicopter).
# UV0 = corner of the quad, UV1 = random x, y of the quad, UV2 = random z and one more random number.
# blender --background --factory-startup --python build_particle_meshes.py -- <out folder>
import bpy, random, sys

out = sys.argv[sys.argv.index("--") + 1]
random.seed(1907)
for name, n, size in (("SM_RainVolume", 7000, 12.0), ("SM_RainSplash", 2600, 12.0), ("SM_Downwash", 1100, 12.0)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts, faces, uv1, uv2 = [], [], [], []
    for q in range(n):
        r = [random.random() for _ in range(4)]
        c = [(r[0] - 0.5) * size, (r[1] - 0.5) * size, (r[2] - 0.5) * size]
        k = len(verts)
        verts += [(c[0] - .01, c[1], c[2] - .01), (c[0] + .01, c[1], c[2] - .01), (c[0] + .01, c[1], c[2] + .01), (c[0] - .01, c[1], c[2] + .01)]
        faces.append((k, k + 1, k + 2, k + 3))
        uv1 += [(r[0], r[1])] * 4
        uv2 += [(r[2], r[3])] * 4
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    corner = [(0, 0), (1, 0), (1, 1), (0, 1)] * n
    for layer, data in (("Corner", corner), ("RandXY", uv1), ("RandZW", uv2)):
        l = m.uv_layers.new(name=layer)
        for i, uv in enumerate(data):
            l.data[i].uv = uv
    m.materials.append(bpy.data.materials.new("Particles"))
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath="%s/%s.fbx" % (out, name), use_selection=True, axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE")
    print("OK", name, len(faces))
