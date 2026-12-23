extends SceneTree
## Images des paroles des habitants (docs/paroles.md), en 1280x720 et 1920x1080.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_talk.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const SpeechView := preload("res://src/view/speech_view.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

const SIZES: Array[Vector2i] = [Vector2i(1280, 720), Vector2i(1920, 1080)]
const LOGICAL := Vector2i(1600, 900) ## la taille de l'interface (project.godot)

class FakePlayer extends Node3D:
	var crouching := false


var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _client := MatchClient.new()
var _creatures: CreaturesView
var _speech: SpeechView
var _player := FakePlayer.new()
var _body: Node3D
var _data
var _out := "captures"
var _night := false


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_data = IslandGenerator.generate(seed_value)
	_client.data = _data
	_client.match_seed = 1
	_viewport = SubViewport.new()
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.size = SIZES[0]
	_viewport.size_2d_override = LOGICAL
	_viewport.size_2d_override_stretch = true
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_viewport)
	var island := IslandView.new()
	_viewport.add_child(island)
	island.build(_data)
	_camera = Camera3D.new()
	_camera.fov = 65.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	_camera.make_current()
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(_data, island, weather)
	_creatures = CreaturesView.new()
	_viewport.add_child(_creatures)
	_creatures.setup(_client)
	_viewport.add_child(_player)
	_body = load("res://src/view/fighter_view.gd").new()
	_viewport.add_child(_body)
	_speech = SpeechView.new()
	_viewport.add_child(_speech)
	_speech.setup(_data, _client, _player, _creatures)

	var centre := _open_place()
	# Accueil : un fermier et un pauvre face à moi.
	await _scene("accueil", centre, [["farmer", Vector2(-2.0, -5.0)], ["pauper", Vector2(2.6, -6.5)]],
			func(c: Array) -> void:
				_speech.director.say(c[0], "welcome", _player.position))
	await _scene("garde", centre, [["soldier", Vector2(-1.8, -4.5)], ["militia", Vector2(3.0, -6.0)]],
			func(c: Array) -> void:
				_speech.director.say(c[0], "warn_weapon", _player.position)
				_speech.director.say(c[1], "calm", _player.position))
	await _scene("marchand", centre, [["merchant", Vector2(-1.4, -4.5)], ["pedlar", Vector2(3.2, -7.0)]],
			func(c: Array) -> void:
				_speech.director.say(c[0], "hail", _player.position)
				_speech.director.say(c[1], "hail", _player.position))
	await _scene("conversation", centre, [["militia", Vector2(-1.6, -7.0)], ["farmer", Vector2(1.6, -7.0)]],
			func(c: Array) -> void:
				_speech.director._start_talk(c[0], c[1], 3))
	_night = true
	await _scene("nuit", centre, [["farmer", Vector2(-2.2, -5.5)], ["soldier", Vector2(2.4, -6.0)]],
			func(c: Array) -> void:
				_speech.director.say(c[0], "night", Vector3.INF)
				_speech.director.say(c[1], "night", Vector3.INF))
	quit()


## Un endroit plat et dégagé au bord du plus beau village.
func _open_place() -> Vector3:
	for v in _data.villages:
		if v.tier != 2:
			continue
		for k in 200:
			var p: Vector2 = v.pos + Vector2.from_angle(k * 0.7) * (v.radius * 0.5 + k * 0.2)
			var ground := _speech.director.ground
			var clear := ground.is_free(p.x, p.y)
			for dx: float in [-3.0, 0.0, 3.0]:
				for dz: float in [-8.0, -4.0, 0.0, 4.0]:
					clear = clear and ground.is_free(p.x + dx, p.y + dz) \
							and absf(_data.height_at(p.x + dx, p.y + dz) - _data.height_at(p.x, p.y)) < 0.5 \
							and ground.homes.at(p.x + dx, p.y + dz).is_empty()
			if clear:
				return Vector3(p.x, _data.height_at(p.x, p.y), p.y)
	return Vector3.ZERO


func _scene(name: String, at: Vector3, who: Array, talk: Callable) -> void:
	_player.position = at
	_body.setup({"id": 1, "pos": at, "heading": 0.0, "weapon": "sword" if name == "garde" else "fists"})
	_client.creatures.clear()
	await create_timer(0.6).timeout
	var list: Array = []
	for k in who.size():
		var offset: Vector2 = who[k][1]
		var p := at + Vector3(offset.x, 0, offset.y)
		p.y = _data.height_at(p.x, p.z)
		var stats: Dictionary = Catalog.KINDS[who[k][0]]
		var to := at - p
		var info := {"id": 1001 + k + name.length() * 7, "kind": who[k][0], "pos": p,
				"heading": atan2(-to.x, -to.z), "speed": 0.0, "weapon": stats.get("weapon", "fists"),
				"armor": stats.get("armor", 0), "shield": stats.get("shield", 0)}
		if name == "conversation": # de trois quarts : ils vont se tourner l'un vers l'autre
			info.heading = PI + (0.7 if k == 0 else -0.7)
		_client.creatures[info.id] = info
		list.append(info)
	_camera.look_at_from_position(at + Vector3(1.0, 2.9, 3.6), at + Vector3(0, 1.3, -5.0))
	var sky := {"hour": 23.0 if _night else 11.0, "night": 1.0 if _night else 0.0, "rain": 0.0,
			"fog": 0.0, "cloud": 0.12, "kind": "clair"}
	_ambience.freeze(sky)
	_ambience.update(0.0, 0.0, at, _camera.global_position)
	_speech.director.clear()
	_speech.director.bubbles.clear()
	await process_frame
	await process_frame
	_speech.director._think = 1000.0 # rien d'autre que ce qu'on demande
	talk.call(list)
	for b: Dictionary in _speech.director.bubbles:
		b.until = INF # le rendu logiciel est lent : la bulle doit attendre l'image
	for size in SIZES:
		_viewport.size = size
		_viewport.size_2d_override = LOGICAL
		for k in 20:
			await process_frame
		var file := "%s/paroles_%s_%d.png" % [_out, name, size.y]
		_viewport.get_texture().get_image().save_png(file)
		print("Image : ", file, "  ", _speech.shown().map(func(b: Dictionary) -> String: return b.text))
	_speech.director._think = 0.0
