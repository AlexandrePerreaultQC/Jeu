# Feuille de route

## Règles du jeu

- 50 joueurs partent des plages d'une île aléatoire d'environ 2 km. Des bots comblent les places vides.
- Époque médiévale, vue à la troisième personne, 3D stylisée à peu de polygones, pas d'armes à feu.
- Une brume pousse les joueurs vers le centre. Les portes du château s'ouvrent quand il reste 10 joueurs ou après 20 minutes. Le dernier vivant gagne.
- Danger et richesse augmentent vers le centre : lapins, cerfs et fermiers sur la côte ; sangliers et miliciens dans l'arrière-pays ; loups, ours, soldats et marchands riches dans les hautes terres.

## Étapes

1. **Fondations et île** (livrée, essai d'Alexandre en cours). Réussi quand 100 îles ont un chemin à pied de chaque départ au château, et qu'on peut s'y promener sur Windows.
2. **Partie complète, version brute** (en cours, détails dans `etape-2.md`) : serveur, 50 bots, combat, butin, brume, portes, gagnant. Réussi quand 20 parties de suite se terminent sans plantage.
3. **Île vivante** : animaux, humains, pillage. Réussi quand les mesures montrent danger et butin croissants vers le centre.
4. **Beau et agréable** : modèles, animations, sons, menus. Réussi quand Alexandre a envie de rejouer.
5. **Vrais joueurs** : serveur en ligne, connexion, protection contre la triche.
6. **Amélioration continue**.

## Liste de tâches ajoutées par Alexandre (2026-12-22)

À placer après l'étape 2, sans l'interrompre. Ordre proposé entre parenthèses (étape).

- **Système de combat** (3, en premier) : barre d'endurance, roulade, blocage, deux ensembles d'armes changés en un clic.
- **Chevaux** (3) : près des plages, plus lents et moins résistants ; dans les hautes terres, meilleurs, parfois en armure.
- **Marchands** (3) : échange d'objets.
- **Habitants reconnaissables** (3) : fermiers, gardes, marchands visiblement différents des joueurs. Les bots qui remplacent des joueurs leur ressemblent.
- **Réputation** (3) : les gardes n'attaquent pas les joueurs par défaut ; pris à voler, tous les gardes te cherchent pour te tuer. Tuer un autre joueur n'est pas un crime.
- **Soins** (3) : bandages, nourriture, potions, avec un temps d'utilisation vulnérable.
- **Inventaire limité** (3) : nombre maximal d'objets, sans notion de poids.
- **Repères** (3) : boussole, brume sur la carte, survivants, annonce d'ouverture du château.
- **Discrétion** (3) : s'accroupir, se cacher dans les herbes, voler sans être vu.
- **Météo, jour et nuit** (4) : la nuit cache les joueurs et rend les loups plus dangereux ; la pluie efface les traces.
- **Pistage** (4) : joueurs, chevaux et blessés laissent des traces.
- **Boss du château** (4) : seigneur et garde qui protègent le meilleur butin ; peut être un défi.
- **Après la mort** (4) : regarder la partie, statistiques, relancer vite.
- **Apprentissage** (4) : courte zone d'entraînement (combat, chevaux, vol).
- **Personnalisation** (4) : tenues, blasons, couleurs de cheval, sans avantage au combat.
- **Défis** (4) : simple liste à accomplir, sans classement.
- **Couronne** (4) : le gagnant commence la partie suivante avec une couronne visible de tous.

Non retenus pour l'instant : équipes, artisanat, pièges, clés du château, mercenaires, convois, barques.

## Tâches mises de côté

Aucune.
