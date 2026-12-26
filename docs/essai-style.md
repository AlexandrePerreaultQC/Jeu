# Essai de style avec Blender

**État : essai, rien n'est dans le jeu.** On attend une approbation avant d'étendre.

- **But** : une ambiance de fantastique rustique (formes simples, textures à gros grain, brume, lumière entre les arbres), avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.
- **Notre silhouette** : chaperon sarcelle à longue pointe, pèlerine crantée bordée d'or, tunique rouge, bagage du naufragé. Couleurs franches, bosquets dorés.
- **Modèles** : `tools/blender/heros.py` et `nature.py` (géométrie et peinture par code), textures par `textures.py`. Résultat dans `assets/style/`, ignoré par Godot (`.gdignore`).
- **Refaire** : `python3 -m venv v && v/bin/pip install bpy pillow scipy`, puis `v/bin/python tools/blender/heros.py assets/style` (de même pour les deux autres).
- **Voir** : `tools/capture_style.gd` avec `--style=avant` ou `--style=apres`, `--only=oree,foret,village,portrait`.
- **Coût mesuré** : 2,5 à 2,8 fois plus de triangles selon la vue, 13 à 16 % d'appels de dessin en plus. À réduire (modèles simplifiés au loin) avant d'entrer dans le jeu.
- **Reste à faire si c'est accepté** : autres tenues et armures, armes, animaux, monstres, château, intérieurs, réglages graphiques bas.
