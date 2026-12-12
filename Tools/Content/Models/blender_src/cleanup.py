import bpy
TAG = "aegis_prop"
# quick re-import sanity check of one FBX (size in metres), then remove everything it created
before = {k: set(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images")}
bpy.context.window.scene = bpy.data.scenes["AegisProps"]
bpy.ops.import_scene.fbx(filepath="C:/Users/Karahan/Desktop/aegis/AegisZeroHour/Tools/Content/Models/SM_WristBlade.fbx")
new_obs = [o for o in bpy.data.objects if o not in before["objects"]]
for o in new_obs:
    print("reimport", o.name, tuple(round(d, 3) for d in o.dimensions), tuple(round(s, 3) for s in o.scale), [m.name for m in o.data.materials])
for k in ("objects", "meshes", "materials", "images"):
    coll = getattr(bpy.data, k)
    for d in [d for d in coll if d not in before[k]]:
        coll.remove(d)
# switch back and delete only my data
orig = bpy.data.scenes["Scene"]
bpy.context.window.scene = orig
for o in [o for o in bpy.data.objects if o.get(TAG)]:
    bpy.data.objects.remove(o)
for me in [m for m in bpy.data.meshes if m.get(TAG)]:
    bpy.data.meshes.remove(me)
for c in [c for c in bpy.data.cameras if c.get(TAG)]:
    bpy.data.cameras.remove(c)
for m in [m for m in bpy.data.materials if m.get(TAG)]:
    bpy.data.materials.remove(m)
sc = bpy.data.scenes.get("AegisProps")
if sc:
    bpy.data.scenes.remove(sc)
print("window scene:", bpy.context.window.scene.name)
print("scenes", [s.name for s in bpy.data.scenes], "objects", len(bpy.data.objects), "meshes", len(bpy.data.meshes),
      "materials", [m.name for m in bpy.data.materials], "collections", [c.name for c in bpy.data.collections])
