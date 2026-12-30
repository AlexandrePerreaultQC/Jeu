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
const SEARCHES_PER_TICK := 1 ## recherches d'abri permises par tic

var sim: MatchSim
var nav: NavGrid
var brains := {}             ## id -> BotBrain
var paths_left := 0
var searches_left := 0       ## recherches d'abri permises à ce tic (tactics.gd)
var plain := {}              ## numéros des bots sans ruse (tools/bench_bots.gd)
var levels := {}             ## id -> niveau imposé (bot_levels.gd), à la place du réglage
var elo_level := 1.0         ## niveau tiré de la cote des joueurs (game/rank.gd)
var hunters := {}             ## bots partis chercher le Dragon de brume (dragon_hunt.gd)
var raids := {}              ## troupes parties contre les mini-boss (lair_raid.gd)


func setup(match_sim: MatchSim, grid: NavGrid) -> void:
	sim = match_sim
	nav = grid
	brains.clear()
	raids.clear()
	hunters.clear()


func update() -> void:
	if sim.gate_time >= 0.0 and not nav.gates_open:
		nav.open_gates()
		for brain: BotBrain in brains.values():
			brain.on_gates_opened()
	if sim.ground.dragon_open and not nav.dragon_open:
		nav.open_dragon()
	nav.advance(FIELD_BUDGET)
	paths_left = PATHS_PER_TICK
	searches_left = SEARCHES_PER_TICK
	_hear()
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
			every = ASLEEP_FIGHT if brain.in_combat() or brain.catching_up() else ASLEEP_THINK
		brain.team.track(sim)
		if (sim.tick + f.id) % every == 0:
			brain.think(sim, nav)
		var dt: float = sim.step_dt(f)
		if dt > 0.0:
			brain.steer(sim, nav, dt)


## Transmet aux bots les coups et les tirs partis au tic précédent.
func _hear() -> void:
	for e: Dictionary in sim.events:
		if e.t == "warn" or e.t == "din": # les mini-boss (creatures/boss_moves.gd)
			for f in sim.fighters:
				var brain: BotBrain = brains.get(f.id)
				if brain == null or not f.alive or f.human:
					continue
				if e.t == "warn":
					brain.on_warn(sim, e.zones, e.seconds)
				else:
					# Le milieu du repaire : un seul champ pour tous ceux qui viennent.
					var home: Vector2 = sim.being(e.id).home
					brain.on_din(sim, Vector3(home.x, e.pos.y, home.y))
		if e.t == "revived":
			brains.erase(e.id) # il repart de l'église l'esprit neuf
		if e.t == "hurt" and brains.has(e.id):
			var struck: BotBrain = brains[e.id]
			struck.tactics.on_hurt(sim, e.by, struck.mode == BotBrain.Mode.FLEE)
		if (e.t == "hurt" or e.t == "blocked") and sim.team_size > 1:
			_tell_teams(e.id, e.by)
		if e.t == "attack":
			var other := sim.being(e.id)
			var own: BotBrain = brains.get(e.id)
			if own != null and not other.human:
				own.on_own_attack(sim, e.weapon)
			var reach: float = Rules.WEAPONS[e.weapon].range
			if Rules.WEAPONS[e.weapon].speed > 0.0:
				continue
			for near in sim.fighters_near(other.pos, reach + 0.5):
				var brain: BotBrain = brains.get(near.id)
				if brain != null and not near.human:
					brain.on_attack(sim, other, e.weapon)
		elif e.t == "release":
			var charger := sim.being(e.id)
			for near in sim.fighters_near(charger.pos, Rules.ENGAGE_RADIUS):
				var brain: BotBrain = brains.get(near.id)
				if brain != null and not near.human:
					brain.on_release(sim, charger, e.weapon)
		elif e.t == "arrow":
			for f in sim.fighters:
				var brain: BotBrain = brains.get(f.id)
				if brain != null and f.alive and not f.human:
					brain.on_arrow(sim, sim.being(e.by), e.from, e.dir, e.speed)


## Un coup échangé : les coéquipiers de la victime et de l'auteur l'apprennent.
func _tell_teams(victim: int, by: int) -> void:
	for id: int in [victim, by]:
		if id < 1 or id > sim.fighters.size():
			continue
		for mate in sim.members(sim.being(id).team):
			var brain: BotBrain = brains.get(mate.id)
			if brain != null and mate.alive and not mate.human:
				brain.team.hear(sim, mate, victim, by)
