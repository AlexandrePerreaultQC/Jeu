extends RefCounted
## Le château de l'île en modèles (tools/concepts/ia/batiments/forteresse.py), assemblés sur le plan de la simulation : l'enceinte,
## ses tours, ses portes, la salle du trône et le donjon. Un morceau de plus : une ligne dans pieces(). Apparence seule : les
## collisions sont dans world/island_view.gd.

const TownCatalog := preload("res://src/world/town_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const IslandData := preload("res://src/world/island_data.gd")

const WALL := 24.0        ## longueur du modèle d'enceinte (m)
const FLOOR := 12.0       ## côté d'un carré de dallage (m)
const PASSAGE := Vector2(6.4, 8.0) ## ce que laisse passer une porte de l'enceinte : largeur, hauteur
const LEAF := {"thick": 0.5, "z": 1.35} ## épaisseur d'un battant, et le devant de ceux de l'enceinte quand ils sont clos (depuis le milieu du mur)
const OPENED := 1.54      ## angle d'un battant ouvert, presque contre le mur


static func has(b: Dictionary) -> bool:
	return b.kind in ["castle_wall", "castle_tower", "castle_gate", "castle_keep", "castle_donjon"]


## Les morceaux immobiles de cet ouvrage : [modèle, place dans son repère].
static func pieces(b: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	match b.kind:
		"castle_wall":
			var count := roundi(b.size.x / WALL)
			for k in count:
				out.append(["chateau_mur", _at((k + 0.5) * WALL - b.size.x * 0.5, 0.0)])
		"castle_tower":
			out.append(["chateau_tour", Transform3D.IDENTITY])
		"castle_gate":
			out.append(["chateau_porte", Transform3D.IDENTITY])
		"castle_donjon":
			out.append(["donjon", Transform3D.IDENTITY])
		"castle_keep":
			out.append(["trone", _at(0.0, -ThroneHall.HALF)])
			for side in 4:
				var turn := Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
				out.append(["salle_porte" if side == 0 else "salle_mur", turn])
				out.append(["salle_tour", turn * _at(b.size.x * 0.5, b.size.z * 0.5) * Transform3D(Basis(Vector3.UP, PI * 0.25), Vector3.ZERO)])
			var count := roundi(ThroneHall.HALF * 2.0 / FLOOR)
			for ix in count:
				for iz in count:
					out.append(["salle_sol", _at((ix + 0.5) * FLOOR - ThroneHall.HALF, (iz + 0.5) * FLOOR - ThroneHall.HALF)])
	return out


## Ses battants : [modèle, place des gonds quand la porte est close, angle dont il tourne en s'ouvrant].
static func leaves(b: Dictionary) -> Array[Array]:
	match b.kind:
		"castle_gate":
			return _pair("chateau_battant", PASSAGE.x * 0.5, LEAF.z)
		"castle_keep":
			return _pair("salle_battant", ThroneHall.DOOR_HALF, ThroneHall.door().position.z)
	return []


static func _pair(model: String, half: float, z: float) -> Array[Array]:
	return [[model + "_g", _at(-half, z), OPENED], [model + "_d", _at(half, z), -OPENED]]


static func _at(x: float, z: float) -> Transform3D:
	return Transform3D(Basis.IDENTITY, Vector3(x, 0, z))


## Les boîtes pleines d'une porte de l'enceinte : ses deux côtés et ce qui passe au-dessus.
static func gate_boxes(size: Vector3) -> Array[AABB]:
	var side := (size.x - PASSAGE.x) * 0.5
	return [
		AABB(Vector3(-size.x * 0.5, 0, -size.z * 0.5), Vector3(side, size.y, size.z)),
		AABB(Vector3(PASSAGE.x * 0.5, 0, -size.z * 0.5), Vector3(side, size.y, size.z)),
		AABB(Vector3(-PASSAGE.x * 0.5, PASSAGE.y, -size.z * 0.5), Vector3(PASSAGE.x, size.y - PASSAGE.y, size.z)),
	]


## Ce que ferment ses battants.
static func gate_door(size: Vector3) -> AABB:
	return AABB(Vector3(-PASSAGE.x * 0.5, 0, LEAF.z), Vector3(PASSAGE.x, PASSAGE.y, LEAF.thick))


## Ses tours rondes : [milieu, rayon, hauteur du mur].
static func round_towers(b: Dictionary) -> Array[Array]:
	var spec: Dictionary = TownCatalog.CITADEL.towers
	match b.kind:
		"castle_tower":
			return [[Vector3.ZERO, b.size.x * 0.5, b.size.y]]
		"castle_gate":
			return [[Vector3(-spec.gate.x, 0, 0), spec.gate.radius, spec.gate.top], [Vector3(spec.gate.x, 0, 0), spec.gate.radius, spec.gate.top]]
		"castle_keep":
			var out: Array[Array] = []
			for x: float in [-0.5, 0.5]:
				for z: float in [-0.5, 0.5]:
					out.append([Vector3(x * b.size.x, 0, z * b.size.z), IslandData.TURRET_RADIUS, b.size.y + IslandData.TURRET_RISE])
			return out
	return []
