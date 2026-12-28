extends "res://src/view/fighter_view.gd"
## Un habitant : les gestes d'un combattant, sous l'apparence que lui donne folk.gd (un modèle
## complet, avec ses armes et ses lumières : folk_looks.gd). Une sorte qui n'en a pas encore a le
## corps des joueurs, avec un chapeau et une tenue de métier.

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const Gaits := preload("res://src/view/gaits.gd")
const Bearing := preload("res://src/view/bearing.gd")
const Glow := preload("res://src/view/breed_looks.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const WorkCatalog := preload("res://src/view/work_catalog.gd")
const WindedMark := preload("res://src/view/winded_mark.gd")
const Slumber := preload("res://src/view/slumber.gd")
const SetDown := preload("res://src/view/set_down.gd")
const Enthroned := preload("res://src/view/enthroned.gd")


## Essoufflé (le seigneur) : buste penché (rad), qui monte et descend au rythme « rate ».
const PANT := {"lean": 0.42, "heave": 0.1, "rate": 1.3}

## Tenue de métier de chaque sorte d'habitant sans modèle (body_parts.gd) ; sans entrée : la tunique seule.
const TRADES := {"militia": "tenue_milice", "soldier": "tenue_soldat"}
## Coiffures du catalogue : la tête (body_parts.gd) et ce qu'elle porte.
const HATS := {"kettle": ["tete", "chapel"]}

## Regard vers qui l'on parle. Le serveur garde le cap (c'est lui qui juge les témoins) :
## le corps affiché ne s'en écarte donc que de BODY_TURN, la tête fait le reste.
const BODY_TURN := deg_to_rad(60.0)
const HEAD_TURN := deg_to_rad(40.0)
const TURN_SPEED := 4.0     ## radians par seconde
const GAZE_SECONDS := 0.3   ## sans rappel, il reprend son cap
const HEAD_HEIGHT := 1.85
const STILL := 0.3   ## m/s : plus lent, il est arrivé
const NEARLY := 0.1  ## rad : tourné à si peu près du côté où il s'étend, il se couche

const BAR := 10 ## crans de la barre de vie du seigneur

var _wake := 1.0 ## un boss qui se lève : 0 assis, 1 debout
var _throne: Enthroned ## tant qu'il est assis, ou en descend
var _winded: WindedMark ## créé à son premier répit (les boss seuls)
var _kind := ""
var _model := ""           ## son modèle complet, ou rien
var _own := {}             ## ce qu'il porte à lui (folk_looks.gd)
var _bearing: Bearing      ## où sont ses mains quand il ne se bat pas (bearing.gd), ou rien
var _lamps: Array[Array] = [] ## [lumière portée, ses réglages]
var _kept: MeshInstance3D  ## ce que tient sa main gauche, ou rien
var _phase := 0.0          ## décale la danse de ses flammes
var _hat := ""             ## coiffure d'une sorte sans modèle (HATS)
var _quiver := false       ## un carquois au dos : un tireur sans modèle à lui
var _bar: Label3D          ## nom et vie d'un « boss »
var _marks := ZoneMarks.new() ## zones des attaques annoncées (boss)
var _gaze := Vector3.ZERO
var _turned := 0.0   ## part du regard ajoutée au cap à la dernière image
var _gaze_left := 0.0
var _turn := 0.0            ## écart actuel du corps au cap
var _head_turn := 0.0
var _lift := 0.0            ## debout sur une estrade
var _sleeping := false      ## il dort, ou va se coucher
var _slumber: Slumber       ## où il en est (slumber.gd)
var _bedded := false        ## il a choisi sa place pour dormir
var _laid: Array[SetDown] = [] ## ce qu'il tenait, posé ou tombé au sol
var _work := ""             ## poste où il travaille (world/work_spots.gd), ou rien
var _work_yaw := 0.0
var _work_clock := 0.0
var _work_left := 0.0       ## sans rappel, il lâche l'outil
var _work_mark := Vector3.ZERO ## le point qu'il y frappe, dans le monde
var _at_work := 0.0         ## 0 : les mains libres, 1 : tout à son ouvrage
var _tools: Array[MeshInstance3D] = [] ## ce qu'il y tient, à droite puis à gauche
var _place := ""            ## où il se trouve, pour son geste (bearing.gd, « when »), ou rien
var _place_left := 0.0


func setup(info: Dictionary) -> void:
	_kind = info.kind
	var id: int = info.get("id", 0)
	_phase = float(id)
	_model = Folk.entry(_kind, info.get("breed", 0)).get("model", "")
	_own = FolkLooks.of(_model)
	var stats: Dictionary = Catalog.KINDS[_kind]
	var dressed := info.duplicate()
	if _model == "":
		dressed["tunic"] = stats.look.tunic
		_hat = stats.look.hat
		_quiver = Catalog.RANGED.has(info.get("weapon", ""))
	super.setup(dressed)
	add_child(_marks)
	anim.slow_windup = stats.get("swing", {}).get("windup", 0.0)
	scale = Vector3.ONE * float(stats.get("scale", 1.0))
	if _wake < 1.0:
		_throne = Enthroned.new(_wake)
	if _sleeping: # il dormait déjà quand on le découvre : debout, il choisit sa place, et il y est
		_animate(0.0)
		_slumber.at = Slumber.SECONDS
		_turn = _slumber.turn
		_animate(0.0)


func apply(info: Dictionary) -> void:
	super.apply(info)
	_lift = info.get("lift", 0.0)
	_sleeping = info.get("sleep", false)
	_wake = info.get("wake", 1.0)
	if info.has("health") and not dying:
		_show_health(info.health)
		_bar.visible = _wake >= 1.0


## Sommet de la tête, là où il est affiché.
func head() -> Vector3:
	return position + Vector3.UP * (HEAD_HEIGHT * scale.y + _saddle + _lift)


func look_toward(point: Vector3) -> void:
	_gaze = point
	_gaze_left = GAZE_SECONDS


## work_view.gd : il est à son poste, tourné vers son ouvrage.
func work(place: String, yaw: float, clock: float, mark: Vector3) -> void:
	if place != _work:
		for tool in _tools:
			tool.queue_free()
		_tools.clear()
	_work = place
	_work_yaw = yaw
	_work_clock = clock
	_work_mark = mark
	_work_left = GAZE_SECONDS


func working() -> bool:
	return _work_left > 0.0 and not dying and not _sleeping


## work_view.gd : il est dans un champ (« field »), ce qui change ce que font ses mains.
func be_in(place: String) -> void:
	_place = place
	_place_left = GAZE_SECONDS


## Il tient ses affaires (bearing.gd), sauf quand il a mieux à faire de ses mains.
func _settle(delta: float) -> void:
	_place_left -= delta
	if _bearing != null:
		var doing := "music" if anim.playing_now() else _place if _place_left > 0.0 else ""
		var busy := working() or anim.on_guard() or anim.stagger or anim.rolling() or _saddle > 0.0
		_bearing.butt = _butt
		_bearing.apply(_pose, _motion, delta, not busy, doing)
	_go_to_bed(delta)
	if _throne != null:
		_throne.fill(_pose)
		if _throne.over():
			_throne = null


## Du trône à sa place, c'est l'allure de son corps qui fait ses pas, pas celle du serveur.
func _read_motion(delta: float) -> Dictionary:
	var ahead := (_last_pos - position).rotated(Vector3.UP, -rotation.y).z / scale.z
	var read := super._read_motion(delta)
	if _throne != null:
		read.velocity = Vector3(0, 0, -_throne.advance(delta, _wake, ahead))
	return read


## Il se tourne du côté où il a la place de s'étendre, se couche, dort, puis se relève.
func _go_to_bed(delta: float) -> void:
	var bound := _sleeping and _speed < STILL
	if bound and not _bedded:
		_bedded = true
		_slumber.make_room(self)
		_rig.pose(_pose) # ses mains, d'où partent ses affaires
		_let_go()
	_slumber.advance(delta, bound and absf(angle_difference(_turn, _slumber.turn)) < NEARLY, _speed)
	_slumber.fill(_pose)
	if not _sleeping and _slumber.at <= 0.0:
		_bedded = false


## Ce qu'il a dans les mains ira au sol, à côté de lui : ses affaires ou, à son poste, ses outils.
func _let_go() -> void:
	_laid.clear()
	if not is_inside_tree():
		return
	var held: Array = _tools if _at_work > 0.0 else [_weapon_node, _kept] # à droite, puis à gauche
	for i in held.size():
		if held[i] != null and held[i].mesh != null:
			_laid.append(SetDown.new(held[i], 1 - i, self))


func _animate(delta: float) -> void:
	super._animate(delta)
	_work_left -= delta
	var busy := working()
	_at_work = 0.0 if dying or _sleeping else move_toward(_at_work, 1.0 if busy else 0.0, delta / WorkCatalog.EASE)
	if anim.playing_now() and _own.get("weapons", {}).has(weapon): # il joue du sien, sculpté avec lui
		_lute.visible = false
		_weapon_node.visible = true
	if _kept != null:
		_kept.visible = _at_work <= 0.0
	for thing in _laid:
		thing.carry(_slumber.let_go(), global_transform)
	if busy and _tools.is_empty():
		_take_tools(WorkCatalog.WORK[_work])
	for tool in _tools:
		tool.visible = _at_work > 0.0
	if _at_work > 0.0:
		_weapon_node.visible = false
		_labour(smoothstep(0.0, 1.0, _at_work))


## Le geste du poste (work_catalog.gd), posé sur la pose. k : de combien il s'y est mis.
func _labour(k: float) -> void:
	var entry: Dictionary = WorkCatalog.WORK[_work]
	var left: Dictionary = entry.left
	var up := WorkCatalog.lift(entry, _work_clock)
	_pose.chest.x = lerpf(_pose.chest.x, lerpf(entry.low.lean, entry.high.lean, up), k) # même voûté, ses mains arrivent aux outils
	_pose.head = _pose.head.lerp(Vector3(entry.gaze, 0, 0), k)
	var trunk := BodyRig.trunk(_pose.hips_at, _pose.chest).affine_inverse()
	var gap := WorkCatalog.gap(entry, Basis(Vector3.UP, -_work_yaw) * (_work_mark - position) / scale.y)
	var haft := trunk.basis * Basis(Vector3.RIGHT, lerpf(entry.low.weapon, entry.high.weapon, up))
	_pose.hands[1] = _pose.hands[1].lerp(trunk * ((entry.low.hand as Vector3) + gap).lerp(entry.high.hand, up), k)
	_pose.poles[1] = _pose.poles[1].lerp(entry.elbow, k)
	_pose.weapon = Basis(_pose.weapon.get_rotation_quaternion().slerp(haft.get_rotation_quaternion(), k))
	_pose.fist_axis = _pose.weapon * Vector3.FORWARD
	_pose.grip_k = 0.0
	_pose.hands[0] = _pose.hands[0].lerp(trunk * ((left.at as Vector3) + gap), k)
	_pose.poles[0] = _pose.poles[0].lerp(left.elbow, k)
	if left.has("to"):
		_rig.left_axis = trunk.basis * ((left.to as Vector3) - left.at)
		_tools[1].transform = Transform3D(Basis.looking_at(_rig.left_axis, trunk.basis * Vector3.UP), _pose.hands[0])
	_rig.pose(_pose)
	_rig.left_axis = Vector3.ZERO


## Ses outils : celui de la main droite suit cette main, l'autre est posé par _labour().
func _take_tools(entry: Dictionary) -> void:
	for hand: Array in [[entry, _rig.hand], [entry.left, _rig.chest]]:
		if hand[0].has("tool"):
			var tool := MeshInstance3D.new()
			tool.mesh = LootView.painted(hand[0].tool)
			hand[1].add_child(tool)
			_tools.append(tool)


func _facing() -> float:
	return rotation.y + _turn


func _turn_to_gaze(delta: float) -> void:
	var want := 0.0
	var head_want := 0.0
	_gaze_left -= delta
	if _bedded and _speed < STILL:
		want = _slumber.turn
	elif working():
		want = angle_difference(rotation.y, _work_yaw)
	elif _gaze_left > 0.0 and _speed < 0.3 and not dying and not _sleeping:
		var to := _gaze - position
		if Vector2(to.x, to.z).length() > 0.2:
			var off := angle_difference(rotation.y, atan2(-to.x, -to.z))
			want = clampf(off, -BODY_TURN, BODY_TURN)
			head_want = clampf(off - want, -HEAD_TURN, HEAD_TURN)
	_turn = move_toward(_turn, want, TURN_SPEED * delta)
	_head_turn = move_toward(_head_turn, head_want, TURN_SPEED * delta)
	rotation.y += _turn
	_turned = _turn
	_head.rotation.y = _head_turn
	_motion.glances = _gaze_left <= 0.0


func _show_health(share: float) -> void:
	if _bar == null:
		_bar = Label3D.new()
		_bar.modulate = Color(1.0, 0.82, 0.3)
		_bar.outline_size = 14
		_bar.font_size = 56
		_bar.pixel_size = 0.005
		_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_bar.position.y = 2.45
		add_child(_bar)
	var full := clampi(ceili(share * BAR), 0, BAR)
	_bar.text = "%s\n%s%s" % [Catalog.title(_kind), "■".repeat(full), "□".repeat(BAR - full)]


## Une attaque de boss s'annonce : la zone au sol, et le bras qui arme jusqu'à l'impact.
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	anim.slow_windup = seconds
	super.play_attack(weapon)
	_marks.show_zones(move, zones, seconds)
	if _winded != null:
		_winded.stop()


func play_rest(seconds: float, spent: bool) -> void:
	if dying:
		return
	if _winded == null:
		_winded = WindedMark.new()
		_winded.setup(Vector3(0, 1.55, -0.35), 2.85, 1.0)
		add_child(_winded)
	_winded.start(seconds, spent)


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func _build() -> void:
	super._build()
	var arms: Dictionary = _own.get("arms", {})
	if not arms.is_empty(): # l'arc est tendu à bout de ses bras à lui
		anim.arm = ((arms.elbow as Vector3).length() + (arms.hand as Vector3).length()) / (Body.ELBOW.length() + (Body.HAND - Body.ELBOW).length())
		_motion.arm = anim.arm
	_motion.manner = Gaits.of(_model)
	_bearing = Bearing.of(_model, int(_phase))
	_slumber = Slumber.new(_model, _rig, int(_phase))
	if _own.has("arrow"):
		_nock.mesh = LootView.painted(_own.arrow)
	if _own.has("left"):
		_kept = _part(_rig.wrists[0], Vector3.ZERO)
		_kept.mesh = LootView.painted(_own.left)
	var holders := {"torse": _rig.torso, "bassin": _rig.skirt, "tete": _rig.head, "bras_d": _rig.arms[1], "bras_g": _rig.arms[0],
			"arme": _weapon_node, "ecu": _shield}
	for lamp: Dictionary in _own.get("lights", []):
		_lamps.append([Glow.light(holders[lamp.piece], lamp), lamp])


## « "" » dans ses armes : rien en main, ce qu'il en montre est sculpté avec lui.
func _weapon_mesh(value: String, pull := 0.0) -> ArrayMesh:
	var mine: Dictionary = _own.get("weapons", {})
	if mine.get(value, "x") == "":
		return null
	return LootView.weapon_mesh(value, pull, mine.get(value, ""), _own.get("bowstring", LootView.WHITE))


## Un bouclier à lui se voit toujours, même sans bouclier au jeu ; « "" » : son modèle n'en montre jamais.
func _set_shield(level: int) -> void:
	var own: String = _own.get("shield", "")
	super._set_shield(maxi(level, 1) if own != "" else 0 if _own.has("shield") else level)
	if own != "":
		_shield.mesh = LootView.painted(own)


## Les lumières qu'il porte ; celles de son arme s'éteignent quand il ne l'a pas en main.
func _burn() -> void:
	for lamp in _lamps:
		Glow.burn(lamp[0], lamp[1], _clock + _phase)
		if lamp[1].piece == "arme" and not _own.weapons.has(weapon):
			lamp[0].visible = false


func _process(delta: float) -> void:
	# Le regard s'ajoute au cap reçu sans s'y accumuler : sans ce retrait, le lissage du cap
	# n'arrivait plus à le rattraper et l'habitant tournait sur lui-même sans fin.
	rotation.y -= _turned
	_turned = 0.0
	super._process(delta)
	_burn()
	if _rig != null:
		_turn_to_gaze(delta)
		if not dying: # le corps seul monte sur l'estrade ; le serveur le tient au sol
			if _lift > 0.0:
				_rig.position.y = _lift
			var flat := _slumber.lying()
			_far.position = Vector3(0, _lift + 0.2 * flat, -0.85 * flat)
			_far.rotation.x = PI * 0.5 * flat
			if _winded != null and _winded.left > 0.0: # plié en deux, il halète
				_rig.rotation.x = -(float(PANT.lean) + float(PANT.heave)
						* sin(_winded.time * TAU * float(PANT.rate))) * _winded.weight()
			elif _winded != null:
				_rig.rotation.x = 0.0
			if _throne != null:
				_rig.position.z = _throne.lag
				_far.position += _throne.sunk()


func play_death() -> void:
	super.play_death()
	if _slumber.at >= Slumber.DOWNED: # tué dans son sommeil, il y reste
		_dead_from = _rig.transform
		_abed = true
	_dead_high += _lift # sur une estrade, il y tombe
	if _own.get("weapons", {}).has("fists") and weapon == "fists" and _at_work <= 0.0: # son bâton, sa chope : aucun butin ne les montre
		_weapon_node.visible = true
	if not _bedded:
		_let_go()
	if _winded != null:
		_winded.stop()
	if _bar != null:
		_bar.visible = false
	_marks.clear()


func _animate_death(delta: float) -> void:
	super._animate_death(delta)
	if _abed and _slumber.at < Slumber.SECONDS: # il finit de se coucher, sans force
		_slumber.slump(_pose, delta)
		_rig.pose(_pose)
	var ground := global_transform * Transform3D(_dead_tilt, Vector3.UP * (_dead_high - _dead_drop - _sunk()))
	var fallen := maxf(_slumber.let_go() if _bedded else 0.0, minf(_dead_time / SetDown.FALL, 1.0))
	for thing in _laid:
		thing.carry(fallen * fallen, ground)


## L'armure d'un modèle complet est sculptée avec lui.
func _set_armor(level: int) -> void:
	armor = level
	if _model != "":
		_rig.wear(0, 0)
		return
	_rig.wear(level, boots)
	_far.mesh = _dress("far", func(mb: MeshBuilder) -> void:
		_add_outfit(mb, level)
		_add_face(mb)
		for side: float in [-1.0, 1.0]:
			_add_leg(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.82, 0)))
			_add_limb(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.37, 1.38, 0)), _tunic))


func _kit() -> Dictionary:
	if _model != "":
		return BodyRig.whole(_model, _own.get("arms", {}))
	var worn: Array = HATS[_hat]
	var extras: Array[String] = []
	if TRADES.has(_kind):
		extras.append(TRADES[_kind])
	if _quiver:
		extras.append("carquois")
	return {"torso": "torse_nu", "torso_armored": "torse_nu", "hips": "bassin", "head": worn[0], "head_armored": worn[0], "hat": worn[1], "extras": extras}


func _dress(part: String, fill: Callable) -> ArrayMesh:
	var key := "resident/%s%s/%s" % [_kind, "q" if _quiver else "", part]
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		fill.call(mb)
		_keep(key, mb)
	return _cache[key]


func _add_outfit(mb: MeshBuilder, level: int) -> void:
	_add_torso(mb, _tunic, level)
	_add_extras(mb)


## Tenue de métier de la silhouette lointaine ; de près : TRADES.
func _add_extras(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	if _quiver: # carquois de cuir en biais, empennages clairs
		var tilt := Transform3D(Basis(Vector3.BACK, -0.45), Vector3(0.06, 1.2, 0.29))
		mb.box(tilt, Vector3(-0.08, -0.33, -0.06), Vector3(0.08, 0.27, 0.07), LEATHER.darkened(0.2))
		for k in 3:
			mb.box(tilt, Vector3(-0.07 + 0.05 * k, 0.27, -0.015), Vector3(-0.03 + 0.05 * k, 0.45, 0.015),
					LootView.WHITE)
	match _kind:
		"militia": # baudrier
			mb.hexa(id, [Vector3(-0.25, 0.92, -0.225), Vector3(-0.13, 0.92, -0.225), Vector3(-0.13, 0.92, -0.19), Vector3(-0.25, 0.92, -0.19)],
					[Vector3(0.13, 1.45, -0.225), Vector3(0.25, 1.45, -0.225), Vector3(0.25, 1.45, -0.19), Vector3(0.13, 1.45, -0.19)], LEATHER)
		"soldier": # tabard à croix claire
			for z: float in [-0.235, 0.205]:
				mb.box(id, Vector3(-0.19, 0.62, z), Vector3(0.19, 1.42, z + 0.03), _tunic)
			mb.box(id, Vector3(-0.035, 0.98, -0.245), Vector3(0.035, 1.36, -0.23), LootView.WHITE)
			mb.box(id, Vector3(-0.12, 1.17, -0.245), Vector3(0.12, 1.24, -0.23), LootView.WHITE)


func _add_face(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.face(mb)
	BodyMesh.hair(mb)
	if _hat == "kettle": # chapeau de fer à large bord
		mb.cone(id, Vector3(0, 1.73, 0), 0.31, 0.24, 0.05, 10, LootView.IRON)
		mb.cone(id, Vector3(0, 1.78, 0), 0.21, 0.09, 0.17, 8, LootView.IRON.lightened(0.12))
		BodyMesh.loft(mb, id, [[1.44, 0.15, 0.08, 0.09], [1.56, 0.175, 0.105, 0.06], [1.74, 0.17, 0.11, 0.06]],
				LEATHER, true, false) # coiffe de cuir sur la nuque
