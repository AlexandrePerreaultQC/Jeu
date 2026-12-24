# Personnalisation

Tenue, blason et robe de cheval, choisis à l'écran de départ (bouton « Personnaliser » ou touche P). Rien que de l'apparence : la partie ne les lit jamais.

## Ajouter

Tout est dans `src/game/cosmetics.gd` ; l'écran, le serveur et les bots suivent seuls.

| Table | Une entrée |
|---|---|
| `OUTFITS` | `name`, `tunic` (vue de loin), `trim` (poignets, bord du bonnet, motif), `pattern` |
| `PATTERNS` | polygones sur le buste (cachés sous une armure) |
| `CRESTS` | `name`, `field`, `ink`, `shapes` (polygones dans un carré de -1 à 1) |
| `COATS` | `name`, et au choix `coat`, `mane`, `cloth` |

La clé sert à la sauvegarde et au réseau : la changer renvoie les joueurs à la valeur de base.

## Ce qui reste lisible

- **Habitants** : ils gardent leurs chapeaux et leurs tenues de métier, sans écu. Un joueur garde toujours le bonnet pointu (ou le casque à cimier), quelle que soit sa tenue.
- **Armures** : mêmes formes et mêmes couleurs ; l'écu, petit, passe devant le plastron.
- **Allié** : en Duo, il porte la tenue et le blason qu'il a choisis ; un triangle rose au-dessus de sa tête le désigne.
- **Couronne** : au-dessus de la tête, inchangée.
- **Chevaux** : la robe s'applique à la monture tant qu'on la chevauche. Sa taille, sa selle et son armure restent celles de sa sorte.
- Le test refuse une tenue terne, proche du rose de l'allié ou d'une tenue d'habitant.

## Sauvegarde et réseau

`user://apparence.json`, trois clés, rien sur la personne. Le client annonce son choix à l'accueil ; le serveur remplace ce qu'il ne connaît pas, n'accepte qu'un choix par partie et envoie l'apparence de tous (message `looks`, hors des instantanés). Celle d'un bot ne dépend que du numéro de partie et du sien. En ligne, on reprend le fichier : l'écran de choix n'est offert qu'à l'écran de départ hors ligne.

## Tests et images

`tests/cosmetics_test.gd`. `tools/capture_cosmetics.gd` produit `captures/perso_*.png`. Toutes les formes sont créées par le code : aucune ressource extérieure.
