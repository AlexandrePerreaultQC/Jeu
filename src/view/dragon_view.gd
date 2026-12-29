extends Node3D
## Les Dragons de brume : des vouivres faites des pièces de tools/concepts/ia/dragon, qui marchent
## sur leurs ailes, volent, soufflent et meurent. Ici, l'allure de chacun (LOOKS), où on le voit, et ses
## pièces ; comment il bouge : dragon_motion.gd ; ses attitudes et ses gestes : dragon_gestures.gd ; ses
## mesures et ses plis : dragon_limbs.gd. Mêmes méthodes que les autres vues de créatures (creatures_view.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Body := preload("res://src/view/body_parts.gd")
const BossPath := preload("res://src/view/boss_path.gd")
const Dust := preload("res://src/view/dust.gd")
const Flash := preload("res://src/view/flash.gd")
const Footing := preload("res://src/view/footing.gd")
const Gestures := preload("res://src/view/dragon_gestures.gd")
const Limbs := preload("res://src/view/dragon_limbs.gd")
const Motion := preload("res://src/view/dragon_motion.gd")
const Lips := preload("res://src/audio/dragon_lips.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")
const Spring := preload("res://src/view/spring.gd")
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
const FLYING_STEP := 9.0     ## m : en vol, il va jusque-là d'une nouvelle à l'autre (path.step)
const SNAP := 30.0           ## m : au-delà, il a disparu et reparu
const HEADING := [8.0, 5.0]  ## vivacité de ses demi-tours, au sol et en vol (spring.gd)
const LAUNCH := [0.26, 1.0]  ## s : il s'envole ; ramassé au sol, puis il a rejoint sa place dans le ciel
const TOUCH := 0.25          ## m : plus bas, il est posé
const FAR_UP := 99.0         ## m : hauteur annoncée quand rien ne dit où est le sol
const FALL := {"pull": 14.0, "drag": 3.0, "slide": 5.0} ## mort en vol : chute (m/s²), élan perdu en l'air puis au sol (1/s)
const BULK := 2.2            ## taille de ses chocs sur le sol (dust.gd)
const GUST := {"puffs": 12, "from": 3.0, "away": 6.5, "big": 1.3} ## ses ailes chassent la poussière autour de lui (m)
const FLASH_SECONDS := 0.12
const ROOM := 2.5            ## m : ses pièces pliées sortent de leur boîte au repos
const BAR := 14
const BAR_PIXEL := 0.014
const DEATH_SECONDS := 9.0
## Le jet de brume glacée : des bouffées qui grossissent en s'éloignant de la gueule (mist_puffs.gd).
const MIST := {"amount": 90, "seconds": 0.75, "size": 4.4, "grow": 0.25, "speed": [19.0, 24.0], "spread": 0.2,
		"direction": Vector3(0, -0.05, -1)}
const LIGHT_FADE := 90.0      ## au-delà, ses lumières s'éteignent (m)

var delay := 0.15
var dying := false

var _kind := ""
var _look: Dictionary
var _rig: Node3D             ## son corps
var _neck: Array[Node3D] = [] ## trois tronçons, puis la tête
var _head: Node3D
var _jaw: Node3D
var _tail: Array[Node3D] = []
var _trunk: MeshInstance3D
var _wings: Array[Node3D] = []  ## droite, gauche
var _hands: Array[Node3D] = []
var _thighs: Array[Node3D] = []
var _shins: Array[Node3D] = []
var _meshes: Array[MeshInstance3D] = []
var _bar: Label3D
var _mist: MistPuffs
var _marks := ZoneMarks.new()
var _winded := WindedMark.new()
var _lights := BodyLights.new()
var _path := BossPath.new()
var _motion := Motion.new()
var _turn := 0.0
var _heading := Vector2.ZERO ## cap affiché, vitesse
var _aloft := false
var _launch := INF           ## secondes depuis qu'il s'envole
var _spot := Vector3.ZERO    ## … d'où
var _stood := INF            ## hauteur du dernier sol qu'il a touché
var _pace := Vector3.ZERO    ## vitesse affichée (m/s)
var _landed := false         ## son geste a déjà frappé le sol
var _hurt := 0.0
var _dead := 0.0
var _pose: Dictionary:       ## l'attitude du moment
	get: return _motion.pose
var _gesture: String:        ## le geste en cours, « » sans
	get: return _motion.gesture


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_look = LOOKS[_kind]
	position = info.pos
	_path.start(position)
	_path.snap = SNAP
	_turn = info.get("heading", 0.0)
	_heading = Vector2(_turn, 0.0)
	rotation.y = _turn
	_build()
	_marks.accent = _look.lights[0].color
	add_child(_marks)
	_winded.setup(Limbs.SHAPE.mouth, float(Catalog.KINDS[_kind].tall) + 2.2, 3.0, _head)
	add_child(_winded)
	_aloft = info.get("aloft", false)
	if not _aloft:
		_stood = position.y
	_motion.start(float(info.get("id", 0)), _turn, _aloft)
	if _aloft and float(info.get("health", 1.0)) >= 1.0: # il paraît dans le ciel ; blessé, c'est un simple envol
		say("cry")
	apply(info)
	_show()


func apply(info: Dictionary) -> void:
	if dying:
		return
	var aloft: bool = info.get("aloft", false)
	if aloft and not _aloft:
		_launch = 0.0
		_spot = position
		say("roar")
	_aloft = aloft
	_path.step = FLYING_STEP if aloft or _launch < LAUNCH[1] else BossPath.STEP
	_path.hear(info.get("pos", _path.place()))
	_turn = info.get("heading", _turn)
	if info.has("health"):
		var full := clampi(ceili(float(info.health) * BAR), 0, BAR)
		_bar.text = "%s\n%s%s" % [Catalog.title(_kind), "■".repeat(full), "□".repeat(BAR - full)]


## Sa gueule suit ce qu'il crie (DRAGON_VOICES), aux mêmes moments que game_sounds.gd ; il ne rugit pas par-dessus un mot.
func say(what: String) -> void:
	if not dying and not (what == "roar" and _motion.saying()):
		_motion.say(Lips.LIPS[Sounds.DRAGON_VOICES[_kind][what][0]])


func play_attack(_weapon: String) -> void:
	pass # ses attaques s'annoncent par play_warn


func play_hurt() -> void:
	_hurt = FLASH_SECONDS
	Flash.light(_meshes, true)
	_motion.flinch()
	if not _motion.saying():
		_motion.say(Lips.LIPS[Sounds.ANIMAL_SOUNDS[_kind].cry])


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_death() -> void:
	dying = true
	_path.stop()
	_motion.die()
	_motion.say(Lips.LIPS[Sounds.ANIMAL_SOUNDS[_kind].death])
	_bar.visible = false
	_mist.emitting = false
	_winded.stop()
	_marks.clear()


## Les zones de l'attaque qui se prépare (boss_moves.zones_for), dans « seconds ».
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	var data: Dictionary = Moves.MOVES[move]
	_landed = false
	_path.expect(data.get("effect", ""), seconds, zones[0].pos if not zones.is_empty() else Vector3.INF)
	_motion.strike(Gestures.of(move, data.get("gesture", "")), seconds, zones.map(_aim.bind(seconds)))
	if Sounds.MOVE_SOUNDS.get(move, {}).has("shout"):
		say(Sounds.MOVE_SOUNDS[move].shout)
	_marks.show_zones(move, zones, seconds)
	_winded.stop()


## Quand et où porte cette zone : [secondes après l'annonce, cap, demi-ouverture].
func _aim(zone: Dictionary, seconds: float) -> Array:
	var way: Vector2 = zone.dir
	var to := Vector2(zone.pos.x - _path.place().x, zone.pos.z - _path.place().z)
	if zone.shape not in ["cone", "line"] and to.length() > float(Catalog.KINDS[_kind].girth):
		way = to
	return [seconds + float(zone.get("delay", 0.0)), atan2(-way.x, -way.y), deg_to_rad(float(zone.get("angle", 0.0)))]


## Il reprend son souffle, « seconds » durant ; spent : à bout.
func play_rest(seconds: float, spent: bool) -> void:
	if not dying:
		_winded.start(seconds, spent)


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func charging() -> bool:
	return false


# --- Où on le voit ----------------------------------------------------------------

func _process(delta: float) -> void:
	if delta <= 0.0:
		return
	_lights.update(delta)
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			Flash.light(_meshes, false)
	var was := position
	if dying:
		_dead += delta
		if _dead > DEATH_SECONDS:
			queue_free()
			return
		_fall(delta)
	else:
		_follow(delta)
	_pace = (position - was) / delta
	var size := float(Limbs.SHAPE.size)
	_motion.panting = _winded.weight() if _winded.left > 0.0 and not _aloft else 0.0
	_motion.advance(delta, position / size, rotation.y, (position.y - _floor()) / size, _pace.y)
	_strike_ground()
	_show()


## Il suit les nouvelles de sa place ; en s'envolant, il se ramasse d'abord sur ses pattes.
func _follow(delta: float) -> void:
	_path.advance(delta, delay)
	var at := _path.at + Vector3.UP * _path.high
	if _launch < LAUNCH[1]:
		_launch += delta
		at = _spot.lerp(at, smoothstep(LAUNCH[0], LAUNCH[1], _launch))
	position = at
	var to := _heading.x + angle_difference(_heading.x, _turn)
	_heading = Spring.pull(_heading, to, HEADING[1 if _motion.flying else 0], 0.0, delta)
	rotation.y = _heading.x
	var up := position.y - _floor()
	var flying := _launch >= LAUNCH[0] and (_aloft or (_motion.flying and up > TOUCH))
	if _motion.flying and not flying:
		_crash(0.8)
	elif flying and not _motion.flying:
		_crash(0.7)
	_motion.flying = flying
	_motion.crouching = _aloft and not flying
	_motion.hopping = _path.flying()
	if not _aloft and not flying:
		_stood = _path.at.y


## La hauteur du sol sous lui.
func _floor() -> float:
	if not _motion.flying and not _motion.falling:
		return position.y
	if Footing.ground.is_valid():
		return Footing.ground.call(position.x, position.z)
	if not _aloft: # rien ne dit où est le sol : c'est là où la partie le pose
		return _path.at.y
	return _stood if _stood != INF else position.y - FAR_UP


## Mort : tué en vol, il tombe et glisse sur le ventre ; tué en plein bond, il le finit et s'écrase.
func _fall(delta: float) -> void:
	if _path.flying():
		_path.advance(delta, delay)
		position = _path.at + Vector3.UP * _path.high
		if _path.landed:
			_motion.hit_ground()
		return
	if _motion.falling:
		_pace.y -= float(FALL.pull) * delta
		var ground := _floor()
		position.y += _pace.y * delta
		if position.y <= ground:
			position.y = ground
			_motion.hit_ground()
	else:
		_pace.y = 0.0
	var kept := exp(-delta * float(FALL.drag if _motion.falling else FALL.slide))
	_pace *= Vector3(kept, 1, kept)
	position += Vector3(_pace.x, 0, _pace.z) * delta


# --- Chocs sur le sol ----------------------------------------------------------------

## Ce que son geste fait au sol, une fois, à l'impact ; et son corps mort qui s'abat.
func _strike_ground() -> void:
	if _motion.landed_hard:
		_crash(1.0)
	if _landed or not _motion.struck():
		return
	_landed = true
	var how: Dictionary = Gestures.GESTURES[_motion.gesture]
	if how.get("lands", false):
		for k in 2:
			Dust.burst(self, _on_ground(_motion.steps.feet[k]), BULK, 0.8)
	if how.get("blows", false):
		for k in int(GUST.puffs):
			var way := Vector3.FORWARD.rotated(Vector3.UP, TAU * k / float(GUST.puffs))
			Dust.puff(self, _on_ground(Vector3.ZERO) + way * float(GUST.from), float(GUST.big), way * float(GUST.away))


## Tout son corps tombe ou s'arrache du sol.
func _crash(hard: float) -> void:
	Dust.burst(self, _on_ground(Vector3.ZERO), BULK, hard)


## Un point de son repère (m, à la taille 1), au sol dans le monde.
func _on_ground(at: Vector3) -> Vector3:
	var out := position + (at * float(Limbs.SHAPE.size)).rotated(Vector3.UP, rotation.y + float(_motion.pose.twist))
	return get_parent_node_3d().to_global(Vector3(out.x, _floor(), out.z)) if get_parent_node_3d() != null else out


# --- Pièces --------------------------------------------------------------------------------

## Place chaque pièce où le mouvement le dit.
func _show() -> void:
	var hips := Vector3(0, 0, (Limbs.SHAPE.hip as Vector3).z)
	var twist := Basis(Vector3.UP, float(_motion.pose.twist))
	var body := Transform3D(twist, hips - twist * hips) * _motion.trunk
	_rig.transform = Transform3D(body.basis, body.origin * float(Limbs.SHAPE.size)).scaled_local(Vector3.ONE * float(Limbs.SHAPE.size))
	_trunk.set_instance_shader_parameter(&"loose", Vector4(_motion.swell, 0, 0, 0))
	_bend_chain(_neck, _motion.neck, 1.0)
	_bend_chain(_tail, _motion.tail, 0.0)
	_jaw.rotation.x = -_motion.jaw
	for k in 2:
		var side := Vector3(1.0 if k == 0 else -1.0, 1, 1)
		var web := _motion.webs[k]
		_wings[k].basis = _motion.wings[k]
		_wings[k].set_instance_shader_parameter(&"turn", _packed(Quaternion(Vector3.BACK, _motion.elbows[k])))
		_wings[k].set_instance_shader_parameter(&"loose", Vector4(web.x, web.y, web.z, 0))
		var hand := Basis(Vector3.BACK, _motion.elbows[k]) * _motion.hands[k]
		_hands[k].transform = Transform3D(hand if k == 0 else Limbs.mirrored(hand), Limbs.wrist_at(_motion.elbows[k]) * side)
		_hands[k].set_instance_shader_parameter(&"loose", Vector4(web.x, web.y, web.z, 0))
		_thighs[k].basis = _motion.thighs[k]
		_shins[k].rotation.x = _motion.knees[k]
		_shins[k].set_instance_shader_parameter(&"turn", _packed(_motion.ankles[k]))
	_mist.emitting = _motion.spitting()


## Tourne chaque tronçon et arrondit le pli jusqu'au suivant. last : part du dernier pli prise par le dernier tronçon.
func _bend_chain(nodes: Array[Node3D], turns: Array[Vector3], last: float) -> void:
	for i in nodes.size():
		nodes[i].basis = Basis.from_euler(turns[i]).scaled(Vector3.ONE * nodes[i].scale.x)
		if nodes[i] == _head:
			continue
		var next := turns[i + 1] if i + 1 < turns.size() else Vector3.ZERO
		var whole := i + 1 >= nodes.size() or nodes[i + 1] == _head
		nodes[i].set_instance_shader_parameter(&"turn", _packed(Quaternion.from_euler(turns[i])))
		nodes[i].set_instance_shader_parameter(&"turn_next", _packed(Quaternion.from_euler(next)))
		nodes[i].set_instance_shader_parameter(&"loose", Vector4(1.0 if i == 0 else 0.5, last if whole else 0.5, 0, 0))


static func _packed(q: Quaternion) -> Vector4:
	return Vector4(q.x, q.y, q.z, q.w)


# --- Montage --------------------------------------------------------------------

func _part(parent: Node3D, piece: String, at := Vector3.ZERO, side := 1.0) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece("%s_%s" % [_look.model, piece])
	node.material_override = Body.own_paint({}, _look.model)
	Limbs.dress(node, piece.trim_suffix("_d").trim_suffix("_g"), side)
	node.custom_aabb = node.mesh.get_aabb().grow(ROOM)
	node.position = at
	parent.add_child(node)
	_meshes.append(node)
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
	add_child(_rig)
	_lights.start(true, LIGHT_FADE)
	var shape := Limbs.SHAPE
	_trunk = _part(_rig, "corps")
	_neck = _chain("cou", shape.neck, -1.0)
	_head = _part(_neck[-1], "tete", Vector3(0, 0, -float(shape.neck[2])))
	_neck.append(_head)
	_jaw = _part(_head, "machoire", shape.jaw)
	_tail = _chain("queue", shape.tail, 1.0)
	_part(_tail[-1], "queue_bout", Vector3(0, 0, float(shape.tail[2])))
	for side: float in [1.0, -1.0]:
		var name := "d" if side > 0.0 else "g"
		var across := Vector3(side, 1, 1)
		var wing := _part(_rig, "aile_" + name, (shape.shoulder as Vector3) * across, side)
		_wings.append(wing)
		_hands.append(_part(wing, "main_" + name, (shape.wrist as Vector3) * across, side))
		var thigh := _part(_rig, "cuisse", (shape.hip as Vector3) * across)
		_thighs.append(thigh)
		_shins.append(_part(thigh, "jarret", shape.knee))
	var mouth := Node3D.new()
	mouth.position = shape.mouth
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
