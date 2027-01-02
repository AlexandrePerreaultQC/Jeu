# Jouer avec des amis à distance

**Le plus simple, si un serveur est ouvert :** « Jouer avec des amis », « Trouver une partie », « Créer un groupe », et donnez le code du groupe. La suite explique l'autre façon, sans serveur.

Une personne héberge (son ordinateur sert de serveur). Les autres n'installent rien : ils reçoivent le jeu et collent un code.

## Avant (hôte)

1. Envoyez à vos amis le fichier **BattleRoyale.exe**. Tout le monde doit avoir **exactement la même version** que vous.
2. Faites un essai avec un ami avant la soirée : c'est là qu'on découvre les problèmes de box.

## Au premier lancement (tout le monde)

- **« Windows a protégé votre ordinateur »** (SmartScreen) : le jeu n'est pas signé. Cliquez **Informations complémentaires**, puis **Exécuter quand même**. Ne le faites que pour un fichier reçu de la personne que vous connaissez.
- **Pare-feu Windows** : s'il demande d'autoriser le jeu, acceptez. Pour l'hôte, c'est indispensable : cochez **Privé** et **Public** (Radmin VPN est souvent classé « public »). Si vous avez refusé par erreur : « Autoriser une application via le Pare-feu Windows » et cochez le jeu.

## Héberger

1. Choisissez **H · Héberger en réseau**, tapez votre nom, gardez le port 7777, **Créer la salle**.
2. Attendez la ligne **« Port ouvert : vos amis peuvent vous rejoindre par Internet. »** Si l'écran dit **« RÉSEAU LOCAL SEULEMENT »**, ne donnez pas encore le code à un ami à distance : voir « Si le message est rouge ».
3. Cliquez **Copier le code** et envoyez-le à vos amis **en message privé** (il contient votre adresse Internet et le mot de passe de la salle : ne le publiez pas).
4. Quand tous les noms sont là (au-delà de 4 lignes, la liste défile à la molette), **Lancer la partie**.

Le code change à chaque nouvelle salle. En fermant la salle ou le jeu, le port de la box est refermé. Fermer le jeu met fin à la partie de tout le monde.

## Rejoindre

1. Lancez le jeu, choisissez **N · Rejoindre une partie**, tapez votre nom.
2. Copiez le code reçu, cliquez **Coller le code**, laissez « Adresse » **vide**, puis **Rejoindre**.

Une personne qui est **chez l'hôte** (même Wi-Fi) écrit en plus, dans « Adresse », celle affichée sur l'écran de l'hôte après « Même réseau ».

## Si le message est rouge chez l'hôte

La box n'a pas ouvert le port toute seule. Deux solutions, sauf si le message parle de **CGNAT** ou de « double box » : allez alors directement à B (Radmin VPN).

### A. Ouvrir les ports dans la box

1. Dans les réglages de la box, activez **UPnP** puis recréez la salle. Sinon :
2. créez une **redirection de ports** : protocole **UDP**, ports **7777 à 7778**, vers l'ordinateur de l'hôte ;
3. recopiez l'**adresse publique** affichée par la box dans le champ du jeu (`ip` ou `ip:7777`), appuyez sur Entrée, puis copiez le code ;
4. après la soirée, supprimez la redirection.

### B. Radmin VPN (si la box ne peut pas)

C'est la solution si le message parle de **CGNAT** ou de « double box », ou si la redirection ne marche pas. Ici, **tout le monde doit installer** Radmin VPN (gratuit, radmin-vpn.com).

1. L'hôte crée un réseau (nom et mot de passe), les amis le rejoignent.
2. L'hôte recrée la salle. Si le champ d'adresse est affiché, il y écrit son adresse Radmin (elle commence par **26.**), puis Entrée.
3. Les amis collent le code et écrivent aussi l'adresse **26.…** de l'hôte dans « Adresse ».

## Quand ça ne marche pas

| Ce qu'on voit | Quoi faire |
| --- | --- |
| « Hôte injoignable » | La salle est-elle ouverte ? Pare-feu de l'hôte (voir plus haut) ? Message rouge chez l'hôte ? |
| « Code d'invitation incomplet » | Recopiez tout le code, avec le bouton. |
| « Ce code ne correspond pas à la salle » | Code d'une ancienne salle : demandez le nouveau. |
| « Code d'invitation refusé » | Même chose. |
| « Trop de codes refusés » | Attendez 5 minutes, puis collez le code de la salle actuelle. |
| « Version du jeu différente » | Tout le monde reprend le même fichier que l'hôte. |
| « Une partie est déjà en cours » | Attendez la fin. |
| Ça saccade | L'hôte ferme les téléchargements et la vidéo en continu ; câble plutôt que Wi-Fi. |
