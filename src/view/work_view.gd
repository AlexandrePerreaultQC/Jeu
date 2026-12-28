extends Node3D
## Les métiers à l'écran : enclume et foyer du forgeron, panier du pêcheur, et les gestes
## de l'habitant qui s'y tient (resident_view.gd) ; le fermier qui passe dans un champ y sème.
## Affichage seul, sans collision. Les postes viennent de world/work_spots.gd, les mêmes que
## ceux où le serveur les envoie.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const WorkSpots := preload("res://src/world/work_spots.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Catalog := preload("res://src/view/work_catalog.gd")
const Routines := preload("res://src/creatures/routine_catalog.gd")

const SEEN := 90.0        ## au-delà, les outils ne sont plus dessinés
const ACTIVE := 45.0      ## au-delà, personne ne s'anime
const AT_POST := 2.0      ## à cette distance de son poste, il travaille
const STILL := 0.3        ## m/s
const SPARKS := 10
const SPARK_TIME := 0.35
const SOWERS: Array[String] = ["farmer"] ## qui sème
const FIELD := "field"    ## où : ces bâtiments, et le nom du geste (bearing.gd, « when »)

signal hammered(pos: Vector3) ## un coup sur l'enclume (le son)

var spots: Array[Dictionary] = []

var _data: IslandData
var _client: MatchClient
var _creatures: Node
var _fields: Array[Dictionary] = [] ## {inv, half} de chaque champ
var _sparks: MultiMeshInstance3D
var _spark_at := Vector3.ZERO
var _spark_age := SPARK_TIME
var _clock := 0.0


func setup(data: IslandData, client: MatchClient, creatures: Node) -> void:
	_data = data
	_client = client
	_creatures = creatures
	spots = WorkSpots.find(data)
	var material := LootView.material()
	var props := {"forge": _forge_mesh(material), "basket": _basket_mesh(material)}
	for spot in spots:
		var entry: Dictionary = Catalog.WORK[spot.place]
		var at: Vector2 = spot.pos + spot.face * float(entry.ahead)
		var node := MeshInstance3D.new()
		node.mesh = props[entry.prop]
		node.position = Vector3(at.x, data.height_at(at.x, at.y), at.y)
		node.rotation.y = atan2(-spot.face.x, -spot.face.y) # -z vers l'ouvrage
		node.visibility_range_end = SEEN
		add_child(node)
		spot["yaw"] = node.rotation.y
		spot["anvil"] = node.position + Vector3.UP * 0.82
	for b in data.buildings:
		if b.kind == FIELD:
			_fields.append({"inv": Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse(), "half": b.size * 0.5})
	var mesh := BoxMesh.new()
	mesh.size = Vector3.ONE * 0.025
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = Color(1.0, 0.72, 0.2)
	mesh.material = glow
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = mesh
	multi.instance_count = SPARKS
	_sparks = MultiMeshInstance3D.new()
	_sparks.multimesh = multi
	_sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sparks.visible = false
	add_child(_sparks)


## Une enclume sur son billot, le foyer de pierre à côté.
static func _forge_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var iron := Color(0.22, 0.23, 0.26)
	mb.box(id, Vector3(-0.18, -0.2, -0.18), Vector3(0.18, 0.55, 0.18), Color(0.34, 0.23, 0.13))
	mb.box(id, Vector3(-0.12, 0.55, -0.11), Vector3(0.12, 0.66, 0.11), iron)
	mb.box(id, Vector3(-0.30, 0.66, -0.13), Vector3(0.24, 0.80, 0.13), iron.lightened(0.1))
	mb.box(id, Vector3(-0.44, 0.70, -0.07), Vector3(-0.30, 0.78, 0.07), iron)
	mb.box(id, Vector3(0.75, -0.2, -0.45), Vector3(1.45, 0.62, 0.25), Color(0.46, 0.44, 0.42))
	mb.box(id, Vector3(0.83, 0.62, -0.37), Vector3(1.37, 0.66, 0.17), Color(0.10, 0.08, 0.07))
	for k in 5:
		mb.blob(Vector3(0.95 + 0.08 * k, 0.69, -0.1 + 0.09 * (k % 2)), Vector3(0.07, 0.05, 0.07),
				Color(1.0, 0.42 + 0.08 * (k % 3), 0.05))
	mb.box(id, Vector3(-0.85, -0.1, -0.25), Vector3(-0.55, 0.42, 0.05), Color(0.30, 0.20, 0.12))
	return mb.mesh(material)


## Un panier de poisson et un seau.
static func _basket_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	mb.cone(id, Vector3(0.62, -0.05, 0.15), 0.2, 0.26, 0.34, 9, Color(0.60, 0.46, 0.24))
	for k in 3:
		mb.blob(Vector3(0.55 + 0.07 * k, 0.3, 0.12 + 0.05 * (k % 2)), Vector3(0.13, 0.05, 0.06),
				Color(0.62, 0.68, 0.74))
	mb.cone(id, Vector3(-0.6, -0.05, 0.05), 0.13, 0.16, 0.3, 8, Color(0.34, 0.23, 0.13))
	return mb.mesh(material)


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		update(delta, camera.global_position)


## Une image : qui se tient à son poste, près de la caméra, travaille.
func update(delta: float, eye: Vector3) -> void:
	var before := _clock
	_clock += delta
	for spot in spots:
		var post := Vector3(spot.anvil.x, spot.anvil.y, spot.anvil.z)
		if post.distance_squared_to(eye) > ACTIVE * ACTIVE:
			continue
		var at: Vector2 = spot.pos
		var entry: Dictionary = Catalog.WORK[spot.place]
		for id: int in _client.creatures:
			var info: Dictionary = _client.creatures[id]
			var pos: Vector3 = info.pos
			# Seul un habitant du métier : ni garde, ni bête, ni passant d'une autre sorte.
			if not _has_job(info.kind, spot.place) or Vector2(pos.x - at.x, pos.z - at.y).length_squared() > AT_POST * AT_POST \
					or float(info.get("speed", 0.0)) > STILL or info.get("sleep", false) \
					or info.get("crouch", false):
				continue
			_creatures.work(id, spot.place, spot.yaw, _clock)
			var beat: float = entry.beat
			if entry.impact >= 0.0 and floorf(before / beat - entry.impact) < floorf(_clock / beat - entry.impact):
				_spark_at = spot.anvil
				_spark_age = 0.0
				hammered.emit(spot.anvil)
			break
	_sow(eye)
	_fly_sparks(delta)


## Qui passe dans un champ, près de la caméra, y sème.
func _sow(eye: Vector3) -> void:
	for id: int in _client.creatures:
		var info: Dictionary = _client.creatures[id]
		if not info.kind in SOWERS or (info.pos as Vector3).distance_squared_to(eye) > ACTIVE * ACTIVE:
			continue
		for field in _fields:
			var at: Vector3 = field.inv * info.pos
			if absf(at.x) < field.half.x and absf(at.z) < field.half.z:
				_creatures.stand_in(id, FIELD)
				break


static func _has_job(kind: String, place: String) -> bool:
	for job: Dictionary in Routines.JOBS.values():
		if job.place == place and job.kind == kind:
			return true
	return false


func _fly_sparks(delta: float) -> void:
	_spark_age += delta
	_sparks.visible = _spark_age < SPARK_TIME
	if not _sparks.visible:
		return
	for k in SPARKS:
		var a := k * 2.4
		var speed := 1.2 + 0.25 * (k % 4)
		var at := _spark_at + Vector3(cos(a) * speed, 1.8 - 0.2 * (k % 3), sin(a) * speed) * _spark_age
		at.y -= 6.0 * _spark_age * _spark_age
		_sparks.multimesh.set_instance_transform(k, Transform3D(Basis.IDENTITY, at))
