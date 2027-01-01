extends Node3D
## Derrière l'écran de chargement, montre une fois chaque silhouette du jeu et chaque effet des
## pouvoirs : ses modèles se lisent sur le disque et la carte graphique prépare ses couleurs
## maintenant, plutôt qu'au milieu d'un combat (la première coûtait jusqu'à cinq images).
## Tout sort des catalogues : une arme ou une bête ajoutée y passe sans rien changer ici.

const IslandData := preload("res://src/world/island_data.gd")
const Massif := preload("res://src/world/massif.gd")
const BossVersions := preload("res://src/world/boss_versions.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Collapse := preload("res://src/view/collapse.gd")
const LootView := preload("res://src/view/loot_view.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const CartView := preload("res://src/view/cart_view.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const PowerSamples := preload("res://src/view/powers/power_samples.gd")
const Dust := preload("res://src/view/dust.gd")
const SiteView := preload("res://src/view/site_view.gd")
const NatureView := preload("res://src/view/nature_view.gd")
const SmallBeasts := preload("res://src/view/small_beasts.gd")
const Tether := preload("res://src/view/tether.gd")
const WindView := preload("res://src/view/wind_view.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")

signal finished
signal moved ## la caméra a sauté ailleurs : l'ambiance doit suivre sans fondu

const FRAMES := 3      ## images dessinées avant de tout retirer
const AWAY := 9.0      ## de la caméra au devant de chacun (m)
const PER_ROW := 12
## Puis chaque repaire de boss, vu du chemin qui y mène, de dehors jusqu'au fond (part du trajet entre son
## milieu et son entrée), avec ses lumières et son obscurité : le découvrir figeait l'image plus d'une seconde.
const STOPS := [1.15, 0.8, 0.5, 0.2]
const EYE := 3.5 ## m au-dessus du sol du repaire
## Ce que l'image montre à cette distance, même sur un écran presque carré (m).
const VIEW := Vector2(15.5, 12.0)
const LEVELS := 4      ## niveaux d'armure et de bottes, de 0 à 3
## La zone où passe chaque chose que lancent les boss, quelle que soit sa forme.
const ZONE := {"shape": "circle", "pos": Vector3.ZERO, "dir": Vector2(0, -1), "radius": 1.0, "inner": 0.0,
		"angle": 60.0, "length": 4.0, "width": 1.0}
const HOLE := 0.4      ## … et l'abri qu'y laisse une marée

## Gardés pour toute la séance : une silhouette partie, ses modèles ne sont pas relus.
static var _kept: Array[Resource] = []

var _left := FRAMES
var _stops: Array[Transform3D] = [] ## points de vue restant à montrer
var _home: Camera3D ## à qui rendre la vue ; peut disparaître en route
var _visitor: Camera3D
var _line: Array[Node3D] = [] ## où se tient chacun


## camera : celle qui dessine pendant le chargement ; data : l'île, dont les boss absents sont passés.
func setup(camera: Camera3D, data: IslandData = null) -> void:
	name = "Prechauffage"
	if camera != null:
		global_transform = camera.global_transform
	Body.prepare()
	var count := 0
	for weapon: String in Rules.WEAPONS:
		if weapon != "fists" and LootView.weapon_mesh(weapon) == null:
			continue # griffes et crocs : aucun combattant ne les porte
		var view := FighterView.new()
		_put(view)
		var level := count % LEVELS
		view.setup({"id": count + 1, "weapon": weapon, "armor": level, "boots": level,
				"shield": count % (LootView.SHIELDS.size() + 1),
				"look": Cosmetics.encode(Cosmetics.random_look(1, count))})
		view.play_attack(weapon) # la traînée du coup
		Collapse.thickness(view.rig(), "back") # ce qu'il a au dos, pour le jour où il tombe
		count += 1
	var absent: Array[String] = []
	if data != null:
		absent = BossVersions.absent(data)
	var things := {} # ce que lancent les boss présents : chose -> une attaque
	var shapes := {} # la forme de leurs zones -> une attaque
	for kind: String in Catalog.KINDS:
		if kind in absent:
			continue
		for name: String in Catalog.moves_of(Catalog.KINDS[kind]):
			shapes[Moves.MOVES[name].shape] = name
			var way := ZoneThings.way_of(Moves.MOVES[name])
			if way != "":
				things[Moves.MOVES[name][way]] = Moves.MOVES[name]
		for breed in maxi(Breeds.of(kind).size() + Folk.of(kind).size(), 1): # une bête ou une personne : jamais les deux
			for weapon in FolkLooks.arms(kind, breed):
				var view := CreaturesView.make(kind)
				_put(view)
				view.setup({"id": count + 1, "kind": kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0,
						"weapon": weapon, "armor": 0})
				if view is FighterView:
					Collapse.thickness(view.rig(), "back")
				count += 1
	for move: Dictionary in things.values():
		var thing := ZoneThings.new()
		_put(thing)
		thing.setup(move, ZONE, func(_x: float, _z: float) -> float: return 0.0)
		thing.run(0.0, 0.0)
		count += 1
	_line_up()
	_home = camera
	if data != null and camera != null:
		_plan_visits(data)
	var marks := ZoneMarks.new() # ces zones elles-mêmes, au sol, et la lumière des abris
	add_child(marks)
	var spot := global_transform * Vector3(0, 0, -AWAY)
	for shape: String in shapes:
		marks.show_zones(shapes[shape], [ZONE.merged({"shape": shape, "pos": spot, "holes": [spot], "hole": HOLE}, true)], 1.0)
	Dust.sample(self, spot)
	CartView.prepare() # avant SiteView.sample, qui montre leurs matières
	MeteorView.prepare()
	MeteorView.sample(self, spot)
	SiteView.sample(self, spot)
	NatureView.sample(self, spot)
	SmallBeasts.sample(self, spot)
	Tether.sample(self, spot)
	WindView.sample(self, spot)
	var powers := PowerSamples.new()
	add_child(powers)
	powers.setup(spot)
	_kept.clear()
	for node: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if node.mesh != null and not node.mesh in _kept:
			_kept.append(node.mesh)


func _put(view: Node3D) -> void:
	var holder := Node3D.new()
	add_child(holder)
	holder.add_child(view)
	view.set_physics_process(false)
	_line.append(holder)


## Range tout le monde dans l'image, plus ou moins serré selon leur nombre : ce qui en sort n'est pas dessiné,
## donc pas préparé. Plus une silhouette est grande, plus elle se tient près du milieu.
func _line_up() -> void:
	var rows := ceili(float(_line.size()) / PER_ROW)
	for slot in _line.size():
		_line[slot].get_child(0).position = Vector3.ZERO # setup() l'a posée ailleurs
		var box := AABB()
		for node: MeshInstance3D in _line[slot].find_children("*", "MeshInstance3D", true, false):
			if node.mesh != null and node.is_visible_in_tree():
				var part := _line[slot].global_transform.affine_inverse() * node.global_transform * node.get_aabb()
				box = part if box.size == Vector3.ZERO else box.merge(part)
		@warning_ignore("integer_division")
		var cell := Vector2((slot % PER_ROW + 0.5) / PER_ROW - 0.5, 0.5 - (slot / PER_ROW + 0.5) / rows)
		var at := cell * (VIEW - Vector2(box.size.x, box.size.y)).max(Vector2.ZERO)
		_line[slot].position = Vector3(at.x, at.y, -AWAY - box.size.z * 0.5) - box.get_center()


func _process(_delta: float) -> void:
	_left -= 1
	if _left >= 0:
		return
	if not _stops.is_empty():
		if _has_view():
			_visit(_stops.pop_back())
			return
		_stops.clear() # la barque a pris la vue (landing_view.gd) : on la lui laisse
	# Un autre a pu prendre la vue entre-temps : on ne la lui reprend pas.
	if _visitor != null and _visitor.current and is_instance_valid(_home):
		_home.make_current()
		moved.emit()
	finished.emit()
	queue_free()


## La vue est-elle encore à nous, ou à celui qui nous l'a prêtée ?
func _has_view() -> bool:
	var mine: Camera3D = _visitor if _visitor != null else _home
	return is_instance_valid(mine) and mine.current


func _plan_visits(data: IslandData) -> void:
	for lair: Dictionary in data.mountains:
		var ways := Massif.mouths(lair)
		if ways.is_empty():
			continue
		var height := float(lair.y) + EYE
		var middle := Vector3(lair.pos.x, float(lair.y) + 1.5, lair.pos.y)
		for part: float in STOPS:
			var at: Vector2 = lair.pos.lerp(ways[0], part)
			_stops.append(Transform3D(Basis(), Vector3(at.x, height, at.y)).looking_at(middle))


func _visit(from: Transform3D) -> void:
	if _visitor == null:
		_visitor = Camera3D.new()
		if is_instance_valid(_home):
			_visitor.fov = _home.fov
			_visitor.far = _home.far
		add_child(_visitor)
	_visitor.global_transform = from
	_visitor.make_current()
	moved.emit()
	_left = FRAMES
