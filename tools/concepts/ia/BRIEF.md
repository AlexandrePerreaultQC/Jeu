# Proposer de nouveaux modèles de PNJ : consignes aux trois IA

Alexandre veut, pour chaque PNJ du jeu, **9 nouveaux modèles au choix : 3 par Opus, 3 par
Sonnet, 3 par Fable**. Tu fais les 3 de ton modèle, pour le PNJ qu'on te donne. Sa demande :
plus de détails que le modèle actuel du jeu (ses mots : « les nouveaux modèles doivent avoir
plus de détails que l'actuel »), et le travail de design à l'effort maximum. Il comparera les 9
côte à côte : vise le meilleur modèle de la planche.

## Ce que doit être une proposition

- **Trois directions vraiment différentes** (thème, milieu, matières, silhouette des détails,
  couleurs), pas trois recolorations. Toutes bien reconnaissables comme le même PNJ.
- **Du détail à toutes les échelles** : grandes formes (anatomie, silhouette), moyennes
  (équipement, excroissances, accessoires), fines (coutures, clous, fissures, rides, pores,
  poils, peintures, usure dans la texture).
- **Un vrai visage** : arcade, orbites creusées, paupières, nez et narines, bouche avec lèvres
  et dents, oreilles. C'est ce qu'on regarde d'abord.
- **Rien de posé par-dessus.** Tout est modelé dans la surface ou tient à quelque chose :
  l'équipement épouse le corps (`Surface`, `ribbon`), les excroissances sortent de la peau avec
  un bourrelet, les motifs sont peints dans la texture.
- Défauts déjà vus, à ne pas refaire : mousse en billes (effet brocoli), verrues en points
  noirs, cicatrices en saucisses roses, sangle raide qui flotte, rides en bâtonnets noirs, runes
  en autocollants blancs, barbe de givre qui ressemble à des dents, chaîne en l'air, peintures
  de guerre comme des baguettes collées.
- **Original** : tout est créé par ton code (aucun modèle ni image d'ailleurs), sans copier les
  personnages ou les silhouettes d'un autre jeu ou d'un film.

## Contraintes du jeu (le modèle choisi devra y entrer)

- Mêmes pièces, mêmes noms, mêmes pivots, même taille d'ensemble (à 15 % près). Regarde le
  script actuel dans `tools/blender/` du jeu et la vue (`src/view/…_view.gd`) pour le squelette.
- Une même maille sert aux deux bras, et aux deux jambes, **sans miroir** : détails des membres
  à peu près symétriques gauche-droite. Les animations tournent les membres à l'épaule et à la
  hanche : rien du corps ne doit devoir rester collé à un bras.
- L'arme peut changer (même nom de pièce, même prise, portée semblable).
- Au plus 45 000 triangles en tout par proposition.
- Ne nomme pas tes matières `peau…`, `cheveux…`, `tunique…` etc. (le jeu les reteinterait).
  `metal…` brille, `lueur…` éclaire.

### Pour le troll

Vue : `src/view/boss_view.gd` (`SHAPES.troll` : taille ×1,9, épaules x ±0,52 y 1,35, hanches
x ±0,22 y 0,7). Script actuel : `tools/blender/monstres.py` (section Troll). Pièces (famille
`monstres`) : `troll_corps` (torse et tête ensemble ; sol à y=0, tête vers y 1,5 à 1,8, devant
= -z), `troll_bras` (origine à l'épaule, pend vers -y jusqu'à y≈-0,92), `troll_jambe` (origine
à la hanche, pieds à y≈-0,70). Arme (famille `armes`) : `massue_troll` (origine à la poignée ;
modèle-la debout vers +y puis couche-la vers -z avec la matrice d'`armes.py`), tenue à
(0, -0.72, 0) du bras droit.

## Outils (ne les modifie pas ; si un bogue te bloque, dis-le à la fin)

- Python avec Blender : `/tmp/bv/bin/python` (bpy 5.3, numpy, Pillow).
- `tools/blender/forme.py` du jeu : boules, lofts, boîtes, fusion.
- `tools/concepts/ia/kit.py` (ce dépôt) : tubes, cornes, feuilles, mèches, cristaux, chaînes,
  crânes, champignons, clous, sangles qui épousent le corps, sculpture (sillons, bosses, bruit,
  creux booléens). **Lis-le en entier.** Les petites pièces très nombreuses (mèches, points,
  clous) vont dans un `Batch` à part, passé à `finish(..., small=...)`.
- `tools/concepts/ia/painter.py` : textures peintes (recettes par matière, motifs en 3D,
  occlusion) et export. **Lis-le en entier.** Colle les lignes des motifs à la surface avec
  `Surface.line`. Une famille (`monstres`, `armes`) = une image et un glb.
- `tools/concepts/ia/render.sh <ta copie du jeu> <dossier des glb/png> <préfixe> <type> <kind>
  <familles>` : photos dans le moteur du jeu (face, dos, côté, pres).

Squelette d'un script (`python <script> <copie du jeu> <dossier de sortie>`) :

```python
import os, sys
GAME, DEST = sys.argv[1], sys.argv[2]
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), '/home/user/Jeu/tools/concepts/ia']
import forme, kit, painter
forme.clear()
body = kit.remesh([forme.ball(...), ...], 'corps', 0.007, 2, cut=[...])
forme.paint(body, kit.material('derme'))  # sculpte d'abord (kit.groove, bumps, noise_skin, decimate)
batch, tiny = kit.Batch(), kit.Batch()
...
small = tiny.objects('petit')
painter.finish({'troll_corps': [body] + batch.objects('c') + small, 'troll_bras': [...], 'troll_jambe': [...]},
               os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, marks, small=small)
# puis, après forme.clear() : la massue -> armes.png / armes.glb
```

## Méthode

1. Lis les outils, le script actuel du PNJ et regarde les photos de l'actuel.
2. Écris tes trois directions (quelques lignes chacune).
3. Pour chacune : script, photos, **regarde les images en grand** (outil Read), critique-les
   sans complaisance et recommence. Au moins trois allers-retours par proposition ; continue
   tant que quelque chose a l'air collé, flou, vide ou mou. Vérifie dos et côté, pas seulement
   la face.

## Livraison

- Scripts : `/home/user/Jeu/tools/concepts/ia/<kind>/<modele>_<k>.py` (un par proposition, ou
  un commun avec un argument). Commentaires en français, identifiants en anglais.
- Photos finales : `/tmp/ia/out/<kind>/<modele>-<k>_{face,dos,cote,pres}.png` (les images de
  `render.sh`, telles quelles).
- `/tmp/ia/out/<kind>/<modele>.json` : `{"choices": [{"k": 1, "title": "nom court en français",
  "pitch": "une phrase en français"}, ...]}`.
- `<modele>` est `opus`, `sonnet` ou `fable`.
- Ne fais ni commit ni push, n'envoie aucun message, ne lis pas les dossiers des autres modèles.
- Ta réponse finale, 200 mots au plus : tes titres, ce qui les distingue, les triangles, tout
  problème.
