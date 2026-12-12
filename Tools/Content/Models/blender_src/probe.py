import bpy
print(bpy.app.version_string)
print([m.name for m in bpy.data.materials])
print([s.name for s in bpy.data.scenes], bpy.context.window.scene.name if bpy.context.window else None)
print([c.name for c in bpy.data.collections])
print(len(bpy.data.meshes), len(bpy.data.objects))
print(bpy.context.window_manager.windows[0].scene.name)
