extends Node
## Les ambiances en boucle : vent, mer, pluie, oiseaux, grillons, village, forge, brume, feu, rafales du dragon.
## Chacune suit une mesure de la partie, entre 0 et 1, et se fond doucement.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const Library := preload("res://src/audio/sound_library.gd")
const Settings := preload("res://src/audio/sound_settings.gd")
const Surface := preload("res://src/audio/surface.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const Massif := preload("res://src/world/massif.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")

const EVERY := 0.25    ## secondes entre deux mesures
const SILENT := 0.002  ## en deçà, la boucle s'arrête
## Ciel sans affichage d'heure ni de météo : plein jour au sec.
const CALM := {"night": 0.0, "rain": 0.0}

var levels := {}  ## nom de la mesure -> valeur voulue
var current := {} ## nom de la boucle -> niveau en cours

var _data: IslandData
var _client: MatchClient
var _body: Node3D
var _surface: Surface
var _library: Library
var _sky_source: Node ## la vue « ambience », qui porte sky_now et l'heure (clock)
var _players := {}
var _fires: Array = [] ## torches et braseros : {pos, at (heures)}
var _wait := 0.0


func setup(data: IslandData, client: MatchClient, body: Node3D, surface: Surface,
		library: Library, sky_source: Node) -> void:
	_data = data
	_client = client
	_body = body
	_surface = surface
	_library = library
	_sky_source = sky_source
	var lights := LightPlan.make(data)
	_fires = lights.torches + lights.fires
	for name: String in Catalog.LOOPS:
		var player := AudioStreamPlayer.new()
		player.bus = Settings.AMBIENCE
		add_child(player)
		_players[name] = player
		current[name] = 0.0


## Toutes les mesures, à cet endroit, sous ce ciel. mist : {radius} de la partie, {} sans ; clock : son heure.
static func measure(data: IslandData, pos: Vector3, sky: Dictionary, mist: Dictionary,
		indoors: bool, fires: Array = [], clock := 0.0) -> Dictionary:
	var set_up := Catalog.AMBIENCE
	var night: float = sky.get("night", 0.0)
	var rain: float = sky.get("rain", 0.0)
	var inland := data.inland[data.index_at(pos.x, pos.z)]
	var here := Vector2(pos.x, pos.z)
	var village := 0.0
	var forge := 0.0
	for v in data.villages:
		var out := here.distance_to(v.pos) - float(v.radius)
		village = maxf(village, 1.0 - smoothstep(set_up.village_near, set_up.village_far, out))
		if v.tier >= set_up.forge_tier:
			forge = maxf(forge, 1.0 - smoothstep(set_up.forge_near, set_up.forge_far, out))
	var haze := 0.0
	if not mist.is_empty():
		haze = 1.0 - smoothstep(0.0, set_up.mist_near, float(mist.radius) - here.length())
	var roof: float = set_up.indoor if indoors else 1.0
	roof *= lerpf(1.0, set_up.cave, Massif.under_rock(data, pos)) # sous la roche
	var flames := 0.0
	for fire: Dictionary in fires:
		if fire.at == LightPlan.ALWAYS or night >= set_up.fire_night:
			var far: float = pos.distance_to(fire.pos)
			flames = maxf(flames, 1.0 - smoothstep(set_up.fire_near, set_up.fire_far, far))
	var gale := DragonWind.heard(data.dragon, pos, clock)
	return {
		"gust": gale.x,
		"howl": gale.y,
		"wind": clampf(set_up.wind_base + maxf(pos.y, 0.0) / set_up.wind_height
				+ rain * set_up.wind_rain, 0.0, 1.0) * roof,
		"sea": (1.0 - smoothstep(0.0, set_up.shore, inland)) * roof,
		"rain": rain * roof,
		# Les oiseaux se taisent la nuit, sous la pluie, et sont rares sur la plage.
		"birds": (1.0 - night) * clampf(1.0 - rain * set_up.birds_rain, 0.0, 1.0)
				* lerpf(set_up.birds_shore, 1.0, smoothstep(set_up.birds_from, set_up.birds_full, inland)) * roof,
		"crickets": night * clampf(1.0 - rain * set_up.crickets_rain, 0.0, 1.0) * roof,
		"village": village * lerpf(1.0, set_up.village_night, night),
		"forge": forge * (1.0 - night),
		"mist": haze,
		"fire": flames,
	}


func _process(delta: float) -> void:
	if not is_instance_valid(_body) or not _body.is_inside_tree():
		return
	_wait -= delta
	var clock: float = _sky_source.get("clock") if is_instance_valid(_sky_source) else 0.0
	var pos := _body.global_position
	# Mort, on entend l'endroit qu'on regarde.
	if _client != null and not _client.me.alive and not _client.watch.is_empty():
		pos = _client.watch.pos
	if _wait <= 0.0:
		_wait = EVERY
		var sky: Dictionary = CALM
		if is_instance_valid(_sky_source) and not (_sky_source.get("sky_now") as Dictionary).is_empty():
			sky = _sky_source.get("sky_now")
		var mist: Dictionary = {} if _client == null else _client.mist
		levels = measure(_data, pos, sky, mist, _surface.indoors(pos), _fires, clock)
	else: # une rafale arrive plus vite que cela
		var gale := DragonWind.heard(_data.dragon, pos, clock)
		levels.gust = gale.x
		levels.howl = gale.y
	for name: String in Catalog.LOOPS:
		_blend(name, delta)


func _blend(name: String, delta: float) -> void:
	var entry: Dictionary = Catalog.LOOPS[name]
	var target: float = levels.get(entry.level, 0.0)
	current[name] = move_toward(current[name], target, delta / float(entry.get("fade", Catalog.AMBIENCE.fade)))
	var player: AudioStreamPlayer = _players[name]
	if current[name] <= SILENT:
		if player.playing:
			player.stop()
		return
	player.volume_db = float(entry.volume) + linear_to_db(current[name])
	if not player.playing:
		var variants := _library.get_variants(name)
		if variants.is_empty():
			return
		player.stream = variants[0]
		player.play()
