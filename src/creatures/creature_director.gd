extends RefCounted
## Conduit les animaux et les habitants éveillés : écrit seulement leurs intentions.

const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Brain := preload("res://src/creatures/creature_brain.gd")

const THINK := 5              ## tics entre deux réflexions
const PATHS_PER_TICK := 1     ## recherches de chemin permises par tic

var sim: MatchSim
var nav: NavGrid
var brain := Brain.new()


func setup(match_sim: MatchSim, grid: NavGrid) -> void:
	sim = match_sim
	nav = grid
	brain.setup(sim, nav)


func update() -> void:
	brain.paths_left = PATHS_PER_TICK
	for c in sim.population.list:
		if c.span_ticks == 0 or (c.span_ticks > 1 and c.engaged_until <= sim.time
				and (sim.tick + 1 + c.id) % c.span_ticks != 0):
			continue
		var dt := sim.population.step_dt(c, sim)
		if dt <= 0.0:
			continue
		# Endormi, un pas vaut presque une réflexion.
		if c.span_ticks > 1 or (sim.tick + c.id) % THINK == 0:
			brain.think(c)
		brain.steer(c, dt)
