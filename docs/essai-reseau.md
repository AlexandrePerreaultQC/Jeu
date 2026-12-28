# Essai du réseau avec des joueurs automatiques

Le jeu livré peut jouer tout seul : sans affichage, chaque joueur automatique se connecte au
serveur dédié ([serveur.md](serveur.md)) comme un vrai joueur (même protocole, chiffrement,
recherche de partie), se déplace, ramasse, attaque, rentre hors de la brume, et recommence.

## Lancer

Copier `tools/Jouer-bots.bat` (Windows) ou `tools/Jouer-bots.sh` (Linux) à côté de
`BattleRoyale.exe` / `BattleRoyale.x86_64`, puis double-cliquer. Il demande le nombre de
joueurs (Entrée : 8) et l'adresse (Entrée : celle déjà utilisée par le jeu sur ce PC, ou
`adresse_serveur.txt`). En argument : `Jouer-bots.bat 50 hôte:7777 "--parties=2"` (guillemets
sous Windows) ou `./Jouer-bots.sh 50 hôte:7777 --parties=2`.

Arrêt : touche A (Windows) ou Ctrl+C (Linux). Fermer la fenêtre Windows arrête aussi, en moins
d'une minute. Le bilan s'affiche toutes les 10 s et reste dans `bilan-bots.txt`, à côté du jeu.

## Plus de 8 depuis un PC ou une box

Par défaut le serveur accepte 8 connexions d'une même adresse (tous les PC d'une box comptent
pour une). Pour un essai à 50, son propriétaire le relance ainsi, puis revient au démarrage
normal :

```
./BattleRoyaleServeur.x86_64 -- --par-adresse=50
```

Sous Windows, ajouter `-- --par-adresse=50` à la fin de la « Cible » d'un raccourci. De 1 à 64 ;
au-delà de 8, les quotas de connexions par minute (40) et de messages (240/s) d'une adresse
grandissent d'autant. **Avec le pare-feu de [serveur.md](serveur.md)**, sa règle `connlimit` (48)
bloque avant 50 : mettre `--connlimit-above 128` (les liaisons fermées comptent encore un moment)
et, pour la règle de débit, `--hashlimit-above 4000/second --hashlimit-burst 8000`.

Un seul processus du jeu suffit : essayé avec 50 sur une machine Linux (serveur à côté),
environ un tiers d'un cœur et 300 Mo, aucune position refusée, aucune coupure, en 5 minutes.
Essai à vous de refaire sur un vrai PC ; en cas de manque, lancer le fichier dans deux dossiers.

## Options

`BattleRoyale --headless -- --joueurs-auto=8` puis au besoin : `--adresse=hôte:port`,
`--parties=N`, `--groupe`, `--code=ABC123` (rejoindre le groupe d'une personne, qui lance),
`--mode=duo`, `--secondes=N`, `--bilan=fichier`. 

Le jeu et le serveur doivent venir de la même version. Réglages : `src/autoplay/auto_rules.gd`.

## Lire le bilan

- **Positions refusées** : le serveur a replacé un joueur. Quelques-unes sont normales.
- **Coupures**, **connexions échouées** : réseau, pare-feu, ou plus de joueurs que `--par-adresse`.
- **Délai** et **débit** : mesurés par la liaison du jeu. Le pire délai inclut les moments où
  l'ordinateur construit l'île.

**Jamais essayé : Windows, plusieurs ordinateurs, le vrai Internet.**
