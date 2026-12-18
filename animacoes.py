"""animacoes: clipes do Mixamo (FBX) -> .vian v2 para a pose engine do GTA VI.

  animacoes extrair <clipe.fbx> <quadros.json>          lê o FBX no Blender (rotações de cada osso por quadro)
  animacoes converter <quadros.json> <saida.vian> [opções]
  animacoes fbx <clipe.fbx> <saida.vian> [opções]       os dois passos de uma vez

Opções: --repete (clipe em loop)   --fps 30   --corte 0.82 (mantém só essa fração do clipe)
        --girar x,y,z,graus (gira o clipe todo; ex.: -1,0,0,82 põe em pé um clipe feito deitado)
O Blender vem de animacoes.json {"blender": "C:/.../blender.exe"} ou da variável ANIM_BLENDER.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

AQUI = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RECURSOS = Path(getattr(sys, "_MEIPASS", AQUI))
sys.path.insert(0, str(RECURSOS))
import vian


def blender_exe():
    for p in (Path.cwd() / "animacoes.json", AQUI / "animacoes.json"):
        if p.exists():
            b = json.loads(p.read_text(encoding="utf-8")).get("blender")
            if b:
                return b
    return os.environ.get("ANIM_BLENDER", "blender")


def extrair(fbx, saida):
    subprocess.run([blender_exe(), "-b", "-P", str(RECURSOS / "blender" / "fbx_extract.py"), "--", str(fbx), str(saida)],
                   check=True, stdout=subprocess.DEVNULL)
    print("quadros:", saida)


def opcoes(a):
    o = {"repete": False, "fps": 30.0, "corte": 1.0, "giro": None}
    i = 0
    while i < len(a):
        if a[i] == "--repete":
            o["repete"] = True
        elif a[i] == "--fps":
            i += 1; o["fps"] = float(a[i])
        elif a[i] == "--corte":
            i += 1; o["corte"] = float(a[i])
        elif a[i] == "--girar":
            i += 1; x, y, z, g = (float(v) for v in a[i].split(","))
            o["giro"] = vian.q_axis((x, y, z), g)
        else:
            raise SystemExit(f"opção desconhecida: {a[i]}")
        i += 1
    return o


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help", "ajuda"):
        print(__doc__)
        return
    cmd = a[0]
    if cmd == "extrair":
        extrair(a[1], a[2])
    elif cmd == "converter":
        vian.converter_clipe(a[1], a[2], **opcoes(a[3:]))
    elif cmd == "fbx":
        tmp = Path(tempfile.gettempdir()) / (Path(a[1]).stem + "_quadros.json")
        extrair(a[1], tmp)
        vian.converter_clipe(tmp, a[2], **opcoes(a[3:]))
    else:
        raise SystemExit(f"comando desconhecido: {cmd}\n\n{__doc__}")


if __name__ == "__main__":
    main()
