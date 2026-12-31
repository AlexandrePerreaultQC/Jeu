# Styles de l'intro « Frères d'armes »

Le plan 0–8 s (deux amis sur un drakkar, le château au loin) dans quatre styles. Rien ici ne sert au jeu.

1. Un dossier de travail avec ces scripts, et `m/` : les modèles complets 129-1, 109-1, 121-1, 73-1h, 73-3h, 74-1_h_longs, 74-3_h_longs, 67-1, 67-3, 54-1, 64-1 (`.glb` de `battle-royale/designs/ia/`, dans les fichiers du projet). Créer aussi `o/` et `r/`.
2. Python : `pip install bpy pillow numpy scipy numba opencv-python-headless OpenEXR`.
3. `python prep.py` : monte la scène (`base.blend`), environ une minute. Poses, cape, cadrage : `scene.py` ; mer, îles : `land.py`.
4. `python style.py <1 à 4> 2560 14` : lumière et couleurs du style, puis le calcul (Cycles, sans carte graphique), environ 100 s.
5. `python post.py <1 à 4> 2560 1920` : ciel (`sky.py`), brume et finition ; l'anime et la peinture sont dans `post34.py`.

1 inspiré de Valheim, 2 inspiré de Diablo, 3 anime façon Vinland Saga, 4 peinture sombre nordique.
L'emblème de la voile est une tresse à deux brins ; le corbeau aux ailes ouvertes du modèle d'origine est remplacé, à ne pas remettre.

## Le plan animé (style 3, choisi par Alexandre)

1. `python sculpt.py` : sculpte la main ouverte (`main.npz`), avec `../habitants/anatomie.py`. Puis `python prep.py`.
2. `python anim.py <largeur> <échantillons> <images par seconde> <dossier> [de] [à] [un sur]` : calcule les images ; reprend où il s'est arrêté.
3. `python finir.py <dossier> <largeur> <reste> <modulo> <nombre d'images>` : ciel, brume, encre et goélands, au fur et à mesure ; en lancer deux à la fois (reste 0 et 1, modulo 2).
4. Assembler avec ffmpeg, avec la voix et la musique.

Gestes des deux amis et leur horaire : `jeu.py`. Roulis, voile, cape, lanterne, caméra : `anim.py`. Vagues et vitesse du bateau (`VIT`) : `land.py`. Ouverture de la brume et goélands : `post34.py`.
Les personnages bougent 12 fois par seconde même à 24 images par seconde, comme en dessin animé. `gros.py` et `dos.py` montrent les mains et la cape de près, sans le décor.
