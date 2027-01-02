# Serveur de recherche de partie

Un seul fichier à exécuter. Les joueurs choisissent **Jouer avec des amis → Trouver une partie** : sans rien saisir, le jeu rejoint un serveur ouvert, puis ils lancent une recherche. Le serveur ouvre les salles, les complète, enchaîne les parties sans fin.

## Fabriquer les deux fichiers

`tools/export_server.sh` (modèles d'export Godot 4.8 Linux et Windows requis) : `build/serveur/BattleRoyaleServeur.x86_64` et `BattleRoyaleServeur.exe`. Le jeu des joueurs doit venir de la même version.

## Lancer

- **Windows** : mettre le `.exe` dans un dossier à lui, double-cliquer. Une fenêtre noire affiche l'adresse. Si Windows avertit (« éditeur inconnu ») : Informations complémentaires → Exécuter quand même. Au pare-feu : autoriser. Pour arrêter : fermer la fenêtre.
- **Linux** : `chmod +x BattleRoyaleServeur.x86_64 && ./BattleRoyaleServeur.x86_64` (sans écran, par SSH aussi ; `nohup … &` ou un service pour le laisser tourner). Arrêt : Ctrl+C.

Au premier lancement, il écrit à côté de lui `serveur.key` (secret, ne jamais le partager) et `serveur.crt`. **Les garder** lors d'une mise à jour : sinon les joueurs voient « ce serveur n'a plus la même identité » (ils peuvent alors l'oublier avec le bouton proposé). `serveur.txt` redonne l'adresse.

## Ports

**UDP 7777 à 7780.** Deux paires : 7777/7778 et 7779/7780. Une seule sert, sauf pendant une mise à jour. Le serveur tente d'ouvrir sur la box (UPnP) la paire qu'il écoute. Sinon : rediriger les quatre à la main vers cet ordinateur ; chez un hébergeur, les autoriser dans son pare-feu. Les joueurs saisissent l'adresse publique (`adresse` ou `adresse:port`) : le jeu essaie les deux paires, sans réglage. Avec `--port=N` : N à N+3.

## Mise à jour sans couper les parties

Toutes les 2 minutes, le serveur lit la même annonce signée que le jeu ([mise-a-jour.md](mise-a-jour.md)). Il prend le pack de données (celui d'un paquet « Serveur », sinon celui de « Windows » : rien de plus à publier), le range dans `maj/` à côté de lui, et lance la nouvelle version dans un second processus, sur l'autre paire de ports.

- L'ancien n'ouvre plus de salle : qui est à l'accueil ou arrive passe sur le nouveau (groupe gardé). Un jeu pas encore à jour se met à jour d'abord.
- Les salles déjà ouvertes et les parties en cours finissent avec leur version, puis l'ancien s'éteint. À la mise à jour suivante, les rôles s'inversent.
- Jamais plus de deux serveurs : rien n'est cherché tant que l'ancien tourne.
- La nouvelle version n'écoute pas dans les 60 s, ou s'arrête : l'ancienne continue et ne la reprend plus (`maj/mauvais`) ; publier la suivante.
- Après un redémarrage de la machine, relancer le même fichier : il reprend la version vérifiée la plus récente de `maj/`, sur 7777 (deux démarrages ratés l'écartent).
- Quand Godot ou `config/program` change, le pack ne suffit pas : le serveur l'écrit, remplacer le fichier à la main (garder `serveur.key` et `serveur.crt`).
- Désactiver : `--sans-maj`. Le serveur ne cherche plus de version ; il monte toujours le pack déjà vérifié de `maj/` (effacer ce dossier pour revenir à la version du programme).
- Lancé à la main alors qu'un serveur tient l'autre paire de ports (après une relève), il s'arrête et le dit : arrêter celui qui tourne d'abord. Réglages : `AUTO_UPDATE`, `UPDATE_CHECK_S`, `SUCCESSOR_TIMEOUT_S` dans `src/net/finder_rules.gd` ; `PACKAGES` dans `src/net/server_update.gd`.
- Sous Linux avec systemd : `KillMode=process` (sinon la nouvelle version est tuée quand l'ancienne s'éteint) et pas de `Restart=always`. Le service ne suit plus le nouveau processus : l'arrêter avec `pkill -f BattleRoyaleServeur`.
- Sous Windows, la nouvelle version ouvre sa propre fenêtre (jamais essayé).

Un serveur d'avant cette fonction doit être remplacé à la main une fois.

## Journal

Chaque ligne est datée (heure de la machine) : arrivées (`#n « pseudo »`), refus (motif, versions), départs (où en était le joueur, coupé par le serveur ou liaison fermée), groupes, salles, parties. Jamais l'adresse d'un joueur ni un code de groupe ; seul le démarrage affiche l'adresse du serveur. Débit borné (`LOG_RATE`, `LOG_BURST`, `finder_rules.gd`). Garder la sortie : `… >> journal.txt 2>&1`. Un joueur bloqué avant la liaison chiffrée (pare-feu, port fermé) n'y laisse rien : voir son rapport (« Signaler le problème »), lignes « Réseau ».

## Publier la liste des serveurs

Le jeu lit `serveurs.json` à côté de l'annonce de mise à jour (`FEED_URL`, `src/update/update_rules.gd` : aujourd'hui `https://brume-nordique.github.io/serveurs.json`). Modèle : [serveurs.exemple.json](serveurs.exemple.json). Le remplir, le nommer `serveurs.json`, le déposer à la racine du site ; aucune nouvelle version du jeu n'est nécessaire.

- `format` : 1. `serveurs` : 16 entrées au plus, 4096 octets au plus pour le fichier.
- `nom` : 1 à 32 lettres, chiffres, espaces, `' ( ) -` (pas de point). C'est tout ce que le joueur voit. Traduction anglaise : ajouter le nom dans `src/text/en/reseau.gd` (sinon montré tel quel).
- `adresse` : adresse publique ou nom de domaine, IPv4 seulement ; vide : entrée ignorée. `port` : 7777 en principe.
- `empreinte` : facultative, les 16 signes affichés par le serveur (« Empreinte : … »). Elle épingle la première connexion. Si le serveur change d'identité, la mettre à jour.

Un champ mauvais fait refuser tout le fichier. Le jeu garde la dernière bonne lecture (`user://liste_serveurs.json`), sinon la copie livrée (`src/net/serveurs_defaut.json`). Pas de redirection suivie. La liste n'est pas signée (HTTPS seulement) : qui contrôle le site choisit où les joueurs vont. Ne jamais commiter une vraie adresse : le dépôt est public (mais le fichier publié, lui, l'est aussi).

Ordre d'essai : un serveur sur le même PC (127.0.0.1, car une box peut refuser sa propre adresse publique), l'adresse saisie à la main, le dernier serveur choisi, puis la liste. **Changer de serveur** montre les serveurs ouverts et, en dernier, **Adresse personnalisée**.

**Serveur privé** : `src/net/serveur_prive.json` (format de la liste, jamais commité) est mis en tête de liste et embarqué dans les exports du jeu, pas des serveurs ; seul son nom est montré. S'il porte une `empreinte`, elle l'emporte sur celle que le jeu avait retenue à la même adresse. Il doit être présent sur le PC qui exporte, et quiconque a le jeu publié peut quand même retrouver l'adresse (paquet, trafic réseau).

Pour proposer une adresse sans liste : un fichier `adresse_serveur.txt` (une ligne) à côté du jeu, ou `DEFAULT_SERVER` dans `src/net/finder_rules.gd`.

## Salles, groupes

- Les joueurs qui cherchent le même mode vont dans la même salle. Au bout de 30 s elle se complète peu à peu ; départ à 50 ou au bout de 90 s. Avec assez de joueurs, personne n'est ajouté. Rien ne distingue les places ajoutées.
- Tous les modes, de Solo à Par 8 (`"finder": true` dans `MODES`, `src/game/rules.gd`).
- Groupe : « Créer un groupe » donne un code de 6 signes ; les amis le saisissent ; le chef lance. Même salle et même équipe ; un groupe plus grand qu'une équipe est coupé en blocs d'une équipe. Un groupe qui n'entre plus dans une salle va dans une autre, ou attend. L'équipe incomplète (50 ne se divise pas par 3, 4, 6, 8) reste aux bots tant que possible. Tenue commune : celle d'un joueur de l'équipe, le chef pour son groupe.
- Après la victoire : retour à la recherche au bout de 25 s, groupe gardé.

- Éliminé (ou partie jouée) : R ramène à la recherche sans attendre la fin, groupe gardé. Un ami éliminé qui regarde encore ne bloque pas la recherche.
- Ici les bots frappent les joueurs à 100 % (`BOT_DAMAGE`), quel que soit `reglages.json`.
- Une adresse occupe 2 salles au plus, une seule s'il s'agit de la dernière libre ou si tout est pris. Serveur plein et des joueurs en attente : une partie sans humain vivant et actif (3 min sans bouger, viser, s'accroupir ni agir) est fermée.
- IPv4 seulement.

Réglages : `src/net/finder_rules.gd`. Facultatif : un `reglages.json` ([reglages.md](reglages.md)) à côté du serveur. Options : `-- --port=7777 --salles=1 --bots-apres=30 --depart-apres=90 --sans-upnp --sans-maj --par-adresse=8 --dossier=…` (`--par-adresse` : essai à beaucoup depuis une seule adresse, [essai-reseau.md](essai-reseau.md)).

## Capacité et sécurité

1 partie à la fois par défaut ; au-delà, les joueurs attendent. Tout tient sur un seul cœur : sur la machine d'essai, une partie de 50 joueurs en prend la moitié, deux le remplissent (quelques images en retard). Sur une machine rapide, `--salles=2`. Mesure : `godot --headless --path . -s tools/load_test.gd` (serveur et faux joueurs sur la même machine).

Liaison chiffrée (DTLS). Le jeu retient l'empreinte du serveur à la première connexion : **la toute première n'est pas vérifiée** (l'empreinte affichée par le serveur sert à comparer avec `user://serveurs.json`). Limites par adresse (connexions, messages, codes faux), décodage strict, aucun joueur n'a de droits sur les autres. Non protégé : un déluge de trafic contre la machine elle-même.

Certificat (port 7778, ou 7780) : jamais plus gros en réponse qu'en demande ; quota par adresse, par préfixe (/24, /64) et global rechargé en continu (`CERT_*` dans `src/net/net_rules.gd`). Un paquet plus gros que ce que le jeu envoie coupe la liaison.

**Avant la connexion, le jeu ne voit rien.** Godot 4.8 ne montre ni les poignées chiffrées ni les demandes ENet inachevées, ne permet ni d'en borner la durée ou le nombre par adresse, ni de limiter la taille d'un paquet avant son assemblage (jusqu'à 32 Mio par liaison). `refuse_new_connections` refuserait aussi les joueurs honnêtes, et la limite de débit d'ENet repose sur la bonne foi du client : ni l'un ni l'autre n'est utilisé. Quelqu'un qui insiste peut donc encore occuper la mémoire ou les places et empêcher d'entrer. La parade est le pare-feu.

### Pare-feu Linux

À lancer en administrateur (à refaire au redémarrage, ou enregistrer avec `iptables-persistent`). Par adresse : débit de nouvelles liaisons, liaisons simultanées, débit de paquets. Assez large pour 8 joueurs derrière une même box.

```
iptables -I INPUT -p udp --dport 7777:7780 -m conntrack --ctstate NEW -m hashlimit --hashlimit-mode srcip --hashlimit-above 20/second --hashlimit-burst 60 --hashlimit-name jeu-neuf -j DROP
iptables -I INPUT -p udp -m multiport --dports 7777,7779 -m conntrack --ctstate NEW -m connlimit --connlimit-above 48 --connlimit-mask 32 -j DROP
iptables -I INPUT -p udp --dport 7777:7780 -m hashlimit --hashlimit-mode srcip --hashlimit-above 1500/second --hashlimit-burst 3000 --hashlimit-name jeu-debit -j DROP
```

### Pare-feu Windows

Le pare-feu de Windows ne sait pas limiter un débit. On peut seulement bloquer une adresse gênante (PowerShell administrateur) :

```
New-NetFirewallRule -DisplayName "Jeu : blocage" -Direction Inbound -Protocol UDP -LocalPort 7777-7780 -RemoteAddress 203.0.113.5 -Action Block
```

Pour un serveur ouvert à des inconnus : Linux, ou un hébergeur ou une box qui filtre. Aucun pare-feu local ne protège d'un trafic qui sature la connexion, ni tout à fait de quelqu'un qui a beaucoup d'adresses.

**Essayé sur une seule machine Linux. Jamais : Windows, une vraie box, deux ordinateurs distincts, le vrai Internet, plusieurs salles pleines de joueurs.**
