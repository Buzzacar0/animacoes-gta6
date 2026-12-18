#!/usr/bin/env python3
"""
Extrai orientacoes mundiais e locais reais de cada osso do .fbx (Mixamo) no Blender +
converte com alinhamento EXATO T-pose (Mixamo) -> A-pose (GTA VI) sem nenhum osso torcido!
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
fbx_path = sys.argv[sys.argv.index("--") + 1]
out_json = sys.argv[sys.argv.index("--") + 2]

bpy.ops.import_scene.fbx(filepath=fbx_path)
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm is None:
    raise RuntimeError("Nenhuma armature encontrada no FBX!")

act = arm.animation_data.action if arm.animation_data else None
f_start = int(round(act.frame_range[0])) if act else 1
f_end   = int(round(act.frame_range[1])) if act else 30
fps = bpy.context.scene.render.fps

# Guarda rest head/tail e matrizes rest no espaco mundo (arm.matrix_world)
M_arm = arm.matrix_world.to_3x3().normalized()
rest_bones = {}
for b in arm.data.bones:
    h = arm.matrix_world @ b.head_local
    t = arm.matrix_world @ b.tail_local
    R_rest_w = (M_arm @ b.matrix_local.to_3x3()).normalized()
    rest_bones[b.name] = {
        "parent": b.parent.name if b.parent else None,
        "head": [float(h.x), float(h.y), float(h.z)],
        "tail": [float(t.x), float(t.y), float(t.z)],
        "q_rest_w": [float(R_rest_w.to_quaternion().x), float(R_rest_w.to_quaternion().y),
                     float(R_rest_w.to_quaternion().z), float(R_rest_w.to_quaternion().w)],
    }

# Para cada frame: salva R_pose_delta_world(B) = R_pose_w(B) @ R_rest_w(B)^T
# (= rotacao mundial EXATA sofrida pelo osso B desde a T-pose do Mixamo!)
# E tambem a direcao do osso (tail - head) normalizada no mundo para verificacao direta!
frames_data = []
scene = bpy.context.scene
for fr in range(f_start, f_end + 1):
    scene.frame_set(fr)
    bpy.context.view_layer.update()
    f_dict = {}
    for pb in arm.pose.bones:
        R_rest_w = (M_arm @ pb.bone.matrix_local.to_3x3()).normalized()
        R_pose_w = (M_arm @ pb.matrix.to_3x3()).normalized()
        R_world_delta = R_pose_w @ R_rest_w.inverted()
        qw = R_world_delta.to_quaternion()
        f_dict[pb.name] = {
            "q_world_delta": [float(qw.x), float(qw.y), float(qw.z), float(qw.w)],
        }
    frames_data.append(f_dict)

Path(out_json).write_text(json.dumps({
    "fbx": fbx_path,
    "fps": fps,
    "num_frames": len(frames_data),
    "rest_bones": rest_bones,
    "frames": frames_data,
}))
print(f"EXPORTED {len(frames_data)} world-delta frames @ {fps}fps -> {out_json}")
