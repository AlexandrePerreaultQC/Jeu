# Modèles peints (Blender)

Tous les modèles sont créés par code dans `tools/blender/`. Les textures aussi, sauf sept matières (sol, murs, toits) tirées de photos en domaine public : `photos.py`, sources dans [credits.md](credits.md). Ambiance de fantastique rustique (formes simples, peinture à gros grain, lumière chaude) avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.

## Refaire

1. `python3 -m venv v && v/bin/pip install bpy pillow scipy`
2. `v/bin/python tools/blender/<script>.py assets/style` (un script par famille, ci-dessous)
3. `godot --headless --path . -s tools/blender/graver.gd` : range tout dans `assets/decor/`, que le jeu lit sans import, avec des formes allégées pour le lointain. Pour ne refaire qu'une famille : `-- --seulement=corps,equipement`. Pour lire les modèles ailleurs que dans `assets/style` : `--depuis=<dossier>`.

| Script | Contenu | Montage dans le jeu |
|---|---|---|
| `photos.py` | photos de matières (à lancer après `textures.py`, dont il remplace sept images), puis `graver.gd` | `src/view/decor.gd` |
| `nature.py`, `textures.py` | l'herbe rase, les images du sol et des murs (arbres, buissons, rochers, champs : « La nature », plus bas) | `src/view/decor.gd` |
| `corps.py`, `equipement.py` | l'ancien joueur, ses armures et ses bottes, remplacés (« Le joueur, ses armures et ses bottes », plus bas) ; `graver.gd` ne les range plus | |
| `perso.py` | les têtes des peuples verrouillés, orcs et elfes (image `perso`) ; le reste n'est plus rangé | `cosmetics.gd` (`PEOPLES`) |
| `monstres.py` | le rocher que lancent les boss (l'ancien troll, l'ancien sorcier, l'ancien chevalier, la chauve-souris et l'araignée ne sont plus rangés) | `zone_things.gd` |
| `gobelins.py` | les anciens gobelins, remplacés par les gens (plus bas ; `DROPPED` dans `graver.gd` ne les range plus) | |
| `autels.py` | les trois autels de brume : socle, bassin, dalles, pierres levées et leurs runes ; sans image, la pierre est peinte par `shaders/power_stone.gdshader` (couleurs : `altar` dans `src/powers/power_looks.gd`) | `src/view/powers/altar_view.gd` |

## Les trois trolls

Le troll des cavernes (mousse), le troll des épaves et le troll des clochers sont bien plus détaillés que les autres et ne viennent pas de `tools/blender/` : `tools/concepts/ia/troll/opus_1.py` (mousse), `opus_2.py` (épaves) et `opus_3.py` (clochers).

1. `python opus_N.py <copie du jeu> <dossier> leger`
2. `python integrer.py <dossier> <mousse|epaves|clochers> <copie du jeu>`
3. `godot --headless --path . -s tools/blender/graver.gd -- --seulement=troll_<thème>,massue_<thème>`

Dans `boss_view.gd`, chaque troll a son entrée de `SHAPES` (pièces, image, massue, lumières) : la figure `troll` est celui de la mousse, `troll_epaves` et `troll_clochers` les deux autres. Pour que le zip Mac reste sous la limite de GitHub, `graver.gd` allège de moitié leurs mailles sauf le visage (`HEAVY_FACE`), réduit leurs images (`HEAVY`, en WebP), ne leur donne pas de formes lointaines et ne range plus le troll d'origine de `monstres.py` (`DROPPED`). Ne pas baisser `LIGHT_SHARE` (`opus_lib.py`) : à 0,30, le torse du troll des clochers se troue.

## Les boss 22 à 25 et leur butin

Les deux sorciers, les trois chevaliers, l'idole d'obsidienne et les trois dragons viennent aussi de `tools/concepts/ia/` (un script par choix, les outils des trolls). Ils gardent les pièces et les articulations du jeu. Python : `pip install bpy pillow scipy meshoptimizer`.

1. `python tools/concepts/ia/sorcier/opus_1.py <copie du jeu> <modèles>/sorcier-1` (de même `chevalier/`, `golem/`, `dragon/`) ; `python tools/concepts/ia/butin/armes.py <copie du jeu> <modèles>/butin` pour les quatre pièces de butin qu'aucun boss ne porte, et `python tools/concepts/ia/butin/reliques.py <copie du jeu> <modèles>/reliques` pour la lame-sangsue, l'écu maudit et la lame de givre (`brouillon` à la fin : plus grossier, en deux minutes ; un nom de pièce : elle seule).
2. `python tools/concepts/ia/integrer_boss.py <modèles> <copie du jeu> sorcier_menhirs` : allège (`alleger.py` : ce que personne ne voit d'abord, puis ce qui se voit le moins ; triangles et parties à garder dans `MODELS`), donne ses noms à la famille et ajoute ce que lancent ses attaques (`projectiles.py`).
3. `godot --headless --path . -s tools/blender/graver.gd -- --seulement=sorcier_menhirs` (une nouvelle silhouette a d'abord besoin de son entrée dans `PARTS` de `boss_flex.gd` : où son buste, sa tête et sa robe plient ; voir `animations.md`)
4. Regarder : `tools/concepts/ia/portraits.gd` (le boss seul, de jour et de nuit), `tools/concepts/ia/butin/photo.gd` (une pièce de butin seule), `tools/capture_attaques.gd` (chaque attaque).

Un boss compte 17 000 à 25 000 triangles et pèse 250 à 390 Ko à télécharger, image comprise, sans formes lointaines (`BOSSES` dans `graver.gd`). Son image de 896 points prend 4 Mo dans la carte graphique : `warmup.gd` ne prépare que les boss présents sur l'île (`boss_versions.gd`). Ses lumières sont dans `SHAPES` (`boss_view.gd`) et `LOOKS` (`dragon_view.gd`), portées par `body_lights.gd`.

## Les races de bêtes

Les vingt-quatre races choisies par Alexandre (`styles.md`) sont faites par `tools/concepts/ia/betes/` : un script par bête, les outils des trolls (`opus_lib.py`), `monture.py` pour le corps commun des chevaux, `visages.py` pour leurs têtes (une entrée de `VISAGES` par tête ; `visage` dans la monture dit la sienne) et `barde.py` pour les armures. Elles gardent les os et les pièces du jeu, donc ses gestes. Python : `pip install bpy pillow scipy numba pyfqmr`. Une race prend une à trois minutes.

1. `PYTHON=<python> tools/concepts/ia/betes/finir.sh <copie du jeu> <dossier> 30.1 30.2` : les modèles, en pleine qualité. Pour le jeu, `MODE=leger` devant : deux fois moins de triangles, sans différence à l'œil (`atelier.py`).
2. `python tools/concepts/ia/betes/integrer.py <dossier> <dossier 2> 30.1 30.2` : donne à chaque modèle le nom de sa race (`CHOSEN`), et aux montures les matières qui prennent la robe du cavalier ; il affiche les couleurs moyennes à recopier dans `LOOKS` (`breed_looks.gd`).
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier 2> --seulement=loup_gris,loup_enchaine`
4. Regarder : `tools/capture_breeds.gd -- --out=<dossier> --races=loup_gris` (de jour, de nuit, de loin, dans chaque robe, montée).

Les pattes d'araignée ont trois os et les ailes deux parties : leurs cotes sont en tête de `src/view/cave_beast_view.gd`, que `grottes.py` relit. Les os des autres sont dans `SHAPES` de `animal_view.gd`.

Ce qui pend à la queue d'une monture sans être des crins (braises, anneaux, rubans) la suit quand elle se lève : `graver.gd` le marque d'après sa place (`TRAIN` dans `src/view/beast_flex.gd`).

Une race pèse environ 230 Ko à télécharger, image comprise. De près elle compte 13 000 à 27 000 triangles (deux à cinq fois plus que l'ancien animal), à 25 m autant que lui, à 50 m moins.

Un tapis de selle est posé à un centimètre du dos : simplifiés chacun de leur côté, le dos le percerait. `maille_fine.gd` reconnaît donc les tapis, les housses et les peaux (`SHEET`), les garde entiers jusqu'à 45 m (`sheet` dans `BEASTS`) et ne dessine plus de loin ce qui se cache dessous. Le test « races » mesure ce que la peau perce encore et les trous (`PIERCED`).

## Les gens

Les personnes choisies par Alexandre (`styles.md`) sont faites par `tools/concepts/ia/pnj/` : un script par sorte, trois choix par script, les outils des trolls (`opus_lib.py`). Elles gardent les os et les pièces du jeu, donc ses gestes. Python : `pip install bpy pillow scipy pyfqmr`. Une personne prend trois à cinq minutes.

1. `python tools/concepts/ia/pnj/bandit.py <copie du jeu> <dossier>/14-3 3 leger` : la version du jeu, deux fois moins de triangles. Sans `leger`, celle des planches.
2. `python tools/concepts/ia/gens.py <dossier> <dossier 2> 14.3` : chaque pièce prend le nom de son modèle (`CHOSEN`) ; ce qu'elle tient est rangé à part (`…_arme`, `…_ecu`).
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier 2> --seulement=bandit_gibet,bandit_gibet_arme`
4. Regarder : `tools/capture_folk.gd -- --out=<dossier> --races=bandit_gibet`, puis en mouvement dans une vraie partie : `tools/film_folk.gd` (un plan de plus = une entrée dans `FOLK_SHOTS`). `planche_jeu.py` et `film_jeu.py` (`tools/concepts/ia/pnj/`) en font une image et un film à montrer, avec les numéros et les noms.

Les habitants des villages (PNJ 1 à 10) viennent de `tools/concepts/ia/habitants/`, avec leurs propres outils : le corps et le visage sont sculptés (`anatomie.py`, `visage.py`), les étoffes sont simulées sur lui (`etoffe.py`, `drapes.py`), puis tout est peint et cuit dans une image (`peinture.py`). Python : `pip install bpy pillow scipy meshoptimizer`.

1. `python tools/concepts/ia/habitants/pnj_04.py 1 <dossier>/04-fermier-1` : le modèle des planches (environ 45 000 triangles, image de 2 048 points), en deux à quatre minutes ; `brouillon` en plus : une minute, pour juger une forme.
2. `python tools/concepts/ia/habitants/leger.py <dossier> <dossier 2> 04-fermier-1` : la version du jeu, 28 000 triangles dessinés. Elle amincit aussi les cuisses là où une jupe ou une tunique les cache, et écarte un peu la doublure de son étoffe : en pleine course, rien ne ressort. Un bouclier ou une arbalète y prend le repère du jeu (`TURNED`).
3. `gens.py <dossier 2> <dossier 3> 4.1`, `graver.gd` et `capture_folk.gd`, comme ci-dessus. `--only=geste` montre ce qu'ils font de leurs mains.

Ce que tiennent le forgeron et le pêcheur, et ce qui est posé devant eux : `python tools/concepts/ia/habitants/outils.py assets/style`, puis `graver.gd -- --seulement=outils,postes`.

Relire de près la tête tournée, le bras levé et la jambe en pleine course : ce qu'un col, une manche ou un ourlet cache au repos se découvre dès que le corps bouge. Pour une tête nue, `soft` (`hair`, dans `coiffes.py`) fait naître les cheveux de la peau ; sans lui, leur bord épais, qu'une coiffe cache, a l'air d'une coque.

Les bras sont cousus au corps : manche et buste partagent la même emmanchure, en plusieurs anneaux, et `src/view/soft_joints.gd` partage chaque anneau entre les deux os. Le creux de l'aisselle change d'un corps à l'autre : le script l'écrit dans `corps.json`, à côté du modèle. Chaque maillage reçoit ses plis par des variables d'instance ; Godot n'en sert que 4096 maillages par défaut, `project.godot` double cette place (`global_shader_variables/buffer_size`). Au pire, une île en montre environ 2 300. Une pièce gauche absente est celle de droite dans un miroir (`packed_mesh.gd`).

Pièges de l'allègement (`alleger` dans `atelier.py`), tous vus sur ces modèles :

- Ôter les faces cachées et souder les sommets avant de réduire. Garder entiers les yeux et les dents.
- Relire sur la pièce d'avant la distance aux bords et les coordonnées des motifs, seulement parmi les faces tournées du même côté (`_avant`) ; sinon les plaques minces prennent des taches pâles en escalier.
- Donner au dos d'une plaque sa propre place dans l'image (`_deplier`) ; sinon elle se couvre de carreaux noirs et gris.
- Une étoffe d'un seul tenant du dos au bras change de repère à l'épaule : sa partie du bras s'appelle `x_bras` et se peint avec la recette de `x`, à la même hauteur (`au_bras` dans `teintes.py`) ; sinon la boue du bas remonte sur l'épaule.
- Les barbes et les cheveux bouclés des premières planches demandent `frise=True` (`coiffes.py`).
- Relire chaque petit morceau après la réduction : un anneau de fil peut perdre un point et dresser une languette. `_reduire` reprend avec plus de triangles ceux qui s'écartent de leur forme (`ECART`) ; `_objet` ramène sur la forme les sommets d'un volume sculpté qui en sont sortis.
- Une couche cachée de près sous une autre (chemise sous la pèlerine) finit par la percer : `couture.py` l'enfonce de 6 mm près du bord et l'ôte plus loin (`_dessous`).

Pièges de la sculpture, qui se voient aussi sur la version entière :

- Une forme fondue (`Field`) ne connaît sa distance que près d'elle ; plus loin elle répond un mètre. Une couche épaisse posée par-dessus est alors tranchée net, avec une tache sombre. `coudre` prolonge la distance (`_prolonge`).
- Un objet dont les faces regardent en dedans se voit au travers dans le jeu, qui ne dessine pas l'envers. `opus_lib.py` le retourne (`inward`) ; un objet ouvert (dent, feuille) doit être fermé.
- Une cape passe par-dessus la cuirasse et sous la pèlerine : lui donner la forme du dessous (`cape(…, over=…)`), sur laquelle elle se pose, et soulever un peu la pèlerine (`cape=…` de `pelerine`).
- L'encolure d'une pèlerine se coupe en ovale (`encolure=…`) ; une coupe à l'horizontale rase les épaules et les aplatit.
- Une coudière doit être plus large que la manche pliée ; vérifier le coude de profil, en marche et en frappe.
- L'étoffe cachée sous une cuirasse ne se garde pas (`p.cache`) : elle suit le bras et ressort par le côté dès qu'il se lève.
- Un brassard ou une sangle qui serre un membre se pose loin du pli (3 cm sous l'aisselle au moins) et prend une matière dure (`boucle…`) : souple, il s'étire avec la peau.
- Les lames d'un soulier d'acier commencent devant la jambe ; derrière, elles percent la jambière à chaque pas.
- Une peau peinte sombre sous le bras (l'ombre du corps au repos) se voit dès que le bras se lève : l'éclaircir (`clair` dans `bandit.py`).
- La main vide est un poing fermé : sa paume est pleine (`poing`), sinon on voit au travers des doigts.

Comparer toujours les deux versions en gros plan (`photos.gd`) : la version du jeu doit rester celle qu'Alexandre a choisie.

Une personne pèse environ 340 Ko à télécharger, image et armes comprises. De près elle compte 20 000 à 40 000 triangles avec ses armes, à 10 m moitié moins, de 20 à 45 m 5 000 à 13 000, plus loin 2 500 à 8 000 ; son image de 768 points prend 3 Mo dans la carte graphique ; les affichages légers la réduisent de moitié (`people_pictures` dans `display_settings.gd`).

## Armes et butin du jeu

Les armes, les boucliers, le carquois, les flèches et le petit butin (bandage, nourriture, potion, jeton d'âme) sont les
propositions choisies par Alexandre le 29 décembre 2026 (51 à 79, section suivante). Ils partagent une image, `armes`.

1. `python tools/concepts/ia/armes/eNN_nom.py <modèles>/NN <choix>`, ou les `.glb` gardés à côté des planches.
2. `python tools/concepts/ia/armes/integrer.py <modèles> <sortie>` : réunit les modèles de `CHOSEN` (modèle, sa place dans
   l'image, le nom de ses pièces dans le jeu).
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=armes`

Changer une arme : sa ligne dans `CHOSEN`. Dans `loot_view.gd`, `WEAPONS`, `SHIELDS`, `ARROWS` et `SMALL` disent quelle pièce
montre quoi ; `LOOKS` donne plusieurs allures à une même arme (le luth : une par île) ; `SIZES` en réduit une. L'image, de
1 536 points, reste compressée dans la carte graphique (S3TC).

## Le joueur, ses armures et ses bottes

Le joueur porte les propositions 73, 74 et 75 : les trois de chaque, au choix dans « Personnaliser » (`personnalisation.md`).
Ses armures sont les 67.1, 68.2 et 69.2 (niveaux 1 à 3), ses bottes les 70.1, 71.1 et 72.3. Scripts dans `tools/concepts/ia/armes/`.

1. `python corps.py <base>` une fois, puis `python jeu_joueur.py <lots> corps_1h … pelerine_3` : chaque habit, visage, série de coiffures,
   capuchon et pèlerine bâti à part, en pleine qualité (la liste des lots est en tête du script ; les `corps_…` d'abord, les autres s'appuient
   dessus). Une à six minutes par lot.
2. `python integrer_joueur.py <lots> <modèles des armures> <sortie> [modèle…]` : allège et nomme les pièces, `<modèle>_<pièce>`. `ARMURE` et
   `CHAUSSE` disent quelle proposition fait quel niveau.
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=habit_brumes_h,armure_1` (`PLAYER` dans `graver.gd` :
   la taille de chaque image).

`player_kit.gd` choisit les pièces, `body_rig.gd` les monte, `soft_joints.gd` et `shaders/body_bend.gdshaderinc` les plient. Pièges trouvés :

- Allégés chacun de leur côté, une étoffe et son galon se percent. `enfoncer` couche l'étoffe sous ce qui la couvre ; `ebarber` ôte les
  pointes d'un galon ; `levre` prolonge un bord sous la pièce suivante, sinon le jour passe par la couture du genou.
- Une étoffe rentre sous l'armure entre deux hauteurs, en pente douce aux deux bouts : une marche au coude ou à l'épaule se voit. Le nuanceur
  ne rentre rien à l'emmanchure (`ARMHOLE`), où buste et bras sont cousus.
- Sous un casque, seules les nattes pendent : des cheveux longs coupés net sous son bord ont l'air d'une planche.
- Une barbe a deux formes, libre et rentrée sous un capuchon (`_cap`), coupée au bord de celui-ci.
- Un corps d'homme et un corps de femme ont le même crâne à l'échelle près (`SKULL`) : coiffures et capuchons ne sont faits qu'une fois.
- Les seize variables d'instance qu'un maillage peut recevoir sont toutes prises (`body.gdshader`) : une de plus demande d'en réunir deux.

Un joueur complet compte 17 à 29 maillages, 27 000 à 43 000 triangles de près.

## Armes et objets proposés (51 et suivants)

Le reste de ce que le jeu montre, refait élément par élément, trois choix chacun. Rien n'entre dans le jeu avant
le choix d'Alexandre. Toutes les propositions sont gardées, choisies ou non : `garder.py <modèles> <sortie>` fait d'un
modèle un `.glb` complet (images dedans, pièces du corps à leur place), rangé à côté de sa planche dans les fichiers du
projet. `refaire.py` fait la même chose pour les propositions 1 à 38, plus anciennes : il relance le script de chacune, puis la
range (les bêtes et les trolls debout, leurs pièces à leur place). `galerie.py` monte une page web avec les planches de
plusieurs éléments, pour les montrer d'un seul lien.
Les armes, le joueur et le butin sont dans `tools/concepts/ia/armes/` ; le décor de village (82 à 92) dans
`village/`, la nature (120 à 128) dans `nature/`, les bâtiments (101 à 110, 141) dans `batiments/`, les meubles (93 à 100)
dans `meubles/`, les lieux isolés (111 à 119), les cavernes (131) et les repaires des boss (132) dans `isoles/`. Pour `armes/` :

- `forge.py` : l'établi (lames, manches, tôles découpées, ligatures, cordages) et les recettes de matières (acier
  corroyé, laiton, os, vert-de-gris, cuir, bois) ; `dessin.py` : entrelacs, runes et rinceaux tracés à plat.
- `eNN_nom.py <dossier> [choix] [brouillon]` : un script par élément. Il écrit `NN-k.glb` et `NN-k.png` (environ
  35 s par choix ; `brouillon` : 6 s, image de 1024). Il faut un Python avec `bpy numpy scipy pillow numba`.
- `planche.py <eNN_nom> <modèles> <planches>` : photographie les choix avec le moteur du jeu (`photo.gd`), seuls puis
  dans la main d'un joueur, et monte la planche ; `groupe.py` : une vue d'ensemble de plusieurs éléments.
- Trois familles, pour pouvoir prendre un ensemble complet ou mélanger : `.1` « Fer des brumes », `.2` « Guilde des
  hauts bourgs », `.3` « Os, corne et mer ».
- Mêmes repères et mêmes tailles que les pièces de `assets/` : poignée à l'origine, pointe vers `-z`, mains aux mêmes
  places. Un modèle choisi remplace donc sa pièce sans toucher aux gestes. Tout est dans le maillage et l'image,
  rien dans un nuanceur : il sert aussi dans Unreal.
- Les armures (67 et suivantes) sont taillées sur un corps d'essai aux mesures du jeu : `corps.py` le bâtit une fois
  (deux minutes, dans `/tmp/w/corps`), `armure.py` a les patrons (`Gilet`, `Epaule`, `Timbre`, `cuirasse`, `tassette`) et
  les fourrures. Pièces : `torse`, `taille`, `casque`, `epaule`, `canon`, `cuisse`, `jambiere` ; `SLOTS` de `photo.gd` dit où
  chacune se pose. Dans la photo, l'étoffe rentre d'un centimètre sous l'armure (`THIN`), sinon elle perce.
- Les bottes (70 à 72) : `bottes.py` ; les matières de cuir, de fourrure et d'étoffe : `teintes.py`.
- Le personnage du joueur : `voyageur.py` (coupe des vêtements sur les corps de `corps.py`), `tetes.py` (visages, cheveux et
  barbes mèche par mèche), `e73`, `e74` (une tête par coiffure, `<choix><h ou f>_<coiffure>`) et `e75` (capuchon, pèlerine
  et sac ; `rentrer` coupe la barbe et les mèches au bord du capuchon). Les étoffes que le jeu reteint portent les noms
  de zones `tunique, galon, braies, chaperon, peau, cheveux` ; toute autre matière doit s'appeler autrement.
- Le butin au sol (76 à 81) : `butin.py` (verre, liquides, toiles, flammes) et `menuiserie.py` (planches, pentures). Le
  coffre est en deux pièces, `coffre` et `couvercle`, dont l'origine est la charnière. Une matière `lueur…` s'ajoute à la
  lumière du jour : la peindre sombre, sinon elle devient toute blanche.
- La nature : une version de plus d'un élément est un script de plus au même numéro (`e124_plus.py`, `e124_realiste.py`) ;
  `garder.py` réunit leurs choix. Les rochers réalistes (124.4 à 124.6) viennent de `nature/roches.py` : un volume de petits cubes
  taillé selon les cassures de la pierre, sa peau allégée et dépliée, puis une image peinte d'après le volume (couches, usure,
  lichens, mousse). Il faut en plus `pip install scikit-image xatlas fast-simplification`.
- `photo.gd` sait poser un objet dans la main (`main`), au sol comme dans une partie (`sol`), sur un corps proposé
  (`personne`), ou montrer ce que le jeu a aujourd'hui (`jeu`, `decor`, `coffre`).
- Le moteur éclaircit et bleuit : peindre les gris, les rouges et les laitons plus sombres et plus chauds que voulu.

## Lieux isolés, ponts, cavernes et repaires proposés (111 à 119, 131, 132)

Dans `tools/concepts/ia/isoles/`, avec les outils de `village/`. Chaque lieu est bâti sur les blocs pleins et aux mesures du jeu
(`home_catalog.gd`, `place_catalog.gd`, `lair_catalog.gd`, `cave_catalog.gd`), pour pouvoir y prendre leur place.

- Des maisons et des camps : `abandon.py` (planches arrachées, toits percés), `bois.py` (scierie), `ruine.py` (un mur épais bâti pierre à
  pierre, cassé où l'on veut), `epave.py`, `camp.py` et `chasse.py`. `oiseaux.py` : le gibier d'eau (colvert, tadorne, sarcelle…).
- `ponts.py` : trois longueurs du jeu (13, 18 et 24 m) par style.
- `grottes.py` : la roche. `Grotte` creuse une salle et sa galerie dans un volume de petits cubes, puis en tire le dedans, le dehors et
  une maquette ouverte ; `mine.py`, `temple.py` et `cristaux.py` la meublent.
- `colosses.py` : les grandes sculptures des repaires (visages, chevaliers, crâne, poing) ; `anciens.py`, `necropole.py` et `colosse.py` ont
  chacun `arene`, le lieu entier, et `PIECES`, ses morceaux aux tailles de `PlaceCatalog.PROPS` (menhir, mur, tombe, tertre, relique…).
- Tous sont en jeu (30 décembre 2026) : « Les lieux à ciel ouvert » et « Ponts, chalet, scierie, repaires et grottes », plus bas.
- La planche d'un lieu a trois rangs : le lieu entier, ses morceaux côte à côte, des détails. `"sans"` dans `photo.gd` cache des parties
  d'un modèle, et leurs lumières avec elles. `COLONNES=1` met une vue d'ensemble en colonnes, pour des photos très larges.

## Décor, lumières et meubles du jeu

Le décor de village (82 à 92), les coffres et les meubles (93 à 96) sont les propositions choisies le 29 décembre 2026 : un
modèle par objet dans `assets/decor/objets`, une famille par lieu (`src/world/island_styles.gd`).

1. `python tools/concepts/ia/village/alleger_objet.py <modèles> <images> <sortie> [nom…]` : ôte ce qu'on ne voit pas, calcule
   les formes lointaines et relève les teintes trop sombres pour la lumière du jeu (`LIFT`, `WARM` ; `SANS_BLEU` pour les
   meubles, que l'ombre des maisons bleuit). `OBJETS` dit de quelle proposition vient chaque nom, et où est son origine.
   Les feux du modèle (`flames`, `halos` et `pools` de son `.json`, écrits par son script) sont rangés avec lui :
   `light_plan.gd` les allume où qu'on le pose.
2. `godot --headless --path . -s tools/blender/graver_lieu.gd -- --objets=<sortie> [--images=<images>]`
   Ensuite `images_loin.gd` et `images_loin.py` (même dossier, mode d'emploi en tête) : ils redressent les images que la simplification étire sur les formes lointaines, qui sinon « bougent » quand on s'approche. Puis `boucher_loin.gd`, qui bouche les trous de ces formes (un banc perdait ses planches dès 10 m) et double les toits dont les tuiles laissent voir le ciel (`LINED`) ; contrôle : `tests/far_forms_test.gd`. Il garde aussi tous les verres d'un vitrail (`WHOLE`), sinon fondus en une seule couleur. Une maison à étage passe en plus par `poser_rampe.gd` (main courante et barreaux de l'escalier). Enfin `tasser.gd`.

Dans le jeu : `prop_looks.gd` dit quel modèle montre quoi, `prop_model.gd` les déplie, `prop_field.gd` les sème (dessinés à
part de près, réunis par carré de loin) et `home_fittings.gd` étire un meuble jusqu'à la boîte que connaissent les règles.
Les formes lointaines des meubles commencent plus tôt (`FAR_DEDANS`), et ils s'effacent avec l'intérieur des maisons.
Contrôle : `tests/props_test.gd`. Images : `tools/capture_props.gd`.

Le comptoir, l'estrade, les séparations et le foin de l'écurie, la meule des champs (97 et 100) viennent de
`meubles/pieces.py <sortie> [pièce_k …]` : il refait la planche et n'en garde que la pièce, à son origine. L'estrade n'est pas un
meuble du plan : `HomeFittings.items` l'ajoute.

### Les lieux à ciel ouvert

Tours et chapelles en ruine, épaves, campements, camps de bandits et bivouacs (113 à 118) : un modèle entier par sorte et par
famille, « maison_<sorte>_<famille> », comme une maison (`PropLooks.HOUSES` ; `HomeFamilies.OUTSIDE` dit quelle famille va où).

1. `python tools/concepts/ia/isoles/lieux.py <sortie> [sorte_k …]` : le modèle de la planche, sans le coffre (le jeu dessine le
   sien) ni ce qui se trouve à sa place, posé au niveau du sol des règles. Il fait aussi les éboulis et le mât abattu, posés à côté.
2. `alleger_objet.py`, puis `graver_lieu.gd`, comme pour le décor. De loin, un grand morceau de mur ne disparaît jamais.

`PropLooks.HELD` : les meubles que le modèle montre déjà ; leur boîte, dans `home_catalog.gd`, est à la même place. Ce qu'une
famille a de grand hors des blocs du catalogue (les bras du kraken de l'épave 3) devient un bloc plein dans `HomeFamilies.PARTS`.

### Ponts, chalet, scierie, repaires et grottes

Choix du 30 décembre 2026 : la famille du lieu pour les ponts, le chalet et la scierie ; une arène par boss, une allure par grotte.

- **Ponts** : `isoles/ponts_du_jeu.py`. `src/world/bridge_catalog.gd` dit le style, la longueur, la bosse ou le creux du tablier
  (`rise`, suivi par `sim_ground.gd` et par les collisions) et les blocs des côtés. Un pont du rivage par île au moins.
- **Chalet et scierie** : `batiments/abandonnes.py` reprend le dehors des planches 111 et 112 sur le plan du jeu (portes, fenêtres libres,
  cour dégagée) et le dedans des autres maisons. Se bâtissent comme les maisons (`plans.gd`, `maisons.py`).
- **Repaires et grottes** : `isoles/repaires_du_jeu.py` (`MORCEAUX`). `src/world/lair_themes.gd` (`THEMES`) dit quel modèle dessine chaque
  objet, ce qui se dresse dans la salle, les feux, les étais et l'entrée d'une grotte ; `SOLIDS`, ce que la simulation en connaît.
  Le cercle des anciens est aux sorciers, la nécropole aux chevaliers, la carcasse du colosse au troll ordinaire (les deux autres trolls ont
  leur salle, `lair_room_settings.gd`) ; la mine aux gobelins, le temple aux araignées, les cristaux aux chauves-souris.
- `props_test.gd` vérifie que tout ce qui se dresse dans une salle à hauteur d'homme est dans un bloc connu. Les étais
  et les entrées des grottes, minces et contre la roche, n'ont pas de bloc, comme les réverbères ; leur passage est libre.

## La barque du débarquement

La 129.2, choisie le 30 décembre 2026, sans son cygne ni ses lanternes, dans les matières du décor de village : la coque, trois voiles
(une par couleur, pour la vidéo d'intro), les places du blason et la nappe invisible qui garde la mer hors de la cale.

1. `python tools/concepts/ia/bateaux/e129_barque.py <modèles> 2` (`IMAGES=<images>` : celles de `matieres_village.py`)
2. `python tools/concepts/ia/bateaux/barque_du_jeu.py <modèles> <images> <sortie>` : allège, réchauffe les teintes (`CHAUD`), reteint les voiles (`VOILES`).
3. `godot --headless --path . -s tools/blender/graver_lieu.gd -- --objets=<sortie>`, puis `tasser.gd`.
4. Regarder : `tools/capture_landing.gd -- --blasons=tour,soleil,aucun`.

Le blason (`wear` dans `src/view/boat_view.gd`) : trois parties du modèle, `blason_voile`, `blason_fanion` et `blason_dossier`, qui épousent la
toile et le bois, l'image entière sur chaque face (points d'image de 0 à 1) ; le jeu y met celle de `Cosmetics.CRESTS`. Leur place et leur taille :
`ECU_…` dans `e129_barque.py`. Il n'y a rien à refaire pour un blason de plus, ni pour un autre moteur.

## Le navire de la salle d'attente

La 130.2, choisie le 30 décembre 2026, sans cygne, tapis ni lanternes, avec notre blason. Même chemin que la barque, dont elle reprend l'outil :

1. `python tools/concepts/ia/bateaux/e130_navire.py <modèles> 2` (`IMAGES=<images>`)
2. `python tools/concepts/ia/bateaux/navire_du_jeu.py <modèles> <images> <sortie>` : `FORMES` dit la finesse de chaque pièce, de près puis de loin.
3. `graver_lieu.gd`, puis `tasser.gd`, comme la barque.
4. Regarder : `tools/capture_voyage.gd -- --blasons=tour,soleil,aucun` (`--vues=…` : `VIEWS`).

Pièces, blasons et flamme : `PIECES`, `CRESTS` et `FLAG` dans `src/view/voyage/voyage_settings.gd` ; `wear` dans `ship_view.gd`. Leur place et leur
taille sur le modèle : `ECU_…` dans `e130_navire.py`. Les ponts et l'escalier sont ceux des marins (`voyage_settings.gd`) : ne pas les déplacer.

## Le mannequin d'entraînement

La 140.1, l'homme de paille, choisi le 30 décembre 2026 : un corps d'une seule pièce sur le squelette du jeu, dont les membres restent d'un bloc.

1. `python tools/concepts/ia/bateaux/e140_mannequin.py <modèles> 1`
2. `python tools/concepts/ia/bateaux/mannequin_du_jeu.py <modèles> <images> <sortie>` : cuit ses matières dans une seule image (teintes : `CHAUD`).
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=mannequin` (`STUFFED` : côté de l'image), puis `tasser.gd`.
4. Regarder : `tools/capture_training.gd -- --mannequin`.

Dans le jeu : `DUMMY_BODY` dans `src/training/lessons.gd`. Pour donner un tel corps à un autre combattant : `bodies` de `match_view.gd`.

## Le convoi, la météorite, la couronne et le rituel

Choisis le 30 décembre 2026 : les trois chariots (133.1 à 133.3), la météorite 137.1, la couronne 138.2 et le rituel 139.1.

1. `python tools/concepts/ia/divers/e133_convoi.py <modèles>` et ses voisins, ou `essai.sh` (`IMAGES=<images>`).
2. `python tools/concepts/ia/divers/divers_du_jeu.py <modèles> <images> <sortie>` : allège. Tout est dans ses tables : les parties et les
   formes lointaines (`MODELES`), les matières remplacées (`REMPLACE`), les teintes et l'éclat pour la lumière du jeu (`LUMIERE`, `ECLAT`).
   Les chariots prennent les matières du décor de village ; le reste a les siennes, la famille « divers ».
3. `godot --headless --path . -s tools/blender/graver_lieu.gd -- --objets=<sortie>/village`, puis `--objets=<sortie>/divers --images=<images>`, puis
   `--decor=<sortie>/decor` (le feu et la suie, images de shader), puis `tasser.gd`.
4. Regarder dans le jeu : `tools/capture_divers.gd` (mêmes options que `capture_beauty.gd`).

Dans le jeu :

- **Chariot** (`src/view/cart_view.gd`) : `LOOKS` dit lequel part de quelle sorte de lieu (`island_styles.gd`) : 3 de la rive, 2 d'une ville haute, 1
  d'ailleurs. Le départ est le premier endroit où le client a su le convoi en route (`MatchClient.convoy_from`) ; le serveur n'en dit rien de plus.
- **Cratère** (`src/view/meteor_view.gd`) : chaque sommet est posé à la hauteur du relief sous lui, sur un autre cœur, pendant la chute ; la suie et la
  lave sont des morceaux du terrain lui-même (`ground_patch.gd`). L'herbe rase et les petites choses du sol y disparaissent (`shaders/scorched.gdshaderinc`),
  pas les hautes herbes ni les buissons, qui cachent un joueur.
- **Rituel** (`src/view/ritual_view.gd`) : lumière seule depuis le 30 décembre, à la demande d'Alexandre (`HEIGHT`, `HEIGHT_AT_START`, `FADE_AT_START` : elle monte et s'avive). Les modèles 139.1 (`rituel_*`) restent dans le dépôt, sans être affichés.

## Les bâtiments

Les maisons (101 à 106), les ouvrages des villes (107, 108, 141), le château et son trône (109, 110) sont les propositions choisies
le 29 décembre 2026. Un bâtiment du jeu est redessiné sur son plan, avec les outils des planches : murs, portes, fenêtres, toits et
étages tombent où la simulation les met.

1. Maisons : `godot --headless --path . -s tools/concepts/ia/batiments/plans.gd -- --out=plans.json` écrit le plan de chaque forme
   (`BuildingPlan`), puis `python tools/concepts/ia/batiments/maisons.py` bâtit `maison_<forme>_<famille>`, dedans compris
   (`plan_de_maison.py` ; `chaumieres.py`, `bourgs.py`, `manoirs.py`, `tavernes.py`, `fermes.py` : un fichier par sorte).
2. Ouvrages des villes : `ouvrages.py` (églises, beffrois, remparts et portes en morceaux). Château et trône : `forteresse.py`.
3. `de_loin.py` tire de chacun deux formes lointaines de la même couleur : à 26 m, puis à 75 m.
4. `python tools/concepts/ia/village/alleger_objet.py …`, puis `graver_lieu.gd -- --objets=…`, comme le décor de village.

| Je veux changer | Où |
|---|---|
| Quel style de maison va à quel village (un seul par village) | `LOOKS`, `KIND_LOOKS` dans `src/world/home_families.gd`, `family` et `others` des styles de `town_catalog.gd` |
| Ce qu'un style ajoute au plan (avant-toit, balcon, appentis : on y marche, on s'y cache) | `PARTS` dans `src/world/home_families.gd` |
| Quelles maisons ont leur modèle | `HOUSES` dans `src/view/prop_looks.gd` |
| Quelles villes ont une enceinte et une église, et de quel style | `WORKS` dans `src/world/town_catalog.gd`, `TIERS` dans `church_plan.gd` |
| Comment les morceaux s'assemblent | `src/view/town_works.gd`, `src/view/castle_works.gd` |

Une taille de `home_catalog.gd` ou de `deck_plan.gd` changée, il faut rebâtir les modèles touchés. Contrôle : `tests/props_test.gd` (chaque
maison contre son plan : ouvertures libres, meubles hors des murs, toit au ras de ce qu'on foule).

## La nature

Arbres, rochers, pierres, buissons, herbes, cultures et petites choses du sol (120 à 128) sont les propositions choisies le
29 décembre 2026 : un modèle par plante dans `assets/decor/nature`, à trois formes (de près, à mi-distance, de loin), plus une
silhouette peinte pour les arbres à l'horizon.

1. `python tools/concepts/ia/nature/alleger_nature.py <modèles> <images> <sortie> [nom…]` : allège, calcule les formes lointaines et
   les silhouettes, relève les teintes (`CLAIRS`). `<modèles>` et `<images>` viennent des scripts `e120_…` à `e128_…` et
   `e144_petites.py`. Une forme lointaine cache un joueur debout autant que celle de près (`HOMME`) : l'outil dit la part gardée.
2. `godot --headless --path . -s tools/blender/graver_nature.gd -- --de=<sortie> --images=<images>`

Dans le jeu : `nature_looks.gd` dit quelle plante pousse où, à quelle taille, sous quelle teinte et jusqu'où se voit chaque forme ;
`nature_model.gd` les déplie ; `nature_view.gd` ne dessine que celles qui sont devant la caméra. Une plante de plus : son modèle par
l'outil, puis son nom dans `MODELS` et dans la table de son espèce (`TREES`, `BUSHES`, `CROPS`…) ; pour une petite chose du sol, dans
`DETAILS` de `ground_style.gd`. Le jeu l'enfonce de lui-même au bord d'une falaise (`planted`).
Contrôles : `tests/nature_test.gd` (ce que cache chaque forme, taille des petites choses), `tests/grounded_test.gd` (rien ne flotte),
`tests/view_test.gd` (un affichage allégé ne cache pas moins).

## Les lieux d'un seul tenant

Les villages côtiers (39.1 et 39.3) sont chacun un seul grand modèle, fait par les scripts de `tools/concepts/ia/lieux/` : 255 000 et 305 000 triangles de près, rangés dans `assets/decor/lieux/` (4,1 et 5,3 Mo, plus 1,6 Mo de matières pour les deux). Outils de plus : `pip install meshoptimizer embreex`.

1. `python jeu.py coques <images> <dossier>` (pour la baleine, ajouter le dossier des os) : le modèle, ses lanternes et ses boîtes, version du jeu : portes ouvertes et intérieurs. Les images de matières et les os se refont avec `matieres.py` et `ossements.py`.
2. `python plans.py <dossier> <copie du jeu>/src/world/coast_layouts.gd` : maisons, murs, relief et chemins.
3. `python alleger_lieu.py cote <dossier>/coques.glb <dossier>/coques.json <sortie>/coques 20` : remet à l'endroit les faces retournées, ôte celles qu'aucune caméra ne peut voir (une minute par lieu), recoupe le modèle en cases de 12 m et calcule trois formes lointaines (à 13, 30 et 70 m). Une case est un seul dessin, quelles que soient ses matières. L'outil s'arrête si une matière perd plus de 12 % de sa surface ou de sa clarté de loin (`LOSS`), ou si l'on voit au travers d'une maison par sa porte ouverte (`HOLES`) : voir « Ce qui change de loin » plus bas.
4. `godot --headless --path . -s tools/blender/graver_lieu.gd -- --lieu=<sortie>/coques [--images=<images>]` : range la ressource ; avec `--images`, refait aussi l'image des matières de la famille, une couche par matière (`shaders/site_common.gdshaderinc`).

Ce qui change de loin (réglages en tête de `alleger_lieu.py`) :

- les faces qu'on ne voit pas d'au moins la moitié de la distance partent (le dessous des planchers, les recoins). Une pièce où l'on entre garde pourtant ses murs, son plancher et son fond à toute distance (`rooms`) : sa porte est ouverte, et sans eux le jour passerait au travers ;
- une planche ou une pierre garde sa largeur : l'écart permis est une part de son épaisseur et de sa largeur (`SLICE`). Cordes, ferrures et poissons peuvent disparaître (`LOOSE`) ;
- les touffes d'herbe et les toiles rayées ne sont ni simplifiées ni fondues (`KEPT` : la part des touffes gardée à chaque distance) ;
- deux matières qui se touchent ne partagent pas leur arête (2 mm d'écart suffisent) : de loin, une face dont les coins n'ont pas la même matière est retirée ;
- l'ombre peinte dans les joints se fond dans le ton moyen de la pièce. Ce second ton est rangé dans `UV2.x` (`away`) ; le shader passe de l'un à l'autre entre 6 et 13 m (`FADE`).

La couleur d'un sommet est son ton (rouge) et ses parts de rouge et de vert (vert, bleu) ; l'alpha est le numéro de sa matière. L'intérieur d'une maison garde 35 % de l'ombre peinte (`DIM`, `jeu.py`), sinon il y fait noir. L'affichage léger réduit de moitié les images des matières (`place_pictures`, `display_settings.gd`).

Une matière de plus : son image dans `matieres.py`, son nom à la fin de sa famille dans `SETS` (`alleger_lieu.py`), puis refaire tous les lieux de cette famille. Le modèle d'origine est un `.glb` ordinaire, avec des matières nommées : il s'ouvre aussi dans un autre moteur.

### Les montagnes du dragon

47.1 l'Escalier des géants (`escalier`), 47.2 le Glacier aux ossements (`glacier`) et 47.3 les Orgues de l'aurore (`orgues`) : même principe, mais le lieu se joue. Le sentier, ses dix colonnes, la placette et le plateau sont à la même place sur les trois ; le reste de chacune est à elle. Dossiers : `images` (`matieres.py`), `os` (`ossements.py`, `gardiens.py`) et `T`, un dossier de travail.

1. `python jeu_montagne.py <escalier|glacier|orgues> terrain-47.json.gz <images> <os> T` : le modèle et ses pièces à part (gardiens, feux, porte, bêtes de la stèle, nid, œuf, cœur, roches qui flottent), une minute chacune. `terrain-47.json.gz` est le relief d'origine, relevé une fois pour toutes ; il ne se refait pas.
2. `python jeu_montagne.py plan terrain-47.json.gz T <copie du jeu>/src/world/dragon_layouts.gd`, puis `godot --headless --path . -s tools/blender/graver_sol.gd -- --dossier=T` : le plan commun aux trois et le sol exact de chacune. À refaire dès qu'une montagne change.
3. `python alleger_lieu.py montagne T/<nom>.glb T/<nom>.json <sortie>/<nom>`, puis `graver_lieu.gd` comme plus haut.
4. `tests/peak_test.gd` et `tests/climb_test.gd`, puis `tools/capture_dragon.gd` pour comparer aux planches `designs/ia/47-montagne/`.

Une pièce à part passe par les mêmes étapes, seule et dans son propre repère (`parts`) : `src/view/site_part.gd` l'éveille, la tourne, l'étire ou y fait courir un feu. Dans l'image d'un rocher ou de la neige, le motif se pose d'après l'endroit (`laid`), pas d'après la maille : elle s'allège sans que rien ne glisse. Vue du pied, une montagne compte 70 000 à 175 000 triangles et une centaine d'appels de dessin, soit moins que l'île autour d'elle.

## Le poids des pièces

Le zip Mac approche la limite de GitHub (104,8 Mo). Les outils qui gravent rangent donc chaque pièce, et chaque case d'un lieu, tassée (`src/view/packed_mesh.gd`) : trois à quatre fois moins lourde que la ressource ordinaire, à moins d'un millimètre près. Le jeu les déplie toutes derrière l'écran de chargement, sur tous les cœurs (`Body.prepare()`, `SiteModel.prepare()`). Les images des races, des gens, des trolls et des boss sont en WebP (`Decor.pack_picture`) ; les grandes images du décor gardent leurs blocs S3TC (`Decor.pack_blocks`).

**Après avoir gravé quoi que ce soit, ou réuni une branche qui l'a fait** : `godot --headless --path . -s tools/blender/tasser.gd` (moins de 30 s). Il range tout au format d'aujourd'hui, sans rien changer à l'image, et comprime au plus fort, ce que les outils qui gravent ne font pas : le moteur ne lit ce réglage qu'à son démarrage. Ce qui n'y gagne rien n'est pas touché ; le relancer ne coûte rien. Le format d'avant le 29 décembre 2026 se lit encore. Si git signale un conflit sur une pièce de `assets/decor/corps`, garder celle de la branche qui l'a refaite, puis lancer `tasser.gd`.

| Le 29 décembre 2026 | Avant | Après |
| --- | --- | --- |
| Corps, tenues, armes, bêtes (844 pièces) | 19,9 Mo | 14,9 Mo |
| Villages côtiers et montagnes du dragon | 24,6 Mo | 17,9 Mo |
| Images du décor | 21,1 Mo | 17,7 Mo |

## Godot et Unreal

Règle d'Alexandre (28 déc. 2026) : un nouveau modèle 3D doit pouvoir servir dans Godot et dans Unreal. `tools/portable/exporter.sh <modèle> <dossier>` sort n'importe quelle personne de `folk.gd` telle que le jeu la montre, en une quinzaine de secondes :

- `relever.gd` prend au jeu ses pièces, leurs parts de souplesse et ses gestes (repos, habitude, marche, course, garde, coups ou tir, mort), avec son allure et son maintien à elle ;
- `rendre_portable.py` en fait un seul corps souple sur un squelette aux noms d'Unreal, des images PBR, un `.glb` (partout), un `.fbx` (Unreal) et un `LISEZ-MOI.md` avec la durée, la vitesse et l'instant d'impact de chaque geste.

À faire quand le modèle est gravé et que ses tests passent. Il faut un Python avec `bpy` (Blender 5) ; `IMAGE=<image de gens.py>` garde l'image d'origine, plus fine que celle du jeu. Dans un modèle, ne rien faire faire au seul shader du jeu : ce qui bouge doit tenir à une articulation (ou pendre sous la ceinture, ce que l'outil rend par des os `skirt_…`).

Vérifié : validateur glTF officiel sans erreur, `.glb` et `.fbx` relus dans un projet Godot vide. Jamais essayé dans Unreal. Pas encore rendus : les couleurs teintées par le jeu (`tunique`, `peau`…, l'outil le dit), les lumières portées, les bêtes, montures, trolls et boss, qui ont d'autres os.

## Outils communs

Les outils communs (formes fondues, peinture, cuisson) sont dans `forme.py`.

## Vues de loin

`graver.gd` donne à chaque pièce trois formes plus simples, pour 8, 20 et 45 m (`tools/blender/maille_fine.gd` ; réglages en tête : `PEOPLE`, `BEASTS`). Chaque morceau est simplifié à part : Godot, lui, ôte d'un coup les morceaux détachés, et une personne perdait sa barbe, son chapeau ou sa tête à 20 m. Une mèche ou un brin devient un losange, une lame mince garde ses deux faces, et ce qui ne se voit plus (`gone`) disparaît.

Après un changement de ces réglages, sans les sources : `godot --headless --path . -s tools/blender/lointain.gd [-- --modeles=bandit_gibet]`. Il ne refait que ces formes ; pour les plis, il faut regraver.

## Articulations souples

Les personnes (`folk.gd`) n'ont pas de pièces qui tournent d'un bloc : `src/view/soft_joints.gd` donne à chaque sommet deux parts, rangées dans sa couleur par `graver.gd`, et `body.gdshader` le tourne d'autant. Rien à faire dans la sculpture, sauf respecter les pivots du jeu. Les réglages sont en tête de `soft_joints.gd` (`HUMAN`, `SKIRT`) ; après en avoir changé un, regraver les modèles.

- **Épaule** : la manche reste cousue au buste à l'emmanchure et suit le bras plus bas. Le creux de l'aisselle vient du `.json` du modèle.
- **Poignet** : l'avant-bras et la main se partagent le même pli ; une manche large ne suit pas la main (`cuff`).
- **Buste** : ce qui est posé sur les épaules (châle, cape, fourrure) suit les bras comme la manche qu'il couvre (`over`) ; le flanc, coincé entre le bras et le corps, ne bouge pas (`flank`).
- Deux mots du `.json` d'un modèle changent son épaule (`joints_of`) : `"bras_nus": true` pour des bras sans manche (`BARE`), `"cape": true` pour une cape qui pend derrière les bras au lieu de couvrir les épaules (`CLOAKED`) ; sans lui, un bras levé tire son bord en pointes. Pour les gens choisis, ils se mettent dans `CHOSEN` de `gens.py`.
- **Ce qui pend** : une grande facette ne plie pas, et la doublure ou la jupe du dessous sort alors au travers. `graver.gd` coupe donc en deux, autant qu'il le faut, les arêtes plus longues que `CREASE` à la taille et dessous (`refined`) : une cape allégée n'a rien à prévoir pour cela. Les formes lointaines gardent assez de ces facettes : vues à 10 et 22 m, les capes marchent encore sans fente. La couleur d'un sommet ne garde ses parts qu'à 4 mm près : `body.gdshader` (`hung`) recalcule celles d'une étoffe à sa place, sinon deux tissus superposés se croisent. Une plaque dure, elle, reste d'un bloc : celle qui est tout entière sous une cape est à retirer de la version légère (`LEGER`), sinon un de ses coins perce le tissu en marche.
- **Cou** : le bas de la gorge, d'une barbe, d'une capuche ou d'un voile reste au buste quand la tête tourne (`neck`).
- **Taille** : de 0,82 à 1,07 m (`WAIST`), le corps passe du bassin à la poitrine, et la jupe plie comme le buste. La ceinture ne s'ouvre pas ; une cape, une veste ou un manteau ne croise pas la robe qu'il couvre. Ce que porte la poitrine (hotte, couverture roulée, plateau, vielle) se déferait : donner ses boîtes dans `charge` (`CHOSEN` de `gens.py`, deux coins par boîte), et chaque morceau qui y a son milieu reste d'un bloc. Une pièce dure qui dépasse 1,07 m tient déjà d'elle-même à la poitrine.
- **Sous la ceinture** (0,90 m), tout pend : jupes, robes, pans de manteau. Chaque panneau, devant et derrière, est un fil tendu que le genou et le talon poussent, puis qui retombe d'aplomb (`SKIRT`). Une jambe qui s'écarte soulève son côté, et une cuisse levée écarte le tissu qui la touche (`THIGH`, son épaisseur est lue sur le modèle). Sur un corps couché, l'étoffe se rabat sur les jambes (`lie`) ; sur le côté, elle s'y pose (`flat`).
- Les matières dures (`HARD` : métal, bois, os…) prennent les parts du milieu de leur morceau : une boucle ne se tord pas. `metal_maille` plie comme une étoffe.

Contrôle : `tools/test.sh` (cas `plis`). `tools/percees.gd` mesure les morceaux de jambe qui percent l'étoffe, en marche, en course et dans les chutes, et range les pires dans une image : à lancer après avoir gravé une jupe. Pour voir de vrais pas du jeu : `portrait_habitant.gd -- --modele=<modèle> --out=<image> --allure=1.6:6` (vitesse, nombre d'images par foulée).

## Le maintien

Qui a les mains prises (une canne, un luth, un sac de grain) a une entrée dans `BEARINGS` de `src/view/bearing.gd` : où est chaque main, vers où pointe ce que tient la droite, ce qu'il en reste en courant, et un geste (`act`) refait de temps en temps, en jouant (`"when": "music"`) ou au champ (`"when": "field"`). Il se pose par-dessus la marche et s'efface quand la personne se bat, travaille ou dort. Les mots sont expliqués en tête du fichier.

- Partir de la pose des planches : `mains`, `coudes`, `arme` et `arme_haut` du `.json` du modèle sont dans le même repère.
- Un objet de la main gauche fait corps avec elle : il penche avec l'avant-bras. Pour lever une chope sans la renverser, garder l'avant-bras dans le même sens.
- Un poing sur la hanche doit la toucher : lire la planche `geste` ou `face` de `capture_folk.gd` avec `--agrandi=3`.

## Pièces articulées

Les boss plient au coude, au genou et à la cheville sans pièces séparées : `src/view/hinges.gd` donne les points de pli, `graver.gd` range un poids par sommet et `body.gdshader` plie la pièce.

Le corps se plie au coude, à la taille, au genou et à la cheville (`docs/animations.md`). Les cotes des articulations sont en tête de `corps.py`, et les mêmes dans `body_parts.gd` (`ELBOW`, `WAIST`, `ANKLE`) : les changer aux deux endroits. `graver.gd` coupe seul les armures et les tenues à la taille (`…_bas`) ; les bottes sortent en deux pièces (`botte_N`, `pied_botte_N`).

## Couleurs

Le début du nom d'une matière dit comment le jeu la traite (`ZONES` dans `graver.gd`, shader `body.gdshader`) :

- `tunique`, `galon`, `braies`, `chaperon`, `peau`, `cheveux`, `robe`, `crins`, `tapis` : peintes en gris, teintées par le jeu. Ne pas commencer ainsi le nom d'une matière déjà colorée.
- `metal…` : brille. `lueur…` : éclaire dans le noir. Tout autre nom : couleur peinte telle quelle.

## Ajouter

- Une arme : une ligne dans `CHOSEN` de `tools/concepts/ia/armes/integrer.py` (modèle à la poignée à l'origine, pointe vers -z, le fil selon x) et une entrée dans `WEAPONS`. Une lame à un seul tranchant le tourne vers +x (à ajouter à `ONE_EDGED`, `tests/gestures_test.gd`) ; un fer tourné vers -y, comme une hache, se déclare par `edge` dans `CARRY` (`gestures.gd`).
- Un animal : une entrée dans `SHAPES` (ses os), ses races dans `BREEDS` (`creatures.md`) et leur script dans `tools/concepts/ia/betes/`.
- Une personne : une ligne dans `LOOKS` de `folk.gd` (`creatures.md`), son numéro dans `CHOSEN` de `gens.py`, sa taille d'image dans `FOLK` de `graver.gd`, et son script dans `tools/concepts/ia/`.

- Une petite bête (oiseau, poule, poisson) : « Bêtes de ferme, de cour, du ciel et de l'eau », plus bas.

## Voir

`tools/capture_characters.gd` (`--only=face,metiers,dos,armes,rares,petites_betes,grandes_betes,renard,grottes,boss`) pour les modèles seuls, `tools/capture_beauty.gd` pour le jeu.

Coût, calcul sans carte graphique, île 1 : le décor peint demande 1,6 à 2,1 fois plus de temps par image que l'ancien ; les personnages, armes et bêtes en ajoutent environ 3 % (vue `combat`). Jamais mesuré sur une vraie carte graphique.

## Bêtes de ferme, de cour, du ciel et de l'eau (134, 135, 136)

Alexandre a gardé les trois variantes de chacune ; le rang du lieu est à la fin du nom (`brebis_3` au rivage, `_2` dans les hauts lieux, `_1` ailleurs). Un élevage, un village, une volée ou un banc n'en a qu'une (`of_beasts` et `of_village`, `src/world/island_styles.gd`). Il n'y a pas d'agneau dans le jeu ; les chats restent une forme simple, faute de modèle.

    python tools/concepts/ia/fermiers_betes/integrer_betes.py <designs/ia> <sortie> [noms]
    godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=<noms>
    godot --headless --path . -s tools/blender/tasser.gd

- **Brebis et chiens** ont des os, comme les autres bêtes (`animal_view.gd`, `beast_flex.gd`, `beast_manners.gd`) ; environ 10 000 triangles de près, et les formes lointaines de `maille_fine.gd`.
- **Poules, oiseaux, poissons** tiennent chacun en une maille par pose et par distance (`_pres`, `_moyen`, `_loin` : 1 000 à 1 900 triangles, puis 150 à 820, puis 50 à 200), toutes les bêtes d'une sorte dessinées d'un coup (`src/view/small_beasts.gd`). `shaders/small_beast.gdshader` les plie : le vert d'un sommet dit sa partie, le bleu sa souplesse ; `JOINTS` donne les articulations.
- Les triangles allégés qui débordent de leur morceau d'image (des taches rouges ou noires sur les plumes) sont recollés (`mended`, `STAIN`). Une image trop sombre dans le jeu s'éclaircit par `LIFT`.
- Ajouter une petite bête : son modèle dans `SMALL` (`integrer_betes.py`) et `SMALL_BEASTS` (`graver.gd`), ses articulations dans `JOINTS`, puis une ligne dans `BIRDS`, `FISH` ou `PETS`.

Les voir dans le jeu : `tools/capture_betes.gd` (`--seules=cour_2,brebis`).

## Bateaux et objets proposés (129, 130, 133 à 140)

Trois choix par élément, dessinés le 29 décembre 2026. La barque, le navire et le mannequin sont dans le jeu (plus haut) ; les autres n'y sont
pas encore. Scripts :

Trois choix par élément, dessinés le 29 décembre 2026, en attente du choix d'Alexandre pour une partie. Sont dans le jeu la barque (« La barque du débarquement »,
plus haut) et 133, 137.1, 138.2, 139.1 (« Le convoi, la météorite, la couronne et le rituel »). Scripts :

Trois choix par élément, dessinés le 29 décembre 2026, en attente du choix d'Alexandre. Sont dans le jeu : la barque (« La barque du débarquement », plus haut)
et les bêtes 134 à 136 (ci-dessus). Scripts :
`tools/concepts/ia/bateaux/` (129 barque, 130 navire, 140 mannequin), `divers/` (133 convoi, 137 météorite, 138 couronne,
139 rituel), `fermiers_betes/` (134 mouton, 135 poules et chiens, 136 oiseaux et poissons). Planches et `.glb` de toutes les
propositions : `battle-royale/designs/ia/NNN-nom/` dans les fichiers du projet. Les modèles sont en pleine qualité : celui qui
sera choisi est à alléger avant d'entrer dans le jeu.
