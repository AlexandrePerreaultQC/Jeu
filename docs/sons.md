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
- Substituts : le chevreuil est un aboiement, la cloche un gong et un tintement graves, le
  cor un effet de cor de cinéma.

## Les boss en plusieurs versions

Chaque version a ses cris (`ANIMAL_SOUNDS`) et ses pas (`BOSS_SOUNDS`) ; ses attaques à elle
prennent des sons déjà au catalogue (`MOVE_SOUNDS`). Aucun n'a encore été écouté par un humain.
Toutes gardent la musique choisie par Alexandre pour ce boss (`BOSS_TRACKS`).

## Les dragons

Cri d'arrivée et rugissements : `DRAGON_SOUNDS`. Blessure et mort : `ANIMAL_SOUNDS`. Souffle,
morsure, queue, retombées : `MOVE_SOUNDS` (joués quand le coup porte). Battements d'ailes
en vol : `WINGBEATS`.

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

Les grandes annonces du HUD sonnent par `EVENTS.banner` (cor), sauf l'ouverture des portes
qui a son propre son ; le HUD ne joue aucun son lui-même.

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
