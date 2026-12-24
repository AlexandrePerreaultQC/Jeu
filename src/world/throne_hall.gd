extends RefCounted
## La salle du trône : le donjon du château est une grande salle à ciel ouvert, avec une
## seule porte (côté +z), close tant que les portes du château le sont. Que des mesures, en
## repère du donjon (centre de l'île, sans rotation) ; la simulation, la navigation et
## l'affichage en dérivent leurs murs. Aucun nœud de scène.

const HALF := 18.0         ## demi-côté intérieur
const WALL := 4.0          ## épaisseur des murs : un rang de cases de navigation y tient
const HEIGHT := 11.0       ## assez haut pour enfermer, assez bas pour y voir clair
const DOOR_HALF := 3.5     ## demi-largeur de la porte
const DOOR_HEIGHT := 7.0
const DOOR_LEAF := 0.5     ## épaisseur des battants, au milieu du mur
const OUTER := HALF + WALL
const THRONE := Vector3(2.6, 3.0, 1.2) ## largeur, hauteur, profondeur, contre le mur du fond


## Boîtes pleines : les quatre murs (deux pans et un linteau devant), et le trône.
static func walls() -> Array[AABB]:
	var side := OUTER - DOOR_HALF
	var boxes: Array[AABB] = [
		AABB(Vector3(-OUTER, 0, -OUTER), Vector3(OUTER * 2.0, HEIGHT, WALL)),
		AABB(Vector3(-OUTER, 0, -HALF), Vector3(WALL, HEIGHT, HALF * 2.0)),
		AABB(Vector3(HALF, 0, -HALF), Vector3(WALL, HEIGHT, HALF * 2.0)),
		AABB(Vector3(-OUTER, 0, HALF), Vector3(side, HEIGHT, WALL)),
		AABB(Vector3(DOOR_HALF, 0, HALF), Vector3(side, HEIGHT, WALL)),
		AABB(Vector3(-DOOR_HALF, DOOR_HEIGHT, HALF), Vector3(DOOR_HALF * 2.0, HEIGHT - DOOR_HEIGHT, WALL)),
		AABB(Vector3(-THRONE.x * 0.5, 0, -HALF), THRONE),
	]
	return boxes


## La porte, quand elle est close.
static func door() -> AABB:
	return AABB(Vector3(-DOOR_HALF, 0, HALF + (WALL - DOOR_LEAF) * 0.5),
			Vector3(DOOR_HALF * 2.0, DOOR_HEIGHT, DOOR_LEAF))


## Dans la salle (à « margin » près vers l'intérieur) ?
static func inside(x: float, z: float, margin := 0.0) -> bool:
	return maxf(absf(x), absf(z)) <= HALF - margin


## Dans l'embrasure de la porte ?
static func in_doorway(x: float, z: float) -> bool:
	return absf(x) <= DOOR_HALF and z >= HALF - 0.5 and z <= OUTER + 0.5


## Devant la porte, dehors.
static func porch() -> Vector2:
	return Vector2(0.0, OUTER + 4.0)


## Au milieu de l'entrée, dedans.
static func threshold() -> Vector2:
	return Vector2(0.0, HALF - 6.0)
