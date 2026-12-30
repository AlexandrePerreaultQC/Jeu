extends Node3D
## La salle d'attente en mer : le groupe sur le pont d'un grand navire qui fait le tour d'une île,
## visible derrière lui (docs/lobby-bateau.md). Apparence seule : rien ici ne parle au serveur.

const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")
const Route := preload("res://src/view/voyage/voyage_route.gd")
const ShipView := preload("res://src/view/voyage/ship_view.gd")
const CrewView := preload("res://src/view/voyage/crew_view.gd")

var camera := Camera3D.new()
var crew := CrewView.new()
var ship: ShipView
var panel_share := 0.0 ## part gauche de l'écran prise par les menus : l'équipage se cadre à côté

var _route: Route
var _view: IslandView
var _ambience: Ambience
var _way := 0.0
var _clock := 0.0
var _middle := Settings.MIDDLE
var _back := 0.0


## view : l'île déjà bâtie, sans parent ; elle part avec ce nœud.
func setup(data: IslandData, view: IslandView) -> void:
	_view = view
	add_child(view)
	_ambience = Ambience.new()
	add_child(_ambience)
	_ambience.setup(data, view, Weather.new())
	_ambience.haze = Settings.HAZE
	_ambience.freeze({"hour": Settings.HOUR, "night": Weather.night_at_hour(Settings.HOUR), "kind": "clair",
			"rain": 0.0, "fog": 0.0, "cloud": Settings.CLOUD})
	_route = Route.new(data)
	_way = _route.length * Settings.START
	ship = ShipView.new()
	add_child(ship)
	ship.deck.add_child(crew)
	crew.dressed.connect(func(look: String) -> void: ship.wear(Cosmetics.decode(look).crest))
	for k in Settings.SAILORS.size():
		var sailor := FighterView.new()
		sailor.delay = 0.0
		ship.deck.add_child(sailor)
		sailor.setup({"id": k, "pos": Settings.SAILORS[k][0], "heading": Settings.SAILORS[k][1], "speed": 0.0,
				"weapon": "fists"})
	camera.fov = Settings.FOV
	camera.far = 5000.0
	add_child(camera)
	camera.make_current()
	advance(0.0)


## Rend la vue de l'île, sans parent : la partie la reprend. Ce nœud doit partir aussitôt.
func release_view() -> IslandView:
	set_process(false)
	remove_child(_view)
	return _view


## Le ciel du moment, pour les sons (ambient_sounds.gd).
func sky() -> Ambience:
	return _ambience


func _process(delta: float) -> void:
	advance(delta)


func advance(delta: float) -> void:
	_clock += delta
	_way += Settings.SPEED * delta
	ship.transform = _route.at(_way)
	ship.advance(delta)
	_film(delta)
	_ambience.update(_clock, delta, camera.global_position, camera.global_position)


## D'abord le navire entier, puis l'équipage, d'aussi près que son nombre le permet.
func _film(delta: float) -> void:
	var span := crew.span()
	var soon := 1.0 if delta <= 0.0 or _clock < Settings.ARRIVAL.hold else 1.0 - exp(-1.5 * delta)
	_middle = lerpf(_middle, span.x, soon)
	_back = lerpf(_back, maxf(span.y - Settings.WIDE_FROM, 0.0) * Settings.WIDE_STEP, soon)
	var aim := Vector3(Settings.ROWS[0][0], Settings.DECK + Settings.AIM_HEIGHT, _middle)
	var eye := Vector3(aim.x, Settings.DECK, _middle) + Settings.EYE + Vector3(-_back, _back * 0.18, 0.0)
	eye.z += sin(_clock * TAU * Settings.DRIFT.y) * Settings.DRIFT.x
	var k := smoothstep(0.0, 1.0, (_clock - Settings.ARRIVAL.hold) / Settings.ARRIVAL.seconds)
	eye = (Settings.ARRIVAL.eye as Vector3).lerp(eye, k)
	aim = (Settings.ARRIVAL.aim as Vector3).lerp(aim, k)
	camera.transform = ship.transform * Transform3D(Basis.IDENTITY, eye).looking_at(aim)
	# Le milieu de l'image glisse vers la partie que les menus laissent libre.
	var screen := get_viewport().get_visible_rect().size
	var half := tan(deg_to_rad(Settings.FOV) * 0.5) * screen.x / maxf(screen.y, 1.0)
	camera.h_offset = -panel_share * half * eye.distance_to(aim)
