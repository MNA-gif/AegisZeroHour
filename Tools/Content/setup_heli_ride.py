# GDD §7.1 (Nebil 22.12.2026) Helicopter ride at the end of Chapter 1 (AAegisHelipadScene): people, seats, camera shots, sound.
# 1. Seated animations, made here key by key (none is in the project): A_Emre_Seat / A_Emre_SeatTalk (salute, open hand, shrug),
#    A_Kaelen_Seat / A_Kaelen_SeatRadio (hand to the helmet), A_Kaelen_SeatPilot. The mesh origin is the cushion under the hips.
# 2. DA_HelipadScene_Ch1 (MH-6) and DA_RotorWash (Kestrel): seats and shots. DA_HelipadScene_Ch1: meshes, flight, sound.
# Run in the editor (PIE stopped), after place_ch1_story.py. builtins.HELI_STEPS = ("anim", "data") picks steps.
# Re-runnable: an animation of the same length is changed in place, another one moves to /Game/Aegis/_to_delete.
import builtins, math
import unreal

EAL, ASS = unreal.EditorAssetLibrary, unreal.AnimSequenceService
C = "/Game/Aegis/Characters/"
EMRE, KAELEN = C + "Companions/Emre/SK_Emre", C + "Player/Valkyrie/SK_Kaelen_Valkyrie"
FOLDER = "/Game/Aegis/Characters/Story/HeliRide"
FPS, STEP = 30.0, 3            # a key every 3rd frame
UP, FWD, RIGHT = (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    n = length(a)
    return mul(a, 1.0 / n) if n > 1e-8 else (0.0, 0.0, 0.0)
def lerp(a, b, t): return add(mul(a, 1 - t), mul(b, t))
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qconj(q): return (-q[0], -q[1], -q[2], q[3])
def qrot(q, v): return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))[:3]
def qaxis(axis, deg):
    a = norm(axis); s = math.sin(math.radians(deg) / 2)
    return (a[0] * s, a[1] * s, a[2] * s, math.cos(math.radians(deg) / 2))
def qbetween(a, b):
    a = norm(a); b = norm(b); c = cross(a, b); w = 1.0 + dot(a, b)
    n = math.sqrt(dot(c, c) + w * w) or 1.0
    return (c[0] / n, c[1] / n, c[2] / n, w / n)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def bump(t, a, b, c, d): return smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)))   # up a..b, down c..d


def retire(path):
    if not EAL.does_asset_exist(path): return
    i = 1
    while EAL.does_asset_exist("/Game/Aegis/_to_delete/%s_old%d" % (path.split("/")[-1], i)): i += 1
    EAL.rename_asset(path, "/Game/Aegis/_to_delete/%s_old%d" % (path.split("/")[-1], i))
    print("MOVED:", path, "-> _to_delete")


class Body:
    """The skeleton in its reference pose (T pose, faces +X)."""
    def __init__(self, mesh):
        self.mesh = unreal.load_asset(mesh)
        mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(self.mesh)
        self.names = [str(n) for n in mod.get_all_bone_names()]
        self.parent, self.ref = {}, {}
        for n in self.names:
            p = str(mod.get_parent_name(n)); self.parent[n] = p if p in self.names else None
            t = mod.get_bone_transform(n, False)
            self.ref[n] = [t.translation.to_tuple(), (t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w)]
        self.C0 = self.fk(self.ref)

    def fk(self, l):
        c = {}
        for n in self.names:
            pos, rot = l[n]
            if self.parent[n] is None: c[n] = (pos, rot)
            else:
                pp, pr = c[self.parent[n]]; c[n] = (add(pp, qrot(pr, pos)), qmul(pr, rot))
        return c


def seated(b, breath=0.0, lean=-5.0, chest_yaw=0.0, head=(0.0, 0.0, 0.0), hands=None, knees=(5.0, 5.0), shake=0.0):
    """head = yaw (+ right), pitch (+ up), roll. hands = {"l"/"r": (wrist, weight, "head"/"chest"[, finger tips])}; None = on the knee."""
    l = {n: [b.ref[n][0], b.ref[n][1]] for n in b.names}

    def spin(bone, axis, deg):
        c = b.fk(l); l[bone][1] = qmul(qconj(c[b.parent[bone]][1]), qmul(qaxis(axis, deg), c[bone][1]))

    def aim(bone, child, to):
        c = b.fk(l); q = qbetween(sub(c[child][0], c[bone][0]), sub(to, c[bone][0]))
        l[bone][1] = qmul(qconj(c[b.parent[bone]][1]), qmul(q, c[bone][1]))

    # hips on the cushion
    c = b.fk(l)
    r = c[b.parent["pelvis"]]
    l["pelvis"][0] = qrot(qconj(r[1]), sub((0.0, 0.0, 5.2 + shake), r[0]))
    for bone in ("spine_01", "spine_03", "spine_05"): spin(bone, RIGHT, lean / 3.0)          # + leans forward
    spin("spine_02", UP, chest_yaw * 0.5); spin("spine_04", UP, chest_yaw * 0.5)
    spin("spine_04", RIGHT, -1.2 * breath)
    for s, side in (("l", -1.0), ("r", 1.0)):
        c = b.fk(l)
        hip = c["thigh_" + s][0]
        aim("thigh_" + s, "calf_" + s, add(hip, (22.0, side * knees[0 if s == "l" else 1], 2.2)))
        c = b.fk(l); knee = c["calf_" + s][0]
        aim("calf_" + s, "foot_" + s, add(knee, (-1.5, side * 0.8, -20.0)))
        c = b.fk(l)
        l["foot_" + s][1] = qmul(qconj(c["calf_" + s][1]), b.C0["foot_" + s][1])            # soles flat
    for s, side in (("l", -1.0), ("r", 1.0)):
        spin("clavicle_" + s, FWD, side * 6.0)                                                # shoulders down
        c = b.fk(l)
        knee = c["calf_" + s][0]
        rest = add(knee, (-6.0, side * 0.5, 5.2 + 0.25 * breath))
        g = (hands or {}).get(s)
        turn = qaxis(UP, head[0] + chest_yaw)                                                  # points at the head turn with it
        goal = rest if g is None else lerp(rest, add(c["head"][0], qrot(turn, g[0])) if g[2] == "head" else add(c["spine_05"][0], g[0]), g[1])
        S, E, H = c["upperarm_" + s][0], c["lowerarm_" + s][0], c["hand_" + s][0]
        A, B = length(sub(E, S)), length(sub(H, E))
        d = sub(goal, S); D = min(length(d), A + B - 0.1); dn = norm(d)
        x = (A * A - B * B + D * D) / (2 * D); h = math.sqrt(max(A * A - x * x, 0.0))
        pole = (-0.25, side * 0.75, -0.75)
        perp = norm(sub(pole, mul(dn, dot(pole, dn))))
        elbow = add(add(S, mul(dn, x)), mul(perp, h))
        aim("upperarm_" + s, "lowerarm_" + s, elbow)
        aim("lowerarm_" + s, "hand_" + s, add(S, mul(dn, D)))
        if g is not None and len(g) > 3:
            c2 = b.fk(l)
            aim("hand_" + s, "middle_01_" + s, lerp(c2["middle_01_" + s][0], add(c["head"][0], qrot(turn, g[3])), g[1]))
        for f in ("index", "middle", "ring", "pinky"):                                        # relaxed fingers
            for k in ("_01_", "_02_"):
                n = f + k + s
                if n in b.names:
                    c = b.fk(l); across = norm(sub(c["pinky_01_" + s][0], c["index_01_" + s][0]))
                    l[n][1] = qmul(qconj(c[b.parent[n]][1]), qmul(qaxis(across, side * 16.0 * (1.0 if g is None else 1 - 0.7 * g[1])), c[n][1]))
    yaw, pitch, roll = head
    for bone, k in (("neck_01", 0.35), ("head", 0.65)):
        spin(bone, UP, yaw * k)
        look = qrot(qaxis(UP, yaw + chest_yaw), RIGHT)
        spin(bone, look, -(pitch + (lean if bone == "neck_01" else 0.0) * 1.0) * k)
        spin(bone, qrot(qaxis(UP, yaw + chest_yaw), FWD), roll * k)
    return l


def write(b, name, seconds, pose):
    path = FOLDER + "/" + name
    frames = list(range(0, int(seconds * FPS) + 1, STEP))
    poses = [pose(f / FPS) for f in frames]
    old = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if old and unreal.AnimationLibrary.get_num_frames(old) == frames[-1]:
        # Same length: new keys in the same asset, so the scenes keep their reference.
        c, n = old.controller, frames[-1] + 1
        have = {str(x) for x in ASS.get_animated_bones(path)}
        c.open_bracket("Pose", False)
        for bone in b.names:
            P, Q = [], []
            for f in range(n):
                i = min(f // STEP, len(poses) - 1); j = min(i + 1, len(poses) - 1); t = (f % STEP) / STEP
                (p0, q0), (p1, q1) = poses[i][bone], poses[j][bone]
                if sum(x * y for x, y in zip(q0, q1)) < 0: q1 = tuple(-x for x in q1)
                q = [x * (1 - t) + y * t for x, y in zip(q0, q1)]; m = math.sqrt(sum(x * x for x in q)); q = [x / m for x in q]
                if Q and Q[-1].x * q[0] + Q[-1].y * q[1] + Q[-1].z * q[2] + Q[-1].w * q[3] < 0: q = [-x for x in q]
                P.append(unreal.Vector(*lerp(p0, p1, t))); Q.append(unreal.Quat(*q))
            if bone not in have: c.add_bone_track(bone, False)
            c.set_bone_track_keys(bone, P, Q, [unreal.Vector(1, 1, 1)] * n, False)
        c.close_bracket(False)
        EAL.save_loaded_asset(old, False)
        print("MODIFIED:", path)
        return
    retire(path)
    tracks = []
    for n in b.names:
        tr = unreal.BoneTrackData(); tr.set_editor_property("bone_name", n)
        keys, last = [], None
        moving = any(poses[i][n] != poses[0][n] for i in range(len(frames)))
        for i, f in enumerate(frames):
            if not moving and i not in (0, len(frames) - 1): continue
            pos, q = poses[i][n]
            if last and sum(x * y for x, y in zip(q, last)) < 0: q = tuple(-v for v in q)
            last = q
            k = unreal.AnimKeyframe()
            for prop, v in (("frame", f), ("time", f / FPS), ("position", unreal.Vector(*pos)), ("rotation", unreal.Quat(*q)), ("scale", unreal.Vector(1, 1, 1))):
                k.set_editor_property(prop, v)
            keys.append(k)
        tr.set_editor_property("keyframes", keys); tracks.append(tr)
    print("CREATED:", ASS.create_anim_sequence(b.mesh.skeleton.get_path_name().split(".")[0], name, FOLDER, seconds, FPS, tracks))
    EAL.save_asset(path)


def make_anims():
    e, k = Body(EMRE), Body(KAELEN)
    s = math.sin
    T = 2 * math.pi

    # Emre: young, cannot sit still. Looks out, at Kaelen (on his right), out again. Loops at 8 s.
    def emre_idle(t):
        p = T * t / 8.0
        look = smooth(0.5 + 0.9 * s(p - 0.6))
        return seated(e, s(2 * p), lean=2 + 1.0 * s(p), chest_yaw=4 + 6 * look, head=(8 + 24 * look + 2 * s(3 * p), 1 + 1.5 * s(2 * p + 1), 2 * s(p)), shake=0.10 * s(12 * p))

    # The report: salute, "kom- şey": the hand drops and opens, a shrug, back to the idle pose.
    def emre_talk(t):
        p = T * t / 8.0
        sal = bump(t, 0.15, 0.55, 2.0, 2.45); hand = bump(t, 2.7, 3.2, 4.3, 4.9); shrug = bump(t, 5.0, 5.6, 6.9, 7.8)
        nod = 3.0 * s(t * 5.1) * bump(t, 0.2, 0.8, 7.0, 8.0)
        r = None
        if sal > 0: r = ((8.5, 13.0, 0.5), sal, "head", (6.8, 6.8, 4.2))
        elif hand > 0: r = ((15.0 + 1.2 * s(t * 6), 9.0, -9.0), hand, "chest")
        elif shrug > 0: r = ((12.0, 14.0, -7.0 + 1.0 * s(t * 5)), shrug, "chest")
        lh = ((12.0, -14.0, -7.0 + 1.0 * s(t * 5)), shrug, "chest") if shrug > 0 else None
        on = bump(t, 0.0, 0.5, 7.9, 8.8)
        idle = emre_idle(t % 8.0) if on <= 0 else None
        if idle: return idle
        return seated(e, s(2 * p), lean=2 + 3 * on, chest_yaw=6 + 8 * on, head=(14 + 22 * on, 1 + nod - 3 * hand, 4 * shrug + 2 * s(t * 1.7)), hands={"r": r, "l": lh}, shake=0.10 * s(12 * p))

    # Kaelen: still, heavy; the helmet turned to Emre.
    def kaelen_idle(t):
        p = T * t / 8.0
        return seated(k, s(2 * p), lean=6 + 0.6 * s(p), chest_yaw=-3, head=(-26 - 4 * s(p), -2 + 1.5 * s(p + 1), 1.5 * s(p)), knees=(7.5, 7.5), shake=0.08 * s(12 * p))

    # Vural on the radio: two fingers to the side of the helmet, he looks ahead, a slow nod at the end.
    def kaelen_radio(t):
        p = T * t / 8.0
        on = bump(t, 0.1, 0.8, 8.2, 9.2)
        nod = -9.0 * bump(t, 6.4, 6.8, 7.1, 7.7)
        return seated(k, s(2 * p), lean=6 + 0.6 * s(p), chest_yaw=-3 + 5 * on, head=(-26 + 32 * on, -2 - 4 * on + nod, 1.5 * s(p) + 3 * on), knees=(7.5, 7.5),
                      hands={"r": ((2.5, 14.0, -3.5), on, "head", (1.0, 7.5, 1.5)) if on > 0 else None}, shake=0.08 * s(12 * p))

    def pilot(t):
        p = T * t / 8.0
        return seated(k, s(2 * p), lean=0, head=(9 * s(p), -3 + 2 * s(2 * p), 0),
                      hands={"r": ((17.0 + 0.4 * s(3 * p), 1.0 + 0.5 * s(2 * p), -16.0), 1.0, "chest"), "l": ((9.0, -11.0, -22.0), 1.0, "chest")}, shake=0.08 * s(12 * p))

    write(e, "A_Emre_Seat", 8.0, emre_idle)
    write(e, "A_Emre_SeatTalk", 9.0, emre_talk)
    write(k, "A_Kaelen_Seat", 8.0, kaelen_idle)
    write(k, "A_Kaelen_SeatRadio", 10.0, kaelen_radio)
    write(k, "A_Kaelen_SeatPilot", 8.0, pilot)


V = unreal.Vector
SP = unreal.AegisRideSpace


def cabin(emre, kaelen, pilot, yaw, light, shots):
    c = unreal.AegisHeliCabin()
    for n, v in (("emre_seat", V(*emre)), ("kaelen_seat", V(*kaelen)), ("pilot_seat", V(*pilot)), ("passenger_yaw", yaw), ("light_at", V(*light))):
        c.set_editor_property(n, v)
    out = []
    for sp, line, at, a, b, sec, look, fov in shots:
        s = unreal.AegisRideShot()
        for n, v in (("space", sp), ("line", line), ("at", at), ("from_", V(*a)), ("to", V(*b)), ("seconds", sec), ("look", V(*look)), ("fov", fov)):
            s.set_editor_property(n, v)
        out.append(s)
    c.set_editor_property("shots", out)
    return c


# space, line, seconds after the line starts, camera from, to, over seconds, look at (helicopter space), field of view.
PAD_SHOT = (SP.PAD, -1, 0.0, (-330, 700, 95), (-370, 760, 95), 5.0, (0, 0, 170), 62)
FLY_SHOT = (SP.FOLLOW, 1, 0.0, (1000, 1050, 60), (500, 1300, 20), 4.0, (-120, 0, 170), 44)
# Both cabin shots stand between the front seats and look back: from the side one of the two always hides the other.
MH6 = cabin((-74, -13, 133), (-74, 41, 133), (62, -17, 119), 0.0, (45, 20, 228), [
    PAD_SHOT,
    (SP.CABIN, 0, 0.0, (38, 62, 201), (28, 50, 199), 9.0, (-74, 0, 188), 66),
    FLY_SHOT,
    (SP.CABIN, 1, 3.4, (46, -8, 204), (32, 2, 202), 7.0, (-74, 27, 188), 60)])
KESTREL = cabin((-16, 80, 117), (44, 80, 117), (190, 40, 112), -90.0, (20, -60, 225), [
    PAD_SHOT,
    (SP.CABIN, 0, 0.0, (20, -170, 185), (18, -145, 182), 8.0, (18, 70, 172), 44),
    FLY_SHOT,
    (SP.CABIN, 1, 3.4, (0, -60, 192), (8, -45, 190), 6.0, (42, 66, 184), 40)])


def set_data():
    da = unreal.load_asset("/Game/Aegis/Data/Story/DA_HelipadScene_Ch1")
    A = FOLDER + "/A_"
    for n, v in (("emre_mesh", EMRE), ("kaelen_mesh", KAELEN), ("pilot_mesh", KAELEN), ("emre_idle", A + "Emre_Seat"), ("emre_talk", A + "Emre_SeatTalk"),
                 ("kaelen_idle", A + "Kaelen_Seat"), ("kaelen_radio", A + "Kaelen_SeatRadio"), ("pilot_idle", A + "Kaelen_SeatPilot"),
                 ("pilot_material", "/Game/Aegis/Vehicles/MH6/Materials/MI_MH6_Dark")):
        a = unreal.load_asset(v)
        if not a: print("MISSING:", v)
        da.set_editor_property(n, a)
    da.set_editor_property("cabin", MH6)
    da.set_editor_property("cut_delay", 0.8)
    da.set_editor_property("board_distance", 560.0)
    da.set_editor_property("ride_light", 16.0)
    da.set_editor_property("city_light", 22.0)
    da.set_editor_property("ride_start", V(88000, 12000, 7000))
    da.set_editor_property("ride_yaw", 180.0)
    wash = unreal.load_asset("/Game/Aegis/Data/Story/DA_RotorWash")
    wash.set_editor_property("cabin", KESTREL)
    for a in (da, wash):
        EAL.save_loaded_asset(a); print("MODIFIED:", a.get_path_name())


steps = getattr(builtins, "HELI_STEPS", ("anim", "data"))
if "anim" in steps: make_anims()
if "data" in steps: set_data()
