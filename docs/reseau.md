# Jouer à plusieurs (étape 5)

Il y a aussi un **serveur de recherche de partie**, à héberger à part : [serveur.md](serveur.md).

Demande d'Alexandre : « héberger un serveur où des gens puissent se joindre dans un lobby », sans que les autres installent quoi que ce soit, et de façon sécuritaire. Un joueur héberge (son PC est le serveur), les autres le rejoignent avec un **code d'invitation**. Aucun service externe, rien de payant. Guide pour les joueurs : [jouer-avec-amis.md](jouer-avec-amis.md).

La salle d'attente se passe sur un grand navire qui fait le tour d'une île : [lobby-bateau.md](lobby-bateau.md).

## Ce qui se passe

1. **H · Héberger en réseau** : le jeu fabrique une clé, un certificat et un secret (en mémoire seulement, nouveaux à chaque salle), écoute les ports UDP **7777 et 7778** et demande à la box de les ouvrir (UPnP, dans un fil, bail de 6 h ; les box sans durée limitée reçoivent une redirection permanente). Ils sont refermés en fermant la salle ou le jeu ; après un plantage, au bout du bail (jamais pour une box sans bail : l'enlever à la main).
2. La salle affiche le code (34 signes) et un bouton **Copier le code**. L'adresse du code est, dans l'ordre : celle saisie par l'hôte, l'adresse publique annoncée par la box (aucun service web tiers), l'adresse Radmin VPN (26.x), l'adresse du réseau local. Avec une adresse locale (ou aucune), l'écran dit **réseau local seulement** ; une adresse mal saisie est signalée. Le champ « Adresse » de l'invité n'est jamais prérempli (le code collé, lui, est gardé après un échec).
3. **N · Rejoindre une partie** : nom, code collé. Le champ « Adresse » remplace celle du code (même réseau, Radmin).
4. L'hôte lance la partie. 16 humains au plus (bots pour le reste), Solo ou Duo.

Si la box ne suffit pas, l'écran dit pourquoi : UPnP désactivé ou absent, refus, port déjà attribué, adresse de la box privée ou en 100.64/10 (CGNAT ou double box). Recours : redirection manuelle des ports UDP 7777 **et** 7778 puis saisie de l'adresse publique ; en CGNAT, Radmin VPN.

## Ce qui est protégé, et ce qui ne l'est pas

- Toute la partie et le secret passent en **DTLS** (ENet). Le certificat est public : il est servi en clair sur le port 7778, et l'invité ne l'accepte que si son empreinte (SHA-256, 64 bits) est celle du code, puis n'a confiance qu'en lui. Un intermédiaire ne peut ni lire ni se faire passer pour l'hôte, **à condition que le code lui-même n'ait pas été intercepté ou modifié** : le donner en message privé.
- Sans le bon secret (40 bits), on n'entre pas ; cinq essais faux bloquent l'adresse cinq minutes (l'écran le dit). Le certificat est servi 10 fois par seconde au plus à une même adresse, 30 à un même préfixe (/24, /64), 200 en tout.
- Non protégé : qui a le code peut entrer et connaît l'adresse de l'hôte ; l'hôte voit celle des invités ; l'hôte peut tricher ; un malveillant qui connaît l'adresse peut encombrer le port (le jeu limite connexions et débit, pas le réseau) ; le serveur sans salle (`server_main.gd`, développement) reste en clair et sans code.

## Pendant et après la partie

- La partie attend que chacun ait généré l'île (45 s au plus) ; les commandes sont bloquées pendant ce temps.
- Dans la salle, l'hôte peut **expulser** un joueur (cette adresse ne peut plus entrer jusqu'à la fermeture de la salle ; ceux de la même adresse déjà présents restent, mais ne pourront pas revenir non plus s'ils sortent ; changer d'adresse contourne l'exclusion ; la machine de l'hôte, 127.x, n'est jamais exclue). Un nom ou une tenue ne change qu'une fois par seconde.
- Si l'ordinateur de l'hôte se fige (jusqu'à 3 s), les joueurs ne sont pas ramenés en arrière.
- Un joueur qui part (ou plante) est remplacé par un bot ; les autres en sont avertis. Une coupure brutale peut prendre de 30 à 60 s à être vue.
- Arriver pendant une partie est refusé, avec la raison.
- R : l'hôte ramène tout le monde à la salle ; un invité quitte. En pleine partie, deux appuis.
- Après la victoire, retour à la salle au bout de 25 s. L'équipe gagnante porte la couronne à la partie suivante : les deux joueurs d'un duo, même celui tombé avant la fin.
- L'hôte qui ferme : chacun revient à l'écran « Rejoindre » avec un message (la fermeture attend au plus 0,7 s les accusés de réception).
- En réseau, ni records ni défis (hors ligne seulement).

## Sécurité : le serveur ne croit rien

| Risque | Défense (fichier) |
| --- | --- |
| Messages piégés, objets, tableaux, emboîtements, textes géants | la forme binaire est vérifiée avant tout décodage (`src/net/codec.gd`) ; jamais d'objets |
| Déluge de messages | seau à jetons par pair, puis expulsion (`enet_host.gd`) |
| Trop de connexions | 16 joueurs, 8 connexions par adresse, 32 non présentées (le plus ancien part), expulsé après 8 s sans se présenter ; 1000 places de réserve pour les connexions jamais achevées |
| Faux ordres de salle | seul l'hôte, relié sans réseau, choisit le mode et lance (`room.gd`) |
| Noms truqués | lettres, chiffres et `- _ ' .`, 16 caractères, doublons numérotés (`names.gd`) |
| Gestes et valeurs inventés | listes et bornes (`match_server.gd`) |
| Vitesse, téléportation, vol, murs, portes du château | position jugée par `MatchSim._apply_claim` : distance permise, hauteur depuis le dernier appui, aucun mur ni porte entre les deux (`SimGround.wall_between`) |
| Deviner butin, départs, coffres, habitants, convoi | l'hôte tire un numéro secret de 64 bits, qui ne quitte pas son PC ; les joueurs reçoivent un numéro public sans lien avec lui (météo, dialogues, tenues) |
| Courir sans s'essouffler | l'endurance se paie au mètre accepté (`MatchSim._pay_run`) |
| Voir au loin ou à travers les murs | chaque joueur ne reçoit que ce qui est près de lui ; un adversaire à plus de 45 m (15 m accroupi, 65 m à cheval) n'est envoyé que si on peut le voir (relief, murs, grottes, avec de la marge ; en réseau la caméra est bornée à 6 m de recul et 7,5 m de haut) ou l'entendre (`src/net/visibility.gd`). Spectateur éliminé avec toute son équipe : sans filtre. Arbres et buissons ne filtrent pas ; le repère de couronne et le convoi restent annoncés |

Ces contrôles de position valent aussi hors ligne : `tests/claims_test.gd` vérifie qu'un joueur honnête n'est jamais repoussé.

### Limites connues

- ENet garde jusqu'à 30 s une demande de connexion jamais achevée, sans la signaler au jeu (ni limite par adresse possible). Les 1000 places de réserve arrêtent l'essai simple, pas un malveillant qui envoie un millier de demandes en quelques secondes : plus personne n'entre tant qu'il insiste (les joueurs déjà entrés restent).
- Arbres, rochers, puits et petits décors ne sont pas contrôlés : un tricheur pourrait les traverser. Les grandes boîtes sont rentrées de 60 cm (les murs d'angle peuvent être rognés d'autant).
- Un tricheur peut flotter à environ 2 m du sol ou de son dernier appui ; la visée et les gestes automatiques (robot de visée) ne sont pas détectés.
- ENet accepte de gros paquets avant que le jeu les rejette (Godot ne permet pas de baisser ce plafond) : un malveillant peut faire consommer de la mémoire et du débit, pas exécuter quoi que ce soit.
- L'invité fait confiance à l'hôte pour les messages de partie : un hôte trafiqué peut faire planter ses invités.
- Deux joueurs avec des versions différentes : changer `PROTOCOL` (`net_rules.gd`) à chaque version incompatible, sinon ils se croient compatibles.

## Internet : à-coups et débit

- Au-delà de 256 octets, les messages de l'hôte sont comprimés (instantané le plus gros : environ 6,5 Ko, 1,2 Ko comprimé).
- Les instantanés ne sont **jamais renvoyés** en cours de partie : au-delà de 1100 octets, ils partent en morceaux non fiables (`Wire.cut`, `Wire.Pieces`). Jusqu'à la 0.9.3, ceux de plus de 1350 octets (plus d'un tiers, près des créatures et des mêlées) étaient fiables : un paquet perdu retenait les suivants, et les invités voyaient tout se figer puis bondir.
- Chez un joueur qui héberge, un instantané par tic (20/s) jusqu'à 4 invités, un sur deux au-delà (`HOSTED_SNAPSHOTS`). Le retard d'affichage des autres suit la ligne et absorbe la gigue et une perte (`snapshot_pace.gd`).
- Dans une mêlée de 20 combattants, compter environ 360 kbit/s montants par invité.
- ENet ne jette plus de paquets quand le délai varie ; les positions ont leur propre canal (un geste à renvoyer ne les retient pas) ; un chiffrement qui échoue (paquets perdus) est recommencé.
- Débit montant de l'hôte mesuré avec 7 invités : 0,5 Mbit/s dispersés, 0,7 Mbit/s regroupés, soit environ 100 kbit/s par invité (compter 1,5 Mbit/s à 15 invités, non mesuré).
- Le temps de réponse est mesuré quatre fois par seconde (`PING_MS`) : ENet cesse de le faire quand la ligne sert, et gardait celui d'un gel ; un événement perdu était alors renvoyé après des secondes.
- Un invité figé (il bâtit son île) ne lit plus : au bout de `QUIET_MS` sans signe de lui, l'hôte ne lui envoie plus d'instantanés, sinon sa réception déborde et les messages importants se perdent. L'invité qui n'a rien à dire envoie `here` (`SIGN_MS`) ; un jeu plus ancien ne fait jamais signe, et rien n'est alors retenu (`tests/stall_test.gd`).
- L'arc : tension, son et départ de la flèche se montrent au clic et au relâchement, sans attendre l'hôte (`bow_guess.gd`, apparence seule). L'hôte mesure toujours la charge et juge le coup ; clic et relâchement partent tout de suite, et deux fois.
- Il n'y a **pas de compensation de latence** : le serveur juge les coups sur les positions qu'il a. Sur une cible qui bouge, il faut viser un peu devant, d'autant plus que la liaison est lente.

## Code

`src/net/net_rules.gd` (tous les réglages), `invite.gd` (code), `secure.gd` (certificat et empreinte), `port_mapper.gd` (box), `wire.gd` (compression, réglages de liaison), `snapshot_pace.gd` (gigue chez l'invité), `codec.gd`, `names.gd`, `enet_host.gd` (transport et garde), `room.gd` (salle côté hôte), `room_client.gd` (côté joueur, hôte compris), `enet_link.gd`. Écrans : `src/ui/lobby_screen.gd` ; enchaînement : section « Réseau » de `src/main.gd`. Options : `--code=…`, `--connect=adresse:port`.

Tests : `tests/lobby_test.gd` (salle, pairs hostiles, murs, départs), `tests/invite_test.gd` (code, chiffrement, secret, fausse box), `tests/internet_test.gd` (partie entière à travers `tools/udp_relay.gd` : latence, gigue, pertes ; options pour durcir), `tests/online_test.gd` (trois processus passant par le jeu), `tests/claims_test.gd`. Images : `tools/capture_network.gd`.

**Non essayé : une vraie box (UPnP), deux ordinateurs distincts, Windows, l'exécutable sur Windows, le pare-feu, Radmin VPN, le vrai Internet.** Tous les essais sont sur une seule machine Linux.
