extends SceneTree
## Relève le terrain d'un lieu de l'île, pour que l'atelier (chantier.py) y pose ses pièces à la bonne hauteur.
## Se copie dans tools/ d'une copie du jeu, puis :
##   godot --headless --path . -s tools/_releve.gd -- --seed=1 --lieu=village:9|dragon --rayon=170 --out=/chemin/terrain.json
## Écrit : le repère du lieu (at, y, turn : l'axe z local regarde la mer, ou la placette de la montagne),
## les points de la grille autour de lui (numéro, x et z locaux, hauteur, route, rivière, rivage) et, pour la
## montagne, le sentier et les objets de l'énigme.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")


func _initialize() -> void:
	var args := {"seed": "1", "lieu": "village:9", "rayon": "170", "out": ""}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).trim_prefix("--")] = arg.get_slice("=", 1)
	var data = IslandGenerator.generate(int(args.seed))
	var out := {"seed": int(args.seed), "lieu": args.lieu}
	var at: Vector2
	var facing := Vector2.DOWN
	if args.lieu == "dragon":
		var g: Dictionary = data.dragon
		at = g.pos
		out.y = g.y
		facing = (Vector2(g.court) - at).normalized()
		for key: String in g:
			out["dragon_" + key] = _plain(g[key])
	else:
		var v: Dictionary = data.villages[int(args.lieu.get_slice(":", 1))]
		at = v.pos
		out.y = v.y
		out.radius = v.radius
		facing = _toward_sea(data, at)
		var homes := []
		for b: Dictionary in data.buildings:
			if b.get("village", -1) == int(args.lieu.get_slice(":", 1)):
				homes.append([b.kind, b.pos.x, b.pos.y, b.pos.z, b.rot, b.size.x, b.size.y, b.size.z])
		out.homes = homes
	var turn := atan2(facing.x, facing.y)
	out.at = [at.x, at.y]
	out.turn = turn
	var reach := float(args.rayon)
	var keys := ["i", "x", "z", "h", "road", "river", "inland"]
	for key: String in keys:
		out[key] = []
	for i in data.heights.size():
		var p: Vector2 = data.cell_pos(i) - at
		if maxf(absf(p.x), absf(p.y)) > reach:
			continue
		var q := p.rotated(turn) # vers le repère local : z le long de « facing »
		out.i.append(i)
		out.x.append(snappedf(q.x, 0.001))
		out.z.append(snappedf(q.y, 0.001))
		out.h.append(snappedf(data.heights[i], 0.001))
		out.road.append(snappedf(data.road_dist[i], 0.01))
		out.river.append(snappedf(data.river_dist[i], 0.01))
		out.inland.append(snappedf(data.inland[i], 0.0001))
	var file := FileAccess.open(args.out, FileAccess.WRITE)
	file.store_string(JSON.stringify(out))
	file.close()
	print("relevé : ", out.i.size(), " points, repère ", out.at, " tour ", snappedf(turn, 0.001))
	quit()


func _toward_sea(data, at: Vector2) -> Vector2:
	var best := INF
	var found := Vector2.DOWN
	for k in 96:
		var d := Vector2.from_angle(k * TAU / 96.0)
		for r in range(10, 260, 3):
			if data.height_at(at.x + d.x * r, at.y + d.y * r) < 0.0:
				if r < best:
					best = r
					found = d
				break
	return found


func _plain(value: Variant) -> Variant:
	if value is Vector2:
		return [value.x, value.y]
	if value is Vector3:
		return [value.x, value.y, value.z]
	if value is Array or value is PackedVector2Array or value is PackedVector3Array:
		var list := []
		for v in value:
			list.append(_plain(v))
		return list
	if value is Dictionary:
		var table := {}
		for key in value:
			table[str(key)] = _plain(value[key])
		return table
	return value
