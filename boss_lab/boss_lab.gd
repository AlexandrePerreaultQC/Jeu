extends Node
## Point d'entrée de BossTest.exe (docs/essai-boss.md).

const LabGame := preload("res://boss_lab/boss_lab_game.gd")

var game: LabGame


func _ready() -> void:
	game = LabGame.new()
	add_child(game)
