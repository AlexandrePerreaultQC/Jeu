extends Node3D
## Un autre combattant : silhouette facettée, arme, attaque, coup reçu et mort.

const Smooth := preload("res://src/view/smooth.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const ArmorView := preload("res://src/view/armor_view.gd")
const BootsView := preload("res://src/view/boots_view.gd")
const Rules := preload("res://src/game/rules.gd")
const Riding := preload("res://src/game/riding.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")
const CrownView := preload("res://src/view/crown_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BodyMesh := preload("res://src/view/body_mesh.gd")
const CosmeticMesh := preload("res://src/view/cosmetic_mesh.gd")

const DETAIL := 120.0     ## au-delà : une seule maille
const AIM_LAYER := 8      ## couche 4 : visée seulement
const DEATH_SECONDS := 5.0
const SNAP_DISTANCE := 8.0

const SKIN := BodyMesh.SKIN
const LEATHER := Color(0.30, 0.19, 0.11)
const CLOTH := Color(0.22, 0.22, 0.27)
static var _cache := {}

var delay := 0.15         ## retard d'interpolation, en secondes
var weapon := "fists"
var armor := 0
var boots := 0
var anim := CombatAnim.new()
var dying := false
var crouched := false

var _saddle := 0.0        ## hauteur de la selle, 0 à pied
var _mount_heading := 0.0 ## où regarde la monture : les jambes du cavalier la suivent
var _tunic := Color.WHITE
var _trim := Color.WHITE  ## parements ; la couleur de la tunique : aucun
var _pattern := "uni"
var _crest := "aucun"
var _look := ""           ## dernière apparence appliquée (cosmetics.gd)
var _ally := false
var _sleeves: Array[MeshInstance3D] = []
var _badge: MeshInstance3D
var _shield_badge: MeshInstance3D
var _rig: Node3D
var _arms: Array[Node3D] = []
var _legs: Array[Node3D] = []
var _knees: Array[Node3D] = []
var _torso: MeshInstance3D
var _head: MeshInstance3D
var _far: MeshInstance3D
var _hand: Node3D
var _weapon_node: MeshInstance3D
var _fist: MeshInstance3D
var _lute: MeshInstance3D  ## l'instrument tenu à deux mains pendant qu'il joue
var _bracers: Array[MeshInstance3D] = []
var _greaves: Array[MeshInstance3D] = []
var _boots: Array[MeshInstance3D] = []
var _swoosh: MeshInstance3D
var _body: StaticBody3D
var _meshes: Array[MeshInstance3D] = []
var _samples: Array[Dictionary] = [] ## {t, pos, heading}
var _clock := 0.0
var _speed := 0.0
var _crouch_k := 0.0
var _capsule: CapsuleShape3D
var _capsule_node: CollisionShape3D
var _phase := 0.0
var _gait := 0.0          ## allure affichée (m/s)
var _air_k := 0.0         ## pose de saut, de 0 à 1
var _breath := 0.0
var _land_left := 0.0     ## réception en cours, en secondes
var _last_y := 0.0
var _fall := 0.0          ## vitesse de chute à l'image d'avant (m/s)
var _shield: MeshInstance3D
var _shield_level := 0
var _back: MeshInstance3D
var _back_weapon := ""
var _nock: MeshInstance3D
var _sparks: MeshInstance3D
var _spark_time := -1.0
var _spark_parry := false
var _hurt := 0.0          ## temps restant de l'éclair rouge
var _kick := ""           ## recul en cours (clé de HitFeel.FEEL)
var _kick_time := 0.0
var _kick_heft := 1.0
var _kick_away := Vector3.BACK ## dans le repère du modèle
var _freeze := 0.0        ## arrêt d'image du geste, en secondes
var _dead_time := 0.0
var _ally_mark: Label3D
var _crown: CrownView


## info : {id, pos, heading, speed, weapon, armor, human} ; « look » (texte, cosmetics.gd),
## « ally » (bool) et « tunic » (Color, sans apparence) facultatifs.
func setup(info: Dictionary) -> void:
	var outfits: Array = Cosmetics.OUTFITS.keys()
	_tunic = info.get("tunic", Cosmetics.OUTFITS[outfits[int(info.get("id", 0)) % outfits.size()]].tunic)
	_trim = _tunic
	if info.has("look"):
		_read_look(info.look, info.get("ally", false))
	armor = -1
	boots = 0
	weapon = ""
	_build()
	position = info.get("pos", Vector3.ZERO)
	_last_y = position.y
	_breath = float(info.get("id", 0)) # tous ne respirent pas ensemble
	rotation.y = info.get("heading", 0.0)
	_samples = [{"t": _clock, "pos": position, "heading": rotation.y}]
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.get("speed", 0.0)
	_set_crouched(info.get("crouch", false))
	anim.equip(info.get("weapon", "fists"))
	anim.guard = info.get("guard", false)
	anim.stagger = info.get("stagger", false)
	var draw: float = info.get("draw", -1.0)
	anim.draw = Rules.draw_power(draw) if draw >= 0.0 else -1.0
	anim.stowed = info.get("stowed", "")
	anim.charge = info.get("charge", -1.0)
	anim.playing = info.has("air")
	_set_shield(info.get("shield", 0))
	_sit(Riding.stats(info.get("mount", "")).get("saddle", 0.0))
	_mount_heading = info.get("mount_heading", info.get("heading", 0.0))
	set_crowned(info.get("crown", false))
	_set_weapon(anim.shown)
	var level: int = info.get("armor", 0)
	if level != armor:
		_set_armor(level)
	if int(info.get("boots", 0)) != boots:
		_set_boots(info.get("boots", 0))
	var pos: Vector3 = info.get("pos", position)
	var heading: float = info.get("heading", rotation.y)
	var last: Dictionary = _samples[-1]
	if pos == last.pos and heading == last.heading:
		return
	if pos.distance_to(last.pos) > SNAP_DISTANCE:
		position = pos
		rotation.y = heading
		_samples.clear()
	elif _clock - float(last.t) > delay:
		# Après une pause, on repart de l'ancienne place au lieu de glisser lentement.
		_samples.append({"t": _clock - minf(delay, 0.1), "pos": last.pos, "heading": last.heading})
	_samples.append({"t": Smooth.stamp(_clock), "pos": pos, "heading": heading})


## Change la tenue et le blason. L'allié porte la sienne : seul le signe rose au-dessus
## de sa tête (mark_ally) le désigne.
func set_look(code: String, ally := false) -> void:
	if code == _look and ally == _ally:
		return
	_read_look(code, ally)
	for sleeve in _sleeves:
		sleeve.mesh = _arm_mesh(_tunic, _trim)
	_set_armor(maxi(armor, 0))


func _read_look(code: String, ally: bool) -> void:
	_look = code
	_ally = ally
	var look := Cosmetics.decode(code)
	var outfit: Dictionary = Cosmetics.OUTFITS[look.outfit]
	_tunic = outfit.tunic
	_trim = outfit.trim
	_pattern = outfit.pattern
	_crest = look.crest


## La silhouette visée et la maille lointaine baissent avec le corps.
func _set_crouched(value: bool) -> void:
	if value == crouched:
		return
	crouched = value
	var height := 1.85 - (Rules.CROUCH_DROP if value else 0.0)
	_capsule.height = height
	_capsule_node.position.y = height * 0.5
	_far.scale.y = height / 1.85


## Monte en selle ou en descend ; la monture a sa propre vue.
func _sit(height: float) -> void:
	if height == _saddle:
		return
	var up := Vector3.UP * (height - _saddle)
	for part: Node3D in [_far, _body, _swoosh, _sparks]:
		part.position += up
	if _ally_mark != null:
		_ally_mark.position += up
	_saddle = height
	for k in 2:
		Riding.pose_leg(_legs[k], k, false)


## Porte la couronne (crown.gd) : elle suit la tête, accroupi ou en selle.
func set_crowned(value: bool) -> void:
	if value and _crown == null:
		_crown = CrownView.new()
		add_child(_crown)
	if _crown != null:
		_crown.visible = value
		_crown.position.y = CrownView.HEIGHT + _saddle - (Rules.CROUCH_DROP if crouched else 0.0)


func crowned() -> bool:
	return _crown != null and _crown.visible


## Coéquipier : un signe au-dessus de la tête, visible à travers le décor, et pas de
## corps pour la visée (les flèches le traversent).
func mark_ally(color: Color) -> void:
	_body.collision_layer = 0
	_ally_mark = Label3D.new()
	_ally_mark.text = "▼"
	_ally_mark.modulate = color
	_ally_mark.outline_size = 16
	_ally_mark.font_size = 64
	_ally_mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_ally_mark.fixed_size = true # même taille à l'écran, près comme loin
	_ally_mark.pixel_size = 0.0007
	_ally_mark.no_depth_test = true
	_ally_mark.position.y = 2.35 + _saddle
	add_child(_ally_mark)


func play_attack(attack_weapon: String) -> void:
	if dying:
		return
	anim.play_attack(attack_weapon)
	_set_weapon(attack_weapon)


## Le coup en cours vise un corps à « gap » mètres : la silhouette s'en approche.
func close_in(gap: float) -> void:
	anim.close_in(gap, weapon_reach(anim.attack_weapon))


static func weapon_reach(of_weapon: String) -> float:
	return maxf(-LootView.weapon_mesh(of_weapon).get_aabb().position.z, 0.1) \
			if of_weapon != "fists" else 0.1


## Coup arrêté par la garde : recul du bras et étincelles, plus vives pour une parade.
func play_block(parry: bool, broken: bool) -> void:
	if dying:
		return
	anim.play_block()
	_spark_time = 0.0
	_spark_parry = parry
	_sparks.mesh = spark_mesh(parry, broken)
	_sparks.visible = true


func cancel_attack() -> void:
	anim.cancel()


func play_roll(dir: Vector3) -> void:
	if not dying:
		anim.play_roll(dir)


## « kind » : clé de HitFeel.FEEL ; « from » : place du frappeur (INF : coup de face).
func play_hurt(kind := "hit", from := Vector3.INF, heft := 1.0) -> void:
	if dying:
		return
	kick(kind, from, heft)
	_hurt = 0.18
	var flash := _flash_material()
	for m in _meshes:
		m.material_overlay = flash


## Recul visuel, sans déplacer le combattant.
func kick(kind: String, from := Vector3.INF, heft := 1.0) -> void:
	_kick = kind
	_kick_time = 0.0
	_kick_heft = heft
	var away := Vector3.BACK
	if from != Vector3.INF:
		var d := Basis(Vector3.UP, -rotation.y) * (position - from)
		d.y = 0.0
		if d.length_squared() > 0.0001:
			away = d.normalized()
	_kick_away = away


func freeze(seconds: float) -> void:
	_freeze = maxf(_freeze, seconds)


## Tombe, reste au sol un moment, s'enfonce puis se supprime.
func play_death() -> void:
	if dying:
		return
	dying = true
	_dead_time = 0.0
	set_crowned(false) # elle a changé de tête
	anim.stop()
	_swoosh.visible = false
	_sparks.visible = false
	_arms[0].rotation = Vector3.ZERO
	_arms[1].rotation = Vector3.ZERO
	_legs[0].rotation = Vector3.ZERO
	_legs[1].rotation = Vector3.ZERO
	_knees[0].rotation = Vector3.ZERO
	_knees[1].rotation = Vector3.ZERO
	_body.collision_layer = 0
	_torso.rotation = Vector3.ZERO
	_badge.rotation = Vector3.ZERO
	for m in _meshes:
		m.material_overlay = null
	if _weapon_node != null:
		_weapon_node.visible = false # elle tombe : le butin la montre
	_lute.visible = false
	_shield.visible = false
	_back.visible = false
	_nock.visible = false
	if _ally_mark != null:
		_ally_mark.visible = false


func _process(delta: float) -> void:
	if _rig == null:
		return
	_clock += delta
	if dying:
		_animate_death(delta)
		return
	_interpolate(delta)
	_watch_fall(delta)
	_animate(delta)


func _interpolate(delta: float) -> void:
	var t := _clock - delay
	while _samples.size() > 2 and float(_samples[1].t) <= t:
		_samples.pop_front()
	if _samples.is_empty():
		return
	var a: Dictionary = _samples[0]
	var b: Dictionary = _samples[mini(1, _samples.size() - 1)]
	var span: float = b.t - a.t
	var k := clampf((t - float(a.t)) / span, 0.0, 1.0) if span > 0.0001 else 1.0
	position = (a.pos as Vector3).lerp(b.pos, k)
	# Volte-face rapide mais continue, à la même allure que la mienne.
	rotation.y = Smooth.turn(rotation.y, lerp_angle(a.heading, b.heading, k), delta)


## Une chute rapide qui s'arrête net : il fléchit sur ses jambes.
func _watch_fall(delta: float) -> void:
	if delta <= 0.0:
		return
	var fall := (_last_y - position.y) / delta
	_last_y = position.y
	# Au-delà de dix fois le seuil, c'est un déplacement d'un coup, pas une chute.
	if _fall > float(CombatAnim.GAIT.land_fall) and _fall < float(CombatAnim.GAIT.land_fall) * 10.0 \
			and fall < 1.0 and _saddle <= 0.0:
		_land_left = CombatAnim.GAIT.land_seconds
	_fall = fall
	var air := absf(fall) > float(CombatAnim.GAIT.air_speed) \
			and absf(fall) < float(CombatAnim.GAIT.land_fall) * 10.0 and _saddle <= 0.0
	_air_k = move_toward(_air_k, 1.0 if air else 0.0, delta / float(CombatAnim.GAIT.air_blend))


func _animate(delta: float) -> void:
	# L'allure rejoint la vitesse sans à-coup : départ et arrêt glissent.
	_gait = move_toward(_gait, _speed, delta * float(CombatAnim.GAIT.pickup))
	if _gait > 0.3 and _saddle <= 0.0:
		_phase += delta * (4.0 + _gait * 1.1)
	var run := clampf(_gait / 7.5, 0.0, 1.0)
	var swing := sin(_phase) * run
	if _saddle > 0.0: # à califourchon, jambes tendues
		swing = 0.0
		run = 0.0
		_crouch_k = 0.0
		var twist := wrapf(_mount_heading - rotation.y, -PI, PI)
		for i in 2:
			Riding.pose_leg(_legs[i], i, true, twist)
	else:
		_crouch_k = move_toward(_crouch_k, 1.0 if crouched else 0.0, delta / CombatAnim.CROUCH_BLEND)
		_legs[0].rotation.x = CombatAnim.crouch_leg(0, swing, _crouch_k)
		_legs[1].rotation.x = CombatAnim.crouch_leg(1, -swing, _crouch_k)
	_land_left = maxf(_land_left - delta, 0.0)
	var land := CombatAnim.landing(_land_left)
	for i in 2:
		var bend := CombatAnim.stride_knee(_phase, 1.0 if i == 0 else -1.0, run * (1.0 - _crouch_k))
		_knees[i].rotation.x = CombatAnim.crouch_knee(i, _crouch_k) + bend - float(CombatAnim.GAIT.land_knee) * land
		_legs[i].rotation.x += float(CombatAnim.GAIT.land_knee) * 0.5 * land
		# En l'air : jambes repliées, l'une devant l'autre.
		_legs[i].rotation.x = lerpf(_legs[i].rotation.x, 0.35 if i == 0 else -0.35, _air_k)
		_knees[i].rotation.x = lerpf(_knees[i].rotation.x, -float(CombatAnim.GAIT.air_knee), _air_k)
	anim.advance(0.0 if _freeze > 0.0 else delta)
	_freeze = maxf(_freeze - delta, 0.0)
	_set_weapon(anim.shown)
	var left := swing * 0.8
	var right := -swing * 0.8
	var rest := 0.0
	if anim.shown != "fists":
		right = right * 0.35 + 0.35 # arme tenue un peu en avant, bien visible
		var held := CombatAnim.carry(anim.shown, right)
		right = held.x
		rest = held.y
	anim.stride = swing
	anim.crouch = _crouch_k
	anim.mounted = _saddle > 0.0
	var p := anim.pose(left, right, rest)
	_arms[0].rotation = p.la
	_arms[1].rotation = p.ra
	_hand.basis = CombatAnim.hand_basis(p, _arms[1].basis, anim.shown)
	var playing := anim.playing_now()
	_weapon_node.visible = not playing
	if anim.shown == "bow": # la corde suit la main qui bande
		_weapon_node.mesh = LootView.weapon_mesh("bow", anim.string_pull())
	_lute.visible = playing
	if playing:
		_lute.mesh = LootView.weapon_mesh(anim.shown)
		_lute.transform = anim.lute_transform()
	if not is_nan(p.legs):
		_legs[0].rotation.x = p.legs
		_legs[1].rotation.x = p.legs
		_knees[0].rotation.x = -float(CombatAnim.GAIT.roll_knee)
		_knees[1].rotation.x = -float(CombatAnim.GAIT.roll_knee)
	_breathe(delta, run)
	var stowed := anim.back_weapon()
	if stowed != _back_weapon:
		_back_weapon = stowed
		_back.mesh = LootView.weapon_mesh(stowed) if stowed != "" else null
	if stowed != "":
		_back.transform = anim.back_transform()
	_nock.visible = anim.nocked()
	if _nock.visible:
		_nock.transform = anim.nock_transform()
	if _shield_level > 0:
		_shield.transform = _arms[0].transform.affine_inverse() * (p.shield as Transform3D)
	if anim.rolling():
		# La vue porte déjà l'orientation : on la retire de la rotation d'ensemble.
		_rig.transform = Transform3D(Basis(Vector3.UP, -rotation.y)) * anim.roll_transform(rotation.y)
	else:
		_rig.rotation = Vector3(p.lean - float(CombatAnim.GAIT.lean) * run * run, p.twist, 0)
		_rig.position = Vector3(0, _saddle - Rules.CROUCH_DROP * _crouch_k - CombatAnim.stride_dip(_phase, run)
				- float(CombatAnim.GAIT.land_dip) * land, 0.0 if _saddle > 0.0 else -(p.lunge + p.step))
	if _kick != "":
		_kick_time += delta
		if not anim.rolling():
			var back := HitFeel.recoil(_kick, _kick_heft, _kick_away, _kick_time)
			_rig.rotation += back.tilt
			_rig.position += back.offset
		if _kick_time >= float(HitFeel.FEEL[_kick].seconds):
			_kick = ""
	var trail := anim.swoosh()
	_swoosh.visible = trail.visible
	_swoosh.transform = Transform3D(Basis(Vector3.UP, anim.bend), Vector3.FORWARD * p.step) \
			if _saddle <= 0.0 else Transform3D(Basis.IDENTITY, Vector3.UP * _saddle)
	if trail.visible:
		_swoosh.mesh = trail_mesh(anim.attack_weapon, trail.frame)
	if _spark_time >= 0.0:
		_spark_time += delta
		var length := 0.32 if _spark_parry else 0.22
		var k := _spark_time / length
		_sparks.scale = Vector3.ONE * lerpf(0.5, 1.25, sqrt(minf(k, 1.0)))
		_sparks.visible = k < 1.0
		if k >= 1.0:
			_spark_time = -1.0
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			for m in _meshes:
				m.material_overlay = null


## Les épaules tournent avec la foulée ; à l'arrêt, la tête et les bras montent avec le souffle.
func _breathe(delta: float, run: float) -> void:
	_breath += delta * float(CombatAnim.GAIT.breath_speed)
	var calm := 1.0 - minf(run * 3.0, 1.0)
	var air := sin(_breath) * calm
	var sway := sin(_phase) * float(CombatAnim.GAIT.sway) * run
	_torso.rotation.y = sway
	_badge.rotation.y = sway
	_head.position.y = float(CombatAnim.GAIT.breath_rise) * air
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		_arms[i].position = Vector3(side * 0.37, 1.38 + float(CombatAnim.GAIT.breath_rise) * air, -side * sway * 0.2)
	# Une main libre s'écarte à peine du corps en respirant.
	_arms[0].rotation.z -= float(CombatAnim.GAIT.breath_arm) * (0.5 + 0.5 * air) * calm


func _animate_death(delta: float) -> void:
	_dead_time += delta
	var k := minf(_dead_time / 0.6, 1.0)
	_rig.rotation = Vector3(k * k * PI * 0.5, 0, 0) # bascule sur le dos
	_rig.position = Vector3(0, 0.18 * k, 0)
	_arms[0].rotation = Vector3(2.4 * k, 0, -0.5 * k)
	_arms[1].rotation = Vector3(2.0 * k, 0, 0.6 * k)
	_legs[0].rotation.x = 0.15 * k
	_legs[1].rotation.x = -0.1 * k
	var sink := _dead_time - (DEATH_SECONDS - 1.0)
	if sink > 0.0:
		_rig.position.y -= sink * 0.6
	if _dead_time >= DEATH_SECONDS:
		queue_free()


# --- Construction ------------------------------------------------------------

func _build() -> void:
	_rig = Node3D.new()
	add_child(_rig)
	_torso = _part(_rig, Vector3.ZERO)
	_head = _part(_rig, Vector3.ZERO)
	for side: float in [-1.0, 1.0]:
		var leg := Node3D.new()
		leg.position = Vector3(side * 0.14, 0.82, 0)
		_rig.add_child(leg)
		_part(leg, Vector3.ZERO).mesh = _thigh_mesh()
		var knee := Node3D.new()
		knee.position.y = -0.41
		leg.add_child(knee)
		_part(knee, Vector3.ZERO).mesh = _shin_mesh()
		_greaves.append(_part(knee, Vector3.ZERO))
		_boots.append(_part(knee, Vector3.ZERO))
		_knees.append(knee)
		_legs.append(leg)
		var arm := Node3D.new()
		arm.position = Vector3(side * 0.37, 1.38, 0)
		_rig.add_child(arm)
		var sleeve := _part(arm, Vector3.ZERO)
		sleeve.mesh = _arm_mesh(_tunic, _trim)
		_sleeves.append(sleeve)
		_bracers.append(_part(arm, Vector3.ZERO))
		_arms.append(arm)
	_hand = Node3D.new()
	_hand.position = Vector3(0, -0.52, 0)
	_arms[1].add_child(_hand)
	_weapon_node = _part(_hand, Vector3.ZERO)
	_fist = _part(_hand, Vector3.ZERO)
	_fist.mesh = LootView.fist_mesh(SKIN)
	_lute = _part(_rig, Vector3.ZERO)
	_lute.visible = false
	_shield = _part(_arms[0], Vector3.ZERO)
	_shield.visible = false
	_shield_badge = _part(_shield, Vector3(0, 0, -0.06))
	_badge = _part(_rig, Vector3.ZERO)
	_back = _part(_rig, Vector3.ZERO)
	_nock = _part(_rig, Vector3.ZERO)
	_nock.mesh = LootView.arrow_mesh("bow")
	_nock.visible = false
	_sparks = MeshInstance3D.new()
	_sparks.position = Vector3(-0.05, 1.3, -0.66)
	_sparks.visible = false
	_sparks.visibility_range_end = DETAIL
	_sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_sparks)
	_swoosh = MeshInstance3D.new()
	_swoosh.visible = false
	_swoosh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_swoosh)
	_far = MeshInstance3D.new()
	_far.visibility_range_begin = DETAIL
	add_child(_far)
	_body = StaticBody3D.new()
	_body.collision_layer = AIM_LAYER
	_body.collision_mask = 0
	_capsule_node = CollisionShape3D.new()
	_capsule = CapsuleShape3D.new()
	_capsule.radius = 0.4
	_capsule.height = 1.85
	_capsule_node.shape = _capsule
	_capsule_node.position.y = 0.92
	_body.add_child(_capsule_node)
	add_child(_body)


func _part(parent: Node3D, pos: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.position = pos
	node.visibility_range_end = DETAIL
	parent.add_child(node)
	_meshes.append(node)
	return node


func _set_shield(level: int) -> void:
	anim.shield = level
	if level == _shield_level:
		return
	_shield_level = level
	_shield.visible = level > 0
	if level > 0:
		_shield.mesh = LootView.shield_mesh(level)


func _set_weapon(value: String) -> void:
	if value == weapon:
		return
	weapon = value
	_weapon_node.mesh = LootView.weapon_mesh(value)
	_fist.basis = CombatAnim.fist_basis(value)


func _set_armor(level: int) -> void:
	armor = level
	_torso.mesh = _torso_mesh(_tunic, level, _trim, _pattern)
	_head.mesh = _head_mesh(_tunic, level, _trim)
	_far.mesh = _far_mesh(_tunic, level, _trim, _pattern, boots)
	_badge.mesh = CosmeticMesh.badges(_crest, level > 0)
	_shield_badge.mesh = CosmeticMesh.badge(_crest, Vector2(0.14, 0.17), true)
	_set_limb_armor(level)


func _set_boots(level: int) -> void:
	boots = level
	for node in _boots:
		node.mesh = BootsView.mesh(level, LootView.material())
	_set_armor(maxi(armor, 0)) # la silhouette lointaine les porte aussi


func _set_limb_armor(level: int) -> void:
	for i in 2:
		_bracers[i].mesh = ArmorView.mesh("arm", level, _tunic)
		_greaves[i].mesh = ArmorView.mesh("shin", level, _tunic)


static func _keep(key: String, mb: MeshBuilder) -> ArrayMesh:
	_cache[key] = mb.mesh(LootView.material())
	return _cache[key]


static func _add_torso(mb: MeshBuilder, tunic: Color, level: int, trim := tunic, pattern := "uni") -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.torso(mb, tunic)
	if level <= 0:
		CosmeticMesh.pattern(mb, pattern, trim, 0.93, 1.45)
	ArmorView.add(mb, id, "torso", level, tunic, 0.37)


static func _add_head(mb: MeshBuilder, tunic: Color, level: int, trim := tunic) -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.face(mb)
	if level >= 2:
		# Casque de métal avec cimier à la couleur du combattant.
		ArmorView.add(mb, id, "head", level, tunic)
		return
	if level == 1:
		ArmorView.add(mb, id, "head", level, tunic)
	else:
		BodyMesh.hair(mb)
	# Bonnet pointu à la couleur du combattant : se repère de loin.
	mb.cone(id, Vector3(0, 1.72 if level <= 0 else 1.89, 0.02), 0.23 if level <= 0 else 0.11,
			0.0, 0.28 if level <= 0 else 0.17, 6, tunic.darkened(0.1))
	if level <= 0 and trim != tunic: # bande au bord du bonnet
		mb.cone(id, Vector3(0, 1.715, 0.02), 0.245, 0.205, 0.05, 6, trim)


static func _add_limb(mb: MeshBuilder, xf: Transform3D, tunic: Color, trim := tunic) -> void:
	BodyMesh.arm(mb, xf, tunic)
	if trim != tunic: # poignet
		BodyMesh.cuff(mb, xf, trim)


static func _add_leg(mb: MeshBuilder, xf: Transform3D) -> void:
	BodyMesh.thigh(mb, xf, CLOTH)
	BodyMesh.shin(mb, xf * Transform3D(Basis.IDENTITY, Vector3(0, -0.41, 0)), CLOTH)


static func _torso_mesh(tunic: Color, level: int, trim: Color, pattern: String) -> ArrayMesh:
	var key := "t%s%d%s%s" % [tunic.to_html(), level, trim.to_html(), pattern]
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	_add_torso(mb, tunic, level, trim, pattern)
	return _keep(key, mb)


static func _head_mesh(tunic: Color, level: int, trim: Color) -> ArrayMesh:
	var key := "h%s%d%s" % [tunic.to_html(), level, trim.to_html()]
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	_add_head(mb, tunic, level, trim)
	return _keep(key, mb)


static func _arm_mesh(tunic: Color, trim: Color) -> ArrayMesh:
	var key := "a" + tunic.to_html() + trim.to_html()
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	_add_limb(mb, Transform3D.IDENTITY, tunic, trim)
	return _keep(key, mb)


## La jambe de _add_leg, coupée au genou pour pouvoir la plier.
static func _thigh_mesh() -> ArrayMesh:
	if _cache.has("thigh"):
		return _cache["thigh"]
	var mb := MeshBuilder.new()
	BodyMesh.thigh(mb, Transform3D.IDENTITY, CLOTH)
	return _keep("thigh", mb)


static func _shin_mesh() -> ArrayMesh:
	if _cache.has("shin"):
		return _cache["shin"]
	var mb := MeshBuilder.new()
	BodyMesh.shin(mb, Transform3D.IDENTITY, CLOTH)
	return _keep("shin", mb)


static func _far_mesh(tunic: Color, level: int, trim: Color, pattern: String, boot := 0) -> ArrayMesh:
	var key := "f%s%d%s%s%d" % [tunic.to_html(), level, trim.to_html(), pattern, boot]
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	_add_torso(mb, tunic, level, trim, pattern)
	_add_head(mb, tunic, level, trim)
	for side: float in [-1.0, 1.0]:
		_add_leg(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.82, 0)))
		BootsView.add(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.14, 0.41, 0)), boot)
		_add_limb(mb, Transform3D(Basis.IDENTITY, Vector3(side * 0.37, 1.38, 0)), tunic, trim)
	return _keep(key, mb)


## Traînée claire d'un coup de mêlée, devant le combattant.
static func _trail_material() -> Material:
	if _cache.has("trail"):
		return _cache["trail"]
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	_cache["trail"] = mat
	return mat


## Traînée d'une arme à une image de la frappe, le long du chemin réel de sa pointe.
static func trail_mesh(of_weapon: String, frame: int) -> ArrayMesh:
	var key := "trail/%s/%d" % [of_weapon, frame]
	if _cache.has(key):
		return _cache[key]
	var length := -LootView.weapon_mesh(of_weapon).get_aabb().position.z
	var points := CombatAnim.trail_points(of_weapon, maxf(length, 0.3), frame)
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _trail_material())
	for n in points.size() - 1:
		var faint := Color(1, 1, 1, 0.7 * n / (points.size() - 1.0))
		var bright := Color(1, 1, 1, 0.7 * (n + 1) / (points.size() - 1.0))
		for corner: Array in [[n, 0], [n, 1], [n + 1, 1], [n, 0], [n + 1, 1], [n + 1, 0]]:
			mesh.surface_set_color(faint if corner[0] == n else bright)
			mesh.surface_add_vertex(points[corner[0]][corner[1]])
	mesh.surface_end()
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0))
	out.surface_set_material(0, _trail_material())
	_cache[key] = out
	return out


static func spark_mesh(parry: bool, broken: bool) -> ArrayMesh:
	var key := "spark%d%d" % [int(parry), int(broken)]
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	var color := Color(1.0, 0.55, 0.15)
	if parry:
		color = Color(1.0, 0.97, 0.55)
	elif broken:
		color = Color(1.0, 0.22, 0.1)
	var count := 14 if parry or broken else 8
	var reach := 0.7 if parry else (0.6 if broken else 0.4)
	for k in count:
		var a := k * TAU / count
		var far := reach * (1.0 if k % 2 == 0 else 0.6)
		var dir := Vector3(cos(a), sin(a), 0.25 * sin(a * 3.0))
		var side := Vector3(-sin(a), cos(a), 0) * (0.05 if parry or broken else 0.035)
		mb.tri(dir * 0.1 + side, dir * far, dir * 0.1 - side, color)
	if parry:
		mb.blob(Vector3.ZERO, Vector3.ONE * 0.13, Color(1, 1, 1))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	_cache[key] = mb.mesh(mat)
	return _cache[key]


static func _flash_material() -> StandardMaterial3D:
	if not _cache.has("flash"):
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color = Color(1.0, 0.25, 0.2, 0.7)
		_cache["flash"] = mat
	return _cache["flash"]
