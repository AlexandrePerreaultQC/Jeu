extends Node3D
## Un autel de brume : ses pierres levées, son bassin, la brume à son pied, l'emblème du
## pouvoir et le voile d'aurore qu'on voit de loin. Il dort après un don, s'éveille plus tard
## et allume ses runes une à une pendant la prière. Réglages : ALTAR et « altar » de LOOKS
## (power_looks.gd) ; pierres : tools/blender/autels.py.
##
## Interface : setup(), puis advance() à chaque image ; pray() tant que quelqu'un prie.
## standing() : les autels d'une île ; clearings() : les ronds où l'herbe leur laisse la place.

const IslandData := preload("res://src/world/island_data.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const Parts := preload("res://src/view/powers/power_parts.gd")
const Body := preload("res://src/view/body_parts.gd")
const Decor := preload("res://src/view/decor.gd")

const STONES_SEEN := 260.0   ## au-delà (m), il ne reste que le voile
const DETAILS_SEEN := 75.0   ## brume, emblème, lampe
const DETAILS_KEEP := 95.0   ## plus loin, ils sont retirés de la mémoire
const BARE := 2.7            ## rayon des dalles : aucun brin ne les traverse
const LAND := 9              ## comme dans power_stone.gdshader
const LAND_HALF := 3.2
const BASE := "autel_socle"
const FLOOR := "autel_dalles"
const FLOOR_FINE := 4.0      ## le cercle des dalles reste rond plus longtemps que les pierres
const DISC := "autel_medaillon"
const SHRUNK := 0.30         ## taille de l'emblème quand il entre dans le corps
const RELEASE := 2.2         ## une prière interrompue : la lueur retombe, en parts par seconde
const CLOSE := Vector2(1.0, 2.4) ## la caméra tout près du médaillon : il se replie, sans barrer l'image
const DONE := 0.97           ## une prière arrivée là est exaucée : l'emblème ne revient pas
const DOUBT := 1.5           ## ... sauf si l'autel ne s'endort pas (s)

var key := ""

var _ground := Callable()
var _clock := 0.0
var _awake := -1.0           ## 0 dort, 1 éveillé ; -1 : jamais montré
var _flash := 0.0
var _charge := 0.0
var _asked := 0.0            ## la part de prière donnée par pray() pour cette image
var _toward := Vector3.INF   ## le cœur de qui prie, dans le monde
var _given := 0.0            ## secondes où l'emblème reste parti, le temps que l'autel s'endorme
var _stones: Array[MeshInstance3D] = []
var _rock: Array[ShaderMaterial] = []
var _veil: MeshInstance3D
var _details: Node3D         ## tout ce qui ne se voit que de près
var _paints := {}            ## nom -> matière ou liste de matières
var _emblem: MeshInstance3D
var _disc: MeshInstance3D
var _halo: MeshInstance3D
var _lamp: OmniLight3D
var _stream: MultiMeshInstance3D


## Les autels de cette partie, [{power, pos}] ; aucun si elle se joue sans pouvoirs.
static func standing(data: IslandData) -> Array[Dictionary]:
	return AltarPlan.make(data) if MatchSettings.value(data.settings, "powers") != 0 else ([] as Array[Dictionary])


## [(x, z, rayon)], pour ground_details.gd.
static func clearings(data: IslandData) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for spot in standing(data):
		out.append(Vector3(spot.pos.x, spot.pos.z, BARE))
	return out


## at : le milieu, au sol ; ground : (x, z) -> hauteur du sol.
func setup(power: String, at: Vector3, ground: Callable) -> void:
	key = power
	position = at
	_ground = ground
	_clock = fposmod(at.x * 0.13 + at.z * 0.29, 60.0) # deux autels ne respirent pas ensemble
	var look: Dictionary = Looks.LOOKS[key].altar
	var values: Dictionary = Looks.ALTAR.stone.duplicate()
	for name: String in ["low", "high", "moss", "mossy"]:
		if look.has(name):
			values[name] = look[name]
	values.rock_skin = Decor.picture("roche")
	values.land_half = LAND_HALF
	# Tourné vers le rivage : c'est de là qu'on arrive.
	var turn := atan2(at.x, at.z)
	for n in 3:
		_rock.append(Parts.paint("stone", key, values))
	# Les pierres et les dalles suivent la pente ; le socle reste d'aplomb ; le médaillon flotte.
	_rock[1].set_shader_parameter("land", _land(turn))
	_rock[2].set_shader_parameter("foggy", 0.0)
	for name: String in ["low", "high"]: # l'emblème se détache sur une pierre sombre
		_rock[2].set_shader_parameter(name, (values[name] as Color).darkened(Looks.ALTAR.emblem.dim))
	for piece: Array in [[BASE, _rock[0]], [FLOOR, _rock[1]], [look.stones, _rock[1]]]:
		var node := MeshInstance3D.new()
		node.mesh = Body.piece(piece[0])
		node.material_override = piece[1]
		node.rotation.y = turn
		node.visibility_range_end = STONES_SEEN
		node.extra_cull_margin = 1.0
		add_child(node)
		_stones.append(node)
	_stones[1].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_stones[1].lod_bias = FLOOR_FINE
	_paints.veil = Parts.paint("aurora", key, {"high": look.sky}, 0)
	_veil = Parts.show(self, Parts.curtains(), _paints.veil)
	_veil.extra_cull_margin = 8.0


## Le sol sous l'autel, dans son repère : ce que lit power_stone.gdshader.
func _land(turn: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var facing := Basis(Vector3.UP, turn)
	for i in LAND:
		for k in LAND:
			var at := facing * (Vector3(k, 0, i) / (LAND - 1) * 2.0 - Vector3(1, 0, 1)) * LAND_HALF
			out.append(float(_ground.call(position.x + at.x, position.z + at.z)) - position.y)
	return out


## Quelqu'un prie : share, de 0 à 1 ; heart : sa poitrine, dans le monde. À chaque image.
func pray(share: float, heart: Vector3) -> void:
	_asked = maxf(_asked, clampf(share, 0.001, 1.0))
	_toward = heart


## awake : il a un pouvoir à donner ; from : la caméra. Vrai s'il vient de s'éveiller.
func advance(delta: float, awake: bool, from: Vector3) -> bool:
	_clock += delta
	var woke := awake and _awake >= 0.0 and _awake < 0.01
	if _awake < 0.0:
		_awake = 1.0 if awake else 0.0
	elif awake:
		_awake = move_toward(_awake, 1.0, delta / float(Looks.ALTAR.wake))
	else:
		_awake = move_toward(_awake, 0.0, delta / float(Looks.ALTAR.sleep))
	if woke:
		_flash = 1.0
	_flash = move_toward(_flash, 0.0, delta / float(Looks.ALTAR.wake))
	_charge = _asked if _asked > 0.0 else move_toward(_charge, 0.0, delta * RELEASE)
	_asked = 0.0
	_given = DOUBT if _charge > DONE else maxf(_given - delta, 0.0)
	var far := from.distance_to(global_position)
	_veil.visible = _awake > 0.0
	if _veil.visible:
		_paints.veil.set_shader_parameter("clock", _clock)
		_paints.veil.set_shader_parameter("power", _awake * float(Looks.ALTAR.aurora.power))
	if far < STONES_SEEN:
		for paint in _rock:
			paint.set_shader_parameter("clock", _clock)
			paint.set_shader_parameter("awake", _awake)
			paint.set_shader_parameter("charge", _charge)
			paint.set_shader_parameter("flash", _flash * _flash)
	if far < DETAILS_SEEN and _details == null:
		_build_details()
	elif far > DETAILS_KEEP and _details != null:
		_details.queue_free()
		_details = null
	if _details != null:
		_show_details(from)
	return woke


func _build_details() -> void:
	_details = Node3D.new()
	add_child(_details)
	var all: Dictionary = Looks.ALTAR
	_paints.mist = []
	for sheet: Array in all.mist:
		var paint := Parts.paint("mist", key, {"half_size": sheet[0], "seed": sheet[1], "thick": sheet[2],
				"turning": sheet[3]}, -1)
		Parts.show(_details, Parts.carpet(position, sheet[0], _ground, 12, 1.6, sheet[1]), paint)
		_paints.mist.append(paint)
	_paints.motes = _nuee("swarm", all.motes, Parts.Way.RISE, 3.4)
	var look: Dictionary = Looks.LOOKS[key].altar
	if look.has("flame"):
		_paints.flame = Parts.paint("flame", key, {"tail": look.flame.tail, "wild": 1.2}, 1)
		var flame := Parts.show(_details, Parts.comet(), _paints.flame)
		# La queue de la comète (+Z) vers le haut : c'est un foyer.
		flame.transform = Transform3D(Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP).scaled(
				Vector3.ONE * float(look.flame.radius)), Vector3.UP * float(look.flame.up))
	else:
		_paints.vapour = _nuee("dust", all.vapour, Parts.Way.RISE, 2.4)
		_paints.vapour.set_shader_parameter("deep", Looks.tint(key))
	_paints.stream = _nuee("swarm", all.stream, Parts.Way.STREAM, 5.0)
	_stream = _details.get_child(-1)
	_disc = Parts.show(_details, Body.piece(DISC), _rock[2])
	_paints.emblem = Parts.paint("emblem", key)
	_emblem = Parts.show(_details, Parts.emblem(key), _paints.emblem)
	_halo = Parts.halo(_details, key, all.emblem.halo,
			{"rays": 0.6, "hard": 1.4, "white": 0.0, "hollow": 0.42}, 1)
	_lamp = Parts.lamp(_details, key, all.lamp.range)
	_lamp.position.y = all.lamp.up


## Une nuée de l'autel : « up », sa hauteur, est dans ses réglages.
func _nuee(kind: String, look: Dictionary, way: int, room: float) -> ShaderMaterial:
	var values := look.duplicate()
	values.erase("count")
	values.erase("up")
	values.way = way
	var paint := Parts.paint(kind, key, values, 1 if kind == "swarm" else 0)
	Parts.swarm(_details, paint, look.count, room).position.y = look.up
	return paint


func _show_details(from: Vector3) -> void:
	var all: Dictionary = Looks.ALTAR
	var more: Dictionary = all.pray
	var praying := _charge
	for paint: ShaderMaterial in _paints.mist:
		paint.set_shader_parameter("clock", _clock)
		paint.set_shader_parameter("power", lerpf(all.mist_look.asleep, 1.0, _awake) + praying * float(more.mist))
		paint.set_shader_parameter("glow", float(all.mist_look.glow) * _awake + float(more.glow) * praying)
	_paints.motes.set_shader_parameter("clock", _clock)
	_paints.motes.set_shader_parameter("power", _awake)
	if _paints.has("vapour"):
		_paints.vapour.set_shader_parameter("clock", _clock)
		_paints.vapour.set_shader_parameter("power", float(all.vapour.power) * _awake)
	if _paints.has("flame"):
		_paints.flame.set_shader_parameter("clock", _clock)
		_paints.flame.set_shader_parameter("power", smoothstep(0.0, 0.6, _awake))
	# L'emblème : il se balance face à la caméra, puis entre dans qui prie.
	var look: Dictionary = all.emblem
	var enter := smoothstep(float(all.enter), 1.0, praying)
	var gone := _given > 0.0 and praying < DONE
	var home := Vector3.UP * (float(look.up) + sin(_clock * 1.7) * float(look.bob))
	var heart := _toward - global_position if _toward != Vector3.INF else home
	_emblem.visible = _awake > 0.0 and not gone
	_emblem.position = home.lerp(heart, enter * enter)
	var facing := atan2(from.x - global_position.x, from.z - global_position.z)
	var turned := Basis(Vector3.UP, facing + sin(_clock * 0.8) * float(look.sway) * (1.0 - enter)) \
			* Basis(Vector3.RIGHT, sin(_clock * 1.1) * 0.06)
	var room := smoothstep(CLOSE.x, CLOSE.y, from.distance_to(global_position + home))
	var grown := maxf(lerpf(0.4, 1.0, smoothstep(0.0, 0.8, _awake)) * room, 0.001)
	_emblem.basis = turned * Basis.from_scale(Vector3(1, 1, look.deep) * float(look.size) * lerpf(1.0, SHRUNK, enter) * grown)
	# La pierre reste à l'autel et se referme quand l'emblème la quitte.
	_disc.position = home
	_disc.basis = turned * Basis.from_scale(Vector3.ONE * maxf(grown * (1.0 - smoothstep(0.0, 0.6, enter)), 0.001))
	_disc.visible = _emblem.visible and enter < 0.6
	_paints.emblem.set_shader_parameter("clock", _clock)
	_paints.emblem.set_shader_parameter("formed", _awake)
	_halo.position = _emblem.position
	_halo.visible = _emblem.visible
	_halo.material_override.set_shader_parameter("clock", _clock)
	_halo.material_override.set_shader_parameter("power", _awake * room * (float(look.shine) + float(more.halo) * praying))
	_lamp.light_energy = _awake * float(all.lamp.energy) * (1.0 + praying * float(more.lamp)) \
			* (Parts.flicker(_clock) if _paints.has("flame") else 1.0)
	_stream.visible = praying > 0.0
	if _stream.visible:
		_paints.stream.set_shader_parameter("clock", _clock)
		_paints.stream.set_shader_parameter("power", smoothstep(0.0, 0.12, praying))
		_paints.stream.set_shader_parameter("path", heart - _stream.position)
