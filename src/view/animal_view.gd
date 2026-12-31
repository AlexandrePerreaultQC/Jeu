extends Node3D
## Un animal à quatre pattes : son corps en pièces (tronc, tête, pattes à genou et pied) et sa
## place à l'écran. Ses mouvements sont dans beast_motion.gd (docs/animations.md) ; ici, le tronc et
## la tête plient (beast_flex.gd) et les pattes aussi, pour que chaque pied arrive où il doit.
## Les pièces sont celles de sa race (src/creatures/breeds.gd : tools/concepts/ia/betes), dont les
## scripts lisent leurs cotes dans SHAPES : après un changement de forme, les relancer puis graver.gd.

const Smooth := preload("res://src/view/smooth.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Body := preload("res://src/view/body_parts.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Looks := preload("res://src/view/breed_looks.gd")

const SEE := 150.0
const DEATH_SECONDS := 6.0
const SINK := [0.9, 1.7] ## la dernière seconde, le cadavre s'enfonce d'autant : au moins (m), et tant de fois sa largeur
const BITE_SECONDS := 0.45
const HURT_SECONDS := 0.18
## Pattes [avant, arrière] : slack, longueur de la patte en parts de la hauteur de l'épaule
## (debout, elle est déjà un peu pliée) ; knee : part de la patte au-dessus du genou ou du
## jarret. Les mêmes que LEG_SLACK et LEG_KNEE dans tools/concepts/ia/betes/atelier.py.
const LEG_PARTS := {"slack": [1.02, 1.09], "knee": [0.52, 0.50]}
const SOLE := 0.8 ## part de la longueur d'un pied qui touche le sol
## Un pied trop loin du corps bascule un peu : au plus, sur sa pointe et sur son talon (rad).
const ROCK := {"toe": 0.3, "heel": 0.2}

## Formes, en mètres. leg : longueur des pattes ; long, wide, deep : corps ; hump : dos
## plus haut à l'avant ; neck : [avancée, montée] de la tête ; head : [largeur, hauteur,
## longueur] ; snout : [largeur, hauteur, longueur] ; pace « bound » : il ne va que par bonds ;
## attack : son attaque (BeastMotion.ATTACKS, « bite » sinon) ; gait : pas par mètre des monstres
## des grottes ; mane : monture, dont la robe et les crins prennent les couleurs choisies par son
## cavalier ; pastern : hauteur de la cheville, où pivote un pied qui se lève : le haut de sa pièce, le boulet
## d'un cheval (m).
const SHAPES := {
	"rabbit": {"leg": 0.10, "long": 0.34, "wide": 0.20, "deep": 0.20,
			"hump": 0.05, "neck": [0.03, 0.03], "head": [0.14, 0.14, 0.16], "snout": [0.08, 0.07, 0.05],
			"thick": 0.05, "gait": 2.2, "hop": 0.16, "pace": "bound", "pastern": 0.03},
	"fox": {"leg": 0.28, "long": 0.72, "wide": 0.22, "deep": 0.25,
			"hump": 0.02, "neck": [0.10, 0.12], "head": [0.19, 0.17, 0.18], "snout": [0.08, 0.07, 0.17],
			"thick": 0.06, "gait": 1.6, "hop": 0.10, "pastern": 0.045},
	"sheep": {"leg": 0.40, "long": 0.95, "wide": 0.55, "deep": 0.50,
			"hump": 0.02, "neck": [0.15, 0.13], "head": [0.22, 0.22, 0.28], "snout": [0.12, 0.10, 0.10],
			"thick": 0.09, "gait": 1.2, "hop": 0.04, "pastern": 0.07},
	"deer": {"leg": 0.78, "long": 1.15, "wide": 0.38, "deep": 0.44,
			"hump": 0.04, "neck": [0.22, 0.42], "head": [0.20, 0.22, 0.28], "snout": [0.12, 0.12, 0.18],
			"thick": 0.09, "gait": 0.8, "hop": 0.10, "attack": "butt", "pastern": 0.08},
	"boar": {"leg": 0.34, "long": 1.05, "wide": 0.46, "deep": 0.52,
			"hump": 0.14, "neck": [0.10, -0.08], "head": [0.32, 0.34, 0.34], "snout": [0.17, 0.16, 0.24],
			"thick": 0.11, "gait": 1.4, "hop": 0.04, "attack": "gore", "pastern": 0.075},
	"wolf": {"leg": 0.48, "long": 1.05, "wide": 0.32, "deep": 0.36,
			"hump": 0.07, "neck": [0.14, 0.14], "head": [0.25, 0.24, 0.26], "snout": [0.13, 0.12, 0.22],
			"thick": 0.09, "gait": 1.1, "hop": 0.07, "pastern": 0.07},
	"bear": {"leg": 0.55, "long": 1.65, "wide": 0.85, "deep": 0.80,
			"hump": 0.20, "neck": [0.28, -0.02], "head": [0.46, 0.44, 0.42], "snout": [0.24, 0.20, 0.24],
			"thick": 0.24, "gait": 0.75, "hop": 0.05, "attack": "swipe", "pastern": 0.14},
	# Monstres des grottes (cave_beast_view.gd) : « form » ; ici leg, wide, deep et long ne
	# donnent que la boîte de visée.
	"bat": {"form": "bat", "size": 1.25, "fly": 1.3, "leg": 0.9, "wide": 1.3, "deep": 0.9, "long": 1.0},
	"spider": {"form": "spider", "size": 1.1, "fly": 0.0, "leg": 0.0, "wide": 1.3, "deep": 1.0, "long": 1.5},
	"brood_spider": {"form": "spider", "size": 1.9, "fly": 0.0, "leg": 0.0, "wide": 2.2, "deep": 1.7, "long": 2.5},
	"pony": {"leg": 0.60, "long": 1.35, "wide": 0.56, "deep": 0.54,
			"hump": 0.04, "neck": [0.34, 0.44], "head": [0.21, 0.27, 0.28], "snout": [0.15, 0.16, 0.22],
			"thick": 0.15, "gait": 0.6, "hop": 0.08, "mane": true, "pastern": 0.12},
	"horse": {"leg": 0.80, "long": 1.65, "wide": 0.60, "deep": 0.66,
			"hump": 0.06, "neck": [0.50, 0.64], "head": [0.22, 0.29, 0.34], "snout": [0.15, 0.17, 0.28],
			"thick": 0.165, "gait": 0.5, "hop": 0.09, "mane": true, "pastern": 0.13},
	"courser": {"leg": 0.86, "long": 1.70, "wide": 0.56, "deep": 0.66,
			"hump": 0.07, "neck": [0.54, 0.70], "head": [0.21, 0.28, 0.35], "snout": [0.14, 0.16, 0.29],
			"thick": 0.15, "gait": 0.45, "hop": 0.10, "mane": true, "pastern": 0.13},
	"warhorse": {"leg": 0.84, "long": 1.75, "wide": 0.68, "deep": 0.73,
			"hump": 0.06, "neck": [0.50, 0.66], "head": [0.24, 0.31, 0.35], "snout": [0.17, 0.19, 0.28],
			"thick": 0.19, "gait": 0.5, "hop": 0.07, "mane": true, "pastern": 0.13},
}

## Les bêtes de décor (village_life.gd), qui ne sont pas des créatures du jeu : ni race, ni cible. Leur modèle vient avec elles.
const DECOR_SHAPES := {
	"dog": {"leg": 0.34, "long": 0.78, "wide": 0.28, "deep": 0.26,
			"hump": 0.02, "neck": [0.13, 0.12], "head": [0.18, 0.18, 0.22], "snout": [0.09, 0.08, 0.15],
			"thick": 0.067, "gait": 1.4, "hop": 0.07, "pastern": 0.05},
}

const BeastMotion := preload("res://src/view/beast_motion.gd")
const Flex := preload("res://src/view/beast_flex.gd")
const Flash := preload("res://src/view/flash.gd")
const Footing := preload("res://src/view/footing.gd")
const Limbs := preload("res://src/view/limbs.gd")

const BENT := 0.6 ## m : marge d'affichage, tête, queue et pattes sortent de leur boîte au repos
const SHIFTS := 4 ## les bêtes ne se posent pas toutes à la même image : leurs poses s'étalent sur autant
const UNSEEN := {"near": 8.0, "rate": 9} ## derrière la caméra, à partir de cette distance (m) : images par pose

static var _cache := {}

var delay := 0.15
var dying := false
var led := false          ## tenu par le joueur local, qui le place lui-même
var strolling := false    ## de décor (stroll) : sa place lui est donnée à chaque image
var towed := false        ## attelée (cart_view.gd) : sa place ne bouge pas, on ne connaît que sa vitesse

var _shape: Dictionary
var _kind := ""
var _model := ""          ## début du nom de ses pièces : sa race
var _coat := "naturelle"  ## robe choisie par le cavalier (Cosmetics.COATS)
var _rig: Node3D
var _head: Node3D
var _legs: Array[Node3D] = []   ## haut de chaque patte, à l'épaule ou à la hanche
var _roots: Array[Vector3] = [] ## sa place quand le dos est droit
var _knees: Array[Node3D] = []
var _feet: Array[Node3D] = []
var _upper: Array[float] = []   ## longueurs [avant, arrière] : de la hanche au genou, du genou à la cheville
var _lower: Array[float] = []
var _ankles: Array[Vector3] = [] ## la cheville [avant, arrière], dans le repère du pied
var _soles: Array[Vector2] = []  ## sa pointe et son talon [avant, arrière], de même (z)
var _pieces: Array[String] = [] ## nom de la pièce de chaque maille
var _motion: BeastMotion        ## nul pour les monstres des grottes
var _flex: Flex                 ## de même
var _last_turn := 0.0
var _gone := Vector3.INF        ## chemin fait à l'écran depuis la dernière pose ; INF : on ne sait que sa vitesse
var _trod := Vector4.INF        ## où le relief a été lu, et tournée vers où (footing.gd)
var _wait := 0
var _shift := 0                 ## images de retard à prendre une fois : toutes ne se posent pas à la même
var _owed := 0.0
var _meshes: Array[MeshInstance3D] = []
var _lamps: Array[Array] = []   ## [lumière portée, ses réglages] (breed_looks.gd)
var _body: StaticBody3D
var _samples: Array[Dictionary] = []
var _clock := 0.0
var _speed := 0.0
var _phase := 0.0
var _bite := -1.0
var _hurt := 0.0
var _dead_time := 0.0


func setup(info: Dictionary) -> void:
	_kind = info.kind
	strolling = DECOR_SHAPES.has(_kind)
	_model = info.model if strolling else Breeds.entry(_kind, info.get("breed", 0)).get("model", _kind)
	_shape = DECOR_SHAPES[_kind] if strolling else SHAPES[_kind]
	_phase = float(info.id)
	_shift = int(info.id) % SHIFTS
	_build(_kind)
	var look := Looks.of(_model)
	for lamp: Dictionary in look.get("lights", []):
		_lamps.append([Looks.light(_meshes[_pieces.find(lamp.piece)], lamp, look.get("own", false)), lamp])
	position = info.pos
	rotation.y = info.heading
	_samples = [{"t": _clock, "pos": position, "heading": rotation.y}]
	apply(info)


func apply(info: Dictionary) -> void:
	if dying:
		return
	_speed = info.speed
	var last: Dictionary = _samples[-1]
	var now := _clock - float(info.get("late", 0.0)) # l'heure où cette nouvelle aurait dû arriver
	if info.pos == last.pos and info.heading == last.heading:
		return
	if (info.pos as Vector3).distance_to(last.pos) > FighterView.SNAP_DISTANCE:
		position = info.pos
		_samples.clear()
	elif now - float(last.t) > delay:
		_samples.append({"t": now - minf(delay, 0.1), "pos": last.pos, "heading": last.heading})
	_samples.append({"t": maxf(Smooth.stamp(now), last.t), "pos": info.pos, "heading": info.heading})


## La monture prend la robe de son cavalier ; « naturelle » la lui rend.
func set_coat(coat: String) -> void:
	if coat == _coat or not _shape.has("mane"):
		return
	_coat = coat
	# Les mailles changent, les os restent : la marche et la place ne bougent pas.
	for i in _meshes.size():
		_meshes[i].mesh = _piece(_pieces[i])


## Monture du joueur : aucune interpolation, et la visée passe au travers.
func lead(heading: float, speed: float) -> void:
	if not led:
		led = true
		position = Vector3.ZERO
		_body.collision_layer = 0
	rotation.y = heading
	_speed = speed


## Bête de décor : la voici là, tournée vers ce cap ; son allure se lit dans le chemin fait.
func stroll(to: Vector3, heading: float) -> void:
	_gone = to - position + (_gone if _gone.is_finite() else Vector3.ZERO)
	position = to
	rotation.y = heading


## Ce que fait la selle, pour le cavalier (body_motion.gd, seat) : hauteur et glissement vers
## l'arrière (m), tangage et roulis (rad), tour de pattes, allure, 0 à 1 selon qu'elle avance.
func seat() -> Dictionary:
	var m := _motion
	if m == null or m.dead >= 0.0:
		return {}
	return {"rise": m.body_at.y, "slide": m.body_at.z + sin(m.body_turn.x) * float(_shape.deep) * 0.8,
			"pitch": m.body_turn.x, "roll": m.body_turn.z, "phase": m.phase, "pace": m.pace, "moving": m.moving}


func play_attack(_weapon: String) -> void:
	_bite = 0.0
	if _motion != null:
		_motion.attack()


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_hurt() -> void:
	if dying:
		return
	_hurt = HURT_SECONDS
	if _motion != null:
		_motion.flinch()
	Flash.light(_meshes, true)


## S'effondre, roule sur le flanc, reste un moment, s'enfonce puis se supprime.
func play_death() -> void:
	dying = true
	_body.collision_layer = 0
	if _motion != null:
		_motion.die()
	Flash.light(_meshes, false)


func _process(delta: float) -> void:
	if _rig == null:
		return
	_clock += delta
	for lamp in _lamps: # morte, elles s'éteignent peu à peu
		Looks.burn(lamp[0], lamp[1], _clock + _phase, 1.0 - _dead_time / DEATH_SECONDS)
	if dying:
		_dead_time += delta
		_animate_death(delta)
		if _dead_time >= DEATH_SECONDS:
			queue_free()
		return
	if not led and not strolling:
		_interpolate(delta)
	# Loin de la caméra, la pose est refaite moins souvent (FighterView.POSE_RATES).
	_owed += delta
	_wait -= 1
	if _wait <= 0:
		_wait = _pose_rate() + _shift
		_shift = 0
		_animate(_owed)
		_owed = 0.0


## Une pose toutes les combien d'images. Celle qu'on ne voit pas (trop loin, ou dans le dos) bouge à peine.
func _pose_rate() -> int:
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera == null or _bite >= 0.0 or _hurt > 0.0:
		return 1
	var away := global_position - camera.global_position
	var far := away.length()
	if far > SEE + BENT * 2.0 or (far > UNSEEN.near and away.dot(camera.global_basis.z) > 0.0):
		return UNSEEN.rate
	for step: Array in FighterView.POSE_RATES:
		if far > float(step[0]):
			return step[1]
	return 1


func _interpolate(delta: float) -> void:
	var t := _clock - delay
	while _samples.size() > 2 and float(_samples[1].t) <= t:
		_samples.pop_front()
	var a: Dictionary = _samples[0]
	var b: Dictionary = _samples[mini(1, _samples.size() - 1)]
	var span: float = b.t - a.t
	var k := clampf((t - float(a.t)) / span, 0.0, 1.0) if span > 0.0001 else 1.0
	var was := position
	position = (a.pos as Vector3).lerp(b.pos, k)
	_gone = position - was + (_gone if _gone.is_finite() else Vector3.ZERO)
	# Demi-tour progressif : une bête ne pivote pas d'un coup.
	rotation.y = lerp_angle(rotation.y, lerp_angle(a.heading, b.heading, k), Smooth.share(0.25, delta))


## Ce qu'elle a parcouru à l'écran depuis la dernière pose, dans son repère (m) : ses pieds posés n'en
## glissent pas, même quand les nouvelles du serveur arrivent par à-coups.
func _travel(delta: float) -> Vector3:
	var gone := _gone * basis if _gone.is_finite() and not towed else Vector3(0, 0, -_speed * delta)
	_gone = Vector3.INF
	return gone


## Vitesse de rotation depuis la dernière pose (rad/s, + vers la gauche).
func _turning(delta: float) -> float:
	var turn := angle_difference(_last_turn, rotation.y) / delta if delta > 0.0 else 0.0
	_last_turn = rotation.y
	return turn


func _animate(delta: float) -> void:
	var turn := _turning(delta)
	if led or Footing.stale(_trod, position, rotation.y):
		_trod = Vector4(position.x, position.y, position.z, rotation.y)
		_motion.ground = Footing.under(self, _flex.back.y, float(_shape.wide) * 0.5)
	_motion.advance(delta, _travel(delta), turn)
	_pose()
	if _bite >= 0.0:
		_bite += delta
		if _bite >= BITE_SECONDS:
			_bite = -1.0
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			Flash.light(_meshes, false)


## Le corps tombe sur ses pattes, roule sur le flanc, puis s'enfonce.
func _animate_death(delta: float) -> void:
	if _motion.falling() or _dead_time <= delta:
		_motion.advance(delta, Vector3.ZERO, 0.0)
		_pose()
	if _dead_time > DEATH_SECONDS - 1.0:
		_rig.position.y -= maxf(float(SINK[0]), float(SINK[1]) * float(_shape.wide)) * delta


## Met le corps, la tête et les quatre pattes dans la pose de _motion.
func _pose() -> void:
	var m := _motion
	_flex.bend_back(_mesh("corps"), m.spine, m.tail)
	_flex.bend_neck(_mesh("tete"), m.neck, m.nod, m.longer, m.ears)
	var roll := m.death_roll() if m.dead >= 0.0 else 0.0
	var basis := Basis.from_euler(m.body_turn)
	var middle := Vector3(0, _roots[0].y, 0) # il tangue autour de ses hanches et de ses épaules
	var body := Transform3D(basis, m.body_at + middle - basis * middle)
	var core := Vector3(0, float(_shape.leg) + float(_shape.deep) * 0.5, 0)
	if roll > 0.0: # elle s'abat sur le flanc, à côté de ses pieds
		var angle := roll * PI * 0.5
		var at := body * core
		at.x -= m.death_side() * sin(angle) * (float(_shape.deep) * 0.5 + float(BeastMotion.DEATH.aside) * float(_shape.leg))
		at.y = lerpf(at.y, float(_shape.wide) * 0.5, sin(angle))
		var tipped := Basis(Vector3.BACK, angle * m.death_side()) * body.basis
		body = Transform3D(tipped, at - tipped * core)
	if m.dead >= 0.0: # sur une côte, elle se couche le long de la pente, à la verticale de l'endroit où elle tombe
		var bed := m.bed(roll)
		var up := (body * middle.lerp(core, roll)).y
		body.origin.y -= up
		body = bed * body
		body.origin.y += up * lerpf(1.0, 1.0 / bed.basis.y.y, roll)
		basis = bed.basis * basis
	_rig.transform = body
	_head.transform = _flex.spine_at(_flex.neck.z).translated_local(_flex.neck)
	for lamp in _lamps:
		var at: Vector3 = lamp[1].at
		match lamp[1].piece:
			"corps": lamp[0].position = _flex.spine_at(at.z) * at
			"tete": lamp[0].position = _flex.neck_point(at)
	var into := body.affine_inverse()
	var girdles: Array[Transform3D] = [_flex.spine_at(_roots[0].z), _flex.spine_at(_roots[2].z)]
	for k in 4:
		var hind := int(k >= 2)
		var root := girdles[hind] * _roots[k]
		_legs[k].position = root
		var target := into * m.feet[k]
		if roll > 0.0: # les pattes se relâchent, celles du dessus retombent sur les autres
			var limp: Array = BeastMotion.DEATH.limp[hind * 2 + int(root.x * m.death_side() > 0.0)]
			var full := _upper[hind] + _lower[hind]
			target = target.lerp(root + Vector3(-m.death_side() * float(limp[2]) * float(_shape.wide),
					-full * float(limp[0]), -full * float(limp[1])), roll)
		# Le pied reste à plat sur le sol, pointe baissée quand il se lève.
		var flat := Basis(Vector3.RIGHT, m.toes[k] - atan(m.ground.y) * (1.0 - roll))
		var bones := _reach(root, target, basis.transposed().slerp(Basis.IDENTITY, roll) * flat, hind)
		_legs[k].basis = bones[0]
		_knees[k].basis = bones[1]
		_feet[k].basis = bones[2]
		_feet[k].position = Vector3(0, -_lower[hind], 0) - bones[2] * _ankles[hind]
		_flex.bend_leg(k, girdles[hind].basis, bones)


## Rotation de chaque os d'une patte dans le précédent, pour que son pied, tourné de « foot », se pose en « sole ».
func _reach(root: Vector3, sole: Vector3, foot: Basis, hind: int) -> Array[Basis]:
	var ankle := sole + foot * _ankles[hind]
	var long := _upper[hind] + _lower[hind]
	if root.distance_to(ankle) > long: # derrière, il se lève sur sa pointe ; devant, sur son talon
		var behind := root.z < sole.z
		var edge := sole + foot * Vector3(0, 0, _soles[hind].x if behind else _soles[hind].y)
		var up := ankle - edge
		var way := root - edge
		var open := acos(clampf((up.length_squared() + way.length_squared() - long * long) / (2.0 * up.length() * way.length()), -1.0, 1.0))
		var rock := minf(up.angle_to(way) - open, float(ROCK.toe if behind else ROCK.heel))
		if rock > 0.0:
			var tip := Basis(up.cross(way).normalized(), rock)
			foot = tip * foot
			ankle = edge + tip * up
	# Le genou des pattes avant pointe devant, le jarret des pattes arrière derrière.
	var back := 1.0 if hind == 1 else -1.0
	var bend := Limbs.solve(root, ankle, _upper[hind], _lower[hind], Vector3(0, 0, back), back)
	var knee := Basis(Vector3.RIGHT, float(bend[1]) * back)
	return [bend[0], knee, (bend[0] * knee).transposed() * foot]


func _mesh(piece: String) -> MeshInstance3D:
	return _meshes[_pieces.find(piece)]


# --- Construction ------------------------------------------------------------

func _build(_name: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	var s := _shape
	_flex = Flex.new(_kind, s)
	_part(_rig, "corps")
	_head = Node3D.new()
	_rig.add_child(_head)
	_part(_head, "tete")
	var down := float(s.leg) + 0.06
	var tall: Array[float] = []
	for hind in 2:
		var full := down * float(LEG_PARTS.slack[hind])
		var upper := full * float(LEG_PARTS.knee[hind])
		var lean := acos((upper * upper + down * down - (full - upper) * (full - upper)) / (2.0 * upper * down))
		# Debout, la cheville est sur l'os du bas, à cette part du chemin du sol au genou.
		var part := float(s.pastern) / (down - upper * cos(lean))
		_ankles.append(Vector3(0, float(s.pastern), upper * sin(lean) * part * (1.0 if hind == 1 else -1.0)))
		_upper.append(upper)
		_lower.append((full - upper) * (1.0 - part))
		var foot := _piece("arriere_pied" if hind == 1 else "avant_pied").get_aabb()
		_soles.append(Vector2(foot.position.z, foot.end.z) * SOLE)
		tall.append(full)
	var stance: Array[Vector3] = []
	for k in 4:
		var hind := int(k >= 2)
		var piece := "arriere" if hind == 1 else "avant"
		var leg := Node3D.new()
		leg.position = Vector3((float(s.wide) * 0.5 - float(s.thick) * 0.6) * (-1.0 if k % 2 == 0 else 1.0),
				down, float(s.long) * (0.36 if hind == 1 else -0.36))
		_rig.add_child(leg)
		_roots.append(leg.position)
		_part(leg, piece)
		var knee := Node3D.new()
		knee.position.y = -_upper[hind]
		leg.add_child(knee)
		_part(knee, piece + "_bas")
		var foot := Node3D.new()
		foot.position.y = -_lower[hind]
		knee.add_child(foot)
		_part(foot, piece + "_pied")
		_legs.append(leg)
		_knees.append(knee)
		_feet.append(foot)
		stance.append(Vector3(leg.position.x, 0, leg.position.z))
		_flex.sew(_meshes.slice(-3), down, _upper[hind], _lower[hind], _ankles[hind],
				_reach(leg.position, stance[k], Basis.IDENTITY, hind))
	for node in _meshes:
		node.extra_cull_margin = BENT
	_motion = BeastMotion.new()
	_motion.start(_kind, s, _flex, stance, down, tall, float(_phase))
	if not strolling:
		_body = _aimed_box()
		add_child(_body)
	_pose()


## Ce que touche une visée ; rien pour une bête de décor.
func _aimed_box() -> StaticBody3D:
	var s := _shape
	var body := StaticBody3D.new()
	body.collision_layer = FighterView.AIM_LAYER
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(s.wide) + 0.1, float(s.leg) + float(s.deep) + 0.15, float(s.long) + 0.5)
	shape.shape = box
	shape.position.y = box.size.y * 0.5
	body.add_child(shape)
	return body


func _part(parent: Node3D, piece: String) -> void:
	var node := MeshInstance3D.new()
	node.mesh = _piece(piece)
	_pieces.append(piece)
	node.visibility_range_end = SEE
	node.layers |= Looks.BODIES
	parent.add_child(node)
	_meshes.append(node)


## Pièce peinte, aux couleurs de la robe portée.
func _piece(part: String) -> ArrayMesh:
	var key := "%s/%s/%s" % [_model, _coat, part]
	if not _cache.has(key):
		var mesh: ArrayMesh = Body.piece("%s_%s" % [_model, part]).duplicate()
		mesh.surface_set_material(0, _paint(part))
		_cache[key] = mesh
	return _cache[key]


## La matière d'une pièce ; toutes les pattes ont la même.
func _paint(part: String) -> ShaderMaterial:
	var key := "%s/%s/matiere/%s" % [_model, _coat, part if part in ["corps", "tete"] else "pattes"]
	if not _cache.has(key):
		var paint := Body.breed_paint(_model, Cosmetics.COATS.get(_coat, {}))
		_cache[key] = _flex.supple(paint, part) if _flex != null else paint
	return _cache[key]
