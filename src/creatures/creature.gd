extends "res://src/game/fighter.gd"
## Un animal ou un habitant : un combattant qui ne compte pas dans la partie. Il se bat
## donc avec les mêmes règles que les joueurs.

const Catalog := preload("res://src/creatures/creature_catalog.gd")

const SETTLE_SECONDS := 20.0       ## avant de reprendre ses promenades

var stats: Dictionary              ## sa ligne du catalogue
var home := Vector2.ZERO
var group := 0                     ## bande d'animaux, ou village
var village := -1
var foe := 0                       ## numéro de l'adversaire, 0 sinon
var deals: Array[Dictionary] = []  ## échanges proposés par un marchand (trading.gd)
var held_at := 0.0                 ## salle du trône : dernier moment où quelqu'un y était entré
var mended_at := 0.0
var span_ticks := 0                ## 0 : trop loin de tous, il ne bouge pas
var cell := Vector2i.ZERO          ## case de recherche où il est rangé
# Mémoire du cerveau (creature_brain.gd).
var fear := Vector2.INF            ## ce qu'il fuit
var fear_until := 0.0
var rest_until := 0.0
var in_reach_since := -1.0
var block_until := 0.0
var given_up := {}                 ## numéro -> instant jusqu'où il l'ignore
var path := PackedVector2Array()
var path_at := 0
var climb_goal := Vector3.INF      ## but en cours par les escaliers, INF sinon
var hurry := false
var post_heading := 0.0            ## « post » : vers où il regarde à sa place
var perch := 0.0                   ## « post » : hauteur de l'estrade sous sa place
var refuges := PackedVector2Array() ## « post » : coins de la salle où se protéger
var quiet_until := 0.0             ## effrayé : pas de musique avant cet instant
var boss := {}                     ## mémoire d'un boss (boss_brain.gd, boss_moves.gd)
var fought_at := -1000.0           ## « reset » : dernier instant avec un adversaire


func setup(number: int, name_key: String, at: Vector3) -> void:
	id = number
	kind = name_key
	stats = Catalog.KINDS[kind]
	climbs = stats.get("climbs", false)
	pos = at
	home = Vector2(at.x, at.z)
	hp = stats.hp
	pace = stats.pace
	strength = stats.get("strength", 1.0)
	girth = stats.get("girth", 0.0)
	tall = stats.get("tall", tall)
	upright = not stats.has("tall")
	weapons[0] = stats.get("weapon", "")
	tempo = stats.get("swing", {})
	armor = stats.get("armor", 0)
	shield = stats.get("shield", 0)


## Reste désormais ici : une monture que son cavalier vient de laisser.
func settle(now: float) -> void:
	home = Vector2(pos.x, pos.z)
	path = PackedVector2Array()
	fear_until = 0.0
	rest_until = now + SETTLE_SECONDS


func is_resident() -> bool:
	return stats.get("resident", false)
