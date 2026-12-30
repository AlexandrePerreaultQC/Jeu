extends RefCounted
## Où brillent les lumières d'une île, et à quelles heures. Aucun nœud de scène : tout
## découle de l'île (déjà bâtie) et de son numéro, par un tirage à part qui ne touche pas
## à celui du générateur. Les maisons abandonnées, que seul le serveur connaît, ne comptent
## pas : ici, toute maison de village passe pour habitée.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Settings := preload("res://src/view/light_settings.gd")
const Themes := preload("res://src/world/lair_themes.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const SiteSettings := preload("res://src/view/site_settings.gd")
const Styles := preload("res://src/world/island_styles.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const TownWorks := preload("res://src/view/town_works.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")

const NORMALS: Array[Vector2] = BuildingPlan.NORMALS
const ALWAYS := Vector2(-100.0, 100.0) ## un âtre brûle à toute heure


## Heure du jour (0 à 24) en heure « du soir » (12 à 36).
static func evening(hour: float) -> float:
	return hour + 24.0 if hour < 12.0 else hour


## De 0 (éteint) à 1, comme les shaders : at = (allumage, extinction).
static func power(at: Vector2, late: float) -> float:
	return smoothstep(at.x, at.x + Settings.FADE, late) * (1.0 - smoothstep(at.y, at.y + Settings.FADE, late))


## {panes: [{pos, out: Vector3, size: Vector2, at: Vector2, color, home}],
##  halos: [{kind, pos, at, phase}], pools: [{kind, pos, at, phase}] (et radius, color s'ils sont à eux ; up : vers où
##  regarde le sol, s'il penche),
##  torches: [{model, xf, pos (flamme), size, at, phase}], fires: [{pos (au sol), at, phase}] (les repaires),
##  lamps: [{model, xf}] (réverbères), spots: [{pos, at, phase, color}] (où une vraie lumière peut s'allumer)}
static func make(data: IslandData) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([data.seed_value, "lumieres"])
	var out := {"panes": [], "halos": [], "pools": [], "torches": [], "fires": [], "lamps": [], "spots": []}
	var walls := {} # [village, côté] : pans de rempart debout
	for b: Dictionary in data.buildings:
		if b.kind == "town_wall":
			walls[[b.ring, b.side]] = true
	for k in data.buildings.size():
		var b: Dictionary = data.buildings[k]
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var style := Styles.at(data, b.pos.x, b.pos.z)
		var torch := PropLooks.of("torch", style)
		if BuildingPlan.enterable(b.kind):
			_home(out, rng, data, b, k, xf, style)
		elif b.kind == "town_wall":
			_town_wall(out, rng, torch, b, xf, walls)
		elif b.kind == "castle_brazier":
			_brazier(out, rng, data, HomeFittings.brazier(b), xf)
		elif b.kind == "well":
			_lantern(out, rng, data, PropLooks.of("well", style), xf)
		if TownWorks.has(b):
			for piece in TownWorks.pieces(b):
				_lantern(out, rng, data, piece[0], xf * (piece[1] as Transform3D))
		for spot: Array in Settings.WALL_TORCHES.get(b.kind, []):
			var s: Vector3 = b.size
			_torch(out, rng, torch, xf, Vector3(spot[0] * s.x * 0.5, spot[1], spot[2] * s.z * 0.5), spot[2])
	for bridge in data.bridges:
		var model := BridgeCatalog.model(bridge)
		_lantern(out, rng, data, model[0], Transform3D(Basis(Vector3.UP, bridge.rot), bridge.pos).scaled_local(Vector3(model[1], 1.0, 1.0)))
	for v: Dictionary in data.villages:
		if v.has("coast"):
			_site(out, rng, data, SiteModel.fires(v.coast), CoastPlan.frame(v))
	if not data.dragon.is_empty():
		_site(out, rng, data, SiteModel.fires(data.dragon.layout), DragonPlan.frame(data.dragon))
	_street_lamps(out, rng, data)
	for lair: Dictionary in data.lairs:
		if lair.spec.has("fires"):
			continue # les siens brûlent jour et nuit (cave_mesh.gd)
		var bowl: float = PropModel.fires(Themes.fire(lair)).flames[0][1]
		for foot in Themes.ring_fires(lair):
			var at := foot + Vector3.UP * bowl
			var hours := _nightfire(rng)
			var phase := rng.randf() * TAU
			out.fires.append({"pos": at, "at": hours, "phase": phase})
			out.spots.append({"pos": at + Vector3.UP * 1.2, "at": hours, "phase": phase, "color": Settings.OMNI.color})
			out.halos.append({"kind": "camp", "pos": at + Vector3.UP * 0.7, "at": hours, "phase": phase})
			out.pools.append({"kind": "camp", "pos": foot + Vector3.UP * 0.12, "at": hours, "phase": phase})
	return out


static func _nightfire(rng: RandomNumberGenerator) -> Vector2:
	var set_up := Settings.NIGHTFIRE
	return Vector2(rng.randf_range(set_up.on[0], set_up.on[1]), rng.randf_range(set_up.off[0], set_up.off[1]))


## Les réverbères : autour du puits, le plus loin possible les uns des autres, leur lanterne tournée vers lui.
## Simple décor, comme les lanternes des portes : un poteau mince n'arrête ni un pas ni une flèche, partout pareil.
static func _street_lamps(out: Dictionary, rng: RandomNumberGenerator, data: IslandData) -> void:
	var set_up := Settings.STREET_LAMPS
	for k in data.villages.size():
		var village: Dictionary = data.villages[k]
		if village.has("coast"):
			continue
		var well := IslandData.well_of(village)
		var farthest: float = set_up.reach[-1]
		var around := data.buildings.filter(func(b: Dictionary) -> bool:
				return Vector2(b.pos.x, b.pos.z).distance_to(well) < farthest + Vector2(b.size.x, b.size.z).length() * 0.5 + 1.0)
		var free: Array[Vector2] = []
		for reach: float in set_up.reach:
			for turn in int(set_up.turns):
				var p := well + Vector2.from_angle(TAU * turn / float(set_up.turns)) * reach
				if data.road_dist[data.index_at(p.x, p.y)] >= float(set_up.road) and _clear(around, p, set_up.room):
					free.append(p)
		if free.is_empty():
			continue
		var model := PropLooks.of("street_lamp", Styles.of_village(data, k))
		var chosen: Array[Vector2] = [free[rng.randi_range(0, free.size() - 1)]]
		while chosen.size() < int(set_up["village" if TownCatalog.of(village).is_empty() else "town"]):
			var gap := func(p: Vector2) -> float: # son plus proche voisin
				return chosen.reduce(func(least: float, q: Vector2) -> float: return minf(least, p.distance_to(q)), INF)
			chosen.append(free.reduce(func(best: Vector2, p: Vector2) -> Vector2: return p if gap.call(p) > gap.call(best) else best))
		for p in chosen:
			var to := well - p
			var xf := Transform3D(Basis(Vector3.UP, -to.angle()), Vector3(p.x, data.height_at(p.x, p.y), p.y))
			out.lamps.append({"model": model, "xf": xf})
			_lantern(out, rng, data, model, xf)
			var lamp: Array = PropModel.fires(model).halos[0]
			out.spots.append({"pos": xf * Vector3(0, lamp[1], 0), "at": out.halos[-1].at, "phase": out.halos[-1].phase,
					"color": Color(String(lamp[3]))})


## Un brasero du château : sa flamme brûle à toute heure (island_view.gd) ; le soir, elle éclaire la cour.
static func _brazier(out: Dictionary, rng: RandomNumberGenerator, data: IslandData, fitting: Array, xf: Transform3D) -> void:
	var fire: Array = PropModel.fires(fitting[0]).flames[0]
	var flame := xf * (fitting[1] as Transform3D) * Vector3(fire[0], fire[1], fire[2])
	var hours := _nightfire(rng)
	var phase := rng.randf() * TAU
	out.spots.append({"pos": flame + Vector3.UP * 0.6, "at": hours, "phase": phase, "color": Settings.OMNI.color})
	out.halos.append({"kind": "torch", "pos": flame + Vector3.UP * 0.3, "at": hours, "phase": phase})
	var foot := Vector3(flame.x, data.height_at(flame.x, flame.z) + 0.12, flame.z)
	out.pools.append({"kind": "camp", "pos": foot, "at": hours, "phase": phase})


## Aucun de ces bâtiments à moins de « room » (m) de p.
static func _clear(buildings: Array, p: Vector2, room: float) -> bool:
	return buildings.all(func(b: Dictionary) -> bool:
		var local := (p - Vector2(b.pos.x, b.pos.z)).rotated(b.rot).abs() - Vector2(b.size.x, b.size.z) * 0.5
		return maxf(local.x, local.y) > room)


## Les lanternes d'un objet au modèle choisi, posé en xf.
static func _lantern(out: Dictionary, rng: RandomNumberGenerator, data: IslandData, model: String, xf: Transform3D) -> void:
	_site(out, rng, data, PropModel.fires(model), xf)


## Les lanternes d'un lieu d'un seul tenant ou d'un objet : leurs halos, et la lueur au sol de celles qui en sont près.
static func _site(out: Dictionary, rng: RandomNumberGenerator, data: IslandData, fires: Dictionary, xf: Transform3D) -> void:
	var halos: Array = fires.get("halos", [])
	for h: Array in halos:
		var spot := Vector3(h[0], h[1], h[2])
		var crowd := -1 # lui-même
		for other: Array in halos:
			crowd += int(spot.distance_squared_to(Vector3(other[0], other[1], other[2])) < float(h[4]) * float(h[4]))
		out.halos.append({"kind": "site", "pos": xf * spot, "at": _nightfire(rng), "phase": rng.randf() * TAU,
				"radius": float(h[4]) * xf.basis.y.length(),
				"color": Color(Color(String(h[3])), Settings.HALOS.site.color.a / (1.0 + SiteSettings.HALO_CROWD * crowd))})
	for p: Array in fires.get("pools", []): # [x, y, z, couleur, rayon, force], puis le plancher : [hauteur, x0, x1, z0, z1]
		var at := xf * Vector3(p[0], p[1], p[2])
		var high := at.y
		var radius: float = p[4]
		var ground := data.surface_at(at.x, at.z)
		var up := _slope(data, at, radius * 0.5)
		if p.size() > 7:
			up = Vector3.UP
			radius = minf(radius, minf(p[8] - p[7], p[10] - p[9]) * 0.5 * float(SiteSettings.POOL.spill))
			ground = p[6] + xf.origin.y
			at = xf * Vector3(_inside(p[0], p[7], p[8], radius), 0, _inside(p[2], p[9], p[10], radius))
		if ground < 0.0 or high - ground > float(SiteSettings.POOL.high):
			continue
		at.y = ground + float(SiteSettings.POOL.lift)
		out.pools.append({"kind": "site", "pos": at, "at": _nightfire(rng), "phase": rng.randf() * TAU,
				"radius": radius, "color": Color(Color(String(p[3])), p[5]), "up": up})


## Vers où regarde le sol autour d'un point : une lueur s'y couche.
static func _slope(data: IslandData, at: Vector3, reach: float) -> Vector3:
	return Vector3(data.surface_at(at.x - reach, at.z) - data.surface_at(at.x + reach, at.z), reach * 2.0,
			data.surface_at(at.x, at.z - reach) - data.surface_at(at.x, at.z + reach)).normalized()


## x, assez loin des bords pour qu'un rond de ce rayon n'en déborde pas ; le milieu s'il est trop grand.
static func _inside(x: float, lo: float, hi: float, radius: float) -> float:
	return (lo + hi) * 0.5 if hi - lo < radius * 2.0 else clampf(x, lo + radius, hi - radius)


static func _home(out: Dictionary, rng: RandomNumberGenerator, data: IslandData, b: Dictionary,
		index: int, xf: Transform3D, style: int) -> void:
	var plan := BuildingPlan.make(b)
	for item: Dictionary in HomeFittings.items(plan):
		if PropLooks.holds(b, item.kind): # ses feux sont ceux du modèle entier, plus bas
			continue
		if item.kind == "campfire":
			var at: Vector3 = xf * (item.box as AABB).get_center()
			_hearth(out, rng, "camp", at + Vector3.UP * 0.3, b.pos.y, _nightfire(rng))
		elif HomeFittings.drawn(item.kind):
			for fitting: Array in HomeFittings.furniture(plan, item, style):
				_indoor(out, rng, fitting[0], xf * (fitting[1] as Transform3D), b.pos.y)
	for fitting: Array in HomeFittings.outside(b, plan, style):
		_lantern(out, rng, data, fitting[0], xf * (fitting[1] as Transform3D))
	if plan.get("open", false) and PropLooks.house(b) != "": # les lanternes et les torches d'un campement, d'une ruine
		_site(out, rng, data, PropModel.fires(PropLooks.house(b)), xf)
	if plan.get("open", false) or HomeCatalog.HOMES[b.kind].get("made", false) or not b.has("village"):
		return
	var set_up := Settings.WINDOWS
	var always: bool = b.kind in set_up.always
	var tier: int = data.villages[b.village].tier
	if not always and rng.randf() >= float(set_up.share[tier]):
		return
	var hours := Vector2(set_up.always_on, set_up.always_off)
	if not always:
		var off: Array = set_up.late_off if rng.randf() < float(set_up.late_share) else set_up.off
		hours = Vector2(rng.randf_range(set_up.on[0], set_up.on[1]), rng.randf_range(off[0], off[1]))
	var color: Color = set_up.colors[rng.randi_range(0, set_up.colors.size() - 1)]
	var lit := 0
	var count: int = plan.windows.size()
	for n in count:
		var w: Dictionary = plan.windows[n]
		# Une maison qui veille montre au moins une fenêtre.
		if not always and rng.randf() >= float(set_up.pane_share) and not (lit == 0 and n == count - 1):
			continue
		lit += 1
		var side: int = w.side
		var normal := Vector3(NORMALS[side].x, 0, NORMALS[side].y)
		var mid: float = (w.lo + w.hi) * 0.5
		var face := Vector3(w.at, mid, w.line) if side < 2 else Vector3(w.line, mid, w.at)
		var direction := xf.basis * normal
		# La vitre au creux du mur, le halo juste devant.
		out.panes.append({"pos": xf * (face - normal * float(plan.wall) * 0.5), "out": direction,
				"size": Vector2(w.w - 0.1, w.hi - w.lo), "at": hours, "color": color, "home": index})
		out.halos.append({"kind": "window", "pos": xf * (face + normal * 0.15), "at": hours, "phase": rng.randf() * TAU})


## Les feux d'un meuble : l'âtre brûle à toute heure et éclaire le plancher, les chandelles s'allument le soir.
static func _indoor(out: Dictionary, rng: RandomNumberGenerator, model: String, xf: Transform3D, ground: float) -> void:
	var fires := PropModel.fires(model)
	var halos: Array = fires.get("halos", [])
	if fires.has("flames"): # son premier halo est celui de sa flamme
		_hearth(out, rng, "hearth", xf * Vector3(halos[0][0], halos[0][1], halos[0][2]), ground, ALWAYS)
		halos = halos.slice(1)
	for h: Array in halos:
		out.halos.append({"kind": "site", "pos": xf * Vector3(h[0], h[1], h[2]), "at": _nightfire(rng), "phase": rng.randf() * TAU,
				"radius": float(h[4]), "color": Color(Color(String(h[3])), Settings.HALOS.site.color.a)})


## Un feu au milieu d'un plancher : son halo et sa lueur.
static func _hearth(out: Dictionary, rng: RandomNumberGenerator, kind: String, at: Vector3, ground: float, hours: Vector2) -> void:
	var phase := rng.randf() * TAU
	out.halos.append({"kind": kind, "pos": at, "at": hours, "phase": phase})
	out.pools.append({"kind": kind, "pos": Vector3(at.x, ground + BuildingPlan.FLOOR + 0.03, at.z), "at": hours, "phase": phase})


static func _town_wall(out: Dictionary, rng: RandomNumberGenerator, torch: String, b: Dictionary, xf: Transform3D,
		walls: Dictionary) -> void:
	var set_up := Settings.TOWN_WALL
	var sides: int = DeckPlan.WALL.sides
	var half: Vector3 = b.size * 0.5
	var gate := false
	# Le bout +x d'un pan regarde le côté précédent de l'enceinte, le bout -x le suivant.
	for end: int in [1, -1]:
		if not walls.has([b.ring, posmod(int(b.side) - end, sides)]):
			gate = true
			for face: int in [1, -1]:
				_torch(out, rng, torch, xf, Vector3(end * set_up.gate_x * half.x, set_up.height, face * half.z), face)
	if not gate and int(b.side) % int(set_up.every) == 0:
		_torch(out, rng, torch, xf, Vector3(0, set_up.height, half.z), 1)


## local : point sur la face d'un mur ; face : 1 vers +z, -1 vers -z.
static func _torch(out: Dictionary, rng: RandomNumberGenerator, model: String, xf: Transform3D, local: Vector3,
		face: int) -> void:
	var mount := xf * Transform3D(Basis(Vector3.UP, 0.0 if face > 0 else PI), local)
	var fire: Array = PropModel.fires(model).flames[0]
	var flame := mount * Vector3(fire[0], fire[1], fire[2])
	var hours := _nightfire(rng)
	var phase := rng.randf() * TAU
	out.torches.append({"model": model, "xf": mount, "pos": flame, "size": fire[3], "at": hours, "phase": phase})
	out.spots.append({"pos": flame + mount.basis.z * 0.3, "at": hours, "phase": phase, "color": Settings.OMNI.color})
	out.halos.append({"kind": "torch", "pos": flame + Vector3.UP * 0.15, "at": hours, "phase": phase})
	var foot := mount * Vector3(0, -local.y + 0.12, 1.1)
	out.pools.append({"kind": "torch", "pos": foot, "at": hours, "phase": phase})
