extends Node3D
## Point d'entrée : génère une île dans un fil à part, puis y place le joueur.
## Options après « -- » : --seed=N

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Player := preload("res://src/player/player.gd")
const Hud := preload("res://src/ui/hud.gd")
const VIEW_PATH := "res://src/world/island_view.gd"

var data: IslandData
var player: Player
var _view: Node3D
var _hud: CanvasLayer
var _loading: CanvasLayer
var _thread: Thread
var _view_script: GDScript
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	if ResourceLoader.exists(VIEW_PATH):
		var script: GDScript = load(VIEW_PATH)
		if script.can_instantiate():
			_view_script = script
	_build_loading_screen()
	var seed_value := _random_seed()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed=") and arg.substr(7).is_valid_int():
			seed_value = arg.substr(7).to_int()
	new_island(seed_value)


func _random_seed() -> int:
	return _rng.randi_range(1, 999999)


## Remplace l'île courante. Sans effet si une génération est déjà en cours.
func new_island(seed_value: int) -> void:
	if _thread != null:
		return
	_free_island()
	_loading.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_thread = Thread.new()
	_thread.start(_generate.bind(seed_value))


## Exécuté dans le fil : aucune manipulation de la scène ici.
func _generate(seed_value: int) -> Dictionary:
	var island := IslandGenerator.generate(seed_value)
	var map: Image = null
	if _view_script != null:
		map = _view_script.map_image(island)
	return {"data": island, "map": map}


func _process(_delta: float) -> void:
	if _thread == null or _thread.is_alive():
		return
	var result: Dictionary = _thread.wait_to_finish()
	_thread = null
	_show_island(result.data, result.map)


func _show_island(island: IslandData, map: Image) -> void:
	data = island
	if _view_script != null:
		_view = _view_script.new()
		add_child(_view)
		_view.build(data)
	else:
		push_warning("island_view.gd absent ou invalide : l'île n'est pas affichée.")
		_view = Node3D.new()
		add_child(_view)
	_add_missing_lights()

	player = Player.new()
	player.data = data
	add_child(player)
	var spawn := data.spawns[_rng.randi_range(0, data.spawns.size() - 1)]
	player.place(spawn + Vector3.UP * 0.3, Vector3(0, data.castle_y, 0))

	_hud = Hud.new()
	add_child(_hud)
	_hud.setup(data, player, map)
	_loading.visible = false


## Éclairage de secours, seulement si la vue n'en fournit pas. Libéré avec l'île.
func _add_missing_lights() -> void:
	if _view.find_children("*", "DirectionalLight3D", true, false).is_empty():
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-50, -35, 0)
		sun.shadow_enabled = true
		_view.add_child(sun)
	if _view.find_children("*", "WorldEnvironment", true, false).is_empty():
		var env := Environment.new()
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0.55, 0.72, 0.9)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.6, 0.65, 0.75)
		var world := WorldEnvironment.new()
		world.environment = env
		_view.add_child(world)


func _free_island() -> void:
	for node: Node in [_hud, player, _view]:
		if node != null:
			remove_child(node)
			node.queue_free()
	_hud = null
	player = null
	_view = null
	data = null


func _build_loading_screen() -> void:
	_loading = CanvasLayer.new()
	_loading.layer = 10
	add_child(_loading)
	var back := ColorRect.new()
	back.color = Color(0.07, 0.11, 0.16)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(back)
	var label := Label.new()
	label.text = "Génération de l'île…"
	label.add_theme_font_size_override("font_size", 42)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(label)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo \
			and (event.keycode == KEY_R or event.physical_keycode == KEY_R):
		new_island(_random_seed())


func _exit_tree() -> void:
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
