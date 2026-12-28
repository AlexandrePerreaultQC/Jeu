extends RefCounted
## Ce qu'un coup qui blesse laisse derrière lui, selon ce qui l'a porté (Rules.WEAPONS et
## Rules.ATTACKS) : vie prise (« leech »), ralentissement (« chill »), saignement (« bleed »).
## Un effet de plus : une clé là-bas et sa ligne dans dealt().

const Fighter := preload("res://src/game/fighter.gd")
const Rules := preload("res://src/game/rules.gd")

const BLEED_CAUSE := "bleeding" ## dans Rules.ATTACKS
const BLEED_SECONDS := 4.0      ## un saignement dure tant, et perd « bleed » PV en tout si le coup a porté en plein


## « d » vient de blesser « f » : {by, cause, amount} (match_sim.gd, _resolve).
static func dealt(sim: RefCounted, f: Fighter, d: Dictionary) -> void:
	var stats: Dictionary = Rules.cause(d.cause)
	if stats.has("leech"):
		var taker: Fighter = sim.being(d.by)
		if taker.alive and taker.hp > 0.0:
			taker.hp = minf(taker.hp + float(stats.leech), full(taker))
	if stats.has("chill"):
		f.chill_until = maxf(f.chill_until, sim.time + float(stats.chill))
	if stats.has("bleed"):
		# Il suit la plaie : un coup gardé, amorti par l'armure ou réduit par les réglages saigne
		# d'autant moins. Une seule plaie à la fois : la nouvelle prend la place de l'ancienne si
		# elle doit coûter davantage que ce qui lui reste.
		var toll := float(stats.bleed) * float(d.amount) / float(stats.damage)
		if toll > to_bleed(f, sim.time):
			f.bleeding = {"by": d.by, "until": sim.time + BLEED_SECONDS, "each": toll / BLEED_SECONDS}


## PV que sa plaie doit encore lui coûter.
static func to_bleed(f: Fighter, time: float) -> float:
	return 0.0 if f.bleeding.is_empty() else float(f.bleeding.each) * maxf(float(f.bleeding.until) - time, 0.0)


## Vie d'un être en pleine forme.
static func full(f: Fighter) -> float:
	return Rules.MAX_HP if f.kind == "" else float(f.stats.hp)


## Il saigne depuis dt secondes.
static func bleed(sim: RefCounted, f: Fighter, dt: float) -> void:
	if f.bleeding.is_empty():
		return
	var left: float = f.bleeding.until - (sim.time - dt)
	if left < 0.001 or f.hp <= 0.0:
		close(f)
		return
	# Annoncé une fois par seconde, comme la brume.
	var told: bool = floori(left + 0.001) != floori(left - dt + 0.001)
	sim.drip(f, f.bleeding.by, float(f.bleeding.each) * minf(dt, left), BLEED_CAUSE,
			f.bleeding.each if told else 0.0)


## Un soin terminé, une mort : le sang s'arrête.
static func close(f: Fighter) -> void:
	f.bleeding = {}
