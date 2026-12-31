# Battle royale sur l'île

Jeu 3D Godot 4.8 (GDScript typé), créé presque uniquement par des agents.
Règles du jeu et étapes : `docs/feuille-de-route.md`.

## Principes

- `src/world/island_data.gd` et `island_generator.gd` ne contiennent aucun nœud de scène : le futur serveur, les bots et les tests s'en servent sans affichage.
- Une île dépend uniquement de son numéro. Tout hasard passe par le `rng` du générateur, jamais par `randf()` global.
- Rendu `gl_compatibility` : c'est le seul que les agents peuvent voir sans carte graphique.
- Commentaires et textes à l'écran en français ; identifiants en anglais.
- Charger les scripts avec `preload("res://…")` plutôt que `class_name`, pour que les tests marchent sans cache d'import.
- Le dépôt est public : aucun secret, aucune donnée personnelle, seulement des ressources libres de droits (noter la source et la licence dans `docs/credits.md`).

- **Code modulable (règle d'Alexandre) :** on doit pouvoir changer beaucoup de choses très facilement. Les valeurs de jeu (dégâts, vitesses, butin, créatures, météo, etc.) sont des données nommées et regroupées (`src/game/rules.gd` ou un fichier de réglages du domaine), jamais des nombres dispersés dans le code. Ajouter une arme, un objet, un animal ou un bâtiment doit se faire en ajoutant une entrée de données, pas en modifiant des conditions à plusieurs endroits. Un système = un dossier ou un fichier, avec une interface courte (méthodes, signaux). Le relecteur refuse ce qui ne respecte pas cette règle.

## Commandes

- Pendant le travail : `tools/test.sh` (rapide, seulement ce que touchent les changements non commités ; `tools/test.sh rapide <commit>` pour comparer à un commit).
- Avant une publication : le rapport de `Controle.bat` sur le PC doit être VERT pour le commit exact (`docs/controle.md`).
- Avant une livraison seulement : `tools/test.sh complet` (tout, en parallèle, environ 7 minutes). Ne pas lancer d'autres travaux lourds en même temps.
- Images : `xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture.gd -- --seed=1 --out=captures`
- Godot 4.8 Linux : https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip

## Travail en équipe

**Tester et développer en même temps (règle d'Alexandre) :** pendant que le testeur teste une version, un développeur avance déjà la suivante. Le testeur travaille sur un commit figé, dans une copie séparée (`git worktree add ../Jeu-test <commit>`) ; le développeur travaille dans la copie principale. Les deux se synchronisent quand les tests de la version passent : le développeur reprend cette version et ses correctifs, on pousse et on fusionne avec l'autre fil, puis le testeur prend le prochain commit stable. Si seul un seuil de temps de calcul échoue pendant que d'autres travaux tournent, relancer ce test seul avant de conclure.

Le directeur découpe et confie les tâches aux agents de `.claude/agents/`. Un changement entre dans le jeu seulement si les tests passent et que le relecteur l'accepte. Une tâche qui échoue trois fois est notée dans la feuille de route et mise de côté. Ne jamais retirer ou affaiblir un test pour le faire passer.
