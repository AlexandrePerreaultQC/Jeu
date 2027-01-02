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

### Version finale (à faire, brouillon approuvé par Alexandre le 30 déc. 2026)

- `anim.py 2560 14 24 r/final` puis `finir.py r/final 2560 0 2 192` et `1 2 192` : environ 88 s de calcul 3D et 110 s de finition par image, soit autour de 8 h pour 192 images. Réduire ensuite à 1920x1080.
- Les deux scripts sautent les images déjà faites (`.json` et `.png` présents) : copier les `.png` et `.json` au fur et à mesure dans les fichiers du projet, pour reprendre après un arrêt.
- Son du plan et main sculptée : `battle-royale/intro/anime-freres-d-armes/reprise/` (`son.wav`, `main.npz`).
- Assembler : `ffmpeg -framerate 24 -i r/final/%04d.png -i son.wav -vf scale=1920:1080:flags=lanczos -c:v libx264 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -t 8 plan-1.mp4`
- `sculpt.py` demande aussi `scikit-image`, `meshoptimizer` et `pyfqmr`.

## Image de la page de chargement

Le même drakkar et les deux mêmes amis, vus de dehors, face à l'île. `python charge.py 3840 12 r/c4 h` puis `python charge_fin.py r/c4 3840 h`, à réduire à 2560x1440 (environ 10 minutes en tout). Autres cadrages : `VUE` dans `charge.py`.

`barres/` : maquettes des quatre barres (givre, tresse, traversée, épée), dessinées par code dans `barres.html` (`page(numéro, avancée, temps)`) ; `photo.js essai|finale|film` en tire les images avec Playwright. Chemins à adapter : `fond.jpg` (l'image), polices `assets/fonts/` et `assets/logo/marque.png`.

### Deuxième image (1er janv. 2027) : la flotte au couchant

La première ressemblait trop à l'intro : Alexandre veut une image différente, même style anime. `python large.py 3840 10 r/g4 d` puis `python post5.py r/g4 3840 d`, à réduire à 2560x1440. Il faut aussi `m/130-2.glb` (le grand navire ; cygne et lanternes retirés comme dans le jeu). Ciel : `sky5.py` ; cadrages et flotte : `VUE` et `FLOTTE`.

Barre choisie par Alexandre : le bateau qui vogue jusqu'à l'île (`barres/barre.html`, fonctions `traversee`, `bateau`, `ile`).

Demandes d'Alexandre (1er janv., 20 h 26 et 20 h 28) : les voiles portent les blasons que les joueurs choisissent, et la flotte avance vers la droite. `blasons.py` lit `CRESTS` et `ESCUTCHEON` dans une copie de `src/game/cosmetics.gd` (à poser à côté), retire le château doré de la voile et du fanion, puis pose l'écu ; la liste `BLASONS` de `large.py` donne un blason par navire (pas la croix). `post5.py` retourne l'image à la fin (d'où les blasons dessinés à l'envers et les caps positifs). Mise en page : `bash barres/finale.sh <dossier>`.

Approuvée le 1er janv. 2027, 20 h 59 (« C'est parfait vous pouvez l'ajouter »). Dans le jeu : `assets/loading/fond.jpg` est l'image, `bateau.png` et `ile.png` viennent de `barres/sprites.js` ; la mer se dessine dans `src/ui/loading_sea.gd`.
