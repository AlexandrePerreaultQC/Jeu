# Essai du réseau avec des joueurs automatiques

Le jeu livré peut jouer tout seul : sans affichage, chaque joueur automatique se connecte au
serveur dédié ([serveur.md](serveur.md)) comme un vrai joueur (même protocole, chiffrement,
recherche de partie), se déplace, ramasse, attaque, rentre hors de la brume, et recommence.

## Lancer

Copier `tools/Jouer-bots.bat` (Windows) ou `tools/Jouer-bots.sh` (Linux) à côté de
`BattleRoyale.exe` / `BattleRoyale.x86_64`, puis double-cliquer. Il demande le nombre de
joueurs (Entrée : 8) et l'adresse (Entrée : le même choix automatique que le jeu,
[serveur.md](serveur.md)). En argument : `Jouer-bots.bat 50 hôte:7777 "--parties=2"` (guillemets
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

Un processus porte tous ses joueurs sur un cœur : une seule île par partie en mémoire, générée à
côté sans couper le réseau. Essayé avec 64 (deux parties) sur une machine Linux, serveur à côté :
en 10 minutes, environ un tiers d'un cœur et 420 Mo, aucune coupure ni position refusée. Au-delà
de 50, `Jouer-bots.bat` lance plusieurs processus (`PAR_PROCESSUS`).

Limites du serveur, quel que soit l'outil : 64 connexions par adresse, 100 joueurs en tout, et
`--salles=2` n'ouvre qu'une salle à une même adresse (`--salles=3` pour deux parties depuis un PC).

## Options

`BattleRoyale --headless -- --joueurs-auto=8` puis au besoin : `--adresse=hôte:port`,
`--parties=N`, `--groupe`, `--code=ABC123` (rejoindre le groupe d'une personne, qui lance),
`--mode=duo`, `--secondes=N`, `--bilan=fichier`, `--fluidite` (pour le premier joueur du processus : part
des images où un combattant en mouvement paraît à l'arrêt ou fait un bond à l'écran, écart entre
états reçus, tampon d'interpolation).

Le jeu et le serveur doivent venir de la même version. Réglages : `src/autoplay/auto_rules.gd`.

## Lire le bilan

- **Positions refusées** : le serveur a replacé un joueur. Quelques-unes sont normales.
- **Coupures**, **connexions échouées** : réseau, pare-feu, ou plus de joueurs que `--par-adresse`.
- **Délai** et **débit** : mesurés par la liaison du jeu. Le pire délai inclut les moments où
  l'ordinateur construit l'île.

**Jamais essayé : Windows, plusieurs ordinateurs, le vrai Internet.**
