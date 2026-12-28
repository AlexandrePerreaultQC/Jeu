extends Node3D
## Un mini-boss : sa silhouette (SHAPES), sa vie, et surtout ses attaques annoncées au sol.
## Mêmes méthodes que les autres vues de créatures (creatures_view.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Body := preload("res://src/view/body_parts.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")
const Decor := preload("res://src/view/decor.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")
const BossMotion := preload("res://src/view/boss_motion.gd")
const WindedMark := preload("res://src/view/winded_mark.gd")
const WakeMarks := preload("res://src/view/wake_marks.gd")
const Hinges := preload("res://src/view/hinges.gd")
const BodyLights := preload("res://src/view/body_lights.gd")

## model : nom de son image et début du nom de ses pièces (tools/concepts/ia) ; size : facteur de
## taille ; arm : [écart à l'axe, hauteur de l'épaule] ; hip : [écart, hauteur] ; held : son arme ;
## club : la pièce de son arme à lui, avec son image ; lights : ses lumières (body_lights.gd, repère
## du modèle à la taille 1) ; on : ce qui les porte, le buste sinon « hands » (une à chaque main) ou
## « held » (son arme) ; open : il vit dehors, le jour les adoucit.
const SHAPES := {
	# Les trois trolls : mêmes mesures et mêmes gestes, chacun son allure, sa massue et ses lumières.
	"troll": {"model": "troll_mousse", "size": 1.9, "arm": [0.52, 1.35], "hip": [0.22, 0.7],
			"held": "troll_club", "club": "massue_mousse", "lights": [ # la pierre gravée sur son torse
			{"at": Vector3(-0.07, 1.16, -0.40), "color": Color(0.35, 1.0, 0.9), "energy": 0.8, "range": 2.0}]},
	"troll_epaves": {"model": "troll_epaves", "size": 1.9, "arm": [0.52, 1.35], "hip": [0.22, 0.7],
			"held": "troll_club", "club": "massue_epaves", "lights": [ # sa lanterne
			{"at": Vector3(-0.12, 1.74, -0.54), "color": Color(1.0, 0.70, 0.38), "energy": 1.8, "range": 3.5, "flicker": true}]},
	"troll_clochers": {"model": "troll_clochers", "size": 1.9, "arm": [0.52, 1.35], "hip": [0.22, 0.7],
			"held": "troll_club", "club": "massue_clochers", "lights": [ # les bougies de son clocher
			{"at": Vector3(0.0, 2.04, 0.28), "color": Color(1.0, 0.66, 0.34), "energy": 1.7, "range": 3.8, "flicker": true},
			{"at": Vector3(0.02, 1.94, -0.20), "color": Color(1.0, 0.66, 0.34), "energy": 1.1, "range": 2.8, "flicker": true}]},
	# Les deux sorciers : l'un porte ses pierres levées, l'autre ses plumes et ses feux follets.
	"sorcerer": {"model": "sorcier_menhirs", "size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "held": "", "open": true, "lights": [
			{"at": Vector3(0.0, 1.95, 0.02), "color": Color(0.25, 0.62, 1.0), "energy": 1.5, "range": 1.7},
			{"at": Vector3(0.0, -0.80, -0.16), "color": Color(0.25, 0.62, 1.0), "energy": 0.9, "range": 1.3, "on": "hands"}]},
	"raven": {"model": "sorcier_corbeau", "size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "held": "", "open": true, "lights": [
			{"at": Vector3(0.0, 1.62, -0.52), "color": Color(0.35, 1.0, 0.45), "energy": 1.0, "range": 1.3},
			{"at": Vector3(0.0, -0.80, -0.16), "color": Color(0.35, 1.0, 0.45), "energy": 1.1, "range": 1.5,
					"on": "hands", "flicker": true}]},
	# L'idole de la météorite : la lave luit entre ses plaques de verre noir.
	"magma": {"model": "golem_obsidienne", "size": 2.45, "arm": [0.60, 1.40], "hip": [0.25, 0.70], "held": "", "open": true, "lights": [
			{"at": Vector3(0.0, 1.33, -0.55), "color": Color(1.0, 0.16, 0.12), "energy": 2.2, "range": 2.6, "flicker": true},
			{"at": Vector3(0.0, 1.94, 0.31), "color": Color(1.0, 0.16, 0.12), "energy": 1.8, "range": 2.6},
			{"at": Vector3(0.0, -0.62, -0.30), "color": Color(1.0, 0.20, 0.13), "energy": 0.9, "range": 1.7, "on": "hands"}]},
	# Les trois chevaliers maudits : mêmes mesures, chacun son armure, son épée et sa lumière.
	"knight": {"model": "chevalier_gisant", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85],
			"held": "sword", "club": "epee_gisant", "open": true, "lights": [ # le vitrail dans son dos, et ses fêlures
			{"at": Vector3(0.25, 1.79, 0.09), "color": Color(0.54, 0.30, 1.0), "energy": 1.4, "range": 1.7},
			{"at": Vector3(-0.25, 1.79, 0.09), "color": Color(0.54, 0.30, 1.0), "energy": 1.4, "range": 1.7},
			{"at": Vector3(0.0, 0.0, -0.45), "color": Color(0.63, 0.38, 1.0), "energy": 0.7, "range": 1.2, "on": "held"}]},
	"thorns": {"model": "chevalier_ronces", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85],
			"held": "sword", "club": "epee_ronces", "open": true, "lights": [ # la rose de braise dans sa poitrine
			{"at": Vector3(-0.12, 1.21, -0.37), "color": Color(1.0, 0.29, 0.11), "energy": 1.7, "range": 1.7, "flicker": true},
			{"at": Vector3(0.0, 1.95, -0.22), "color": Color(1.0, 0.35, 0.13), "energy": 0.8, "range": 1.0}]},
	"swords": {"model": "chevalier_epees", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85],
			"held": "sword", "club": "epee_neuvieme", "open": true, "lights": [ # le feu froid qui l'anime
			{"at": Vector3(0.0, 2.10, 0.07), "color": Color(0.13, 0.78, 0.85), "energy": 1.6, "range": 1.8, "flicker": true},
			{"at": Vector3(0.0, 1.45, 0.55), "color": Color(0.13, 0.78, 0.85), "energy": 1.6, "range": 1.8},
			{"at": Vector3(0.0, 0.0, -0.50), "color": Color(0.13, 0.78, 0.85), "energy": 0.9, "range": 1.3, "on": "held"}]},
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
const DASH_PACE := 2.2       ## il court à tant de fois son pas de marche
const WAIST := 0.75          ## part d'une inclinaison du buste qui plie à la taille, le bassin restant sur les pieds
const HAND := Vector3(0, -0.72, 0) ## la poignée de son arme, sous l'épaule (à sa taille 1)
const OVERHEAD := Vector3(0, 2.35, 0) ## ce qu'il va lancer, tenu des deux mains
const GRIP := 0.4            ## le poignet suit cette part du pli du coude
const CROUCH := 0.6          ## genoux articulés : part du tassement d'un geste prise en pliant
const STANCE := 0.5          ## … et part qui reste en fente, un pied devant
const HIP_TWIST := 0.3       ## part de la vrille du buste que suivent les jambes
const LIGHT_FADE := 40.0     ## au-delà, ses lumières s'éteignent (m)
const DUST := Color(0.66, 0.58, 0.46, 0.75)
const DUST_SIZE := 2.2
const DUST_EVERY := 1.6      ## un nuage de poussière tous les tant de mètres
const DUST_SECONDS := 1.0
## L'arme s'abat au sol : nuages en couronne et mottes projetées.
const SLAM := {"puffs": 8, "big": 1.15, "clods": 9, "ring": 0.75, "throw": Vector2(1.2, 2.6), "high": Vector2(0.7, 1.7),
		"seconds": 0.65, "clod": Color(0.27, 0.21, 0.15)}
const BAR_PIXEL := 0.008

var delay := 0.15
var dying := false

var _kind := ""
var _shape: Dictionary
var _rig: Node3D
var _joints: Dictionary      ## coudes et genoux (hinges.gd), vide : membres raides
var _lowered := 0.0          ## debout, de combien le bassin est descendu
var _arms: Array[Node3D] = []
var _hands: Array[Node3D] = [] ## au bout de chaque bras : ce qu'il y porte de lumières
var _legs: Array[Node3D] = []
var _bar: Label3D
var _to := Vector3.ZERO
var _turn := 0.0
var _speed := 0.0
var _gesture := ""           ## geste d'attaque en cours (boss_gestures.gd)
var _elapsed := 0.0          ## secondes depuis son annonce
var _windup := 1.0
var _slammed := false        ## son arme a touché le sol, pour ce geste
var _pose: Dictionary = Gestures.REST.duplicate()
var _from: Dictionary = Gestures.REST ## pose au départ du geste
var _held: MeshInstance3D    ## l'arme au poing, s'il en a une
var _prop: MeshInstance3D    ## ce qu'un geste lui met dans les mains
var _motion := BossMotion.new() ## pas, souffle, sursaut, chute
var _hips: Array[Vector3] = [] ## les hanches, dans le repère du corps
var _dead := 0.0
var _dash_due := 0.0         ## une charge est annoncée : le prochain bond se montre
var _dash := 1.0             ## part faite de la charge à l'écran, 1 hors charge
var _dash_from := Vector3.ZERO
var _dusted := 0.0           ## mètres déjà semés de poussière
var _marks := ZoneMarks.new() ## les zones annoncées, au sol
var _winded := WindedMark.new()
var _wake := 1.0 ## part faite de son lever : 0 endormi, 1 debout (boss_wake.gd)
var _wake_marks := WakeMarks.new()
var _lights := BodyLights.new()


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_shape = SHAPES[Catalog.KINDS[_kind].figure]
	position = info.pos
	_to = position
	_turn = info.get("heading", 0.0)
	rotation.y = _turn
	_build()
	_marks.accent = _shape.lights[0].color
	add_child(_marks)
	var tall := float(Catalog.KINDS[_kind].tall)
	_winded.setup(Vector3(0, tall * 0.66, -0.3 * float(_shape.size)), tall + 1.4, float(_shape.size))
	add_child(_winded)
	_wake_marks.setup(Catalog.KINDS[_kind].get("sleep", {}).get("how", ""), tall)
	add_child(_wake_marks)
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.get("speed", 0.0)
	_wake = info.get("wake", 1.0)
	_wake_marks.show_wake(_wake)
	_bar.visible = _wake >= 1.0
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
	_motion.flinch()


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_death() -> void:
	dying = true
	_motion.die()
	_winded.stop()
	_prop.visible = false
	_bar.visible = false
	_marks.clear()


## Les zones de l'attaque qui se prépare (boss_moves.zones_for), dans « seconds ».
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	_gesture = Moves.MOVES[move].get("gesture", "")
	_elapsed = 0.0
	_slammed = false
	_windup = maxf(seconds, 0.01)
	_from = _pose.duplicate()
	if Moves.MOVES[move].get("effect", "") in ["dash", "retreat"]:
		_dash_due = seconds + DASH_LATE
	_marks.show_zones(move, zones, seconds)
	_winded.stop()
	if Gestures.GESTURES.get(_gesture, {}).get("throws", false): # il soulève ce qu'il va lancer
		var load := ZoneThings.held(Moves.MOVES[move])
		_prop.mesh = load.mesh
		_prop.material_override = load.paint
		_prop.transform = Transform3D(Basis.IDENTITY, OVERHEAD) * (load.at as Transform3D)


## Il reprend son souffle, « seconds » durant ; spent : à bout.
func play_rest(seconds: float, spent: bool) -> void:
	if not dying:
		_winded.start(seconds, spent)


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
	_motion.advance(delta, float(BossMotion.STYLES[Catalog.KINDS[_kind].figure].full) * DASH_PACE)
	_stand(Vector3(-DASH_LEAN if _dash < 1.0 else 0.0, 0.0, 0.0), 0.0)
	for k in 2:
		_arms[k].rotation = Vector3(1.3, 0.0, 0.0) # l'arme pointée devant lui
	_bend_arms(0.5, 0.5)


## Un nuage de poussière : une image douce, face à la caméra, qui gonfle, monte et s'efface.
func _puff(at: Vector3, big := 1.0, drift := Vector3.ZERO) -> void:
	if not is_inside_tree():
		return
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	paint.billboard_keep_scale = true
	paint.albedo_texture = Decor.picture("fumee")
	paint.albedo_color = Color(DUST, 0.0)
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * DUST_SIZE * big
	quad.material = paint
	var node := MeshInstance3D.new()
	node.mesh = quad
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.top_level = true
	add_child(node)
	var from := at + Vector3.UP * 0.35 * big
	var fly := node.create_tween()
	fly.tween_method(func(k: float) -> void:
		var out := 1.0 - (1.0 - k) * (1.0 - k)
		node.global_position = from + drift * out + Vector3.UP * 0.5 * big * out
		node.scale = Vector3.ONE * lerpf(0.45, 1.25, out)
		paint.albedo_color.a = DUST.a * minf(k / 0.08, 1.0) * (1.0 - k), 0.0, 1.0, DUST_SECONDS)
	fly.tween_callback(node.queue_free)


## La terre jaillit là où l'arme tombe, à « reach » (m, à sa taille) devant lui.
func _slam(reach: float) -> void:
	if reach <= 0.0 or not is_inside_tree():
		return
	var size := float(_shape.size)
	var at := global_transform * Vector3(0, 0, -reach * size)
	at.y = global_position.y
	for k in int(SLAM.puffs):
		var way := Vector3.FORWARD.rotated(Vector3.UP, TAU * k / float(SLAM.puffs))
		_puff(at + way * 0.2 * size, float(SLAM.big), way * float(SLAM.ring) * size)
	for k in int(SLAM.clods):
		var way := Vector3.FORWARD.rotated(Vector3.UP, TAU * (k + randf()) / float(SLAM.clods))
		_clod(at, way * randf_range(SLAM.throw.x, SLAM.throw.y), randf_range(SLAM.high.x, SLAM.high.y))


## Une motte lancée de « at », qui retombe à « way » de là.
func _clod(at: Vector3, way: Vector3, high: float) -> void:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3(0.13, 0.10, 0.12) * randf_range(0.7, 1.6), SLAM.clod)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.top_level = true
	add_child(node)
	var fly := node.create_tween()
	fly.tween_method(func(k: float) -> void:
		node.global_position = at + way * k + Vector3.UP * high * 4.0 * k * (1.0 - k)
		node.rotation = Vector3(k * 7.0, k * 5.0, 0.0), 0.0, 1.0, float(SLAM.seconds))
	fly.tween_property(node, "scale", Vector3.ONE * 0.01, 0.5)
	fly.tween_callback(node.queue_free)


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func _process(delta: float) -> void:
	_lights.update(delta)
	if dying:
		_dead += delta
		_motion.advance(delta, 0.0)
		_fall()
		if _dead > DEATH_SECONDS:
			queue_free()
		return
	if _wake < 1.0:
		_sleep(delta)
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
	_animate(delta)


## Le buste et les bras : le geste d'attaque en cours, par-dessus la marche et le souffle.
func _animate(delta: float) -> void:
	var prop := false
	if _gesture != "":
		_elapsed += delta
		_pose = Gestures.sample(_gesture, _elapsed, _windup, _from)
		prop = Gestures.GESTURES[_gesture].get("throws", false) \
				and _elapsed < _windup - Gestures.swing_time(_gesture, _windup) * 0.5
		if _elapsed >= _windup and not _slammed:
			_slammed = true
			_slam(Gestures.GESTURES[_gesture].get("slam", 0.0))
		if _elapsed >= Gestures.length(_gesture, _windup):
			_gesture = ""
	else:
		_pose = Gestures.mix(_pose, Gestures.REST, minf(delta * EASE, 1.0))
	# Essoufflé : sitôt sa frappe finie, il se plie et halète.
	if _winded.left > 0.0 and (_gesture == "" or _elapsed >= _windup + Gestures.follow_time(_gesture)):
		_gesture = ""
		_pose = Gestures.panting(_pose, _winded.time, minf(delta * EASE, 1.0) * _winded.weight())
	_motion.advance(delta, _speed, float(_pose.dip) * (1.0 if _joints.is_empty() else STANCE))
	var m := _motion
	# Pendant un geste, les bras sont au geste : la marche ne s'y ajoute qu'au repos.
	var loose := 1.0 if _gesture == "" else 0.0
	_arms[0].rotation = _pose.r + m.arms[0] * loose
	_arms[1].rotation = _pose.l + m.arms[1] * loose
	var elbow := _bend_arms(_pose.elbow_r + m.elbows[0] * loose, _pose.elbow_l + m.elbows[1] * loose)
	_stand(Vector3(float(_pose.lean) + m.lean, float(_pose.twist) + m.yaw, m.roll), m.dip)
	_prop.visible = prop
	if _held != null:
		_held.rotation.x = _pose.wrist + elbow * GRIP
		_held.visible = not prop


## Plie les coudes, l'arme suivant la main droite ; rend ce pli (0 pour des bras raides).
func _bend_arms(right: float, left: float) -> float:
	if _joints.is_empty():
		return 0.0
	for k in 2:
		var bent := right if k == 0 else left
		Hinges.bend(_arms[k], bent)
		_hands[k].transform = Transform3D(Basis(Vector3.RIGHT, bent), Hinges.turned(Vector3.ZERO, _joints.elbow, bent))
	if _held != null:
		_held.position = Hinges.turned(HAND, _joints.elbow, right)
	return right


## Pose le corps tourné de « turn » et les jambes : le buste plie à la taille, le bassin
## descend juste assez pour que les jambes, raides, gardent les pieds où boss_motion.gd les veut.
func _stand(turn: Vector3, dip: float) -> void:
	var size := float(_shape.size)
	var leg := float(_shape.hip[1]) * size
	var m := _motion
	_rig.rotation = turn
	# Souffle et sursaut gonflent ou tassent le buste : les jambes, raides, ne plient pas.
	# Avec des genoux, se tasser les plie : le buste garde sa hauteur.
	var squat := 0.0 if _joints.is_empty() else m.bob + dip + float(_pose.dip) * CROUCH
	_rig.scale = Vector3(size, size * (1.0 + (m.rise - (dip if _joints.is_empty() else 0.0)) / (leg * 2.0)), size)
	var hip_high := Vector3(0, leg, 0)
	var slip := _rig.basis.orthonormalized() * hip_high - hip_high # où l'inclinaison emporte le bassin
	_rig.position = Vector3(m.sway - slip.x * WAIST, 0.0, -slip.z * WAIST)
	var drop := -INF
	var long := leg if _joints.is_empty() else Hinges.stand_reach(_joints) * size
	var high := 0.0 if _joints.is_empty() else float(_joints.ankle.y - _joints.sole.y) * size
	for k in 2:
		if m.planted[k]:
			var hip := _rig.transform * _hips[k]
			var flat := Vector2(m.feet[k].x - hip.x, m.feet[k].z - hip.z).length()
			drop = maxf(drop, hip.y - high - sqrt(maxf(long * long - flat * flat, long * long * 0.25)))
	_rig.position.y -= drop if _joints.is_empty() else maxf(drop, squat) # raides, il faut aussi remonter
	_lowered = maxf(-_rig.position.y, 0.0)
	for k in 2:
		var hip := _rig.transform * _hips[k]
		var to := m.feet[k] - hip
		if not _joints.is_empty():
			# La hanche suit la vrille du buste sans que le pied quitte sa place.
			var twist := turn.y * HIP_TWIST
			to.y += m.lift[k]
			_pose_leg(k, hip, twist, Hinges.reach(_joints, to.rotated(Vector3.UP, -twist) / size, m.planted[k]))
			continue
		var pitch := atan2(-to.z, -to.y)
		var out := atan2(to.x, Vector2(to.y, to.z).length())
		if not m.planted[k]: # le pied levé passe en s'écartant, faute de genou
			var clear := acos(clampf(hip.y / maxf(leg * cos(pitch), 0.01), 0.0, 1.0))
			out += clear * (1.0 if k == 0 else -1.0)
		_legs[k].position = hip
		_legs[k].rotation = Vector3(pitch, turn.y * HIP_TWIST, out)
		_legs[k].scale = Vector3.ONE * size


## Une jambe à genou : la hanche, puis le genou et la cheville (Hinges.reach).
func _pose_leg(k: int, hip: Vector3, twist: float, bent: Array) -> void:
	var basis := Basis(Vector3.UP, twist) * (bent[0] as Basis)
	_legs[k].transform = Transform3D(basis.scaled(Vector3.ONE * float(_shape.size)), hip)
	Hinges.bend(_legs[k], bent[1], bent[2])


## Pas encore debout : couché sur le dos, sous terre, ou en train d'apparaître.
func _sleep(delta: float) -> void:
	position = _to
	rotation.y = _turn
	_wake_marks.advance(delta)
	var up := smoothstep(0.0, 1.0, _wake)
	var size := float(_shape.size)
	var how: String = Catalog.KINDS[_kind].sleep.how
	_rig.scale = Vector3.ONE * size
	_rig.rotation = Vector3.ZERO
	_rig.position = Vector3.ZERO
	match how:
		"lying": # sur le dos, la poitrine qui se soulève
			_rig.rotation.x = PI * 0.5 * (1.0 - up)
			_rig.position.y = 0.45 * size * (1.0 - up)
			# Son milieu sur sa place : on le touche là où on le voit.
			_rig.position.z = -0.5 * float(Catalog.KINDS[_kind].tall) * (1.0 - up)
			_rig.scale.z = size * (1.0 + 0.05 * sin(_wake_marks.time * 1.6) * (1.0 - up))
		"buried":
			_rig.position.y = -float(Catalog.KINDS[_kind].tall) * (1.0 - up)
		"vanished":
			_rig.scale = Vector3(size * up, size * (0.3 + 0.7 * up), size * up)
			_rig.rotation.y = TAU * (1.0 - up)
	for k in 2:
		_arms[k].rotation = Vector3(0.0, 0.0, (0.5 if k == 0 else -0.5) * (1.0 - up))
		_legs[k].transform = _rig.transform * Transform3D(Basis.IDENTITY, _hips[k])
		if not _joints.is_empty():
			Hinges.bend(_legs[k], -0.1)
	_bend_arms(0.3, 0.3)


## Sa mort : les genoux lâchent, puis il bascule et s'étale, les jambes suivant le corps.
func _fall() -> void:
	var size := float(_shape.size)
	var leg := float(_shape.hip[1]) * size
	var m := _motion
	# Genoux articulés : il part de sa posture, déjà fléchie, sans quoi ses pieds sauteraient.
	var drop := m.death_drop() if _joints.is_empty() else maxf(m.death_drop(), _lowered)
	var angle := m.death_angle()
	_rig.scale = Vector3(size, size * m.squash, size)
	_rig.rotation = Vector3(m.lean + angle, 0.0, m.roll)
	var lying := sin(absf(angle))
	_rig.position = Vector3(m.sway, lerpf(-drop, m.death_rest(), lying), 0.0)
	var knees := acos(clampf(1.0 - drop / leg, 0.0, 1.0)) * (1.0 - m.fall)
	for k in 2:
		_arms[k].rotation = m.arms[k]
		# Genoux articulés : la cuisse part devant et le tibia se replie dessous.
		var thigh := -knees if _joints.is_empty() else knees
		_legs[k].transform = _rig.transform * Transform3D(Basis(Vector3.RIGHT, thigh), _hips[k])
		if not _joints.is_empty():
			Hinges.bend(_legs[k], -2.0 * knees - 0.1, knees)
	_bend_arms(0.3 + 0.4 * m.kneel, 0.3 + 0.4 * m.kneel)


# --- Silhouettes -------------------------------------------------------------

## Une pièce peinte, à son image à lui sauf si « paint » en nomme une autre.
func _part(parent: Node3D, piece: String, at := Vector3.ZERO, paint := "") -> Node3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece(piece)
	node.material_override = Body.own_paint({}, _shape.model if paint == "" else paint)
	node.position = at
	parent.add_child(node)
	return node


func _build() -> void:
	_rig = Node3D.new()
	_rig.rotation_order = EULER_ORDER_YXZ
	_rig.scale = Vector3.ONE * float(_shape.size)
	add_child(_rig)
	var figure: String = _shape.model
	_joints = Hinges.of(figure)
	var body := _part(_rig, figure + "_corps")
	for side: float in [1.0, -1.0]:
		var arm := _part(_rig, figure + "_bras",
				Vector3(side * float(_shape.arm[0]), _shape.arm[1], 0))
		_arms.append(arm)
		var hand := Node3D.new()
		arm.add_child(hand)
		_hands.append(hand)
		if not _joints.is_empty():
			Hinges.hinge(arm, _joints.elbow)
		# Les jambes ne suivent pas le buste : elles restent sur leurs pieds (_stand).
		var hip := Vector3(side * float(_shape.hip[0]), _shape.hip[1], 0)
		_hips.append(hip)
		var leg := _part(self, figure + "_jambe", hip * float(_shape.size))
		_legs.append(leg)
		if not _joints.is_empty():
			Hinges.hinge(leg, _joints.knee, _joints.ankle)
	if _shape.held != "":
		_held = MeshInstance3D.new()
		if _shape.has("club"):
			_held.mesh = Body.piece(_shape.club)
			_held.material_override = Body.own_paint({}, _shape.club)
		else:
			_held.mesh = LootView.weapon_mesh(_shape.held)
		_held.position = HAND
		_held.rotation.x = Gestures.REST.wrist
		_arms[0].add_child(_held)
	_lights.start(_shape.get("open", false), LIGHT_FADE)
	for lamp: Dictionary in _shape.get("lights", []):
		var bearers: Array = {"hands": _hands, "held": [_held]}.get(lamp.get("on", ""), [body])
		for bearer: Node3D in bearers:
			_lights.add(bearer, lamp)
	_prop = MeshInstance3D.new()
	_prop.visible = false
	_rig.add_child(_prop)
	_motion.start(Catalog.KINDS[_kind].figure, float(_shape.hip[1]) * float(_shape.size),
			float(_shape.hip[0]) * float(_shape.size), float(hash(_kind) % 97))
	_bar = Label3D.new()
	_bar.modulate = Color(1.0, 0.82, 0.3)
	_bar.outline_size = 14
	_bar.font_size = 56
	_bar.pixel_size = BAR_PIXEL
	_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bar.position.y = float(Catalog.KINDS[_kind].tall) + 0.9
	add_child(_bar)
