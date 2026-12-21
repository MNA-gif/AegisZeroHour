# GDD §18.1 Emre companion 2.0 · A_Emre_Kneel + AM_Emre_Kneel: a tactical one-knee pose (right knee on the ground, left foot
# planted forward, upper body from the Support firing stance so the gun stays up). Emre holds it behind cover between bursts,
# while reloading and while reviving the player. No crouch / kneel animation exists in the project, so the pose is solved here:
# pelvis drop + a two-bone IK per leg on the Fedai skeleton (the skeleton of the Tripo anims that Emre's ABP plays).
# Run in the editor (PIE stopped). Idempotent: rebuilds the pose every run.
import math
import unreal

SRC = "/Game/Aegis/Characters/Enemies/Support/Tripo/Primary_Fire_Med_Tripo"
SKEL = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai_Skeleton"
FOLDER = "/Game/Aegis/Characters/Companions/Emre/Anims"
SEQ = "A_Emre_Kneel"
MONT = "AM_Emre_Kneel"
EAL = unreal.EditorAssetLibrary
ASS = unreal.AnimSequenceService

FWD = (0.0, 1.0, 0.0)   # anim space: +Y forward, -X right, +Z up (Paragon convention)
UP = (0.0, 0.0, 1.0)
KNEE_GROUND = 2.5        # cm (anim space) knee height above the floor
LEFT_STEP = 0.95         # left ankle this far forward, in thigh lengths


# ---------------------------------------------------------------- tiny vector / quaternion math (x, y, z, w)
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    n = length(a)
    return mul(a, 1.0 / n) if n > 1e-8 else (0.0, 0.0, 0.0)


def qmul(a, b):   # a * b: apply b, then a
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qconj(q): return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    p = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))
    return (p[0], p[1], p[2])


def qbetween(a, b):
    a = norm(a); b = norm(b)
    c = cross(a, b); w = 1.0 + dot(a, b)
    if w < 1e-6:
        c = norm(cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0))); w = 0.0
    n = math.sqrt(dot(c, c) + w * w)
    return (c[0] / n, c[1] / n, c[2] / n, w / n)


def retire(path):
    """Generated assets are rebuilt each run: move the old one to /Game/Aegis/_to_delete (never a hard delete)."""
    if not EAL.does_asset_exist(path):
        return
    name = path.split("/")[-1]
    i = 1
    while EAL.does_asset_exist("/Game/Aegis/_to_delete/%s_old%d" % (name, i)):
        i += 1
    EAL.rename_asset(path, "/Game/Aegis/_to_delete/%s_old%d" % (name, i))
    print("MOVED:", path, "-> _to_delete")


# ---------------------------------------------------------------- pose
def run():
    local_pose = ASS.get_pose_at_frame(SRC, 0, False)
    names = [str(p.bone_name) for p in local_pose]
    idx = {n: i for i, n in enumerate(names)}
    skel = unreal.load_asset(SKEL)
    ref = unreal.AnimSequenceService.get_reference_pose(SKEL)
    parent = {}
    # parents from the skeleton reference (same order); SkeletonModifier needs a mesh, the ref skeleton gives indices
    mesh = unreal.load_asset("/Game/Aegis/Characters/Companions/Emre/SK_Emre")
    mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(mesh)
    for n in names:
        pn = mod.get_parent_name(n)
        parent[n] = str(pn) if pn and str(pn) != "None" else None

    L = {}
    for p in local_pose:
        t = p.transform
        L[str(p.bone_name)] = [(t.translation.x, t.translation.y, t.translation.z),
                               (t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w)]

    def fk(local):
        comp = {}
        for n in names:
            pos, rot = local[n]
            pn = parent[n]
            if pn is None:
                comp[n] = [pos, rot]
            else:
                ppos, prot = comp[pn]
                comp[n] = [add(ppos, qrot(prot, pos)), qmul(prot, rot)]
        return comp

    C0 = fk(L)
    new = {n: [L[n][0], L[n][1]] for n in names}

    def set_comp_rot(bone, comp_rot):
        pn = parent[bone]
        prot = fk(new)[pn][1]
        new[bone][1] = qmul(qconj(prot), comp_rot)

    def aim(bone, child, target):
        """Rotate bone (in component space) so its child joint lands on target's direction."""
        C = fk(new)
        cur_dir = sub(C[child][0], C[bone][0])
        want_dir = sub(target, C[bone][0])
        set_comp_rot(bone, qmul(qbetween(cur_dir, want_dir), C[bone][1]))

    Lt_r = length(sub(C0["calf_r"][0], C0["thigh_r"][0])); Lc_r = length(sub(C0["foot_r"][0], C0["calf_r"][0]))
    Lt_l = length(sub(C0["calf_l"][0], C0["thigh_l"][0])); Lc_l = length(sub(C0["foot_l"][0], C0["calf_l"][0]))
    Lf_r = length(sub(C0["ball_r"][0], C0["foot_r"][0]))
    ankle_h = C0["foot_l"][0][2]

    # pelvis: down so the right knee (under the right hip) touches the floor; a little back for balance
    hip_r = C0["thigh_r"][0]
    drop = hip_r[2] - (KNEE_GROUND + math.sqrt(max(Lt_r * Lt_r - 16.0, 1.0)))
    pv = C0["pelvis"][0]
    new["pelvis"][0] = add(L["pelvis"][0], qrot(qconj(C0[parent["pelvis"]][1]) if parent["pelvis"] else (0, 0, 0, 1), (0.0, -4.0, -drop)))
    # a slight forward lean of the pelvis (kneeling weight over the front foot), spine straightens it back up
    lean = qbetween((0.0, 0.0, 1.0), norm((0.0, 0.12, 1.0)))
    set_comp_rot("pelvis", qmul(lean, fk(new)["pelvis"][1]))
    set_comp_rot("spine_01", qmul(qconj(lean), fk(new)["spine_01"][1]))

    # right leg: thigh straight down (slightly forward), shin back along the floor, toes tucked
    C = fk(new)
    hip_r = C["thigh_r"][0]
    knee_r = add(hip_r, (0.0, 4.0, -math.sqrt(max(Lt_r * Lt_r - 16.0, 1.0))))
    aim("thigh_r", "calf_r", knee_r)
    a = math.radians(14.0)
    ankle_r = add(knee_r, add(mul(FWD, -Lc_r * math.cos(a)), mul(UP, Lc_r * math.sin(a))))
    aim("calf_r", "foot_r", ankle_r)
    C = fk(new)
    dz = C["foot_r"][0][2] - 1.2
    back = math.sqrt(max(Lf_r * Lf_r - dz * dz, 0.0))
    aim("foot_r", "ball_r", add(C["foot_r"][0], (0.0, -back, -dz)))

    # left leg: two-bone IK to a planted foot forward, knee up and forward
    C = fk(new)
    hip_l = C["thigh_l"][0]
    ankle_l = (hip_l[0] + 2.0, hip_l[1] + LEFT_STEP * Lt_l, ankle_h)
    d = sub(ankle_l, hip_l); D = min(length(d), Lt_l + Lc_l - 0.01); dn = norm(d)
    along = (Lt_l * Lt_l - Lc_l * Lc_l + D * D) / (2.0 * D)
    h = math.sqrt(max(Lt_l * Lt_l - along * along, 0.0))
    pole = norm(add(FWD, UP))
    perp = norm(sub(pole, mul(dn, dot(pole, dn))))
    knee_l = add(add(hip_l, mul(dn, along)), mul(perp, h))
    foot_rot_l = C0["foot_l"][1]
    aim("thigh_l", "calf_l", knee_l)
    aim("calf_l", "foot_l", ankle_l)
    set_comp_rot("foot_l", foot_rot_l)   # flat on the floor as in the stance

    C = fk(new)
    floor = min(C[b][0][2] for b in ("ball_r", "ball_l", "foot_l", "calf_r"))
    print("knee_r %.1f  ball_r %.1f  foot_l %.1f  ball_l %.1f  pelvis %.1f (drop %.1f)" % (
        C["calf_r"][0][2], C["ball_r"][0][2], C["foot_l"][0][2], C["ball_l"][0][2], C["pelvis"][0][2], drop))

    # ---------------------------------------------------------------- write the sequence (2 equal keys, 1 s)
    path = FOLDER + "/" + SEQ
    retire(path)
    tracks = []
    for n in names:
        pos, rot = new[n]
        tr = unreal.BoneTrackData()
        tr.set_editor_property("bone_name", n)
        keys = []
        for f, t in ((0, 0.0), (30, 1.0)):
            k = unreal.AnimKeyframe()
            k.set_editor_property("frame", f); k.set_editor_property("time", t)
            k.set_editor_property("position", unreal.Vector(*pos))
            k.set_editor_property("rotation", unreal.Quat(rot[0], rot[1], rot[2], rot[3]))
            k.set_editor_property("scale", unreal.Vector(1, 1, 1))
            keys.append(k)
        tr.set_editor_property("keyframes", keys)
        tracks.append(tr)
    out = ASS.create_anim_sequence(SKEL, SEQ, FOLDER, 1.0, 30.0, tracks)
    print("CREATED:", out)
    ASS.add_curve(path, "FullBody", False)   # play full body through the Paragon-style UpperBody slot
    ASS.add_curve_key(path, "FullBody", 0.0, 1.0)
    ASS.add_curve_key(path, "FullBody", 1.0, 1.0)
    EAL.save_asset(path)

    mpath = FOLDER + "/" + MONT
    retire(mpath)
    m = unreal.AnimMontageService.create_montage_from_animation(path, FOLDER, MONT)
    print("CREATED:", m)
    unreal.AnimMontageService.set_slot_name(mpath, 0, "UpperBody")
    secs = unreal.AnimMontageService.list_sections(mpath)
    sec = str(secs[0].section_name) if secs else "Default"
    unreal.AnimMontageService.set_next_section(mpath, sec, sec)   # loop until stopped
    unreal.AnimMontageService.set_blend_in(mpath, 0.25)
    unreal.AnimMontageService.set_blend_out(mpath, 0.2)
    EAL.save_asset(mpath)

    da = unreal.load_asset("/Game/Aegis/Data/DA_CompanionTuning")
    try:
        da.set_editor_property("kneel_montage", unreal.load_asset(mpath))
        EAL.save_loaded_asset(da)
        print("DA_CompanionTuning.kneel_montage set")
    except Exception as e:
        print("kneel_montage not set (old build?):", e)


run()
