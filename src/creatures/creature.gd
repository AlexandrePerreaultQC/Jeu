extends "res://src/game/fighter.gd"
## Un animal ou un habitant : un combattant qui ne compte pas dans la partie. Il se bat
## donc avec les mêmes règles que les joueurs.

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const BossStrength := preload("res://src/creatures/boss_strength.gd")

const Routine := preload("res://src/creatures/routine_catalog.gd")

const SETTLE_SECONDS := 20.0       ## avant de reprendre ses promenades

var stats: Dictionary              ## sa ligne du catalogue
var locked := false                  ## monture qu'on ne peut pas encore prendre (convoi gardé)
var breed := 0                     ## rang de sa race, son apparence seulement (breeds.gd)
var home := Vector2.ZERO
var group := 0                     ## bande d'animaux, ou village
var ward := Vector2.INF            ## « laisse » (leash.gd) : milieu du village gardé, INF sinon
var ward_reach := 0.0              ## distance de ce milieu où il abandonne
var returning := false             ## attaché : il regagne son poste après un adversaire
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
var anchor := Vector2.ZERO         ## dernier endroit d'où il avançait encore
var anchor_at := 0.0
var climb_goal := Vector3.INF      ## but en cours par les escaliers, INF sinon
var hurry := false
var round := {}                    ## patrouille, commune à la bande : {stops, at, until} (creature_brain.gd)
var post_heading := 0.0            ## « post » : vers où il regarde à sa place
var perch := 0.0                   ## « post » : hauteur de l'estrade sous sa place
var refuges := PackedVector2Array() ## « post » : coins de la salle où se protéger
var quiet_until := 0.0             ## effrayé : pas de musique avant cet instant
var aim_error := Vector2.ZERO      ## écart du prochain tir (archery.gd)
var boss := {}                     ## mémoire d'un boss (boss_brain.gd, boss_moves.gd)
var unseen := false                ## absent jusqu'à son réveil (boss_wake.gd) : dans aucune case
var fought_at := -1000.0           ## « reset » : dernier instant avec un adversaire
# Journée et alertes (routine.gd, alarm.gd).
var day := {}                      ## moment -> {at, roam, place} ; vide : pas de journée
var shift := 0.0                   ## heures d'avance (ou de retard) sur les autres
var place := ""                    ## moment de la journée en cours (clé de « day »)
var roam_now := -1.0               ## promenade autour de « home », -1 : celle du catalogue
var asleep := false                ## couché : il ne voit rien
var duty := ""                     ## alerte : « hide », « ring » ou « look », "" sinon
var duty_at := Vector2.ZERO        ## où la consigne l'envoie
var cowering := false              ## accroupi à l'abri
var standing := 1.8                ## hauteur debout, sans « tall » au catalogue


func setup(number: int, name_key: String, at: Vector3) -> void:
	id = number
	kind = name_key
	stats = Catalog.KINDS[kind]
	if stats.get("boss", false):
		stats = BossStrength.stats(stats)
	climbs = stats.get("climbs", false)
	pos = at
	home = Vector2(at.x, at.z)
	hp = stats.hp
	pace = stats.pace
	strength = stats.get("strength", 1.0)
	girth = stats.get("girth", 0.0)
	standing = tall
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


## Se couche ou se relève. Couché, le corps est bas : flèches et coups en tiennent compte.
func lie(down: bool) -> void:
	if down == asleep:
		return
	asleep = down
	tall = Routine.ASLEEP_TALL if down else float(stats.get("tall", standing))
	upright = not down and not stats.has("tall")


func is_resident() -> bool:
	return stats.get("resident", false)
