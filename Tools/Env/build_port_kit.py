# GDD §7.1 Chapter 1 "Rusty Rain" port kit · builds the gray box art kit as static meshes with Geometry Script.
# Sizes are on the 50 cm grid and follow the measured player reach (double jump ~277 cm + mantle 260 cm = ~537 cm):
# one container is 250 cm high, so a 2-high stack (500 cm) is climbable and a 3rd tier needs a jump from the 2nd.
# UVs: world-scale box projection, 1 UV = 200 cm, so every M_PortSurface instance tiles the same on every piece.
# Collision: complex as simple, except the closed solid pieces (SOLID below), which get one simple box and use it for
# everything: with complex collision the hollow inside of a container became a navmesh island, and an enemy standing
# against a container wall pathed from inside it and froze (10.12.2026, L_Ch1_RustyRain). Ramp, pipe rack, walkway and
# pier keep complex collision (slide under the pipes, rails, piles).
#
# Run in the editor (re-running rebuilds the meshes in place):
#   exec(open(r"<project>/Tools/Env/build_port_kit.py", encoding="utf-8").read())

import unreal

G = unreal
OUT = "/Game/Aegis/Environment/Port/Meshes"
MAT = "/Game/Aegis/Environment/Port/Materials/"
UV_SCALE = 200.0


def V(x, y, z):
    return G.Vector(float(x), float(y), float(z))


class Piece:
    def __init__(self):
        self.mesh = G.DynamicMesh()

    def box(self, x, y, z, dx, dy, dz, slot=0, yaw=0.0, pitch=0.0, roll=0.0):
        """Box with its base centre at (x, y, z)."""
        o = G.GeometryScriptPrimitiveOptions()
        o.set_editor_property("material_id", slot)
        t = G.Transform(location=V(x, y, z), rotation=G.Rotator(roll, pitch, yaw))
        G.GeometryScript_Primitives.append_box(self.mesh, o, t, dx, dy, dz)
        return self

    def wedge(self, length, width, height, slot=0):
        """Solid ramp wedge, base centre at 0: foot at x = -length/2 (z 0), top edge at x = +length/2 (z height)."""
        o = G.GeometryScriptPrimitiveOptions()
        o.set_editor_property("material_id", slot)
        tri = [G.Vector2D(-length / 2, 0), G.Vector2D(length / 2, 0), G.Vector2D(length / 2, height)]
        t = G.Transform(location=V(0, width / 2, 0), rotation=G.Rotator(-90, 0, 0))   # profile in XZ, extruded along -Y
        G.GeometryScript_Primitives.append_simple_extrude_polygon(self.mesh, o, t, tri, width, 0, True)
        return self

    def cyl(self, x, y, z, r, h, slot=0, axis="z", steps=16):
        """Cylinder; axis z = base at z, axis x / y = centred on (x, y, z) lying along that axis."""
        o = G.GeometryScriptPrimitiveOptions()
        o.set_editor_property("material_id", slot)
        if axis == "z":
            t = G.Transform(location=V(x, y, z))
            G.GeometryScript_Primitives.append_cylinder(self.mesh, o, t, r, h, steps, 0, True, G.GeometryScriptPrimitiveOriginMode.BASE)
        else:
            rot = G.Rotator(0, -90, 0) if axis == "x" else G.Rotator(90, 0, 0)
            t = G.Transform(location=V(x, y, z), rotation=rot)
            G.GeometryScript_Primitives.append_cylinder(self.mesh, o, t, r, h, steps, 0, True, G.GeometryScriptPrimitiveOriginMode.CENTER)
        return self

    def save(self, name, materials):
        G.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(
            self.mesh, 0, G.Transform(scale=V(UV_SCALE, UV_SCALE, UV_SCALE)), G.GeometryScriptMeshSelection())
        path = OUT + "/" + name
        if G.EditorAssetLibrary.does_asset_exist(path):
            sm = G.load_asset(path)
            G.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(self.mesh, sm, G.GeometryScriptCopyMeshToAssetOptions(), G.GeometryScriptMeshWriteLOD())
            print("REBUILT:", path)
        else:
            opts = G.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.set_editor_property("enable_recompute_normals", False)
            opts.set_editor_property("enable_collision", False)
            sm, outcome = G.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(self.mesh, path, opts)
            print("CREATED:", path, outcome)
        mats = [G.StaticMaterial(material_interface=G.load_asset(MAT + m), material_slot_name=m) for m in materials]
        sm.set_editor_property("static_materials", mats)
        body = sm.get_editor_property("body_setup")
        body.set_editor_property("collision_trace_flag", G.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        G.EditorAssetLibrary.save_loaded_asset(sm, False)
        return sm


def container(length):
    """ISO-like container: 250 high, 250 wide; frame posts and rails stand 2 cm proud; door bars on +X."""
    p = Piece()
    L, W, H = float(length), 250.0, 250.0
    p.box(0, 0, 4, L - 8, W - 8, H - 8)                                  # ribbed body
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box(sx * (L / 2 - 8), sy * (W / 2 - 8), 0, 16, 16, H)       # corner posts
    for sy in (-1, 1):
        for z in (0, H - 14):
            p.box(0, sy * (W / 2 - 5), z, L - 30, 10, 14)                 # bottom / top side rails
    for sx in (-1, 1):
        for z in (0, H - 14):
            p.box(sx * (L / 2 - 5), 0, z, 10, W - 30, 14)                 # end rails
    for y in (-80, -35, 35, 80):
        p.cyl(L / 2 - 2.5, y, 14, 2.5, H - 30, 0)                         # door locking bars (flush with the posts)
    return p


def build():
    paint = "MI_Port_Container_Red"
    container(600).save("SM_Port_Container20", [paint])
    container(1200).save("SM_Port_Container40", [paint])

    Piece().box(0, 0, -20, 400, 400, 20).save("SM_Port_Floor_400", ["MI_Port_Asphalt"])
    Piece().box(0, 0, 0, 400, 50, 400).save("SM_Port_Wall_400", ["MI_Port_Concrete"])
    Piece().box(0, 0, -20, 400, 400, 20).save("SM_Port_Platform_400", ["MI_Port_DiamondPlate"])

    w = Piece().box(0, 0, -4, 400, 150, 4, 0)                             # grating 400 x 150 (crane bridges)
    for sy in (-1, 1):
        w.box(0, sy * 72.5, 95, 400, 5, 5, 1)                             # hand rail at 100 cm
        w.box(0, sy * 72.5, 45, 400, 4, 4, 1)                             # knee rail
        for x in (-197.5, -97.5, 2.5, 102.5, 197.5):
            w.box(x, sy * 72.5, 0, 5, 5, 100, 1)                          # posts
    w.save("SM_Port_Walkway_400", ["MI_Port_Walkway", "MI_Port_Rust"])

    pier = Piece().box(0, 0, -20, 400, 400, 20, 0)                        # pier deck (boss arena)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pier.cyl(sx * 175, sy * 175, -320, 15, 300, 1)                # piles into the water
    pier.save("SM_Port_Pier_400", ["MI_Port_Planks", "MI_Port_Rust"])

    Piece().cyl(0, 0, 0, 30, 90, 0, steps=20).box(0, 0, 28, 62, 62, 3, 0).box(0, 0, 58, 62, 62, 3, 0) \
        .save("SM_Port_Barrel", ["MI_Port_Rust"])

    t = Piece()
    t.cyl(0, 0, 230, 120, 800, 0, axis="x", steps=24)                    # tank, top at 350 cm
    t.box(0, 0, 70, 1000, 240, 40, 1)                                     # chassis
    t.box(-430, 0, 110, 140, 240, 60, 1)                                  # hitch end
    for x in (-380, -250, 300, 420):
        for sy in (-1, 1):
            t.cyl(x, sy * 105, 50, 50, 30, 1, axis="y", steps=16)         # wheels
    t.save("SM_Port_FuelTanker", ["MI_Port_Tanker", "MI_Port_Rust"])

    # Large pieces for the chapter levels (same 200 cm UV scale, so textures do not stretch).
    Piece().box(0, 0, -20, 2000, 2000, 20).save("SM_Port_Floor_2000", ["MI_Port_Asphalt"])
    Piece().box(0, 0, 0, 2000, 50, 600).save("SM_Port_Wall_2000", ["MI_Port_Concrete"])
    Piece().box(0, 0, 0, 100, 100, 600).save("SM_Port_Pillar_600", ["MI_Port_Concrete"])
    # Ramp: rises 250 cm over 600 cm (22.6 deg) towards +X; foot at x = -300, top edge at x = +300, z = 250.
    # A closed wedge, not a tilted plate: under the open plate the player and enemies walked in from the side and got
    # wedged where the gap narrows (play-test bot, 11.12.2026). Collision = one convex hull of the wedge, so the
    # inside is solid for the navmesh too (StaticMeshEditorSubsystem convex decomposition gave a hull traces missed).
    ramp = Piece().wedge(600, 400, 250)
    ramp.save("SM_Port_Ramp_600", ["MI_Port_DiamondPlate"])
    convex_collision(ramp, "Ramp_600")
    # Pipe rack: three pipes along X with a 130 cm gap below (slide under, GDD §7.1 bridge descent).
    rack = Piece()
    for zc in (165, 235, 305):
        rack.cyl(0, 0, zc, 35, 400, 0, axis="x", steps=16)
    for x in (-190, 190):
        for sy in (-1, 1):
            rack.box(x, sy * 50, 0, 20, 20, 340, 1)                        # legs beside the pipes
    rack.save("SM_Port_PipeRack_400", ["MI_Port_Rust", "MI_Port_Concrete"])
    solid_collision()


SOLID = ["Container20", "Container40", "Floor_400", "Floor_2000", "Wall_400", "Wall_2000", "Platform_400", "Pillar_600",
         "Barrel", "FuelTanker"]


def convex_collision(piece, name):
    """Simple collision = the convex hull of the piece's mesh, used for queries and navigation too."""
    sm = G.load_asset(OUT + "/SM_Port_" + name)
    o = G.GeometryScriptCollisionFromMeshOptions()
    o.set_editor_property("method", G.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS)
    o.set_editor_property("max_convex_hulls_per_mesh", 1)
    o.set_editor_property("simplify_hulls", False)
    G.GeometryScript_Collision.set_static_mesh_collision_from_mesh(piece.mesh, sm, o)
    sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", G.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    G.EditorAssetLibrary.save_loaded_asset(sm, False)
    print("COLLISION CONVEX HULL:", name)


def solid_collision():
    """One simple box per closed piece, used for queries and navigation too (no hollow inside)."""
    sms = G.get_editor_subsystem(G.StaticMeshEditorSubsystem)
    for n in SOLID:
        sm = G.load_asset(OUT + "/SM_Port_" + n)
        sms.remove_collisions(sm)
        sms.add_simple_collisions(sm, G.ScriptCollisionShapeType.BOX)
        sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", G.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        G.EditorAssetLibrary.save_loaded_asset(sm, False)
        print("COLLISION BOX:", n)


if __name__ != "aegis_kit_lib":
    build()
