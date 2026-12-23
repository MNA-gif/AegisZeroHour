# GDD §21.4 · shared by the five weapon scripts: arguments, the pistol grip, the trigger group, rails, the red dot sight.
# blender -b --factory-startup --python build_<weapon>.py -- <out folder or -> [preview.png] [names of the parts to leave out of the picture]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import *

ARGS = sys.argv[sys.argv.index("--") + 1:]
MATS = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Brass", "Glow", "Lens", "Mark"]


def palette(name):
    """colours of one weapon (palettes.json, also read by setup_weapons.py); call before the first Kit"""
    import json
    for k, (c, m, r) in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "palettes.json")))[name].items():
        o = LOOK[k]; LOOK[k] = (tuple(c), m, r, tuple(c) if k == "Glow" else o[3], o[4])


def pistol_grip(k, top=-0.4, y=-15.2):
    """hand grip: centre of the palm about (0, y, -7), leaning back 17 degrees"""
    g = lambda a, b: (y + a, b)
    prof = rnd([g(2.6, top + 0.6), g(1.5, -4.2), g(0.7, -8.5), g(-0.2, -13.2), g(-1.6, -14.4), g(-5.6, -13.9), g(-6.3, -12.6), g(-5.0, -8.0), g(-3.9, -4.0), g(-4.3, top + 0.6)], {0: .3, 1: 1.2, 2: 1.4, 3: .7, 4: .6, 5: .7, 6: .8, 7: 1.5, 8: 1.4, 9: .3}, 4)
    core = k.slab(prof, 2.9, "Rubber", 0.75, bevel=0.10)
    k.both(rnd([g(1.0, -3.4), g(0.1, -8.6), g(-0.7, -12.2), g(-4.9, -11.8), g(-3.9, -7.6), g(-3.1, -3.4)], 0.8), 1.25, 1.62, "Dark", ch=0.16, bevel=0.03)   # side panels
    for i in range(7):
        z = -4.6 - i * 1.05; yy = -0.55 - (i * 1.05) * 0.21
        k.both([g(yy + 0.7, z), g(yy + 0.6, z - 0.5), g(yy - 2.5, z - 0.5), g(yy - 2.4, z)], 1.5, 1.74, "Rubber", ch=0.08, bevel=0.0)
    k.slab(rnd([g(0.2, -13.6), g(0.0, -14.7), g(-6.0, -14.4), g(-6.1, -13.2)], .3), 3.1, "Dark", 0.2)
    k.bolt((1.62, y - 2.3, -11.0), (1, 0, 0), 0.34); k.bolt((-1.62, y - 2.3, -11.0), (-1, 0, 0), 0.34)
    return core


def trigger_guard(k, y0=-12.6, y1=-3.4, z=-0.4, drop=4.7, w=1.15):
    o = rnd([(y0 - .7, z), (y0 + .1, z - drop + 0.9), (y0 + 1.6, z - drop), (y1 - 1.6, z - drop), (y1, z - drop + 1.6), (y1 + .8, z)], 1.0, 4)
    i = rnd([(y0 + .1, z + .5), (y0 + .75, z - drop + 1.3), (y0 + 1.9, z - drop + .55), (y1 - 1.8, z - drop + .55), (y1 - .6, z - drop + 1.8), (y1 + .1, z + .5)], 0.9, 4)
    return k.cut(k.slab(o, w, "Dark", 0.18), k.slab(i, w + 1, "Dark", keep=False))


def trigger(name="SM_Wpn_Trigger"):
    """own mesh, pivot = its pin"""
    k = Kit(name, MATS, 0.05)
    k.slab(rnd([(-.55, .5), (.55, .5), (.45, -.8), (.75, -2.2), (1.15, -3.1), (.75, -3.35), (.15, -2.6), (-.35, -1.0)], .25), 0.72, "Accent", 0.14)
    return k.done(ao=1.0)


def rail(k, y0, y1, z, w=2.1, mat="Dark"):
    k.prism([(-w / 2 + .25, z), (w / 2 - .25, z), (w / 2, z + .35), (w / 2 - .2, z + .62), (-w / 2 + .2, z + .62), (-w / 2, z + .35)], y0, y1, mat, 0.08, bevel=0.03, plane="xz")
    n = int((y1 - y0) / 1.0)
    for i in range(n):
        y = y0 + (i + .5) * (y1 - y0) / n; k.box((0, y, z + .78), (w, 0.52, .36), mat, 0.06, bevel=0.03)


def red_dot(k, y, z, s=1.0, glow="Accent"):
    """open reflex sight on a rail whose top is z; the eye looks through (0, y, z + 2.75 s). Returns that height."""
    k.slab(rnd([(y - 2.6 * s, z), (y - 2.6 * s, z + .9 * s), (y - 1.9 * s, z + 1.15 * s), (y + 1.9 * s, z + 1.15 * s), (y + 2.3 * s, z + .8 * s), (y + 2.3 * s, z)], .2), 3.0 * s, "Shell", 0.25, bevel=0.06)
    hood = rnd([(-2.05 * s, z + .7 * s), (-2.05 * s, z + 3.7 * s), (-1.35 * s, z + 4.6 * s), (1.35 * s, z + 4.6 * s), (2.05 * s, z + 3.7 * s), (2.05 * s, z + .7 * s)], .25 * s)
    hole = rnd([(-1.62 * s, z + 1.2 * s), (-1.62 * s, z + 3.5 * s), (-1.1 * s, z + 4.15 * s), (1.1 * s, z + 4.15 * s), (1.62 * s, z + 3.5 * s), (1.62 * s, z + 1.2 * s)], .2 * s)
    k.cut(k.prism(hood, y + .1 * s, y + 1.9 * s, "Shell", 0.12, plane="xz", bevel=0.05), k.prism(hole, y - 1 * s, y + 3 * s, "Shell", plane="xz", keep=False))
    k.prism(inset(hole, -.05), y + 1.25 * s, y + 1.32 * s, "Lens", plane="xz", bevel=0)
    k.box((0, y - 1.5 * s, z + 1.3 * s), (1.0 * s, .8 * s, .4 * s), "Dark", .1); k.box((0, y - 1.08 * s, z + 1.36 * s), (.34 * s, .1, .2 * s), glow, 0, bevel=0)
    for sx in (-1, 1): k.cyl((sx * 1.45 * s, y - .9 * s, z + .55 * s), (sx * 1.95 * s, y - .9 * s, z + .55 * s), .42 * s, "Steel", 14); k.bolt((sx * 1.5 * s, y + 1.1 * s, z + .5 * s), (sx, 0, 0), .24)
    return z + 2.75 * s


def world_mesh(name, objs, more):
    """the whole weapon in one mesh for pickups, menus and other hands. more = [(part, (x, y, z), turn about y in degrees, mirrored in x)]"""
    L = []
    for o, at, turn, flip in [(o, o.get("at", (0, 0, 0)), 0, False) for o in objs if not o.name.endswith("_Shell")] + list(more):
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
        c.data.transform(Matrix.Translation(U(at)) @ Matrix.Rotation(math.radians(turn), 4, "Y") @ Matrix.Scale(-1 if flip else 1, 4, Vector((1, 0, 0))))
        if flip: c.data.flip_normals()
        L.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in L: c.select_set(True)
    bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.join(); w = bpy.context.view_layer.objects.active; w.name = w.data.name = name
    return w


def finish(objs, views, more=(), **kw):
    """exports every part and takes the pictures (parts stand where the weapon holds them: o['at'])"""
    for o in objs:                                            # the game moves magazines about the weapon's own origin
        if "at" in o and o.name.endswith(("_Mag", "_Battery")): o.data.transform(Matrix.Translation(U(o["at"]))); del o["at"]
    if ARGS[0] != "-" and not ARGS[0].endswith(".blend"):
        w = world_mesh(objs[0].name.replace("_Body", "_World"), objs, more); export(w, ARGS[0]); bpy.data.objects.remove(w)
    if ARGS[0].endswith(".blend"): bpy.ops.wm.save_as_mainfile(filepath=ARGS[0])
    elif ARGS[0] != "-":
        for o in objs: export(o, ARGS[0])
    if len(ARGS) > 1:
        for o in objs:
            if "at" in o: o.location = U(o["at"])
            o.hide_render = o.name in ARGS[2:]
        shoot(ARGS[1], views, **kw)
