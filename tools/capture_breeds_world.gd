extends "res://tools/capture_beauty.gd"
## Les races de bêtes dans le vrai jeu : bandes tirées par le serveur, de jour et de nuit, montures
## et leurs cavaliers, convoi, grottes (mêmes options que capture_beauty.gd, images dans --out).

const Breeds := preload("res://src/creatures/breeds.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

## Bêtes sauvages : image -> [bête, rang de sa race, combien, heure, distance (m)].
const WILD := {
	"loups_gris": ["wolf", 0, 3, 16.5, 2.0], "loups_enchaines": ["wolf", 1, 3, 23.0, 2.0],
	"ours": ["bear", 0, 1, 10.0, 2.0], "ours_runes": ["bear", 1, 1, 21.5, 2.0],
	"cerfs": ["deer", 0, 2, 8.0, 2.4], "sangliers": ["boar", 0, 2, 12.0, 1.2],
	"renard": ["fox", 0, 1, 18.0, 0.2], "lapins": ["rabbit", 0, 3, 11.0, 0.8],
}
## Montures et leurs cavaliers : image (et la même de nuit, « …_nuit ») -> [bête, rang de sa race].
const MOUNTS := {
	"cavaliers": [["pony", 0], ["pony", 1], ["horse", 0], ["horse", 1]],
	"destriers": [["courser", 0], ["courser", 1], ["warhorse", 0], ["warhorse", 1]],
}
## Grottes : image -> [bête, rang, combien, distance (m)].
const CAVES := {
	"chauves_rousses": ["bat", 0, 3, 2.2], "chauves_vampires": ["bat", 1, 3, 2.2], "chauves_veilleuses": ["bat", 2, 3, 2.2],
	"araignees_roches": ["spider", 0, 3, 2.4], "araignees_verre": ["spider", 1, 3, 2.4],
	"mere_oeufs": ["brood_spider", 0, 1, 3.8], "mere_voilee": ["brood_spider", 1, 1, 3.8], "mere_champignons": ["brood_spider", 2, 1, 3.8],
}

const ASIDE := 1.7 ## « monture_nuit » et « convoi_nuit » : la caméra à droite du joueur (m) ; ailleurs, on ne le voit pas
const SHOWN := 1.05 ## les montures se montrent presque de côté : 0 de face, PI / 2 de profil (rad)
const CLEARING := 3.0 ## ni arbre ni buisson si près de la ligne de vue (m)
const TRIES := 900 ## places essayées autour de leur tanière

var _extra: Array[RefCounted] = []


func _initialize() -> void:
	RenderingServer.render_loop_enabled = false # seules les photos sont dessinées
	super()


func _tour() -> void:
	_main._hud.offset.x = 1e4 # l'affichage, hors de l'image
	for shot: String in WILD:
		if _wanted(shot):
			await _wild(shot, WILD[shot])
	for shot: String in MOUNTS:
		if _wanted(shot) or _wanted(shot + "_nuit"):
			await _riders(shot, MOUNTS[shot])
	await _own_mount()
	await _convoy()
	for shot: String in CAVES:
		if _wanted(shot):
			await _cave(shot, CAVES[shot])


## Une vraie bande de l'île, rassemblée près de chez elle, là où rien ne la cache.
func _wild(shot: String, line: Array) -> void:
	var pack: Array = _sim.population.list.filter(func(c: RefCounted) -> bool: return c.kind == line[0] and c.breed == line[1])
	if pack.is_empty():
		print("vue ", shot, " : aucune sur cette île")
		return
	pack.resize(mini(line[2], pack.size()))
	var den: Vector3 = pack[0].pos
	var from := den
	var ahead := Vector3.FORWARD
	for k in TRIES:
		ahead = Vector3.FORWARD.rotated(Vector3.UP, k * TAU / 7.0)
		from = _ground(den + Vector3.FORWARD.rotated(Vector3.UP, k * 2.4) * 1.5 * sqrt(k)) # de plus en plus loin
		var apart := 0.35 * (float(line[4]) + 2.6)
		for c in pack.size():
			_stand(pack[c], from + ahead * (float(line[4]) + (c % 2) * apart * 0.6) + ahead.cross(Vector3.UP) * (c - (pack.size() - 1) * 0.5) * apart,
					atan2(ahead.x, ahead.z) + 0.7 - 0.5 * c, 1.4)
		if _open(from - ahead * 2.6, pack):
			break
	await _view(shot, from, ahead, -0.2, {"hour": line[3]}, true)
	for c: RefCounted in pack:
		_stand(c, Vector3(900.0, 0.0, 900.0), 0.0, 0.0)


## Voit-on ces bêtes d'ici : au sec, sur un sol égal, sans arbre ni mur devant ?
func _open(from: Vector3, pack: Array) -> bool:
	var eye := _ground(from) + Vector3.UP * 2.2
	for c: RefCounted in pack:
		var a := Vector2(eye.x, eye.z)
		var b := Vector2(c.pos.x, c.pos.z)
		if _data.blocked[_data.index_at(b.x, b.y)] != 0 or _data.river_dist[_data.index_at(b.x, b.y)] < 12.0 \
				or c.pos.y < 2.0 or absf(c.pos.y - eye.y + 2.2) > 1.0 or not _sim.ground.line_clear(eye, c.pos + Vector3.UP * 0.7):
			return false
		for t: Dictionary in _data.trees + _data.bushes:
			var p := Vector2(t.pos.x, t.pos.z)
			if p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)) < CLEARING:
				return false
	return true


func _view(shot: String, spot: Vector3, ahead: Vector3, pitch := -0.14, sky := {}, indoors := false, move := true) -> void:
	_main.player.visible = not indoors
	_main.player._pitch.position.x = ASIDE if move and not indoors else 0.0
	await super(shot, spot, ahead, pitch, sky, indoors, move)
	RenderingServer.render_loop_enabled = false


func _stand(c: RefCounted, at: Vector3, heading: float, speed: float) -> void:
	c.pos = _ground(at)
	c.heading = heading
	c.speed = speed
	c.rest_until = 1e9
	_sim.population.moved(c)


func _riders(shot: String, mounts: Array) -> void:
	var spot := _flat(0.5)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	var side := ahead.cross(Vector3.UP)
	_put(spot, ahead)
	for k in mounts.size():
		var seen := ahead * (6.2 + 0.8 * (k % 2)) + side * (k - (mounts.size() - 1) * 0.5) * 2.4
		var at := spot - ahead * 2.6 + seen # la caméra est à 2,6 m derrière le joueur
		var horse := _new(mounts[k][0], mounts[k][1], at)
		horse.heading = atan2(seen.x, seen.z) + SHOWN
		var rider: RefCounted = _sim.fighters[k + 1]
		rider.human = true
		rider.armor = k
		rider.weapons[0] = ["sword", "axe", "spear", "mace"][k]
		rider.pos = _ground(at)
		rider.heading = horse.heading
		await _frames(3)
		rider.intent.mount = true
		await _frames(6)
		rider.intent.mount = false
		_plain(rider)
		print("cavalier ", k, " : ", "monté sur %s %d" % [rider.mount.kind, rider.mount.breed] if rider.mount != null else "à pied")
	await _view(shot, spot, ahead, -0.10, {"hour": 9.5}, true)
	await _view(shot + "_nuit", spot, ahead, -0.10, {"hour": 22.5}, true)
	for k in mounts.size():
		_sim.fighters[k + 1].pos = Vector3(900.0, 0.0, 900.0)
	_clear()


## Sa monture garde la robe peinte de sa race, pas celle que ce cavalier préfère.
func _plain(rider: RefCounted) -> void:
	var look: Dictionary = Cosmetics.decode(_main.client.looks.get(rider.id, ""))
	look.horse = "naturelle"
	_main.client.looks[rider.id] = Cosmetics.encode(look)


## La monture du joueur, vue comme il la voit.
func _own_mount() -> void:
	if not _wanted("monture_nuit"):
		return
	var spot := _flat(0.5)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	_put(spot, ahead)
	_new("horse", 0, spot + ahead.cross(Vector3.UP) * 1.4)
	await _frames(10)
	_main.client.send_action("mount", 0)
	await _frames(30)
	await _view("monture_nuit", _me.pos, ahead, -0.16, {"hour": 22.5}, false, false)
	_main.client.send_action("mount", 0)
	await _frames(20)
	_clear()


func _convoy() -> void:
	if not _wanted("convoi_nuit"):
		return
	var convoy: RefCounted = _sim.population.convoy
	convoy.start_at = 0.0
	await _frames(5)
	convoy.travelled = 40.0
	await _frames(5)
	var at: Vector3 = convoy.cart.pos
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, convoy.cart.heading)
	var spot := _ground(at + ahead * 6.0 + ahead.cross(Vector3.UP) * 3.5)
	await _view("convoi_nuit", spot, at - spot, -0.2, {"hour": 22.5})


func _cave(shot: String, line: Array) -> void:
	var caves: Array = _data.caves.filter(func(c: Dictionary) -> bool:
		return c.spec.crew[c.tier].any(func(l: Array) -> bool: return l[0] == line[0]))
	var cave: Dictionary = caves[0] if not caves.is_empty() else _data.caves[0]
	for c: RefCounted in _sim.population.list: # les siennes laissent la place
		if c.group >= _sim.population.CAVE_GROUP:
			_stand(c, Vector3(900.0, 0.0, 900.0), 0.0, 0.0)
	var room: Dictionary = CaveNet.rooms(cave, "hall")[0]
	var a := CaveNet.spot(cave, Vector2(room.at) + Vector2(room.half) * Vector2(-0.35, -0.2))
	var b := CaveNet.spot(cave, Vector2(room.at) + Vector2(room.half) * Vector2(0.4, 0.25))
	var from := _ground(Vector3(a.x, 0, a.y))
	var ahead := Vector3(b.x - a.x, 0, b.y - a.y).normalized()
	for k in line[2]:
		var c := _new(line[0], line[1], from + ahead * (float(line[3]) + 1.0 * (k % 2)) + ahead.cross(Vector3.UP) * (k - (line[2] - 1) * 0.5) * 1.7)
		c.heading = atan2(ahead.x, ahead.z) + 0.6 - 0.4 * k
		c.speed = 1.0
	await _view(shot, from, ahead, -0.12, {}, true)
	_clear()


func _new(kind: String, breed: int, at: Vector3) -> RefCounted:
	var c: RefCounted = _sim.population.add(_sim, kind, Vector2(at.x, at.z), 950 + _extra.size(), -1, Catalog.KINDS[kind].get("archer", ""))
	c.breed = breed
	c.pos = _ground(at)
	c.rest_until = 1e9
	_sim.population.moved(c)
	_extra.append(c)
	return c


func _clear() -> void:
	for c in _extra:
		c.alive = false
		_sim.population._cells[c.cell].erase(c)
	_extra.clear()
