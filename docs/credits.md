# Crédits et licences

## Dans le dépôt

Aucun modèle 3D externe. Les ressources externes sont les photos de matières et les
enregistrements sonores d'`assets/sounds/`, tous en CC0 (ci-dessous), et la police de
l'affichage en jeu : Barlow Condensed (`assets/fonts/`, © The Barlow Project Authors,
https://github.com/jpt/barlow, SIL Open Font License 1.1, texte dans
`assets/fonts/LICENSE-barlow.txt`).
Les musiques sont en CC0 (« Musiques », ci-dessous).

- **Formes et textures** : maillages construits par le code (`src/world/`, `src/view/`),
  matières et ciel par les shaders de `shaders/`.
- **Sons** : enregistrements CC0 et, pour le reste, synthèse par le code, voir `sons.md`.
- **Airs de repli** : des listes de notes dans `src/audio/tunes.gd`, composées pour ce jeu,
  jouées seulement si un enregistrement manque ; voir `musique.md`.
- **Musique de la vidéo d'intro** (`assets/music/intro.ogg`) : « A Legend Will Rise (Orchestral) »
  de codemanu, CC0 1.0 (licence relevée le 27 décembre 2026),
  https://opengameart.org/content/a-legend-will-rise-orchestral ; coupée et calée sur les plans.
- **Logo Brume Nordique** (`assets/logo/`) : dessin original fait pour le studio, sans modèle
  existant.
- **Textes** (interface, paroles des habitants) : écrits pour ce jeu, par des agents pour
  l'essentiel, comme le reste du code.

## Outils et moteur

- **Godot Engine 4.8** (https://godotengine.org), licence MIT. Il n'est pas dans le dépôt,
  mais il est inclus dans le jeu exporté.
- Le texte des menus utilise la police par défaut du moteur, fournie par Godot sous sa
  propre licence (SIL Open Font License).
- Une version distribuée du jeu doit joindre les mentions de licence de Godot et de ses
  composants : https://godotengine.org/license et `Engine.get_license_info()`. Ce n'est pas
  encore fait dans le jeu.

## Modèles et textures

`assets/style/` et `assets/decor/` : modèles créés par code pour ce projet
(`tools/blender/`). Blender sert seulement d'outil. Les textures sont peintes par code, sauf
les sept ci-dessous.

### Page de chargement

`assets/loading/` : image et dessins créés par code pour ce projet, avec nos modèles
(`tools/concepts/ia/intro_styles/`, `large.py` et `barres/`).

### Photos de matières

`herbe_sol`, `terre`, `roche`, `pierre`, `bois`, `enduit` et `tuiles`
(`assets/style/*.png`, `assets/decor/images/*.res`) sont préparées par `tools/blender/photos.py`
à partir de photos retouchées par nous.

- **Œuvre** : « 50 free textures 5 - with normalmaps », par **rubberduck**
- **Source** : https://opengameart.org/content/50-free-textures-5-with-normalmaps
- **Licence** : CC0 1.0 (domaine public), indiquée sur la page de la source, consultée le
  26 décembre 2026 : https://creativecommons.org/publicdomain/zero/1.0/
- **Photos utilisées** : 209, 217, 219, 220, 232, 233 et 237

## Enregistrements sonores (`assets/sounds/`)

Licence de tous : **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/), relevée
sur la page de chaque paquet le 2026-12-26 (sons des pouvoirs : le 2026-12-27 ; rafales et voix des dragons : le 2026-12-29). Les fichiers du jeu sont des découpes et des
mélanges de ces originaux (`tools/sounds/build_sounds.py`). Aucun ne vient d'un jeu.

| Titre (auteur) | Page | Fichiers d'origine | Sons du jeu |
| --- | --- | --- | --- |
| 10 Impact/Shield Blocks (StarNinjas) | https://opengameart.org/content/10-impactshield-blocks | `impact.1.ogg`, `impact.10.ogg`, `impact.2.ogg`, `impact.3.ogg`, `impact.4.ogg`, `impact.5.ogg`, `impact.6.ogg`, `impact.7.ogg`, `impact.8.ogg`, `impact.9.ogg` | `arrow_stick`, `aurora_death`, `block`, `death`, `dragon_bite`, `dragon_stomp`, `dragon_tail`, `frost_death`, `gate_doors`, `golem_roar`, `guard_break`, `headshot`, `hill_death`, `hit_arrow`, `hit_blade`, `hit_blunt`, `hit_confirm`, `hit_heavy`, `hit_mace`, `hoof_gallop`, `hoof_trot`, `hoof_walk`, `knight_clang`, `land`, `parry`, `roll` |
| 100 CC0 metal and wood SFX (rubberduck) | https://opengameart.org/content/100-cc0-metal-and-wood-sfx | `lock_open_01.ogg`, `metal_hit_01.ogg`, `metal_hit_02.ogg`, `metal_hit_03.ogg`, `metal_hit_04.ogg`, `metal_sheet_01.ogg`, `metal_sheet_02.ogg`, `metal_slam_01.ogg`, `wood_breaking_01.ogg`, `wood_breaking_02.ogg`, `wood_hit_01.ogg`, `wood_hit_02.ogg`, `wood_hit_03.ogg`, `wood_hit_04.ogg`, `wood_hit_05.ogg`, `wood_hit_06.ogg`, `wood_hit_07.ogg`, `wood_hit_08.ogg`, `wood_slam_01.ogg`, `wood_squeak_01.ogg`, `wood_squeak_02.ogg` | `arrow_stick`, `block`, `bow_draw`, `bow_release`, `chest_open`, `crossbow`, `gate_doors`, `guard_break` |
| 100 CC0 SFX #2 (rubberduck) | https://opengameart.org/content/100-cc0-sfx-2 | `sfx100v2_footstep_wet_01.ogg`, `sfx100v2_footstep_wet_02.ogg`, `sfx100v2_footstep_wet_03.ogg`, `sfx100v2_footstep_wood_01.ogg`, `sfx100v2_footstep_wood_02.ogg`, `sfx100v2_footstep_wood_03.ogg`, `sfx100v2_footstep_wood_04.ogg` | `step_water`, `step_wood` |
| 100 CC0 SFX (rubberduck) | https://opengameart.org/content/100-cc0-sfx | `dishes_01.ogg`, `dishes_03.ogg`, `explosion.ogg`, `gong_01.ogg`, `gong_02.ogg`, `wooden_02.ogg` | `bell`, `dragon_stomp`, `echo_wrong`, `fire_boom`, `gates`, `golem_roar`, `village` |
| 51 UI sound effects (Kenney) | https://opengameart.org/content/51-ui-sound-effects-buttons-switches-and-clicks | `click1.wav`, `click3.wav`, `rollover2.wav`, `rollover4.wav` | `click`, `hover` |
| 80 CC0 creature SFX (rubberduck) | https://opengameart.org/content/80-cc0-creature-sfx | `barking_01.ogg`, `barking_02.ogg`, `grunt_02.ogg`, `scream_01.ogg` | `boar_cry`, `deer_cry` |
| 80 CC0 creture SFX #2 (rubberduck) | https://opengameart.org/content/80-cc0-creture-sfx-2 | `human_02.ogg`, `human_03.ogg`, `human_05.ogg`, `human_06.ogg`, `human_07.ogg`, `roar_04.ogg`, `roar_05.ogg`, `roar_06.ogg` | `spell_roar`, `talk`, `village` |
| 80 CC0 RPG SFX (rubberduck) | https://opengameart.org/content/80-cc0-rpg-sfx | `item_wood_01.ogg`, `item_wood_02.ogg`, `spell_fire_03.ogg`, `spell_fire_04.ogg`, `stones_01.ogg`, `stones_02.ogg`, `stones_03.ogg`, `stones_04.ogg` | `aurora_death`, `dragon_stomp`, `dragon_tail`, `echo_wrong`, `fire_boom`, `frost_death`, `golem_roar`, `hill_cry`, `hill_death`, `hill_hurt`, `hill_might`, `hill_roar`, `hill_word`, `ping`, `spell_roar` |
| Ambient Bird Sounds (isaiah658) | https://opengameart.org/content/ambient-bird-sounds | `birds-isaiah658_0.ogg` | `birds` |
| Battle Sound Effects (Ogrebane, artisticdude) | https://opengameart.org/content/battle-sound-effects | `Bow.wav` | `arrow_stick`, `bow_release`, `crossbow` |
| Beach Ocean Waves (jasinski (découpe : qubodup)) | https://opengameart.org/content/beach-ocean-waves | `wave_01_cc0-18363__jasinski__alkaibeach.flac`, `wave_02_cc0-18363__jasinski__alkaibeach.flac`, `wave_03_cc0-18363__jasinski__alkaibeach.flac`, `wave_04_cc0-18363__jasinski__alkaibeach.flac` | `sea` |
| Bear Growls (U.S. Fish & Wildlife Service (dépôt : AntumDeluge)) | https://opengameart.org/content/bear-growls | `bear_01.ogg`, `bear_02.flac`, `bear_02.ogg` | `bear_cry`, `frost_cry`, `frost_hurt`, `frost_roar`, `frost_word`, `troll_roar` |
| Bell dings/chimes (PWL) | https://opengameart.org/content/bell-dingschimes | `bell_ding2.wav`, `bell_ding3.wav` | `bell`, `echo_chime`, `ping` |
| Big scary troll sounds (Darsycho) | https://opengameart.org/content/big-scary-troll-sounds | `troll-roars_0.ogg` | `aurora_cry`, `aurora_hurt`, `aurora_might`, `aurora_roar`, `aurora_word`, `echo_wrong`, `frost_roar`, `hill_roar`, `troll_roar` |
| Blacksmith's Hammer (VishwaJai) | https://opengameart.org/content/blacksmiths-hammer | `blacksmithhammer.wav` | `forge` |
| Boar (fvcalderan) | https://opengameart.org/content/boar-0 | `boar_0.ogg` | `boar_cry` |
| Breathing Tired (mikeask) | https://opengameart.org/content/breathing-tired | `breathing tired.wav` | `boss_pant`, `tired` |
| Camel Groan (craigsmith (extrait : AntumDeluge)) | https://opengameart.org/content/camel-groan | `camel_01.flac`, `camel_02.flac` | `aurora_cry`, `aurora_death`, `aurora_hurt`, `aurora_might`, `aurora_roar`, `aurora_word`, `frost_cry`, `frost_death`, `frost_hurt`, `frost_might`, `frost_roar`, `frost_word`, `hill_cry`, `hill_death`, `hill_hurt`, `hill_might`, `hill_roar`, `hill_word` |
| CC0 Deep Monster Roar (trazzz123) | https://opengameart.org/content/cc0-deep-monster-roar | `monster_roar.wav` | `dragon_breath`, `frost_cry`, `frost_death`, `frost_might`, `frost_roar`, `golem_roar`, `hill_cry`, `hill_death`, `hill_might`, `hill_roar` |
| coin sounds (syncopika) | https://opengameart.org/content/coin-sounds | `coinsounds011015_0.ogg` | `trade` |
| Crickets Ambient Noise - loopable (Wolfgang_) | https://opengameart.org/content/crickets-ambient-noise-loopable | `crickets_1.mp3` | `crickets` |
| Deep Bone Crack/Break SFX (Zane Little Music) | https://opengameart.org/content/deep-bone-crackbreak-sfx | `Deep Break 1.wav`, `Deep Break 10.wav`, `Deep Break 2.wav`, `Deep Break 3.wav`, `Deep Break 4.wav`, `Deep Break 5.wav`, `Deep Break 6.wav`, `Deep Break 7.wav`, `Deep Break 8.wav`, `Deep Break 9.wav` | `dragon_bite`, `egg_crack`, `hit_blunt`, `hit_heavy`, `hit_mace`, `ice_crack`, `knight_clang` |
| Dog Snarl Grunt Grumble (qubodup) | https://opengameart.org/content/dog-snarl-grunt-grumble | `dog-growl.flac`, `dog-grumble.flac`, `dog-snarl.flac` | `wolf_cry` |
| Dragon Flap (VishwaJai) | https://opengameart.org/content/dragon-flap-0 | `dragonflap.wav` | `dragon_wings` |
| Dripping water loop (qubodup) | https://opengameart.org/content/dripping-water-loop | `atmosbasement.mp3_.flac` | `drip` |
| Fantasy Sound Effects (Tinysized SFX) (Vehicle) | https://opengameart.org/content/fantasy-sound-effects-tinysized-sfx | `bottle-glass-uncork-01.wav`, `cloth-pouch-shake-01.wav`, `cloth-pouch-shake-02.wav`, `coins-shake-01.wav`, `metal-hammer-hit-01.wav`, `metal-hammer-hit-02.wav`, `wood-twigs-break-01.wav`, `wood-twigs-break-02.wav` | `headshot`, `heal_done`, `pickup`, `trade` |
| Fantasy Weapons and Apparel SFX Library (Vehicle) | https://opengameart.org/content/fantasy-weapons-and-apparel-sfx-library | `boots-leather-jump-01.wav`, `boots-leather-jump-03.wav`, `boots-leather-step-01.wav`, `boots-leather-step-02.wav`, `boots-leather-step-03.wav`, `boots-leather-step-04.wav`, `quiver-leather-squeeze-03.wav`, `quiver-leather-squeeze-07.wav`, `sword-knife-clash-01.wav`, `sword-knife-clash-03.wav`, `sword-knife-clash-04.wav`, `sword-knife-clash-05.wav`, `sword-knife-clash-06.wav`, `sword-knife-clash-09.wav`, `sword-knife-clash-12.wav`, `sword-knife-clash-17.wav`, `sword-knife-clash-21.wav`, `sword-knife-clash-25.wav`, `sword-knife-clash-30.wav`, `sword-knife-clash-35.wav` | `bow_draw`, `hit_blade`, `land`, `roll`, `step_earth` |
| Fantozzi's Footsteps (Grass/Sand & Stone) (Fantozzi (découpe : qubodup)) | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone | `Fantozzi-SandL1.flac`, `Fantozzi-SandL2.flac`, `Fantozzi-SandR1.flac`, `Fantozzi-SandR2.flac`, `Fantozzi-StoneL1.flac`, `Fantozzi-StoneL2.flac`, `Fantozzi-StoneR1.flac`, `Fantozzi-StoneR2.flac` | `hoof_gallop`, `hoof_trot`, `hoof_walk`, `step_earth`, `step_grass`, `step_stone` |
| Fireball (Julien Matthey (dépôt : diligentcircle)) | https://opengameart.org/content/fireball-1 | `fireball.wav` | `fire_cast`, `fire_throw` |
| Fireplace Sound loop (PagDev) | https://opengameart.org/content/fireplace-sound-loop | `fire.wav` | `fire`, `fire_boom`, `fire_cast` |
| Ghost breath (qubodup) | https://opengameart.org/content/ghost-breath | `ghostbreath.flac` | `dragon_breath`, `mist`, `spell_roar` |
| Gorilla Sounds (AntumDeluge) | https://opengameart.org/content/gorilla-sounds | `gorilla_roar.flac`, `gorilla_snarl_01.flac`, `gorilla_snarl_03.flac`, `gorilla_snarl_04.flac` | `aurora_hurt`, `aurora_roar`, `dragon_bite`, `frost_cry`, `frost_hurt`, `frost_might`, `frost_roar`, `frost_word`, `hill_hurt`, `troll_roar` |
| Heartbeat (single sound) (Independent.nu, déposé par qubodup) | https://opengameart.org/content/heartbeat-single-sound | `heartbeat.mp3_.flac` | `heartbeat` |
| Ice breaking/shattering (IgnasD) | https://opengameart.org/content/ice-breakingshattering | `LedasLuzta.ogg`, `LedasLuzta2.ogg`, `LedasLuzta33.ogg`, `LedasLuzta4.ogg`, `LedasLuzta5.ogg` | `dragon_stomp`, `egg_crack`, `ice_crack` |
| Ice spells (bart) | https://opengameart.org/content/ice-spells | `coldsnap.wav` | `dragon_breath`, `ice_crack` |
| Large Wings Flap (AntumDeluge (d'après dave.des)) | https://opengameart.org/content/large-wings-flap | `wings_flap_large.ogg` | `dragon_wings`, `sprint`, `wings` |
| Male Grunt/Yelling sounds (HaelDB) | https://opengameart.org/content/male-gruntyelling-sounds | `1yell3.wav`, `1yell5.wav`, `1yell8.wav`, `2yell2.wav`, `2yell5.wav`, `3grunt1.wav`, `3grunt2.wav`, `3grunt4.wav`, `3grunt5.wav`, `3yell1.wav`, `3yell2.wav`, `3yell9.wav`, `yell4.wav` | `alarm`, `aurora_cry`, `aurora_death`, `aurora_hurt`, `aurora_might`, `aurora_roar`, `aurora_word`, `death`, `frost_cry`, `frost_death`, `frost_hurt`, `frost_might`, `frost_roar`, `frost_word`, `hill_cry`, `hill_death`, `hill_hurt`, `hill_might`, `hill_roar`, `hill_word`, `hurt`, `knight_clang` |
| Medieval Sound Effects: Weapon Impacts (StillNorthMedia / FreeFirearmsSFX) | https://opengameart.org/content/medieval-sound-effects-weapon-impacts | `Axe Spear Haft on Haft.wav`, `Mace Axe Blade and Haft.wav`, `Mace Spear Haft.wav`, `Sabre Norse Sword Blade on Blade.wav` | `block`, `guard_break`, `headshot`, `hit_mace`, `knight_clang`, `parry` |
| Monster Sound Pack, Volume 1 (Ogrebane) | https://opengameart.org/content/monster-sound-pack-volume-1 | `Monster-2.wav`, `Monster-5.wav`, `Monster-6.wav`, `Monster-7.wav`, `Monster-8.wav` | `dragon_bite` |
| Park ambiences (Thimras) | https://opengameart.org/content/park-ambiences | `park_ambience_wind.wav` | `wind` |
| Rain (loopable) (Ylmir) | https://opengameart.org/content/rain-loopable | `1.ogg` | `rain` |
| Ripping Into Meat (Eldritch Grim) | https://opengameart.org/content/ripping-into-meat | `rippingintomeat_0.mp3` | `headshot`, `hit_arrow`, `hit_blade`, `hit_blunt`, `hit_heavy`, `hit_mace` |
| RPG Sound Pack (artisticdude) | https://opengameart.org/content/rpg-sound-pack | `cloth-heavy.wav`, `cloth.wav`, `ogre1.wav`, `ogre2.wav` | `dash`, `heal`, `heal_done`, `leap`, `roll` |
| SSE Library: AIR (USC Cinema, Sunset Editorial) | https://archive.org/details/SSE_Library_AIR | `AIRBrst_Steam or fire extinguisher blasts_CS_USC.flac` | `dash`, `power_gain` |
| SSE Library: EXPLOSIONS (USC Cinema, Sunset Editorial) | https://archive.org/details/SSE_Library_EXPLOSIONS | `EXPLMisc_Black powder explosion; slow; 3 versions_CHS_USC.flac`, `EXPLReal_Explosion with falling debris_CS_USC.flac`, `EXPLReal_Napalm bomb explosion_CS_USC.flac` | `fire_boom`, `fire_cast` |
| SSE Library: FIRE (USC Cinema, Sunset Editorial) | https://archive.org/details/SSE_Library_FIRE | `FIREWhsh_Flare whoosh_CS_USC.flac` | `fire_throw` |
| SSE Library: SWOOSHES (USC Cinema, Sunset Editorial) | https://archive.org/details/SSE_Library_SWOOSHES | `SWSH_Processed swishes_CS_USC.flac` | `dash`, `fire_throw`, `leap`, `sprint` |
| SSE Library: WIND (USC Cinema, Sunset Editorial) | https://archive.org/details/SSE_Library_WIND | `WINDDsgn_Stormy wind made from overlapping sped up_CS_USC.flac`, `WINDTonl_Spooky singing ghost wind_CS_USC.flac` | `altar_hum`, `dash`, `power_gain`, `prayer`, `sprint` |
| Storm Arwen (2022) (Tsorthan Grove) | https://opengameart.org/content/storm-arwen-2022 | `storm_arwen_2022.flac` | `gust`, `howl` |
| Swishes Sound Pack (artisticdude) | https://opengameart.org/content/swishes-sound-pack | `swish-1.wav`, `swish-10.wav`, `swish-11.wav`, `swish-13.wav`, `swish-2.wav`, `swish-3.wav`, `swish-4.wav`, `swish-5.wav`, `swish-6.wav`, `swish-7.wav`, `swish-8.wav`, `swish-9.wav` | `bow_release`, `dragon_tail`, `dragon_wings`, `swing_heavy`, `swing_light`, `swing_medium`, `swing_thrust` |
| The Designer's Choice UCS Collection - BELLS (Nicholas A. Judy) | https://archive.org/details/Designers-Choice-Collection-Bells | `BELLGong-CU_Soft Crash_The Designers Choice_GNRL1.flac`, `BELLMisc-Blue Snowball Microphone, CU_Meditation Chime, Ring_Nicholas Judy_TDC.flac` | `altar_hum`, `power_gain`, `prayer` |
| T-Rex calls (CaveboyTup) | https://opengameart.org/content/t-rex-calls | `t-rex_calls.mp3` | `hill_roar` |
| Their Coming (generic horn sound) (StumpyStrust) | https://opengameart.org/content/their-coming-generic-horn-sound | `theircoming3_0.ogg`, `theircoming_0.ogg` | `horn` |
| Voice Clip Pack - Male Adventurer RPG (wolfwoot (Brandon Song)) | https://opengameart.org/content/voice-clip-pack-male-adventurer-rpg | `attack3.wav`, `attack6.wav`, `hurt0.wav`, `hurt2.wav`, `hurt5.wav`, `hurt7.wav`, `jump0.wav` | `talk`, `village` |
| Water Splash and sand footsteps (Peludo) | https://opengameart.org/content/water-splash-and-sand-footsteps | `sand_footsteps_0.mp3`, `splash2_0.wav` | `step_sand`, `step_water` |
| wind whoosh loop (SketchMan3) | https://opengameart.org/content/wind-whoosh-loop | `wind woosh loop.ogg` | `dragon_breath`, `mist` |

## Musiques (`assets/music/`)

Licence de toutes : **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/), relevée sur
la page de chaque morceau sur opengameart.org le 2026-12-26. Aucune ne vient d'un jeu commercial.
Coupées, raccordées en boucle, égalisées et converties en Ogg Vorbis.

| Titre (auteur) | Page | Fichier d'origine | Dans le jeu |
| --- | --- | --- | --- |
| Vikings at Shore, de « Viking Tales » (Eldritch Grim) | https://opengameart.org/content/viking-tales | `vikings_at_shore.wav` | `menu.ogg` (relevée le 2026-12-27) |
| GrassLands Theme (DST) | https://opengameart.org/content/grasslands-theme | `DST-GrassLands.mp3` | `day_meadow.ogg` |
| Medieval: Harvest Season (RandomMind) | https://opengameart.org/content/medieval-harvest-season | `harvestseason.wav` | `day_harvest.ogg` |
| Fantasy: Rising Moon (RandomMind) | https://opengameart.org/content/fantasy-rising-moon | `Rising_Moon_0.mp3` | `night.ogg` |
| Medieval: Battle (RandomMind) | https://opengameart.org/content/medieval-battle | `battle_1.wav` | `combat_1.ogg` |
| Battle Theme A (cynicmusic) | https://opengameart.org/content/battle-theme-a | `battleThemeA.mp3` | `combat_2.ogg` |
| Determined Pursuit (epic orchestra loop) (Emma_MA) | https://opengameart.org/content/determined-pursuit-epic-orchestra-loop | `determined_pursuit_loop.wav` | `boss.ogg` |
| Orchestral Battle Theme (QaziJamJam) (Emma_MA) | https://opengameart.org/content/qazijamjam-orchestral-battle-theme | `QaziJamJam.wav` | `dragon.ogg` |
| The Final Battle (skrjablin) | https://opengameart.org/content/the-final-battle | `the_final_battle.ogg` | `final.ogg` |
| Medieval: Victory Theme (RandomMind) | https://opengameart.org/content/medieval-victory-theme | `victory.wav` | `victory.ogg` |
| Medieval: Defeat Theme (RandomMind) | https://opengameart.org/content/medieval-defeat-theme | `defeat.wav` | `defeat.ogg` |
| Medieval: The Old Tower Inn (RandomMind) | https://opengameart.org/content/medieval-the-old-tower-inn | `Loop_The_Old_Tower_Inn.wav` | `tavern_inn.ogg` |
| Medieval: Minstrel Dance (RandomMind) | https://opengameart.org/content/medieval-minstrel-dance | `Loop_Minstrel_Dance_0.wav` | `tavern_dance.ogg` |
| If my Complaints Could Passions Move (John Dowland, 1597) (Of Far Different Nature) | https://opengameart.org/content/historic-renaissance-music-from-1597-if-my-complaints-could-passions-move-by-john-dowland | `… Move_0.mp3` | `tavern_lament.ogg` |
| Medieval: Market Day (RandomMind) | https://opengameart.org/content/medieval-market-day | `Loop_Market_Day.wav` | `tavern_market.ogg` |
| Medieval: The Bard's Tale (RandomMind) | https://opengameart.org/content/medieval-the-bards-tale | `Loop_The_Bards_Tale.wav` | `lute_bard.ogg` |
| Medieval: Rejoicing (RandomMind) | https://opengameart.org/content/medieval-rejoicing | `Loop_Rejoicing.wav` | `lute_rejoicing.ogg` |
| Medieval: King's Feast (RandomMind) | https://opengameart.org/content/medieval-kings-feast | `Loop_Kings_Feast_0.wav` | `lute_feast.ogg` |

Les six musiques de boss ci-dessous : CC0 1.0, relevée sur chaque page le 2026-12-27.

| Titre (auteur) | Page | Fichier d'origine | Dans le jeu |
| --- | --- | --- | --- |
| The Sad Battle (Eldritch Grim) | https://opengameart.org/content/the-sad-battle | `the_sad_battle.wav` | `boss_troll.ogg` |
| Zodik - Deep Choir (Zodik) | https://opengameart.org/content/zodik-deep-choir | `zodik_-_deep_choir.mp3` | `boss_sorcerer.ogg` |
| Evil Approach (nene) | https://opengameart.org/content/evil-approach | `Evil Approach.wav` | `boss_cursed_knight.ogg` |
| Boss Battle Theme (CleytonKauffman) | https://opengameart.org/content/boss-battle-theme | `CleytonRX - Battle RPG Theme Var_0.ogg` | `boss_magma_golem.ogg` |
| Fall of Nightmares [Epic, Orchestral] (nene) | https://opengameart.org/content/fall-of-nightmares-epic-orchestral | `Fall of Nightmares [orchestral]_mastered.wav` | `boss_mist_dragon.ogg` |
| Boss Battle Music (SubspaceAudio, Juhani Junkala) | https://opengameart.org/content/boss-battle-music | `Juhani Junkala - Epic Boss Battle [Seamlessly Looping].wav` | `boss_lord.ogg` |

## Ajouter une ressource

Seulement des ressources libres de droits : noter ici le fichier, son auteur, sa source et
sa licence.
