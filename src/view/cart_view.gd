extends Node3D
## La charrette du convoi : caisse, coffre, bâche et charge, deux roues qui tournent, et son attelage de chevaux
## (convoy_catalog.gd TEAM). Trois modèles : celui du lieu d'où part le convoi (LOOKS), rangés dans
## assets/decor/objets par tools/concepts/ia/divers/divers_du_jeu.py.
## Même interface que les autres vues de créatures (creatures_view.gd), qui dit en plus d'où il part (« style »).

const AnimalView := preload("res://src/view/animal_view.gd")
const BodyLights := preload("res://src/view/body_lights.gd")
const Data := preload("res://src/creatures/convoy_catalog.gd")
const IslandData := preload("res://src/world/island_data.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const SiteGlows := preload("res://src/view/site_glows.gd")
const Styles := preload("res://src/world/island_styles.gd")

## Le chariot qui part de chaque sorte de lieu (choix d'Alexandre) : 3, de mer, s'il part de la rive ; 2, des monnayeurs, d'une
## ville haute ; 1, ferré, de partout ailleurs.
const LOOKS := {Styles.SEA: 3, Styles.GUILD: 2, Styles.MIST: 1, Styles.CASTLE: 1}
const BODY := "convoi_%d_caisse"
const WHEELS := "convoi_%d_roue"    ## celle de droite, autour de son moyeu ; celle de gauche est la même, retournée
const HARNESS := "convoi_%d_attelage" ## timon, palonnier, joug et traits
const WHEEL := 0.55                 ## rayon d'une roue (m)
const TRACK := 0.86                 ## du milieu de la caisse à une roue
const AXLE := 0.2                   ## l'essieu, en arrière du milieu
const LIGHTS := {"energy": 0.6, "halo_by_day": 0.25} ## part de la force de ses lanternes ; des halos en plein jour
const LIGHTS_REACH := 45.0          ## au-delà, ses lanternes brillent sans éclairer (m)
## Les rênes, visibles quand quelqu'un les tient : des mains du conducteur (x : écart, y : hauteur, z : vers
## l'avant de ses hanches) à la tête de chaque cheval (y : hauteur ; z : en arrière de son milieu), en m.
const REINS := {"hand": Vector3(0.09, 1.55, 0.40), "bit": Vector3(0.0, 1.55, 0.85), "thick": 0.018,
		"color": Color(0.17, 0.10, 0.05)}

var delay := 0.15 ## retard d'affichage, en secondes
var style := Styles.MIST ## le lieu d'où part le convoi (style_of) ; à donner avant setup

var _body := Node3D.new() ## tout le dessin, reculé sous le conducteur
var _led := false         ## conduite par le joueur : accrochée à lui, sans retard
var _speed := 0.0
var _reins := Node3D.new()
var _wheels: Array[Node3D] = []
var _horses: Array[Node3D] = []
var _places: Array[Vector3] = []
var _lights := BodyLights.new()
var _halos: Array[MultiMeshInstance3D] = []
var _halo_colors: Array[Color] = []
var _night := -1.0 ## pour laquelle les halos sont peints
var _goal := Vector3.ZERO
var _turn := 0.0


## Déplie d'avance les trois chariots (warmup.gd).
static func prepare() -> void:
	var names: Array[String] = []
	for look: int in LOOKS.values():
		names.append_array([BODY % look, WHEELS % look, HARNESS % look])
	PropModel.prepare(names)


## Le style du lieu d'où part un convoi : from, là où on l'a d'abord su en route (MatchClient.convoy_from) ; INF : pas encore, il
## est alors encore là où on le voit, en at.
static func style_of(data: IslandData, from: Vector3, at: Vector3) -> int:
	var p := from if from.is_finite() else at
	return Styles.at(data, p.x, p.z) if data != null else Styles.MIST


func setup(info: Dictionary) -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	position = info.pos
	rotation.y = info.heading
	_goal = info.pos
	_turn = info.heading
	add_child(_body)
	var look: int = LOOKS[style]
	PropModel.build(_body, BODY % look)
	PropModel.build(_body, HARNESS % look)
	for side: float in [-1.0, 1.0]:
		var wheel := Node3D.new()
		wheel.position = Vector3(TRACK * side, WHEEL, AXLE)
		_body.add_child(wheel)
		_wheels.append(wheel)
		var turned := Node3D.new()
		turned.rotation.y = PI if side < 0.0 else 0.0
		wheel.add_child(turned)
		PropModel.build(turned, WHEELS % look)
	var fires := PropModel.fires(BODY % look)
	_halos = SiteGlows.halos(_body, fires.get("halos", []))
	for halo in _halos:
		for k in halo.multimesh.instance_count:
			_halo_colors.append(halo.multimesh.get_instance_color(k))
	_lights.start(true, LIGHTS_REACH)
	for lamp: Array in fires.get("lights", []):
		_lights.add(_body, {"at": Vector3(lamp[0], lamp[1], lamp[2]), "color": Color(String(lamp[3])), "range": lamp[4], "energy": float(lamp[5]) * LIGHTS.energy, "flicker": true})
	_harness(int(info.id))
	_rein_in()


## Les chevaux, de part et d'autre du timon.
func _harness(id: int) -> void:
	var team: Dictionary = Data.TEAM
	for x: float in team.across:
		var horse := AnimalView.new()
		horse.towed = true
		_body.add_child(horse)
		var at := Vector3(x, 0.0, -float(team.ahead))
		horse.setup({"id": id * 2 + _horses.size(), "kind": team.kind, "pos": at, "heading": 0.0, "speed": 0.0})
		_horses.append(horse)
		_places.append(at)


## Une rêne de chaque côté, tendue de la main au mors.
func _rein_in() -> void:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = REINS.color
	var team: Dictionary = Data.TEAM
	for k in team.across.size():
		var x: float = team.across[k]
		var hand: Vector3 = REINS.hand
		var from := Vector3(signf(x) * hand.x, hand.y, -Data.DRIVER_AHEAD - hand.z)
		var to := Vector3(x, float(REINS.bit.y), -float(team.ahead) - float(REINS.bit.z))
		var strap := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(REINS.thick, REINS.thick, from.distance_to(to))
		box.material = paint
		strap.mesh = box
		strap.transform = Transform3D(Basis.looking_at(to - from), (from + to) * 0.5)
		_reins.add_child(strap)
	_reins.visible = false
	_body.add_child(_reins)


## Conduite par le joueur (match_view.gd), comme une monture.
func lead(heading: float, speed: float) -> void:
	if not _led:
		_led = true
		position = Vector3.ZERO
		_body.position.z = Data.DRIVER_AHEAD
		_reins.visible = true
	rotation.y = heading
	_speed = speed


## La place du passager telle que la charrette est dessinée.
func passenger_place() -> Dictionary:
	var back := _body.position.z + Data.PASSENGER_BACK - Data.DRIVER_AHEAD
	return {"pos": global_position + Vector3(0, 0, back).rotated(Vector3.UP, rotation.y), "heading": rotation.y + PI}


func seat() -> Dictionary:
	return {}


func set_coat(_coat: String) -> void:
	pass


func apply(info: Dictionary) -> void:
	_reins.visible = info.get("rider", 0) != 0
	_body.position.z = Data.DRIVER_AHEAD if _reins.visible else 0.0
	_goal = info.pos
	_turn = info.heading


func _process(delta: float) -> void:
	var rolled := _speed * delta
	if not _led:
		var share := minf(delta / maxf(delay, 0.02), 1.0)
		var before := position
		position = position.lerp(_goal, share)
		rotation.y = lerp_angle(rotation.y, _turn, share)
		rolled = Vector2(position.x - before.x, position.z - before.z).length()
	_lights.update(delta)
	_dim_halos()
	for wheel in _wheels:
		wheel.rotate_x(-rolled / WHEEL)
	# Les chevaux marchent du pas de la charrette.
	var pace := rolled / maxf(delta, 0.001)
	for k in _horses.size():
		_horses[k].apply({"pos": _places[k], "heading": 0.0, "speed": pace if pace > 0.1 else 0.0})


## Les halos pâlissent au grand jour.
func _dim_halos() -> void:
	if is_equal_approx(_night, BodyLights.night):
		return
	_night = BodyLights.night
	var next := 0
	for halo in _halos:
		for k in halo.multimesh.instance_count:
			var color := _halo_colors[next]
			halo.multimesh.set_instance_color(k, Color(color, color.a * lerpf(LIGHTS.halo_by_day, 1.0, _night)))
			next += 1


func play_hurt() -> void:
	var tween := create_tween()
	tween.tween_property(self, "scale", Vector3.ONE * 1.04, 0.06)
	tween.tween_property(self, "scale", Vector3.ONE, 0.1)


## Brisée : elle verse, puis disparaît.
func play_death() -> void:
	set_process(false)
	for horse in _horses: # dételés : ils s'enfuient
		horse.queue_free()
	_horses.clear()
	_reins.visible = false
	var tween := create_tween()
	tween.tween_property(self, "rotation:z", 1.2, 0.6)
	tween.tween_interval(6.0)
	tween.tween_callback(queue_free)


func play_attack(_weapon: String) -> void:
	pass


func play_block(_parry: bool, _broken: bool) -> void:
	pass
