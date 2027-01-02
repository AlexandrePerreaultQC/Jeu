extends "res://src/net/match_client.gd"
## La partie vue par un joueur automatique : les mêmes messages, sans garder ce qui ne sert
## qu'à l'écran. Un processus en porte des dizaines.


## Les traces au sol : jusqu'à 1500 par joueur, reparcourues à chaque instantané. Personne ne
## les regarde ici.
func _read_tracks(_msg: Dictionary) -> void:
	pass
