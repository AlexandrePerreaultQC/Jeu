#!/usr/bin/env bash
# Fabrique les deux serveurs (un seul fichier chacun) dans build/serveur/.
# Il faut les modèles d'export de Godot 4.8 pour Linux et Windows.
set -eu
cd "$(dirname "$0")/.."
GODOT=${GODOT:-godot}
mkdir -p build/serveur
"$GODOT" --headless --path . --export-release "Serveur Linux" build/serveur/BattleRoyaleServeur.x86_64
"$GODOT" --headless --path . --export-release "Serveur Windows" build/serveur/BattleRoyaleServeur.exe
chmod +x build/serveur/BattleRoyaleServeur.x86_64
# Sous Windows : sous-système « console » (3) au lieu de « fenêtre » (2), pour qu'un
# double-clic ouvre une fenêtre noire avec l'adresse, sans second fichier.
python3 -I - build/serveur/BattleRoyaleServeur.exe <<'PY'
import struct, sys
with open(sys.argv[1], "r+b") as exe:
    exe.seek(0x3C)
    header = struct.unpack("<I", exe.read(4))[0]
    exe.seek(header)
    assert exe.read(4) == b"PE\0\0", "pas un exécutable Windows"
    exe.seek(header + 24 + 68)
    assert struct.unpack("<H", exe.read(2))[0] in (2, 3), "sous-système inattendu"
    exe.seek(header + 24 + 68)
    exe.write(struct.pack("<H", 3))
PY
ls -l build/serveur
