extends RefCounted
## L'ambiance sous la roche : lumière d'ambiance et torches des parois. Que des données ;
## ambience.gd assombrit, cave_torches.gd éclaire. Les mêmes valeurs à tous les niveaux
## d'affichage : personne n'y voit mieux qu'un autre.

## Lumière d'ambiance au fond, de jour comme de nuit (le ciel n'y entre pas), et secondes
## pour passer de l'une à l'autre en entrant ou en sortant.
const AMBIENT := {"color": Color(0.46, 0.50, 0.66), "energy": 0.20, "fade": 0.8,
		"haze": Color(0.07, 0.06, 0.08)} ## teinte de l'air au fond, à la place de celle du ciel

## Torches des galeries. seen : au-delà, la lumière s'éteint (m) ; mouth_seen : celles des
## entrées ; flicker : part de la force qui vacille.
const TORCH := {"light": Color(1.0, 0.60, 0.27), "range": 13.0, "energy": 3.0, "seen": 50.0,
		"mouth_seen": 220.0, "flicker": 0.16, "flame": 1.25}
