# Plantages et bogues

- Godot écrit un journal à chaque lancement dans `user://logs` (les cinq derniers), pile
  d'appels d'un plantage comprise. Sous Windows :
  `%APPDATA%\Godot\app_userdata\<nom du jeu>\logs`.
- `user://session.json` dit si le jeu s'est fermé normalement. Sinon, l'écran « Signaler un
  bogue » s'ouvre de lui-même au lancement suivant ; on peut le fermer sans rien faire.
- Options, « Signaler un bogue » : une description, puis un fichier texte dans
  `user://signalements`. **Le jeu n'envoie rien** : le joueur transmet le fichier.

| Pour changer | Fichier |
| --- | --- |
| Ce que contient un rapport, tailles, nettoyage | `src/report/bug_report.gd` |
| La partie en cours (île, mode, réseau) | `_bug_facts()` dans `src/main.gd` |
| L'écran | `src/ui/bug_panel.gd` |

Un rapport ne contient ni nom de session, ni dossier personnel, ni adresse réseau
(`scrub()`), ni nom de joueur, ni code d'invitation : ne pas en ajouter dans `_bug_facts()`
ni dans un message du journal. Limite : deux jeux ouverts en même temps, puis relancés, peuvent
faire croire à un plantage.
