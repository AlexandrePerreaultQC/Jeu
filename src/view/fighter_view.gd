extends Node3D
## Un autre combattant : silhouette facettée, arme, attaque, coup reçu et mort.

const Wings := preload("res://src/view/powers/wings.gd")
const Smooth := preload("res://src/view/smooth.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const ArmorView := preload("res://src/view/armor_view.gd")
const BootsView := preload("res://src/view/boots_view.gd")
const Rules := preload("res://src/game/rules.gd")
const Riding := preload("res://src/game/riding.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")
const Flash := preload("res://src/view/flash.gd")
const CrownView := preload("res://src/view/crown_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BodyMesh := preload("res://src/view/body_mesh.gd")
const Body := preload("res://src/view/body_parts.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const Gestures := preload("res://src/view/gestures.gd")
const Footing := preload("res://src/view/footing.gd")
const Collapse := preload("res://src/view/collapse.gd")
const CosmeticMesh := preload("res://src/view/cosmetic_mesh.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")

const DETAIL := 120.0     ## au-delà : une seule maille
const AIMED := "fighter"   ## sur le corps visé : le numéro du combattant
const AIM_LAYER := 8      ## couche 4 : visée seulement
const NAME_LAYER := 256   ## couche 9 : un allié, que les flèches traversent mais qu'on peut nommer (aimed_fighter)
const DEATH_SECONDS := 5.0
## Mort : dans son élan, il glisse du chemin fait en « slide » secondes, au plus slide_most (m), et
## s'arrête (stop, par seconde) ; step : pas si le sol y est plus haut ou plus bas que ça (m) ;
## blend : secondes pour quitter la roulade ou la selle ; long : demi-longueur du corps couché (m) ;
## sink : à la fin, il s'enfonce (m/s).
## eyes, room : il garde cette place (m) devant un mur vu à cette hauteur (m) ;
## off : ses pieds sont en l'air quand le sol est plus bas que ça (m) ; climb : il ne monte pas plus vite
## (m/s) ; limp : il y mollit tant de secondes, et ne s'effondre qu'en touchant le sol.
const DEAD := {"slide": 0.16, "slide_most": 1.1, "stop": 5.0, "step": 0.35, "blend": 0.15, "long": 0.6, "sink": 0.6,
		"eyes": 0.6, "room": 0.7, "off": 0.1, "climb": 5.0, "limp": 0.25}
const SNAP_DISTANCE := 8.0
## Grand saut vu de loin : le serveur le compte comme s'il finissait à plat, mais sur un toit ou
## une butte il s'est reposé avant. À plus de « below » m sous le plus haut, il devrait tomber
## vite : s'il descend de moins de « slow » fois ça, quelque chose le porte. À « level » m près, il
## était déjà posé à la nouvelle d'avant. still : nouvelles de suite sans bouger pour le croire
## posé ; again : part de l'élan du saut à laquelle on voit qu'il ressaute.
const LANDED := {"below": 0.3, "slow": 0.3, "level": 0.05, "still": 2, "again": 0.3}
## Plus loin, la pose est refaite moins souvent : [distance (m), images par pose]. Au-delà de
## DETAIL, seule la maille lointaine se voit : aucune pose.
const POSE_RATES: Array = [[60.0, 4], [30.0, 3], [12.0, 2]]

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

var seat_of := Callable() ## donne ce que fait sa selle (creatures_view.gd, seat_of)
var _saddle := 0.0        ## hauteur de la selle, 0 à pied
var _sit_as := ""         ## assis sur une charrette : "driver", "passenger" ou ""
var carried := Callable() ## sa place de passager telle qu'on la voit : {pos, heading}, {} sinon
var _mount_heading := 0.0 ## où regarde la monture : les jambes du cavalier la suivent
var _tunic := Color.WHITE
var _trim := Color.WHITE  ## parements ; la couleur de la tunique : aucun
var _pattern := "uni"
var _crest := "aucun"
var _look := ""           ## dernière apparence appliquée (cosmetics.gd)
var _ally := false
var _colors := {}         ## couleurs du corps (body_parts.gd)
var _person := {}         ## apparence complète ; vide pour les habitants
var _whole := ""          ## son corps d'une seule pièce (body_rig.gd, whole), ou rien : il s'habille
var _rig: BodyRig
var _torso: MeshInstance3D
var _head: MeshInstance3D
var _far: MeshInstance3D
var _hand: Node3D
var _weapon_node: MeshInstance3D
var _butt := 0.0 ## m : de la main au talon de l'arme
var _lute: MeshInstance3D  ## l'instrument tenu à deux mains pendant qu'il joue
var _swoosh: MeshInstance3D
var _body: StaticBody3D
var _meshes: Array[MeshInstance3D] = []
## Les nouvelles reçues : { t, pos, heading, leap : le serveur compte un grand saut, aloft : il est
## vraiment en l'air, top : le plus haut de ce saut (m), still : reçues de suite sans bouger }.
var _samples: Array[Dictionary] = []
var _news := {}           ## la dernière, telle que reçue : elle sert à plusieurs images
var _clock := 0.0
var _speed := 0.0
var _motion := BodyMotion.new()
var _pose := BodyPose.new()
var _last_pos := Vector3.ZERO
var _last_turn := 0.0
var _way := Vector3.FORWARD ## direction de la marche, dans le monde
var _climb := 0.0         ## vitesse verticale (m/s, > 0 en montant)
var _leaping := false     ## en plein grand saut, là où on le montre
var _trod := Vector4(INF, INF, INF, INF) ## où le relief a été lu
var _slope := Vector3.ZERO ## … et ce qu'il valait (footing.gd, under)
var _wait := 0            ## images avant la prochaine pose
var _owed := 0.0          ## temps écoulé depuis la dernière
var _capsule: CapsuleShape3D
var _capsule_node: CollisionShape3D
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
var _dead_high := 0.0     ## … à quelle hauteur il se tenait (m)
var _dead_drop := 0.0     ## … ce qu'il lui reste à tomber (m)
var _dead_climb := 0.0    ## … à quelle vitesse il montait (m/s)
var _dead_air := 0.0      ## … et dans combien de temps il touche le sol (s)
var _posed := false       ## il a déjà pris une pose
var _abed := false        ## tué couché : il ne tombe pas
var _dead_from := Transform3D.IDENTITY ## où en était son corps
var _dead_slide := Vector3.ZERO ## jusqu'où son élan le porte
var _dead_tilt := Basis.IDENTITY ## la pente où il se couche
var _collapse := Collapse.new()
var _odd := 0             ## son numéro : tous ne tombent pas du même côté
var _ally_mark: Label3D
var _wings: Wings
var _crown: CrownView


## info : {id, pos, heading, speed, weapon, armor, human} ; « look » (texte, cosmetics.gd),
## « ally » (bool), « tunic » (Color, sans apparence) et « model » (un corps d'une seule pièce, qui ne
## s'habille pas) facultatifs.
func setup(info: Dictionary) -> void:
	var outfits: Array = Cosmetics.OUTFITS.keys()
	_tunic = info.get("tunic", Cosmetics.OUTFITS[outfits[int(info.get("id", 0)) % outfits.size()]].tunic)
	_trim = _tunic
	_colors = {"tunic": _tunic, "hood": _tunic}
	_whole = info.get("model", "")
	if info.has("look") and _whole == "":
		_read_look(info.look, info.get("ally", false))
	armor = -1
	boots = 0
	weapon = ""
	_build()
	position = info.get("pos", Vector3.ZERO)
	_last_pos = position
	_odd = info.get("id", 0)
	_motion.start(float(_odd))
	rotation.y = info.get("heading", 0.0)
	_samples = [{"t": _clock, "pos": position, "heading": rotation.y, "leap": false, "aloft": false, "top": position.y, "still": 0}]
	apply(info)


func _set_wings(open: bool) -> void:
	if open and _wings == null:
		_wings = Wings.new()
		_wings.position = Vector3(0.0, 1.35, 0.22)
		add_child(_wings)
	if _wings != null:
		_wings.visible = open and not dying


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.get("speed", 0.0)
	_set_crouched(info.get("crouch", false))
	anim.equip(info.get("weapon", "fists"))
	anim.guard = info.get("guard", false)
	anim.stagger = info.get("stagger", false)
	var draw: float = info.get("draw", -1.0)
	anim.draw = Rules.draw_shown(draw) if draw >= 0.0 else -1.0
	anim.stowed = info.get("stowed", "")
	anim.charge = info.get("charge", -1.0)
	anim.playing = info.has("air")
	anim.powers.casting = info.get("cast", false)
	anim.powers.praying = info.get("channel", false)
	_set_shield(info.get("shield", 0))
	var seat_kind: String = info.get("aboard", "")
	var stats := Riding.stats(seat_kind if seat_kind != "" else info.get("mount", ""))
	_sit_as = "passenger" if seat_kind != "" else stats.get("sit", "")
	_sit(stats.get("saddle", 0.0))
	_mount_heading = info.get("mount_heading", info.get("heading", 0.0))
	set_crowned(info.get("crown", false))
	_set_wings(info.get("gliding", false))
	_set_weapon(anim.shown)
	var level: int = info.get("armor", 0)
	if level != armor:
		_set_armor(level)
	if int(info.get("boots", 0)) != boots:
		_set_boots(info.get("boots", 0))
	var pos: Vector3 = info.get("pos", position)
	var heading: float = info.get("heading", rotation.y)
	var last: Dictionary = _samples[-1]
	var now := _clock - float(info.get("late", 0.0)) # l'heure où cette nouvelle aurait dû arriver
	var next := {"t": maxf(Smooth.stamp(now), last.t), "pos": pos, "heading": heading, "leap": info.get("leap", false), "still": 0}
	var fresh := not is_same(info, _news)
	_news = info
	if pos == last.pos and heading == last.heading:
		if fresh:
			last.leap = next.leap
			last.still += 1 # une seule fois : sa nouvelle place est peut-être en retard
			last.aloft = last.aloft and last.leap and last.still < int(LANDED.still)
		return
	_read_leap(last, next)
	if pos.distance_to(last.pos) > SNAP_DISTANCE:
		position = pos
		rotation.y = heading
		_samples.clear()
	elif now - float(last.t) > delay:
		# Après une pause, on repart de l'ancienne place au lieu de glisser lentement ; en l'air,
		# personne ne fait de pause : une nouvelle s'est perdue, il repart d'où on le voit.
		var pause := last.duplicate()
		pause.t = now - (delay if last.aloft else minf(delay, 0.1))
		_samples.append(pause)
	_samples.append(next)


## Est-il vraiment en l'air en arrivant à « next » ? Voir LANDED.
func _read_leap(last: Dictionary, next: Dictionary) -> void:
	var span := maxf(float(next.t) - float(last.t), 0.01)
	var from: float = last.pos.y
	var down: float = from - float(next.pos.y)
	next.top = maxf(last.top if last.aloft else from, next.pos.y)
	if not next.leap or not last.leap:
		next.aloft = next.leap
		# Le saut est fini et il n'a pas bougé en hauteur : il était déjà reçu à la nouvelle d'avant.
		if last.leap and absf(down) < float(LANDED.level):
			last.aloft = false
	elif last.aloft:
		var below: float = last.top - from
		next.aloft = below < float(LANDED.below) \
				or down > float(LANDED.slow) * sqrt(2.0 * float(Rules.JUMP.gravity) * below) * span
		if not next.aloft and down < float(LANDED.level):
			last.aloft = false
	else:
		next.aloft = -down > float(LANDED.again) * Rules.jump_up() * span


## Change la tenue et le blason. L'allié porte la sienne : seul le signe rose au-dessus
## de sa tête (mark_ally) le désigne.
func set_look(code: String, ally := false) -> void:
	if _whole != "" or (code == _look and ally == _ally):
		return
	_read_look(code, ally)
	_rig.set_person(_person)
	_rig.dress(_colors, _pattern, _crest)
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
	_person = look
	_colors = Body.look_colors(look)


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


## Porte la couronne (crown.gd) : elle suit la tête, accroupi ou en selle.
func set_crowned(value: bool) -> void:
	if value and _crown == null:
		_crown = CrownView.new()
		_crown.position = Vector3.UP * CrownView.HEIGHT - Body.NECK
		_rig.neck.add_child(_crown)
	if _crown != null:
		_crown.visible = value


func crowned() -> bool:
	return _crown != null and _crown.visible


## Le numéro que donne ce corps à qui le vise (player.gd, aimed_fighter).
func answer_to(id: int) -> void:
	_body.set_meta(AIMED, id)


## Coéquipier : un signe au-dessus de la tête, visible à travers le décor, et pas de
## corps pour la visée (les flèches le traversent).
func mark_ally(color: Color) -> void:
	_body.collision_layer = NAME_LAYER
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


func play_dash(dir: Vector3) -> void:
	if not dying:
		anim.powers.play_dash(Basis(Vector3.UP, -rotation.y) * dir)


## Le corps et ses os, pour ce qui s'y accroche (pouvoirs).
func rig() -> BodyRig:
	return _rig


## « kind » : clé de HitFeel.FEEL ; « from » : place du frappeur (INF : coup de face).
func play_hurt(kind := "hit", from := Vector3.INF, heft := 1.0) -> void:
	if dying:
		return
	kick(kind, from, heft)
	_hurt = 0.18
	Flash.light(_meshes, true)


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


## Prend la place de mon personnage, qui vient de mourir (match_view.gd) : son corps dans le monde, sa
## pose, sa vitesse (m/s) et d'où vient le coup (INF : on ne sait pas).
func stand_in(body: Transform3D, pose: BodyPose, velocity: Vector3, from: Vector3) -> void:
	_animate(0.0)
	_rig.transform = global_transform.affine_inverse() * body
	_pose.copy(pose)
	_rig.pose(_pose)
	var flat := Vector3(velocity.x, 0, velocity.z)
	_way = flat.normalized()
	_speed = flat.length()
	_climb = velocity.y
	kick("hit", from)


## Tombe, reste au sol un moment, s'enfonce puis se supprime.
func play_death() -> void:
	if dying:
		return
	if not _posed: # tué avant sa première image
		_animate(0.0)
	if _pose.ride:
		_rig.read_legs(_pose)
	dying = true
	_dead_time = 0.0
	_dead_from = _rig.transform
	_dead_high = _saddle
	var above := position.y - Footing.landing(self) if is_inside_tree() else 0.0
	_dead_drop = _saddle + above / scale.y
	_dead_climb = minf(_climb / scale.y, float(DEAD.climb)) if _dead_drop - _saddle > float(DEAD.off) else 0.0
	var gravity := float(Rules.JUMP.gravity)
	_dead_air = (_dead_climb + sqrt(_dead_climb * _dead_climb + 2.0 * gravity * _dead_drop)) / gravity
	set_crowned(false) # elle a changé de tête
	anim.stop()
	_swoosh.visible = false
	_sparks.visible = false
	var going := Basis(Vector3.UP, -rotation.y) * _way * _speed
	var way := Collapse.pick(_kick_away, going)
	_collapse.start(way, _pose, _kick_away.x < 0.0 if way == "side" else _odd % 2 == 0, Collapse.thickness(_rig, way),
			_dead_drop > float(DEAD.off))
	_dead_slide = _dead_run(going)
	var slope := Footing.under(self, float(DEAD.long), float(DEAD.long), 0.0, above)
	_dead_tilt = Basis(Quaternion(Vector3.UP, Vector3(-slope.x, 1.0, -slope.y).normalized()))
	_body.collision_layer = 0
	Flash.light(_meshes, false)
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
	_owed += delta
	_wait -= 1
	if _wait <= 0:
		_wait = _pose_rate()
		_animate(_owed)
		_owed = 0.0


## Une pose toutes les combien d'images, selon la distance à la caméra.
func _pose_rate() -> int:
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera == null or _kick != "":
		return 1
	var far := camera.global_position.distance_to(global_position)
	for step: Array in POSE_RATES:
		if far > float(step[0]):
			return step[1]
	return 1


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
	_leaping = b.aloft or (a.aloft and t < float(b.t)) # il quitte et retrouve le sol entre deux nouvelles
	# Volte-face rapide mais continue, à la même allure que la mienne.
	var facing := lerp_angle(a.heading, b.heading, k)
	# Passager : posé sur la charrette telle qu'on la dessine. Assis au repos, on fait face à la route.
	var seat: Dictionary = carried.call() if _sit_as == "passenger" and carried.is_valid() else {}
	if not seat.is_empty():
		position = seat.pos
	if _sit_as != "" and not anim.on_guard() and anim.draw < 0.0:
		facing = seat.get("heading", _mount_heading + (PI if _sit_as == "passenger" else 0.0))
	rotation.y = Smooth.turn(rotation.y, facing, delta)


## Comment il se déplace, d'après ce qu'on voit de lui : direction, virage, chute.
func _read_motion(delta: float) -> Dictionary:
	var moved := position - _last_pos
	_last_pos = position
	# Au-delà de dix fois le seuil, c'est un déplacement d'un coup, pas une chute.
	_climb = moved.y / delta if absf(moved.y) < float(BodyMotion.LAND.fall) * 10.0 * delta else 0.0
	var flat := Vector3(moved.x, 0, moved.z)
	if flat.length() > 0.2 * delta:
		_way = flat.normalized()
	var turn := angle_difference(_last_turn, _facing()) / delta
	_last_turn = _facing()
	_motion.seat = seat_of.call() if _saddle > 0.0 and seat_of.is_valid() else {}
	var size := scale.y # un petit corps fait plus de pas pour le même chemin, un grand moins
	return {"velocity": Basis(Vector3.UP, -rotation.y) * _way * _speed / size, "turn": turn,
			"airborne": absf(_climb) > float(BodyMotion.AIR.speed), "fall": -_climb,
			"crouched": crouched, "mounted": _saddle > 0.0,
			"leaping": _leaping, "depth": Footing.depth(position) / size, "slope": _slope_here() / Vector3(1, 1, size),
			"saddle_twist": wrapf(_mount_heading - rotation.y, -PI, PI), "seated": _sit_as}


## Son cap tel qu'on le voit (resident_view.gd y ajoute le regard).
func _facing() -> float:
	return rotation.y


## Le relief sous ses pieds, relu seulement quand il a bougé ou tourné.
func _slope_here() -> Vector3:
	if Footing.stale(_trod, position, _facing()):
		_trod = Vector4(position.x, position.y, position.z, _facing())
		_slope = Footing.under(self, Footing.PERSON.long, Footing.PERSON.wide, _facing() - rotation.y)
	return _slope


func _animate(delta: float) -> void:
	_posed = true
	_set_weapon(anim.shown)
	if delta > 0.0:
		_motion.want_ready = anim.on_guard()
		_motion.advance(delta, _read_motion(delta))
	anim.advance(0.0 if _freeze > 0.0 else delta)
	anim.rest_seated(_sit_as)
	_freeze = maxf(_freeze - delta, 0.0)
	_set_weapon(anim.shown)
	if _kick != "":
		_kick_time += delta
		var back := HitFeel.recoil(_kick, _kick_heft, _kick_away, _kick_time)
		anim.kick(back.tilt, back.offset)
		if _kick_time >= float(HitFeel.FEEL[_kick].seconds):
			_kick = ""
	_motion.fill(_pose)
	anim.apply(_pose, _motion)
	if stands(weapon):
		_motion.plant(_pose, _butt)
	_settle(delta)
	_rig.pose(_pose)
	var playing := anim.playing_now()
	_weapon_node.visible = not playing and not anim.put_away
	if anim.shown == "bow": # la corde suit la main qui bande
		_weapon_node.mesh = _weapon_mesh("bow", anim.string_pull())
	_lute.visible = playing
	if playing:
		_lute.mesh = _weapon_mesh(anim.shown)
		_lute.transform = anim.lute_transform()
	var stowed := anim.back_weapon()
	if stowed != _back_weapon:
		_back_weapon = stowed
		_back.mesh = _weapon_mesh(stowed) if stowed != "" else null
	if stowed != "":
		_back.transform = anim.back_transform()
	_nock.visible = anim.nocked()
	if _nock.visible:
		_nock.transform = anim.nock_transform()
	if _shield_level > 0:
		_shield.transform = anim.shield_transform(_rig)
	if anim.rolling():
		# La vue porte déjà l'orientation : on la retire de la rotation d'ensemble.
		_rig.transform = Transform3D(Basis(Vector3.UP, -rotation.y)) * anim.roll_transform(rotation.y)
	else:
		_rig.transform = Transform3D(Basis.IDENTITY, Vector3(0, _saddle, 0.0 if _saddle > 0.0 else -anim.advanced))
	var trail := anim.swoosh()
	_swoosh.visible = trail.visible
	_swoosh.transform = anim.trail_place(_saddle)
	if trail.visible:
		_swoosh.mesh = trail_mesh(anim.attack_weapon, trail.frame, anim.variant, _saddle > 0.0)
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
			Flash.light(_meshes, false)


## Ce qui s'ajoute à la pose avant qu'elle n'atteigne les os (resident_view.gd).
func _settle(_delta: float) -> void:
	pass


## Il s'effondre (collapse.gd) dans son élan, retombe s'il était en l'air, et se couche sur la pente.
func _animate_death(delta: float) -> void:
	_dead_time += delta
	var sink := _sunk()
	if _dead_time >= DEATH_SECONDS:
		queue_free()
	if _abed:
		_rig.position.y = _dead_from.origin.y - sink
		return
	# Tué en l'air, il y reste mou, et ne s'effondre qu'en touchant le sol.
	var limp := minf(_dead_air, float(DEAD.limp))
	var since := minf(_dead_time, limp) if _dead_time < _dead_air else _dead_time - _dead_air + limp
	if since - delta < Collapse.SECONDS:
		_collapse.fill(_pose, since)
		_rig.pose(_pose)
	var lying := _collapse.down(since)
	var slid := _dead_foot().lerp(_dead_slide, 1.0 - exp(-_dead_time * float(DEAD.stop)))
	var high := maxf(_dead_climb * _dead_time - 0.5 * float(Rules.JUMP.gravity) * _dead_time * _dead_time, -_dead_drop)
	var place := Transform3D(Basis.IDENTITY.slerp(_dead_tilt, lying), slid + Vector3(0, _dead_high, 0))
	_rig.transform = _dead_from.interpolate_with(place, smoothstep(0.0, float(DEAD.blend), _dead_time)) \
			.translated(Vector3.UP * (high - sink))
	_far.transform = Transform3D(Basis(Vector3.RIGHT, Collapse.LYING * lying).scaled_local(Vector3(1, _far.scale.y, 1)),
			_rig.position + Vector3(0, 0.2 * lying, 0))


## De combien il s'est déjà enfoncé, à la fin (m).
func _sunk() -> float:
	return maxf(_dead_time - (DEATH_SECONDS - 1.0), 0.0) * float(DEAD.sink)


## Où le coup l'a pris : en plein coup ou en pleine roulade, son corps n'est pas tout à fait à sa place.
func _dead_foot() -> Vector3:
	var at := _dead_from * CombatAnim.BALL - CombatAnim.BALL # en boule, il tourne autour de ce point
	return Vector3(at.x, 0, at.z)


## Où il s'arrête de glisser dans son élan (vu de lui) : pas à travers un mur, ni au-dessus d'un trou.
func _dead_run(going: Vector3) -> Vector3:
	if not is_inside_tree():
		return _dead_foot()
	var foot := global_basis * _dead_foot()
	var run := global_basis * (going * float(DEAD.slide)).limit_length(float(DEAD.slide_most))
	if run.length() > 0.05:
		var from := global_position + foot + Vector3.UP * float(DEAD.eyes)
		var ray := PhysicsRayQueryParameters3D.create(from, from + run + run.normalized() * float(DEAD.room), Footing.FLOORS)
		var hit := get_world_3d().direct_space_state.intersect_ray(ray)
		if not hit.is_empty():
			run = run.limit_length(maxf(from.distance_to(hit.position) - float(DEAD.room), 0.0))
	var here := Footing.landing(self)
	for to: Vector3 in [foot + run, foot]:
		var bed := Footing.landing(self, to) - here
		if absf(bed) <= float(DEAD.step):
			return global_basis.inverse() * (to + Vector3.UP * bed)
	return Vector3.ZERO


# --- Construction ------------------------------------------------------------

func _build() -> void:
	_rig = BodyRig.new()
	add_child(_rig)
	_rig.build(_kit(), DETAIL)
	if not _person.is_empty():
		_rig.set_person(_person)
	_rig.dress(_colors, _pattern, _crest)
	_meshes.append_array(_rig.meshes)
	_torso = _rig.torso
	_head = _rig.head
	_hand = _rig.hand
	_weapon_node = _part(_hand, Vector3.ZERO)
	_lute = _part(_rig.chest, Vector3.ZERO)
	_lute.visible = false
	_shield = _part(_rig.chest, Vector3.ZERO)
	_shield.visible = false
	_back = _part(_rig.chest, Vector3.ZERO)
	_nock = _part(_rig.chest, Vector3.ZERO)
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


## Ce que porte cette personne sous son armure (BodyRig).
func _kit() -> Dictionary:
	return BodyRig.TRAVELLER if _whole == "" else BodyRig.whole(_whole)


func _part(parent: Node3D, pos: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.position = pos
	node.visibility_range_end = DETAIL
	node.layers |= BreedLooks.BODIES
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
		_shield.mesh = CosmeticMesh.shield(level, _crest)


func _set_weapon(value: String) -> void:
	if value == weapon:
		return
	weapon = value
	_weapon_node.mesh = _weapon_mesh(value)
	_butt = butt_of(_weapon_node.mesh)


## Vrai pour une arme portée debout, talon au sol (« planted » dans CARRY) : une lance, une hallebarde.
static func stands(value: String) -> bool:
	return Gestures.CARRY.get(value, {}).get("planted", false)


## Ce qu'une arme a sous la main, jusqu'à son talon (m).
static func butt_of(mesh: Mesh) -> float:
	return mesh.get_aabb().end.z if mesh != null else 0.0


## L'arme telle que cette personne la tient ; pull : de combien la corde d'un arc est tirée (m).
func _weapon_mesh(value: String, pull := 0.0) -> ArrayMesh:
	return LootView.weapon_mesh(value, pull)


func _set_armor(level: int) -> void:
	armor = level
	_rig.wear(level, boots)
	anim.back_z = _rig.back_z
	_far.mesh = _far_mesh(_tunic, level, _trim, _pattern, boots, _person)
	if _shield_level > 0:
		_shield.mesh = CosmeticMesh.shield(_shield_level, _crest)


func _set_boots(level: int) -> void:
	boots = level
	_set_armor(maxi(armor, 0)) # la silhouette lointaine les porte aussi


static func _keep(key: String, mb: MeshBuilder) -> ArrayMesh:
	_cache[key] = mb.mesh(LootView.material())
	return _cache[key]


static func _add_torso(mb: MeshBuilder, tunic: Color, level: int, trim := tunic, pattern := "uni") -> void:
	var id := Transform3D.IDENTITY
	BodyMesh.torso(mb, tunic)
	if level <= 0:
		CosmeticMesh.pattern(mb, pattern, trim, 0.93, 1.45)
	ArmorView.add(mb, id, "torso", level, 0.37)


static func _add_head(mb: MeshBuilder, tunic: Color, level: int, trim := tunic, person := {}) -> void:
	var id := Transform3D.IDENTITY
	var skin := BodyMesh.SKIN
	var hair := BodyMesh.HAIR
	var bald := false
	var hooded := true
	if not person.is_empty():
		skin = Cosmetics.skin_color(person)
		hair = Cosmetics.HAIR_COLORS[person.hair_color].color
		bald = Cosmetics.HAIRSTYLES[person.hair].get("bald", false)
		hooded = Cosmetics.HEADS[person.head].has("make")
	BodyMesh.face(mb, skin, hair)
	if level > 0:
		ArmorView.add(mb, id, "head", level)
		return
	if not bald:
		BodyMesh.hair(mb, hair)
	if not hooded:
		return
	# Le capuchon, sa pointe vers la nuque, et sa pèlerine bordée.
	var hood: Color = tunic if person.is_empty() else Body.look_colors(person).hood
	mb.cone(id, Vector3(0, 1.48, 0.085), 0.185, 0.20, 0.24, 8, hood)
	mb.cone(id, Vector3(0, 1.72, 0.085), 0.20, 0.09, 0.13, 8, hood)
	mb.cone(id, Vector3(0, 1.36, 0.0), 0.40, 0.16, 0.13, 8, hood)
	mb.cone(id, Vector3(0, 1.335, 0.0), 0.405, 0.40, 0.03, 8, trim)


static func _add_limb(mb: MeshBuilder, xf: Transform3D, tunic: Color, trim := tunic) -> void:
	BodyMesh.arm(mb, xf, tunic)
	if trim != tunic: # poignet
		BodyMesh.cuff(mb, xf, trim)


static func _add_leg(mb: MeshBuilder, xf: Transform3D) -> void:
	BodyMesh.thigh(mb, xf, CLOTH)
	BodyMesh.shin(mb, xf * Transform3D(Basis.IDENTITY, Vector3(0, -0.41, 0)), CLOTH)


## Silhouette du lointain, au-delà de DETAIL.
static func _far_mesh(tunic: Color, level: int, trim: Color, pattern: String, boot := 0,
		person := {}) -> ArrayMesh:
	var head := "" if person.is_empty() else "%s%s%s%s%s%s" % [person.people, person.skin, person.hair_color, Body.look_colors(person).hood.to_html(),
			Cosmetics.HAIRSTYLES[person.hair].has("bald"), Cosmetics.HEADS[person.head].has("make")]
	var key := "f%s%d%s%s%d%s" % [tunic.to_html(), level, trim.to_html(), pattern, boot, head]
	if _cache.has(key):
		return _cache[key]
	var mb := MeshBuilder.new()
	_add_torso(mb, tunic, level, trim, pattern)
	_add_head(mb, tunic, level, trim, person)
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
static func trail_mesh(of_weapon: String, frame: int, variant := 0, riding := false) -> ArrayMesh:
	var key := "trail/%s/%d/%d/%s" % [of_weapon, variant, frame, riding]
	if _cache.has(key):
		return _cache[key]
	var length := -LootView.weapon_mesh(of_weapon).get_aabb().position.z
	var points := CombatAnim.trail_points(of_weapon, maxf(length, 0.3), frame, variant, riding)
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _trail_material())
	for n in points.size() - 1:
		var faint := Color(1, 1, 1, 0.5 * n / (points.size() - 1.0))
		var bright := Color(1, 1, 1, 0.5 * (n + 1) / (points.size() - 1.0))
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
