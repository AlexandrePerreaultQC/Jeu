extends SceneTree
## La météorite et le golem de magma : moment, place visée, impact, golem, gardes, bots.
## godot --headless --path . -s tests/meteor_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Data := preload("res://src/game/meteor_rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const Rules := preload("res://src/game/rules.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")
const Scorch := preload("res://src/view/scorch.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const SiteGlows := preload("res://src/view/site_glows.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := 0
var _script_errors := ErrorCounter.new()


func _initialize() -> void:
	OS.add_logger(_script_errors)
	await process_frame # l'arbre est prêt : les échantillons ont une place dans le monde
	_data()
	_event(1)
	_event(7)
	_view()
	_errors += _script_errors.count
	print("meteor_test : %s" % ("OK" if _errors == 0 else "%d échec(s)" % _errors))
	quit(1 if _errors > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_errors += 1
		printerr("ÉCHEC : ", what)


func _data() -> void:
	var stats: Dictionary = Creatures.KINDS[Data.BOSS]
	_check(stats.moves.size() >= 20, "au moins vingt attaques")
	for key: String in Creatures.moves_of(stats):
		var move: Dictionary = Moves.MOVES.get(key, {})
		_check(not move.is_empty(), "attaque inconnue : " + key)
		if move.is_empty():
			continue
		_check(Rules.ATTACKS.has(move.cause), "dégâts inconnus : " + String(move.cause))
		_check(move.gesture == "" or Gestures.GESTURES.has(move.gesture), "geste inconnu : " + String(move.gesture))
		_check(float(move.windup) >= 0.8, "annonce trop courte : " + key)


## La roche avance à chaque image, même quand le serveur n'a rien dit depuis la précédente.
func _view() -> void:
	var client := MatchClient.new()
	var view := MeteorView.new()
	root.add_child(view)
	view.setup(IslandGenerator.generate(1), client)
	view.set_process(false)
	client.meteor = {"pos": Vector3(100, 10, 100), "left": 5.0, "fall": Data.FALL_SECONDS, "radius": Data.RADIUS}
	var heights: Array[float] = []
	for k in 60: # 144 images par seconde, une nouvelle du serveur toutes les 14
		if k % 14 == 13:
			client.meteor.left -= 14.0 / 144.0
		view._process(1.0 / 144.0)
		heights.append(view._ball.position.y)
	var steps := range(1, heights.size()).map(func(i: int) -> float: return heights[i - 1] - heights[i])
	_check(steps.min() > 0.0 and steps.max() < steps.min() * 2.0,
			"chute saccadée : pas de %.2f à %.2f m" % [steps.min(), steps.max()])
	var used := _looks(view)
	client.meteor.left = 0.0
	view._process(1.0 / 144.0)
	_check(view.cratered() and not view.falling(), "pas de cratère à l'arrivée")
	used.merge(_looks(view))
	_prepared(used)
	view.queue_free()
	_hugs(IslandGenerator.generate(1))


## Tout ce que la chute puis le cratère dessinent passe derrière l'écran de chargement (warmup.gd) : sinon la
## première partie se fige (0,7 s mesurées).
func _prepared(used: Dictionary) -> void:
	var shown := Node3D.new()
	root.add_child(shown)
	MeteorView.sample(shown, Vector3.ZERO)
	SiteGlows.halos(shown, [[0.0, 0.0, 0.0, MeteorView.HALO.color, 1.0]]) # montrés par site_view.gd
	var ready := _looks(shown)
	ready[[SiteModel.SHADERS.plein, false]] = true # la terre du cratère : celle des lieux de l'île
	_check(used.size() >= 6, "matières de la météorite : %d" % used.size())
	for look: Array in used:
		_check(ready.has(look), "matière jamais préparée au chargement : %s" % [look])
	shown.free()


## Ce que la carte graphique prépare pour ces nœuds : [nuanceur ou réglages d'une matière toute faite, répété].
func _looks(under: Node) -> Dictionary:
	var out := {}
	for node: GeometryInstance3D in under.find_children("*", "GeometryInstance3D", true, false):
		var many := node is MultiMeshInstance3D or node is CPUParticles3D
		var mesh: Mesh = node.multimesh.mesh if node is MultiMeshInstance3D else node.mesh
		var paint: Material = node.material_override if node.material_override != null else mesh.surface_get_material(0)
		if paint is ShaderMaterial:
			out[[paint.shader, many]] = true
		elif paint is StandardMaterial3D:
			out[[[paint.shading_mode, paint.transparency, paint.cull_mode, paint.disable_fog, paint.vertex_color_use_as_albedo], many]] = true
	return out


## Sur une pente, tout le cratère suit le relief ; arrivé après coup, on le voit aussi.
func _hugs(data: RefCounted) -> void:
	var steep := Vector3.ZERO
	var most := 0.0
	for i in range(0, data.N * data.N, 37):
		var p: Vector2 = data.cell_pos(i)
		var tilt := absf(data.surface_at(p.x + 8.0, p.y) - data.surface_at(p.x - 8.0, p.y)) / 16.0
		if data.heights[i] > 5.0 and tilt > most and tilt < 0.6:
			most = tilt
			steep = Vector3(p.x, data.surface_at(p.x, p.y), p.y)
	var client := MatchClient.new()
	var view := MeteorView.new()
	root.add_child(view)
	view.setup(data, client)
	view.set_process(false)
	client.meteor = {"pos": steep, "left": 0.0, "fall": Data.FALL_SECONDS, "radius": Data.RADIUS}
	view._process(0.01)
	_check(view.cratered(), "pas de cratère pour qui arrive après coup")
	var low := INF
	var high := -INF
	var above := INF # la suie, elle, n'entre jamais dans le sol
	for node: MeshInstance3D in view._crater.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D):
		var soot: bool = node.material_override == null and node.mesh.surface_get_material(0).shader == MeteorView.ScorchShader
		for q: Vector3 in node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			var over: float = node.position.y + q.y - data.surface_at(node.position.x + q.x, node.position.z + q.z)
			low = minf(low, over)
			high = maxf(high, over)
			if soot:
				above = minf(above, over)
	_check(low > -0.6 and high < 1.8, "cratère sur une pente de %.2f : de %.2f à %.2f m du sol" % [most, low, high])
	_check(above > 0.02 and above < 0.2, "la suie est à %.2f m du sol" % above)
	var late := ShaderMaterial.new() # une plante dépliée après la chute brûle aussi
	Scorch.watch(late)
	_check(Scorch.area().z > 0.0 and late.get_shader_parameter("scorched") == Scorch.area(), "l'herbe du cratère n'a pas brûlé")
	view.free()


func _event(seed_value: int) -> void:
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(seed_value), seed_value, 1)
	var sim: MatchSim = server.sim
	var tag := "île %d : " % seed_value
	_check(sim.meteor.mark(sim.time).is_empty() and not sim.meteor.due(sim), tag + "rien au départ")
	# Le milieu de partie : le plus grand tueur est visé.
	sim.tick = roundi(Data.LATEST / Rules.TICK)
	sim.time = sim.tick * Rules.TICK
	sim.fighters[4].kills = 5
	var prey := sim.fighters[4]
	server.tick()
	_check(sim.meteor.hunter == prey.id, tag + "vise le plus grand tueur")
	_check(sim.meteor.phase == sim.meteor.Phase.FALLING, tag + "la météorite tombe")
	if sim.meteor.phase != sim.meteor.Phase.FALLING:
		return
	var spot := sim.meteor.spot
	var gap := Vector2(spot.x - prey.pos.x, spot.z - prey.pos.z).length()
	_check(gap >= Data.NEAR - 1.0 and gap <= Data.FARTHEST + 1.0, tag + "près de sa cible (%d m)" % int(gap))
	_check(sim.ground.is_free(spot.x, spot.z), tag + "sur une place libre")
	_check(sim.events.any(func(e: Dictionary) -> bool: return e.t == "meteor"), tag + "annoncée")
	# Vive, mais on a le temps de sortir de la zone au pas, réaction comprise.
	_check(float(sim.meteor.mark(sim.time).left) > Data.RADIUS / Rules.WALK_SPEED + 2.0
			and Data.FALL_SECONDS <= 8.0, tag + "la chute est vive et esquivable")
	# Qui reste dessous meurt, même cuirassé ; les autres non.
	var under := sim.fighters[1]
	under.armor = 3
	under.hp = Rules.MAX_HP
	var away := sim.fighters[2]
	var away_hp := away.hp
	var golem: RefCounted = null
	for k in roundi((Data.FALL_SECONDS + 1.0) / Rules.TICK):
		under.pos = spot + Vector3(2, 0, 0)
		away.pos = spot + Vector3(Data.RADIUS + 9.0, 0, 0)
		away.hp = away_hp
		server.tick()
		if sim.meteor.golem != 0:
			break
	_check(not under.alive, tag + "sous la météorite, on meurt")
	_check(away.alive, tag + "à l'écart, on vit")
	_check(sim.meteor.golem != 0, tag + "le golem sort")
	if sim.meteor.golem == 0:
		return
	golem = sim.being(sim.meteor.golem)
	_check(golem.kind == Data.BOSS and golem.alive and golem in sim.population.bosses, tag + "golem en jeu")
	_check(float(sim.meteor.mark(sim.time).left) == 0.0, tag + "cratère")
	# Il attaque qui est en vue.
	var foe := away
	var casts := {}
	var start: Vector3 = golem.pos
	for k in roundi(40.0 / Rules.TICK):
		if foe.alive:
			foe.hp = Rules.MAX_HP
			if foe.pos.distance_to(golem.pos) > 9.0:
				foe.pos = golem.pos + Vector3(6, 0, 0)
		golem.hp = golem.stats.hp
		server.tick()
		if golem.boss.has("cast"):
			casts[golem.boss.cast.key] = true
	_check(casts.size() >= 4, tag + "il varie ses attaques (%d)" % casts.size())
	# Les gardes s'en prennent à lui.
	var guard: RefCounted = sim.population.add(sim, "militia",
			Vector2(golem.pos.x + 2.0, golem.pos.z), 999999, -1)
	guard.span_ticks = 1
	var before: float = golem.hp
	for k in roundi(20.0 / Rules.TICK):
		guard.hp = guard.stats.hp
		if golem.hp < before:
			break
		server.tick()
	_check(golem.hp < before, tag + "un garde proche le blesse")
