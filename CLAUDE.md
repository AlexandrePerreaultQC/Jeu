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

## Commandes

- Tests : `godot --headless --path . -s tests/run_tests.gd -- --count=100`
- Images : `xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture.gd -- --seed=1 --out=captures`
- Godot 4.8 Linux : https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip

## Travail en équipe

Le directeur découpe et confie les tâches aux agents de `.claude/agents/`. Un changement entre dans le jeu seulement si les tests passent et que le relecteur l'accepte. Une tâche qui échoue trois fois est notée dans la feuille de route et mise de côté. Ne jamais retirer ou affaiblir un test pour le faire passer.
