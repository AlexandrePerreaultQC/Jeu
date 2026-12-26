extends RefCounted
## Les postes de travail des villages : l'enclume du forgeron près d'une maison, le coin du
## pêcheur au bord de l'eau. Déduits de l'île seule (le serveur y envoie l'habitant, l'écran
## y dessine les outils), sans tirage ni nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")

const FORGE_GAP := 2.2     ## du mur au poste (m)
const SHORE_REACH := 220.0  ## l'eau du pêcheur, au plus à cette distance du village
const WATER_REACH := 4.0   ## le pêcheur se tient à cette distance de l'eau au plus
const ROAD_CLEAR := 2.0    ## hors des chemins
const CLEAR := 1.0         ## à distance de tout bâtiment (m)


## [{village, place (« forge » ou « shore »), pos: Vector2, face: Vector2 (vers l'ouvrage)}]
static func find(data: IslandData) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for index in data.villages.size():
		var v := data.villages[index]
		# Les seuls bâtiments qui peuvent gêner un poste de ce village.
		var near := data.buildings.filter(func(b: Dictionary) -> bool:
			return Vector2(b.pos.x, b.pos.z).distance_to(v.pos) < float(v.radius) + SHORE_REACH + 40.0)
		var forge := _forge(data, index, near)
		if not forge.is_empty():
			out.append(forge)
		var shore := _shore(data, index, near)
		if not shore.is_empty():
			out.append(shore)
	return out


static func _forge(data: IslandData, village: int, near: Array) -> Dictionary:
	for b: Dictionary in near:
		if b.get("village", -1) != village or not BuildingPlan.enterable(b.kind):
			continue
		var centre := Vector2(b.pos.x, b.pos.z)
		# Sur les côtés puis derrière : le devant reste à la porte.
		for local: Vector2 in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, -1)]:
			var half := Vector2(b.size.x, b.size.z) * 0.5
			var out := (half * local).length() + FORGE_GAP
			var dir := local.rotated(-b.rot)
			var p := centre + dir * out
			if _clear(data, p, near) and _clear(data, p - dir * 0.9, near):
				return {"village": village, "place": "forge", "pos": p, "face": -dir}
	return {}


## Le plus proche bord d'eau (rivière ou mer) autour du village.
static func _shore(data: IslandData, village: int, near: Array) -> Dictionary:
	var v := data.villages[village]
	for ring in range(int(float(v.radius) * 0.5), int(SHORE_REACH), 5):
		for k in 40:
			var p: Vector2 = v.pos + Vector2.from_angle(k * TAU / 40) * float(ring)
			var h := data.height_at(p.x, p.y)
			if h < 0.2 or h > 4.0:
				continue
			for a in 8:
				var dir := Vector2.from_angle(a * TAU / 8)
				var q := p + dir * WATER_REACH
				if (data.height_at(q.x, q.y) < -0.1 or data.river_dist[data.index_at(q.x, q.y)] <= 0.0) \
						and _clear(data, p, near):
					return {"village": village, "place": "shore", "pos": p, "face": dir}
	return {}


## Un sol où l'on tient debout : sec, hors chemins, à l'écart des bâtiments.
static func _clear(data: IslandData, p: Vector2, near: Array) -> bool:
	if data.height_at(p.x, p.y) < 0.2:
		return false
	var i := data.index_at(p.x, p.y)
	if data.blocked[i] != 0 or data.road_dist[i] < ROAD_CLEAR or data.river_dist[i] < 0.6 \
			or data.slope_at(p.x, p.y) > 0.25:
		return false
	for b: Dictionary in near:
		var reach := maxf(b.size.x, b.size.z) + CLEAR
		if absf(b.pos.x - p.x) > reach or absf(b.pos.z - p.y) > reach:
			continue
		var local := Vector2(p.x - b.pos.x, p.y - b.pos.z).rotated(b.rot)
		if absf(local.x) < b.size.x * 0.5 + CLEAR and absf(local.y) < b.size.z * 0.5 + CLEAR:
			return false
	return true
