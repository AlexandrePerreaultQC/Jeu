extends Node3D
## Un animal à quatre pattes : son corps en pièces (tronc, tête, pattes à genou et pied) et sa
## place à l'écran. Ses mouvements sont dans beast_motion.gd (docs/animations.md) ; ici, les
## pattes se plient pour que chaque pied arrive où il doit.
## Les pièces sont celles de sa race (src/creatures/breeds.gd : tools/concepts/ia/betes), dont les
## scripts lisent leurs cotes dans SHAPES : après un changement de forme, les relancer puis graver.gd.

const SheepMesh := preload("res://src/view/sheep_mesh.gd")
const Smooth := preload("res://src/view/smooth.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Body := preload("res://src/view/body_parts.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Looks := preload("res://src/view/breed_looks.gd")

const SEE := 150.0
const DEATH_SECONDS := 6.0
const BITE_SECONDS := 0.45
const HURT_SECONDS := 0.18
## Pattes [avant, arrière] : slack, longueur de la patte en parts de la hauteur de l'épaule
## (debout, elle est déjà un peu pliée) ; knee : part de la patte au-dessus du genou ou du
## jarret. Les mêmes que LEG_SLACK et LEG_KNEE dans tools/concepts/ia/betes/atelier.py.
const LEG_PARTS := {"slack": [1.02, 1.09], "knee": [0.52, 0.50]}
const FLAT_FOOT := [0.0, 0.0]

## Formes, en mètres. leg : longueur des pattes ; long, wide, deep : corps ; hump : dos
## plus haut à l'avant ; neck : [avancée, montée] de la tête ; head : [largeur, hauteur,
## longueur] ; snout : [largeur, hauteur, longueur] ; pace « bound » : il ne va que par bonds ;
## attack : son attaque (BeastMotion.ATTACKS, « bite » sinon) ; gait : pas par mètre des monstres
## des grottes ; mane : monture, dont la robe et les crins prennent les couleurs choisies par son
## cavalier ; pastern : hauteur du paturon, où pivote un sabot qui se lève (m) [avant, arrière] ;
## sans lui, le pied pivote sur sa semelle ; coat : laine du mouton, le seul sans image peinte.
const SHAPES := {
	"rabbit": {"leg": 0.10, "long": 0.34, "wide": 0.20, "deep": 0.20,
			"hump": 0.05, "neck": [0.03, 0.03], "head": [0.14, 0.14, 0.16], "snout": [0.08, 0.07, 0.05],
			"thick": 0.05, "gait": 2.2, "hop": 0.16, "pace": "bound"},
	"fox": {"leg": 0.28, "long": 0.72, "wide": 0.22, "deep": 0.25,
			"hump": 0.02, "neck": [0.10, 0.12], "head": [0.19, 0.17, 0.18], "snout": [0.08, 0.07, 0.17],
			"thick": 0.06, "gait": 1.6, "hop": 0.10, "pastern": [0.0, 0.02]},
	# « built » : pièces faites par sheep_mesh.gd, sans modèle Blender.
	"sheep": {"built": true, "coat": Color(0.88, 0.86, 0.79), "leg": 0.40, "long": 0.95, "wide": 0.55, "deep": 0.50,
			"hump": 0.02, "neck": [0.08, 0.08], "head": [0.22, 0.22, 0.28], "snout": [0.12, 0.10, 0.10],
			"thick": 0.09, "gait": 1.2, "hop": 0.04},
	"deer": {"leg": 0.78, "long": 1.15, "wide": 0.38, "deep": 0.44,
			"hump": 0.04, "neck": [0.22, 0.42], "head": [0.20, 0.22, 0.28], "snout": [0.12, 0.12, 0.18],
			"thick": 0.09, "gait": 0.8, "hop": 0.10, "attack": "butt", "pastern": [0.0, 0.06]},
	"boar": {"leg": 0.34, "long": 1.05, "wide": 0.46, "deep": 0.52,
			"hump": 0.14, "neck": [0.10, -0.08], "head": [0.32, 0.34, 0.34], "snout": [0.17, 0.16, 0.24],
			"thick": 0.11, "gait": 1.4, "hop": 0.04, "attack": "gore"},
	"wolf": {"leg": 0.48, "long": 1.05, "wide": 0.32, "deep": 0.36,
			"hump": 0.07, "neck": [0.14, 0.14], "head": [0.25, 0.24, 0.26], "snout": [0.13, 0.12, 0.22],
			"thick": 0.09, "gait": 1.1, "hop": 0.07},
	"bear": {"leg": 0.55, "long": 1.65, "wide": 0.85, "deep": 0.80,
			"hump": 0.20, "neck": [0.28, -0.02], "head": [0.46, 0.44, 0.42], "snout": [0.24, 0.20, 0.24],
			"thick": 0.24, "gait": 0.75, "hop": 0.05, "attack": "swipe"},
	# Monstres des grottes (cave_beast_view.gd) : « form » ; ici leg, wide, deep et long ne
	# donnent que la boîte de visée.
	"bat": {"form": "bat", "size": 1.25, "fly": 1.3, "leg": 0.9, "wide": 1.3, "deep": 0.9, "long": 1.0},
	"spider": {"form": "spider", "size": 1.1, "fly": 0.0, "leg": 0.0, "wide": 1.3, "deep": 1.0, "long": 1.5},
	"brood_spider": {"form": "spider", "size": 1.9, "fly": 0.0, "leg": 0.0, "wide": 2.2, "deep": 1.7, "long": 2.5},
	"pony": {"leg": 0.60, "long": 1.35, "wide": 0.56, "deep": 0.54,
			"hump": 0.04, "neck": [0.34, 0.44], "head": [0.21, 0.27, 0.28], "snout": [0.15, 0.16, 0.22],
			"thick": 0.15, "gait": 0.6, "hop": 0.08, "mane": true, "pastern": [0.08, 0.08]},
	"horse": {"leg": 0.80, "long": 1.65, "wide": 0.60, "deep": 0.66,
			"hump": 0.06, "neck": [0.50, 0.64], "head": [0.22, 0.29, 0.34], "snout": [0.15, 0.17, 0.28],
			"thick": 0.165, "gait": 0.5, "hop": 0.09, "mane": true, "pastern": [0.08, 0.08]},
	"courser": {"leg": 0.86, "long": 1.70, "wide": 0.56, "deep": 0.66,
			"hump": 0.07, "neck": [0.54, 0.70], "head": [0.21, 0.28, 0.35], "snout": [0.14, 0.16, 0.29],
			"thick": 0.15, "gait": 0.45, "hop": 0.10, "mane": true, "pastern": [0.08, 0.08]},
	"warhorse": {"leg": 0.84, "long": 1.75, "wide": 0.68, "deep": 0.73,
			"hump": 0.06, "neck": [0.50, 0.66], "head": [0.24, 0.31, 0.35], "snout": [0.17, 0.19, 0.28],
			"thick": 0.19, "gait": 0.5, "hop": 0.07, "mane": true, "pastern": [0.08, 0.08]},
}

const BeastMotion := preload("res://src/view/beast_motion.gd")
const Limbs := preload("res://src/view/limbs.gd")

static var _cache := {}

var delay := 0.15
var dying := false
var led := false          ## tenu par le joueur local, qui le place lui-même

var _shape: Dictionary
var _kind := ""
var _model := ""          ## début du nom de ses pièces : sa race
var _coat := "naturelle"  ## robe choisie par le cavalier (Cosmetics.COATS)
var _rig: Node3D
var _head: Node3D
var _neck_y := 0.0
var _legs: Array[Node3D] = []   ## haut de chaque patte, à l'épaule ou à la hanche
var _knees: Array[Node3D] = []
var _feet: Array[Node3D] = []
var _upper: Array[float] = []   ## longueurs [avant, arrière]
var _lower: Array[float] = []
var _pieces: Array[String] = [] ## nom de la pièce de chaque maille
var _motion: BeastMotion        ## nul pour les monstres des grottes
var _last_turn := 0.0
var _wait := 0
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
	_model = Breeds.entry(_kind, info.get("breed", 0)).get("model", _kind)
	_shape = SHAPES[_kind]
	_phase = float(info.id)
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
	if info.pos == last.pos and info.heading == last.heading:
		return
	if (info.pos as Vector3).distance_to(last.pos) > FighterView.SNAP_DISTANCE:
		position = info.pos
		_samples.clear()
	elif _clock - float(last.t) > delay:
		_samples.append({"t": _clock - minf(delay, 0.1), "pos": last.pos, "heading": last.heading})
	_samples.append({"t": Smooth.stamp(_clock), "pos": info.pos, "heading": info.heading})


## La monture prend la robe de son cavalier ; « naturelle » la lui rend.
func set_coat(coat: String) -> void:
	if coat == _coat or not SHAPES[_kind].has("mane"):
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


## Ce que fait la selle, pour le cavalier (body_motion.gd, seat) : hauteur (m), tangage et
## roulis (rad), tour de pattes, allure, 0 à 1 selon qu'elle avance.
func seat() -> Dictionary:
	var m := _motion
	if m == null or m.dead >= 0.0:
		return {}
	return {"rise": m.body_at.y, "pitch": m.body_turn.x, "roll": m.body_turn.z, "phase": m.phase,
			"pace": m.pace, "moving": m.moving}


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
	for m in _meshes:
		m.material_overlay = FighterView._flash_material()


## S'effondre, roule sur le flanc, reste un moment, s'enfonce puis se supprime.
func play_death() -> void:
	dying = true
	_body.collision_layer = 0
	if _motion != null:
		_motion.die()
	for m in _meshes:
		m.material_overlay = null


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
	if not led:
		_interpolate(delta)
	# Loin de la caméra, la pose est refaite moins souvent (FighterView.POSE_RATES).
	_owed += delta
	_wait -= 1
	if _wait <= 0:
		_wait = _pose_rate()
		_animate(_owed)
		_owed = 0.0


func _pose_rate() -> int:
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera == null or _bite >= 0.0 or _hurt > 0.0:
		return 1
	var far := camera.global_position.distance_to(global_position)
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
	position = (a.pos as Vector3).lerp(b.pos, k)
	# Demi-tour progressif : une bête ne pivote pas d'un coup.
	rotation.y = lerp_angle(rotation.y, lerp_angle(a.heading, b.heading, k), Smooth.share(0.25, delta))


func _animate(delta: float) -> void:
	var turn := angle_difference(_last_turn, rotation.y) / delta if delta > 0.0 else 0.0
	_last_turn = rotation.y
	_motion.advance(delta, _speed, turn)
	_pose()
	if _bite >= 0.0:
		_bite += delta
		if _bite >= BITE_SECONDS:
			_bite = -1.0
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			for m in _meshes:
				m.material_overlay = null


## Le corps tombe sur ses pattes, roule sur le flanc, puis s'enfonce.
func _animate_death(delta: float) -> void:
	if _motion.falling() or _dead_time <= delta:
		_motion.advance(delta, 0.0, 0.0)
		_pose()
	if _dead_time > DEATH_SECONDS - 1.0:
		_rig.position.y -= 0.9 * delta


## Met le corps, la tête et les quatre pattes dans la pose de _motion.
func _pose() -> void:
	var m := _motion
	var roll := m.death_roll() if m.dead >= 0.0 else 0.0
	var basis := Basis.from_euler(Vector3(m.body_turn.x, m.body_turn.y, m.body_turn.z + roll * PI * 0.5 * m.death_side()))
	var at := m.body_at
	if roll > 0.0: # couché, le flanc repose au sol : le corps pivote autour de ses pieds
		at.y = lerpf(at.y, float(_shape.wide) * 0.5, roll)
		_rig.transform = Transform3D(basis, at)
	else: # vivant, il tangue autour de son milieu
		var middle := Vector3(0, float(_shape.leg) + float(_shape.deep) * 0.5, 0)
		_rig.transform = Transform3D(basis, at + middle - basis * middle)
	_head.rotation = m.head_turn
	_head.position.y = _neck_y + m.head_rise
	var into := _rig.transform.affine_inverse()
	var limp: float = BeastMotion.DEATH.limp
	for k in 4:
		var hind := int(k >= 2)
		var root := _legs[k].position
		var target := into * m.feet[k]
		if roll > 0.0: # les pattes se relâchent le long du corps
			var loose := root + Vector3(0, -(_upper[hind] + _lower[hind]) * limp, -0.12 * float(_shape.leg))
			target = target.lerp(loose, roll)
		# Le genou des pattes avant pointe devant, le jarret des pattes arrière derrière.
		var back := 1.0 if hind == 1 else -1.0
		var bend := Limbs.solve(root, target, _upper[hind], _lower[hind], Vector3(0, 0, back), back)
		_legs[k].basis = bend[0]
		_knees[k].rotation.x = float(bend[1]) * back
		# Le pied reste à plat sur le sol, pointe baissée quand il se lève.
		var flat := Basis(Vector3.RIGHT, m.toes[k])
		var bone: Basis = bend[0] * _knees[k].basis
		_feet[k].basis = bone.transposed() * basis.transposed().slerp(Basis.IDENTITY, roll) * flat
		# Un sabot pivote au paturon, pas sur sa semelle : il ne se détache pas de la patte.
		var pastern := Vector3(0, float((_shape.get("pastern", FLAT_FOOT) as Array)[hind]), 0)
		_feet[k].position = Vector3(0, -_lower[hind], 0) + _feet[k].basis * (pastern * flat - pastern)


# --- Construction ------------------------------------------------------------

func _build(_name: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	var s := _shape
	_part(_rig, "corps")
	_head = Node3D.new()
	_neck_y = float(s.leg) + float(s.deep) * 0.75 + float(s.hump)
	_head.position = Vector3(0, _neck_y, -float(s.long) * 0.45)
	_rig.add_child(_head)
	_part(_head, "tete")
	var down := float(s.leg) + 0.06
	for hind in 2:
		var full := down * float(LEG_PARTS.slack[hind])
		_upper.append(full * float(LEG_PARTS.knee[hind]))
		_lower.append(full - _upper[hind])
	var stance: Array[Vector3] = []
	for k in 4:
		var hind := int(k >= 2)
		var piece := "arriere" if hind == 1 else "avant"
		var leg := Node3D.new()
		leg.position = Vector3((float(s.wide) * 0.5 - float(s.thick) * 0.6) * (-1.0 if k % 2 == 0 else 1.0),
				down, float(s.long) * (0.36 if hind == 1 else -0.36))
		_rig.add_child(leg)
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
	_motion = BeastMotion.new()
	_motion.start(s, stance, float(_phase))
	_body = StaticBody3D.new()
	_body.collision_layer = FighterView.AIM_LAYER
	_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(s.wide) + 0.1, float(s.leg) + float(s.deep) + 0.15, float(s.long) + 0.5)
	shape.shape = box
	shape.position.y = box.size.y * 0.5
	_body.add_child(shape)
	add_child(_body)
	_pose()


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
		if _shape.get("built", false):
			_cache[key] = SheepMesh.piece(_shape, part)
			return _cache[key]
		var mesh: ArrayMesh = Body.piece("%s_%s" % [_model, part]).duplicate()
		mesh.surface_set_material(0, Body.breed_paint(_model, Cosmetics.COATS.get(_coat, {})))
		_cache[key] = mesh
	return _cache[key]
