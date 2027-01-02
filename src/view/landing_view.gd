extends Node3D
## L'arrivée en barque, et les coffres posés sur les plages. N'affiche que ce que le client
## a reçu ; rien n'est décidé ici.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const Styles := preload("res://src/world/island_styles.gd")
const Offing := preload("res://src/view/voyage/offing.gd")

const CHEST_SIZE := Vector3(1.0, 0.6, 0.65)
const SEA_RUN := 34.0        ## mètres parcourus par la barque
const RUN_SPEED := 6.2       ## m/s, une fois à terre
const ASHORE := 3.6          ## secondes gardées, à la fin, pour sauter et courir
const POISE := 0.35          ## échouée, il attend ce peu avant de sauter
const HELM := 4              ## siège du passeur (BoatView.SEATS)
const DRAFT := 0.35          ## la barque s'échoue là où il reste si peu d'eau (m)
## Caméra : [derrière, au-dessus, à droite] de ce qu'on suit, en mer puis à terre.
const CAMERA_SEA := Vector3(3.5, 2.9, 9.0)
const CAMERA_LAND := Vector3(4.6, 2.4, 0.6)
## Rien n'est jamais plus près d'elle. Trop petit, la mer peu profonde et le sable se disputent les mêmes points.
const CAMERA_NEAR := 0.5

var camera := Camera3D.new()
var boat := BoatView.new()
var offing := Offing.new() ## notre navire, au large de la plage

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _chests := {} ## numéro -> ChestView
var _seen: Dictionary = {}
var _left := 0.0
var _sailing := false
var _me: FighterView      ## moi, à bord puis courant sur le sable
var _ferryman: FighterView ## le passeur, qui reste à la barre


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_data = data
	_client = client
	_player = player
	boat.visible = false
	add_child(boat)
	add_child(offing)
	offing.setup(data)
	camera.near = CAMERA_NEAR
	add_child(camera)


func _process(delta: float) -> void:
	if _client == null:
		return
	_show_chests()
	var state := _client.landing
	var sailing: bool = state.get("phase") == "sail"
	if sailing != _sailing:
		_sailing = sailing
		_player.visible = not sailing
		if sailing:
			camera.make_current()
			offing.anchor(state.spot)
			var crest: String = Cosmetics.decode(_client.my_look).crest
			offing.ship.wear(crest)
			boat.wear(crest)
			boat.visible = true
			# À terre, il regarde vers l'intérieur de l'île.
			_player.place(state.spot + Vector3.UP * 0.3, Vector3(0, _data.castle_y, 0))
		else:
			camera.clear_current()
			if _me != null:
				_me.queue_free()
				_me = null
				# Traversée passée : la barque était encore au large, elle repart du sable.
				boat.position = stranding(_data, _seen.spot)
				offing.recall(boat)
	offing.advance(delta)
	if not sailing:
		if offing.rowing():
			_steer_home(delta)
		return
	if not is_same(state, _seen):
		_seen = state
		_left = state.left
	_left = maxf(_left - delta, 0.0)
	_play(state.spot, LandingRules.SAIL_SECONDS - _left, delta)


## Où la barque s'échoue, devant ce départ : là où l'eau devient trop basse.
static func stranding(data: IslandData, spot: Vector3) -> Vector3:
	var out := Vector3(spot.x, 0, spot.z).normalized()
	var shore := Vector3(spot.x, 0, spot.z)
	for k in 60: # jusqu'à l'eau
		if data.height_at(shore.x, shore.z) < -DRAFT:
			break
		shore += out
	return shore


## La scène, « t » secondes après le départ : la barque approche, s'échoue, je saute et je
## cours vers l'endroit où la partie commence.
func _play(spot: Vector3, t: float, delta: float) -> void:
	var out := Vector3(spot.x, 0, spot.z).normalized()
	var shore := stranding(_data, spot)
	var landed := LandingRules.SAIL_SECONDS - ASHORE
	var sail := clampf(t / landed, 0.0, 1.0)
	var way := 1.0 - (1.0 - sail) * (1.0 - sail) # elle ralentit en touchant le fond
	boat.position = shore + out * SEA_RUN * (1.0 - way)
	boat.look_at(boat.position - out, Vector3.UP)
	boat.advance(delta, 2.0 * SEA_RUN * (1.0 - sail) / landed, sail >= 1.0)
	var leap := landed + POISE
	var ground := _dry(shore - out * BoatView.BOW_REACH)
	var info := {"id": 0, "heading": boat.rotation.y, "speed": 0.0, "weapon": "fists"}
	var ashore := clampf((t - leap) / BoatView.HOP_SECONDS, 0.0, 1.0)
	if ashore < 1.0:
		info.pos = boat.seat(0) if ashore <= 0.0 else BoatView.hop(boat.seat(0), ground, ashore)
	else:
		var goal := Vector3(spot.x, 0, spot.z)
		var from := Vector3(ground.x, 0, ground.z)
		var run := minf((t - leap - BoatView.HOP_SECONDS) * RUN_SPEED, from.distance_to(goal))
		info.pos = _dry(from.move_toward(goal, run))
		info.speed = RUN_SPEED if run < from.distance_to(goal) else 0.0
	if _me == null:
		_me = _sailor(info, _client.my_look)
		_ferryman = _sailor(info, "")
	_pose(_me, info, delta)
	_steer(delta)
	# La caméra quitte la barque pour se placer derrière moi, comme en partie.
	var k := smoothstep(leap + 0.1, leap + BoatView.HOP_SECONDS + 1.1, t)
	var watched := (boat.position + Vector3.UP * 1.2).lerp(_me.position + Vector3.UP * 1.5, k)
	var seen := CAMERA_SEA.lerp(CAMERA_LAND, k)
	camera.position = watched + out * seen.x + Vector3.UP * seen.y + out.cross(Vector3.UP) * seen.z
	camera.position.y = maxf(camera.position.y, _data.height_at(camera.position.x, camera.position.z) + 0.8)
	camera.look_at(watched - out * 4.0, Vector3.UP)


func _steer(delta: float) -> void:
	_pose(_ferryman, {"id": 1, "heading": boat.rotation.y, "speed": 0.0, "weapon": "fists", "pos": boat.seat(HELM)}, delta)


## Le passeur ramène la barque à notre navire ; rendus, ils montent à bord.
func _steer_home(delta: float) -> void:
	offing.row(delta)
	_steer(delta)
	if not offing.rowing():
		boat.visible = false
		_ferryman.queue_free()
		_ferryman = null


func _sailor(info: Dictionary, look: String) -> FighterView:
	var out := FighterView.new()
	out.delay = 0.0
	add_child(out)
	out.setup(info.merged({"look": look} if look != "" else {}))
	out.set_process(false) # placé ici, à chaque image
	return out


func _pose(who: FighterView, info: Dictionary, delta: float) -> void:
	who.apply(info)
	who._process(delta)
	who.position = info.pos
	who.rotation.y = info.heading


func _dry(at: Vector3) -> Vector3:
	return Vector3(at.x, _data.height_at(at.x, at.z), at.z)


func _show_chests() -> void:
	for info: Dictionary in _client.beach_chests:
		if not _chests.has(info.id):
			var chest := ChestView.make(Styles.at(_data, info.pos.x, info.pos.z), CHEST_SIZE)
			chest.position = info.pos - Vector3.UP * LandingRules.CHEST_HEIGHT
			chest.rotation.y = info.yaw
			add_child(chest)
			_chests[info.id] = chest
		_chests[info.id].set_open(info.open)
