"""Exemplo: os 8 clipes do Homem-Aranha (balanço de teia, escalar parede, mortal, pose no ar...).
Uso: python exemplos/homem_aranha.py <pasta com os *_world_frames.json> <pasta de saída>
Os .json saem de: animacoes extrair "<clipe do Mixamo>.fbx" <nome>_world_frames.json
(Start Swinging, Swinging, Swing To Land, Low Crawl, Wall Crash; baixe no mixamo.com com a sua conta).
"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vian import *  # noqa: F401,F403

QUADROS, SAIDA = Path(sys.argv[1]), Path(sys.argv[2])
SAIDA.mkdir(parents=True, exist_ok=True)

# Helper: iconic Spider-Man mid-air hero glide/crouch pose
# Verified Blender/Mixamo right-hand basis: R=(-1,0,0), Fwd=(0,-1,0), Up=(0,0,1)
# Around +R=(-1,0,0): +deg pitches Fwd->Up (legs lift FORWARD, head leans back); -deg pitches Up->Fwd (torso leans FORWARD, calves bend BACK).
# Around +Fwd=(0,-1,0): +deg drops RightArm(-1,0,0) DOWN & lifts LeftArm(+1,0,0) UP.
# Around +Up=(0,0,1): +deg swings RightArm(-1,0,0) FORWARD; -deg swings LeftArm(+1,0,0) FORWARD.
def spider_air_pose_row(breath=0.0):
    q_body = q_axis((-1, 0, 0), -20.0 + 3.0 * breath)  # torso leaning forward!
    row = []
    for gname, _, _, _, _ in BONE_SPEC:
        if gname in ("SKEL_Spine0", "SKEL_Spine1", "SKEL_Spine2"):
            q = q_mul(q_body, q_axis((-1, 0, 0), -10.0))
        elif gname == "SKEL_Head":
            q = q_mul(q_body, q_axis((-1, 0, 0), 24.0))
        elif gname == "SKEL_L_Thigh":
            # Left knee pulled HIGH UP FORWARD (iconic Spider-Man mid-air crouch!)
            q = q_mul(q_body, q_mul(q_axis((-1, 0, 0), 75.0 + 4.0 * breath), q_axis((0, -1, 0), 10.0)))
        elif gname == "SKEL_L_Calf":
            # Left shin tucked BACK under thigh
            q = q_mul(q_body, q_axis((-1, 0, 0), -35.0 - 3.0 * breath))
        elif gname == "SKEL_R_Thigh":
            # Right thigh slightly forward/open
            q = q_mul(q_body, q_mul(q_axis((-1, 0, 0), 28.0 - 3.0 * breath), q_axis((0, -1, 0), -10.0)))
        elif gname == "SKEL_R_Calf":
            # Right shin bent BACK
            q = q_mul(q_body, q_axis((-1, 0, 0), -58.0))
        elif gname == "SKEL_R_UpperArm":
            # Right arm DOWN & FORWARD ready to shoot web!
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), 50.0), q_axis((0, -1, 0), 45.0 - 3.0 * breath)))
        elif gname in ("SKEL_R_Forearm", "SKEL_R_Hand"):
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), 78.0), q_axis((0, -1, 0), 20.0)))
        elif gname == "SKEL_L_UpperArm":
            # Left arm DOWN & slightly forward for balance (NO T-pose!)
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), -20.0), q_axis((0, -1, 0), -52.0 + 3.0 * breath)))
        elif gname in ("SKEL_L_Forearm", "SKEL_L_Hand"):
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), -55.0), q_axis((0, -1, 0), -28.0)))
        else:
            q = q_body
        row.append(q)
    return fingers_follow_hand(row, 18.0)

# 1..5 Mixamo clips
# Note: Low Crawl is horizontal on the floor in Mixamo (head forward -Y, belly down -Z).
# Rotating every bone's world delta by q_axis((-1,0,0), +82.0) pitches head UP (+Z) and belly INTO vertical wall (+Fwd)!
MIXAMO_SPECS = [
    ("start_swinging_world_frames.json", "start_swinging.vian", False, None, 1.00),
    ("swinging_world_frames.json",       "swinging.vian",       True,  None, 1.00),
    # Trim last 18% of Swing To Land (which stands upright) so it transitions cleanly into air_pose!
    ("swing_to_land_world_frames.json",  "swing_to_land.vian",  False, None, 0.82),
    # Pitch Low Crawl upright (+82 deg around Right = (-1,0,0)) so head points UP (+Z) & belly hugs the vertical wall (+Fwd)!
    # (Claude 17/12) no jogo ele ficava de COSTAS para a parede: +180 graus no eixo vertical poe a barriga na parede
    ("low_crawl_world_frames.json",      "low_crawl.vian",      True,  q_mul(q_axis((0, 0, 1), 180.0), q_axis((-1, 0, 0), 82.0)), 1.00),
    ("wall_crash_world_frames.json",     "wall_crash.vian",     False, None, 1.00),
]

print("=== Converting 5 Mixamo + 3 Spider-Man hero clips -> .vian v2 ===")
ref_rest = None
for src_fn, dst_fn, is_loop, pre_rot, trim_frac in MIXAMO_SPECS:
    data = json.loads((QUADROS / src_fn).read_text())
    src_fps = float(data.get("fps", 60.0))
    step = max(1, int(round(src_fps / 30.0)))
    src_frames = data["frames"][::step]
    if trim_frac < 0.999:
        src_frames = src_frames[:max(10, int(len(src_frames) * trim_frac))]
    rb = data["rest_bones"]
    if ref_rest is None: ref_rest = rb
    frames_q = []
    for fr in src_frames:
        row = []
        for gname, mname, _, _, _ in BONE_SPEC:
            q = q_norm(fr[mname]["q_world_delta"]) if mname in fr else (0.0, 0.0, 0.0, 1.0)
            if pre_rot is not None:
                q = q_mul(pre_rot, q)
            row.append(q)
        frames_q.append(row)
    write_vian_v2(SAIDA / dst_fn, 30.0, is_loop, rb, frames_q)

# 6. Super Jump Heroic Leap (100% forward-facing Spider-Man leap -> smooth blend into air_pose, NEVER twists backwards!)
air_target = spider_air_pose_row(0.0)
flip_frames = []
N_FLIP = 24
for fi in range(N_FLIP):
    u = fi / float(N_FLIP - 1)
    # Peak heroic tuck around u=0.35, then smoothly settle into spider_air_pose
    peak = math.sin(math.pi * min(u * 1.15, 1.0))
    pitch_deg = -14.0 - 24.0 * peak  # leans forward heroically, NEVER crosses 180 deg!
    q_body = q_axis((-1, 0, 0), pitch_deg)
    row = []
    for bi, (gname, _, _, _, _) in enumerate(BONE_SPEC):
        if gname in ("SKEL_Spine0", "SKEL_Spine1", "SKEL_Spine2"):
            q = q_mul(q_body, q_axis((-1, 0, 0), -14.0 * peak))
        elif gname == "SKEL_Head":
            q = q_mul(q_body, q_axis((-1, 0, 0), 22.0))
        elif gname == "SKEL_L_Thigh":
            q = q_mul(q_body, q_mul(q_axis((-1, 0, 0), 82.0 * peak + 40.0 * (1.0 - peak)), q_axis((0, -1, 0), 10.0)))
        elif gname == "SKEL_L_Calf":
            q = q_mul(q_body, q_axis((-1, 0, 0), -45.0 * peak - 25.0 * (1.0 - peak)))
        elif gname == "SKEL_R_Thigh":
            q = q_mul(q_body, q_mul(q_axis((-1, 0, 0), 42.0 * peak + 20.0 * (1.0 - peak)), q_axis((0, -1, 0), -10.0)))
        elif gname == "SKEL_R_Calf":
            q = q_mul(q_body, q_axis((-1, 0, 0), -62.0))
        elif gname == "SKEL_L_UpperArm":
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), -32.0), q_axis((0, -1, 0), -45.0)))
        elif gname == "SKEL_R_UpperArm":
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), 58.0), q_axis((0, -1, 0), 38.0)))
        elif gname in ("SKEL_L_Forearm", "SKEL_L_Hand"):
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), -68.0), q_axis((0, -1, 0), -22.0)))
        elif gname in ("SKEL_R_Forearm", "SKEL_R_Hand"):
            q = q_mul(q_body, q_mul(q_axis((0, 0, 1), 82.0), q_axis((0, -1, 0), 18.0)))
        else:
            q = q_body
        if u > 0.55:
            bt = (u - 0.55) / 0.45
            bt = bt * bt * (3.0 - 2.0 * bt)
            q = q_slerp(q, air_target[bi], bt)
        row.append(q)
    flip_frames.append(fingers_follow_hand(row, 18.0))
write_vian_v2(SAIDA / "front_flip.vian", 30.0, False, ref_rest, flip_frames)

# 7. Spider-Man Mid-Air Hero Glide Pose (looping, subtle wind/breath motion — ZERO T-pose!)
air_frames = [spider_air_pose_row(math.sin(2.0 * math.pi * fi / 40.0)) for fi in range(40)]
write_vian_v2(SAIDA / "air_pose.vian", 30.0, True, ref_rest, air_frames)

# 8. Spider-Man Wall-Cling Idle (crouched flat against vertical wall, palms & feet planted!)
wall_idle_frames = []
for fi in range(36):
    br = math.sin(2.0 * math.pi * fi / 36.0)
    q_wall = q_axis((-1, 0, 0), -8.0 - 1.5 * br)
    row = []
    for gname, _, _, _, _ in BONE_SPEC:
        if gname in ("SKEL_Spine0", "SKEL_Spine1", "SKEL_Spine2"):
            q = q_mul(q_wall, q_axis((-1, 0, 0), -10.0))
        elif gname == "SKEL_Head":
            q = q_mul(q_wall, q_axis((-1, 0, 0), 25.0))
        elif gname == "SKEL_L_Thigh":
            q = q_mul(q_wall, q_mul(q_axis((-1, 0, 0), 58.0), q_axis((0, -1, 0), 28.0)))
        elif gname == "SKEL_R_Thigh":
            q = q_mul(q_wall, q_mul(q_axis((-1, 0, 0), 58.0), q_axis((0, -1, 0), -28.0)))
        elif gname in ("SKEL_L_Calf", "SKEL_R_Calf"):
            q = q_mul(q_wall, q_axis((-1, 0, 0), -28.0))
        elif gname == "SKEL_L_UpperArm":
            q = q_mul(q_wall, q_mul(q_axis((0, 0, 1), -45.0), q_axis((0, -1, 0), 32.0)))
        elif gname == "SKEL_R_UpperArm":
            q = q_mul(q_wall, q_mul(q_axis((0, 0, 1), 45.0), q_axis((0, -1, 0), -32.0)))
        elif gname in ("SKEL_L_Forearm", "SKEL_L_Hand"):
            q = q_mul(q_wall, q_mul(q_axis((0, 0, 1), -72.0), q_axis((0, -1, 0), 18.0)))
        elif gname in ("SKEL_R_Forearm", "SKEL_R_Hand"):
            q = q_mul(q_wall, q_mul(q_axis((0, 0, 1), 72.0), q_axis((0, -1, 0), -18.0)))
        else:
            q = q_wall
        row.append(q)
    wall_idle_frames.append(fingers_follow_hand(row, 8.0))
write_vian_v2(SAIDA / "wall_idle.vian", 30.0, True, ref_rest, wall_idle_frames)
print("ALL 8 SPIDER-MAN VIAN CLIPS READY!")
