# animacoes-gta6

Converte clipes de animação do **Mixamo** (FBX) em clipes **`.vian` v2**, o formato da pose engine do [VI-Emotes](https://github.com/skicarver522/VI-Emotes), para animar peds do GTA VI (Xbox 1.0.2.1, no PC pelo emulador). É a ferramenta que gera as animações do Homem-Aranha do addon [Icones](https://github.com/Buzzacar0/icones): balanço de teia, escalar parede, mortal e pose no ar.

## O que tem aqui
| Arquivo | O quê |
|---|---|
| `animacoes.py` (ou `animacoes.exe` da release) | linha de comando: FBX -> quadros -> `.vian` |
| `vian.py` | biblioteca: esqueleto Mixamo -> GTA VI (corpo, braços, pernas e os 5 dedos de cada mão), quaternions e gravação do `.vian` v2 |
| `blender/fbx_extract.py` | lê o FBX no Blender e grava a rotação de cada osso no mundo, por quadro, desde a pose T |
| `exemplos/homem_aranha.py` | os 8 clipes do Homem-Aranha: 5 do Mixamo e 3 poses feitas no código (mortal, pose no ar, parado na parede) |
| `motor/pose_core.hpp` | pose engine do VI-Emotes (MIT): lê o `.vian` e põe as rotações no esqueleto do ped |
| `motor/miranha_pose.hpp` | exemplo de integração num addon (hook do `eval_pose`), do addon Icones |

## O que precisa
- O [Blender](https://www.blender.org/) 4 ou mais novo, para ler o FBX.
- Clipes do [Mixamo](https://www.mixamo.com/), baixados com a sua conta, em FBX e com pele ("With Skin" ou "Without Skin").

## Uso
Ponha um `animacoes.json` ao lado do programa: `{"blender": "C:/Blender/blender.exe"}` (ou use a variável `ANIM_BLENDER`).

```
animacoes fbx "Swinging.fbx" swinging.vian --repete
animacoes extrair "Low Crawl.fbx" low_crawl_quadros.json
animacoes converter low_crawl_quadros.json low_crawl.vian --repete --girar 0,0,1,180
```
- `--repete`: o clipe fica em loop.
- `--fps 30`: quadros por segundo do `.vian`. Um FBX de 60 qps é reduzido a 30.
- `--corte 0.82`: mantém só os primeiros 82% do clipe (por exemplo, para tirar o fim em que o boneco volta a ficar em pé).
- `--girar x,y,z,graus`: gira o clipe inteiro. No esqueleto do Mixamo, a direita do boneco é `-1,0,0`, a frente é `0,-1,0` e para cima é `0,0,1`.

Para os clipes do Homem-Aranha:
```
animacoes extrair "Start Swinging.fbx" quadros/start_swinging_world_frames.json
(o mesmo para Swinging, Swing To Land, Low Crawl e Wall Crash)
python exemplos/homem_aranha.py quadros saida
```

## O formato `.vian` v2
Little-endian:
- `"VIAN"`, u32 versão (2), f32 quadros por segundo, u32 quadros, u32 ossos, u32 repete (0 ou 1);
- 9 f32: base do corpo;
- por osso: u32 joaat do nome do osso do GTA (`SKEL_...`), i32 pai, i32 filho, u32 tipo, 3 f32 direção do osso na pose T;
- por quadro: 3 f32 de deslocamento do corpo, depois um quaternion (x, y, z, w) por osso: a rotação no mundo desde a pose T.

## Testado
Os 8 clipes do exemplo saem idênticos, byte a byte, aos usados no addon Icones. O `animacoes fbx` gera o mesmo arquivo direto do FBX do Mixamo.

Este repositório não inclui arquivos do jogo, clipes do Mixamo nem `.vian` prontos.

## Créditos
Buzzacaro ([Buzzacar0](https://github.com/Buzzacar0)), com o Claude (Anthropic).
- Pose engine e formato `.vian`: [VI-Emotes](https://github.com/skicarver522/VI-Emotes) (MIT, VI Emotes Contributors). Veja `THIRD_PARTY_NOTICES.md`.
- O VI-Emotes roda sobre o [VISE](https://github.com/letilav0/VISE), de letilav0 (MIT).
- Animações: [Mixamo](https://www.mixamo.com/) (Adobe). Os clipes não vêm junto: cada um baixa os seus.

Licença MIT.
