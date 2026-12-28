extends SceneTree
## Bots, bêtes et chiens contournent les troncs, les rochers et le décor : jamais au travers,
## jamais coincés.
## godot --headless --path . -s tests/obstacles_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Generator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Obstacles := preload("res://src/game/obstacles.gd")

const STEP := 0.2

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	var data: IslandData = Generator.generate(1)
	var obstacles := Obstacles.new()
	obstacles.setup(data)
	for kind: String in ["oak", "pine", "rock"]:
		var seen := 0
		var walks := 0
		var deepest := 0.0
		var lost := 0
		for k in range(0, data.trees.size(), 41):
			var tree: Dictionary = data.trees[k]
			if tree.kind != kind or seen >= 40:
				continue
			var centre := Vector2(tree.pos.x, tree.pos.z)
			var radius: float = (IslandData.ROCK_RADIUS if kind == "rock" else IslandData.TRUNK_RADIUS) * tree.scale
			if _crowded(data, centre):
				continue
			seen += 1
			for off: float in [0.0, 0.1, -0.4]:
				walks += 1
				var at := centre + Vector2(-5.0, off)
				var goal := centre + Vector2(5.0, off)
				for step in 120:
					var next := obstacles.deflect(at, at.move_toward(goal, STEP))
					_check(at.distance_to(next) <= STEP * 2.1, "%s : saut de %.2f m" % [kind, at.distance_to(next)])
					at = next
					deepest = maxf(deepest, radius + Obstacles.BODY - at.distance_to(centre))
					if at.distance_to(goal) < 0.05:
						break
				lost += int(at.distance_to(goal) >= 0.05)
		_check(seen > 0, "%s : rien à contourner" % kind)
		_check(deepest < 0.02, "%s : enfoncé de %.2f m" % [kind, deepest])
		_check(lost == 0, "%s : %d marches sur %d n'arrivent pas" % [kind, lost, walks])
	var tree: Vector3 = data.trees[0].pos
	var inside := Vector2(tree.x, tree.z)
	_check(obstacles.hides(inside + Vector2(0.6, 0.0), inside), "un point dans un tronc n'est pas signalé")
	_check(not obstacles.hides(inside + Vector2(6.0, 0.0), inside), "signalé avant d'y être")
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ obstacles : %s (%d échec(s), %d erreur(s))" % ["ÉCHEC" if failed else "OK",
			_failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## Un autre obstacle tout près fausserait la marche d'essai.
func _crowded(data: IslandData, p: Vector2) -> bool:
	var near := 0
	for t: Dictionary in data.trees:
		near += int(Vector2(t.pos.x, t.pos.z).distance_to(p) < 6.0)
	# Une arrivée prise dans un rocher ou un mur ne dirait rien du tronc.
	return near > 1 or data.buildings.any(func(b: Dictionary) -> bool:
		return Vector2(b.pos.x, b.pos.z).distance_to(p) < 5.0 + Vector2(b.size.x, b.size.z).length() * 0.5 + Obstacles.BODY)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		if _failures < 12:
			print("ÉCHEC : " + what)
