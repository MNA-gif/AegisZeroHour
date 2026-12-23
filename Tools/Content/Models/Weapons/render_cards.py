# GDD §4.11 / §21.12 · Pictures of the five weapons for the workbench and their silhouettes for the HUD, rendered from the real models
# (Saved/Models/SM_<Weapon>_World.fbx, written by build_<weapon>.py). Then run Tools/Content/setup_workbench_ui.py in the editor.
# blender -b --factory-startup --python render_cards.py -- <project root> [weapon ...]
import bpy, sys, os, json, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import LOOK
A = sys.argv[sys.argv.index("--") + 1:]; ROOT = A[0]; NAMES = A[1:] or ["Wraith", "Breacher", "Kodiak", "Vektor", "ARC9"]
OUT = os.path.join(ROOT, "Tools/Content/UI/Workbench"); PAL = json.load(open(os.path.join(ROOT, "Tools/Content/Models/Weapons/palettes.json")))
W, H = 1024, 512


def material(m, col, metal, rough, glow):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = (*[min(1, c * 1.15 + .006) for c in col], 1); b.inputs["Metallic"].default_value = metal * .8; b.inputs["Roughness"].default_value = max(.28, rough)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .02; ao.inputs["Color"].default_value = b.inputs["Base Color"].default_value
    if glow: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = 6
    else: nt.links.new(ao.outputs["Color"], b.inputs["Base Color"])


for name in NAMES:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "Saved/Models/SM_%s_World.fbx" % name))
    obs = [o for o in sc.objects if o.type == "MESH"]
    for m in {s.material for o in obs for s in o.material_slots if s.material}:
        k = m.name.split(".")[0].split("_")[-1]; c = PAL[name].get(k) or LOOK.get(k)
        if c: material(m, c[0], c[1], c[2], k == "Glow")
        elif k == "Lens": material(m, (.05, .02, .02), .2, .1, False)
        elif k == "Mark": material(m, (.5, .5, .5), 0, .5, False)
        else: print("NO LOOK", m.name)
    P = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); mid, size = (lo + hi) / 2, hi - lo
    print(name, "size", [round(x, 3) for x in size]); L = max(size)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(size.y * 1.05, size.z * 2 * 1.06); cam.data.clip_end = 1000
    side = 1
    cam.location = mid + Vector((-L * 3 * side, 0, 0)); cam.rotation_euler = (math.radians(90), 0, math.radians(-90 * side))   # barrel (-Y in Blender) to the right
    for loc, e, s, col in (((-2, -1.2, 2.6), 900, 1.2, (1, .96, .9)), ((-1.4, 2.2, .3), 300, 1.5, (.55, .75, 1)), ((1.2, -.5, 2.2), 700, .8, (.6, .85, 1)), ((-2, 0, -2), 90, 2, (1, .8, .6))):
        li = bpy.data.lights.new("l", "AREA"); li.energy = e * L * L * .1; li.size = s * L; li.color = col; o = bpy.data.objects.new("l", li); sc.collection.objects.link(o)
        o.location = mid + Vector(loc) * L; o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.35, .42, .5, 1); bg.inputs[1].default_value = .5
    sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = W, H, 100, True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"; r.filepath = os.path.join(OUT, "T_WB_%s.png" % name); bpy.ops.render.render(write_still=True)
    # silhouette: white, with the inner edges cut out a little darker by the shading
    img = bpy.data.images.load(r.filepath); px = list(img.pixels)
    for i in range(0, len(px), 4):
        lum = .3 * px[i] + .59 * px[i + 1] + .11 * px[i + 2]; v = .45 + .55 * min(1, lum * 3.2); px[i] = px[i + 1] = px[i + 2] = v
    sh = bpy.data.images.new("shape", W, H, alpha=True); sh.pixels = px; sh.filepath_raw = os.path.join(OUT, "T_WB_%s_Shape.png" % name); sh.file_format = "PNG"; sh.save()
