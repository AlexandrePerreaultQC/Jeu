extends RefCounted
## Ce que fait la touche « Ramasser, ouvrir » quand elle sert aussi à monter à cheval.
## Priorité : en selle, descendre ; sinon ce qu'il y a à ouvrir ou à prendre ; sinon monter.
## Choix fait chez le joueur : les commandes envoyées au serveur ne changent pas.

const Rules := preload("res://src/game/rules.gd")

## Après avoir eu quelque chose à prendre, on ne monte pas pendant ce temps : un second
## appui trop rapide ne met pas en selle par accident (secondes).
const MOUNT_HOLD := 0.8


## Un coffre à ouvrir ou un objet que « ramasser » prendrait d'ici.
static func can_pick(me: Dictionary, items: Array, pos: Vector3) -> bool:
	if me.is_empty() or me.get("mount", "") != "" or me.get("aboard", "") != "":
		return false
	if me.get("church", "") == "ready" or not me.get("chest_near", {}).is_empty():
		return true
	return not Rules.nearest_pickup(pos, items, me.armor, me.get("supplies", {}), me.arrows,
			me.get("shield", 0), me.get("boots", 0)).is_empty()


## « mount » ou « pickup ». blocked : on vient d'avoir à prendre, ou l'étal est ouvert.
static func choose(me: Dictionary, pickable: bool, blocked: bool) -> String:
	if me.get("mount", "") != "" or me.get("aboard", "") != "":
		return "mount"
	if not pickable and not blocked and me.get("mount_near", "") != "":
		return "mount"
	return "pickup"
