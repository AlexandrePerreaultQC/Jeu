# Mise à jour automatique

À l'écran de départ, le jeu exporté lit `annonce.json` sur le site. Si une version plus
récente y est annoncée et bien signée, il la propose ; au oui du joueur, il la télécharge,
la vérifie, remplace son propre fichier et redémarre. Sans réseau, rien ne se passe.
« Plus tard » laisse jouer seul ; pour jouer en ligne, la mise à jour est redemandée
(`_must_update()` dans `src/main.gd`).

**Allumée depuis la version 0.2.0** : `FEED_URL` (page GitHub du projet, dossier `docs/`) et
`PUBLIC_KEY` sont dans `src/update/update_rules.gd`. Sans annonce en ligne, rien n'est proposé.

Le site est `docs/index.html` : GitHub Pages publie le dossier `docs/`. Les programmes sont dans
les « Releases » du dépôt, sous le nom fixe `BattleRoyale-Windows.zip`.

## Sécurité

- L'annonce est signée (RSA, SHA-256). Un site ou un compte GitHub piraté ne peut donc pas
  faire installer autre chose : il faudrait aussi la clé privée.
- **La clé privée ne va jamais dans le dépôt**, qui est public. Perdue, les joueurs devront
  télécharger à la main la version qui contient la nouvelle clé.
- L'annonce donne la taille et l'empreinte du fichier ; un écart, et rien n'est changé.
- Jamais de retour à une version plus ancienne, jamais d'adresse autre que https.

## Publier une version

1. Augmenter `config/version` dans `project.godot`, exporter, mettre `BattleRoyale.exe` dans
   un zip.
2. `tools/sign_release.gd` (mode d'emploi en tête) écrit `annonce.json` et `annonce.json.sig`.
3. Mettre le zip en ligne d'abord, puis les deux fichiers.

Le remplacement renomme le programme en marche en `.ancien`, puis met le nouveau à sa place ;
`.ancien` est effacé au lancement suivant. Le jeu redémarre aussitôt : ses données sont dans
le même fichier que lui. **À essayer sous un vrai Windows avant la première publication**
(l'essai automatique tourne sous Linux). Sur Mac, à faire à la main depuis le site.
