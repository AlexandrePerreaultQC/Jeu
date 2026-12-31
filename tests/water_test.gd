extends SceneTree
## L'écume des piles de pont reste posée sur la rivière : ni en l'air, ni sous l'eau, ni à
## travers le pont, ni sur la terre ferme.
## godot --headless --path . -s tests/water_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Generator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const WaterView := preload("res://src/view/water_view.gd")

const LandingView := preload("res://src/view/landing_view.gd")

const SHORE_CELL := 100.0 ## côté d'une case de mer au plus, près de l'île
const NEAR := 0.3         ## plan proche de la caméra d'arrivée, au moins
const MAX_GAP := 0.1 ## mètres entre l'écume et la surface de l'eau

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_test_shore()
	var triangles := 0
	var worst := 0.0
	for island in range(1, 6):
		var data: IslandData = Generator.generate(island)
		var points: PackedVector3Array = WaterView.wake_triangles(data).points
		_check(data.bridges.is_empty() or not points.is_empty(), "île %d : aucune écume" % island)
		@warning_ignore("integer_division")
		triangles += points.size() / 3
		var water := _ribbon_triangles(data)
		var gap := 0.0
		var dry := 0
		var deck := 0
		for k in range(0, points.size(), 3):
			var a := points[k]
			var b := points[k + 1]
			var c := points[k + 2]
			var near := _around(water, a)
			# Sommets, milieux des côtés et centre.
			for p: Vector3 in [a, b, c, (a + b) * 0.5, (b + c) * 0.5, (c + a) * 0.5, (a + b + c) / 3.0]:
				var level := WaterView.surface_at(near, p.x, p.z)
				gap = maxf(gap, absf(p.y - level))
				if WaterView._surface_height(data, p.x, p.z) > level: # le relief affiché
					dry += 1
				for bridge: Dictionary in data.bridges:
					var local: Vector3 = Basis(Vector3.UP, bridge.rot).inverse() * (p - bridge.pos)
					if (absf(local.x) < float(bridge.length) * 0.5 and absf(local.z) < IslandData.BRIDGE_HALF_WIDTH
							and local.y > -0.1):
						deck += 1
		worst = maxf(worst, gap)
		_check(gap < MAX_GAP, "île %d : écume à %.2f m de la surface" % [island, gap])
		_check(dry == 0, "île %d : %d points d'écume sur la terre" % [island, dry])
		_check(deck == 0, "île %d : %d points d'écume à hauteur du tablier" % [island, deck])
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ eau : %s (%d triangles d'écume, écart max %.3f m, %d échec(s), %d erreur(s))" % [
			"ÉCHEC" if failed else "OK", triangles, worst, _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## La plage clignotait à l'arrivée en barque : la mer, d'un seul carré de 40 km vu de très près, passait devant puis
## derrière le sable à chaque image.
func _test_shore() -> void:
	_check(LandingView.CAMERA_NEAR >= NEAR, "caméra d'arrivée : plan proche à %.2f m" % LandingView.CAMERA_NEAR)
	var arrays := WaterView.sea_mesh().surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var far := 0.0
	for k in range(0, index.size(), 3):
		var a := points[index[k]]
		far = maxf(far, a.x)
		if maxf(absf(a.x), absf(a.z)) < IslandData.HALF:
			var side := maxf(absf(points[index[k + 2]].x - a.x), absf(points[index[k + 1]].x - a.x))
			_check(side <= SHORE_CELL, "mer : case de %.0f m en %s" % [side, a])
	_check(far > IslandData.HALF * 10.0, "la mer s'arrête à %.0f m" % far)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


## Tous les triangles des rubans de rivière, tels qu'ils sont affichés.
func _ribbon_triangles(data: IslandData) -> PackedVector3Array:
	var out := PackedVector3Array()
	for river: Dictionary in data.rivers:
		var mesh := WaterView._river_mesh(data, river)
		if mesh == null:
			continue
		var arrays := mesh.surface_get_arrays(0)
		for i: int in arrays[Mesh.ARRAY_INDEX]:
			out.append(arrays[Mesh.ARRAY_VERTEX][i])
	return out


func _around(triangles: PackedVector3Array, p: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	for k in range(0, triangles.size(), 3):
		if Vector2(triangles[k].x - p.x, triangles[k].z - p.z).length() < 16.0:
			out.append_array([triangles[k], triangles[k + 1], triangles[k + 2]])
	return out
