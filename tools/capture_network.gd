extends SceneTree
## Images du jeu en réseau : accueil, héberger, rejoindre, salle d'attente, partie, écran de
## fin et message quand l'hôte est injoignable ou parti.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_network.gd -- --out=captures

const RoomClient := preload("res://src/net/room_client.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const Invite := preload("res://src/net/invite.gd")

const PORT := 7797


## Une fausse box pour les images : « good » ouvre, sinon elle ne répond pas.
class Box extends RefCounted:
	var good := true

	func discover(_timeout: int) -> int:
		return 0 if good else 1

	func get_device_count() -> int:
		return 1

	func get_gateway() -> Box:
		return self

	func is_valid_gateway() -> bool:
		return true

	func add_port_mapping(_port: int, _inside: int, _name: String, _proto: String, _lease: int) -> int:
		return 0

	func delete_port_mapping(_port: int, _proto: String) -> int:
		return 0

	func query_external_address() -> String:
		return "93.184.216.34"


var _out := "captures"
var _main: Node
var _guests: Array[RoomClient] = []


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	var box := Box.new()
	_main.upnp_enabled = true
	_main.upnp_factory = func() -> Box: return box
	await _shot("reseau_accueil", 20)
	_main.show_network_form(true)
	await _shot("reseau_heberger", 10)
	_main.show_network_form(false)
	await _shot("reseau_rejoindre", 10)
	_main.host_game("Alexandre", PORT)
	for name: String in ["Zoé", "Marc"]:
		var link := EnetLink.new()
		var invite := Invite.decode(_main.invite_code())
		link.connect_invite(invite, "127.0.0.1")
		var guest := RoomClient.new(link, name, "lagon/lune/alezan" if name == "Zoé"
				else "soleil/croix/grise")
		guest.secret = invite.secret
		_guests.append(guest)
	await _shot("reseau_salle", 200)
	_main.session.send({"k": "mode", "v": "duo"})
	await _shot("reseau_salle_duo", 30)
	_main.session.send({"k": "start"})
	for guest in _guests:
		while not guest.in_match:
			await _frame()
		guest.send({"k": "ready"})
	while _main.player == null or _main.client.time < 2.0:
		await _frame()
	_guests[1].close()
	_guests.remove_at(1)
	await _shot("reseau_partie", 60)
	var sim: RefCounted = _main.server.sim
	# Il ne reste qu'un adversaire, mourant dans la brume : la victoire suit.
	sim.tick = 2000
	sim.time = 100.0
	for f in sim.fighters:
		f.alive = f.id <= 3
	sim.alive_count = 3
	sim.fighters[2].hp = 0.01
	sim.fighters[2].pos = Vector3(990.0, 0.0, 990.0)
	await _shot("reseau_fin", 60)
	_main._restart_pressed()
	await _shot("reseau_retour_salle", 30)
	_main.leave_network()
	_main.join_game("Zoé", "127.0.0.1", PORT + 1, Invite.encode("127.0.0.1", PORT + 1,
			Invite.new_secret(), PackedByteArray([1, 2, 3, 4, 5, 6, 7, 8])))
	await _shot("reseau_attente", 30)
	_main.leave_network("L'hôte a fermé la salle")
	await _shot("reseau_hote_parti", 10)
	_main.leave_network()
	box.good = false
	_main.host_game("Alexandre", PORT)
	await _shot("reseau_box_muette", 60)
	quit()


func _frame() -> void:
	for guest in _guests:
		guest.update()
	await process_frame


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await _frame()
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
