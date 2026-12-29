extends Node3D
## Les métiers à l'écran : enclume et foyer du forgeron, panier du pêcheur, et les gestes
## de l'habitant qui s'y tient (resident_view.gd) ; le fermier qui passe dans un champ y sème.
## Affichage seul, sans collision. Les postes viennent de world/work_spots.gd, les mêmes que
## ceux où le serveur les envoie.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const WorkSpots := preload("res://src/world/work_spots.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Catalog := preload("res://src/view/work_catalog.gd")
const Routines := preload("res://src/creatures/routine_catalog.gd")

const SEEN := 90.0        ## au-delà, les outils ne sont plus dessinés
const ACTIVE := 45.0      ## au-delà, personne ne s'anime
const AT_POST := 2.0      ## à cette distance de son poste, il travaille
const STILL := 0.3        ## m/s
const TILT_REACH := 0.6   ## la pente du sol se lit d'aussi loin de chaque côté (m)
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
	for spot in spots:
		var entry: Dictionary = Catalog.WORK[spot.place]
		var at: Vector2 = spot.pos + spot.face * float(entry.ahead)
		var node := MeshInstance3D.new()
		node.mesh = LootView.painted(entry.prop)
		node.position = Vector3(at.x, data.height_at(spot.pos.x, spot.pos.y), at.y)
		node.rotation.y = atan2(-spot.face.x, -spot.face.y) # -z vers l'ouvrage
		if entry.get("tilts", false):
			var side := Vector2(-spot.face.y, spot.face.x) * TILT_REACH
			node.rotation.z = atan2(data.height_at(at.x + side.x, at.y + side.y) - data.height_at(at.x - side.x, at.y - side.y), 2.0 * TILT_REACH)
		node.visibility_range_end = SEEN
		add_child(node)
		spot["yaw"] = node.rotation.y
		spot["mark"] = node.transform * (entry.get("mark", Vector3.ZERO) as Vector3)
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


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		update(delta, camera.global_position)


## Une image : qui se tient à son poste, près de la caméra, travaille.
func update(delta: float, eye: Vector3) -> void:
	var before := _clock
	_clock += delta
	for spot in spots:
		if (spot.mark as Vector3).distance_squared_to(eye) > ACTIVE * ACTIVE:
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
			_creatures.work(id, spot.place, spot.yaw, _clock, spot.mark)
			var beat: float = entry.beat
			if entry.impact >= 0.0 and floorf(before / beat - entry.impact) < floorf(_clock / beat - entry.impact):
				_spark_at = spot.mark
				_spark_age = 0.0
				hammered.emit(spot.mark)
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
				_creatures.be_in(id, FIELD)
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
