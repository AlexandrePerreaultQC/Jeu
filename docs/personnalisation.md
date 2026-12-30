# Personnalisation

Le personnage (silhouette, visage, peau, coiffure, couleur des cheveux, barbe), ce qu'il porte (habit, couleurs, capuchon, sac, blason) et la robe de son cheval, choisis à l'écran de départ (bouton « Personnaliser » ou touche P). Rien que de l'apparence : la partie ne les lit jamais.

Les visages, les habits, les capuchons et les sacs viennent des trois propositions 73, 74 et 75 : Alexandre les a gardées toutes les trois (29 déc. 2026). Tout va avec tout.

## Ajouter

Tout est dans `src/game/cosmetics.gd` ; l'écran, le serveur et les bots suivent seuls.

| Table | Une entrée |
|---|---|
| `BODIES`, `SKINS`, `HOODS`, `HAIR_COLORS` | `name`, et au besoin `color` ; `weight` : poids au tirage des bots |
| `FACES`, `GARBS`, `BAGS`, `HEADS` | `name`, `make` : l'atelier d'où viennent ses pièces (`brumes`, `bourgs`, `greves`) ; une entrée de `HEADS` sans `make` : tête nue |
| `HAIRSTYLES` | `name`, `make`, `piece` ; `fringe: false` si rien ne dépasse d'un capuchon, `bald` pour un crâne nu vu de loin |
| `BEARDS` | `name`, `piece` : chaque visage a la sienne |
| `PEOPLES` | `name`, `heads`, au besoin `skins` ; `locked` et `unlock` pour le garder caché |
| `OUTFITS` | `name`, `tunic` (l'habit, vu de loin), `trim` (galons, rubans, motif), `pattern`, au besoin `hood` |
| `PATTERNS` | polygones sur le buste (cachés sous une armure) |
| `CRESTS` | `name`, `field`, `ink`, `shapes` (polygones dans un carré de -1 à 1) |
| `COATS` | `name`, et au choix `coat`, `mane`, `cloth` |

La clé sert à la sauvegarde et au réseau : la changer renvoie les joueurs à la valeur de base. Un choix de plus (`SLOTS`) va à la fin : les apparences déjà sauvées restent bonnes ; sa place à l'écran est dans `COLUMNS`.

`src/view/player_kit.gd` dit quelle pièce montre chaque choix (`worn`), ce qui rentre sous l'équipement (`UNDER`), où se pose le sac (`BACKS`) et où se coud l'écu (`CREST`). `body_rig.gd` monte ces pièces sur les os.

- **Sous un capuchon** : la pèlerine et le capuchon ; les mèches qui en dépassent remplacent la coiffure, et la barbe prend sa forme rentrée (`_cap`).
- **Tête nue** : la coiffure entière ; ni pèlerine ni capuchon.
- **Sous un casque** : seulement les nattes qui en pendent (`_pend`). Le casque de niveau 3, fermé, cache aussi la barbe (`CLOSED`).
- **Sous une armure ou une botte** : l'étoffe rentre de quelques centimètres vers l'axe du corps, en pente douce (`tight`, `shaders/body_bend.gdshaderinc`), pour ne pas la percer.
- **Le sac** se voit toujours ; il s'avance ou recule selon le dos qui le porte.

## Ce qui reste lisible

- **Habitants** : chacun a son modèle peint (`src/creatures/folk.gd`), aux couleurs sourdes. Les couleurs vives d'un joueur et son sac le distinguent toujours.
- **Silhouettes** : même taille, mêmes articulations et même cible pour les deux.
- **Équipes à tenue commune** : la tenue, le blason, la cape et le cheval sont communs ; chacun garde son personnage (`person` dans `SLOTS`).
- **Armures** : mêmes formes et mêmes couleurs pour tous ; l'écu, petit, est cousu sur le plastron.
- **Blason** : peint dans l'étoffe ou l'acier par le shader (`crest_*`, `shaders/body_paint.gdshaderinc`), devant et sur le sac.
- **Bouclier** : l'écu y remplace la bosse ou la croix de métal (`CosmeticMesh.shield`, tailles dans `ON_SHIELD`) ; sans blason, le bouclier garde ses ornements.
- **Barque** : le blason est aussi sur la voile, le fanion et le dossier du passeur de la barque qui nous débarque (`boat_view.gd`) ; sans blason, ils restent unis.
- **Navire** : de même sur la voile, la flamme et le banc du navire de la salle d'attente (`ship_view.gd`), qui suit chaque changement.
- **Allié** : en Duo, il porte la tenue et le blason qu'il a choisis ; un triangle rose au-dessus de sa tête le désigne.
- **Couronne** : au-dessus de la tête, inchangée.
- **Chevaux** : la robe s'applique à la monture tant qu'on la chevauche. Sa taille, sa selle et son armure restent celles de sa sorte. Sur une race peinte, elle remplace la couleur du pelage et des crins en gardant leurs nuances et leurs marques ; la corne des sabots et le harnais ne changent pas (`robe`, `crins` et `hoof` dans `src/view/breed_looks.gd`).
- Le test refuse une tenue terne, proche du rose de l'allié ou de la couleur du buste d'un habitant.

## Sauvegarde et réseau

`user://apparence.json`, quelques clés, rien sur la personne. Le client annonce son choix à l'accueil ; le serveur remplace ce qu'il ne connaît pas, n'accepte qu'un choix par partie et envoie l'apparence de tous (message `looks`, hors des instantanés). Celle d'un bot ne dépend que du numéro de partie et du sien. En ligne, on reprend le fichier : l'écran de choix n'est offert qu'à l'écran de départ hors ligne.

## Tests et images

Les pièces sont faites par `tools/concepts/ia/armes/` (voir « Le joueur, ses armures et ses bottes » dans `modeles.md`) : une image par habit, visage, atelier de coiffures et capuchon.

`tests/cosmetics_test.gd` vérifie que chaque choix a ses pièces, pour les deux silhouettes, sous chaque armure. `tools/capture_cosmetics.gd` produit `captures/perso_*.png`. Toutes les formes sont créées par le code : aucun modèle extérieur.

## Peuples verrouillés

Les orcs et les elfes sont prêts mais cachés : `locked` dans `PEOPLES`. L'écran ne les montre pas, les bots ne les tirent pas et le serveur les remplace par un humain (`Cosmetics.allowed`). Pour les offrir à tous, retirer `locked`. Pour un déblocage ou un achat plus tard, il reste à écrire : où sont gardés les noms `unlock` possédés (côté serveur, jamais dans un fichier du joueur), et les passer à `allowed` et à `wardrobe.owned`.

Têtes et oreilles : `tools/blender/perso.py` (`orc`, `elf`). Leur corps est celui d'un humain : la carrure de l'orc reste à tailler dans les nouveaux habits.
