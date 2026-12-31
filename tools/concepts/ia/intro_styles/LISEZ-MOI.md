# Styles de l'intro « Frères d'armes »

Le plan 0–8 s (deux amis sur un drakkar, le château au loin) dans quatre styles. Rien ici ne sert au jeu.

1. Un dossier de travail avec ces scripts, et `m/` : les modèles complets 129-1, 109-1, 121-1, 73-1h, 73-3h, 74-1_h_longs, 74-3_h_longs, 67-1, 67-3, 54-1, 64-1 (`.glb` de `battle-royale/designs/ia/`, dans les fichiers du projet). Créer aussi `o/` et `r/`.
2. Python : `pip install bpy pillow numpy scipy numba opencv-python-headless OpenEXR`.
3. `python prep.py` : monte la scène (`base.blend`), environ une minute. Poses, cape, cadrage : `scene.py` ; mer, îles : `land.py`.
4. `python style.py <1 à 4> 2560 14` : lumière et couleurs du style, puis le calcul (Cycles, sans carte graphique), environ 100 s.
5. `python post.py <1 à 4> 2560 1920` : ciel (`sky.py`), brume et finition ; l'anime et la peinture sont dans `post34.py`.

1 inspiré de Valheim, 2 inspiré de Diablo, 3 anime façon Vinland Saga, 4 peinture sombre nordique.
L'emblème de la voile est une tresse à deux brins ; le corbeau aux ailes ouvertes du modèle d'origine est remplacé, à ne pas remettre.
