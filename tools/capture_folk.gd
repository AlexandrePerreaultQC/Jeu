extends "res://tools/capture_breeds.gd"
## Images des gens (src/creatures/folk.gd), tels que le jeu les montre : de face, de dos, de près, en
## plein coup, à leur geste (bearing.gd), et dans le noir avec leurs lumières.
## xvfb-run -a -s "-screen 0 640x480x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --path . -s tools/capture_folk.gd -- --out=captures [--only=face,dos,pres,geste,coup,marche,course,nuit,assis] [--races=garde_braises]

const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const Bearing := preload("res://src/view/bearing.gd")
const IslandView := preload("res://src/world/island_view.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")

const WIDE := 6 ## vignettes par rangée
const ABOVE := 0.22 ## m laissés au-dessus d'une lance ou d'une coiffe : la caméra regarde un peu de haut
## Chaque planche : cap (degrés), hauteur visée et recul (m, pour une silhouette à l'échelle 1), allure
## (m/s), moment du coup photographié (s), part du geste déjà faite ; whole : recule pour qui dépasse du
## haut de l'image.
const SHEETS := {
	"face": {"turn": 205.0, "at": 1.02, "away": 3.7, "whole": true},
	"dos": {"turn": 35.0, "at": 1.02, "away": 3.7, "whole": true},
	"pres": {"turn": 200.0, "at": 1.56, "away": 1.25},
	"geste": {"turn": 205.0, "at": 1.15, "away": 3.2, "act": 0.6}, # seulement qui en a un
	"coup": {"turn": 215.0, "at": 1.02, "away": 4.1, "strike": 0.24},
	"marche": {"turn": 235.0, "at": 1.02, "away": 3.7, "speed": 3.0},
	"course": {"turn": 235.0, "at": 1.02, "away": 3.7, "speed": 5.6},
	"nuit": {"turn": 205.0, "at": 1.02, "away": 3.7, "whole": true},
	"assis": {"turn": 215.0, "at": 0.95, "away": 3.9, "wake": 0.0}, # seulement qui attend assis : le seigneur
}


func _initialize() -> void:
	_prefix = "gens"
	_size = Vector2i(400, 480) # des vignettes debout
	super()


func _sheets() -> void:
	for name: String in SHEETS:
		var all: Array[Dictionary] = []
		for kind: String in Folk.LOOKS:
			if SHEETS[name].has("wake") and Catalog.KINDS[kind].get("sleep", {}).get("how", "") != "seated":
				continue
			for breed in Folk.of(kind).size():
				if SHEETS[name].has("act") and not Bearing.BEARINGS.get(Folk.entry(kind, breed).model, {}).has("act"):
					continue
				if _races.is_empty() or Folk.entry(kind, breed).model in _races:
					all.append({"kind": kind, "breed": breed, "how": SHEETS[name]})
		await _sheet(name, all, WIDE)


func _tile(person: Dictionary, _far: bool) -> Image:
	var how: Dictionary = person.how
	var stats: Dictionary = Catalog.KINDS[person.kind]
	var weapon: String = FolkLooks.arms(person.kind, person.breed)[0]
	var view: Node3D = CreaturesView.make(person.kind)
	_port.add_child(view)
	view.setup({"id": 1, "kind": person.kind, "breed": person.breed, "pos": Vector3.ZERO, "heading": deg_to_rad(how.turn), "speed": 0.0,
			"weapon": weapon, "armor": stats.get("armor", 0), "shield": stats.get("shield", 0), "wake": how.get("wake", 1.0)})
	view.set_process(false)
	view._speed = how.get("speed", 0.0)
	view._way = Vector3.FORWARD.rotated(Vector3.UP, view.rotation.y) # il va où il regarde
	var act: Dictionary = Bearing.BEARINGS.get(Folk.entry(person.kind, person.breed).model, {}).get("act", {}) if how.has("act") else {}
	if act.has("every"):
		view._bearing._clock = float(act.every) * 10.0 + float(act.seconds) * float(how.act) - view._bearing._late - FRAMES / 60.0
	view.anim.playing = act.get("when", "") == "music"
	var strike := FRAMES - roundi(float(how.get("strike", 0.0)) * 60.0)
	for k in FRAMES:
		if how.has("strike"):
			if weapon == "bow":
				view.anim.draw = minf(k * 3.0 / FRAMES, 1.0)
			elif k == strike:
				view.play_attack(weapon)
		if act.has("when"):
			view.be_in(act.when)
		view._clock += 1.0 / 60.0
		view._animate(1.0 / 60.0)
	view._burn()
	if how.has("wake"):
		view._rig.position.z = view._throne.lag
		_seat(view)
	var frame := _frame(view, how)
	var image := await _shot(Vector3(0, frame.x, 0), frame.y)
	view.free()
	return image


## La hauteur visée et le recul (m). Avec « whole », le bas de l'image ne bouge pas et le haut monte
## jusqu'à ce que tout entre.
func _frame(view: Node3D, how: Dictionary) -> Vector2:
	var half := float(how.away) * view.scale.x * tan(deg_to_rad(FOV) / 2.0)
	var low := float(how.at) * view.scale.y - half
	if how.get("whole", false):
		for piece: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
			if piece.is_visible_in_tree() and piece.mesh != null:
				half = maxf(half, ((piece.global_transform * piece.get_aabb()).end.y + ABOVE - low) / 2.0)
	return Vector2(low + half, half / tan(deg_to_rad(FOV) / 2.0))


## Le trône (throne_hall.gd) sous une personne assise, à sa place dans la salle, tel que l'île le dessine.
func _seat(view: Node3D) -> void:
	var place: Vector2 = Catalog.KINDS[view._kind].sleep.seat
	var island := IslandView.new()
	var mb := MeshBuilder.new()
	island._throne(mb, Transform3D.IDENTITY, ThroneHall.walls().back(), {"dark": Color(0.30, 0.29, 0.33), "banner": Color(0.45, 0.08, 0.10)})
	island.free()
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	view.add_child(node)
	node.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(place.x, 0, place.y)).scaled(Vector3.ONE / view.scale)
