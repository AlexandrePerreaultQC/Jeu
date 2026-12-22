extends RefCounted
## Conduit tous les bots d'une partie : écrit seulement fighter.intent.

const Rules := preload("res://src/game/rules.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")

const FIELD_BUDGET := 3000   ## cases de champ calculées par tic
const AWAKE_THINK := 4       ## tics entre deux réflexions, éveillé (5/s)
const ASLEEP_THINK := 20     ## endormi (1/s)
const ASLEEP_FIGHT := 5      ## endormi et en combat (4/s)
const PATHS_PER_TICK := 2    ## recherches A* permises par tic

var sim: MatchSim
var nav: NavGrid
var brains := {}             ## id -> BotBrain
var paths_left := 0


func setup(match_sim: MatchSim, grid: NavGrid) -> void:
	sim = match_sim
	nav = grid
	brains.clear()


func update() -> void:
	if sim.gate_time >= 0.0 and not nav.gates_open:
		nav.open_gates()
		for brain: BotBrain in brains.values():
			brain.on_gates_opened()
	nav.advance(FIELD_BUDGET)
	paths_left = PATHS_PER_TICK
	for f in sim.fighters:
		if not f.alive or f.human:
			continue
		var brain: BotBrain = brains.get(f.id)
		if brain == null:
			brain = BotBrain.new()
			brain.setup(sim, f, self)
			brains[f.id] = brain
		var every := AWAKE_THINK
		if not f.awake:
			every = ASLEEP_FIGHT if brain.in_combat() else ASLEEP_THINK
		if (sim.tick + f.id) % every == 0:
			brain.think(sim, nav)
		var dt: float = sim.step_dt(f)
		if dt > 0.0:
			brain.steer(sim, nav, dt)
