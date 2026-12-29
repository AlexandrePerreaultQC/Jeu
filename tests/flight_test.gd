extends SceneTree
## Le dragon ne traverse rien, en vol ni au sol : son vrai corps (dragon_view.gd), mené comme par le serveur le long du vrai
## chemin (dragon_flight.gd), est comparé à la vraie forme de chaque montagne.
## godot --headless --path . -s tests/flight_test.gd [-- --detail --lieu=orgues]

const Body := preload("res://src/view/body_parts.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const DragonFlight := preload("res://src/world/dragon_flight.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonView := preload("res://src/view/dragon_view.gd")
const Footing := preload("res://src/view/footing.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")
const Limbs := preload("res://src/view/dragon_limbs.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const SiteModel := preload("res://src/view/site_model.gd")

const STEP := 1.0 / 60.0
const NEWS := 3           ## images d'une nouvelle du serveur à la suivante
const AFTER := 0.6        ## s : on le suit encore après qu'il s'est posé
const LOW := 0.6          ## m : plus bas, c'est le sol du plateau
const SPARE := 0.4        ## m gardés au bout du museau, de la queue et des doigts
const FINGERS := [[0.0, 4.4], [0.5, 4.0], [1.0, 3.4], [1.5, 2.8]] ## vus du poignet : [angle vers l'arrière, longueur], ouverts
const FLANKS := [Vector3(1.2, 0, 0), Vector3(-1.2, 0, 0), Vector3(0, 1.1, 0), Vector3(0, -1.0, 0)]
const FASTEST := 45.0     ## m/s
const HARDEST := 60.0     ## m/s² : au-delà, il change d'allure d'un coup
## D'où il s'envole : [azimut, part de la distance où il peut s'éloigner du milieu, cap].
const STARTS := [[0.0, 0.0, 0.0], [0.0, 0.0, 1.6], [0.0, 0.0, 3.1], [0.0, 0.0, 4.7], [0.6, 1.0, 0.8], [1.9, 1.0, 5.5], [3.1, 1.0, 2.4], [4.4, 1.0, 3.9], [5.3, 1.0, 0.1]]

const BLOWS := ["dragon_bite", "dragon_tail", "dragon_slam"] ## au sol, ses gestes les plus amples
const SIDES := 16         ## places essayées au bord de son repaire
const LOOKS := 4          ## images d'un contrôle au suivant, au sol

var _checks := 0
var _fails := 0
var _detail := "--detail" in OS.get_cmdline_user_args()
var _only := ""


func _initialize() -> void:
	Footing.ground = func(_x: float, _z: float) -> float: return 0.0
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--lieu="):
			_only = arg.get_slice("=", 1)
	_run()


func _run() -> void:
	for layout: String in Layouts.PEAKS:
		if _only != "" and layout != _only:
			continue
		var site := {"pos": Vector2.ZERO, "y": 0.0, "turn0": Layouts.WAY.turn0, "layout": layout, "quarter": 0}
		_paths(site)
		var rock := _mountain(layout)
		await physics_frame
		await physics_frame
		_crosses(site, "arrivée", DragonFlight.arrival())
		for from: Array in STARTS:
			var spot := Vector2.from_angle(from[0]) * float(from[1]) * float(Creatures.KINDS[Layouts.PEAKS[layout].kind].arena)
			_crosses(site, "envol de %s, cap %.1f" % [spot.snapped(Vector2.ONE * 0.1), from[2]], DragonFlight.outing(site, spot, from[2]))
		for key: String in BLOWS:
			_stands(layout, key)
		rock.free()
	print("RÉSUMÉ vols : %d vérification(s), %d échec(s)" % [_checks, _fails])
	quit(1 if _fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_fails += 1
		print("ÉCHEC : ", what)


## La montagne telle qu'on la voit, et qui arrête les rayons. Le nid s'affaisse quand l'œuf se brise.
func _mountain(layout: String) -> StaticBody3D:
	var rock := StaticBody3D.new()
	root.add_child(rock)
	var place := SiteModel.prepare(layout)
	for part: String in place.lots:
		if part in ["nid", "oeuf"]:
			continue
		for cell: Dictionary in place.lots[part]:
			var node := CollisionShape3D.new()
			node.shape = cell.mesh.create_trimesh_shape()
			(node.shape as ConcavePolygonShape3D).backface_collision = true
			node.transform = Transform3D.IDENTITY if part == "" else SiteModel.frame(layout, part)
			rock.add_child(node)
	return rock


## Son chemin : sans saut ni secousse, et il finit au milieu.
func _paths(site: Dictionary) -> void:
	var away: float = Creatures.KINDS[Layouts.PEAKS[site.layout].kind].arena
	for flight: Dictionary in [DragonFlight.arrival(), DragonFlight.outing(site, Vector2(away, 0), 2.0), DragonFlight.outing(site, Vector2(0, -away), 0.0)]:
		var what := "%s, vol de %.0f s" % [site.layout, flight.seconds]
		var last: Vector3 = DragonFlight.at(site, flight, 0.0)[0]
		var pace := Vector3.INF
		var most := Vector2.ZERO
		for k in range(1, roundi(float(flight.seconds) / Rules.TICK) + 1):
			var now: Vector3 = DragonFlight.at(site, flight, k * Rules.TICK)[0]
			var going := (now - last) / Rules.TICK
			most = Vector2(maxf(most.x, going.length()), maxf(most.y, (going - pace).length() / Rules.TICK if pace.is_finite() else 0.0))
			pace = going
			last = now
		_check(most.x < FASTEST and most.y < HARDEST, "%s : jusqu'à %.0f m/s et %.0f m/s²" % [what, most.x, most.y])
		_check(last.length() < 0.01, "%s : il finit en %s" % [what, last])
		if _detail:
			print("%s : %.0f m/s au plus, %.0f m/s²" % [what, most.x, most.y])


## Le suit du départ à l'arrivée, et cherche ce qu'il traverse.
func _crosses(site: Dictionary, what: String, flight: Dictionary) -> void:
	var seconds: float = flight.seconds
	var start: Array = DragonFlight.at(site, flight, 0.0)
	var view := DragonView.new()
	root.add_child(view)
	view.setup({"id": 7, "kind": Layouts.PEAKS[site.layout].kind, "pos": start[0], "heading": start[1], "health": 1.0, "aloft": not flight.has("spot")})
	view.set_process(false)
	var hits := {}
	var spots := {}
	for frame in roundi((seconds + AFTER) / STEP):
		var t := frame * STEP
		if frame % NEWS == 0:
			var now := DragonFlight.at(site, flight, t)
			view.apply({"pos": now[0], "heading": now[1], "aloft": t < seconds})
		view._process(STEP)
		var touching := _touching(view)
		for part: String in touching:
			hits[part] = int(hits.get(part, 0)) + 1
			spots["%.1f s : %s en %s" % [t, part, touching[part]]] = true
	_check(hits.is_empty(), "%s, %s : il traverse la montagne %s\n   %s" % [site.layout, what, hits, "\n   ".join(spots.keys().slice(0, 12 if not _detail else 60))])
	_check(view.position.length() < 0.1 and not view._motion.flying, "%s, %s : il ne s'est pas posé (%s)" % [site.layout, what, view.position])
	view.free()


## Il attaque du bord de son repaire, face au milieu : c'est là que sa queue passe au plus près des rochers.
func _stands(layout: String, key: String) -> void:
	var kind: String = Layouts.PEAKS[layout].kind
	var move: Dictionary = Moves.MOVES[key]
	var hits := {}
	for k in SIDES:
		var spot := Vector2.from_angle(k * TAU / SIDES) * float(Creatures.KINDS[kind].arena)
		var place := {"pos": Vector3(spot.x, 0, spot.y), "heading": atan2(spot.x, spot.y), "aloft": false}
		var view := DragonView.new()
		root.add_child(view)
		view.setup(place.merged({"id": 7, "kind": kind, "health": 0.9}))
		view.set_process(false)
		view.play_warn(key, [{"shape": move.shape, "pos": place.pos, "dir": -spot.normalized(), "radius": move.radius, "inner": 0.0,
				"angle": move.get("angle", 0.0), "length": 0.0, "width": 0.0, "delay": 0.0}], move.windup)
		for frame in roundi((float(move.windup) + AFTER * 2.0) / STEP):
			if frame % NEWS == 0:
				view.apply(place)
			view._process(STEP)
			if frame % LOOKS == 0:
				for part: String in _touching(view):
					hits["%s, de %s" % [part, spot.snapped(Vector2.ONE * 0.1)]] = true
		view.free()
	_check(hits.is_empty(), "%s, %s au sol : il touche la montagne (%s)" % [layout, key, "\n   ".join(hits.keys().slice(0, 12))])


## Ses parties qui traversent la montagne en ce moment -> où.
func _touching(view: DragonView) -> Dictionary:
	var out := {}
	var space := root.get_world_3d().direct_space_state
	for bone: Array in bones(view):
		var ray := PhysicsRayQueryParameters3D.create(bone[1], bone[2])
		ray.hit_back_faces = true
		var hit := space.intersect_ray(ray)
		if not hit.is_empty() and hit.position.y > LOW:
			out[bone[0]] = (hit.position as Vector3).round()
	return out


## Ce qui le dessine à grands traits, dans le monde : [quoi, d'où, où].
static func bones(view: DragonView) -> Array:
	var chain: Array[Vector3] = [view._head.to_global((Limbs.SHAPE.mouth as Vector3) + Vector3.FORWARD * SPARE), view._head.global_position]
	for k in range(view._neck.size() - 2, -1, -1):
		chain.append(view._neck[k].global_position)
	for piece in view._tail:
		chain.append(piece.global_position)
	chain.append(view._tail[-1].to_global(Vector3.BACK * (2.0 + SPARE)))
	var out := []
	for i in chain.size() - 1:
		out.append(["cou" if i < view._neck.size() else "corps" if i == view._neck.size() else "queue", chain[i], chain[i + 1]])
	var middle: Vector3 = view._trunk.to_global(Limbs.BENDS.corps[1])
	for flank: Vector3 in FLANKS:
		out.append(["flanc", middle, view._trunk.to_global((Limbs.BENDS.corps[1] as Vector3) + flank)])
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		var wrist := view._hands[k].global_position
		out.append(["bras", view._wings[k].global_position, wrist])
		var web := view._motion.webs[k] # les doigts se referment comme dans shaders/dragon.gdshader
		for finger: Array in FINGERS:
			var a := PI * 0.5 + web.y - (PI * 0.5 - float(finger[0])) * (1.0 - web.x)
			var long := float(finger[1]) + SPARE
			out.append(["aile", wrist, view._hands[k].to_global(Vector3(cos(a) * long * side, web.z * long * long * 0.06, sin(a) * long))])
	return out
