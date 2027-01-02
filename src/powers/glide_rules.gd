extends RefCounted
## Les ailes de brume, laissées par le dragon (docs/pouvoirs.md) : un don à part, qui
## s'ajoute au pouvoir d'un autel. Que des données et les petits calculs qui en découlent ;
## sans nœud, le serveur et le joueur en tirent la même chose.

const IslandData := preload("res://src/world/island_data.gd")

## « sink » : vitesse de descente (m/s) ; « speed » : vitesse à plat ; « min_height » : on ne les
## ouvre que plus haut que cela (un saut ordinaire ne suffit pas) ; « keep_out » : jusqu'où,
## au-delà des remparts, un vol ne peut pas entrer ; « ceiling » : part de la descente que le
## serveur exige d'un joueur en vol ; « clear » : hauteur sur la roche à partir de laquelle on la survole.
const GLIDE := {"sink": 3.0, "speed": 13.0, "min_height": 3.0, "keep_out": 30.0, "ceiling": 0.6,
		"clear": 2.0}


static func _half() -> float:
	return IslandData.CASTLE_HALF + float(GLIDE.keep_out)


## Ce pas fait-il entrer dans les abords du château (ou s'y enfoncer) ? Qui y est déjà peut en sortir.
static func enters(from: Vector3, to: Vector3) -> bool:
	var now := maxf(absf(to.x), absf(to.z))
	return now < _half() and now < maxf(absf(from.x), absf(from.z)) - 0.001


## La vitesse voulue (à plat), privée de ce qui ferait entrer : on glisse le long de la limite.
static func keep_out(at: Vector3, pace: Vector2, delta: float) -> Vector2:
	var step := pace * delta
	if not enters(at, at + Vector3(step.x, 0.0, step.y)):
		return pace
	for kept: Vector2 in [Vector2(pace.x, 0.0), Vector2(0.0, pace.y)]:
		var part := kept * delta
		if kept != Vector2.ZERO and not enters(at, at + Vector3(part.x, 0.0, part.y)):
			return kept
	return Vector2.ZERO
