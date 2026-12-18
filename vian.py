"""vian: clipes de animação .vian v2 (o formato da pose engine do VI-Emotes) a partir de clipes do Mixamo.

Um clipe .vian v2 guarda, por quadro, a rotação de cada osso no MUNDO desde a pose T (o "delta" do Mixamo).
A pose engine (motor/pose_core.hpp) põe essas rotações no esqueleto do ped do GTA VI.

Formato (little-endian):
  "VIAN", u32 versão (2), f32 quadros por segundo, u32 quadros, u32 ossos, u32 repete (0/1),
  9 f32: base do corpo (colunas),
  por osso: u32 joaat(nome do osso do GTA), i32 pai, i32 filho, u32 tipo, 3 f32 direção do osso na pose T,
  por quadro: 3 f32 deslocamento do corpo, depois um quaternion (x, y, z, w) por osso.
"""
import json, math, struct
from pathlib import Path
import numpy as np


def joaat(s: str) -> int:
    h = 0
    for b in s.lower().encode("ascii"):
        h = (h + b) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= (h >> 6)
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= (h >> 11)
    h = (h + (h << 15)) & 0xFFFFFFFF
    return h

BONE_SPEC = [
    ("SKEL_Pelvis",     "mixamorig:Hips",          None,              None,              4),
    ("SKEL_Spine0",     "mixamorig:Spine",         "SKEL_Pelvis",     None,              0),
    ("SKEL_Spine1",     "mixamorig:Spine1",        "SKEL_Spine0",     None,              0),
    ("SKEL_Spine2",     "mixamorig:Spine2",        "SKEL_Spine1",     None,              0),
    ("SKEL_Neck0",      "mixamorig:Neck",          "SKEL_Spine2",     None,              0),
    ("SKEL_Head",       "mixamorig:Head",          "SKEL_Neck0",      None,              0),
    ("SKEL_L_Clavicle", "mixamorig:LeftShoulder",  "SKEL_Spine2",     None,              0),
    ("SKEL_L_UpperArm", "mixamorig:LeftArm",       "SKEL_L_Clavicle", "SKEL_L_Forearm",  1),
    ("SKEL_L_Forearm",  "mixamorig:LeftForeArm",   "SKEL_L_UpperArm", "SKEL_L_Hand",     1),
    ("SKEL_L_Hand",     "mixamorig:LeftHand",      "SKEL_L_Forearm",  None,              2),
    ("SKEL_R_Clavicle", "mixamorig:RightShoulder", "SKEL_Spine2",     None,              0),
    ("SKEL_R_UpperArm", "mixamorig:RightArm",      "SKEL_R_Clavicle", "SKEL_R_Forearm",  1),
    ("SKEL_R_Forearm",  "mixamorig:RightForeArm",  "SKEL_R_UpperArm", "SKEL_R_Hand",     1),
    ("SKEL_R_Hand",     "mixamorig:RightHand",     "SKEL_R_Forearm",  None,              2),
    ("SKEL_L_Thigh",    "mixamorig:LeftUpLeg",     "SKEL_Pelvis",     "SKEL_L_Calf",     1),
    ("SKEL_L_Calf",     "mixamorig:LeftLeg",       "SKEL_L_Thigh",    "SKEL_L_Foot",     1),
    ("SKEL_L_Foot",     "mixamorig:LeftFoot",      "SKEL_L_Calf",     None,              0),
    ("SKEL_R_Thigh",    "mixamorig:RightUpLeg",    "SKEL_Pelvis",     "SKEL_R_Calf",     1),
    ("SKEL_R_Calf",     "mixamorig:RightLeg",      "SKEL_R_Thigh",    "SKEL_R_Foot",     1),
    ("SKEL_R_Foot",     "mixamorig:RightFoot",     "SKEL_R_Calf",     None,              0),
]
# Dedos (Claude, 17/12): no GTA VI cada dedo tem 4 ossos (Finger10 fica na palma, a 3 cm do pulso) e o polegar 3;
# o Mixamo tem 3 falanges. Indicador..minimo 1,2,3 -> Finger?1,?2,?3; polegar 1,2,3 -> Finger00,01,02.
for side, ms in (("L", "Left"), ("R", "Right")):
    hand = f"SKEL_{side}_Hand"
    for mixf, gnum in (("Thumb", 0), ("Index", 1), ("Middle", 2), ("Ring", 3), ("Pinky", 4)):
        segs = [f"SKEL_{side}_Finger{gnum}{k}" for k in ((0, 1, 2) if gnum == 0 else (1, 2, 3))]
        for i, g in enumerate(segs):
            par = hand if i == 0 else segs[i - 1]
            ch = segs[i + 1] if i + 1 < len(segs) else None
            BONE_SPEC.append((g, f"mixamorig:{ms}Hand{mixf}{i + 1}", par, ch, 1 if ch else 2))
NAME_TO_IDX = {row[0]: i for i, row in enumerate(BONE_SPEC)}
FINGER_HAND = {i: NAME_TO_IDX["SKEL_" + row[0][5] + "_Hand"] for i, row in enumerate(BONE_SPEC) if "_Finger" in row[0]}

def fingers_follow_hand(row, curl=0.0):
    # nas poses feitas a mao: os dedos acompanham a mao (mesmo giro), com uma leve curva natural
    for i, h in FINGER_HAND.items():
        g = BONE_SPEC[i][0]
        side = -1.0 if "_L_" in g else 1.0
        bend = curl * (0.6 if g.endswith("0") and "Finger0" in g else 1.0)
        row[i] = q_mul(row[h], q_axis((0, 0, 1), side * bend))
    return row

def q_norm(q):
    v = np.asarray(q, dtype=np.float64)
    n = np.linalg.norm(v)
    if n < 1e-8: return (0.0, 0.0, 0.0, 1.0)
    v /= n
    return (float(v[0]), float(v[1]), float(v[2]), float(v[3]))

def q_axis(ax, deg):
    a = np.asarray(ax, dtype=np.float64)
    a /= max(np.linalg.norm(a), 1e-8)
    r = math.radians(deg) * 0.5
    s = math.sin(r)
    return (float(a[0]*s), float(a[1]*s), float(a[2]*s), float(math.cos(r)))

def q_mul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return q_norm((
        aw*bx + ax*bw + ay*bz - az*by,
        aw*by - ax*bz + ay*bw + az*bx,
        aw*bz + ax*by - ay*bx + az*bw,
        aw*bw - ax*bx - ay*by - az*bz,
    ))

def q_slerp(a, b, t):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    d = ax*bx + ay*by + az*bz + aw*bw
    if d < 0.0:
        bx, by, bz, bw = -bx, -by, -bz, -bw
        d = -d
    if d > 0.9995:
        return q_norm((ax + (bx-ax)*t, ay + (by-ay)*t, az + (bz-az)*t, aw + (bw-aw)*t))
    th = math.acos(min(1.0, d)); s = math.sin(th)
    wa = math.sin((1.0 - t) * th) / s; wb = math.sin(t * th) / s
    return q_norm((ax*wa + bx*wb, ay*wa + by*wb, az*wa + bz*wb, aw*wa + bw*wb))

def write_vian_v2(out_path: Path, fps: float, loop: bool, rest_bones: dict, frames_q: list):
    body_cols = [-1.0, 0.0, 0.0,  0.0, -1.0, 0.0,  0.0, 0.0, 1.0]
    nb = len(BONE_SPEC)
    n_frames = len(frames_q)
    buf = bytearray()
    buf += b"VIAN"
    buf += struct.pack("<IfIII", 2, float(fps), n_frames, nb, 1 if loop else 0)
    buf += struct.pack("<9f", *body_cols)
    for gname, mname, par_g, ch_g, fl in BONE_SPEC:
        tag = joaat(gname)
        pe = NAME_TO_IDX[par_g] if par_g else -1
        ce = NAME_TO_IDX[ch_g] if ch_g else -1
        dx, dy, dz = 0.0, 0.0, 0.0
        if mname in rest_bones and (ch_g or "Hand" in mname and mname[-1] in "123"):
            ch_m = BONE_SPEC[ce][1] if ch_g else mname[:-1] + str(int(mname[-1]) + 1)
            if ch_m in rest_bones:
                v = np.array(rest_bones[ch_m]["head"], dtype=np.float64) - np.array(rest_bones[mname]["head"], dtype=np.float64)
                l = float(np.linalg.norm(v))
                if l > 1e-6:
                    dx, dy, dz = float(v[0]/l), float(v[1]/l), float(v[2]/l)
        buf += struct.pack("<IiiI3f", tag, pe, ce, fl, dx, dy, dz)
    for fr in frames_q:
        buf += struct.pack("<3f", 0.0, 0.0, 0.0)
        for q in fr:
            buf += struct.pack("<4f", *q)
    out_path.write_bytes(bytes(buf))
    print(f"  OK {out_path.name:22s}: {n_frames:3d}f @ {fps:.0f}fps, {nb} bones, loop={int(loop)}, {len(buf):6d} bytes")



def ler_quadros(frames_json):
    """o .json que blender/fbx_extract.py grava a partir de um FBX do Mixamo"""
    return json.loads(Path(frames_json).read_text())


def converter_clipe(frames_json, saida, repete=False, fps=30.0, corte=1.0, giro=None):
    """frames_json (fbx_extract.py) -> saida.vian. corte: fração do clipe mantida (ex.: 0.82 tira o fim);
    giro: quaternion aplicado a todos os ossos (ex.: q_axis((-1, 0, 0), 82) põe um clipe deitado em pé)."""
    data = ler_quadros(frames_json)
    src_fps = float(data.get("fps", 60.0))
    passo = max(1, int(round(src_fps / fps)))
    quadros = data["frames"][::passo]
    if corte < 0.999:
        quadros = quadros[:max(10, int(len(quadros) * corte))]
    saida_q = []
    for fr in quadros:
        linha = []
        for gname, mname, _, _, _ in BONE_SPEC:
            q = q_norm(fr[mname]["q_world_delta"]) if mname in fr else (0.0, 0.0, 0.0, 1.0)
            if giro is not None:
                q = q_mul(giro, q)
            linha.append(q)
        saida_q.append(linha)
    write_vian_v2(Path(saida), fps, repete, data["rest_bones"], saida_q)
    return data["rest_bones"]
