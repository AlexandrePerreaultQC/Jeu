extends Node3D
## Un corps peint monté sur ses os : bras, jambes et genoux pivotent, chaque pièce se change
## selon l'armure. Le même pour le joueur (player.gd) et tous les autres (fighter_view.gd).
## build(), puis dress() pour les couleurs et wear() pour l'équipement ; animé par l'appelant.

const Body := preload("res://src/view/body_parts.gd")

## Ce qu'on porte sous l'armure, une entrée par sorte de personne ; « _armored » : ce qui en
## reste quand une armure ou un casque prend la place ; hat : coiffure sans casque ; extras :
## pièces de métier par-dessus le buste.
const TRAVELLER := {"torso": "torse_equipe", "torso_armored": "torse_sac",
		"head": "tete_chaperon", "head_armored": "tete", "hat": "", "extras": []}

var arms: Array[Node3D] = []     ## gauche, puis droite
var legs: Array[Node3D] = []
var knees: Array[Node3D] = []
var hand: Node3D                 ## porte l'arme et le poing droit
var torso: MeshInstance3D
var head: MeshInstance3D
var fist: MeshInstance3D
var gear := {}                   ## pièce d'armure (Body.ARMOR) et « boot » -> nœuds
var extras: Array[MeshInstance3D] = [] ## pièces de métier, toujours portées
var meshes: Array[MeshInstance3D] = []

var _kit := TRAVELLER
var _skin: Array[MeshInstance3D] = [] ## le corps ; le reste de « gear » est l'équipement
var _reach := 0.0


## reach : distance où l'on cesse de dessiner les pièces (0 : jamais).
func build(kit := TRAVELLER, reach := 0.0) -> void:
	_kit = kit
	_reach = reach
	torso = _part(self, _skin)
	head = _part(self, _skin)
	gear = {"torso": [_part(torso)], "head": [_part(head)], "arm": [], "shin": [], "boot": []}
	for name: String in kit.extras:
		var extra := _part(torso)
		extra.mesh = Body.piece(name)
		extras.append(extra)
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var letter := "g" if i == 0 else "d"
		var leg := _bone(self, Body.HIP * Vector3(side, 1, 1))
		_part(leg, _skin).mesh = Body.piece("cuisse_" + letter)
		var knee := _bone(leg, Body.KNEE)
		_part(knee, _skin).mesh = Body.piece("tibia_" + letter)
		gear.shin.append(_part(knee))
		gear.boot.append(_part(knee))
		legs.append(leg)
		knees.append(knee)
		var arm := _bone(self, Body.SHOULDER * Vector3(side, 1, 1))
		_part(arm, _skin).mesh = Body.piece("bras_" + letter)
		gear.arm.append(_part(arm))
		arms.append(arm)
	hand = _bone(arms[1], Body.HAND)
	fist = _part(hand, _skin)
	fist.mesh = Body.piece("poing")
	wear(0, 0)


func _bone(parent: Node3D, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.position = at
	parent.add_child(node)
	return node


func _part(parent: Node3D, list: Array[MeshInstance3D] = []) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.visibility_range_end = _reach
	parent.add_child(node)
	list.append(node)
	meshes.append(node)
	return node


## colors et pattern : voir Body.paint.
func dress(colors: Dictionary, pattern := "uni") -> void:
	for node in _skin:
		node.material_override = Body.paint(colors, pattern)
	for part: String in gear:
		for node: MeshInstance3D in gear[part]:
			node.material_override = Body.paint(colors, "uni", true)
	for node in extras:
		node.material_override = Body.paint(colors, "uni", true)


func wear(armor: int, boots: int) -> void:
	torso.mesh = Body.piece(_kit.torso_armored if armor > 0 else _kit.torso)
	var helmet := Body.armor("head", armor)
	if _kit.hat != "": # une coiffure de métier ne se retire pas
		helmet = Body.piece(_kit.hat)
	head.mesh = Body.piece(_kit.head_armored if helmet != null and _kit.hat == "" else _kit.head)
	gear.head[0].mesh = helmet
	for part: String in ["torso", "arm", "shin"]:
		for node: MeshInstance3D in gear[part]:
			node.mesh = Body.armor(part, armor)
	for node: MeshInstance3D in gear.boot:
		node.mesh = Body.boot(boots)
