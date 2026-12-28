extends Node3D
## Les Dragons de brume : des vouivres faites des pièces de tools/concepts/ia/dragon, qui marchent
## sur leurs ailes, volent, soufflent et meurent. Mêmes méthodes que les autres vues de créatures
## (creatures_view.gd). Tout se règle ici : LOOKS (l'allure de chacun), SHAPE (articulations, les
## mêmes pour tous), POSES (attitudes), GESTURES (gestes des attaques de creatures/boss_catalog.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Body := preload("res://src/view/body_parts.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")
const WindedMark := preload("res://src/view/winded_mark.gd")
const BodyLights := preload("res://src/view/body_lights.gd")

## L'allure de chaque dragon (KINDS de creature_catalog.gd). model : nom de son image et début du nom
## de ses pièces ; mist : couleur de son souffle ; lights : ses lumières (« on » : la pièce qui les
## porte, dans son repère, taille 1 ; range en mètres du jeu).
const LOOKS := {
	"mist_dragon": {"model": "dragon_roi", "mist": Color(0.36, 0.72, 1.0, 0.6), "lights": [ # la gorge et les cristaux du Vieux Roi
			{"on": "tete", "at": Vector3(0, -0.28, -0.55), "color": Color(0.22, 0.72, 1.0), "energy": 2.4, "range": 3.0},
			{"on": "corps", "at": Vector3(0, 3.85, -0.9), "color": Color(0.22, 0.72, 1.0), "energy": 2.2, "range": 3.6},
			{"on": "corps", "at": Vector3(0, 3.70, 0.8), "color": Color(0.22, 0.72, 1.0), "energy": 1.8, "range": 3.2},
			{"on": "queue_bout", "at": Vector3(0, 0.45, 0.6), "color": Color(0.22, 0.72, 1.0), "energy": 1.4, "range": 2.4}]},
	"aurora_dragon": {"model": "dragon_aurores", "mist": Color(0.25, 1.0, 0.62, 0.55), "lights": [ # l'aurore prise dans ses ailes
			{"on": "tete", "at": Vector3(0, 1.0, -0.2), "color": Color(0.22, 0.94, 0.63), "energy": 1.9, "range": 3.4},
			{"on": "corps", "at": Vector3(0, 4.0, -0.9), "color": Color(0.16, 0.85, 0.78), "energy": 2.2, "range": 3.8},
			{"on": "corps", "at": Vector3(0, 3.7, 1.1), "color": Color(0.42, 0.30, 1.0), "energy": 2.0, "range": 3.4},
			{"on": "queue_bout", "at": Vector3(0, 0.5, 1.4), "color": Color(0.54, 0.30, 1.0), "energy": 1.8, "range": 3.2}]},
	"hill_dragon": {"model": "dragon_colline", "mist": Color(0.86, 0.72, 0.42, 0.55), "lights": [ # l'ambre de ses pierres gravées
			{"on": "tete", "at": Vector3(0, -0.28, -0.55), "color": Color(1.0, 0.62, 0.22), "energy": 1.7, "range": 2.8},
			{"on": "corps", "at": Vector3(0.1, 4.0, -1.2), "color": Color(1.0, 0.62, 0.22), "energy": 1.7, "range": 3.0},
			{"on": "corps", "at": Vector3(-0.4, 4.0, 0.4), "color": Color(1.0, 0.62, 0.22), "energy": 1.6, "range": 3.0},
			{"on": "corps", "at": Vector3(0.3, 3.7, 1.3), "color": Color(1.0, 0.62, 0.22), "energy": 1.2, "range": 2.6}]},
}
## neck, tail : [attache, tronçons, longueur d'un tronçon, rapetissement d'un tronçon au suivant].
const SHAPE := {"size": 1.25,
		"neck": [Vector3(0, 2.72, -2.15), 3, 1.0, 0.93], "jaw": Vector3(0, -0.14, -0.18),
		"tail": [Vector3(0, 2.02, 2.55), 6, 1.1, 0.84],
		"shoulder": Vector3(0.78, 2.72, -1.05), "wrist": Vector3(3.3, 0.10, -0.5),
		"hip": Vector3(0.55, 2.10, 1.15), "knee": Vector3(0, -1.0, -0.45), "mouth": Vector3(0, -0.1, -1.3)}
## Une attitude. neck : inclinaison de chaque tronçon du cou (> 0 : vers le haut) ; head ;
## jaw : gueule ouverte ; lift : ailes levées (< 0 : baissées, -0,9 : poignets au sol) ; sweep :
## ailes vers l'avant ; fold : mains repliées vers l'arrière ; tuck : mains relevées ; pitch : corps cabré ; twist : corps
## tourné ; roll : couché sur le flanc ; rise : hauteur du corps (m) ; tail : queue relevée ;
## sway : balancement de la queue ; thigh, shin : pattes ; flap : battement d'ailes (0 ou 1).
const POSES := {
	"stand": {"neck": [0.55, 0.25, -0.3], "head": -0.4, "jaw": 0.04, "lift": -0.9, "sweep": 0.25, "fold": 1.55, "tuck": 1.35,
			"pitch": 0.0, "twist": 0.0, "roll": 0.0, "rise": 0.0, "tail": 0.07, "sway": 0.22, "thigh": 0.0, "shin": 0.0, "flap": 0.0},
	"fly": {"neck": [0.12, 0.05, -0.12], "head": -0.08, "lift": 0.12, "sweep": 0.0, "fold": 0.0, "tuck": 0.0, "pitch": 0.05,
			"tail": 0.0, "sway": 0.12, "thigh": 0.95, "shin": -0.7, "flap": 1.0},
	"inhale": {"neck": [0.8, 0.5, 0.1], "head": -0.25, "jaw": 0.55, "pitch": 0.14, "lift": -0.75, "fold": 1.3},
	"exhale": {"neck": [0.1, -0.12, -0.2], "head": -0.05, "jaw": 0.95, "pitch": -0.08},
	"coil": {"neck": [0.85, 0.45, -0.5], "head": -0.6, "jaw": 0.7, "pitch": 0.06},
	"snap": {"neck": [-0.12, -0.2, -0.1], "head": 0.12, "jaw": 0.0, "pitch": -0.16},
	"wind": {"twist": 0.9, "tail": 0.0, "sway": 0.0, "neck": [0.4, 0.2, -0.2]},
	"lash": {"twist": -5.4, "tail": -0.02, "sway": 0.0, "pitch": -0.05},
	"rear": {"pitch": 0.5, "lift": 0.55, "fold": 0.2, "tuck": 0.0, "sweep": 0.0, "neck": [0.5, 0.3, -0.5], "head": -0.4, "jaw": 0.8, "rise": 0.5},
	"crash": {"pitch": -0.12, "lift": -0.95, "fold": 1.2, "rise": -0.3, "neck": [0.2, 0.0, -0.2], "jaw": 0.3},
	# S'ébrouer : ramassé sur ses pattes, puis le dos qui tremble et jette ce qu'il porte.
	"hunch": {"neck": [0.1, -0.1, -0.35], "head": -0.2, "jaw": 0.25, "pitch": -0.04, "rise": -0.25, "lift": -0.7, "fold": 1.2, "tail": 0.16},
	"shrug": {"neck": [0.35, 0.1, -0.4], "head": -0.45, "jaw": 0.6, "pitch": 0.08, "rise": 0.1, "lift": -0.55, "fold": 1.0, "tail": 0.0},
	# Rugir : la tête ramenée contre la poitrine, puis tout le cou dressé, les ailes ouvertes.
	"draw": {"neck": [0.5, 0.6, -0.9], "head": -0.9, "jaw": 0.1, "pitch": 0.12, "rise": -0.1, "lift": -0.6, "fold": 0.9},
	"bellow": {"neck": [0.75, 0.35, 0.1], "head": 0.25, "jaw": 1.05, "pitch": 0.2, "rise": 0.15, "lift": 0.15, "fold": 0.35, "tuck": 0.2, "sweep": 0.1},
	"pant": {"neck": [-0.15, -0.2, 0.05], "head": 0.25, "jaw": 0.5, "pitch": -0.06, "lift": -0.55, "fold": 0.7, "rise": -0.35},
	"dead": {"neck": [-0.4, -0.25, 0.0], "head": 0.1, "jaw": 0.35, "lift": -0.55, "fold": 0.7, "tuck": 0.3, "roll": 0.95, "rise": -1.15,
			"tail": 0.12, "sway": 0.0, "thigh": 0.6, "shin": -0.3, "flap": 0.0, "pitch": 0.0},
}
## Geste d'une attaque : « wind » pendant l'élan, « strike » à l'impact, tenu « hold » secondes.
## mist : la gueule crache sa brume pendant ce temps. shudder : son corps tremble d'un flanc sur
## l'autre, d'autant (rad), de la fin de l'élan à la fin du geste.
const GESTURES := {
	"breath": {"wind": "inhale", "strike": "exhale", "hold": 1.3, "mist": true},
	"bite": {"wind": "coil", "strike": "snap", "hold": 0.35},
	"tail": {"wind": "wind", "strike": "lash", "hold": 0.45},
	"rear": {"wind": "rear", "strike": "crash", "hold": 0.6},
	"shake": {"wind": "hunch", "strike": "shrug", "hold": 0.8, "shudder": 0.16},
	"roar": {"wind": "draw", "strike": "bellow", "hold": 1.3, "shudder": 0.03},
}
const SHUDDER_FROM := 0.55    ## il tremble à partir de cette part de l'élan
const SHUDDER_RATE := 26.0    ## … à tant de radians par seconde
const PANT_HEAVE := 0.07      ## essoufflé, son dos monte et descend d'autant (m, rad)
const PANT_RATE := 1.1        ## halètements par seconde
const SWING := 0.2           ## la frappe part ce temps avant l'impact (s)
const EASE := {"rest": 3.5, "wind": 5.0, "strike": 16.0} ## vivacité des changements d'attitude
const FLAP := 3.4            ## battements d'ailes (rad/s)
const FLAP_REACH := 0.6      ## ampleur du battement (rad)
const BANK := 0.5            ## il penche dans ses virages en vol
const BAR := 14
const BAR_PIXEL := 0.014
const TURN := 6.0
const SNAP := 30.0           ## au-delà, il a disparu et reparu
const DEATH_SECONDS := 9.0
## Le jet de brume glacée : des bouffées qui grossissent en s'éloignant de la gueule (mist_puffs.gd).
const MIST := {"amount": 90, "seconds": 0.75, "size": 4.4, "grow": 0.25, "speed": [19.0, 24.0], "spread": 0.2,
		"direction": Vector3(0, -0.05, -1)}
const LIGHT_FADE := 90.0      ## au-delà, ses lumières s'éteignent (m)

var delay := 0.15
var dying := false

var _kind := ""
var _look: Dictionary
var _rig: Node3D
var _neck: Array[Node3D] = []
var _head: Node3D
var _jaw: Node3D
var _tail: Array[Node3D] = []
var _wings: Array[Node3D] = []  ## droite, gauche
var _hands: Array[Node3D] = []
var _thighs: Array[Node3D] = []
var _shins: Array[Node3D] = []
var _bar: Label3D
var _mist: MistPuffs
var _marks := ZoneMarks.new()
var _winded := WindedMark.new()
var _to := Vector3.ZERO
var _turn := 0.0
var _speed := 0.0
var _aloft := false
var _pose := {}              ## attitude affichée, qui rejoint celle voulue
var _gesture := ""
var _elapsed := 0.0
var _windup := 1.0
var _phase := 0.0
var _walk := 0.0
var _bank := 0.0
var _hurt := 0.0
var _dead := 0.0
var _shudder := 0.0           ## de combien il penche en tremblant (rad)
var _lights := BodyLights.new()


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_look = LOOKS[_kind]
	position = info.pos
	_to = position
	_turn = info.get("heading", 0.0)
	rotation.y = _turn
	_build()
	_marks.accent = _look.lights[0].color
	add_child(_marks)
	var tall := float(Catalog.KINDS[_kind].tall)
	_winded.setup(Vector3(0, 2.0, -4.2), tall + 2.2, 3.0)
	add_child(_winded)
	_aloft = info.get("aloft", false)
	_pose = _wanted("fly" if _aloft else "stand")
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.get("speed", 0.0)
	_aloft = info.get("aloft", false)
	var pos: Vector3 = info.get("pos", _to)
	if pos.distance_to(_to) > SNAP:
		position = pos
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
	_gesture = ""
	_bar.visible = false
	_mist.emitting = false
	_winded.stop()
	_marks.clear()


## Les zones de l'attaque qui se prépare (boss_moves.zones_for), dans « seconds ».
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	_gesture = Moves.MOVES[move].get("gesture", "")
	_elapsed = 0.0
	_windup = maxf(seconds, 0.01)
	_marks.show_zones(move, zones, seconds)
	_winded.stop()


## Il reprend son souffle, « seconds » durant ; spent : à bout.
func play_rest(seconds: float, spent: bool) -> void:
	if not dying:
		_winded.start(seconds, spent)


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func charging() -> bool:
	return false


# --- Attitudes ----------------------------------------------------------------

## L'attitude nommée, complétée par celle de base (debout ou en vol).
func _wanted(key: String) -> Dictionary:
	var base: Dictionary = POSES.stand.duplicate(true)
	if _aloft and not dying:
		base.merge(POSES.fly, true)
	base.merge(POSES[key], true)
	return base.duplicate(true) # les tables d'ici ne se modifient pas


func _process(delta: float) -> void:
	var key := "fly" if _aloft else "stand"
	var ease: float = EASE.rest
	var mist := false
	_shudder = 0.0
	if dying:
		_dead += delta
		key = "dead"
		position.y = move_toward(position.y, _ground(), delta * 14.0) # il tombe s'il volait
		if _dead > DEATH_SECONDS:
			queue_free()
			return
	else:
		position = position.lerp(_to, minf(delta / maxf(delay, 0.03), 1.0))
		var before := rotation.y
		rotation.y = lerp_angle(rotation.y, _turn, minf(delta * TURN, 1.0))
		_bank = lerpf(_bank, clampf(angle_difference(before, rotation.y) / maxf(delta, 0.001) * BANK, -0.6, 0.6) if _aloft else 0.0,
				minf(delta * 3.0, 1.0))
		if _gesture != "" and GESTURES.has(_gesture):
			_elapsed += delta
			var gesture: Dictionary = GESTURES[_gesture]
			var striking := _elapsed >= _windup - SWING
			key = gesture.strike if striking else gesture.wind
			ease = EASE.strike if striking else EASE.wind
			mist = striking and gesture.get("mist", false)
			if _elapsed > _windup * SHUDDER_FROM:
				_shudder = float(gesture.get("shudder", 0.0)) * sin(_elapsed * SHUDDER_RATE)
			if _elapsed >= _windup + float(gesture.hold):
				_gesture = ""
				_pose.twist = fposmod(float(_pose.twist) + PI, TAU) - PI # le tour complet de la queue est fini
		elif _winded.left > 0.0 and not _aloft:
			key = "pant"
	_mist.emitting = mist
	var want := _wanted(key)
	if key == "pant":
		var heave := sin(_winded.time * TAU * PANT_RATE) * PANT_HEAVE
		want.pitch += heave
		want.rise += heave
	var k := 1.0 - exp(-ease * delta)
	for name: String in want:
		if want[name] is Array:
			for i in want[name].size():
				_pose[name][i] = lerpf(_pose[name][i], want[name][i], k)
		else:
			_pose[name] = lerpf(_pose[name], want[name], k)
	_show(delta)


## La hauteur où poser son corps mort : celle où le serveur l'a vu pour la dernière fois au sol.
func _ground() -> float:
	return _to.y if not _aloft else position.y - 60.0 * get_process_delta_time()


func _show(delta: float) -> void:
	_lights.update(delta)
	var p := _pose
	var flap: float = p.flap
	_phase += delta * (FLAP if flap > 0.5 else 1.1)
	var beat := sin(_phase)
	var moving := clampf(_speed / 3.0, 0.0, 1.0) * (1.0 - flap)
	_walk += delta * _speed * 1.1
	_hurt = maxf(_hurt - delta, 0.0)
	_rig.rotation = Vector3(p.pitch, p.twist, float(p.roll) - _bank * flap + _shudder)
	_rig.position = Vector3(sin(_hurt * 90.0) * 0.12 if _hurt > 0.0 else 0.0,
			float(p.rise) + (0.35 * -beat * flap) + 0.03 * sin(_phase) * (1.0 - flap), 0.0)
	for i in _neck.size():
		_neck[i].rotation = Vector3(float(p.neck[i]) + 0.03 * sin(_phase * 0.9 + i), 0.05 * sin(_phase * 0.5 + i * 0.7) * (1.0 - flap), 0)
	_head.rotation.x = p.head
	_jaw.rotation.x = -float(p.jaw)
	for i in _tail.size():
		_tail[i].rotation = Vector3(-float(p.tail) * (1.0 if i > 0 else -1.5),
				float(p.sway) * sin(_phase * 0.8 - i * 0.7) * (0.4 + 0.12 * i), 0)
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		var step := sin(_walk + (0.0 if k == 0 else PI)) * moving
		_wings[k].rotation = Vector3(0, side * (float(p.sweep) + 0.25 * step), side * (float(p.lift) + FLAP_REACH * beat * flap))
		_hands[k].rotation = Vector3(0, -side * float(p.fold), side * (float(p.tuck) + 0.4 * sin(_phase - 1.1) * flap))
		_thighs[k].rotation.x = float(p.thigh) - 0.45 * step
		_shins[k].rotation.x = float(p.shin) + 0.3 * maxf(step, 0.0)


# --- Montage --------------------------------------------------------------------

func _part(parent: Node3D, piece: String, at := Vector3.ZERO) -> Node3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece("%s_%s" % [_look.model, piece])
	node.material_override = Body.own_paint({}, _look.model)
	node.position = at
	parent.add_child(node)
	for lamp: Dictionary in _look.lights:
		if lamp.on == piece:
			_lights.add(node, lamp)
	return node


## Une suite de tronçons, chacun au bout du précédent et un peu plus petit.
func _chain(piece: String, spec: Array, dir: float) -> Array[Node3D]:
	var out: Array[Node3D] = []
	var parent := _rig
	var at: Vector3 = spec[0]
	for i: int in spec[1]:
		var node := _part(parent, piece, at)
		node.scale = Vector3.ONE * (float(spec[3]) if i > 0 else 1.0)
		at = Vector3(0, 0, dir * float(spec[2]))
		parent = node
		out.append(node)
	return out


func _build() -> void:
	_rig = Node3D.new()
	_rig.scale = Vector3.ONE * float(SHAPE.size)
	add_child(_rig)
	_lights.start(true, LIGHT_FADE)
	_part(_rig, "corps")
	_neck = _chain("cou", SHAPE.neck, -1.0)
	_head = _part(_neck[-1], "tete", Vector3(0, 0, -float(SHAPE.neck[2])))
	_jaw = _part(_head, "machoire", SHAPE.jaw)
	_tail = _chain("queue", SHAPE.tail, 1.0)
	_part(_tail[-1], "queue_bout", Vector3(0, 0, float(SHAPE.tail[2])))
	for side: float in [1.0, -1.0]:
		var name := "d" if side > 0.0 else "g"
		var across := Vector3(side, 1, 1)
		var wing := _part(_rig, "aile_" + name, (SHAPE.shoulder as Vector3) * across)
		_wings.append(wing)
		_hands.append(_part(wing, "main_" + name, (SHAPE.wrist as Vector3) * across))
		var thigh := _part(_rig, "cuisse", (SHAPE.hip as Vector3) * across)
		_thighs.append(thigh)
		_shins.append(_part(thigh, "jarret", SHAPE.knee))
	var mouth := Node3D.new()
	mouth.position = SHAPE.mouth
	_head.add_child(mouth)
	_mist = MistPuffs.new()
	mouth.add_child(_mist)
	_mist.setup(MIST.merged({"color": _look.mist}))
	_bar = Label3D.new()
	_bar.modulate = Color(0.75, 0.92, 1.0)
	_bar.outline_size = 14
	_bar.font_size = 56
	_bar.pixel_size = BAR_PIXEL
	_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bar.no_depth_test = true
	_bar.position.y = float(Catalog.KINDS[_kind].tall) + 2.6
	add_child(_bar)
