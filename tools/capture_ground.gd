extends "res://tools/capture_beauty.gd"
## Sol, murs et végétation : prairie, forêt, chemin, plage, village, rempart, intérieur.
## Mêmes options que capture_beauty.gd :
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_ground.gd -- \
##     --seed=1 --out=captures/sol [--only=prairie,chemin]


func _tour() -> void:
	var meadow := _flat(0.3)
	await _view("prairie", meadow, Vector3(-meadow.x, 0, -meadow.z), -0.22)
	await _view("foret", _forest(), Vector3(0.7, 0, -0.7))
	for i in range(0, _data.N * _data.N, 7):
		var p: Vector2 = _data.cell_pos(i)
		if _data.road_dist[i] < 2.2 and _data.river_dist[i] > 20.0 and _data.blocked[i] == 0 \
				and p.length() > 200.0 and _data.heights[i] > 3.0 and _data.heights[i] < 60.0:
			var j: int = i
			var along := Vector2.ZERO
			for k in 32:
				var d := Vector2.from_angle(k * TAU / 32.0)
				if _data.road_dist[_data.index_at(p.x + d.x * 10.0, p.y + d.y * 10.0)] < 3.3 \
						and d.dot(-p) > along.dot(-p):
					along = d
			if along != Vector2.ZERO:
				await _view("chemin", _ground(Vector3(p.x, 0, p.y)), Vector3(along.x, 0, along.y), -0.3)
				break
	var spawn: Vector3 = _data.spawns[7]
	await _view("plage", spawn, Vector3(-spawn.x, 0, -spawn.z).rotated(Vector3.UP, 1.0), -0.25)
	var v: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == 2)[0]
	var centre := Vector3(v.pos.x, v.y, v.pos.y)
	var from: Vector3 = centre + Vector3(v.pos.x, 0, v.pos.y).normalized() * (v.radius * 0.85)
	await _view("village", _free_near(from), centre - from, -0.12)
	var homes := Homes.new()
	homes.setup(_data)
	for home: Dictionary in homes.list:
		if _data.buildings[home.index].kind != "house":
			continue
		var xf: Transform3D = home.xf
		var at: Vector3 = xf * Vector3(0.0, 0.35, home.half.y - 1.0)
		await _view("interieur", at, -xf.basis.z + xf.basis.x * 0.25, -0.3, {}, true)
		break
	var y: float = _data.castle_y
	await _view("rempart", _ground(Vector3(14, 0, 78)), Vector3(-0.35, 0, -1), 0.1)
	_sim.gate_time = 0.0
	_main._view.open_gates()
	await _view("cour", Vector3(8, y + 0.1, 34), Vector3(-0.35, 0, -1), 0.05)
