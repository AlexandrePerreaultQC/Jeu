extends SceneTree
## Durée du chargement, étape par étape, et du décor selon le nombre de cœurs employés.
## godot --headless --path . -s tools/bench_load.gd -- [--seed=1]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

var _since := 0


func _initialize() -> void:
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
	_since = Time.get_ticks_msec()
	var data := IslandGenerator.generate(seed_value)
	_say("génération")
	MatchServer.new().start(data, 1, 1)
	_say("préparation de la partie")
	IslandView.map_image(data)
	_say("carte")
	for lanes: int in [1, 2, 4, 6, 8, -1]:
		var view := IslandView.new()
		view.display = DisplaySettings.resolve(DisplaySettings.DEFAULT)
		IslandView.lanes = lanes
		root.add_child(view)
		_since = Time.get_ticks_msec()
		view.build(data)
		_say("décor, %s cœur(s)" % ("tous les" if lanes < 0 else str(lanes)))
		view.free()
	quit()


func _say(what: String) -> void:
	print("BANC %-28s %5d ms" % [what, Time.get_ticks_msec() - _since])
	_since = Time.get_ticks_msec()
