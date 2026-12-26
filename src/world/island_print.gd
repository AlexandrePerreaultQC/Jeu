extends RefCounted
## Empreinte d'une île (sol, passages, montagne du dragon) : chaque joueur refait la sienne
## depuis son numéro, l'hôte envoie la sienne dans « welcome » pour repérer un écart.
## Des mesures comparées avec une marge, et non un hachage : d'une machine à l'autre, les
## derniers bits des calculs peuvent différer sans rien changer au jeu. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")

## Écart toléré pour chaque mesure de of(), dans son ordre.
const SLACK := [5.0, 8.0, 0.5, 0.5, 0.5, 0.5]


## [somme des hauteurs, cases bloquées, sommet x, y, z, longueur du sentier]
static func of(d: IslandData) -> PackedFloat64Array:
	var sum := 0.0
	for h in d.heights:
		sum += h
	var dragon := d.dragon
	var at: Vector2 = dragon.get("pos", Vector2.ZERO)
	return PackedFloat64Array([sum, d.blocked.size() - d.blocked.count(0), at.x,
			dragon.get("y", 0.0), at.y, dragon.get("foot", 0.0)])


static func same(a: PackedFloat64Array, b: PackedFloat64Array) -> bool:
	if a.size() != SLACK.size() or b.size() != SLACK.size():
		return false
	for k in SLACK.size():
		if not absf(a[k] - b[k]) <= SLACK[k]:
			return false
	return true
