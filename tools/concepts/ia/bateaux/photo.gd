extends "res://tools/concepts/ia/village/photo.gd"
## Photos des bateaux et du mannequin proposés : tout ce que sait faire ../village/photo.gd, plus le vrai jeu autour d'eux (son île, sa mer,
## son ciel, ses joueurs). planche.py la lance :
##   xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path <jeu> -s tools/concepts/ia/bateaux/photo.gd -- plan.json
## Une photo peut dire en plus :
##   dans « gens » : ["joueur", x, z, cap, numéro, arme, y, {"geste": "attaque" | "garde" | "coup", "temps": s, "vitesse": m/s, "corps": NN-k.json}] : un joueur du jeu ;
##   « decor » : "barque_jeu" (":1", ":2" : ses autres voiles), "navire_jeu", "joueur_jeu" : ce que le jeu montre aujourd'hui ;
##   « ile » : "voyage" : la salle d'attente en mer ("joueurs" : combien, "arrivee": 1 : la première image), le modèle à la place du navire ;
##     "traversee" : la barque devant une plage ("plage" : 0 à 7, "reste" : mètres jusqu'au sable, 0 : échouée, "bord" : combien de passagers) ;
##     "passe" : le navire vu du large, comme quand il fait le tour de l'île ;
##   « oeil », « vise » : la caméra, dans le repère du bateau, et « champ » : son angle ; sans eux, la caméra du jeu ; « heure » : l'heure du ciel.

const FighterView := preload("res://src/view/fighter_view.gd")
const BodyParts := preload("res://src/view/body_parts.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const ShipView := preload("res://src/view/voyage/ship_view.gd")
const VoyageView := preload("res://src/view/voyage/voyage_view.gd")
const Voyage := preload("res://src/view/voyage/voyage_settings.gd")
const LandingView := preload("res://src/view/landing_view.gd")
const Beaches := preload("res://src/game/beaches.gd")
const SEED := 1
const SAILOR_LOOKS := 7


## Un combattant dont le corps est un modèle proposé, monté sur les os du jeu.
class Puppet extends FighterView:
	var body := ""

	func _kit() -> Dictionary:
		return BodyRig.whole(body) if body != "" else super._kit()


var _studio_vp: SubViewport
var _game_vp: SubViewport
var _voyage: VoyageView
var _isle: RefCounted
var _view_of: IslandView


func _photo(shot: Dictionary) -> void:
	if _studio_vp == null:
		_studio_vp = _vp
	if shot.has("ile"):
		await _in_game(shot)
		return
	_vp = _studio_vp
	_studio_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _game_vp != null:
		_game_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	await super._photo(shot)


# --- Le jeu autour du bateau ---------------------------------------------------------------------------------------------------------------

func _open_game() -> void:
	_isle = IslandGenerator.generate(SEED)
	_game_vp = SubViewport.new()
	_game_vp.own_world_3d = true
	root.add_child(_game_vp)
	_view_of = IslandView.new()
	_view_of.display = DisplaySettings.resolve(DisplaySettings.DEFAULT)
	_game_vp.msaa_3d = Viewport.MSAA_4X
	_voyage = VoyageView.new()
	_game_vp.add_child(_voyage)
	_game_vp.add_child(_view_of)
	_view_of.build(_isle)
	_game_vp.remove_child(_view_of)
	_voyage.setup(_isle, _view_of)
	_voyage.set_process(false)
	_voyage.crew.set_process(false)


func _in_game(shot: Dictionary) -> void:
	if _game_vp == null:
		_open_game()
		for k in 10:
			await process_frame
	for node in _game_vp.get_children():
		if node != _voyage:
			node.free()
	_night.clear()
	_lamps.clear()
	_smokes.clear()
	_glows.clear()
	_view = shot
	_studio_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_game_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_game_vp.size = Vector2i(int(shot.size[0]), int(shot.size[1]))
	_vp = _game_vp
	var hour := float(shot.get("heure", Voyage.HOUR if shot.ile != "traversee" else 10.0))
	var night := Weather.night_at_hour(hour)
	_voyage._ambience.freeze({"hour": hour, "night": night, "kind": "clair", "rain": 0.0, "fog": float(shot.get("brume", 0.0)), "cloud": float(shot.get("nuages", Voyage.CLOUD))})
	var base := Transform3D.IDENTITY
	if shot.ile == "traversee":
		base = _crossing(shot)
	else:
		base = _sailing(shot)
	var camera := _voyage.camera
	camera.h_offset = 0.0
	if shot.has("oeil"):
		camera.fov = float(shot.get("champ", 42.0))
		camera.transform = base * Transform3D(Basis.IDENTITY, Vector3(shot.oeil[0], shot.oeil[1], shot.oeil[2])).looking_at(Vector3(shot.vise[0], shot.vise[1], shot.vise[2]))
		if shot.has("droit"):                                          # l'horizon reste de niveau
			camera.look_at_from_position(camera.global_position, base * Vector3(shot.vise[0], shot.vise[1], shot.vise[2]), Vector3.UP)
	camera.near = 0.1
	camera.make_current()
	for lamp in _lamps:
		lamp.light_energy = lerpf(lamp.get_meta("day"), lamp.get_meta("force"), clampf(night * 1.6, 0.0, 1.0)) * float(shot.get("lampes", 0.6))
		lamp.visible = lamp.light_energy > 0.02
	for node in _night:
		node.visible = night > 0.12 and shot.get("halos", 1) > 0
	for m: ShaderMaterial in _shared.values().filter(func(x: Variant) -> bool: return x is ShaderMaterial and x.has_meta("glow")):
		var g: Array = m.get_meta("glow")
		var lit := clampf(night * 1.6, 0.0, 1.0)
		m.set_shader_parameter("glow", lerpf(float(g[0]), float(g[1]), lit))
		m.set_shader_parameter("cold", float(m.get_meta("cold")) * (1.0 - lit))
	for k in 10:
		_voyage._ambience.update(_voyage._clock, 0.2, camera.global_position, camera.global_position)
		await process_frame
	RenderingServer.render_loop_enabled = true
	for k in 3:
		_voyage._ambience.update(_voyage._clock, 0.03, camera.global_position, camera.global_position)
		await process_frame
	await RenderingServer.frame_post_draw
	_game_vp.get_texture().get_image().save_png(shot.out)
	RenderingServer.render_loop_enabled = false
	print("image ", shot.out)


func _players(count: int) -> Array:
	var out: Array = []
	for k in count:
		out.append({"id": k + 1, "name": "", "look": Cosmetics.encode(Cosmetics.random_look(SAILOR_LOOKS, k))})
	return out


## La salle d'attente (ou le navire vu du large) : son équipage, ses marins, ses vagues.
func _sailing(shot: Dictionary) -> Transform3D:
	var ship := _voyage.ship
	ship.visible = true
	_voyage.crew.visible = true
	_voyage._way = _voyage._route.length * float(shot.get("part", Voyage.START))
	_voyage._clock = 0.0
	ship._clock = float(shot.get("houle", 0.0))
	_voyage.crew.show_crew(_players(int(shot.get("joueurs", 4))), 1)
	_voyage.camera.fov = Voyage.FOV
	if shot.get("arrivee", 0) > 0:
		_voyage.advance(0.05)
	else:
		_voyage.advance(8.0)
		for person: Dictionary in _voyage.crew._people.values():
			person.at = person.goal
			person.tag.visible = false
		_voyage.crew._process(0.05)
		for k in 6:
			_voyage.advance(1.5)
	for person: Dictionary in _voyage.crew._people.values():
		person.tag.visible = false
	for sailor: Node in _voyage.find_children("*", "Node3D", true, false):
		if sailor is FighterView:
			for k in 6:
				sailor._process(0.05)
	var mine := shot.has("modele")
	for node in ship.deck.get_children():
		if node is MeshInstance3D or node == ship._flag:
			node.visible = not mine
		if node is Light3D:
			node.visible = not mine or shot.get("fanaux", 1) > 0
	if mine:
		var flap := rad_to_deg(ship._flag.rotation.y)
		_model(shot.modele, ship.deck.global_transform, shot.get("sans", []), {"navire_flamme": [Voyage.FLAG.at.x, Voyage.FLAG.at.y, Voyage.FLAG.at.z, 0, flap, 0]}, false)
	return ship.deck.global_transform if shot.has("bord") else ship.global_transform


## La barque devant sa plage, comme landing_view.gd la montre.
func _crossing(shot: Dictionary) -> Transform3D:
	_voyage.ship.visible = false
	_voyage.crew.visible = false
	var target: Vector2 = Beaches.list(_isle)[int(shot.get("plage", 2))].pos
	var spot: Vector3 = _isle.spawns[0]
	for s: Vector3 in _isle.spawns:
		if Vector2(s.x, s.z).distance_to(target) < Vector2(spot.x, spot.z).distance_to(target):
			spot = s
	var out := Vector3(spot.x, 0, spot.z).normalized()
	var shore := LandingView.stranding(_isle, spot)
	var rest := float(shot.get("reste", 12.0))
	var boat := BoatView.new(int(shot.get("voile", 0)))
	_game_vp.add_child(boat)
	boat.position = shore + out * rest
	boat.look_at(boat.position - out, Vector3.UP)
	boat._clock = float(shot.get("houle", 0.4))
	if rest > 0.0:
		boat.advance(0.0, float(shot.get("allure", 6.0)), false)
	else:
		boat.advance(2.0, 0.0, true)
	if shot.has("modele"):
		for node in boat._sway.get_children():
			node.visible = false
		_model(shot.modele, boat._sway.global_transform, shot.get("sans", []), {}, false)
	var aboard := int(shot.get("bord", 5))
	for k in BoatView.SEATS.size():
		if aboard >= BoatView.SEATS.size() or k == LandingView.HELM or k < aboard - 1:
			_place(boat.seat(k), boat.rotation.y, 0 if k == LandingView.HELM else k + 1, "fists", {})
	for p: Array in shot.get("gens", []):
		var at := boat.global_transform * Vector3(p[1], 0.0, p[2])
		at.y = maxf(_isle.height_at(at.x, at.z), -0.4)
		_place(at, boat.rotation.y + deg_to_rad(p[3]) + PI, int(p[4]), p[5] if p.size() > 5 and p[5] != "" else "fists", p[7] if p.size() > 7 else {})
	var watched := boat.position + Vector3.UP * 1.2
	var seen := LandingView.CAMERA_SEA
	_voyage.camera.fov = float(shot.get("champ", 75.0))
	_voyage.camera.position = watched + out * seen.x + Vector3.UP * seen.y + out.cross(Vector3.UP) * seen.z
	_voyage.camera.look_at(watched - out * 4.0, Vector3.UP)
	return boat.global_transform


# --- Les gens -----------------------------------------------------------------------------------------------------------------------------------

func _someone(p: Array) -> void:
	if p[0] != "joueur":
		super._someone(p)
		return
	_place(Vector3(p[1], p[6] if p.size() > 6 else 0.0, p[2]), deg_to_rad(p[3]) + PI, int(p[4]), p[5] if p.size() > 5 and p[5] != "" else "fists", p[7] if p.size() > 7 else {})


func _place(at: Vector3, heading: float, number: int, weapon: String, more: Dictionary) -> Node3D:
	var who := Puppet.new()
	who.delay = 0.0
	var trim := []
	if more.has("corps"):
		who.body = _embody(more.corps)
	_vp.add_child(who)
	var info := {"id": number, "pos": at, "heading": heading, "speed": float(more.get("vitesse", 0.0)), "weapon": weapon,
			"look": Cosmetics.encode(Cosmetics.random_look(SAILOR_LOOKS, number))}
	if more.has("corps"):
		info.erase("look")
	for key: String in more:
		if key in ["armor", "boots", "shield", "blocking", "crouched", "drawing"]:
			info[key] = more[key]
	who.setup(info)
	who.set_process(false)
	for k in 14:
		who.apply(info)
		who._process(0.05)
	match more.get("geste", ""):
		"attaque":
			who.play_attack(weapon)
		"coup":
			who.play_hurt("hit", at + Vector3.FORWARD.rotated(Vector3.UP, heading) * 1.2)
		"garde":
			who.play_block(false, false)
	var steps := int(ceilf(float(more.get("temps", 0.0)) / 0.0167))
	for k in steps:
		who.apply(info)
		who._process(0.0167)
	who.position = at
	who.rotation.y = heading
	for label: Node in who.find_children("*", "Label3D", true, false):
		label.visible = false
	if more.has("corps"):
		_dress(who, more.corps)
	return who


## Les pièces d'un corps proposé, rangées parmi celles du jeu sous le nom de leur modèle. Rend ce nom.
func _embody(path: String) -> String:
	var name := "essai_" + path.get_file().get_basename()
	if not _shared.has("corps:" + path):
		var parts := _parts_of(path)
		for part: String in parts:
			BodyParts._cache[name + "_" + part] = parts[part]
		_shared["corps:" + path] = name
	return name


func _parts_of(path: String) -> Dictionary:
	if not _shared.has(path):                                         # lu et peint par le même chemin que les autres modèles
		var vp := _vp
		_vp = SubViewport.new()
		root.add_child(_vp)
		_model(path, Transform3D.IDENTITY, [], {}, false)
		_vp.queue_free()
		_vp = vp
	return _shared[path].parts


## Le jeu peint les corps d'une seule matière ; ceux-ci portent les leurs.
func _dress(who: FighterView, _path: String) -> void:
	for node: MeshInstance3D in who.find_children("*", "MeshInstance3D", true, false):
		for mesh: Mesh in _shared[_path].parts.values():
			if node.mesh == mesh:
				node.material_override = null


# --- Ce que le jeu montre aujourd'hui ------------------------------------------------------------------------------------------------------------

func _today(key: String, place: Transform3D, tint: float) -> Node3D:
	var word := key.get_slice(":", 0)
	var number := key.get_slice(":", 1).to_int() if ":" in key else 0
	match word:
		"barque_jeu":
			var boat := BoatView.new(number)
			_vp.add_child(boat)
			boat.transform = place
			boat._wake.mesh = null
			return boat
		"navire_jeu":
			var ship := ShipView.new(false)
			_vp.add_child(ship)
			ship.transform = place
			ship._wake.mesh = null
			ship._flag.rotation.y = PI
			return ship
		"joueur_jeu":
			return _place(place.origin, place.basis.get_euler().y + PI, number, "fists", {})
	return super._today(key, place, tint)


func _ground_shadow(shade: Array, place: Transform3D) -> void:
	super._ground_shadow(shade, place * Transform3D(Basis.IDENTITY, Vector3(0, float(shade[5]), 0)) if shade.size() > 5 else place)
