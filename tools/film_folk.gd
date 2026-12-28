extends "res://tools/film_breeds.gd"
## Film muet des gens (src/creatures/folk.gd) dans une vraie partie : ils marchent et frappent avec les
## gestes du jeu, de jour, le soir, la nuit et au fond d'un terrier. Mêmes options que film_breeds.gd :
## xvfb-run -a -s "-screen 0 960x540x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 960x540 --fixed-fps 24 --path . -s tools/film_folk.gd -- --out=film [--only=chateau] [--pas=8]

## Les plans, comme SHOTS de film_breeds.gd.
const FOLK_SHOTS := {
	"chateau": {"place": 0.6, "hour": 10.0, "seconds": 3.4,
			"cast": [["lord", 0, 0.0, 0.0, 1.5], ["castle_guard", 0, 1.5, 0.5, 1.5], ["convoy_guard", 0, -1.5, 0.6, 1.5]],
			"blows": [[1.7, 1, "sword"], [2.1, 0, "lordblade"], [2.5, 2, "spear"]],
			"eye": [Vector3(2.6, 1.5, 4.9), Vector3(-1.3, 1.6, 4.6)], "aim": [Vector3(0.0, 1.1, 0.2), Vector3(0.0, 1.1, 0.3)]},
	"bandits": {"place": 0.45, "hour": 19.0, "seconds": 3.4,
			"cast": [["bandit_chief", 0, 0.7, 0.6, 1.6], ["bandit_chief", 1, -0.8, 0.4, 1.6], ["bandit", 0, 2.1, -0.4, 1.6], ["bandit", 1, -2.2, -0.5, 1.6]],
			"blows": [[1.6, 0, "sword"], [1.9, 3, "axe"], [2.3, 1, "sword"], [2.5, 2, "axe"]],
			"eye": [Vector3(-2.8, 1.4, 5.4), Vector3(1.4, 1.6, 5.2)], "aim": [Vector3(0.0, 1.1, 0.2), Vector3(0.0, 1.1, 0.3)]},
	"naufrageurs": {"place": 0.3, "hour": 22.4, "seconds": 3.4,
			"cast": [["wreck_master", 0, 0.8, 0.8, 1.6], ["wreck_master", 1, -0.8, 0.6, 1.6], ["wrecker", 0, 2.2, 0.0, 1.6], ["wrecker", 1, -2.3, 0.0, 1.6],
					["wrecker", 2, 0.0, -1.0, 1.6]],
			"blows": [[1.6, 2, "dagger"], [1.9, 0, "cutlass"], [2.2, 3, "dagger"], [2.5, 1, "cutlass"]],
			"eye": [Vector3(2.7, 1.5, 5.4), Vector3(-1.4, 1.6, 5.3)], "aim": [Vector3(0.0, 1.1, 0.2), Vector3(0.0, 1.1, 0.3)]},
	"casserole": {"cave": "goblin", "seconds": 3.4,
			"cast": [["goblin_chief", 0, 0.0, 0.3, 1.2], ["goblin", 0, 1.2, 0.5, 1.2], ["goblin", 1, -1.2, 0.5, 1.2], ["goblin_archer", 0, 2.4, 0.1, 1.2]],
			"blows": [[1.5, 3, "bow"], [1.7, 1, "dagger"], [2.0, 0, "mace"], [2.4, 2, "dagger"]],
			"eye": [Vector3(2.6, 1.3, 4.1), Vector3(-0.4, 1.3, 4.0)], "aim": [Vector3(0.7, 0.9, 0.2), Vector3(0.5, 0.9, 0.2)]},
	"amanite": {"cave": "goblin", "seconds": 3.4,
			"cast": [["goblin_chief", 1, 0.0, 0.3, 1.2], ["goblin", 2, 1.2, 0.4, 1.2], ["goblin", 2, -1.2, 0.2, 1.2]],
			"blows": [[1.7, 1, "dagger"], [2.1, 0, "mace"], [2.5, 2, "dagger"]],
			"eye": [Vector3(-1.9, 1.3, 3.7), Vector3(1.0, 1.3, 3.6)], "aim": [Vector3(0.0, 0.9, 0.2), Vector3(0.0, 0.9, 0.2)]},
}


func _tour() -> void:
	_main._match_view._creatures.child_entered_tree.connect(_untag, CONNECT_DEFERRED)
	await _shoot(FOLK_SHOTS)


## Sans le nom ni la vie au-dessus d'un chef.
func _untag(view: Node) -> void:
	for tag: Label3D in view.find_children("*", "Label3D", true, false):
		tag.modulate.a = 0.0
		tag.outline_modulate.a = 0.0
