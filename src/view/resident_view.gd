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

## Assis (le seigneur sur son trône) : cuisses et genoux pliés (rad), recul sur le siège (m).
const SEATED := {"bend": 1.5, "back": 0.75}

## Essoufflé (le seigneur) : buste penché (rad), qui monte et descend au rythme « rate ».
const PANT := {"lean": 0.42, "heave": 0.1, "rate": 1.3}

const STRAW := Color(0.88, 0.74, 0.40)
const HAIR := Color(0.27, 0.17, 0.10)
const FUR := Color(0.88, 0.84, 0.76)
## Tenue de métier de chaque sorte d'habitant sans modèle (body_parts.gd) ; sans entrée : la tunique seule.
const TRADES := {
	"farmer": "tenue_fermier", "villager": "tenue_villageois", "burgher": "tenue_bourgeois",
	"pauper": "tenue_pauvre", "merchant": "tenue_marchand", "pedlar": "tenue_colporteur",
	"militia": "tenue_milice", "soldier": "tenue_soldat",
	"musician": "tenue_musicien", "patron": "tenue_patron",
}
## Coiffures du catalogue : la tête (body_parts.gd) et ce qu'elle porte.
const HATS := {
	"none": ["tete_barbe", ""], "straw": ["tete_nue", "chapeau_paille"], "kettle": ["tete", "chapel"],
	"feather": ["tete_nue", "chapeau_plume"],
	"coif": ["tete", "coiffe"], "cap": ["tete_nue", "bonnet"], "velvet": ["tete_nue", "beret"],
}

## Regard vers qui l'on parle. Le serveur garde le cap (c'est lui qui juge les témoins) :
## le corps affiché ne s'en écarte donc que de BODY_TURN, la tête fait le reste.
const BODY_TURN := deg_to_rad(60.0)
const HEAD_TURN := deg_to_rad(40.0)
const TURN_SPEED := 4.0     ## radians par seconde
const GAZE_SECONDS := 0.3   ## sans rappel, il reprend son cap
const HEAD_HEIGHT := 1.85
const LYING_HEIGHT := 0.2 ## épaisseur d'un dormeur au-dessus du sol

const BAR := 10 ## crans de la barre de vie du seigneur

var _wake := 1.0 ## un boss qui se lève : 0 assis, 1 debout
var _winded: WindedMark ## créé à son premier répit (les boss seuls)
var _kind := ""
var _model := ""           ## son modèle complet, ou rien
var _own := {}             ## ce qu'il porte à lui (folk_looks.gd)
var _bearing: Bearing      ## où sont ses mains quand il ne se bat pas (bearing.gd), ou rien
var _lamps: Array[Array] = [] ## [lumière portée, ses réglages]
var _phase := 0.0          ## décale la danse de ses flammes
var _variant := 0          ## tenue : couleur et coiffure, d'après son numéro
var _hat := "none"
var _quiver := false       ## un carquois au dos : un tireur sans modèle à lui
var _bar: Label3D          ## nom et vie d'un « boss »
var _marks := ZoneMarks.new() ## zones des attaques annoncées (boss)
var _gaze := Vector3.ZERO
var _turned := 0.0   ## part du regard ajoutée au cap à la dernière image
var _gaze_left := 0.0
var _turn := 0.0            ## écart actuel du corps au cap
var _head_turn := 0.0
var _lift := 0.0            ## debout sur une estrade
var _sleeping := false      ## couché sur le dos
var _work := ""             ## poste où il travaille (world/work_spots.gd), ou rien
var _work_yaw := 0.0
var _work_clock := 0.0
var _work_left := 0.0       ## sans rappel, il lâche l'outil
var _tool: MeshInstance3D


func setup(info: Dictionary) -> void:
	_kind = info.kind
	var id: int = info.get("id", 0)
	_phase = float(id)
	_model = Folk.entry(_kind, info.get("breed", 0)).get("model", "")
	_own = FolkLooks.of(_model)
	var stats: Dictionary = Catalog.KINDS[_kind]
	var dressed := info.duplicate()
	if _model == "":
		dressed["tunic"] = _choose_outfit(stats.look, id)
		_quiver = Catalog.RANGED.has(info.get("weapon", ""))
	super.setup(dressed)
	add_child(_marks)
	anim.slow_windup = stats.get("swing", {}).get("windup", 0.0)
	scale = Vector3.ONE * float(stats.get("scale", 1.0))


## La tenue d'une sorte sans modèle, d'après son numéro. Rend la couleur de sa tunique.
func _choose_outfit(look: Dictionary, id: int) -> Color:
	var tunics: Array = look.get("tunics", [look.tunic])
	var hats: Array = look.get("hats", [look.hat])
	var tunic := posmod(id, tunics.size())
	var hat := posmod(id / 3, hats.size())
	_variant = tunic * hats.size() + hat
	_hat = hats[hat]
	return tunics[tunic]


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
func work(place: String, yaw: float, clock: float) -> void:
	if place != _work and _tool != null:
		_tool.queue_free()
		_tool = null
	_work = place
	_work_yaw = yaw
	_work_clock = clock
	_work_left = GAZE_SECONDS


func working() -> bool:
	return _work_left > 0.0 and not dying and not _sleeping


func _settle(delta: float) -> void:
	if _bearing != null:
		_bearing.butt = _butt
		_bearing.apply(_pose, _motion, delta, not (anim.on_guard() or working() or _saddle > 0.0), "")


## L'outil et le geste du poste (work_catalog.gd), posés sur la pose.
func _animate(delta: float) -> void:
	super._animate(delta)
	_work_left -= delta
	var busy := working()
	if busy and _tool == null:
		_tool = MeshInstance3D.new()
		_tool.mesh = _tool_mesh(WorkCatalog.WORK[_work].tool)
		_rig.hand.add_child(_tool)
	if _tool != null:
		_tool.visible = busy
	if not busy:
		return
	_weapon_node.visible = false
	var entry: Dictionary = WorkCatalog.WORK[_work]
	var up := WorkCatalog.lift(entry, _work_clock)
	for i in 2: # « hands » : droite puis gauche ; la pose : gauche puis droite
		_pose.hands[1 - i] = (entry.low.hands[i] as Vector3).lerp(entry.high.hands[i], up)
	_pose.weapon = Basis(Vector3.RIGHT, lerpf(entry.low.weapon, entry.high.weapon, up))
	_pose.chest.x += lerpf(entry.low.lean, entry.high.lean, up)
	_pose.fist_axis = _pose.weapon * Vector3.FORWARD
	_pose.grip_k = 0.0
	_rig.pose(_pose)


static func _tool_mesh(tool_name: String) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var wood := Color(0.40, 0.27, 0.15)
	match tool_name:
		"hammer":
			mb.box(id, Vector3(-0.022, -0.022, -0.36), Vector3(0.022, 0.022, 0.08), wood)
			mb.box(id, Vector3(-0.055, -0.09, -0.46), Vector3(0.055, 0.09, -0.34), Color(0.24, 0.25, 0.28))
		"rod": # le fil descend sous l'eau : le surplus ne se voit pas
			mb.box(id, Vector3(-0.018, -0.018, -2.3), Vector3(0.018, 0.018, 0.25), wood)
			mb.box(id, Vector3(-0.004, -2.9, -2.3), Vector3(0.004, 0.0, -2.292), Color(0.85, 0.86, 0.88))
	return mb.mesh(LootView.material())


func _facing() -> float:
	return rotation.y + _turn


func _turn_to_gaze(delta: float) -> void:
	var want := 0.0
	var head_want := 0.0
	_gaze_left -= delta
	if working():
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
	if _own.has("arrow"):
		_nock.mesh = LootView.painted(_own.arrow)
	if _own.has("left"):
		_part(_rig.wrists[0], Vector3.ZERO).mesh = LootView.painted(_own.left)
	var holders := {"torse": _rig.torso, "bassin": _rig.skirt, "tete": _rig.head, "bras_d": _rig.arms[1], "bras_g": _rig.arms[0],
			"arme": _weapon_node, "ecu": _shield}
	for lamp: Dictionary in _own.get("lights", []):
		_lamps.append([Glow.light(holders[lamp.piece], lamp), lamp])


func _weapon_mesh(value: String, pull := 0.0) -> ArrayMesh:
	return LootView.weapon_mesh(value, pull, _own.get("weapons", {}).get(value, ""), _own.get("bowstring", LootView.WHITE))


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
			_far.position.y = _lift
			_far.rotation.x = 0.0
			if _winded != null and _winded.left > 0.0: # plié en deux, il halète
				_rig.rotation.x = -(float(PANT.lean) + float(PANT.heave)
						* sin(_winded.time * TAU * float(PANT.rate))) * _winded.weight()
			elif _winded != null:
				_rig.rotation.x = 0.0
			if _sleeping:
				_lie_down()
			if _wake < 1.0:
				_stay_seated()


func _stay_seated() -> void:
	var down := 1.0 - smoothstep(0.0, 1.0, _wake)
	for i in 2:
		_rig.legs[i].basis = Basis(Vector3.RIGHT, float(SEATED.bend) * down)
		_rig.knees[i].rotation = Vector3(-float(SEATED.bend) * down, 0, 0)
		_rig.ankles[i].basis = Basis.IDENTITY
	_rig.position.z = float(SEATED.back) * down
	_rig.soften()


## Allongé sur le dos, immobile, les bras le long du corps.
func _lie_down() -> void:
	_rig.rotation = Vector3(PI * 0.5, 0, 0)
	_rig.position = Vector3(0, LYING_HEIGHT, 0)
	_rig.rest()
	_far.rotation.x = PI * 0.5
	_far.position.y = LYING_HEIGHT


func play_death() -> void:
	super.play_death()
	if _sleeping: # tué dans son sommeil, il y reste
		_lie_down()
		_dead_from = _rig.transform
		_abed = true
	_dead_high += _lift # sur une estrade, il y tombe
	if _winded != null:
		_winded.stop()
	if _bar != null:
		_bar.visible = false
	_marks.clear()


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
	var key := "resident/%s/%d%s/%s" % [_kind, _variant, "q" if _quiver else "", part]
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
		"musician": # baudrier doré, ceinture et pan de cape courte sur une épaule
			mb.box(id, Vector3(-0.27, 0.86, -0.24), Vector3(0.27, 0.96, 0.22), LootView.GOLD.darkened(0.15))
			mb.box(id, Vector3(-0.33, 1.36, -0.21), Vector3(0.33, 1.48, 0.22), Color(0.14, 0.34, 0.32))
			mb.box(id, Vector3(-0.3, 0.7, 0.19), Vector3(0.06, 1.42, 0.25), Color(0.14, 0.34, 0.32))
		"patron": # gilet de cuir et chope à la ceinture
			for side: float in [-1.0, 1.0]:
				mb.box(id, Vector3(side * 0.18 - 0.08, 0.95, -0.235), Vector3(side * 0.18 + 0.08, 1.44, -0.2), LEATHER)
			mb.cone(id, Vector3(0.3, 0.8, -0.12), 0.07, 0.065, 0.16, 6, LootView.IRON.lightened(0.3))
		"farmer": # tablier et bretelles
			mb.box(id, Vector3(-0.2, 0.68, -0.215), Vector3(0.2, 1.2, -0.15), Color(0.80, 0.74, 0.60))
			for side: float in [-1.0, 1.0]:
				mb.box(id, Vector3(side * 0.14 - 0.03, 1.15, -0.19), Vector3(side * 0.14 + 0.03, 1.47, 0.19), LEATHER)
		"villager": # tablier de cuir et ceinture à outils
			mb.box(id, Vector3(-0.18, 0.62, -0.22), Vector3(0.18, 1.12, -0.15), LEATHER.lightened(0.1))
			mb.box(id, Vector3(-0.27, 0.88, -0.23), Vector3(0.27, 0.96, 0.22), LEATHER.darkened(0.3))
			mb.box(id, Vector3(0.2, 0.7, -0.14), Vector3(0.3, 0.92, 0.0), LootView.IRON)
		"burgher": # col clair, ceinture dorée et long pourpoint
			mb.box(id, Vector3(-0.26, 1.40, -0.2), Vector3(0.26, 1.49, 0.2), FUR)
			mb.box(id, Vector3(-0.25, 0.9, -0.235), Vector3(0.25, 0.97, 0.21), LootView.GOLD.darkened(0.2))
			mb.box(id, Vector3(-0.2, 0.62, -0.215), Vector3(0.2, 0.9, -0.16), _tunic.darkened(0.2))
		"pauper": # pièces cousues
			mb.box(id, Vector3(-0.2, 1.02, -0.18), Vector3(-0.04, 1.2, -0.14), Color(0.55, 0.49, 0.40))
			mb.box(id, Vector3(0.05, 0.70, -0.205), Vector3(0.22, 0.84, -0.15), Color(0.33, 0.29, 0.26))
		"merchant": # ventre, col de fourrure, chaîne et bourse
			mb.blob(Vector3(0, 1.02, -0.10), Vector3(0.27, 0.25, 0.2), _tunic.lightened(0.06))
			mb.box(id, Vector3(-0.33, 1.38, -0.21), Vector3(0.33, 1.5, 0.21), FUR)
			mb.box(id, Vector3(-0.05, 1.16, -0.315), Vector3(0.05, 1.27, -0.2), LootView.GOLD)
			mb.box(id, Vector3(0.24, 0.72, -0.12), Vector3(0.36, 0.9, 0.04), LootView.GOLD.darkened(0.3))
		"pedlar": # hotte chargée sur le dos
			mb.box(id, Vector3(-0.27, 0.85, 0.17), Vector3(0.27, 1.62, 0.48), LEATHER.lightened(0.15))
			mb.box(id, Vector3(-0.31, 1.62, 0.13), Vector3(0.31, 1.76, 0.52), STRAW)
			mb.box(id, Vector3(-0.24, 1.76, 0.2), Vector3(0.05, 1.92, 0.42), Color(0.62, 0.25, 0.18))
			mb.box(id, Vector3(0.24, 0.72, -0.12), Vector3(0.36, 0.9, 0.04), LootView.GOLD.darkened(0.3))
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
	match _hat:
		"straw":
			mb.cone(id, Vector3(0, 1.74, 0), 0.40, 0.36, 0.035, 10, STRAW)
			mb.cone(id, Vector3(0, 1.77, 0), 0.20, 0.14, 0.15, 8, STRAW.darkened(0.08))
			mb.cone(id, Vector3(0, 1.775, 0), 0.21, 0.20, 0.04, 8, LEATHER)
		"kettle": # chapeau de fer à large bord
			mb.cone(id, Vector3(0, 1.73, 0), 0.31, 0.24, 0.05, 10, LootView.IRON)
			mb.cone(id, Vector3(0, 1.78, 0), 0.21, 0.09, 0.17, 8, LootView.IRON.lightened(0.12))
			BodyMesh.loft(mb, id, [[1.44, 0.15, 0.08, 0.09], [1.56, 0.175, 0.105, 0.06], [1.74, 0.17, 0.11, 0.06]],
					LEATHER, true, false) # coiffe de cuir sur la nuque
		"feather": # chapeau pointu à large bord et grande plume claire
			mb.cone(id, Vector3(0, 1.76, 0.0), 0.31, 0.27, 0.04, 9, Color(0.14, 0.34, 0.32))
			mb.cone(id, Vector3(0, 1.80, 0.02), 0.22, 0.05, 0.22, 8, Color(0.14, 0.34, 0.32).lightened(0.08))
			mb.box(Transform3D(Basis(Vector3.RIGHT, 0.95), Vector3(0.17, 1.82, 0)), Vector3(-0.012, 0, -0.05), Vector3(0.012, 0.46, 0.05), LootView.WHITE)
		"coif": # coiffe de lin
			BodyMesh.loft(mb, id, [[1.56, 0.18, 0.09, 0.10], [1.72, 0.188, 0.11, 0.075]], FUR, true, false)
			BodyMesh.loft(mb, id, [[1.70, 0.19, 0.182, 0.01], [1.80, 0.172, 0.168, 0.015], [1.86, 0.08, 0.08, 0.03]], FUR)
		"cap": # bonnet de feutre
			mb.cone(id, Vector3(0, 1.75, 0.01), 0.21, 0.19, 0.06, 8, _tunic.darkened(0.3))
			mb.cone(id, Vector3(0, 1.81, 0.01), 0.19, 0.06, 0.1, 8, _tunic.darkened(0.15))
		"velvet": # béret à plume
			mb.cone(id, Vector3(0, 1.76, 0.02), 0.25, 0.29, 0.06, 9, _tunic.darkened(0.25))
			mb.cone(id, Vector3(0, 1.82, 0.02), 0.29, 0.13, 0.07, 9, _tunic)
			mb.box(Transform3D(Basis(Vector3.RIGHT, 0.7), Vector3(0.2, 1.82, 0)), Vector3(-0.012, 0, -0.04), Vector3(0.012, 0.32, 0.04), LootView.GOLD)
		_: # tête nue : cheveux fournis et barbe courte
			BodyMesh.loft(mb, id, [[1.70, 0.178, 0.168, 0.008], [1.77, 0.172, 0.165, 0.012], [1.83, 0.10, 0.095, 0.02]],
					HAIR, false, true)
			BodyMesh.loft(mb, id, [[1.50, 0.155, 0.065, 0.11], [1.61, 0.180, 0.10, 0.075], [1.72, 0.178, 0.10, 0.072]],
					HAIR, true, false)
			BodyMesh.loft(mb, id, [[1.445, 0.055, 0.035, -0.13], [1.49, 0.115, 0.045, -0.125], [1.535, 0.12, 0.022, -0.138]],
					HAIR)
