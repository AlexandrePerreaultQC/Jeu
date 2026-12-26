# Mise à jour automatique

À l'écran de départ, le jeu exporté lit `annonce.json` sur le site. Si une version plus
récente y est annoncée et bien signée, il la propose ; au oui du joueur, il la télécharge,
la vérifie, remplace son propre fichier et redémarre. Sans réseau, rien ne se passe.
« Plus tard » laisse jouer seul ; pour jouer en ligne, la mise à jour est redemandée
(`_must_update()` dans `src/main.gd`).

**Allumée depuis la version 0.2.1** (la 0.2.0 regardait une autre adresse et ne doit pas être
publiée) : `FEED_URL` (https://brume-nordique.github.io/) et
`PUBLIC_KEY` sont dans `src/update/update_rules.gd`. Sans annonce en ligne, rien n'est proposé.

Le site et les programmes sont dans un dépôt à part, `brume-nordique/brume-nordique.github.io`,
publié tel quel par GitHub Pages. Le programme y porte le nom fixe `BattleRoyale-Windows.zip`,
à la racine, à côté de `annonce.json`. Il n'est pas dans les « Releases » : elles affichent le
compte de la personne qui publie. Aucun nom de personne dans ce dépôt, auteur des commits compris.

## Sécurité

- L'annonce est signée (RSA, SHA-256). Un site ou un compte GitHub piraté ne peut donc pas
  faire installer autre chose : il faudrait aussi la clé privée.
- **La clé privée ne va jamais dans le dépôt**, qui est public. Perdue, les joueurs devront
  télécharger à la main la version qui contient la nouvelle clé.
- L'annonce donne la taille et l'empreinte du fichier ; un écart, et rien n'est changé.
- Jamais de retour à une version plus ancienne, jamais d'adresse autre que https.

## Mac et Linux

Le site offre aussi `BattleRoyale-Mac.zip` (préréglage « Mac », Intel et Apple, signature ad hoc
seulement : macOS demande une autorisation) et `BattleRoyale-Linux.zip` (préréglage « Linux »).
L'annonce ne contient que Windows : sur Mac et Linux, la nouvelle version se reprend sur le site.
Fabriquer les trois depuis le même commit, sinon les joueurs ne peuvent pas jouer ensemble.

## Publier une version

1. Augmenter `config/version` dans `project.godot`, exporter, mettre `BattleRoyale.exe` dans
   un zip.
2. `tools/sign_release.gd` (mode d'emploi en tête) écrit `annonce.json` et `annonce.json.sig`.
3. Mettre le zip en ligne d'abord, puis les deux fichiers.

Le remplacement renomme le programme en marche en `.ancien`, puis met le nouveau à sa place ;
`.ancien` est effacé au lancement suivant. Le jeu redémarre aussitôt : ses données sont dans
le même fichier que lui. **À essayer sous un vrai Windows avant la première publication**
(l'essai automatique tourne sous Linux). Sur Mac, à faire à la main depuis le site.
