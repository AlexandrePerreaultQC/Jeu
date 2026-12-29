# Personnalisation

Personnage (silhouette, peau, tête nue ou chaperon, coiffure, couleur des cheveux, barbe), tenue, blason, couleur de la cape et robe de cheval, choisis à l'écran de départ (bouton « Personnaliser » ou touche P). Rien que de l'apparence : la partie ne les lit jamais.

## Ajouter

Tout est dans `src/game/cosmetics.gd` ; l'écran, le serveur et les bots suivent seuls.

| Table | Une entrée |
|---|---|
| `BODIES`, `SKINS`, `HEADS`, `HOODS`, `HAIR_COLORS` | `name`, et au besoin `color` ; `weight` : poids au tirage des bots |
| `HAIRSTYLES` | `name`, pièces `locks` (sous le chaperon), `bare` (tête nue), `hanging` (sous chaperon ou casque) |
| `BEARDS` | `name`, `piece` |
| `PEOPLES` | `name`, `heads`, au besoin `torso`, `arms`, `skins` ; `locked` et `unlock` pour le garder caché |
| `OUTFITS` | `name`, `tunic` (vue de loin), `trim` (poignets, bord du bonnet, motif), `pattern` |
| `PATTERNS` | polygones sur le buste (cachés sous une armure) |
| `CRESTS` | `name`, `field`, `ink`, `shapes` (polygones dans un carré de -1 à 1) |
| `COATS` | `name`, et au choix `coat`, `mane`, `cloth` |

La clé sert à la sauvegarde et au réseau : la changer renvoie les joueurs à la valeur de base.

## Ce qui reste lisible

- **Habitants** : chacun a son modèle peint (`src/creatures/folk.gd`), aux couleurs sourdes. Un joueur porte le chaperon pointu, le casque à cimier ou la tête nue ; la pèlerine crantée et le sac le distinguent toujours.
- **Silhouettes** : même taille, mêmes articulations et même cible pour les deux.
- **Équipes à tenue commune** : la tenue, le blason, la cape et le cheval sont communs ; chacun garde son personnage (`person` dans `SLOTS`).
- **Armures** : mêmes formes et mêmes couleurs ; l'écu, petit, passe devant le plastron.
- **Bouclier** : l'écu y remplace la bosse ou la croix de métal (`CosmeticMesh.shield`, tailles dans `ON_SHIELD`) ; sans blason, le bouclier garde ses ornements.
- **Allié** : en Duo, il porte la tenue et le blason qu'il a choisis ; un triangle rose au-dessus de sa tête le désigne.
- **Couronne** : au-dessus de la tête, inchangée.
- **Chevaux** : la robe s'applique à la monture tant qu'on la chevauche. Sa taille, sa selle et son armure restent celles de sa sorte. Sur une race peinte, elle remplace la couleur du pelage et des crins en gardant leurs nuances et leurs marques ; la corne des sabots et le harnais ne changent pas (`robe`, `crins` et `hoof` dans `src/view/breed_looks.gd`).
- Le test refuse une tenue terne, proche du rose de l'allié ou de la couleur du buste d'un habitant.

## Sauvegarde et réseau

`user://apparence.json`, quelques clés, rien sur la personne. Le client annonce son choix à l'accueil ; le serveur remplace ce qu'il ne connaît pas, n'accepte qu'un choix par partie et envoie l'apparence de tous (message `looks`, hors des instantanés). Celle d'un bot ne dépend que du numéro de partie et du sien. En ligne, on reprend le fichier : l'écran de choix n'est offert qu'à l'écran de départ hors ligne.

## Tests et images

Les pièces sont dans `tools/blender/perso.py` (image à part) ; la silhouette féminine du buste et des hanches est retaillée par `graver.gd` (`SHAPES`).

`tests/cosmetics_test.gd`. `tools/capture_cosmetics.gd` produit `captures/perso_*.png`. Toutes les formes sont créées par le code : aucun modèle extérieur.

## Peuples verrouillés

Les orcs et les elfes sont prêts mais cachés : `locked` dans `PEOPLES`. L'écran ne les montre pas, les bots ne les tirent pas et le serveur les remplace par un humain (`Cosmetics.allowed`). Pour les offrir à tous, retirer `locked`. Pour un déblocage ou un achat plus tard, il reste à écrire : où sont gardés les noms `unlock` possédés (côté serveur, jamais dans un fichier du joueur), et les passer à `allowed` et à `wardrobe.owned`.

Têtes et oreilles : `tools/blender/perso.py` (`orc`, `elf`) ; carrure de l'orc : `graver.gd` (`SHAPES`, « _o »).
