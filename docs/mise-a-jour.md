# Mise à jour automatique

Le jeu exporté lit `annonce.json` sur le site au lancement, puis toutes les 10 minutes. Sans
réseau, rien ne se passe. Il y a deux sortes de mises à jour.

- **Données seules (le cas normal)** : un pack `.pck` (environ 65 Mo, dont 37 pour la vidéo d'intro aujourd'hui), pris
  d'office en arrière-plan, rangé sous `user://maj`. Rien n'est touché à côté du programme.
  Appliqué par un redémarrage de quelques secondes : tout de suite à l'écran de départ, sinon
  à la fin de la partie (hors ligne : en lançant la suivante ; serveur de recherche : de
  retour à l'accueil, avec le même serveur et le même groupe). Dans la salle d'un hôte, on
  attend d'en être sorti : redémarrer l'hôte changerait son code.
- **Programme entier** : quand la version de Godot ou `config/program` change. Proposé à
  l'écran de départ, avec le oui du joueur, comme avant : il remplace son fichier et
  redémarre. « Plus tard » laisse jouer seul ; en ligne, il est redemandé.

## Le démarreur

`src/boot/boot.gd` (scène principale) monte le pack avant tout, sans aucun `preload`. À chaque
lancement il revérifie signature, version, programme visé, taille et SHA-256. Il ne prend
jamais un pack plus ancien que le programme. Un pack dont le démarrage n'est pas confirmé
(`main.gd`, après quelques images, ou une fermeture normale) deux fois de suite est abandonné :
retour à la version de base. Un pack qui ne se monte pas, ou dont `version.gd` ne dit pas la
version annoncée, est écarté au premier essai. Une version écartée n'est plus reprise
(`user://maj/mauvais`) ; publier la suivante. Avec deux fenêtres ouvertes, la seconde ne compte
pas le démarrage de la première comme un échec et n'efface pas son pack.

Un pack ne change ni le démarreur, ni la clé, ni les réglages de `project.godot` (lus avant
le montage). Le serveur de recherche prend le même pack, sans couper ses parties
([serveur.md](serveur.md)) ; son démarreur est `src/boot/server_boot.gd`.

Le groupe retrouvé : le client redemande son code avec `back` ; si le groupe a disparu avec
ses membres, le serveur le recrée sous le même code (ce code manqué compte comme un faux).
Le premier revenu en devient le chef. Un serveur plus ancien : un nouveau groupe est créé.

**Allumée depuis la version 0.2.1** (la 0.2.0 regardait une autre adresse et ne doit pas être
publiée) : l'annonce est sur https://brume-nordique.github.io/.
`FEED_URL` est dans `src/update/update_rules.gd`, la clé publique dans `src/boot/boot.gd`. Sans annonce en ligne, rien n'est proposé.

Le site est dans un dépôt à part, `brume-nordique/brume-nordique.github.io`, publié tel quel par
GitHub Pages (branche `main`) : la page, `annonce.json` et sa signature. Depuis la 0.7.0, les
programmes sont dans les « Releases » de ce dépôt (2 Go par fichier, au lieu de 105 Mo dans le
dépôt). Aucun nom de personne dans ce dépôt, auteur des commits compris : une Release affiche le
compte qui la publie, donc seul le robot de GitHub en publie, jamais une personne. Le script est
`.github/workflows/publier.yml`, sur la branche `claude/project-thread-u3jjpm` de ce dépôt.
Contenu des deux zips Windows : voir « Deux emballages pour Windows ».

## Sécurité

- L'annonce est signée (RSA, SHA-256). Un site ou un compte GitHub piraté ne peut donc pas
  faire installer autre chose : il faudrait aussi la clé privée.
- **La clé privée ne va jamais dans le dépôt**, qui est public. Perdue, les joueurs devront
  télécharger à la main la version qui contient la nouvelle clé.
- L'annonce donne la taille et l'empreinte du fichier ; un écart, et rien n'est changé.
- Jamais de retour à une version plus ancienne, jamais d'adresse autre que https.

## Deux emballages pour Windows

- **« Windows separe »** (`build/separe/`) : `BattleRoyale-Windows.zip`, pour le bouton du site et les essais. `BattleRoyale.exe`
  est le programme officiel de Godot, tel quel (sans notre icône), et le jeu est à côté dans
  `BattleRoyale.pck`. Les antivirus signalent à tort plus facilement un programme inconnu et modifié.
  Les deux fichiers vont dans le même zip et doivent rester ensemble.
- **« Windows »** : `BattleRoyale-Windows-maj.zip`, un seul fichier, pour l'annonce (`--package` de
  `tools/sign_release.gd`, qui refuse l'autre), car le remplacement du programme n'extrait que
  `BattleRoyale.exe`. Le jeu contenu dans l'exe passe avant un `.pck` resté à côté. Un joueur qui a
  les deux fichiers repasse donc à l'exe modifié le jour où le programme entier change.

Les deux portent la même version et prennent le même pack de données : `config/program` ne
change pas pour cela.

## Mac et Linux

Le site offre aussi un zip par puce de Mac, pour rester sous la limite de taille de GitHub :
`BattleRoyale-Mac-Apple.zip` (préréglage « Mac Apple ») et `BattleRoyale-Mac-Intel.zip`
(préréglage « Mac Intel »), signature ad hoc seulement : macOS demande une
autorisation. Et `BattleRoyale-Linux.zip` (préréglage « Linux »).
L'annonce ne contient que Windows : sur Mac et Linux, la nouvelle version se reprend sur le site.
Fabriquer tous les zips depuis le même commit, sinon les joueurs ne peuvent pas jouer ensemble.

## Publier une version

1. Augmenter `config/version` dans `project.godot` **et** `VERSION` dans
   `src/update/version.gd`. Si Godot, `project.godot` (autre que la version),
   `export_presets.cfg` ou `src/boot/` ont changé, augmenter aussi `config/program`.
2. Exporter les deux emballages Windows, chacun dans son zip, et le pack :
   `godot --headless --export-pack Windows build/donnees-X.Y.Z.pck`.
3. `tools/sign_release.gd` (mode d'emploi en tête) écrit `annonce.json` et `annonce.json.sig`.
   `--data` ajoute le pack, après avoir vérifié qu'il contient le jeu à cette version ; les clients 0.4.0 l'ignorent et prennent le programme entier,
   une dernière fois, ce qui les fait passer à ce système. Le programme doit donc toujours
   être en ligne, à la même version.
4. Mettre en ligne les zips (et le pack) d'abord : sur la branche du script, les zips en morceaux de
   moins de 100 Mo dans `morceaux/`, `empreintes.txt` (sha256sum), `version.txt`, et `brouillon` dans
   `etat.txt`. Pousser, lire dans le journal l'auteur et les empreintes, puis `public`.
5. Ensuite seulement, dans `main` : `annonce.json`, sa signature et la page. L'adresse de l'annonce
   est `…/releases/download/vX.Y.Z/BattleRoyale-Windows-maj.zip`.

Le remplacement du programme renomme le fichier en marche en `.ancien`, puis met le nouveau à
sa place ; `.ancien` est effacé au lancement suivant. Si le nouveau ne démarre pas, ou s'arrête sur une
erreur dans les 3 premières secondes (`LAUNCH_WATCH`), l'ancien reprend sa place et le jeu reste ouvert. **À essayer sous un vrai Windows avant
la première publication**, les deux sortes (essais faits sous Linux). Sur Mac, à faire à la
main depuis le site.
