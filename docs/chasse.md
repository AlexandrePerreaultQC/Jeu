# Chasse aux bogues par parties de bots

`tools/hunt.gd` joue des parties entières sans affichage et vérifie à chaque tic que l'état
reste possible. Il relève aussi les bots, bêtes et habitants coincés ou qui tournent en rond.
Les options sont décrites en tête du script.

```
godot --headless --path . -s tools/hunt.gd -- --first=1 --matches=5 --out=/tmp/h/a.jsonl
godot --headless --path . -s tools/hunt.gd -- --first=50 --matches=3 --mode=all --wild --beach --monkeys=4 --out=/tmp/h/b.jsonl
python3 tools/hunt_report.py /tmp/h/*.jsonl
```

`--dragon` ouvre le sentier d'emblée, pose des bots et les joueurs fictifs sur la montagne et brise l'œuf après 40 s : le seul moyen de voir le combat du Dragon dans ces parties, les bots ne montant pas d'eux-mêmes.

Une partie prend de 30 s à 3 min. Plusieurs peuvent tourner en même temps, une par cœur.
Pour rejouer un cas, relancer avec les mêmes options et `--matches=1 --first=<île>`, puis
ajouter `--trace=<numéro>,<de>,<à>`. Le code doit être le même qu'au premier passage.
