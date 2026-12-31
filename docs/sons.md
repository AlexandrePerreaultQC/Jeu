# Sons et ambiance

La plupart des sons sont des **enregistrements CC0** (`assets/sounds/`, sources dans
`credits.md`) ; les autres sont fabriqués par le code au lancement. Le serveur et la
simulation n'en savent rien. La musique du luth a son propre fabricant : voir `musique.md`.

## Enregistrements et repli

- `assets/sounds/<nom>_<variante>.wav` (mono, 22 050 Hz, 16 bits) remplace la recette du
  même nom. Fichier absent : la synthèse de `SOUNDS` / `LOOPS` prend sa place.
- La durée (`len`), le volume, la portée et les variantes restent dans le catalogue ; un
  fichier doit durer exactement `len`.
- Les `.import` à côté (versionnés) disent `importer="wav"`, `compress/mode=2` : Godot les
  importe en QOA, et seul le son importé part à l'export (chargé par `load()`).
  Exception : `hit_mace_0` reste en 16 bits (`compress/mode=0`), le QOA y créait une crête.
- Refaire les fichiers : `python3 -I tools/sounds/build_sounds.py --src=DOSSIER`
  (ffmpeg et numpy ; découpes, mélanges et hauteurs y sont en données, sources en tête).
  `--only=pouvoirs` ne refait que cette famille (`PARTS`).
- Reste synthétique : le hennissement (`neigh`) : aucun enregistrement CC0 trouvé.
- La voix des habitants (`talk`) est faite de voyelles tirées de cris et de grognements,
  sans aucun mot, ramenées à une hauteur commune ; la hauteur et le débit de chacun
  s'ajoutent à la lecture (`paroles.md`).
- La grosse cloche du château (`gates`) sonne quatre coups à l'ouverture des portes, depuis le donjon : plein volume jusqu'à environ 230 m, puis de plus en plus faible, encore audible de toute l'île. Ses partiels sont calculés (`keep_bell`, `--only=chateau`), le choc vient d'un gong CC0. Aucun message à l'écran ne l'accompagne. Près d'une porte du château (moins de 70 m), on entend en plus les vantaux grincer (`gate_doors`).
- Substituts : le chevreuil est un aboiement, la cloche un gong et un tintement graves, le
  cor un effet de cor de cinéma.

## Les boss en plusieurs versions

Chaque version a ses cris (`ANIMAL_SOUNDS`) et ses pas (`BOSS_SOUNDS`) ; ses attaques à elle
prennent des sons déjà au catalogue (`MOVE_SOUNDS`). Aucun n'a encore été écouté par un humain.
Toutes gardent la musique choisie par Alexandre pour ce boss (`BOSS_TRACKS`).

## Les dragons

Souffle, morsure, queue, retombées : `MOVE_SOUNDS` (joués quand le coup porte). Battements
d'ailes en vol : `WINGBEATS`. Énigme, porte et œuf : `DRAGON_SOUNDS`. Leurs voix :

## La langue des dragons

Alexandre, le 29 décembre 2026 : « Pouvez-vous ajouter des cris style Elder Scrolls sans les
copier. » On n'en garde que l'idée : la parole d'un dragon est une arme. Rien d'autre n'en vient,
ni les mots, ni les trois syllabes détachées, ni les sons. Ici, chaque dragon a sa voix et trois
mots à lui, longs et d'un seul élan, le premier précédé d'un chant de gorge. Aucun des neuf n'est sur la
page des cris de Skyrim (https://thuum.org/learn/practice/shouts.php, lue le 29 décembre).

| Dragon | Il s'éveille (`cry`) | Ses souffles (`word`) | Sa plus grande attaque (`might`) |
| --- | --- | --- | --- |
| Vieux Roi des glaces (`frost_…`), rauque et usé | « Vhoraskan » : l'hiver se souvient | « Ivernor » : gèle | « Krandevôr » : à genoux |
| Dragon des aurores (`aurora_…`), chante à deux voix | « Élounaï » : que le ciel s'allume | « Loumaïné » : lumière, viens | « Nouïvalé » : que la nuit tombe |
| Dormeur sous la colline (`hill_…`), une voix de roche | « Mougrondan » : qui m'a réveillé ? | « Gravandour » : deviens pierre | « Tombargon » : dors sous la colline |

- `DRAGON_VOICES` : qui dit quoi, à quel moment, et le mot écrit à l'écran (`SAID` dans `hud.gd`).
- Il crie dès l'annonce de l'attaque (`"shout"` dans `MOVE_SOUNDS`) : qui connaît le mot sait ce
  qui vient. Donner un mot à une attaque : y ajouter `"shout": "word"` ; l'essai « dragon » vérifie
  qu'il a le temps de le dire et que ceux qu'elle vise l'entendent.
- Rugissements (`roar`, pendant le combat et en quittant le sol), blessure et mort sont sans mots. Il crie une chose à la
  fois : un mot coupe son rugissement (`_shout` dans `game_sounds.gd`).
- Fabrication : `tools/sounds/dragon_tongue.py` (`build_sounds.py --only=dragons`, moins d'une minute). De
  vrais cris d'homme ralentis et un chameau donnent la gorge ; le code y redessine, son par
  son, les résonances d'une gueule de géant. Un mot s'écrit comme il se dit (`"v:.14 ô:.55 r:.30…"` :
  son, durée, force). Nouveau mot : une entrée dans `WORDS`, une dans `SOUNDS` et une dans `DRAGON_VOICES`.
  Le chercher d'abord en ligne : « Harvandôr », le premier choix du Vieux Roi, ressemblait trop à l'Arvandor de Donjons et
  Dragons.
- Leur gueule s'ouvre et se referme avec chaque son : `src/audio/dragon_lips.gd`, fabriqué avec les voix, que
  suit `SHOUT` (`src/view/dragon_motion.gd`).
- Pas encore écouté par un humain. Un logiciel de reconnaissance (anglais, donc sans r roulé ni
  « an », « on ») retrouve le bon mot parmi 41 du premier coup dans la voix du Dragon des aurores et
  dans « Ivernor » ; les autres mots des deux voix graves se devinent moins bien.

## Les pouvoirs et les autels

Vent, étoffe, flammes et explosion de cinéma, gongs et bols frappés doucement ; pas de coup de
métal sec. L'autel éveillé souffle une note grave (`altar_hum`, toutes les `ALTAR.every`
secondes). Pendant la prière (`prayer`), chaque pierre qui s'allume sonne depuis l'autel sur sa
note de `ALTAR.notes` (`_ring_stones` dans `game_sounds.gd`) ; interrompue, elle s'arrête. Le
pouvoir reçu a son accord (`power_gain`). La boule de feu a trois sons : l'incantation
(`fire_cast`), le lancer (`fire_throw`), l'explosion (`fire_boom`).

## Les rafales de la montée du dragon

Deux boucles tirées d'une vraie tempête, dosées à chaque image par `DragonWind.heard()` : `gust`,
le souffle, et `howl`, le hurlement qui monte quand une rafale se lève (`WIND.rise` secondes avant
qu'elle emporte) et prévient donc qui lui tourne le dos. Derrière une colonne, tout baisse
(`WIND.hear_lee`). Réglages : `WIND` (`dragon_catalog.gd`), `LOOPS` ; recette : `climb()`
(`build_sounds.py`, `--only=montee`). Pas encore écouté par un humain.

## Boss et chocs d'armes

Recettes dans `bosses()` (`build_sounds.py`) : cris de gorille, chameau, ours et troll
(peu ralentis, pour ne pas sonner étouffé ou creux), chocs de haches, masses et sabres
réels et filtrés. Pas de tôle ni de tintement long (« boîte de conserve »).

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Un son : timbre, volume, portée, variations, priorité, nombre à la fois | son entrée dans `SOUNDS` (`src/audio/sound_catalog.gd`) |
| Une ambiance | son entrée dans `LOOPS`, même fichier |
| Élan, tir et impact d'une arme | `WEAPON_SOUNDS` |
| Cris des bêtes | `ANIMAL_SOUNDS` |
| Quel son pour quel événement | `EVENTS` |
| Notes et cadence des autels | `ALTAR` |
| Sons de pas par sol, cadence, discrétion | `STEP_SURFACES`, `STEPS`, `CROUCH_QUIET` |
| Allures des sabots | `GAITS` |
| Quand et jusqu'où on entend les ambiances (dont les feux) | `AMBIENCE` |
| Nombre de lecteurs | `VOICES`, `UI_VOICES` |
| Ce qu'est le sol à un endroit | `src/audio/surface.gd` ; dans un bâtiment, `floor` dans `HOMES` (`src/world/home_catalog.gd`) |
| Volumes de départ | `SLIDERS` dans `src/audio/sound_settings.gd` |

Les grandes annonces du HUD sonnent par `EVENTS.banner` (cor). L'ouverture des portes n'a pas d'annonce : la cloche du château
sonne à sa place. Le HUD ne joue aucun son lui-même.

La voix des habitants (`talk`, une variante par syllabe) se règle à part : voir `paroles.md`.

Les autres fichiers : `synth.gd` (les briques), `sound_library.gd` (fabrication dans un fil
à part), `sound_player.gd` (lecteurs), `game_sounds.gd` (signaux du client), `ambient_sounds.gd`
(boucles), `sound_system.gd` (le tout, branché par `main.gd`), `src/ui/sound_panel.gd`.

## Ajouter un son

1. Une entrée dans `SOUNDS` :

```gdscript
"horn": {"volume": -8.0, "range": 60.0, "pitch": 0.05, "variants": 2, "priority": 2, "limit": 2,
		"len": 1.0, "layers": [{"src": "saw", "f": [200.0, 220.0], "lp": 900.0, "a": 0.1, "r": 0.3}]},
```

2. Le nommer là où il sert (`EVENTS`, `WEAPON_SOUNDS`...). Un événement nouveau demande
   en plus une ligne dans `game_sounds.gd`.

Pour un enregistrement à la place : une entrée dans `build_sounds.py`, et son niveau dans
`tools/sounds/levels.json`.

Une couche part d'un bruit (`noise`) ou d'une onde (`sine`, `saw`, `square`, `tri`), passe
par les filtres (`lp`, `hp`, résonances `bp`), puis une enveloppe (attaque `a`, décroissance
`d`, relâche `r`, ou cloche `bell`). `times`, `every`, `jitter` et `spread` la répètent. Le
détail est en tête de `synth.gd`.

Écouter et mesurer : `godot --headless --path . -s tools/export_sounds.gd -- --out=captures/sons`.

## Ce qu'on entend

- Seulement ce que le client voit : un numéro absent de l'instantané est muet (la mort est
  la seule annonce qui admet un disparu depuis moins d'une demi-seconde).
- Accroupi : pas à 3 m au plus et très faibles ; caché immobile : rien. La course porte
  plus loin que la marche.
- On entend depuis son personnage ; mort, depuis la caméra.
- Un mur, un rempart ou une porte close entre la source et moi étouffe un peu le son (`WALL`),
  jugé une fois à son départ sur la géométrie de l'île que le client a déjà : le serveur
  n'envoie rien de plus. Le relief et le décor ne comptent pas.
- Ce qui m'arrive (mes pas, mes coups, mes soins) sort sans position.

## Cavernes

Des gouttes (`drip`, six enregistrements avec leurs échos) tombent à intervalles
irréguliers autour de l'auditeur, sous la roche (`cave_drips.gd`, réglage `DRIPS`) ; le
vent, les oiseaux et la mer y sont étouffés (`AMBIENCE.cave`). La pénombre et les torches
des parois : `src/view/cave_settings.gd` (places des torches de la caverne du troll :
`lair_catalog.gd`).

## Retour au tireur

- Tête : `headshot` (claquement sec, choc grave, tintement de métal), entendu à toute
  distance par celui qui tire et par celui qui reçoit.
- Corps au-delà de `CONFIRM.from` mètres : `hit_confirm`, un « toc » mat, pour moi seul.
- Rien de plus n'est envoyé : les mêmes annonces « hurt » que le marqueur du HUD.

## Parti pris

Du réaliste : de vrais enregistrements d'abord. En synthèse, des matières (bruit filtré, transitoires, résonances `bp` du bois, du cuir, du métal), des
graves, pas de bips, de carrés purs ni de petites mélodies. `drive` sature doucement une
couche. La hauteur varie un peu à chaque lecture (`pitch`).

## Réglage

Au menu de départ, « O · Son » : volumes général, effets et ambiance (bus `Master`, `Effets`,
`Ambiance`) et coupure du son, gardés dans `user://sound.json` (écrit au relâchement d'un curseur ou à
la fermeture). **K** coupe et rétablit le son à tout moment (`MUTE_KEY` dans
`sound_settings.gd`) ; la touche est au même endroit en AZERTY et en QWERTY.

Deux sons sur ce qui m'arrive (sans position) : le choc en retombant d'un saut (`land`,
réglage `LANDING`) et le cœur qui bat sous 30 PV (`heartbeat`, réglage `LOW_HEALTH`).
