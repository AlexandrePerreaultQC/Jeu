extends Node3D
## Derrière l'écran de chargement, montre une fois chaque silhouette du jeu et chaque effet des
## pouvoirs : ses modèles se lisent sur le disque et la carte graphique prépare ses couleurs
## maintenant, plutôt qu'au milieu d'un combat (la première coûtait jusqu'à cinq images).
## Tout sort des catalogues : une arme ou une bête ajoutée y passe sans rien changer ici.

const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Breeds := preload("res://src/creatures/breeds.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const PowerSamples := preload("res://src/view/powers/power_samples.gd")

signal finished

const FRAMES := 3      ## images dessinées avant de tout retirer
const AWAY := 9.0      ## devant la caméra (m)
const PER_ROW := 12
const GAP := Vector2(1.6, 1.4)
const LEVELS := 4      ## niveaux d'armure, de bottes et de bouclier, de 0 à 3

## Gardés pour toute la séance : une silhouette partie, ses modèles ne sont pas relus.
static var _kept: Array[Resource] = []

var _left := FRAMES


## camera : celle qui dessine pendant le chargement.
func setup(camera: Camera3D) -> void:
	name = "Prechauffage"
	if camera != null:
		global_transform = camera.global_transform
	Body.prepare()
	var count := 0
	for weapon: String in Rules.WEAPONS:
		if weapon != "fists" and LootView.weapon_mesh(weapon) == null:
			continue # griffes et crocs : aucun combattant ne les porte
		var view := FighterView.new()
		_put(view, count)
		var level := count % LEVELS
		view.setup({"id": count + 1, "weapon": weapon, "armor": level, "boots": level, "shield": level,
				"look": Cosmetics.encode(Cosmetics.random_look(1, count))})
		view.play_attack(weapon) # la traînée du coup
		count += 1
	for kind: String in Catalog.KINDS:
		for breed in maxi(Breeds.of(kind).size(), 1):
			var view := CreaturesView.make(kind)
			_put(view, count)
			view.setup({"id": count + 1, "kind": kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0,
					"weapon": Catalog.KINDS[kind].get("weapon", "fists"), "armor": 0})
			count += 1
	for holder: Node3D in get_children():
		holder.get_child(0).position = Vector3.ZERO # setup() l'a posée ailleurs
	var powers := PowerSamples.new()
	add_child(powers)
	powers.setup(global_transform * Vector3(0, 0, -AWAY))
	_kept.clear()
	for node: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if node.mesh != null and not node.mesh in _kept:
			_kept.append(node.mesh)


func _put(view: Node3D, slot: int) -> void:
	var holder := Node3D.new()
	@warning_ignore("integer_division")
	var row := slot / PER_ROW
	holder.position = Vector3((slot % PER_ROW - PER_ROW * 0.5) * GAP.x, (1.5 - row) * GAP.y, -AWAY)
	add_child(holder)
	holder.add_child(view)
	view.set_physics_process(false)


func _process(_delta: float) -> void:
	_left -= 1
	if _left < 0:
		finished.emit()
		queue_free()
