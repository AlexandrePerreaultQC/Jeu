# Contrôle avant livraison

Un robot de contrôle sans IA : il ne coûte aucun crédit. **Aucune version n'est publiée sans un rapport VERT de son
commit exact** (`controle/dernier.txt`).

## Sur le PC d'Alexandre
`C:\Dev\jeu\Controle.bat` juge la dernière version de la branche de livraison (ou `Controle.bat <commit>`), la compare
à la dernière version passée au vert et ouvre le rapport. Ne pas jouer pendant ce temps : la fluidité est mesurée.

**Deux formes** (choix d'Alexandre, 31 déc. 2026) :
- **Court**, pendant le travail : `ControleCourt.bat [commit]` — les essais des bogues signalés, les photos et la
  fluidité. Verdict dans `controle/dernier-court.txt` ; il n'autorise jamais à publier et ne change pas la référence.
- **Complet**, seulement juste avant de publier : `Controle.bat <commit>`, les quatre étapes ci-dessous.

1. Les essais du jeu (`tools/test.sh complet`, avec le bash de Git) ; les bogues signalés ont leur propre section.
   La vitesse des 20 parties chronométrées est jugée contre la version d'avant, mesurée juste après
   (choix d'Alexandre, 31 déc. 2026) ; leurs règles de jeu restent vérifiées. `test.sh` garde ses limites fixes.
2. Des parties de bots (`tools/hunt.gd`).
3. Des photos aux mêmes endroits dans les deux versions (`tools/capture_beauty.gd`), avec les points blancs.
4. Le temps de chaque image, les deux versions l'une après l'autre sur la même carte graphique.

- **VERT** : publiable. La version devient la référence.
- **ROUGE** : un essai, une partie, les points blancs ou la fluidité. Corriger ; rien n'approuve un rouge.
- **À REGARDER** : seules des images ont changé. Si c'est voulu, `Approuver.bat`.

`--sans=essais,parties,photos` sert à mettre l'outil au point : un contrôle partiel est toujours rouge.

## Ajouter une vérification
Un bogue signalé : écrire son essai, l'ajouter à `tools/test.sh`, puis une ligne dans `REPORTED` de
`tools/controle/reglages.gd`. Un lieu à photographier : `SHOTS`. Les seuils sont au même endroit.

## Ce qu'il ne voit pas
Le son, la sensation de jeu, Windows chez un autre joueur, et un défaut déjà présent dans la version de référence.
