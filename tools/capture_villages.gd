extends "res://tools/capture_beauty.gd"
## Bourgs et maisons, de près et de loin, plus la cour du château et le rappel des touches.
## Mêmes options que capture_beauty.gd :
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_villages.gd -- \
##     --seed=1 --out=captures/villages [--only=bourg3,cour] [--mesure=90]


func _tour() -> void:
	var spawn: Vector3 = _data.spawns[7]
	await _view("aide", spawn, Vector3(-spawn.x, 0, -spawn.z))

	for tier in [1, 2, 3]:
		var villages: Array = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == tier)
		var v: Dictionary = villages[0]
		var index: int = _data.villages.find(v)
		var centre := Vector3(v.pos.x, v.y, v.pos.y)
		var out := Vector3(v.pos.x, 0, v.pos.y).normalized()
		var from: Vector3 = centre + out * (v.radius * 0.85)
		await _view("bourg%d" % tier, _free_near(from), centre - from, -0.12)
		from = centre + out.rotated(Vector3.UP, 0.9) * (v.radius * 0.35)
		await _view("place%d" % tier, _free_near(from), centre - from + out.cross(Vector3.UP) * 8.0, -0.2)
		from = centre + out * (v.radius + 55.0)
		await _view("loin%d" % tier, _free_near(from), centre - from, -0.02)
		var houses: Array = _data.buildings.filter(func(b: Dictionary) -> bool:
				return b.get("village", -1) == index)
		for k in mini(2, houses.size()):
			var b: Dictionary = houses[k]
			var turn := Basis(Vector3.UP, b.rot)
			var front: Vector3 = b.pos + turn * Vector3(b.size.x * 0.3, 0, b.size.z * 0.5 + 5.0)
			await _view("maison%d_%d" % [tier, k], _ground(front), b.pos - front, -0.02)
		var last: Dictionary = houses[houses.size() - 1]
		var basis := Basis(Vector3.UP, last.rot)
		var side: Vector3 = last.pos + basis * Vector3(last.size.x * 0.5 + 6.0, 0, -last.size.z * 0.5 - 4.0)
		await _view("pignon%d" % tier, _ground(side), last.pos - side, -0.02)

	# Chaque sorte de décor, vue de devant (un peu de côté).
	for kind: String in ["cart", "hay", "barrels", "crates", "firewood", "stall", "rack"]:
		var found: Array = _data.buildings.filter(func(b: Dictionary) -> bool:
				return b.kind == kind and Vector2(b.pos.x, b.pos.z).length() > 80.0)
		if found.is_empty() or kind == "rack":
			continue
		var b: Dictionary = found[0]
		var turn := Basis(Vector3.UP, b.rot)
		var from: Vector3 = b.pos + turn * Vector3(2.0, 0, 4.0)
		await _view("decor_" + kind, _ground(from), b.pos - from, -0.22)

	var y: float = _data.castle_y
	_sim.gate_time = 0.0
	_main._view.open_gates()
	await _view("cour", Vector3(8, y + 0.1, 34), Vector3(-0.25, 0, -1), 0.0)
	await _view("cour_rempart", Vector3(20, y + 0.1, 41), Vector3(0.3, 0, 1), -0.08)
	await _view("cour_rempart2", Vector3(-22, y + 0.1, 41), Vector3(-0.5, 0, 1), -0.1)
	await _view("cour_cote", Vector3(-38, y + 0.1, 30), Vector3(1, 0, -0.55), -0.1)
