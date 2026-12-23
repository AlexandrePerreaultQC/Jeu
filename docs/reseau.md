# Jouer à plusieurs (étape 5)

Demande d'Alexandre : « héberger un serveur où des gens puissent se joindre dans un lobby ». Un joueur héberge, les autres le rejoignent. Aucun service externe, rien de payant, pas d'UPnP (le jeu ne touche jamais à la box).

## En réseau local (même box ou même Wi-Fi)

1. L'hôte lance le jeu, choisit **H · Héberger en réseau**, tape son nom, garde le port 7777.
2. La salle affiche son adresse, par exemple `192.168.1.20:7777`. Il la donne aux autres.
3. Windows demande au premier lancement d'autoriser le jeu sur le réseau : accepter, réseau **privé**. Sans cela personne n'entre (à corriger dans « Pare-feu Windows Defender > Autoriser une application »).
4. Les autres choisissent **N · Rejoindre une partie**, tapent leur nom et l'adresse (le port peut être omis s'il vaut 7777).
5. Dans la salle : noms et apparences, mode Solo ou Duo (l'hôte), puis l'hôte **lance la partie**. 16 humains au plus ; les autres des 50 sont des bots. En duo, les joueurs sont associés dans l'ordre de la liste.

## Par Internet

Rien n'est automatique. Il faut, chez l'hôte et à sa charge :

- dans la box, une **redirection du port UDP 7777** vers l'adresse locale de son ordinateur ;
- donner aux autres son **adresse publique** (affichée par la box) ;
- un abonnement avec une vraie adresse publique (certains, dits CGNAT, ne permettent aucune redirection ; un réseau privé virtuel comme un VPN de jeu est alors la seule voie).

Ouvrir un port expose l'ordinateur : ne le faire que pour jouer avec des gens de confiance, et retirer la redirection ensuite. Les échanges ne sont pas chiffrés et il n'y a ni mot de passe ni liste d'exclusion.

## Pendant et après la partie

- La partie attend que chacun ait généré l'île (45 s au plus) ; les commandes sont bloquées pendant ce temps.
- Dans la salle, l'hôte peut **expulser** un joueur (qui peut revenir : pas d'exclusion durable). Un nom ou une tenue ne change qu'une fois par seconde.
- Si l'ordinateur de l'hôte se fige (jusqu'à 3 s), les joueurs ne sont pas ramenés en arrière.
- Un joueur qui part (ou plante) est remplacé par un bot ; les autres en sont avertis. Une coupure brutale peut prendre jusqu'à 30 s à être vue.
- Arriver pendant une partie est refusé, avec la raison.
- R : l'hôte ramène tout le monde à la salle ; un invité quitte. En pleine partie, deux appuis.
- Après la victoire, retour à la salle au bout de 25 s. Le gagnant humain porte la couronne à la partie suivante.
- L'hôte qui ferme : chacun revient à l'écran « Rejoindre » avec un message.
- En réseau, ni records ni défis (hors ligne seulement).

## Sécurité : le serveur ne croit rien

| Risque | Défense (fichier) |
| --- | --- |
| Messages piégés, objets, tableaux, emboîtements, textes géants | la forme binaire est vérifiée avant tout décodage (`src/net/codec.gd`) ; jamais d'objets |
| Déluge de messages | seau à jetons par pair, puis expulsion (`enet_host.gd`) |
| Trop de connexions | 16 joueurs, 4 places de refus, 8 par adresse ; expulsé s'il ne se présente pas en 8 s |
| Faux ordres de salle | seul l'hôte, relié sans réseau, choisit le mode et lance (`room.gd`) |
| Noms truqués | lettres, chiffres et `- _ ' .`, 16 caractères, doublons numérotés (`names.gd`) |
| Gestes et valeurs inventés | listes et bornes (`match_server.gd`) |
| Vitesse, téléportation, vol, murs, portes du château | position jugée par `MatchSim._apply_claim` : distance permise, hauteur depuis le dernier appui, aucun mur ni porte entre les deux (`SimGround.wall_between`) |
| Voir au loin | chaque joueur ne reçoit que ce qui est près de lui (inchangé) |

Ces contrôles de position valent aussi hors ligne : `tests/claims_test.gd` vérifie qu'un joueur honnête n'est jamais repoussé.

### Limites connues

- Arbres, rochers, puits et petits décors ne sont pas contrôlés : un tricheur pourrait les traverser. Les grandes boîtes sont rentrées de 60 cm (les murs d'angle peuvent être rognés d'autant).
- Un tricheur peut flotter à environ 2 m du sol ou de son dernier appui ; la visée et les gestes automatiques (robot de visée) ne sont pas détectés.
- ENet accepte de gros paquets avant que le jeu les rejette (Godot ne permet pas de baisser ce plafond) : un malveillant peut faire consommer de la mémoire et du débit, pas exécuter quoi que ce soit.
- L'invité fait confiance à l'hôte pour les messages de partie : un hôte trafiqué peut faire planter ses invités.
- Deux joueurs avec des versions différentes : changer `PROTOCOL` (`net_rules.gd`) à chaque version incompatible, sinon ils se croient compatibles.

## Code

`src/net/net_rules.gd` (tous les réglages), `codec.gd`, `names.gd`, `enet_host.gd` (transport et garde), `room.gd` (salle côté hôte), `room_client.gd` (côté joueur, hôte compris), `enet_link.gd`. Écrans : `src/ui/lobby_screen.gd` ; enchaînement : section « Réseau » de `src/main.gd`. Le serveur sans affichage `server_main.gd` reste disponible (voir `etape-2.md`), sans salle.

Tests : `tests/lobby_test.gd` (salle, pairs hostiles, murs, départs), `tests/online_test.gd` (trois processus passant par le jeu), `tests/claims_test.gd`. Images : `tools/capture_network.gd`.

**Non essayé : deux ordinateurs distincts, Windows, l'exécutable exporté, Internet.** Tous les essais sont sur une seule machine Linux.
