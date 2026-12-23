extends "res://src/bots/bot_director.gd"
## Remplace les cerveaux des bots à l'entraînement : un seul adversaire, immobile
## (mannequin) ou qui frappe lentement. Comme les bots, il n'écrit que des intentions.

const Lessons := preload("res://src/training/lessons.gd")
const Course := preload("res://src/training/course.gd")


func update() -> void:
	var course: Course = sim.get("course")
	var f: RefCounted = sim.fighters[Course.DUMMY - 1]
	if not f.alive or course.finished:
		return
	var player: RefCounted = sim.fighters[Course.ME - 1]
	var i: RefCounted = f.intent
	var to: Vector3 = player.pos - f.pos
	var flat := Vector3(to.x, 0.0, to.z)
	i.move_dir = Vector3.ZERO
	i.attack = false
	if flat.length() > 0.05:
		i.aim = flat.normalized()
	var spec: Dictionary = course.lesson().get("dummy", {})
	if spec.get("behaviour", "still") != "spar" or flat.length() > Lessons.SPAR_NOTICE:
		return
	var reach: float = Rules.WEAPONS[f.weapon()].range
	if flat.length() > reach - Lessons.SPAR_CLOSE:
		i.move_dir = i.aim * Lessons.SPAR_PACE
	elif sim.time >= course.next_swing and not f.busy() and f.cooldown <= 0.0:
		i.attack = true
		course.next_swing = sim.time + Lessons.SPAR_EVERY
