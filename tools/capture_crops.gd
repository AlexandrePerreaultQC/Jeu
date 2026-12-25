extends "res://tools/capture_beauty.gd"
## Champs : de loin, au bord, dedans. Mêmes options que capture_beauty.gd (tournee : loin,
## bord, dedans, debout).


func _tour() -> void:
	var fields: Array = _data.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "field")
	for k in mini(fields.size(), 2):
		var b: Dictionary = fields[k * 5 % fields.size()]
		var home := Vector3(b.pos.x, 0, b.pos.z)
		var way := Vector3(cos(b.rot), 0, -sin(b.rot))
		await _view("loin%d" % k, _ground(home - way * 32.0), way, -0.12)
		await _view("bord%d" % k, _ground(home - way * 13.0), way, -0.15)
		await _view("dedans%d" % k, _ground(home), way, -0.25)
