extends Node3D
## Un mini-boss : sa silhouette (SHAPES), sa vie, et surtout ses attaques annoncées au sol.
## Mêmes méthodes que les autres vues de créatures (creatures_view.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BodyMesh := preload("res://src/view/body_mesh.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")

## size : facteur de taille ; arm : [écart à l'axe, hauteur de l'épaule] ; hip : [écart, hauteur].
const SHAPES := {
	"troll": {"size": 1.9, "arm": [0.52, 1.35], "hip": [0.22, 0.7], "held": "troll_club"},
	"sorcerer": {"size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "held": ""},
	"knight": {"size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85], "held": "sword"},
}
const BAR := 10
const TURN := 10.0           ## vivacité du demi-tour, sans « turn » dans le catalogue
const EASE := 14.0           ## vivacité du retour à la marche
const DEATH_SECONDS := 5.0
const SNAP := 6.0            ## au-delà, il a disparu et reparu
const DASH_SECONDS := 0.45   ## durée à l'écran d'une charge (la simulation la fait d'un tic)
const DASH_LATE := 0.6       ## le saut de position arrive au plus aussi tard après l'impact
const DASH_MIN := 1.5        ## en deçà, ce n'est pas le bond de la charge
const DASH_LEAN := 0.55      ## il fonce penché en avant (rad)
const DUST := Color(0.55, 0.47, 0.36)
const ROCK := Color(0.38, 0.36, 0.34)
const DUST_EVERY := 1.6      ## un nuage de poussière tous les tant de mètres
const DUST_SECONDS := 0.7
const BAR_PIXEL := 0.008

var delay := 0.15
var dying := false

var _kind := ""
var _shape: Dictionary
var _rig: Node3D
var _arms: Array[Node3D] = []
var _legs: Array[Node3D] = []
var _bar: Label3D
var _to := Vector3.ZERO
var _turn := 0.0
var _speed := 0.0
var _phase := 0.0
var _gesture := ""           ## geste d'attaque en cours (boss_gestures.gd)
var _elapsed := 0.0          ## secondes depuis son annonce
var _windup := 1.0
var _pose: Dictionary = Gestures.REST.duplicate()
var _from: Dictionary = Gestures.REST ## pose au départ du geste
var _held: MeshInstance3D    ## l'arme au poing, s'il en a une
var _prop: MeshInstance3D    ## ce qu'un geste lui met dans les mains
var _hurt := 0.0
var _dead := 0.0
var _dash_due := 0.0         ## une charge est annoncée : le prochain bond se montre
var _dash := 1.0             ## part faite de la charge à l'écran, 1 hors charge
var _dash_from := Vector3.ZERO
var _dusted := 0.0           ## mètres déjà semés de poussière
var _marks := ZoneMarks.new() ## les zones annoncées, au sol


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_shape = SHAPES[Catalog.KINDS[_kind].figure]
	position = info.pos
	_to = position
	_turn = info.get("heading", 0.0)
	rotation.y = _turn
	_build()
	add_child(_marks)
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.get("speed", 0.0)
	var pos: Vector3 = info.get("pos", _to)
	if _dash_due > 0.0 and pos.distance_to(_to) > DASH_MIN:
		_dash_due = 0.0
		_dash = 0.0
		_dusted = 0.0
		_dash_from = position
	elif pos.distance_to(_to) > SNAP:
		position = pos
		_dash = 1.0
	_to = pos
	_turn = info.get("heading", _turn)
	if info.has("health"):
		var full := clampi(ceili(float(info.health) * BAR), 0, BAR)
		_bar.text = "%s\n%s%s" % [Catalog.title(_kind), "■".repeat(full), "□".repeat(BAR - full)]


func play_attack(_weapon: String) -> void:
	pass # ses attaques s'annoncent par play_warn


func play_hurt() -> void:
	_hurt = 0.15


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_death() -> void:
	dying = true
	_bar.visible = false
	_marks.clear()


## Les zones de l'attaque qui se prépare (boss_moves.zones_for), dans « seconds ».
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	_gesture = Moves.MOVES[move].get("gesture", "")
	_elapsed = 0.0
	_windup = maxf(seconds, 0.01)
	_from = _pose.duplicate()
	if Moves.MOVES[move].get("effect", "") == "dash":
		_dash_due = seconds + DASH_LATE
	_marks.show_zones(move, zones, seconds)


## Vrai pendant qu'on le voit foncer.
func charging() -> bool:
	return _dash < 1.0


## La course de la charge, de son départ jusqu'à sa place, semée de poussière.
func _rush(delta: float) -> void:
	_dash = minf(_dash + delta / DASH_SECONDS, 1.0)
	position = _dash_from.lerp(_to, _dash)
	var length := _dash_from.distance_to(_to)
	while _dusted <= length * _dash:
		_puff(_dash_from.lerp(_to, _dusted / maxf(length, 0.01)))
		_dusted += DUST_EVERY
	rotation.y = _turn
	_phase += delta * 22.0
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		_legs[k].rotation.x = sin(_phase) * side * 0.9
		_arms[k].rotation.x = 1.3 # l'arme pointée devant lui
	_rig.rotation.x = -DASH_LEAN if _dash < 1.0 else 0.0


func _puff(at: Vector3) -> void:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3(0.6, 0.45, 0.6), DUST)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.top_level = true
	add_child(node)
	node.position = at + Vector3.UP * 0.35
	var fade := node.create_tween() if node.is_inside_tree() else null
	if fade != null:
		fade.set_parallel()
		fade.tween_property(node, "scale", Vector3(2.0, 0.2, 2.0), DUST_SECONDS)
		fade.tween_property(node, "position:y", at.y + 1.0, DUST_SECONDS)
		fade.chain().tween_callback(node.queue_free)


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func _process(delta: float) -> void:
	if dying:
		_dead += delta
		_rig.rotation.x = -minf(_dead * 2.2, 1.0) * PI * 0.5
		if _dead > DEATH_SECONDS:
			queue_free()
		return
	_dash_due = maxf(_dash_due - delta, 0.0)
	if charging():
		_rush(delta)
		_gesture = ""
		_prop.visible = false
		_pose = Gestures.REST.duplicate()
		return
	position = position.lerp(_to, minf(delta / maxf(delay, 0.03), 1.0))
	rotation.y = lerp_angle(rotation.y, _turn,
			minf(delta * float(Catalog.KINDS[_kind].get("turn", TURN)), 1.0))
	_phase += delta * _speed * 1.7 / float(_shape.size)
	var swing := sin(_phase) * minf(_speed / 3.0, 1.0) * 0.55
	for k in 2:
		_legs[k].rotation.x = swing * (1.0 if k == 0 else -1.0)
	_animate(delta, swing)
	_hurt = maxf(_hurt - delta, 0.0)
	_rig.position.x = sin(_hurt * 90.0) * 0.06 if _hurt > 0.0 else 0.0


## Le buste et les bras : le geste d'attaque en cours, sinon le balancement de la marche.
func _animate(delta: float, swing: float) -> void:
	var prop := false
	if _gesture != "":
		_elapsed += delta
		_pose = Gestures.sample(_gesture, _elapsed, _windup, _from)
		prop = Gestures.GESTURES[_gesture].has("prop") \
				and _elapsed < _windup - Gestures.swing_time(_gesture, _windup) * 0.5
		if _elapsed >= Gestures.length(_windup):
			_gesture = ""
	else:
		var walk: Dictionary = Gestures.REST.duplicate()
		walk.r = Vector3(-swing * 0.6, 0, 0)
		walk.l = Vector3(swing * 0.6, 0, 0)
		_pose = Gestures.mix(_pose, walk, minf(delta * EASE, 1.0))
	_arms[0].rotation = _pose.r
	_arms[1].rotation = _pose.l
	_rig.rotation = Vector3(_pose.lean, _pose.twist, 0.0)
	_rig.position.y = -float(_pose.dip)
	_prop.visible = prop
	if _held != null:
		_held.rotation.x = _pose.wrist
		_held.visible = not prop


# --- Silhouettes -------------------------------------------------------------

func _part(parent: Node3D, fill: Callable, at := Vector3.ZERO) -> Node3D:
	var node := MeshInstance3D.new()
	var mb := MeshBuilder.new()
	fill.call(mb)
	node.mesh = mb.mesh(LootView.material())
	node.position = at
	parent.add_child(node)
	return node


func _build() -> void:
	_rig = Node3D.new()
	_rig.scale = Vector3.ONE * float(_shape.size)
	add_child(_rig)
	var figure: String = Catalog.KINDS[_kind].figure
	_part(_rig, Callable(self, "_body_" + figure))
	for side: float in [1.0, -1.0]:
		var arm := _part(_rig, Callable(self, "_arm_" + figure),
				Vector3(side * float(_shape.arm[0]), _shape.arm[1], 0))
		_arms.append(arm)
		_legs.append(_part(_rig, Callable(self, "_leg_" + figure),
				Vector3(side * float(_shape.hip[0]), _shape.hip[1], 0)))
	if _shape.held != "":
		_held = MeshInstance3D.new()
		_held.mesh = LootView.weapon_mesh(_shape.held)
		_held.position = Vector3(0, -0.72, 0)
		_held.rotation.x = Gestures.REST.wrist
		_arms[0].add_child(_held)
	_prop = _part(_rig, func(mb: MeshBuilder) -> void:
		mb.blob(Vector3.ZERO, Vector3(0.5, 0.42, 0.46), ROCK), Vector3(0, 2.3, 0))
	_prop.visible = false
	_bar = Label3D.new()
	_bar.modulate = Color(1.0, 0.82, 0.3)
	_bar.outline_size = 14
	_bar.font_size = 56
	_bar.pixel_size = BAR_PIXEL
	_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bar.position.y = float(Catalog.KINDS[_kind].tall) + 0.9
	add_child(_bar)


const TROLL_SKIN := Color(0.42, 0.50, 0.34)
const HIDE := Color(0.32, 0.22, 0.14)
const BONE := Color(0.86, 0.82, 0.70)


func _body_troll(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	mb.blob(Vector3(0, 1.08, 0), Vector3(0.46, 0.44, 0.36), TROLL_SKIN)
	mb.blob(Vector3(0, 1.36, 0.04), Vector3(0.52, 0.30, 0.34), TROLL_SKIN.darkened(0.08))
	mb.box(id, Vector3(-0.34, 0.62, -0.28), Vector3(0.34, 0.84, 0.28), HIDE)
	mb.blob(Vector3(0, 1.64, -0.14), Vector3(0.24, 0.22, 0.22), TROLL_SKIN)
	mb.blob(Vector3(0, 1.60, -0.36), Vector3(0.09, 0.08, 0.09), TROLL_SKIN.darkened(0.2)) # nez
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.09 - 0.035, 1.68, -0.36), Vector3(side * 0.09 + 0.035, 1.73, -0.32),
				Color(1.0, 0.78, 0.1))
		mb.cone(id, Vector3(side * 0.10, 1.46, -0.31), 0.04, 0.0, 0.15, 5, BONE) # défenses
		mb.cone(Transform3D(Basis(Vector3.BACK, -side * 1.2), Vector3(side * 0.22, 1.68, -0.08)), Vector3.ZERO,
				0.08, 0.0, 0.24, 5, TROLL_SKIN.darkened(0.15)) # oreilles
	mb.blob(Vector3(-0.3, 1.55, 0.14), Vector3(0.2, 0.14, 0.18), Color(0.25, 0.34, 0.16)) # mousse


func _arm_troll(mb: MeshBuilder) -> void:
	mb.blob(Vector3(0, -0.14, 0), Vector3(0.17, 0.24, 0.17), TROLL_SKIN)
	mb.blob(Vector3(0, -0.50, -0.02), Vector3(0.15, 0.26, 0.15), TROLL_SKIN.darkened(0.06))
	mb.blob(Vector3(0, -0.76, -0.02), Vector3(0.15, 0.14, 0.15), TROLL_SKIN.darkened(0.16))


func _leg_troll(mb: MeshBuilder) -> void:
	BodyMesh.loft(mb, Transform3D.IDENTITY, TROLL_LEG, TROLL_SKIN.darkened(0.1), false, true)
	BodyMesh.loft(mb, Transform3D.IDENTITY, [[-0.70, 0.17, 0.21, -0.05], [-0.62, 0.16, 0.19, -0.05],
			[-0.54, 0.12, 0.12, 0.01]], TROLL_SKIN.darkened(0.22))
	for k in 3: # griffes
		mb.cone(Transform3D(Basis(Vector3.RIGHT, -PI * 0.5), Vector3((k - 1) * 0.09, -0.665, -0.23)), Vector3.ZERO,
				0.035, 0.0, 0.09, 4, BONE)


const ROBE := Color(0.20, 0.12, 0.36)
const GLOW := Color(0.45, 0.90, 1.0)


func _body_sorcerer(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	mb.cone(id, Vector3(0, 0.08, 0), 0.46, 0.24, 0.95, 9, ROBE)
	mb.cone(id, Vector3(0, 1.0, 0), 0.25, 0.30, 0.46, 9, ROBE.lightened(0.08))
	mb.cone(id, Vector3(0, 0.95, 0), 0.265, 0.265, 0.08, 9, LootView.GOLD)
	mb.blob(Vector3(0, 1.62, 0), Vector3(0.17, 0.19, 0.17), Color(0.80, 0.66, 0.55))
	mb.cone(id, Vector3(0, 1.20, -0.19), 0.03, 0.14, 0.38, 6, Color(0.88, 0.88, 0.86)) # barbe
	mb.cone(id, Vector3(0, 1.74, 0), 0.40, 0.38, 0.04, 10, ROBE.darkened(0.3))
	mb.cone(id, Vector3(0, 1.78, 0), 0.22, 0.0, 0.62, 8, ROBE.darkened(0.2))
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.07 - 0.025, 1.64, -0.18), Vector3(side * 0.07 + 0.025, 1.68, -0.14), GLOW)


func _arm_sorcerer(mb: MeshBuilder) -> void:
	mb.cone(Transform3D.IDENTITY, Vector3(0, -0.58, 0), 0.15, 0.08, 0.62, 7, ROBE)
	mb.blob(Vector3(0, -0.66, 0), Vector3(0.07, 0.07, 0.07), Color(0.80, 0.66, 0.55))
	mb.blob(Vector3(0, -0.80, -0.04), Vector3(0.09, 0.09, 0.09), GLOW)


func _leg_sorcerer(mb: MeshBuilder) -> void:
	mb.box(Transform3D.IDENTITY, Vector3(-0.08, -0.70, -0.17), Vector3(0.08, -0.55, 0.08), Color(0.14, 0.09, 0.07))


## Membres à pans (body_mesh.gd) : [hauteur, demi-largeur, demi-profondeur, décalage en z].
const TROLL_LEG: Array = [[-0.60, 0.13, 0.12, 0.02], [-0.45, 0.11, 0.11, 0.0], [-0.30, 0.14, 0.14, -0.03],
		[0.06, 0.17, 0.17, 0.01]]
const KNIGHT_ARM: Array = [[-0.66, 0.065, 0.065, 0.0], [-0.40, 0.092, 0.092, 0.0], [-0.33, 0.072, 0.072, 0.0],
		[-0.08, 0.095, 0.095, 0.0], [0.05, 0.072, 0.072, 0.0]]
const KNIGHT_LEG: Array = [[-0.74, 0.075, 0.075, 0.0], [-0.52, 0.11, 0.11, 0.0], [-0.42, 0.085, 0.085, -0.02],
		[-0.20, 0.108, 0.108, 0.0], [0.04, 0.11, 0.11, 0.0]]

const BLACK_IRON := Color(0.17, 0.17, 0.21)
const CURSE := Color(0.70, 0.35, 0.95)


func _body_knight(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.loft(mb, id, [[0.85, 0.24, 0.17, 0.0], [1.0, 0.22, 0.16, 0.0], [1.36, 0.31, 0.185, 0.0],
			[1.46, 0.29, 0.175, 0.0], [1.54, 0.17, 0.11, 0.0]], BLACK_IRON, true, true, 0.8)
	mb.box(id, Vector3(-0.21, 1.02, -0.22), Vector3(0.21, 1.42, -0.17), BLACK_IRON.lightened(0.14))
	mb.box(id, Vector3(-0.04, 1.06, -0.24), Vector3(0.04, 1.38, -0.21), CURSE)
	mb.box(id, Vector3(-0.31, 0.82, -0.2), Vector3(0.31, 0.93, 0.2), LootView.LEATHER)
	BodyMesh.loft(mb, id, [[1.54, 0.16, 0.17, 0.0], [1.62, 0.19, 0.19, 0.0], [1.84, 0.19, 0.19, 0.0],
			[1.94, 0.11, 0.11, 0.0]], BLACK_IRON.lightened(0.06), false, true, 0.75)
	mb.box(id, Vector3(-0.15, 1.72, -0.21), Vector3(0.15, 1.77, -0.18), CURSE)
	for side: float in [-1.0, 1.0]:
		mb.cone(Transform3D(Basis(Vector3.BACK, -side * 0.9), Vector3(side * 0.18, 1.88, 0)), Vector3.ZERO,
				0.06, 0.0, 0.32, 5, BONE)
		mb.blob(Vector3(side * 0.40, 1.48, 0), Vector3(0.18, 0.14, 0.2), BLACK_IRON.lightened(0.1))
	mb.hexa(id, [Vector3(-0.40, 0.25, 0.30), Vector3(0.40, 0.25, 0.30), Vector3(0.40, 0.25, 0.36), Vector3(-0.40, 0.25, 0.36)],
			[Vector3(-0.28, 1.5, 0.19), Vector3(0.28, 1.5, 0.19), Vector3(0.28, 1.5, 0.24), Vector3(-0.28, 1.5, 0.24)],
			Color(0.24, 0.06, 0.30))


func _arm_knight(mb: MeshBuilder) -> void:
	BodyMesh.loft(mb, Transform3D.IDENTITY, KNIGHT_ARM, BLACK_IRON)
	BodyMesh.loft(mb, Transform3D.IDENTITY, [[-0.79, 0.07, 0.08, 0.0], [-0.71, 0.11, 0.115, 0.0],
			[-0.62, 0.09, 0.09, 0.0]], BLACK_IRON.lightened(0.12))


func _leg_knight(mb: MeshBuilder) -> void:
	BodyMesh.loft(mb, Transform3D.IDENTITY, KNIGHT_LEG, BLACK_IRON, false, true)
	BodyMesh.loft(mb, Transform3D.IDENTITY, [[-0.85, 0.12, 0.16, -0.04], [-0.78, 0.115, 0.15, -0.04],
			[-0.70, 0.085, 0.09, 0.0]], BLACK_IRON.lightened(0.1))
