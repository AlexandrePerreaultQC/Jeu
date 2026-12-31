# Soins, inventaire limité, repères

Les chiffres font foi dans `src/game/rules.gd`.

## Soins

| Objet | PV rendus | Durée | Maximum porté | Touche |
|---|---|---|---|---|
| Bandage | 40 | 3 s | 5 | 3 |
| Nourriture | 20 | 2 s | 5 | 4 |
| Potion | 80 | 4 s | 2 | 5 |

- H prend le soin le mieux adapté : le plus petit qui comble les PV manquants, sinon le plus fort. Aucun soin à pleine vie.
- Les PV arrivent d'un coup à la fin, et l'objet n'est consommé qu'à ce moment.
- **Annulent le soin**, sans consommer l'objet : un coup ou une flèche qui fait des dégâts, attaquer, garder, rouler, vaciller, jeter le dernier objet de cette sorte. La brume blesse sans annuler.
- **Vitesse** : on marche, courir est impossible. Le serveur annule le soin de qui avance quand même de `HEAL_BREAK` mètres de plus que la marche (`HEAL_PACE`).

## Butin de soin par zone

Un tirage sur `LOOT_CHANCES.supply` (22 %) donne un soin, choisi selon `LOOT[zone].supplies` :

| Zone | Nourriture | Bandage | Potion |
|---|---|---|---|
| Village 1 | 60 % | 40 % | 0 |
| Village 2 | 35 % | 55 % | 10 % |
| Village 3 | 10 % | 60 % | 30 % |
| Cour du château | 0 | 50 % | 50 % |

La nourriture vient aussi des bêtes et des fermiers (`creature_catalog.gd`, `drops`, en portions).

## Inventaire

- Le sac tient `BAG_SIZE` = 6 objets de soin, toutes sortes confondues, sans poids. Armes (2), armure, bouclier et flèches ont leurs places à part.
- **Ramassage** : les soins libres se prennent en passant, sans touche. Sac plein, le soin qui rend le moins de PV est lâché pour un meilleur. Ce qui est à quelqu'un (le prendre est un vol) ou qu'on a lâché soi-même ne se prend qu'avec E. Rien n'est ramassé en passant pendant un soin, et un allié bot ne prend pas en passant les soins à moins de 6 m de toi.
- **Jeter** : G tenu et 1 à 5 (1 et 2 : armes ; 3 à 5 : un objet du sac). L'objet tombe à côté.
- **Échanger** : jeter, puis E. Une arme ramassée les deux mains pleines remplace toujours l'arme active.
- À la mort, tout le sac tombe.

## Repères

- **Boussole** en haut de l'écran (`src/ui/compass.gd`), nord vers -Z comme la carte, avec le château (centre de la brume) et sa distance.
- **Carte** (M) : bord de la brume et prochain cercle.
- **Survivants** et temps sous la boussole.
- **Château** : la grosse cloche sonne à l'ouverture, sans annonce ; une annonce anticipée à `GATE_WARNING_SURVIVORS` (13) vivants ou `GATE_WARNING_SECONDS` (60 s) avant `GATE_TIME`.

## Réseau

- `act` : `heal` avec `v` = 0 (au mieux) ou 1 à 3 (ordre de `CONSUMABLES`) ; `drop` avec `v` = 0, 1 (armes) ou 2 à 4 (sac).
- `snap.me` gagne `supplies` et `heal_item`. Événement `interrupted`, envoyé au seul intéressé.

## Ajouter un objet de soin

Une entrée dans `CONSUMABLES`, son poids dans `LOOT`, sa forme dans `loot_view.gd`, sa touche dans `NUMBER_KEYS` (`player.gd`).

## Pas fait

Les autres joueurs ne voient pas qu'un combattant se soigne (aucune pose).
