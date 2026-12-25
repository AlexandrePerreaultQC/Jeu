# Taverne, musicien et luth

Chaque haute ville (niveau 3) a une taverne : enseigne au luth, chope sur la porte, comptoir,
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
| Un air (ajouter un air = ajouter une entrée) | `TUNES` dans `src/audio/tunes.gd` |
| Timbre des cordes, niveau, résonance | constantes de `src/audio/music_library.gd` |
| Volume, nombre d'airs à la fois, étouffement par les murs | `src/audio/music_sounds.gd` |
| Portée du luth, ouïe des bots | `MUSIC_RANGE`, `MUSIC_BOT_HEARING` (`src/game/rules.gd`) |
| Une autre arme-instrument | entrée de `WEAPONS` avec `"instrument": true`, `speed` et `damage` à 0 |
| Le musicien et les habitués (vie, calme, butin, tenue) | `musician`, `patron` (`creature_catalog.gd`) |
| La taverne (taille, meubles, estrade, équipe) | `tavern` dans `VARIANTS` (`home_catalog.gd`) : `stage`, `crew` |
| Quelle maison devient taverne | `TIERS[3].convert` (`island_generator.gd`) |
| Répliques de taverne | `src/dialogue/lines.gd` |

## Fonctionnement

- La simulation ne connaît que le numéro de l'air (`Fighter.tune`, -1 : silence) ; `src/game/music.gd`
  démarre et arrête. Un bot ne prend jamais un instrument pour une arme : il le lâche s'il en a un.
  Un bot sans chef va voir un joueur qu'il entend jouer.
- Réseau : `air` (numéro) et `air_t` (début) accompagnent un joueur ou un habitant seulement
  pendant qu'il joue. Aucun message nouveau du client : le clic d'attaque ordinaire suffit, et le
  serveur décide. `PROTOCOL` vaut 6.
- Son : synthèse de cordes pincées (Karplus-Strong), calculée dans un fil à part à la première
  écoute. Chaque client reprend l'air au bon endroit d'après `air_t`.

## La taverne sur l'île

Elle n'est pas posée en plus : une fois la haute ville bâtie, un de ses manoirs en L (ou, à
défaut, sa grande demeure) devient la taverne, sans dépasser son emprise. Le reste de l'île ne
bouge pas. Une haute ville peut donc n'avoir qu'un manoir en L au lieu de deux.

## Vérification

`tests/music_test.gd`. Images : `tools/capture_tavern.gd`. Les airs sont originaux, composés
pour ce jeu. Leur justesse, leur niveau et leurs raccords de boucle ont été mesurés ; leur
beauté et leur timbre restent à juger à l'oreille.

## La vidéo d'intro

`assets/music/intro.ogg` est un vrai morceau d'orchestre (cuivres, chœur, cordes, tambours),
trop lourd pour être fabriqué au démarrage : `python3 tools/music/compose_intro.py
assets/music/intro.ogg` le refait en moins d'une minute. Mélodies, accords, tambours et force de
chaque partie sont en haut du fichier. Les plans de `src/intro/film.gd` se coupent sur ses parties.
