#!/bin/bash
# Sort un habitant du jeu en modèle ordinaire, pour Godot, Unreal ou Blender (docs/modeles.md, « Godot et Unreal »).
#   tools/portable/exporter.sh <modèle de folk.gd> <dossier de sortie> [glb] [fbx]
# PYTHON : un Python qui a bpy (Blender 5), numpy et pillow. GODOT : le moteur. IMAGE : l'image d'origine du modèle
# (celle que rend gens.py), plus fine que celle que garde le jeu.
set -e
game=$(cd "$(dirname "$0")/../.." && pwd)
model=$1; out=$2; shift 2
taken=$(mktemp -d); trap 'rm -rf "$taken"' EXIT
"${GODOT:-godot}" --headless --path "$game" -s tools/portable/relever.gd -- --modele="$model" --out="$taken"
[ -z "$IMAGE" ] || cp "$IMAGE" "$taken/$model.png"
mkdir -p "$out"
"${PYTHON:-python3}" "$game/tools/portable/rendre_portable.py" "$taken" "$model" "$out" "$@"
