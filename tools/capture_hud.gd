extends SceneTree
## Images de l'écran de partie (avec un client rempli à la main) et des écrans du menu, en
## français et en anglais.
## xvfb-run -a -s "-screen 0 1920x1080x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --path . -s tools/capture_hud.gd -- --out=/tmp/ui [--only=hud,menus] [--langues=fr,en] \
##     [--tailles=1280x720,1920x1080]

const Match := preload("res://tools/capture_match.gd")
const Language := preload("res://src/text/language.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")

var _out := "/tmp/ui"
var _only := PackedStringArray()
var _sizes: Array[Vector2i] = [Vector2i(1280, 720), Vector2i(1920, 1080)]
var _languages := PackedStringArray(["fr", "en"])
var _viewport: SubViewport
var _camera: Camera3D
var _data
var _map: Image
var _player: Node3D
var _client
var _hud: CanvasLayer
var _spot := Vector3.ZERO
var _forward := Vector3.FORWARD
var _suffix := ""


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		if arg.begins_with("--out="):
			_out = value
		elif arg.begins_with("--only="):
			_only = value.split(",")
		elif arg.begins_with("--langues="):
			_languages = value.split(",")
		elif arg.begins_with("--tailles="):
			_sizes.clear()
			for size: String in value.split(","):
				_sizes.append(Vector2i(size.get_slice("x", 0).to_int(), size.get_slice("x", 1).to_int()))
	DirAccess.make_dir_recursive_absolute(_out)
	var island_view: GDScript = load("res://src/world/island_view.gd")
	_data = load("res://src/world/island_generator.gd").generate(1)
	_map = island_view.map_image(_data)
	_viewport = SubViewport.new()
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_viewport.size_2d_override_stretch = true
	root.add_child(_viewport)
	var island: Node3D = island_view.new()
	_viewport.add_child(island)
	island.build(_data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	_find_spot()
	for language in _languages:
		Language.apply(language)
		for size in _sizes:
			_viewport.size = size
			_viewport.size_2d_override = Vector2i(1600, 900) # comme l'étirement du jeu
			_suffix = "_%s_%d" % [language, size.y]
			if _wanted("hud"):
				await _hud_shots()
			if _wanted("menus"):
				await _menus()
	if _wanted("icones"):
		await _icons()
	quit()


func _wanted(what: String) -> bool:
	return _only.is_empty() or what in _only


func _start() -> void:
	_player = load("res://src/player/player.gd").new()
	_player.local_control = false
	_player.data = _data
	_viewport.add_child(_player)
	_player.set_physics_process(false)
	_player.place(_spot, _spot + _forward * 10.0)
	_client = load("res://src/net/match_client.gd").new()
	_client.data = _data
	_client.my_id = 1
	_client.time = 312.0
	_client.alive = 34
	_client.fighter_count = 50
	_client.mist = {"radius": 900.0, "next_radius": 800.0, "left": 48.0, "shrinking": true, "damage": 1.0}
	_client.me = Match.fake_me()
	_hud = load("res://src/ui/hud.gd").new()
	_hud.can_choose = true
	_hud.extra_choices = [["training", "Entraînement"]]
	_viewport.add_child(_hud)
	_hud.setup(_data, _player, _map, _client)
	var yaw := Transform3D(Basis(Vector3.UP, atan2(-_forward.x, -_forward.z)), _spot + Vector3.UP * 1.7)
	_camera.transform = yaw * Transform3D(Basis(Vector3.RIGHT, -0.15), Vector3.ZERO) \
			* Transform3D(Basis.IDENTITY, Vector3(0, 0, 5.0))
	_camera.make_current()


func _stop() -> void:
	for node: Node in [_hud, _player]:
		_viewport.remove_child(node)
		node.queue_free()


func _feed() -> void:
	_client.names = {7: "Guillaume", 12: "Aliénor"}
	_client.fighter_died.emit(12, 7, "crossbow", 36)
	_client.fighter_died.emit(20, 0, "mist", 35)
	_client.fighter_died.emit(9, 1, "troll_club", 34)
	_client.convoy_news.emit("start")


func _hud_shots() -> void:
	# Début de partie : rappel court, épée et arc, armure.
	_start()
	_client.me.merge({"shield": 1, "boots": 2, "weapons": ["sword", "bow"]}, true)
	_feed()
	_hud._banner_time = 0.0
	await _save("depart")
	var pause: CanvasLayer = load("res://src/ui/pause_menu.gd").new()
	_viewport.add_child(pause)
	pause.show_stats(34, 3, "5:12")
	pause.open()
	await _save("menu_echap")
	_viewport.remove_child(pause)
	pause.queue_free()
	_stop()
	# Chargé : caché, accroupi, à cheval, allié, recherché, soin, arme pas prête.
	_start()
	_client.me.merge({"shield": 3, "boots": 3, "armor": 3, "hp": 44.0, "stamina": 18.0, "hidden": true,
			"crouched": true, "slot": 1, "weapons": ["leech_blade", "troll_club"], "arrows": 0,
			"stowed_cooldown": 1.4, "wanted": true, "wanted_left": 33.0, "mount": "horse",
			"mount_hp": 40.0, "heal_left": 2.0, "heal_item": "potion",
			"supplies": {"bandage": 3, "food": 0, "potion": 2}}, true)
	_client.allies = {2: {"id": 2, "pos": _spot + _forward * 30.0, "alive": true, "hp": 71.0,
			"weapons": ["mace", "bow"], "slot": 0}}
	_feed()
	_client.gates_open = true
	_client.gates_opened.emit()
	_client.headshot.emit(2, 1)
	await _save("charge")
	_stop()
	# Étal du marchand, sur la brume, luth en main.
	_start()
	_client.me.merge({"weapons": ["lute", "crossbow"], "shield": 2, "trade": _trade()}, true)
	_client.mist.radius = 20.0
	_player.trading = true
	await _save("marchand")
	_stop()
	# Butin à portée, aide complète.
	_start()
	_client.loot[1] = {"id": 1, "kind": "weapon", "item": "lordblade", "amount": 0, "pos": _spot}
	_hud._help_full = true
	_hud._fill_help()
	await _save("aide")
	_stop()
	_start()
	var key := InputEventKey.new()
	key.keycode = KEY_M
	key.pressed = true
	_hud._unhandled_input(key)
	await _save("carte")
	_stop()
	# Allié qui se bat encore.
	_start()
	_client.me.alive = false
	_client.watch = {"id": 2, "ally": false, "hp": 55.0, "armor": 2, "boots": 1, "weapon": "spear", "kills": 3}
	_feed()
	await _save("spectateur")
	_stop()
	# Fin.
	_start()
	await _frames(3)
	_client.me.alive = false
	_client.me.rank = 13
	_client.me.kills = 4
	_client.names = {7: "Guillaume"}
	_client.fighter_died.emit(1, 7, "crossbow", 13)
	_hud.records_text = "Records : 12 parties jouées, meilleur rang 2, 6 éliminations"
	_hud.new_records = PackedStringArray(["Éliminations"])
	_hud.new_challenges = ["wall", "endure"]
	_client.stats = {"kills": 4.0, "damage": 312.0, "time": 640.0}
	await _save("fin")
	_stop()


func _trade() -> Dictionary:
	var catalog: GDScript = load("res://src/creatures/creature_catalog.gd")
	var trading: GDScript = load("res://src/game/trading.gd")
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	for kind: String in catalog.KINDS:
		if catalog.KINDS[kind].has("stall"):
			return {"kind": kind, "deals": trading.stock(kind, rng)}
	return {}


## Un terrain dégagé au bord d'un village, face à lui.
func _find_spot() -> void:
	for village in _data.villages:
		if village.tier == 2:
			var out := Vector3(1, 0, 0)
			_spot = Vector3(village.pos.x, 0, village.pos.y) + out * (village.radius + 8.0)
			_spot.y = _data.height_at(_spot.x, _spot.z)
			_forward = -out
			return


func _menus() -> void:
	var menu: CanvasLayer = load("res://src/ui/main_menu.gd").new()
	_viewport.add_child(menu)
	menu.setup([["Personnage", "P", func() -> void: pass]], [["Héberger en réseau", "H", func() -> void: pass]],
			[["training", "Entraînement"]])
	await _save("menu")
	_viewport.remove_child(menu)
	menu.queue_free()

	var wardrobe: CanvasLayer = load("res://src/ui/wardrobe.gd").new()
	await _screen("personnage", wardrobe, func() -> void: wardrobe.open(Cosmetics.default_look()))
	var challenges: CanvasLayer = load("res://src/ui/challenge_panel.gd").new()
	await _screen("defis", challenges, func() -> void: challenges.open({}))
	var settings: CanvasLayer = load("res://src/ui/match_settings_panel.gd").new()
	await _screen("reglages", settings, func() -> void: settings.open({}))
	var controls: CanvasLayer = load("res://src/ui/controls_panel.gd").new()
	await _screen("controles", controls, func() -> void: controls.open())
	var sound: CanvasLayer = load("res://src/ui/sound_panel.gd").new()
	await _screen("son", sound, func() -> void: sound.open({}))
	var lobby: CanvasLayer = load("res://src/ui/lobby_screen.gd").new()
	await _screen("formulaire", lobby, func() -> void: lobby.show_form(false, "Adresse invalide"))
	var room: CanvasLayer = load("res://src/ui/lobby_screen.gd").new()
	await _screen("salle", room, func() -> void:
		var players := []
		for k in 4:
			players.append({"id": k + 1, "name": "Joueur %d" % (k + 1),
					"look": Cosmetics.encode(Cosmetics.default_look())})
		room.show_room(players, 0, "duo", 7777)
		room.show_invite("ABCDE-FGHJK-LMNPQ-RSTUV", "Port ouvert sur la box", false))
	var finder: CanvasLayer = load("res://src/ui/finder_screen.gd").new()
	await _screen("trouver", finder, func() -> void: finder.show_form(false))
	for code: String in ["", "ABC234"]: # accueil de recherche, seul puis en groupe
		var home: CanvasLayer = load("res://src/ui/finder_screen.gd").new()
		await _screen("modes" if code == "" else "modes_groupe", home, func() -> void:
			var link: RefCounted = load("res://src/net/enet_link.gd").new()
			home.client = load("res://src/net/finder_client.gd").new(link, "Joueur", "")
			home.client.state = "home"
			home.client.code = code
			var players := []
			for k in (1 if code == "" else 8):
				players.append({"id": k + 1, "name": "Joueur %d" % (k + 1), "look": ""})
			home.show_room(players, 0, "solo", 0))


func _screen(shot: String, screen: CanvasLayer, open: Callable) -> void:
	var back := ColorRect.new() # ce qu'on voit derrière les écrans à voile
	back.color = Color(0.45, 0.62, 0.72)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var under := CanvasLayer.new()
	under.add_child(back)
	_viewport.add_child(under)
	_viewport.add_child(screen)
	open.call()
	await _save(shot)
	for node: Node in [screen, under]:
		_viewport.remove_child(node)
		node.queue_free()


## Planche des icônes, en grand et à leur taille du HUD.
func _icons() -> void:
	_viewport.size = Vector2i(1000, 620)
	_viewport.size_2d_override = Vector2i.ZERO
	var sheet := Control.new()
	sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var layer := CanvasLayer.new()
	layer.add_child(sheet)
	_viewport.add_child(layer)
	sheet.draw.connect(func() -> void:
		sheet.draw_rect(Rect2(Vector2.ZERO, Vector2(1000, 620)), MenuTheme.PANEL)
		var i := 0
		for name: String in Icons.SHAPES:
			var at := Vector2(70 + (i % 7) * 140, 60 + (i / 7) * 130)
			Icons.draw(sheet, name, at, 70.0, MenuTheme.TEXT)
			Icons.draw(sheet, name, at + Vector2(52, 24), 24.0, MenuTheme.GOLD)
			sheet.draw_string(ThemeDB.fallback_font, at + Vector2(-45, 58), name,
					HORIZONTAL_ALIGNMENT_LEFT, -1, 16, MenuTheme.FADED)
			i += 1)
	await _frames(3)
	await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/icones.png" % _out)


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _save(shot: String) -> void:
	await _frames(8)
	await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/%s%s.png" % [_out, shot, _suffix])
	print("image ", shot, _suffix)
