extends "res://src/net/match_server.gd"
## Une partie du serveur de recherche : les joueurs occupent des places tirées au sort, et
## tous les combattants ont un nom et une tenue fixés d'avance. Rien de ce qui est envoyé
## ne distingue les uns des autres.

var seats := {}        ## numéro de combattant -> true : un joueur
var wardrobe := {}     ## numéro -> tenue (Cosmetics.encode), pour tous


func _new_sim() -> MatchSim:
	var out := super._new_sim()
	out.seats = seats
	return out


func start(data: IslandData, match_seed: int, humans: int,
		mode := Rules.DEFAULT_MODE, crowned := "", public_seed := 0) -> void:
	super.start(data, match_seed, humans, mode, crowned, public_seed)
	for id: int in looks:
		looks[id] = wardrobe.get(id, looks[id])
		_chosen[id] = true # choisi dans la salle
	for id: int in _queues:
		for msg: Dictionary in _queues[id]:
			if msg.k == "looks":
				msg.all = looks.duplicate()
