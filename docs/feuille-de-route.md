# Feuille de route

## Règles du jeu

- 50 joueurs partent des plages d'une île aléatoire d'environ 2 km. Des bots comblent les places vides.
- Époque médiévale, vue à la troisième personne, 3D stylisée à peu de polygones, pas d'armes à feu.
- Une brume pousse les joueurs vers le centre. Les portes du château s'ouvrent quand il reste 10 joueurs ou après 20 minutes. Le dernier vivant gagne.
- Danger et richesse augmentent vers le centre : lapins, cerfs et fermiers sur la côte ; sangliers et miliciens dans l'arrière-pays ; loups, ours, soldats et marchands riches dans les hautes terres.

## Étapes

1. **Fondations et île** (livrée, essai d'Alexandre en cours). Réussi quand 100 îles ont un chemin à pied de chaque départ au château, et qu'on peut s'y promener sur Windows.
2. **Partie complète, version brute** (livrée, détails dans `etape-2.md`) : serveur, 50 bots, combat, butin, brume, portes, gagnant. Réussi quand 20 parties de suite se terminent sans plantage.
3. **Île vivante** : animaux, humains, pillage. Réussi quand les mesures montrent danger et butin croissants vers le centre.
4. **Beau et agréable** : modèles, animations, sons, menus. Réussi quand Alexandre a envie de rejouer.
5. **Vrais joueurs** : serveur en ligne, connexion, protection contre la triche. (Serveur hébergé par un joueur et salle d'attente faits, voir `reseau.md` ; reste à essayer entre vrais ordinateurs.)
6. **Amélioration continue**.

## Liste de tâches ajoutées par Alexandre (2026-12-22)

À placer après l'étape 2, sans l'interrompre. Ordre proposé entre parenthèses (étape).

- **Système de combat** (3, en premier) : barre d'endurance, roulade, blocage, deux ensembles d'armes changés en un clic.
- **Chevaux** (fait, voir `creatures.md`) : près des plages, plus lents et moins résistants ; dans les hautes terres, meilleurs, parfois en armure.
- **Marchands** (fait, voir `creatures.md`) : échange d'objets.
- **Animaux et habitants par zone** (fait, voir `creatures.md`).
- **Habitants reconnaissables** (fait, voir `creatures.md`) : fermiers, gardes, marchands visiblement différents des joueurs. Les bots qui remplacent des joueurs leur ressemblent.
- **Réputation** (fait, voir `creatures.md`) : les gardes n'attaquent pas les joueurs par défaut ; pris à voler, tous les gardes te cherchent pour te tuer. Tuer un autre joueur n'est pas un crime.
- **Soins** (fait, voir `soins.md`) : bandages, nourriture, potions, avec un temps d'utilisation vulnérable.
- **Inventaire limité** (fait, voir `soins.md`) : nombre maximal d'objets, sans notion de poids.
- **Repères** (fait, voir `soins.md`) : boussole, brume sur la carte, survivants, cloche à l'ouverture du château.
- **Discrétion** (fait, voir `monde.md`) : s'accroupir, se cacher dans les herbes, voler sans être vu.
- **Météo, jour et nuit** (fait, voir `monde.md` et `traces.md`) : la nuit cache les joueurs et rend les loups plus dangereux ; la pluie efface les traces.
- **Pistage** (fait, voir `traces.md`) : joueurs, chevaux et blessés laissent des traces.
- **Boss du château** (fait, voir `creatures.md`) : seigneur et garde qui attendent dans la salle du trône, sur le meilleur butin ; optionnel, et fait pour ne pas céder à « frapper et reculer ».
- **Après la mort** (fait, voir `apres-mort.md`) : regarder la partie, statistiques, relancer vite.
- **Apprentissage** (fait, voir `entrainement.md`) : courte zone d'entraînement (combat, chevaux, vol).
- **Personnalisation** (fait, voir `personnalisation.md`) : tenues, blasons, couleurs de cheval, sans avantage au combat.
- **Défis** (fait, voir `defis.md`) : simple liste à accomplir, sans classement.
- **Couronne** (fait, voir `traces.md` ; en ligne, l'enchaînement des parties reste à l'étape 5) : le gagnant commence la partie suivante avec une couronne visible de tous.

Ajouts suivants :

- **Coffres dans les maisons** (fait, voir `monde.md`) : contenu selon le secteur.
- **Chalets abandonnés** (fait, voir `monde.md`) : objets de base.
- **Scieries** (fait, voir `monde.md`) : tous les objets de base en bois.
- **Paroles des habitants** (fait, voir `paroles.md` ; reste à juger à l'oreille avec Alexandre) : saluts, conseils des gardes, appels des marchands, conversations, prénoms et caractères.

Ajouts du 2026-12-22 (après-midi) :

- **Viser** à l'arc et à l'arbalète, et **coups à la tête** plus forts (3, juste après le combat).
- **Entrer dans les bâtiments** (fait pour les maisons, voir `monde.md`, et pour le donjon, salle du trône).
- **Buissons** pour se cacher (fait, voir `monde.md`).
- **Blocage** (3, fait dans le combat) : bloquer use doucement l'endurance ; sans bouclier, les dégâts sont réduits et l'endurance baisse ; une flèche arrêtée par un bouclier ne coûte presque rien.
- **Lobby et serveur hébergé par un joueur** (5). Aucun hébergement payant n'est approuvé.

Ajout suivant :

- **Mode Duo avec un allié** (fait, voir `duo.md` ; reste le salon pour jouer à deux humains, étape 5).
- **Équipes de 3, 4, 6 et 8, jetons d'âmes et résurrection à l'église** (fait, voir `equipes.md`).
- **Maisons pas toutes pareilles** (fait, voir `monde.md`) : longues, en L, à étage, en L à étage, et de grandes demeures à cour dans les hautes villes ; on entre partout.
- **Taverne, musicien et luth** (fait, voir `musique.md` ; les airs restent à juger à l'oreille).

## Amélioration continue (après les tâches principales)

À faire tourner dans cet ordre, avec une version à essayer après chaque tour. Les retours d'Alexandre passent en premier.

1. Chasse aux bogues.
2. Beauté : captures partout, refaire ce qui est le plus laid.
3. Fluidité (premier tour fait : île affichée plus vite, réglage « Affichage » normal, léger ou minimal et bouton « Ombres » dans `src/view/display_settings.gd`).
4. Bots plus humains (fuite, embuscades, roulade et blocage).
5. Nouveau contenu (armes, animaux, bâtiments, défis). Premier lot fait : masse d'armes, renard, bivouac de chasseur, trois défis.
6. Lieux uniques : ruines, épaves et camps de bandits faits (voir `monde.md` et `creatures.md`) ; grottes faites ensuite (voir `monde.md`).
7. Sons et ambiance (premier tour fait, voir `sons.md` ; reste à régler à l'oreille avec Alexandre).
8. Tests de performance.
9. Tests de sécurité.

Non retenus pour l'instant (les équipes l'ont été depuis, en mode Duo) : artisanat, pièges, clés du château, mercenaires, barques. (Le convoi à attaquer a été demandé et fait depuis.)

À corriger : les bots tirent mal à l'arc en forte pente (vu en déplaçant les départs ; tests/bots_test.gd juge le tir sur terrain plat).

À corriger (28 déc., déjà là avant les nouveaux boss) : les parties de bots dépassent souvent 30 s de calcul sur les machines des agents (13 sur 16 dans `parties`, 30 à 49 s ; même lenteur sur a2ee0b3) : trouver ce qui a ralenti plutôt que relever le seuil. L'essai `internet` dépend de l'horloge et rate de temps en temps (« personne ne s'est essoufflé ») : le faire avancer au pas du serveur.

## Tâches mises de côté

- **Grottes** (Lieux uniques) : reprises et faites, par des réseaux de tunnels à torches, à plusieurs entrées, tenus par des gobelins, des araignées ou des chauves-souris (`monde.md`, « Les grottes »). Restent hors de portée du relief en carte de hauteurs : les étages et les galeries sous un terrain où l'on marche.

Ajouts du 2026-12-24 :

- **Brume finale plus lente** (fait) : au plus 3 m/s (`Rules.FINALE_SPEED`), sous la marche.
- **Bottes** (fait) : 3 niveaux (`Rules.BOOT_PACE`, +6, +12, +18 % à pied), meilleures vers le centre, visibles, lâchées à la mort ; toujours sous le plus lent des chevaux.

Ajouts du 2026-12-25 (fil de la finition) :

- **Langues** (fait, voir `langues.md`) : français et anglais.
- **Interface** (fait) : une palette (`src/ui/menu_theme.gd`), icônes par code (`src/ui/icons.gd`), écran de partie découpé (`src/ui/hud_*.gd`).
- **Tutoriel de 2 minutes, facultatif** (fait, voir `entrainement.md`).
- **Charabia des habitants, sous-titré** (fait, voir `paroles.md`).
- **Journal des plantages et « Signaler un bogue »** (fait, voir `bogues.md`).
- **Export Mac non signé** (préréglages « Mac Apple » et « Mac Intel », jamais essayés sur un Mac) : seulement aux sorties importantes. `godot --headless --path . --export-release "Mac Apple" build/BattleRoyale-Mac-Apple.zip`
- **Site de téléchargement** : version à regarder faite, rien en ligne sans l'accord d'Alexandre.
- **Mise à jour automatique** : faite (`mise-a-jour.md`), par pack de données, le serveur sans couper ses parties (`serveur.md`). Allumée depuis la 0.2.1 ; à essayer sous un vrai Windows.
- **Manette** : fait (`docs/manette.md`), détectée dès qu'on la branche. Restent : boutons au choix, vibrations.
- **Vidéo d'intro en dessin animé** : troisième brouillon tourné le 26 décembre (plage stable vue du ciel, personne d’immobile, roulades, coups au contact, plans calés sur la musique). Depuis : bruitages du jeu (`noises.gd`, `noises` et `air` de chaque plan) et résurrection refaite (`src/view/ritual_view.gd`, la même en partie). Quatrième brouillon tourné le 26 décembre avec la nouvelle tenue de l'arc. Un plan se tourne seul avec `--only=` (`tools/film_intro.gd`). Approuvée par Alexandre le 27 décembre ; le 29, tournée d'avance (`tools/filmer_intro.sh`) pour que le jeu s'ouvre sans attente.

Ajouts du 2026-12-26 :

- **Dragon de brume, boss caché** (fait, voir `dragon.md`) : énigme des trois échos, montée entre deux rafales (à la place du verglas, demande d'Alexandre du 28 décembre), une montagne par dragon, œuf au sommet de la plus haute montagne, combat visible de loin, lame de givre. Difficulté jamais essayée par un humain. Restent : bots qui tentent l'énigme, collision du dragon chez le joueur.
- **Boss 22 à 25 en plusieurs versions** (fait le 28 décembre, voir `creatures.md`) : deux sorciers, trois chevaliers, l'idole d'obsidienne et trois dragons, avec leurs attaques, leurs lumières et leur butin. Restent : faire venir les trolls des épaves et des clochers (figures prêtes), écouter les sons des nouvelles attaques, essai par un humain.
