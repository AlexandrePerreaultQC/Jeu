extends RefCounted
## Conduit les animaux et les habitants éveillés : écrit seulement leurs intentions.

const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Brain := preload("res://src/creatures/creature_brain.gd")
const BossBrain := preload("res://src/creatures/boss_brain.gd")

const THINK := 5              ## tics entre deux réflexions
const PATHS_PER_TICK := 1     ## recherches de chemin permises par tic

var sim: MatchSim
var nav: NavGrid
var brain := Brain.new()
var boss_brain := BossBrain.new()


func setup(match_sim: MatchSim, grid: NavGrid) -> void:
	sim = match_sim
	nav = grid
	brain.setup(sim, nav)
	boss_brain.setup(sim, nav)


func update() -> void:
	brain.paths_left = PATHS_PER_TICK
	boss_brain.paths_left = PATHS_PER_TICK
	brain.any_wanted = sim.fighters.any(func(f: Fighter) -> bool: return f.alive and f.wanted)
	boss_brain.any_wanted = brain.any_wanted
	for c in sim.population.list:
		# La plupart dorment : écartés d'abord, au moindre coût.
		var span := c.span_ticks
		if span == 0 or (span > 1 and c.engaged_until <= sim.time and (sim.tick + 1 + c.id) % span != 0):
			continue
		if c.stats.has("driven"): # menée par convoy.gd
			continue
		var dt := sim.population.step_dt(c, sim)
		if dt <= 0.0:
			continue
		# Endormi, un pas vaut presque une réflexion.
		var mind: Brain = boss_brain if c.stats.has("moves") else brain
		if c.span_ticks > 1 or (sim.tick + c.id) % int(c.stats.get("think", THINK)) == 0:
			mind.think(c)
		mind.steer(c, dt)
