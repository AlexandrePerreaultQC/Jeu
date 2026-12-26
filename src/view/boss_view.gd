extends Node3D
## Un mini-boss : sa silhouette (SHAPES), sa vie, et surtout ses attaques annoncées au sol.
## Mêmes méthodes que les autres vues de créatures (creatures_view.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Body := preload("res://src/view/body_parts.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")

## model : début du nom de ses pièces (monstres.py) ; size : facteur de taille ; arm : [écart à l'axe, hauteur de l'épaule] ; hip : [écart, hauteur].
const SHAPES := {
	"troll": {"model": "troll", "size": 1.9, "arm": [0.52, 1.35], "hip": [0.22, 0.7], "held": "troll_club"},
	"sorcerer": {"model": "sorcier", "size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "held": ""},
	"knight": {"model": "chevalier", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85], "held": "sword"},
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

## Une pièce peinte de tools/blender/monstres.py.
func _part(parent: Node3D, piece: String, at := Vector3.ZERO) -> Node3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece(piece)
	node.material_override = Body.monster_paint()
	node.position = at
	parent.add_child(node)
	return node


func _build() -> void:
	_rig = Node3D.new()
	_rig.scale = Vector3.ONE * float(_shape.size)
	add_child(_rig)
	var figure: String = _shape.model
	_part(_rig, figure + "_corps")
	for side: float in [1.0, -1.0]:
		var arm := _part(_rig, figure + "_bras",
				Vector3(side * float(_shape.arm[0]), _shape.arm[1], 0))
		_arms.append(arm)
		_legs.append(_part(_rig, figure + "_jambe",
				Vector3(side * float(_shape.hip[0]), _shape.hip[1], 0)))
	if _shape.held != "":
		_held = MeshInstance3D.new()
		_held.mesh = LootView.weapon_mesh(_shape.held)
		_held.position = Vector3(0, -0.72, 0)
		_held.rotation.x = Gestures.REST.wrist
		_arms[0].add_child(_held)
	_prop = _part(_rig, "rocher_lance", Vector3(0, 2.3, 0))
	_prop.visible = false
	_bar = Label3D.new()
	_bar.modulate = Color(1.0, 0.82, 0.3)
	_bar.outline_size = 14
	_bar.font_size = 56
	_bar.pixel_size = BAR_PIXEL
	_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bar.position.y = float(Catalog.KINDS[_kind].tall) + 0.9
	add_child(_bar)
