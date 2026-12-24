# GDD §7.1 (Nebil 22.12.2026) Boss death scene · Malik's last words (AAegisBossDeath).
# 1. A_Malik_Dying + AM_Malik_Dying: lying on the back (last frame of the back fall), breathing hard, the head lifted and rolling,
#    the right hand pressed on the wound, a leg pushing at the floor; twice per loop he coughs. No such animation is in the project.
# 2. DA_Boss_Malik "Death Scene": the 3 lines (recordings: DA_VoiceTable, same texts) and the camera of each.
# Run in the editor (PIE stopped). Re-runnable: the old animation moves to /Game/Aegis/_to_delete.
import math, os
import unreal

EAL, ASS, AMS = unreal.EditorAssetLibrary, unreal.AnimSequenceService, unreal.AnimMontageService
# The GlassCannon "back" fall ends face down on this skeleton; the Rusher one really ends on the back.
FALL = "/Game/Aegis/Characters/Enemies/Rusher/Tripo/AM_Rusher_GloryFall_Back_Tripo"
SRC = "/Game/Aegis/Characters/Enemies/Rusher/Tripo/A_Rusher_GloryFall_Back_Tripo"
SKEL = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai_Skeleton"
MESH = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai"
FOLDER, SEQ, MONT = "/Game/Aegis/Characters/Bosses/Malik/Tripo", "A_Malik_Dying", "AM_Malik_Dying"
LENGTH, FPS, STEP = 6.0, 30.0, 3            # a key every 3rd frame
SPINE = (-2.0, -5.0)                         # degrees, + lifts the chest
NECK = 13.0                                 # not less: his detailed head shows its open neck when it falls back
HIPS = 9.0                                  # height above the floor (figure of 100 cm): the fall was made for a slim body, his back lay in the floor


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    n = math.sqrt(dot(a, a))
    return mul(a, 1.0 / n) if n > 1e-8 else (0.0, 0.0, 0.0)
def length(a): return math.sqrt(dot(a, a))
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


def retire(path):
    if not EAL.does_asset_exist(path): return
    i = 1
    while EAL.does_asset_exist("/Game/Aegis/_to_delete/%s_old%d" % (path.split("/")[-1], i)): i += 1
    EAL.rename_asset(path, "/Game/Aegis/_to_delete/%s_old%d" % (path.split("/")[-1], i))
    print("MOVED:", path, "-> _to_delete")


def make_anim():
    base = ASS.get_pose_at_frame(SRC, 59, False)
    names = [str(p.bone_name) for p in base]
    mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(unreal.load_asset(MESH))
    parent = {}
    for n in names:
        pn = str(mod.get_parent_name(n)); parent[n] = pn if pn in names else None
    L = {}
    for p in base:
        t = p.transform
        L[str(p.bone_name)] = [(t.translation.x, t.translation.y, t.translation.z), (t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w)]

    def fk(l):
        c = {}
        for n in names:
            pos, rot = l[n]
            if parent[n] is None: c[n] = (pos, rot)
            else:
                pp, pr = c[parent[n]]
                c[n] = (add(pp, qrot(pr, pos)), qmul(pr, rot))
        return c

    C0 = fk(L)
    up = (0.0, 0.0, 1.0)
    body = norm(sub(C0["neck_01"][0], C0["pelvis"][0]))          # pelvis -> neck, along the floor
    side = norm(cross(body, up))                                  # +deg about it lifts what lies toward the head
    if qrot(qaxis(side, 10), body)[2] < 0: side = mul(side, -1)

    lift = [0.0]                                                  # found below

    def pose(t):
        l = {n: [L[n][0], L[n][1]] for n in names}
        l["pelvis"][0] = add(l["pelvis"][0], qrot(qconj(C0[parent["pelvis"]][1]) if parent["pelvis"] else (0, 0, 0, 1), (0.0, 0.0, lift[0])))
        ph = 2 * math.pi * t / LENGTH
        breath = 0.5 - 0.5 * math.cos(3 * ph)                     # 3 heavy breaths per loop
        cough = sum(math.exp(-((t - c) / 0.13) ** 2) for c in (1.9, 2.25, 4.7))
        shiver = math.sin(17 * ph) * 0.5

        def turn(bone, axis, deg):                                # rotate a bone in component space
            c = fk(l)
            l[bone][1] = qmul(qconj(c[parent[bone]][1]), qmul(qaxis(axis, deg), c[bone][1]))

        turn("spine_02", side, SPINE[0] + 2.0 * breath + 5.0 * cough)
        turn("spine_04", side, SPINE[1] + 2.5 * breath + 5.0 * cough)
        turn("neck_01", side, NECK + 3 * math.sin(ph) + 8 * cough)
        turn("head", side, 9 + 4 * math.sin(ph + 0.7) + 6 * cough + shiver)
        turn("head", body, 9 * math.sin(ph) + 5 * math.sin(2 * ph + 1.0))
        # right hand on the wound (belly), two-bone IK
        c = fk(l)
        S, E, H = c["upperarm_r"][0], c["lowerarm_r"][0], c["hand_r"][0]
        a, b = length(sub(E, S)), length(sub(H, E))
        mid = add(mul(c["spine_01"][0], 0.55), mul(c["spine_04"][0], 0.45))
        goal = add(mid, (0.0, 0.0, 11.0 + 1.2 * breath + 1.5 * cough))
        d = sub(goal, S); D = min(length(d), a + b - 0.05); dn = norm(d)
        x = (a * a - b * b + D * D) / (2 * D); h = math.sqrt(max(a * a - x * x, 0.0))
        out = norm(sub(S, c["spine_04"][0]))                      # elbow out to its own side, a little up
        pole = add(out, mul(up, 0.45)); perp = norm(sub(pole, mul(dn, dot(pole, dn))))
        elbow = add(add(S, mul(dn, x)), mul(perp, h))
        for bone, child, to in (("upperarm_r", "lowerarm_r", elbow), ("lowerarm_r", "hand_r", add(S, mul(dn, D)))):
            c = fk(l)
            q = qbetween(sub(c[child][0], c[bone][0]), sub(to, c[bone][0]))
            l[bone][1] = qmul(qconj(c[parent[bone]][1]), qmul(q, c[bone][1]))
        # the left hand scrapes, the left leg pushes at the floor
        turn("lowerarm_l", up, 6 * math.sin(ph + 2.0))
        push = 0.5 - 0.5 * math.cos(ph)
        turn("thigh_l", side, -14 * push - 2 * cough)
        turn("calf_l", side, 26 * push)
        return l

    lift[0] = HIPS - C0["pelvis"][0][2]
    c = fk(pose(1.0))
    print("up is up: head %.1f -> %.1f, hand_r %s, knee_l %.1f foot_l %.1f" % (C0["head"][0][2], c["head"][0][2], [round(v) for v in c["hand_r"][0]], fk(pose(3.0))["calf_l"][0][2], fk(pose(3.0))["foot_l"][0][2]))
    path = FOLDER + "/" + SEQ
    frames = list(range(0, int(LENGTH * FPS) + 1, STEP))
    poses = [pose(f / FPS) for f in frames]
    if EAL.does_asset_exist(path):                                # new keys in the same asset: the montage and the scene of Chapter 4 keep it
        old = unreal.load_asset(path); con = old.controller; have = {str(x) for x in ASS.get_animated_bones(path)}
        con.open_bracket("Pose", False)
        for n in names:
            P, Q = [], []
            for f in range(frames[-1] + 1):
                i = min(f // STEP, len(poses) - 1); j = min(i + 1, len(poses) - 1); t = (f % STEP) / STEP
                (p0, q0), (p1, q1) = poses[i][n], poses[j][n]
                if sum(x * y for x, y in zip(q0, q1)) < 0: q1 = tuple(-x for x in q1)
                q = [x * (1 - t) + y * t for x, y in zip(q0, q1)]; m = math.sqrt(sum(x * x for x in q)); q = [x / m for x in q]
                if Q and Q[-1].x * q[0] + Q[-1].y * q[1] + Q[-1].z * q[2] + Q[-1].w * q[3] < 0: q = [-x for x in q]
                P.append(unreal.Vector(*[x * (1 - t) + y * t for x, y in zip(p0, p1)])); Q.append(unreal.Quat(*q))
            if n not in have: con.add_bone_track(n, False)
            con.set_bone_track_keys(n, P, Q, [unreal.Vector(1, 1, 1)] * len(P), False)
        con.close_bracket(False); EAL.save_loaded_asset(old, False); print("MODIFIED:", path)
        return
    retire(FOLDER + "/" + MONT)
    tracks = []
    for n in names:
        tr = unreal.BoneTrackData(); tr.set_editor_property("bone_name", n)
        keys, last = [], None
        moving = any(poses[i][n][1] != poses[0][n][1] for i in range(len(frames)))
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
    print("CREATED:", ASS.create_anim_sequence(SKEL, SEQ, FOLDER, LENGTH, FPS, tracks))
    ASS.add_curve(path, "FullBody", False)
    ASS.add_curve_key(path, "FullBody", 0.0, 1.0); ASS.add_curve_key(path, "FullBody", LENGTH, 1.0)
    EAL.save_asset(path)
    m = FOLDER + "/" + MONT
    print("CREATED:", AMS.create_montage_from_animation(path, FOLDER, MONT))
    AMS.set_slot_name(m, 0, "UpperBody")
    s = str(AMS.list_sections(m)[0].section_name)
    AMS.set_next_section(m, s, s)
    AMS.set_blend_in(m, 0.45); AMS.set_blend_out(m, 0.2)
    EAL.save_asset(m)


LINES = [   # text, delay, duration, camera: angle, orbit, distance, height, fov, look to feet, blood
    ("Siktir git! Hiçbir şey bilmiyorum!", 0.5, 2.5, 68, 10, 230, 85, 42, 30, 0.35),
    ("Ben sadece paketi taşıdım! Paket... paket kendi yürüdü be!", 0.4, 3.5, -50, -10, 200, 130, 42, 25, 0.0),
    ("Tamam! TAMAM! Helios! Bir saat önce aldılar! Sibirya... yeraltında bir kriyo tesisi... Yemin ederim bu kadar!", 0.4, 5.0, 100, 14, 175, 60, 38, 10, 0.35),
]


def set_data():
    da = unreal.load_asset("/Game/Aegis/Characters/Bosses/Malik/DA_Boss_Malik")
    out = []
    for text, delay, dur, ang, orb, dist, height, fov, look, blood in LINES:
        l = unreal.AegisBossDeathLine()
        for k, v in dict(text=unreal.Text(text), delay=delay, duration=dur, cam_angle=ang, cam_orbit=orb, cam_distance=dist, cam_height=height,
                         cam_fov=fov, look_to_feet=look, cough_blood=blood).items():
            l.set_editor_property(k, v)
        out.append(l)
    da.set_editor_property("death_lines", out)
    da.set_editor_property("death_speaker", "Malik")
    da.set_editor_property("death_exposure_gain", 0.8)
    da.set_editor_property("death_key_light", 100.0)
    da.set_editor_property("death_body_blood", 0.7)
    da.set_editor_property("death_loop_montage", unreal.load_asset(FOLDER + "/" + MONT))
    print("MODIFIED: DA_Boss_Malik", len(out), "lines", EAL.save_loaded_asset(da))
    en = unreal.load_asset("/Game/Aegis/Characters/Bosses/Malik/DA_Enemy_Malik")     # setup_glory_falls.py sets the GlassCannon one: run this after it
    en.set_editor_property("glory_fall_back_montage", unreal.load_asset(FALL))
    print("MODIFIED: DA_Enemy_Malik", EAL.save_loaded_asset(en))


if not globals().get("DEATH_DATA_ONLY"):
    make_anim()
set_data()
