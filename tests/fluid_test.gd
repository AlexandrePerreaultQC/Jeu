extends SceneTree
## Fluidité : la partie calculée sur un autre cœur est la même que sur le fil principal, les
## messages gardent leur ordre, l'image 3D perd et reprend sa netteté sans osciller, les
## miettes de murs lointaines partent seules, toutes les silhouettes se préparent.
## godot --headless --path . -s tests/fluid_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Generator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchRunner := preload("res://src/net/match_runner.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const Sharpness := preload("res://src/view/sharpness.gd")
const Warmup := preload("res://src/view/warmup.gd")
const ScenerySamples := preload("res://src/view/scenery_samples.gd")
const Player := preload("res://src/player/player.gd")
const BossVersions := preload("res://src/world/boss_versions.gd")

const MistPuffs := preload("res://src/view/mist_puffs.gd")
const Decor := preload("res://src/view/decor.gd")
const PICTURES := "res://assets/decor/images/"
const LARGE := 1024 ## côté à partir duquel une image doit être compressée (graver.gd)

const TICKS := 120

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0


## Un serveur lent, qui note ce qui lui arrive.
class SlowServer extends RefCounted:
	var log: Array = []
	var shared := {"pos": [0]} ## le même objet à chaque tic, comme un vrai instantané

	func tick() -> void:
		OS.delay_msec(20)
		shared.pos[0] += 1
		log.append("tic")

	func receive(_id: int, msg: Dictionary) -> void:
		log.append(msg.n)

	func take_messages(_id: int) -> Array[Dictionary]:
		return [shared]


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


func _run() -> void:
	await process_frame # la racine entre dans la scène
	_test_order()
	_test_same_match()
	_test_sharpness()
	_test_crumbs()
	_test_puffs()
	_test_pictures()
	await _test_warmup()
	await _test_scenery()
	await _test_ahead()
	print("RÉSUMÉ : fluidité, %d vérification(s), %d échec(s), %d erreur(s)" % [_checks, _failures, _errors.count])
	quit(1 if _failures > 0 or _errors.count > 0 else 0)


func _test_order() -> void:
	var server := SlowServer.new()
	var runner := MatchRunner.new(server, 1, 5, true)
	runner.advance(Rules.TICK)
	_check(runner.busy(), "le tic se calcule à part")
	var msg := {"n": 1}
	runner.send(msg)
	msg.n = 2 # l'appelant réutilise son message
	runner.send(msg)
	_check(runner.poll().is_empty(), "rien à lire pendant le calcul")
	runner.settle()
	_check(server.log == ["tic", 1, 2], "messages livrés après le tic, dans l'ordre")
	var first: Dictionary = runner.poll()[0]
	runner.advance(Rules.TICK)
	runner.settle()
	_check(first.pos[0] == 1, "l'affichage a sa propre copie")
	runner.advance(Rules.TICK)
	runner.close()
	_check(server.log.count("tic") == 3, "fermer attend la fin du calcul")
	runner.advance(1.0)
	runner.send({"n": 3})
	_check(runner.poll().is_empty() and server.log.count("tic") == 3, "fermé, plus rien ne bouge")


## La même partie, avec et sans fil : mêmes places, mêmes vies.
func _test_same_match() -> void:
	var data := Generator.generate(1)
	var ends: Array[Array] = []
	for threaded: bool in [false, true]:
		var server := MatchServer.new()
		server.start(data, 7, 1)
		var runner := MatchRunner.new(server, 1, 1, threaded)
		for k in TICKS:
			runner.advance(Rules.TICK)
			if k % 10 == 0:
				runner.send({"type": "slot", "slot": 0})
			runner.settle()
			runner.poll()
		var end := []
		for f in server.sim.fighters:
			end.append([f.id, f.pos, f.hp])
		ends.append(end)
		runner.close()
	_check(ends[0].size() == Rules.FIGHTERS, "cinquante combattants")
	_check(ends[0] == ends[1], "même partie avec et sans fil")


func _test_sharpness() -> void:
	var s := DisplaySettings.SHARPNESS
	_check(Sharpness.next_share(1.0, 0.0) == 1.0, "temps inconnu : on ne touche à rien")
	_check(Sharpness.next_share(1.0, 5.0) == 1.0, "jamais plus net que le préréglage")
	_check(Sharpness.next_share(1.0, s.slow_ms + 1.0) < 1.0, "carte à la peine : moins de points")
	_check(Sharpness.next_share(1.0, 25.0, 30) == 1.0, "25 ms suffisent à qui a choisi 30 images par seconde")
	_check(Sharpness.next_share(1.0, 32.0, 30) < 1.0, "32 ms ne suffisent plus à 30 images par seconde")
	_check(Sharpness.next_share(1.0, s.slow_ms + 1.0, 144) < 1.0, "à 144 images par seconde, on vise toujours 60")
	for profile: String in DisplaySettings.PRESETS:
		var base: float = DisplaySettings.PRESETS[profile].scale
		_check(Sharpness.final_scale(base, s.floor) >= minf(base, s.least), "%s : image illisible" % profile)
	for full_ms: float in [8.0, 16.0, 20.0, 40.0]: # temps à pleine netteté
		var share := 1.0
		var seen: Array[float] = []
		for k in 20:
			share = Sharpness.next_share(share, full_ms * share * share)
			seen.append(share)
		_check(share >= s.floor - 0.001, "%d ms : pas sous le plancher" % full_ms)
		_check(is_equal_approx(seen[-1], seen[-2]), "%d ms : la netteté se fixe" % full_ms)
	var back: float = s.floor
	for k in 20:
		back = Sharpness.next_share(back, 3.0 * back * back)
	_check(is_equal_approx(back, 1.0), "le calme revenu, tout redevient net")


func _test_crumbs() -> void:
	var mb := MeshBuilder.new()
	mb.box(Transform3D.IDENTITY, Vector3.ZERO, Vector3.ONE * 4.0, Color.WHITE)
	mb.box(Transform3D.IDENTITY, Vector3.ZERO, Vector3.ONE * 0.1, Color.RED)
	var kept := mb.without_crumbs([0.3, 0.8])
	_check(kept[0.3].size() == 36 and kept[0.8].size() == 36, "seule la petite boîte part")
	_check(mb.mesh(null, kept).surface_get_array_index_len(0) == 72, "de près, tout est là")
	_check(mb.without_crumbs([9.0]).is_empty(), "un maillage ne disparaît jamais en entier")


## La brume du dragon : moins de bouffées sur un PC modeste, mais le même voile.
func _test_puffs() -> void:
	var look := {"amount": 80, "seconds": 7.0, "size": 20.0, "speed": [1.0, 3.5], "color": Color(1, 1, 1, 0.5)}
	for profile: String in DisplaySettings.PRESETS:
		var share: float = DisplaySettings.PRESETS[profile].puff_share
		MistPuffs.share = share
		var puffs := MistPuffs.new()
		puffs.setup(look)
		_check(puffs.multimesh.instance_count == ceili(80.0 * share), "%s : le nombre de bouffées suit le profil" % profile)
		puffs.free()
		var veil := pow(1.0 - MistPuffs.denser(0.5, share), share)
		_check(is_equal_approx(veil, 0.5), "%s : le voile de brume garde son opacité" % profile)
	MistPuffs.share = 1.0
	_check(look.color.a == 0.5 and look.amount == 80, "les réglages de la brume ne sont pas modifiés")


## Les grandes images du décor sont compressées dans la carte graphique.
func _test_pictures() -> void:
	var large := 0
	for file in DirAccess.get_files_at(PICTURES):
		if not file.ends_with(".res"):
			continue
		var image := Decor.picture(file.get_basename()).get_image()
		if image.get_width() < LARGE:
			continue
		large += 1
		_check(image.is_compressed(), "%s : grande image non compressée" % file)
		_check(image.has_mipmaps(), "%s : image sans version réduite pour le lointain" % file)
	_check(large >= 8, "les grandes images sont vérifiées")


func _test_warmup() -> void:
	var screen := SubViewport.new() # presque carré : le plus étroit
	screen.size = Vector2i(1024, 768)
	screen.own_world_3d = true
	root.add_child(screen)
	var camera := Camera3D.new()
	camera.fov = Player.FOV
	screen.add_child(camera)
	var warmup := Warmup.new()
	root.add_child(warmup)
	warmup.setup(camera)
	var done := [false]
	warmup.finished.connect(func() -> void: done[0] = true)
	_check_in_view(warmup, camera)
	var all := warmup.get_child_count()
	_check(all > Catalog.KINDS.size(), "toutes les bêtes et des combattants")
	var island := Generator.generate(1)
	var absent := BossVersions.absent(island)
	_check(not absent.is_empty() and island.lairs.all(func(lair: Dictionary) -> bool: return lair.boss not in absent),
			"les boss absents de l'île sont connus")
	var other := Warmup.new()
	root.add_child(other)
	other.setup(camera, island)
	_check(other.get_child_count() <= all - absent.size(), "et leurs modèles ne sont pas préparés")
	for k in warmup._turns.size() + Warmup.FRAMES + 2:
		await process_frame
	_check(done[0] and not is_instance_valid(warmup), "retiré après quelques images")
	screen.queue_free()


## Le décor passe aussi, sous chaque lampe ; si la barque prend la vue entre-temps (landing_view.gd), elle la garde
## et les échantillons la suivent.
func _test_scenery() -> void:
	var screen := SubViewport.new()
	screen.size = Vector2i(1024, 768)
	screen.own_world_3d = true
	root.add_child(screen)
	var home := Camera3D.new()
	var boat := Camera3D.new()
	boat.position = Vector3(300, 20, -100)
	var things: Array[MeshInstance3D] = []
	for k in 3: # deux à la même matière, un à une autre
		var thing := MeshInstance3D.new()
		thing.mesh = BoxMesh.new()
		thing.material_override = things[0].material_override if k == 1 else StandardMaterial3D.new()
		things.append(thing)
		screen.add_child(thing)
	screen.add_child(home)
	screen.add_child(boat)
	home.make_current()
	var samples := ScenerySamples.new()
	screen.add_child(samples)
	samples.setup(screen, Vector3.ZERO, Basis())
	_check(samples.get_child_count() == 2, "un échantillon par matière : %d" % samples.get_child_count())
	var warmup := Warmup.new()
	screen.add_child(warmup)
	warmup.setup(home)
	var shown := {}
	var lit := {}
	var seen := {} # éclairages sous lesquels passe la matière de chaque boîte du décor
	for k in warmup._turns.size() + Warmup.FRAMES + 2:
		if k == Warmup.FRAMES + 2:
			boat.make_current()
		await process_frame
		if not is_instance_valid(warmup):
			break
		for node in warmup._shown:
			if node.visible and warmup._lamps[0].visible:
				shown[node] = true
		var lighting := [warmup._lamps[0].visible, warmup._lamps[1].visible]
		lit[lighting] = true
		for thing in things:
			for node in warmup._shown:
				if node.visible and node is MeshInstance3D and node.material_override == thing.material_override:
					seen[[thing.material_override, lighting]] = true
		if k > Warmup.FRAMES + 3:
			_check(warmup.global_position.is_equal_approx(boat.global_position), "les échantillons suivent la barque")
	_check(not is_instance_valid(warmup), "préparation du décor sans fin")
	_check(boat.current, "la barque garde la vue")
	_check(lit.size() == Warmup.LIGHTINGS.size(), "chaque éclairage passe : %s" % [lit.keys()])
	_check(seen.size() == 2 * Warmup.LIGHTINGS.size(), "les matières du décor passent sous chaque éclairage : %d" % seen.size())
	_check(shown.size() > Catalog.KINDS.size(), "tout repasse sous la lampe : %d" % shown.size())
	screen.queue_free()


## Le moteur ne dessine pas ce qui sort de l'image, et ne prépare donc rien pour lui.
func _check_in_view(warmup: Warmup, camera: Camera3D) -> void:
	var outside := {}
	for holder in warmup._line:
		for node: MeshInstance3D in holder.find_children("*", "MeshInstance3D", true, false):
			if node.mesh == null or not node.is_visible_in_tree():
				continue
			var box := node.global_transform * node.get_aabb()
			if camera.get_frustum().any(func(side: Plane) -> bool: return side.distance_to(box.get_support(-side.normal)) > 0.0):
				outside[holder.get_index()] = int(outside.get(holder.get_index(), 0)) + 1
	_check(outside.is_empty(), "chargement : hors de l'image, silhouette -> pièces : %s" % [outside])


## L'île se prépare dans l'écran de départ ; « Jouer » la prend, sauf si les réglages ont changé.
func _test_ahead() -> void:
	var main: Node = load("res://src/main.tscn").instantiate()
	main.ask_mode = true
	main.prepare_ahead = true
	root.add_child(main)
	await process_frame
	_check(main._next.pending(), "une partie se prépare dès l'écran de départ")
	var wanted: int = main._start_seed
	main.match_settings.merge({"players": 20}, true)
	_check(not main._next_ready(), "d'autres réglages : à refaire")
	main._next.discard()
	_check(not main._next.pending(), "abandonner n'attend pas")
	main._prepare_next(wanted)
	main._menu.chosen.emit("duo")
	_check(main._thread != null and not main._next.pending(), "« Jouer » prend la partie préparée")
	while main.data == null:
		await process_frame
	_check(main.data.seed_value == wanted and main.server.sim.mode == "duo", "la bonne île, le bon mode")
	main.queue_free()
	await process_frame
