extends RefCounted
## La salle du trône : le donjon du château est une grande salle à ciel ouvert, avec une
## seule porte (côté +z), close tant que les portes du château le sont. Que des mesures, en
## repère du donjon (centre de l'île, sans rotation) ; la simulation, la navigation et
## l'affichage en dérivent leurs murs. Aucun nœud de scène.

const PlaceCatalog := preload("res://src/world/place_catalog.gd")

const HALF := 18.0         ## demi-côté intérieur
const WALL := 4.0          ## épaisseur des murs : un rang de cases de navigation y tient
const HEIGHT := 11.0       ## assez haut pour enfermer, assez bas pour y voir clair
const DOOR_HALF := 3.5     ## demi-largeur de la porte
const DOOR_HEIGHT := 7.0
const DOOR_LEAF := 0.5     ## épaisseur des battants, au milieu du mur
const OUTER := HALF + WALL
const THRONE := Vector3(2.6, 3.0, 1.2) ## largeur, hauteur, profondeur, contre le mur du fond
## Le siège dessiné dans cette boîte, à la taille du seigneur (view/enthroned.gd l'y assoit) : hauteur de
## l'assise, sa largeur entre les accoudoirs, hauteur des accoudoirs, épaisseur du dossier (m).
const SEAT := {"high": 0.42, "wide": 1.0, "arms": 0.92, "back": 0.6}
## Les bannières des trois murs sans porte, et sous chacune un râtelier d'armes (PlaceCatalog.PROPS) : leur milieu le
## long du mur, de part et d'autre du trône ou du milieu du côté (m).
const BANNERS: Array[float] = [-9.0, 9.0]
const RACK := "rack"
const RACK_GAP := 0.06     ## du mur au dos du râtelier (m)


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


## Les râteliers : dos au mur, le devant (z) vers le milieu de la salle.
static func racks() -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	var deep: float = PlaceCatalog.PROPS[RACK].size.z
	for side: float in [0.0, PI * 0.5, -PI * 0.5]: # le fond, le côté -x, le côté +x
		var turn := Basis(Vector3.UP, side)
		for along in BANNERS:
			out.append(Transform3D(turn, turn * Vector3(along, 0.0, -HALF + RACK_GAP + deep * 0.5)))
	return out


## Tout ce qui arrête un tir : les murs, le trône et les râteliers.
static func solids() -> Array[AABB]:
	var boxes := walls()
	var size: Vector3 = PlaceCatalog.PROPS[RACK].size
	for at in racks():
		boxes.append(at * AABB(Vector3(-size.x * 0.5, 0.0, -size.z * 0.5), size))
	return boxes


## Les murs et le trône rentrés de « skin » de chaque côté, pour juger les contacts (sim_ground.gd).
## Les pans se recouvrent aux coins et la porte mord sur ses voisins : aucune fente.
static func shrunk_walls(skin: float) -> Array[AABB]:
	var out := OUTER - skin
	var near := HALF + skin
	var thick := WALL - skin * 2.0
	var pan := out - (DOOR_HALF + skin)
	return [
		AABB(Vector3(-out, 0, -out), Vector3(out * 2.0, HEIGHT, thick)),
		AABB(Vector3(-out, 0, -out), Vector3(thick, HEIGHT, out * 2.0)),
		AABB(Vector3(near, 0, -out), Vector3(thick, HEIGHT, out * 2.0)),
		AABB(Vector3(-out, 0, near), Vector3(pan, HEIGHT, thick)),
		AABB(Vector3(DOOR_HALF + skin, 0, near), Vector3(pan, HEIGHT, thick)),
		AABB(Vector3(-DOOR_HALF - skin, DOOR_HEIGHT, near),
				Vector3((DOOR_HALF + skin) * 2.0, HEIGHT - DOOR_HEIGHT, thick)),
		AABB(Vector3(-THRONE.x * 0.5 + skin, 0, -HALF), THRONE - Vector3(skin * 2.0, 0, skin)),
	]


## La porte, quand elle est close.
static func door() -> AABB:
	return AABB(Vector3(-DOOR_HALF, 0, HALF + (WALL - DOOR_LEAF) * 0.5),
			Vector3(DOOR_HALF * 2.0, DOOR_HEIGHT, DOOR_LEAF))


## Dans la salle (à « margin » près vers l'intérieur) ?
static func inside(x: float, z: float, margin := 0.0) -> bool:
	return maxf(absf(x), absf(z)) <= HALF - margin


## Nettement entré : dans la salle, à « depth » m au moins de l'ouverture de la porte.
static func entered(x: float, z: float, depth: float) -> bool:
	return inside(x, z) and Vector2(maxf(absf(x) - DOOR_HALF, 0.0), HALF - z).length() >= depth


## Dans l'embrasure de la porte ?
static func in_doorway(x: float, z: float) -> bool:
	return absf(x) <= DOOR_HALF and z >= HALF - 0.5 and z <= OUTER + 0.5


## Devant la porte, dehors.
static func porch() -> Vector2:
	return Vector2(0.0, OUTER + 4.0)


## Au milieu de l'entrée, dedans.
static func threshold() -> Vector2:
	return Vector2(0.0, HALF - 6.0)
