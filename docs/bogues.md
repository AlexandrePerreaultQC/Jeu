# Plantages et bogues

- Godot écrit un journal à chaque lancement dans `user://logs` (les cinq derniers), pile
  d'appels d'un plantage comprise. Sous Windows :
  `%APPDATA%\Godot\app_userdata\<nom du jeu>\logs`.
- `user://session.json` dit si le jeu s'est fermé normalement. Sinon, l'écran « Signaler un
  bogue » s'ouvre de lui-même au lancement suivant ; on peut le fermer sans rien faire.
- Options, « Signaler un bogue » : une description, puis un fichier texte dans
  `user://signalements`. Le joueur relit le rapport entier, puis « Envoyer » le transmet au
  relais. **Rien ne part sans ce bouton.**
- **Éteint pour l'instant** : `RELAY_URL` est vide dans `src/report/bug_sender.gd`. Le bouton
  n'existe alors pas et le joueur transmet le fichier lui-même.

| Pour changer | Fichier |
| --- | --- |
| Ce que contient un rapport, tailles, nettoyage | `src/report/bug_report.gd` |
| La partie en cours (île, mode, réseau) | `_bug_facts()` dans `src/main.gd` |
| L'écran | `src/ui/bug_panel.gd` |
| L'adresse, la taille et les délais d'envoi | `src/report/bug_sender.gd` |
| Le relais et ses limites | `tools/relais-bogues/` |

Un rapport ne contient ni nom de session, ni dossier personnel, ni adresse réseau
(`scrub()`), ni nom de joueur, ni code d'invitation : ne pas en ajouter dans `_bug_facts()`
ni dans un message du journal. Limite : deux jeux ouverts en même temps, puis relancés, peuvent
faire croire à un plantage.

## Le relais

`tools/relais-bogues/relais.mjs` (Cloudflare Workers) reçoit le texte et en fait une fiche dans
un dépôt GitHub **privé**, que nous lisons. La clé GitHub reste chez lui : dans le jeu, n'importe
qui pourrait la prendre. Il refuse ce qui ne ressemble pas à un rapport, les textes trop longs
et les envois trop fréquents, et ne garde pas l'adresse du joueur. Essai :
`node tools/relais-bogues/essai.mjs`.

Pour l'allumer, avec l'accord d'Alexandre :

1. Un dépôt GitHub privé pour les fiches, et une clé GitHub « fine-grained » limitée à ce dépôt,
   avec le seul droit « Issues : read and write ». Ne jamais l'écrire dans ce dépôt ni dans un message.
2. Un compte Cloudflare. Mettre le nom du dépôt privé dans `wrangler.toml` (sans le commiter).
3. Dans `tools/relais-bogues` : `npx wrangler login`, `npx wrangler secret put CLE_GITHUB`, puis
   `npx wrangler deploy` (wrangler 4.36 ou plus). Vérifier que les limiteurs sont acceptés par le
   palier gratuit : la documentation ne le dit pas.
4. Mettre l'adresse obtenue dans `RELAY_URL`, envoyer un vrai rapport, puis livrer.
