extends SceneTree
## Lumières du soir : tirage toujours le même pour une île, allumées la nuit et éteintes le
## jour, aucune lumière dynamique en affichage léger, jamais plus que le nombre prévu.
## godot --headless --path . -s tests/lights_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Generator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Sky3D := preload("res://src/view/sky_settings.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Settings := preload("res://src/view/light_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


func _run() -> void:
	await process_frame
	var data: IslandData = Generator.generate(1)
	var plan := LightPlan.make(data)
	_determinism(data, plan)
	_hours(data, plan)
	for key: String in DisplaySettings.PRESETS:
		await _scene(data, key)
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ lumières : %s (%d vitres, %d halos, %d torches, %d braseros, %d échec(s), %d erreur(s))" % [
			"ÉCHEC" if failed else "OK", plan.panes.size(), plan.halos.size(), plan.torches.size(),
			plan.fires.size(), _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


func _determinism(data: IslandData, plan: Dictionary) -> void:
	seed(12345) # le hasard global ne doit rien changer
	_check(str(LightPlan.make(Generator.generate(1))) == str(plan), "même île : mêmes lumières")
	_check(str(LightPlan.make(Generator.generate(2)).panes) != str(plan.panes), "autre île : autres fenêtres")
	var before := str(data.buildings)
	LightPlan.make(data)
	_check(str(data.buildings) == before, "le tirage des lumières ne change pas l'île")


func _count(list: Array, hour: float) -> int:
	var late := LightPlan.evening(hour)
	return list.filter(func(e: Dictionary) -> bool: return LightPlan.power(e.at, late) > 0.0).size()


func _hours(data: IslandData, plan: Dictionary) -> void:
	_check(not plan.panes.is_empty() and not plan.torches.is_empty() and not plan.fires.is_empty(),
			"fenêtres, torches et braseros prévus")
	for hour: float in [6.5, 8.0, 11.0, 12.0, 15.0, 17.5]:
		for list: String in ["panes", "torches", "fires"]:
			_check(_count(plan[list], hour) == 0, "%s allumés à %.1f h" % [list, hour])
	_check(_count(plan.panes, 21.0) > plan.panes.size() * 0.8, "fenêtres éteintes à 21 h")
	_check(_count(plan.torches, 21.0) == plan.torches.size(), "torches éteintes à 21 h")
	_check(_count(plan.torches, 3.0) == plan.torches.size(), "torches éteintes à 3 h")
	var late := _count(plan.panes, 3.0)
	_check(late > 0 and late < _count(plan.panes, 21.0), "à 3 h, seules quelques maisons veillent")
	_check(Weather.night_at_hour(17.5) < 0.01, "les heures suivent celles de la météo")
	# Seules les maisons de village éclairent leurs fenêtres, et pas toutes.
	var homes := {}
	for p: Dictionary in plan.panes:
		homes[p.home] = true
		_check(data.buildings[p.home].has("village"), "fenêtre éclairée hors d'un village")
	var village := data.buildings.filter(func(b: Dictionary) -> bool: return b.has("village")).size()
	_check(homes.size() > village * 0.3 and homes.size() < village, "part des maisons qui veillent")


func _sky(hour: float) -> Dictionary:
	return {"hour": hour, "night": Weather.night_at_hour(hour), "rain": 0.0, "fog": 0.0, "cloud": 0.1,
			"kind": "clair"}


func _lamps_lit(node: Node) -> int:
	return node.find_children("*", "OmniLight3D", true, false).filter(
			func(l: OmniLight3D) -> bool: return l.visible).size()


## Ombres et soleil dans la brume ne s'éteignent jamais tout à fait, même entre soleil et lune : sinon le moteur
## prépare tout le décor une seconde fois, et l'image se fige.
func _same_shaders(ambience: Ambience, view: IslandView, key: String) -> void:
	var darkest := INF
	for step in 21: # du jour à la nuit, par beau temps puis sous l'averse
		for rain: float in [0.0, 1.0]:
			var state := _sky(20.0)
			state.night = step / 20.0
			state.rain = rain
			state.cloud = rain
			ambience.freeze(state)
			ambience.update(0.0, 1.0, Vector3.UP * 50.0, Vector3.UP * 50.0)
			darkest = minf(darkest, view.sun.light_energy)
			_check(view.sun.shadow_enabled == bool(view.display.shadows), "%s : ombres coupées, nuit %.2f" % [key, state.night])
			_check(view.environment.fog_sun_scatter >= Sky3D.LEAST_SCATTER, "%s : brume sans soleil, nuit %.2f" % [key, state.night])
	_check(darkest < 0.01, "%s : le soleil s'éteint bien pendant l'essai (%.3f)" % [key, darkest])


func _scene(data: IslandData, key: String) -> void:
	var display: Dictionary = DisplaySettings.PRESETS[key]
	var view := IslandView.new()
	view.display = display
	root.add_child(view)
	view.build(data)
	var weather := Weather.new()
	weather.setup(data.seed_value, 0)
	var ambience := Ambience.new()
	root.add_child(ambience)
	ambience.setup(data, view, weather)
	var lights := LightsView.new()
	root.add_child(lights)
	lights.setup(data, display)
	var most := int(display.house_lamps) + int(display.hall_lamps) + int(display.outdoor_lights)
	var made := ambience.find_children("*", "OmniLight3D", true, false).size() \
			+ lights.find_children("*", "OmniLight3D", true, false).size()
	_check(made == most, "%s : %d lumières créées au lieu de %d" % [key, made, most])
	if key == "leger":
		_check(made == 0, "affichage léger : aucune lumière dynamique")
	var glows := lights.find_children("*", "MultiMeshInstance3D", true, false).filter(
			func(n: Node) -> bool: return (n as MultiMeshInstance3D).multimesh.use_custom_data)
	_check(not glows.is_empty(), "%s : halos et vitres en MultiMesh" % key)
	# Près d'une torche, d'une porte du château et de maisons : de jour, puis de nuit.
	var outdoor := 0
	for eye: Vector3 in [lights.plan.torches[0].pos, lights.plan.torches[-1].pos,
			Vector3(0, data.castle_y + 3.0, IslandData.CASTLE_HALF + 4.0), lights.plan.fires[0].pos]:
		for hour: float in [13.0, 23.0]:
			ambience.freeze(_sky(hour))
			ambience.update(0.0, 1.0, eye, eye)
			lights.update(1.0, eye, ambience.sky_now)
			var shown := glows.filter(func(n: Node) -> bool: return (n as Node3D).visible).size()
			_check(shown == (0 if hour == 13.0 else glows.size()), "%s : lueurs à %.0f h" % [key, hour])
			_check(_lamps_lit(lights) <= int(display.outdoor_lights), "%s : trop de lumières dehors" % key)
			_check(_lamps_lit(ambience) + _lamps_lit(lights) <= most, "%s : trop de lumières" % key)
			if hour == 13.0:
				_check(_lamps_lit(lights) == 0, "%s : torche allumée en plein jour" % key)
			else:
				outdoor = maxi(outdoor, _lamps_lit(lights))
	_check(outdoor == int(display.outdoor_lights), "%s : lumières de nuit près des torches" % key)
	_same_shaders(ambience, view, key)
	for node: Node in [lights, ambience, view]:
		node.free()
	await process_frame
