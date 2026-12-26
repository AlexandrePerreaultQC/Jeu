# Crédits et licences

## Dans le dépôt

Aucun modèle 3D ni police externe. Les seules ressources externes sont les photos de matières
et les enregistrements sonores d'`assets/sounds/`, tous en CC0 (ci-dessous).
`assets/music/intro.ogg` sort de notre propre programme.

- **Formes et textures** : maillages construits par le code (`src/world/`, `src/view/`),
  matières et ciel par les shaders de `shaders/`.
- **Sons** : enregistrements CC0 et, pour le reste, synthèse par le code, voir `sons.md`.
- **Airs** : des listes de notes dans `src/audio/tunes.gd`, notées comme composées pour
  ce jeu ; voir `musique.md`.
- **Musique de la vidéo d'intro** (`assets/music/intro.ogg`) : composée pour ce jeu et
  calculée par `tools/music/compose_intro.py`, sans échantillon ni morceau existant.
- **Textes** (interface, paroles des habitants) : écrits pour ce jeu, par des agents pour
  l'essentiel, comme le reste du code.

## Outils et moteur

- **Godot Engine 4.8** (https://godotengine.org), licence MIT. Il n'est pas dans le dépôt,
  mais il est inclus dans le jeu exporté.
- Le texte à l'écran utilise la police par défaut du moteur, fournie par Godot sous sa
  propre licence (SIL Open Font License).
- Une version distribuée du jeu doit joindre les mentions de licence de Godot et de ses
  composants : https://godotengine.org/license et `Engine.get_license_info()`. Ce n'est pas
  encore fait dans le jeu.

## Modèles et textures

`assets/style/` et `assets/decor/` : modèles créés par code pour ce projet
(`tools/blender/`). Blender sert seulement d'outil. Les textures sont peintes par code, sauf
les huit ci-dessous.

### Photos de matières

`herbe_sol`, `terre`, `roche`, `pierre`, `bois`, `enduit`, `tuiles` et `ecorce`
(`assets/style/*.png`, `assets/decor/images/*.res`) sont préparées par `tools/blender/photos.py`
à partir de photos retouchées par nous.

- **Œuvre** : « 50 free textures 5 - with normalmaps », par **rubberduck**
- **Source** : https://opengameart.org/content/50-free-textures-5-with-normalmaps
- **Licence** : CC0 1.0 (domaine public), indiquée sur la page de la source, consultée le
  26 décembre 2026 : https://creativecommons.org/publicdomain/zero/1.0/
- **Photos utilisées** : 209, 217, 219, 220, 232, 233, 234 et 237

## Enregistrements sonores (`assets/sounds/`)

Licence de tous : **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/), relevée
sur la page de chaque paquet le 2026-12-26. Les fichiers du jeu sont des découpes et des
mélanges de ces originaux (`tools/sounds/build_sounds.py`). Aucun ne vient d'un jeu.

| Titre (auteur) | Page | Fichiers d'origine | Sons du jeu |
| --- | --- | --- | --- |
| 10 Impact/Shield Blocks (StarNinjas) | https://opengameart.org/content/10-impactshield-blocks | `impact.1.ogg`, `impact.10.ogg`, `impact.2.ogg`, `impact.3.ogg`, `impact.4.ogg`, `impact.5.ogg`, `impact.6.ogg`, `impact.7.ogg`, `impact.8.ogg`, `impact.9.ogg` | `arrow_stick`, `block`, `death`, `gates`, `guard_break`, `headshot`, `hit_arrow`, `hit_blade`, `hit_blunt`, `hit_confirm`, `hit_heavy`, `hit_mace`, `hoof_gallop`, `hoof_trot`, `hoof_walk`, `land`, `roll` |
| 100 CC0 metal and wood SFX (rubberduck) | https://opengameart.org/content/100-cc0-metal-and-wood-sfx | `lock_open_01.ogg`, `metal_hit_01.ogg`, `metal_hit_02.ogg`, `metal_hit_03.ogg`, `metal_hit_04.ogg`, `metal_sheet_01.ogg`, `metal_sheet_02.ogg`, `metal_slam_01.ogg`, `wood_breaking_01.ogg`, `wood_breaking_02.ogg`, `wood_cracking_01.ogg`, `wood_cracking_02.ogg`, `wood_cracking_03.ogg`, `wood_hit_01.ogg`, `wood_hit_02.ogg`, `wood_hit_03.ogg`, `wood_hit_04.ogg`, `wood_hit_05.ogg`, `wood_hit_06.ogg`, `wood_hit_07.ogg`, `wood_hit_08.ogg`, `wood_hit_09.ogg`, `wood_slam_01.ogg`, `wood_squeak_01.ogg`, `wood_squeak_02.ogg` | `arrow_stick`, `block`, `bow_draw`, `bow_release`, `chest_open`, `crossbow`, `gates`, `guard_break`, `hit_heavy`, `hit_mace`, `hoof_gallop`, `hoof_trot`, `hoof_walk`, `knight_clang` |
| 100 CC0 SFX #2 (rubberduck) | https://opengameart.org/content/100-cc0-sfx-2 | `sfx100v2_footstep_wet_01.ogg`, `sfx100v2_footstep_wet_02.ogg`, `sfx100v2_footstep_wet_03.ogg`, `sfx100v2_footstep_wood_01.ogg`, `sfx100v2_footstep_wood_02.ogg`, `sfx100v2_footstep_wood_03.ogg`, `sfx100v2_footstep_wood_04.ogg` | `step_water`, `step_wood` |
| Ambient Bird Sounds (isaiah658) | https://opengameart.org/content/ambient-bird-sounds | `birds-isaiah658_0.ogg` | `birds` |
| Battle Sound Effects (Ogrebane, artisticdude) | https://opengameart.org/content/battle-sound-effects | `Bow.wav` | `arrow_stick`, `bow_release`, `crossbow` |
| Beach Ocean Waves (jasinski (découpe : qubodup)) | https://opengameart.org/content/beach-ocean-waves | `wave_01_cc0-18363__jasinski__alkaibeach.flac`, `wave_02_cc0-18363__jasinski__alkaibeach.flac`, `wave_03_cc0-18363__jasinski__alkaibeach.flac`, `wave_04_cc0-18363__jasinski__alkaibeach.flac` | `sea` |
| Bear Growls (U.S. Fish & Wildlife Service (dépôt : AntumDeluge)) | https://opengameart.org/content/bear-growls | `bear_01.ogg`, `bear_02.ogg` | `bear_cry`, `troll_roar` |
| Blacksmith's Hammer (VishwaJai) | https://opengameart.org/content/blacksmiths-hammer | `blacksmithhammer.wav` | `forge` |
| Boar (fvcalderan) | https://opengameart.org/content/boar-0 | `boar_0.ogg` | `boar_cry` |
| coin sounds (syncopika) | https://opengameart.org/content/coin-sounds | `coinsounds011015_0.ogg` | `trade` |
| Crickets Ambient Noise - loopable (Wolfgang_) | https://opengameart.org/content/crickets-ambient-noise-loopable | `crickets_1.mp3` | `crickets` |
| Dog Snarl Grunt Grumble (qubodup) | https://opengameart.org/content/dog-snarl-grunt-grumble | `dog-growl.flac`, `dog-grumble.flac`, `dog-snarl.flac` | `wolf_cry` |
| Fantasy Sound Effects (Tinysized SFX) (Vehicle) | https://opengameart.org/content/fantasy-sound-effects-tinysized-sfx | `bottle-glass-uncork-01.wav`, `cloth-pouch-shake-01.wav`, `cloth-pouch-shake-02.wav`, `coins-shake-01.wav`, `metal-hammer-hit-01.wav`, `metal-hammer-hit-02.wav`, `wood-twigs-break-01.wav`, `wood-twigs-break-02.wav` | `headshot`, `heal_done`, `hit_mace`, `pickup`, `trade` |
| Fantasy Weapons and Apparel SFX Library (Vehicle) | https://opengameart.org/content/fantasy-weapons-and-apparel-sfx-library | `boots-leather-jump-01.wav`, `boots-leather-jump-03.wav`, `boots-leather-step-01.wav`, `boots-leather-step-02.wav`, `boots-leather-step-03.wav`, `boots-leather-step-04.wav`, `quiver-leather-squeeze-03.wav`, `quiver-leather-squeeze-07.wav`, `sword-knife-clash-01.wav`, `sword-knife-clash-03.wav`, `sword-knife-clash-04.wav`, `sword-knife-clash-05.wav`, `sword-knife-clash-06.wav`, `sword-knife-clash-09.wav`, `sword-knife-clash-12.wav`, `sword-knife-clash-17.wav`, `sword-knife-clash-21.wav`, `sword-knife-clash-25.wav`, `sword-knife-clash-30.wav`, `sword-knife-clash-35.wav` | `bow_draw`, `headshot`, `hit_blade`, `hit_blunt`, `hoof_gallop`, `hoof_trot`, `hoof_walk`, `knight_clang`, `land`, `parry`, `roll`, `step_earth` |
| Fantozzi's Footsteps (Grass/Sand & Stone) (Fantozzi (découpe : qubodup)) | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone | `Fantozzi-SandL1.flac`, `Fantozzi-SandL2.flac`, `Fantozzi-SandR1.flac`, `Fantozzi-SandR2.flac`, `Fantozzi-StoneL1.flac`, `Fantozzi-StoneL2.flac`, `Fantozzi-StoneR1.flac`, `Fantozzi-StoneR2.flac` | `step_earth`, `step_grass`, `step_stone` |
| Large Wings Flap (AntumDeluge (d'après dave.des)) | https://opengameart.org/content/large-wings-flap | `wings_flap_large.ogg` | `wings` |
| Male Grunt/Yelling sounds (HaelDB) | https://opengameart.org/content/male-gruntyelling-sounds | `1yell3.wav`, `1yell5.wav`, `1yell8.wav`, `2yell2.wav`, `2yell5.wav`, `3grunt1.wav`, `3grunt2.wav`, `3grunt4.wav`, `3grunt5.wav` | `alarm`, `death`, `hurt` |
| Park ambiences (Thimras) | https://opengameart.org/content/park-ambiences | `park_ambience_wind.wav` | `wind` |
| Rain (loopable) (Ylmir) | https://opengameart.org/content/rain-loopable | `1.ogg` | `rain` |
| Ripping Into Meat (Eldritch Grim) | https://opengameart.org/content/ripping-into-meat | `rippingintomeat_0.mp3` | `headshot`, `hit_arrow`, `hit_blade`, `hit_heavy` |
| RPG Sound Pack (artisticdude) | https://opengameart.org/content/rpg-sound-pack | `cloth-heavy.wav`, `cloth.wav`, `ogre1.wav`, `ogre2.wav` | `heal`, `heal_done`, `roll`, `troll_roar` |
| Swishes Sound Pack (artisticdude) | https://opengameart.org/content/swishes-sound-pack | `swish-1.wav`, `swish-10.wav`, `swish-11.wav`, `swish-13.wav`, `swish-2.wav`, `swish-3.wav`, `swish-4.wav`, `swish-5.wav`, `swish-6.wav`, `swish-7.wav`, `swish-8.wav`, `swish-9.wav` | `bow_release`, `swing_heavy`, `swing_light`, `swing_medium`, `swing_thrust` |
| Water Splash and sand footsteps (Peludo) | https://opengameart.org/content/water-splash-and-sand-footsteps | `sand_footsteps_0.mp3`, `splash2_0.wav` | `step_sand`, `step_water` |

## Ajouter une ressource

Seulement des ressources libres de droits : noter ici le fichier, son auteur, sa source et
sa licence.
