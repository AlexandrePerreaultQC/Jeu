# Taverne, musicien et luth

Chaque haute ville (niveau 3) et chaque hameau qui touche la plage a une taverne : enseigne au luth, chope sur la porte, comptoir,
tables, tonneaux et estrade. Un musicien y joue devant deux habitués. Si on le menace ou qu'on
frappe près de lui, la musique s'arrête net et il va se réfugier au fond ; elle reprend après un
moment de calme. L'attaquer est un crime comme pour tout habitant. Tué, il laisse son luth.

Le luth prend une case d'arme : on le ramasse, le jette et le tient comme une arme, mais il ne
frappe, ne bloque et ne pare pas. Clic gauche : jouer ou arrêter. Tant qu'on joue, on ne court
pas, on ne s'accroupit pas, on n'est plus caché, et la musique s'entend à 85 m. Un coup reçu
l'arrête.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Un air (ajouter un air = une entrée, et son enregistrement) | `TUNES` dans `src/audio/tunes.gd`, `TUNE_FILES` dans `music_catalog.gd` |
| Musique d'une situation (morceaux, volume, fondu) | `MOODS` dans `src/audio/music_catalog.gd` |
| Volume général de la musique, durée d'un combat, distances | constantes de `music_catalog.gd` |
| Timbre des cordes, niveau, résonance | constantes de `src/audio/music_library.gd` |
| Volume, nombre d'airs à la fois, étouffement par les murs | `src/audio/music_sounds.gd` |
| Portée du luth, ouïe des bots | `MUSIC_RANGE`, `MUSIC_BOT_HEARING` (`src/game/rules.gd`) |
| Une autre arme-instrument | entrée de `WEAPONS` avec `"instrument": true`, `speed` et `damage` à 0 |
| Le musicien et les habitués (vie, calme, butin, tenue) | `musician`, `patron` (`creature_catalog.gd`) |
| La taverne (taille, meubles, estrade, équipe) | `tavern` dans `VARIANTS` (`home_catalog.gd`) : `stage`, `crew` |
| Quelle maison devient taverne | `TIERS[3].convert`, et `TIERS[1].shore` au rivage (`island_generator.gd`) |
| Répliques de taverne | `src/dialogue/lines.gd` |

## Fonctionnement

- La simulation ne connaît que le numéro de l'air (`Fighter.tune`, -1 : silence) ; `src/game/music.gd`
  démarre et arrête. Un bot ne prend jamais un instrument pour une arme : il le lâche s'il en a un.
  Un bot sans chef va voir un joueur qu'il entend jouer.
- Réseau : `air` (numéro) et `air_t` (début) accompagnent un joueur ou un habitant seulement
  pendant qu'il joue. Aucun message nouveau du client : le clic d'attaque ordinaire suffit, et le
  serveur décide. `PROTOCOL` vaut 6.
- Son : un enregistrement (`assets/music/`) ; s'il manque, synthèse de cordes pincées
  (Karplus-Strong), calculée dans un fil à part. Chaque client reprend l'air au bon endroit
  d'après `air_t`. Le musicien change d'air après `loops` durées de `tunes.gd`.

## La musique d'accompagnement

`src/audio/music_director.gd` choisit la situation et fond un morceau dans le suivant. Volume :
curseur « Musique » (écran Son).

| Situation | Fichier(s) `assets/music/` |
| --- | --- |
| Menu, choix de la plage | `menu` |
| Exploration de jour | `day_meadow` puis `day_harvest` |
| Nuit | `night` |
| Combat (9 s après le dernier coup) | `combat_1`, `combat_2`, à tour de rôle |
| Combat contre un boss (à 32 m) | sa musique (ci-dessous), sinon `boss` |
| Combat contre le dragon (à 60 m) | sa musique, sinon `dragon` |
| Portes du château ouvertes | `final` |
| Victoire, défaite ou mort (une fois) | `victory`, `defeat` |

Chaque boss a son morceau (`BOSS_TRACKS`, `music_catalog.gd`) : `boss_troll`, `boss_sorcerer`,
`boss_cursed_knight`, `boss_magma_golem`, `boss_mist_dragon`, `boss_lord`. Un boss ajouté sans
entrée garde la musique générique. Elle part quand ce boss a une cible (clé `fight` de ses
informations réseau, `population.gd` et `dragon_quest.gd`) : endormi ou tranquille, rien ne le
trahit. Elle tient encore `BOSS_HOLD` (4 s) s'il lâche un instant sa cible. Pour les refaire depuis
les sources : `python3 tools/music/build_boss.py <dossier des sources>` (découpes, fondu de
boucle, -18 LUFS).

Près d'un musicien ou d'un luth (30 m), elle se tait, sauf en combat.

## La taverne sur l'île

Elle n'est pas posée en plus : une fois la haute ville bâtie, un de ses manoirs en L (ou, à
défaut, sa grande demeure) devient la taverne, sans dépasser son emprise. Le reste de l'île ne
bouge pas. Une haute ville peut donc n'avoir qu'un manoir en L au lieu de deux.

Un hameau (niveau 1) qui touche la plage a la sienne parmi ses sept maisons : « Le Ventre de la
baleine » (planche 104.3), ligne `shore` de `TIERS`. Les deux villages côtiers ont leur grande salle.

## Vérification

`tests/music_test.gd`. Images : `tools/capture_tavern.gd`. Les enregistrements sont en CC0
(`credits.md`), égalisés à -18 LUFS (airs : -17) ; les airs de synthèse ne servent que de
repli. Choix des morceaux et raccords restent à juger à l'oreille.

## La vidéo d'intro

`assets/music/intro.ogg`, choisie par Alexandre le 27 décembre 2026, est « A Legend Will Rise »
(CC0, `credits.md`), montée pour que ses temps forts tombent sur le premier combat (13,33 s) et le
titre (43,2 s) de `src/intro/film.gd`. La vidéo se joue au lancement (`src/intro/opening.gd`) ; elle
se passe d'une touche, se coupe dans les options, et `-- --sans-intro` la saute.
C'est un film tourné d'avance, `assets/intro/intro.ogv` (images et bruitages, sans musique ni textes) :
le retourner avec `tools/filmer_intro.sh` quand `film.gd` ou les graphismes changent (environ une heure).
