# Measures the Tank plate offsets in bone space from the model in PIE (run in PIE on L_Test_Movement) and writes Tools/Env/tank_plates.json.
# The plates are placed in actor-aligned world space (front / back of the chest, both shoulders), then converted to bone space.
import unreal, json
w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
cls = unreal.load_asset("/Game/Aegis/Characters/Enemies/Tank/BP_Enemy_Tank").generated_class()
t = unreal.AegisTestLibrary.spawn_actor_for_test(w, cls, unreal.Vector(-2450, 2500, 92), unreal.Rotator(0, 0, 180))
m = t.mesh
fw, rt = t.get_actor_forward_vector(), t.get_actor_right_vector()
up = unreal.Vector(0, 0, 1)
aq = t.get_actor_rotation().quaternion()
def bone(b): return m.get_socket_transform(b, unreal.RelativeTransformSpace.RTS_WORLD)
def add(a, *pairs):
    r = unreal.Vector(a.x, a.y, a.z)
    for v, k in pairs: r = unreal.Vector(r.x + v.x * k, r.y + v.y * k, r.z + v.z * k)
    return r
s2, s3 = bone("spine_02").translation, bone("spine_03").translation
mid = unreal.Vector((s2.x + s3.x) / 2, (s2.y + s3.y) / 2, (s2.z + s3.z) / 2)
spec = [
    ("ChestFront", "spine_03", add(mid, (fw, 14), (up, 3)), (6, 30, 28), 80),
    ("ChestBack", "spine_03", add(mid, (fw, -14), (up, 3)), (6, 30, 28), 80),
    ("ShoulderL", "upperarm_l", add(bone("upperarm_l").translation, (rt, -3), (up, 7)), (18, 18, 12), 60),
    ("ShoulderR", "upperarm_r", add(bone("upperarm_r").translation, (rt, 3), (up, 7)), (18, 18, 12), 60),
]
out = []
for pid, b, pos, size, hp in spec:
    desired = unreal.Transform(pos, unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    desired.rotation = aq
    rel = unreal.MathLibrary.make_relative_transform(desired, bone(b))
    r = rel.rotation.rotator()
    out.append({"id": pid, "bone": b, "offset": [rel.translation.x, rel.translation.y, rel.translation.z],
                "rotation": [r.roll, r.pitch, r.yaw], "size": list(size), "health": hp})
path = unreal.Paths.project_dir() + "Tools/Env/tank_plates.json"
open(path, "w").write(json.dumps(out, indent=1))
print(json.dumps(out))
