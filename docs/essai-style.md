# Essai de style avec Blender

**État : deuxième essai (herbe refaite, graphismes poussés), rien n'est dans le jeu.** On attend une approbation avant d'étendre.

- **But** : une ambiance de fantastique rustique (formes simples, textures peintes avec relief, brume, lumière chaude), avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.
- **Notre silhouette** : chaperon sarcelle à longue pointe, pèlerine crantée bordée d'or, tunique rouge, bagage du naufragé. Couleurs franches, bosquets dorés.
- **Modèles** : `tools/blender/heros.py` et `nature.py` (géométrie et peinture par code), textures par `textures.py`. Résultat dans `assets/style/`, ignoré par Godot (`.gdignore`).
- **Refaire** : `python3 -m venv v && v/bin/pip install bpy pillow scipy`, puis `v/bin/python tools/blender/heros.py assets/style` (de même pour les trois autres).
- **Voir** : `tools/capture_style.gd` avec `--style=avant` ou `--style=apres`, `--only=oree,foret,village,portrait`.
- **Herbe** : de vrais brins courbés (`brins.gdshader`), sans image découpée. Le pied prend la couleur du sol, calculée par le même code (`pre.gdshaderinc`), et les hautes herbes poussent par nappes.
- **Rendu** : relief lu dans les textures (rouge = clarté, vert et bleu = pente), ombres douces dans les creux (`creux.gdshader`), nuages en volutes (`ciel.gdshader`), rayons (`rayons.gdshader`). Les brins se dessinent après les ombres des creux, qui les noirciraient.
- **Coût mesuré** (vue du village, calcul sans carte graphique) : 2,9 fois plus de triangles, 14 % d'appels de dessin en plus, image 3,3 fois plus longue (715 à 2 344 ms). À ramener près de l'actuel avant d'entrer dans le jeu : arbres simplifiés au loin, brins moins nombreux, effets coupés aux réglages bas. Jamais mesuré sur une vraie carte graphique.
- **Reste à faire si c'est accepté** : autres tenues et armures, autres armes, animaux, monstres, château, intérieurs, réglages graphiques bas.
