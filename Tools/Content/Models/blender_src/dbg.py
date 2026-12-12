import bpy
dg = bpy.context.evaluated_depsgraph_get()
for n in ["SM_Cyber_Chunk_A","SM_Cyber_Chunk_B","SM_ArmorFrag_Plate_A"]:
    o = bpy.data.objects[n]
    base = sum(len(p.vertices)-2 for p in o.data.polygons)
    o.modifiers["Bevel"].show_viewport = False
    dg.update()
    ev = o.evaluated_get(dg).to_mesh(); nb = len(ev.polygons); o.evaluated_get(dg).to_mesh_clear()
    o.modifiers["Bevel"].show_viewport = True
    per = {}
    for p in o.data.polygons: per[p.material_index] = per.get(p.material_index,0) + len(p.vertices)-2
    print(n, "base", base, "nobevel", nb, per)
