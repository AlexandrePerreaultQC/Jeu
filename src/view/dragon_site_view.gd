extends Node3D
## Ce qui change sur la montagne du dragon : les gardiens s'éveillent, un feu court de leur pied à la porte, la
## porte s'enfonce, les bêtes de la stèle se rangent dans l'ordre de l'énigme, l'œuf bat puis se brise. Le reste
## de la montagne, qui ne bouge pas, est posé par island_view.gd. Ne lit que IslandData.dragon et MatchClient
## (dragon, dragon_news) ; la porte barre aussi le passage du joueur tant qu'elle est close.
## Pièces : site_part.gd, d'après les modèles ; réglages : dragon_site_settings.gd.
##
## Interface : setup(data, client).

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const SitePart := preload("res://src/view/site_part.gd")
const SiteSettings := preload("res://src/view/site_settings.gd")
const Settings := preload("res://src/view/dragon_site_settings.gd")
const BodyLights := preload("res://src/view/body_lights.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")

var _data: IslandData
var _client: MatchClient
var _site := {}
var _frame := Transform3D.IDENTITY
var _names: Array = []            ## les pièces que cette montagne a
var _parts: Array[SitePart] = []
var _statues: Array[SitePart] = []
var _trails: Array[SitePart] = []
var _crystals: Array[Node3D] = []  ## ce qui s'allume avec chaque gardien : son feu, parfois un cristal
var _spinning: Array[SitePart] = []
var _figures: Array[SitePart] = [] ## les bêtes de la stèle, par gardien
var _floating: Array[SitePart] = []
var _gate: SitePart
var _wall: StaticBody3D
var _nest: SitePart
var _egg: SitePart
var _shell: SitePart
var _heart: SitePart
var _storm: MistPuffs
var _lamps: Array[OmniLight3D] = []
var _bright: Array[SitePart] = []  ## les pièces qu'elles éclairent, les plus proches d'abord
var _choice := 0.0                ## secondes avant de les choisir de nouveau
var _lit: Array[int] = []         ## statues dont l'écho a répondu juste, dans l'ordre
var _running := {}                ## gardien -> jusqu'où son feu est rendu (m)
var _shake := {}                  ## pièce -> secondes de tremblement restantes
var _open := false
var _sunk := 0.0                  ## part du chemin que la porte a fait vers le bas
var _hatched := -1.0              ## secondes depuis que l'œuf s'est brisé ; négatif : il est entier
var _time := 0.0


func setup(data: IslandData, client: MatchClient) -> void:
	_data = data
	_client = client
	_site = data.dragon
	if _site.is_empty():
		set_process(false)
		return
	_frame = DragonPlan.frame(_site)
	_names = SiteModel.parts(_site.layout)
	for k in Catalog.ECHOES.size():
		_statues.append(_part("gardien_%d" % k))
		_figures.append(_part("signe_%d" % k))
		_figures[k].visible = false
		var lights := Node3D.new()
		lights.visible = false
		add_child(lights)
		_crystals.append(lights)
		var dull: float = Settings.TRAIL.dull.get(_site.layout, 0.0)
		_trails.append(_part("feu_%d" % k, self if dull > 0.0 else lights))
		if dull > 0.0:
			_trails[k].sleep(dull)
		_spinning.append(_part("cristal_%d" % k, lights))
		_floating.append(_part("flotte_%d" % k))
	_build_gate()
	_nest = _part("nid")
	_egg = _part("oeuf")
	_shell = _part("oeuf")
	_shell.broken_at(Settings.SHELL.broken)
	_shell.visible = false
	_heart = _part("coeur")
	var crown := Node3D.new()
	crown.position = (_site.egg as Vector3) + Vector3.UP * float(Settings.STORM.lift)
	add_child(crown)
	_storm = MistPuffs.new()
	crown.add_child(_storm)
	_storm.setup(Settings.STORM)
	for k in int(Settings.LAMPS.count):
		var lamp := OmniLight3D.new()
		lamp.omni_attenuation = SiteSettings.LAMP.fall
		lamp.light_specular = SiteSettings.LAMP.specular
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)
	client.dragon_news.connect(_on_news)


## Cette pièce de la montagne ; null si celle-ci n'en a pas.
func _part(part: String, parent: Node3D = self) -> SitePart:
	if not part in _names:
		return null
	var node := SitePart.new()
	parent.add_child(node)
	node.setup(_site.layout, part, _frame, func(p: Vector2) -> float: return _data.surface_at(p.x, p.y))
	_parts.append(node)
	return node


func _build_gate() -> void:
	_gate = _part("porte")
	_wall = StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(Catalog.RAMP_HALF * 2.0 + float(Settings.WALL.beside), Settings.WALL.high, DragonPlan.GATE_DEPTH * 0.5)
	shape.shape = box
	_wall.add_child(shape)
	var at: Vector2 = _site.gate
	var down := DragonPlan.downhill(_site, float(_site.foot) - DragonPlan.GATE_BACK - DragonPlan.GATE_DEPTH * 0.5)
	_wall.position = Vector3(at.x, _data.surface_at(at.x, at.y), at.y)
	_wall.rotation.y = atan2(-down.x, -down.y)
	add_child(_wall)


func _on_news(what: String, info: Dictionary) -> void:
	match what:
		"echo":
			_shake[_statues[info.k]] = Settings.SHAKE.seconds
			if not info.ok:
				_lit.clear()
			elif not info.k in _lit:
				_lit.append(info.k)
				_statues[info.k].wake = Settings.STATUE.flash
				_running[info.k] = 0.0
		"egg":
			_shake[_egg] = Settings.SHAKE.seconds


func _process(delta: float) -> void:
	_time += delta
	var mark: Dictionary = _client.dragon
	# {} : trop loin pour rien percevoir de l'énigme ; une porte vue ouverte le reste.
	var state: int = mark.get("s", DragonQuest.SEALED)
	# Qui lit la stèle connaît l'ordre : les échos déjà donnés s'en déduisent, même pour qui arrive.
	var order: Array = mark.get("order", [])
	if state >= DragonQuest.OPEN or _open:
		_lit.assign(range(_statues.size()))
	elif int(mark.get("lit", 0)) == 0:
		_lit.clear()
	elif not order.is_empty():
		_lit.assign(order.slice(0, int(mark.lit)))
	for k in _statues.size():
		_light(k, k in _lit, delta)
		var rank := order.find(k)
		_figures[k].visible = rank >= 0
		if rank >= 0:
			_figures[k].shift = _frame.basis * (SiteModel.slots(_site.layout)[rank] - SiteModel.frame(_site.layout, "signe_%d" % k).origin)
		if _floating[k] != null:
			_floating[k].shift.y = float(Settings.FLOAT.high) * sin(_time * TAU / float(Settings.FLOAT.seconds) + k * 2.1)
	if state >= DragonQuest.OPEN and not _open:
		_open = true
		_wall.queue_free() # plus rien ne barre le sentier
	_move_gate(delta)
	_storm.emitting = state == DragonQuest.AWAKE
	_beat(state, int(mark.get("egg", 0)), delta)
	for part: SitePart in _shake.keys():
		_shake[part] -= delta
		var left := maxf(_shake[part], 0.0) / float(Settings.SHAKE.seconds)
		part.shake(left * float(Settings.SHAKE.egg if part == _egg else Settings.SHAKE.statue))
		if left <= 0.0:
			_shake.erase(part)
	for part in _parts:
		part.follow(delta, SiteModel.night)
	_light_up(delta)


## Le gardien k, son feu et son cristal, selon que son écho a répondu juste.
func _light(k: int, on: bool, delta: float) -> void:
	var statue := _statues[k]
	statue.wake = move_toward(statue.wake, 1.0 if on else float(Settings.STATUE.rest), delta / float(Settings.STATUE.seconds))
	var trail := _trails[k]
	if on:
		if not _crystals[k].visible:
			trail.wake = 1.0
			_crystals[k].visible = true
			if not _running.has(k): # on arrive après coup : il a déjà couru
				trail.run(statue.foot(), -1.0)
		if _running.has(k):
			_running[k] += float(Settings.TRAIL.speed) * delta
			var done: bool = _running[k] > trail.farthest(statue.foot())
			trail.run(statue.foot(), -1.0 if done else float(_running[k]))
			if done:
				_running.erase(k)
	else:
		_running.erase(k)
		var rest: float = Settings.TRAIL.dull.get(_site.layout, 0.0)
		trail.wake = move_toward(trail.wake, rest, delta / float(Settings.TRAIL.dies))
		_crystals[k].visible = trail.wake > rest and _crystals[k].visible
	if _spinning[k] != null:
		_spinning[k].wake = trail.wake
		_spinning[k].turn = _time * float(Settings.CRYSTAL.spin)
		_spinning[k].shift.y = float(Settings.CRYSTAL.bob) * sin(_time * TAU / float(Settings.CRYSTAL.seconds) + k)


## Chaque feu qui l'atteint la ranime ; l'énigme résolue, elle tremble et s'enfonce.
func _move_gate(delta: float) -> void:
	if not _gate.visible:
		return
	var reached := float(_lit.size() - _running.size()) / _statues.size()
	_gate.wake = move_toward(_gate.wake, float(Settings.GATE.flash) if _open else lerpf(Settings.GATE.rest, 1.0, reached), delta * 2.0)
	if _open:
		_sunk += delta / float(Settings.GATE.seconds)
		_gate.shake(float(Settings.GATE.shake) * (1.0 - _sunk))
		_gate.shift.y = -(_gate.tall() + float(Settings.GATE.deeper)) * _sunk * _sunk
		_gate.visible = _sunk < 1.0


## L'œuf bat, plus fort à chaque coup ; brisé, il s'éteint et le nid s'affaisse.
func _beat(state: int, hits: int, delta: float) -> void:
	_egg.wake = float(Settings.EGG.rest) + _thump(Settings.EGG.beat) * (float(Settings.EGG.pulse) + hits * float(Settings.EGG.each))
	if _heart != null:
		_heart.wake = float(Settings.HEART.rest) + _thump(Settings.HEART.beat) * float(Settings.HEART.pulse)
	_egg.visible = state < DragonQuest.AWAKE
	_shell.visible = not _egg.visible
	if _egg.visible:
		_hatched = -1.0
		return
	_hatched = maxf(_hatched, 0.0) + delta
	_shell.wake = lerpf(Settings.SHELL.flash, Settings.SHELL.rest, minf(_hatched / float(Settings.SHELL.seconds), 1.0))
	_nest.stretch = Vector3.ONE.lerp(Settings.NEST.flat, smoothstep(0.0, float(Settings.NEST.seconds), _hatched))


## Un cœur qui bat toutes les « every » secondes : de 0 à 1.
func _thump(every: float) -> float:
	var out := 0.0
	for beat: Array in Settings.THUMP:
		var off := (fposmod(_time - float(beat[0]) + every * 0.5, every) - every * 0.5) / float(Settings.THUMP_SECONDS)
		out = maxf(out, float(beat[1]) * exp(-off * off))
	return out


## Les vraies lumières vont aux pièces allumées les plus proches de la caméra.
func _light_up(delta: float) -> void:
	_choice -= delta
	if _choice <= 0.0:
		_choice = Settings.LAMPS.every
		_bright.clear()
		var eye := get_viewport().get_camera_3d()
		if eye != null and BodyLights.allowed:
			var near := func(part: SitePart) -> float: return part.foot().distance_to(eye.global_position)
			_bright.assign(_parts.filter(func(part: SitePart) -> bool:
				return part.is_visible_in_tree() and not part.lamp().is_empty() and near.call(part) < float(Settings.LAMPS.reach)))
			_bright.sort_custom(func(a: SitePart, b: SitePart) -> bool: return near.call(a) < near.call(b))
	for k in _lamps.size():
		var lamp: Array = _bright[k].lamp() if k < _bright.size() else []
		_lamps[k].visible = not lamp.is_empty()
		if _lamps[k].visible:
			_lamps[k].global_position = lamp[0]
			_lamps[k].light_color = lamp[1]
			_lamps[k].omni_range = lamp[2]
			_lamps[k].light_energy = float(lamp[3]) * float(SiteSettings.LAMP.energy) * lerpf(BodyLights.DAY, 1.0, SiteModel.night)
