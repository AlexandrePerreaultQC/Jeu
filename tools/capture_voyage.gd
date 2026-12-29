extends SceneTree
## Images de la salle d'attente en mer : l'arrivée, puis le groupe sur le pont,
## avec l'écran de recherche (jusqu'à 5 joueurs) ou celui de l'hôte.
## xvfb-run -a -s "-screen 0 1600x900x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1600x900 --path . -s tools/capture_voyage.gd -- --out=captures [--joueurs=1,4,16] [--part=0.12]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")
const FinderScreen := preload("res://src/ui/finder_screen.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")
const VoyageView := preload("res://src/view/voyage/voyage_view.gd")

const NAMES: Array[String] = ["Alexandre", "Zoé", "Marc", "Julie", "Félix", "Noémie", "Hugo", "Karine", "Louis",
		"Jade", "Simon", "Audrey", "Tom", "Rosalie", "Vincent", "Léa"]

var _out := "captures"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var seed_value := 1
	var counts := [1, 4, 16]
	var share := Settings.START
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		match arg.get_slice("=", 0):
			"--out": _out = value
			"--seed": seed_value = value.to_int()
			"--part": share = value.to_float()
			"--joueurs": counts = Array(value.split(",")).map(func(n: String) -> int: return n.to_int())
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	var view := IslandView.new()
	view.display = DisplaySettings.resolve(DisplaySettings.DEFAULT)
	root.msaa_3d = view.display.msaa
	var voyage := VoyageView.new()
	root.add_child(voyage)
	root.add_child(view)
	view.build(data)
	root.remove_child(view)
	voyage.setup(data, view)
	voyage.set_process(false) # avancé ici : le rendu logiciel est lent
	voyage._way = voyage._route.length * share
	var players: Array = []
	for k in NAMES.size():
		players.append({"id": k + 1, "name": NAMES[k], "look": Cosmetics.encode(Cosmetics.random_look(7, k))})
	for count: int in counts:
		voyage.crew.show_crew(players.slice(0, count), 1)
		if count == counts[0]:
			voyage.advance(0.05)
			await _shot("bateau_arrivee")
		var screen := _screen(players.slice(0, count))
		await process_frame
		voyage.panel_share = screen.panel_share()
		voyage.advance(8.0)
		for person: Dictionary in voyage.crew._people.values():
			person.at = person.goal
		for k in 3:
			voyage.advance(2.0)
			await process_frame
		await _shot("bateau_%02d" % count)
		screen.free()
	quit()


func _screen(players: Array) -> CanvasLayer:
	var screen: LobbyScreen = LobbyScreen.new() if players.size() > 5 else FinderScreen.new()
	root.add_child(screen)
	if screen is FinderScreen:
		var client := FinderClient.new(null, "", "")
		client.state = "home"
		client.code = "K7PM4X" if players.size() > 1 else ""
		client.friends = players.map(func(p: Dictionary) -> int: return p.id)
		screen.client = client
	screen.show_room(players, 0, "quad", 0 if screen is FinderScreen else 7777)
	screen.scenery = true
	if not screen is FinderScreen:
		screen.show_invite("7K2MX-Q4PRA-9ZTVB-C3HWN-E8JDL-6SGUF-2Y5K", "Prêt : envoyez ce code à vos amis.", false)
	return screen


func _shot(shot: String) -> void:
	for k in 2:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
