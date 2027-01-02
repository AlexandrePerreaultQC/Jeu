extends RefCounted
## Cerveau d'un bot. think() choisit quoi faire ; steer() remplit les intentions
## juste avant le pas du combattant.

const Obstacles := preload("res://src/game/obstacles.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Weather := preload("res://src/world/weather.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Trading := preload("res://src/game/trading.gd")
const Riding := preload("res://src/game/riding.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Teamwork := preload("res://src/bots/teamwork.gd")
const ReviveRules := preload("res://src/game/revive_rules.gd")
const Tracker := preload("res://src/bots/tracker.gd")
const PowerUse := preload("res://src/bots/power_use.gd")
const Tactics := preload("res://src/bots/tactics.gd")
const DragonHunt := preload("res://src/bots/dragon_hunt.gd")
const LairRaid := preload("res://src/bots/lair_raid.gd")
const Dodge := preload("res://src/bots/dodge.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")
const Survival := preload("res://src/bots/survival.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")

enum Mode { IDLE, MIST, HEAL, FLEE, FIGHT, LOOT, TRAVEL, HUNT, FOLLOW, HIDE, QUEST }
enum Move { NONE, DIRECT, PATH, FIELD, CLIMB }
enum Defence { NONE, GUARD, ROLL, PARRY }

const SIGHT := 60.0
const UNARMED_SIGHT := 8.0
const CALM_SIGHT := 10.0    ## portée d'engagement en début de partie
const BOLD_AFTER := 600.0   ## secondes pour passer de CALM_SIGHT à SIGHT
const HIDDEN_SIGHT := 4.0   ## quelqu'un de caché n'est vu que de tout près
const HIDDEN_TRACK := 10.0  ## ou d'un peu plus loin par celui qui le suivait
const HEAL_UNDER := 50.0
const FLEE_UNDER := 25.0
const EARLY_FLEE := 30.0      ## rupture du combat en début de partie, même sans bandage
const CAMP_HP := 80.0        ## vie qu'il faut pour se risquer près de bandits
const CAMP_GEAR := 3         ## et niveaux d'armure et de bouclier réunis
const CAMP_DANGER := 26.0    ## rayon autour d'un bandit où un bot faible ne va rien chercher
const CAMP_BERTH := 20.0     ## en route, il passe au moins à cette distance de chez un bandit
const SKIRT_STEP := 5.0      ## pas de côté autour du camp
const SKIRT_SECONDS := 20.0  ## au-delà, le tour ne mène nulle part : il reprend son chemin
const BOSS_HP := 70.0        ## vie et armure qu'il faut pour affronter la garnison du château
const BOSS_ARMOR := 2
const BOSS_SKILL := 0.5      ## niveau d'où l'on entre de soi-même dans la salle du trône
const BOSS_CORNERED := 3.0   ## plus près, trop tard pour fuir : on se bat
## Mini-boss : qui y va et qui vient au bruit se règle dans lair_raid.gd.
const LAIR_SIGHT := 35.0      ## un boss qui se bat aussi près attire un bot en état
const DIN_SECONDS := 45.0     ## sans rien entendre de plus, on renonce
const DIN_ARRIVED := 14.0
## Marge gardée en deçà de la brume, et rayon sous lequel elle n'est plus entière :
## à la fin, on suit la brume jusqu'au centre au lieu de l'attendre à SAFE_FLOOR.
const MIST_MARGIN := 25.0
const SAFE_FLOOR := 30.0
const MIST_EDGE := 2.0
const CHASE_GIVE_UP := 25.0  ## poursuite sans un coup échangé : on laisse tomber
const CHASE_GAP := 4.0       ## sauf si l'on est aussi près : le duel continue
const CHASE_FORGET := 10.0   ## secondes sans plus s'intéresser à lui (sauf s'il frappe)
const WAY_REACHED := 0.8     ## point du champ partagé atteint
const WAY_LOST := 10.0       ## plus loin, on en a été écarté : on le recalcule
const SAFE_GAP := 15.0      ## aucun ennemi à moins : on peut se soigner
const LOOT_REACH := 40.0
const HUNT_REACH := 180.0
## Se dégager : « length » m vérifiés par pas de « step », suivis « seconds » s.
const ESCAPE := {"length": 2.5, "step": 0.3, "seconds": 2.0}
const STUCK_TIME := 5.0
const STUCK_DIST := 3.0
const VILLAGE_STAY := 40.0  ## temps passé au plus dans un village
const GATE_PATROL := 70.0   ## demi-côté de la ronde autour du château fermé
const GUARD_MAX := 1.2       ## une garde ne se tient pas plus longtemps
const GUARD_TAIL := 0.1      ## garde encore tenue après l'impact prévu
const HEAD_AIM := 1.68
const DRAW_FULL_DIST := 35.0 ## à cette distance et au-delà, l'arc est bandé à fond
const ARROWS_SPARE := 15     ## avec si peu de flèches et rien au corps à corps, on ne les
const SURE_SHOT := 14.0     ## gâche plus de loin : on s'approche jusqu'à cette distance
const DRY_SHOTS := 6         ## autant de flèches sans effet : on s'approche de même
const DRAW_LEAST := 0.35     ## puissance minimale voulue
const DRAW_JITTER := 0.1     ## écart type de la puissance voulue
## Appréciation de la distance pour la chute : écart type selon le niveau, et bornes.
const DROP_ERROR_WEAK := 0.3
const DROP_ERROR_SKILLED := 0.12
const DROP_GUESS_MIN := 0.5
const DROP_GUESS_MAX := 1.5
const VIEW_ANGLE := 100.0    ## au-delà, un coup d'un autre que l'ennemi n'est pas vu
const ARROW_SEEN := 15.0     ## tir de plus près : trop tard pour réagir
const WINDED_UNDER := 25.0   ## essoufflé : on recule jusqu'à RESTED
const RESTED := 50.0
## Endurance que la course n'entame pas : au combat, de quoi frapper et rouler ; en
## route, de quoi arriver en état de se battre. Rien en fuite ni devant la brume.
const CHASE_RESERVE := 45.0
const TRAVEL_RESERVE := 50.0
const FOLLOW_RESERVE := 0.0  ## en suivant son meneur : ne pas le perdre passe avant
const SPRINT_AGAIN := 25.0   ## marge regagnée avant de recourir
const FINISH_HP := 25.0      ## ennemi si bas qu'on y met ses dernières forces
const CLOSE_SWAP := 9.0      ## après un carreau, l'épée si l'ennemi est plus près
const STALE_DUEL := 20.0     ## sans dégât : ni garde ni recul pendant NO_GUARD
const NO_GUARD := 5.0
const FLEE_ROLL := 0.5
const THREAT_MARGIN := 40.0  ## menace aussi près d'un village : on n'y retourne pas après la fuite
const BEAST_SIGHT := 14.0   ## une bête dangereuse aussi près est un ennemi
const BOLD_THIEF := 0.3      ## les bots sous ce niveau volent même devant témoin
const CHEST_SIGHT := 16.0    ## détour accepté pour un coffre
const CHEST_PATIENCE := 12.0 ## secondes pour l'atteindre
const CHEST_PAUSE := 3.0     ## interrompu plus longtemps (combat, soin) : la patience repart
const TRADE_SIGHT := 25.0    ## détour accepté pour un marchand
const TRADE_AGAIN := 1.5     ## secondes entre deux échanges
const TRADE_WORTH := 2.0     ## intérêt minimal de ce qu'on y gagne
const HORSE_SIGHT := 35.0    ## détour accepté pour une monture
const HORSE_TRIP := 90.0     ## trajet le plus court qui en vaut une
const HORSE_PATIENCE := 12.0 ## secondes pour l'atteindre
const FIGHT_DISMOUNT := 12.0 ## on met pied à terre pour se battre
const LOOT_DISMOUNT := 8.0   ## et pour ramasser
const INDOOR_SLACK := 0.1
const CHASE_MEMORY := 10.0 ## secondes pour suivre quelqu'un perdu de vue en hauteur
const CLIMB_FAR := 30.0    ## au-delà, on rejoint le pied de l'escalier par le champ
const RUN_PACE := 6.0       ## vitesse moyenne comptée pour fuir la brume

## Attaque chargée : durée tenue (s). La chance par coup est dans bot_levels.gd.
const CHARGE_HOLD_MIN := 0.5
const CHARGE_HOLD_MAX := 1.1
var _charge_until := -1.0
var _rest_until := 0.0 ## hésite avant le coup suivant (« rest » du niveau)
## Hasard à part : décider de charger ne décale pas les autres tirages de la partie.
var _charge_rng := RandomNumberGenerator.new()

## Réponse à un coup chargé qu'on voit venir (chances : bot_levels.gd) : marge au-delà
## de la portée de l'arme adverse.
const ANSWER_REACH := 1.0
enum Answer {PENDING, NONE, GUARD, BACK, STRIKE}
var _watched := 0             ## id du dernier qui a armé un coup de mêlée près de soi
var _answer := Answer.PENDING
var _answer_at := 0.0

var f: Fighter
var director: WeakRef  ## référence faible : le directeur détient déjà ses cerveaux
var mode := Mode.IDLE
var team := Teamwork.new()  ## jeu d'équipe (inerte en solo)
var tracker := Tracker.new() ## pistage
var powers := PowerUse.new() ## autels et pouvoirs
var _obstacles := Obstacles.new() ## troncs et rochers de la partie (vide avant le premier pas)
var tactics := Tactics.new() ## ruses : cachette, fuite, flanc, encerclement
var survival := Survival.new() ## règles de survie qu'il suit (selon son niveau)
var dragon := DragonHunt.new() ## la quête du Dragon de brume
var raid := LairRaid.new()  ## expéditions contre les mini-boss

var _level: Dictionary = BotLevels.LEVELS[BotLevels.NORMAL] ## gestes du niveau choisi
var _reaction := 0.6
var _error := 0.08          ## erreur de visée en radians
var _move := Move.NONE
var _goal := Vector2.ZERO   ## arrivée (ligne droite, A*) ou destination du champ
var _path := PackedVector2Array()
var _path_at := 0
var _path_goal := Vector2.INF
var _to_gates := false      ## champ des portes plutôt qu'un champ de destination
var _goal_y := NAN          ## hauteur de ce qu'on va chercher ; NAN : au sol
var _climb_goal := Vector3.ZERO
var _high_at := Vector3.ZERO ## dernier endroit en hauteur où l'ennemi a été vu
var _high_time := -INF
var _run := true

var _enemy: Fighter = null
var _enemy_seen := false
var _told := false          ## ennemi connu par un coéquipier, sans le voir soi-même
var _spotted := 0.0         ## instant où l'ennemi a été aperçu, au plus tôt à la fin de la trêve
var _engaged := -1.0        ## instant où un humain est devenu frappable
var _in_reach_at := 0.0     ## dernière fois qu'il l'était
var _aim_noise := Vector2.ZERO
var _aim_head := false        ## vise la tête, rarement
var _strafe := 1.0
var _draw_goal := 1.0         ## puissance à laquelle on lâchera la corde
var _aim_drop := 1.0          ## erreur d'appréciation de la distance, pour la chute
var _mark_id := 0             ## cible dont on compte les flèches sans effet
var _mark_hp := 0.0           ## sa vie à la dernière flèche utile
var _mark_arrows := 0         ## et les flèches qu'on avait alors
var _flee_until := 0.0
var _break_off_until := -INF ## duel rompu (règle « break »)
var _fled := 0              ## celui qu'on fuit
var _last_threat := Vector2.INF

var _loot := -1
var _loot_since := 0.0
var _loot_gap := INF        ## distance de l'objet visé
var _ignored := {}          ## id d'objet ou de combattant (négatif) -> instant d'oubli
var _ignored_chests := {}   ## numéro de coffre -> instant d'oubli
var _dropped := {}          ## poursuites abandonnées : id -> instant d'oubli
var _chase_id := 0
var _chase_since := 0.0
var _chase_seen := -1000.0
var _way := Vector2.INF     ## prochain point du champ, gardé jusqu'à l'atteindre
var _way_goal := Vector2.INF
var _skirt_side := 0.0       ## de quel côté il contourne un camp, 0 quand il n'y en a pas
var _skirt_until := 0.0

var _chest := -1             ## coffre visé
var _chest_since := 0.0
var _chest_last := 0.0       ## dernière fois qu'il s'en occupait

var _horse := 0              ## monture visée
var _horse_since := 0.0

var _village := -1
var _village_since := -1.0
var _visited := {}
var _patrol := 0

var _anchor := Vector2.ZERO
var _anchor_time := 0.0
var _detour_until := 0.0
var _stuck_count := 0

var _skill := 0.5           ## 0 à 1 : place les chances dans leurs fourchettes
var _defence := Defence.NONE
var _threat := 0            ## id de celui dont on pare le coup
var _act_at := 0.0          ## instant du geste, après le délai de réaction
var _defence_end := 0.0
var _tap := false           ## appui bref qui ôte la parade à une simple garde
var _winded := false
var _saving := false        ## marche pour reprendre son souffle
var _combo := 0             ## coups donnés depuis le dernier dégagement
var _combo_max := 3
var _break_until := 0.0     ## dégagement en cours
var _melee_until := 0.0     ## après un carreau de près : on garde la mêlée
var _wary_until := 0.0      ## choix fait face à une garde, et sa durée
var _circle := false
var _duel_since := 0.0
var _duel_id := 0
var _duel_seen := -1000.0
var _reckless_until := 0.0

var _dodge := Dodge.new()     ## esquive des attaques de boss
var _din := Vector2.INF       ## combat de boss entendu
var _din_until := 0.0

## Décisions prises, pour les tests.
var decisions := {"swings": 0, "guard": 0, "roll": 0, "parry": 0}


func setup(sim: MatchSim, fighter: Fighter, boss: RefCounted) -> void:
	f = fighter
	director = weakref(boss)
	_charge_rng.seed = hash([sim.rng.seed, fighter.id])
	raid.parties = boss.raids
	tactics.setup(sim, fighter)
	dragon.setup(sim, fighter, boss.hunters)
	tactics.active = not boss.plain.has(fighter.id)
	var choice := MatchSettings.value(sim.data.settings, "bot_level")
	var by_elo := choice >= BotLevels.BY_ELO
	_level = BotLevels.profile(float(boss.levels.get(fighter.id,
			boss.elo_level if by_elo else float(choice))))
	_reaction = sim.rng.randf_range(_level.reaction.x, _level.reaction.y)
	_error = deg_to_rad(sim.rng.randf_range(_level.error_deg.x, _level.error_deg.y))
	_strafe = 1.0 if sim.rng.randf() < 0.5 else -1.0
	_patrol = sim.rng.randi_range(0, 7)
	# Un niveau imposé à ce bot (essais) apporte aussi son habileté.
	_skill = BotLevels.skill(sim.rng.randf(), int(_level.skill) if by_elo or boss.levels.has(fighter.id)
			else MatchSettings.value(sim.data.settings, "bot_skill"))
	_combo_max = sim.rng.randi_range(2, 4)
	survival.setup(hash([sim.rng.seed, fighter.id]), _level.discipline)
	_anchor = _flat(f.pos)
	_anchor_time = sim.time


func in_combat() -> bool:
	return mode == Mode.FIGHT or mode == Mode.FLEE or (mode == Mode.HIDE and _enemy != null)


# --- Gestes demandés par teamwork.gd ----------------------------------------

func halt() -> void:
	mode = Mode.FOLLOW
	_move = Move.NONE


## Faux s'il n'y a pas de chemin court.
func walk_to(nav: NavGrid, pos: Vector2, target: Vector2, run: bool) -> bool:
	mode = Mode.FOLLOW
	_run = run
	return _approach(nav, pos, target)


func walk_path(points: PackedVector2Array, run: bool) -> void:
	mode = Mode.FOLLOW
	_run = run
	_path = points
	_path_at = 0
	_path_goal = points[-1]
	_move = Move.PATH


## Comme walk_to, vers un but en hauteur (ou pour en redescendre).
func climb_to(nav: NavGrid, pos: Vector2, target: Vector3, run: bool) -> bool:
	mode = Mode.FOLLOW
	_run = run
	_goal_y = target.y
	var found := _approach(nav, pos, _flat(target))
	_goal_y = NAN
	return found


## Très loin et sans chemin court : par le champ partagé.
func walk_field(target: Vector2, run: bool) -> void:
	mode = Mode.FOLLOW
	_run = run
	_field(target)


## Gestes demandés par dragon_hunt.gd.
func quest_halt() -> void:
	mode = Mode.QUEST
	_move = Move.NONE


func quest_walk() -> void: # dragon_hunt.gd conduit lui-même, à chaque tic
	mode = Mode.QUEST
	_move = Move.NONE


func quest_direct(target: Vector2) -> void:
	mode = Mode.QUEST
	_run = true
	_direct(target)


## Il voit lui-même l'ennemi contre qui il se bat : ses coéquipiers peuvent venir l'aider.
func sees_foe() -> bool:
	return _enemy != null and not _told and in_combat()


## Marche vers une trace (tracker.gd). Faux s'il n'y a pas de chemin court.
func walk_trail(nav: NavGrid, pos: Vector2, target: Vector2) -> bool:
	mode = Mode.HUNT
	_run = true
	return _approach(nav, pos, target)


func slow_down() -> void:
	_run = false


## Le point visé sur le trajet en cours ; Vector2.INF sans trajet.
func heading() -> Vector2:
	return _path[_path_at] if _move == Move.PATH and _path_at < _path.size() else Vector2.INF


func detour_until() -> float:
	return _detour_until


## Court après son meneur : il réfléchit aussi souvent qu'au combat, même endormi.
func catching_up() -> bool:
	return mode == Mode.FOLLOW and _run


func on_gates_opened() -> void:
	_ignored.clear()
	_ignored_chests.clear()
	_village = -1
	_move = Move.NONE
	_detour_until = 0.0


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


# --- Réactions --------------------------------------------------------------

## Un coup de mêlée part (événement « attack » du tic précédent) : une seule
## décision, prise tout de suite, exécutée après le délai de réaction.
func on_attack(sim: MatchSim, other: Fighter, weapon: String, released := false) -> void:
	var stats: Dictionary = Rules.WEAPONS[weapon]
	if stats.speed > 0.0 or other == f or Fighter.allied(f, other):
		return
	var to := _flat(f.pos) - _flat(other.pos)
	if to.length() > float(stats.range) + 0.5 or absf(f.pos.y - other.pos.y) >= Rules.MELEE_HEIGHT:
		return
	var aim := _flat(other.intent.aim)
	if to.length() > 0.05 and aim.length() > 0.01 \
			and absf(aim.angle_to(to)) > deg_to_rad(float(stats.angle) + 15.0):
		return
	if not _sees(other) or sim.time < sim.truce:
		return
	_watched = other.id
	if _defence != Defence.NONE:
		return
	decisions.swings += 1
	var guard := _odds("guard")
	var roll := _odds("roll")
	var parry := _odds("parry")
	var draw := sim.rng.randf()
	var choice := Defence.NONE
	if draw < guard:
		choice = Defence.GUARD
	elif draw < guard + roll:
		choice = Defence.ROLL
	elif draw < guard + roll + parry:
		choice = Defence.PARRY
	_plan(sim, choice, other, sim.time + (other.windup_left if released
			else float(other.tempo.get("windup", stats.windup))))


## Un coup chargé est relâché : on juge de nouveau, sur ce qui reste de l'élan.
func on_release(sim: MatchSim, other: Fighter, weapon: String) -> void:
	if _threat == other.id:
		if _answer == Answer.GUARD and _defence == Defence.GUARD:
			return # la garde levée pendant la charge tient
		_defence = Defence.NONE
	on_attack(sim, other, weapon, true)


## Une flèche part (événement « arrow ») : on ne réagit qu'à celles qui viennent
## de loin, droit sur soi.
func on_arrow(sim: MatchSim, other: Fighter, from: Vector3, dir: Vector3, speed: float) -> void:
	if other == f or Fighter.allied(f, other) or _defence != Defence.NONE or sim.time < sim.truce:
		return
	# La flèche tombe : on ne juge que sa course vue d'en haut.
	var flat := _flat(dir).normalized()
	var along := (_flat(f.pos) - _flat(from)).dot(flat)
	if along < ARROW_SEEN or (_flat(from) + flat * along).distance_to(_flat(f.pos)) > 1.5 \
			or not _sees(other):
		return
	var roll := _odds("arrow_roll")
	var draw := sim.rng.randf()
	var choice := Defence.NONE
	if draw < roll:
		choice = Defence.ROLL
	elif draw < roll + float(_level.arrow_guard) and Rules.usable_shield(f.weapon(), f.shield) > 0:
		choice = Defence.GUARD
	_plan(sim, choice, other, sim.time + along / speed)


## Un coup à soi vient de partir.
func on_own_attack(sim: MatchSim, weapon: String) -> void:
	if Rules.WEAPONS[weapon].speed == 0.0:
		if _level.rest > 0.0:
			_rest_until = sim.time + float(Rules.WEAPONS[weapon].cooldown) + float(_level.rest)
		_combo += 1
		if _combo >= _combo_max:
			_combo = 0
			_combo_max = sim.rng.randi_range(2, 4)
			_break_until = sim.time + float(Rules.WEAPONS[weapon].cooldown) * 0.5 \
					+ sim.rng.randf_range(0.6, 1.2)
	elif weapon == "crossbow" and _enemy != null \
			and _flat(f.pos).distance_to(_flat(_enemy.pos)) < CLOSE_SWAP:
		var melee := _melee_slot()
		if melee >= 0 and f.weapons[melee] != "":
			f.intent.slot = melee
			_melee_until = sim.time + 4.0


## Une attaque de boss s'annonce.
func on_warn(sim: MatchSim, zones: Array, seconds: float) -> void:
	_dodge.heed(sim, f, _skill, zones, seconds)


## Le fracas d'un combat de boss : un bot en état, libre et assez hardi vient s'en mêler.
func on_din(sim: MatchSim, at: Vector3) -> void:
	var spot := _flat(at)
	if ThroneHall.inside(spot.x, spot.y) and not _fit_for_lord():
		return
	if _enemy != null or team.leader != null or not _armed() or not raid.heeds(sim, f, _skill, spot) \
			or spot.length() > _safe_radius(sim, _flat(f.pos)):
		return
	_din = spot
	_din_until = sim.time + DIN_SECONDS


## L'ennemi suivi, ou quelqu'un devant soi.
func _sees(other: Fighter) -> bool:
	if other == _enemy:
		return true
	var to := _flat(other.pos) - _flat(f.pos)
	var aim := _flat(f.intent.aim)
	return aim.length() < 0.01 or absf(aim.angle_to(to)) <= deg_to_rad(VIEW_ANGLE)


func _plan(sim: MatchSim, choice: Defence, other: Fighter, impact: float) -> void:
	if choice == Defence.NONE or mode == Mode.HEAL:
		return
	if choice != Defence.ROLL and (_winded or sim.time < _reckless_until
			or not Rules.can_guard(f.weapon(), f.shield)):
		return
	_defence = choice
	_threat = other.id
	_act_at = sim.time + _react(sim)
	_tap = choice == Defence.GUARD
	match choice:
		Defence.GUARD:
			decisions.guard += 1
			_defence_end = minf(impact + GUARD_TAIL, _act_at + GUARD_MAX)
		Defence.PARRY:
			decisions.parry += 1
			# Lever au dernier moment, jamais avant d'avoir pu réagir.
			_act_at = maxf(_act_at, impact - 0.1)
			_defence_end = impact + GUARD_TAIL
		Defence.ROLL:
			decisions.roll += 1


## Face à une charge visible : garder, reculer, ou frapper pour l'interrompre. Une seule
## décision par charge, exécutée après le délai de réaction.
func _face_charge(sim: MatchSim, nav: NavGrid) -> void:
	var foe: Fighter = sim.being(_watched) if _watched > 0 else null
	if foe == null or not foe.alive or foe.charge < 0.0 or mode == Mode.HEAL or f.mount != null:
		_answer = Answer.PENDING
		return
	var stats: Dictionary = Rules.WEAPONS[foe.swing]
	var pos := _flat(f.pos)
	var to := _flat(foe.pos) - pos
	if _answer == Answer.PENDING:
		if to.length() > float(stats.range) + ANSWER_REACH:
			return
		_answer = _pick_answer(sim, to.length())
		_answer_at = sim.time + _react(sim)
	if _answer == Answer.NONE or sim.time < _answer_at:
		return
	var intent := f.intent
	var toward := to.normalized()
	_charge_until = -1.0
	intent.hold = false
	if _answer == Answer.GUARD:
		_defence = Defence.GUARD
		_threat = foe.id
		_tap = false
		_act_at = sim.time
		_defence_end = sim.time + float(foe.tempo.get("windup", stats.windup)) \
				* (1.0 - float(Rules.CHARGE.raise)) + GUARD_TAIL
		return
	_defence = Defence.NONE
	intent.aim = Vector3(toward.x, 0, toward.y)
	intent.crouch = false
	var dir := toward
	if _answer == Answer.BACK:
		intent.attack = false
		dir = Vector2.ZERO
		for turn: float in [0.0, PI * 0.35, -PI * 0.35]:
			var away := (-toward).rotated(turn)
			if nav.straight_clear(pos, pos + away * 2.0):
				dir = away
				break
		intent.run = not _winded
	else:
		var reach: float = Rules.WEAPONS[f.weapon()].range
		intent.attack = to.length() <= reach
		if intent.attack:
			dir = Vector2.ZERO
	intent.move_dir = Vector3(dir.x, 0, dir.y)


## Qui ne peut ni garder ni interrompre recule.
func _pick_answer(sim: MatchSim, gap: float) -> Answer:
	var guard := _odds("answer_guard")
	var back := _odds("answer_back")
	var strike := _odds("answer_strike")
	var draw := sim.rng.randf()
	if draw >= guard + back + strike:
		return Answer.NONE
	var reckless := sim.time < _reckless_until
	if draw < guard:
		if not reckless and not _winded and Rules.can_guard(f.weapon(), f.shield):
			return Answer.GUARD
	elif draw >= guard + back:
		var mine: Dictionary = Rules.WEAPONS[f.weapon()]
		if mine.speed == 0.0 and mine.damage >= Rules.CHARGE.broken_by \
				and gap <= float(mine.range) + ANSWER_REACH and f.stamina >= mine.cost:
			return Answer.STRIKE
	return Answer.NONE if reckless else Answer.BACK


## Une chance du niveau, selon l'habileté du bot.
func _odds(key: String) -> float:
	var range_: Vector2 = _level[key]
	return lerpf(range_.x, range_.y, _skill)


func _react(sim: MatchSim) -> float:
	return sim.rng.randf_range(_level.react.x, _level.react.y)


## Écrit la garde ou la roulade décidée.
func _defend(sim: MatchSim, nav: NavGrid) -> void:
	var intent := f.intent
	intent.block = false
	if _defence != Defence.NONE:
		_charge_until = -1.0 # se défendre passe avant de charger
		intent.hold = false
	if _defence == Defence.NONE:
		return
	var other: Fighter = sim.being(_threat)
	var to := other.pos - f.pos
	to.y = 0.0
	if _defence == Defence.ROLL:
		if sim.time >= _act_at - 0.001:
			_defence = Defence.NONE
			if f.stamina >= Rules.ROLL_COST:
				_roll_away(sim, nav, _flat(other.pos), [PI * 0.5, -PI * 0.5, 0.0])
		return
	if sim.time > _defence_end + 0.001:
		_defence = Defence.NONE
		return
	var up := sim.time >= _act_at - 0.001
	# Une garde simple : un appui bref dès le départ du coup, relâché avant le
	# vrai. Sans lui, presque tout appui réagi serait une parade parfaite.
	if _tap:
		_tap = false
		up = up or _act_at - sim.time > Rules.TICK * 1.5
	if up:
		intent.block = true
	if to.length() > 0.05:
		intent.aim = to.normalized()
	intent.attack = false


## Roulade loin de threat : les angles sont comptés depuis « droit en arrière ».
func _roll_away(sim: MatchSim, nav: NavGrid, threat: Vector2, turns: Array) -> void:
	var pos := _flat(f.pos)
	var away := threat.direction_to(pos)
	if away == Vector2.ZERO:
		away = Vector2.RIGHT
	var first := sim.rng.randi_range(0, turns.size() - 1)
	for k in turns.size():
		var turn: float = turns[(first + k) % turns.size()]
		var dir := away.rotated(turn)
		var target := pos + dir * 4.0
		if nav.straight_clear(pos, target) and target.length() < float(sim.mist.radius):
			f.intent.roll = true
			f.intent.roll_dir = Vector3(dir.x, 0, dir.y)
			return


## Au-delà de 20 s de duel sans dégât, on cesse de se garder et de reculer.
func _watch_duel(sim: MatchSim, gap: float) -> void:
	_watch_chase(sim, gap)
	if gap > 12.0:
		return
	if _enemy.id != _duel_id or sim.time - _duel_seen > 3.0:
		_duel_id = _enemy.id
		_duel_since = sim.time
	_duel_seen = sim.time
	var blood := maxf(_duel_since, maxf(f.last_hurt_time, _enemy.last_hurt_time))
	if sim.time - blood > STALE_DUEL:
		_duel_since = sim.time
		_reckless_until = sim.time + NO_GUARD


## Qui n'est jamais rattrapé (même allure que soi) finit par être laissé.
func _watch_chase(sim: MatchSim, gap: float) -> void:
	if _enemy.id != _chase_id or sim.time - _chase_seen > 3.0:
		_chase_id = _enemy.id
		_chase_since = sim.time
	_chase_seen = sim.time
	var blood := maxf(_chase_since, maxf(f.last_hurt_time, _enemy.last_hurt_time))
	if gap > CHASE_GAP and sim.time - blood > CHASE_GIVE_UP:
		_dropped[_enemy.id] = sim.time + CHASE_FORGET
		_chase_id = 0


## Poursuite abandonnée, et il ne nous a pas frappé depuis.
func _gave_up(sim: MatchSim, other: Fighter) -> bool:
	return _dropped.get(other.id, 0.0) > sim.time \
			and not (other.id == f.last_hurt_by and sim.time - f.last_hurt_time < CHASE_FORGET)


# --- Réflexion --------------------------------------------------------------

func think(sim: MatchSim, nav: NavGrid) -> void:
	_decide(sim, nav)
	if f.aboard != null and (team.leader == null or team.leader.mount != f.aboard):
		f.intent.mount = true
	if f.mount != null and not f.intent.mount and (_wants_down() or _move == Move.CLIMB):
		f.intent.mount = true


## À terre pour se battre, se soigner et ramasser.
func _wants_down() -> bool:
	match mode:
		Mode.HEAL, Mode.HIDE:
			return true
		Mode.FIGHT:
			return _enemy != null and _flat(f.pos).distance_to(_flat(_enemy.pos)) < FIGHT_DISMOUNT \
					or _ranged_slot() >= 0 and f.arrows > 0
		Mode.LOOT:
			return _loot_gap < LOOT_DISMOUNT
	return false


func _decide(sim: MatchSim, nav: NavGrid) -> void:
	var pos := _flat(f.pos)
	_goal_y = NAN
	_shed_instrument()
	team.update(sim, f)
	var boss: RefCounted = director.get_ref()
	tactics.update(sim, boss.brains)
	if (sim.revival.active.has(f.id) or f.channel >= 0.0) and not _pressed(pos):
		mode = Mode.HEAL # immobile jusqu'au bout du rituel ou de la prière
		_enemy = null
		_move = Move.NONE
		return
	_check_stuck(sim, nav, pos)
	raid.update(sim, f, _skill, team.leader == null and _armed(), _safe_radius(sim, pos),
			in_combat())
	_look(sim, pos)
	var gap := pos.distance_to(_flat(_enemy.pos)) if _enemy != null else INF
	if _enemy != null:
		_last_threat = _flat(_enemy.pos)
		tactics.saw_threat(sim)
		if nav.decks.raised(_enemy.pos):
			_high_at = _enemy.pos
			_high_time = sim.time
		else:
			_high_time = -INF
		tracker.saw(sim, _enemy)

	# Perché sur la montagne du dragon sans plus rien à y faire : redescendre d'abord.
	if dragon.descend(sim, self):
		return

	# 1. La brume, en partant assez tôt.
	var safe := team.safe_radius(sim, _safe_radius(sim, pos))
	if pos.length() > safe:
		if _enemy != null and gap < 8.0:
			_fight(sim, nav, pos, gap)
			return
		mode = Mode.MIST
		_run = true
		_go_center(sim, nav, pos)
		return

	# 2. Soin et fuite.
	if f.heal_left > 0.0 and gap >= SAFE_GAP:
		tactics.low = sim.ground.in_cover(f.pos, true)
		mode = Mode.HEAL
		_move = Move.NONE
		return
	var heal_under := Survival.HEAL_UNDER if _enemy == null and _careful_heal(sim) else HEAL_UNDER
	if f.hp < heal_under and Rules.bag_count(f.supplies) > 0 and gap >= SAFE_GAP:
		if tactics.heal_in_cover(sim, self, nav, pos, _last_threat, safe):
			return
		mode = Mode.HEAL
		_move = Move.NONE
		f.intent.heal = true
		return
	# Fuir sous 25 PV avec un soin ; en début de partie, rompre le combat plus
	# tôt, même sans bandage.
	var early := sim.gate_time < 0.0 and sim.time < BOLD_AFTER
	if _enemy != null and not tactics.at_bay(sim) and ((Rules.bag_count(f.supplies) > 0
			and (f.hp < FLEE_UNDER or (f.hp < HEAL_UNDER and sim.time < _flee_until)))
			or (early and f.hp < EARLY_FLEE) or _losing(sim)
			or tactics.wants_out(sim, self, nav, pos, gap, _enemy, safe)):
		_flee(sim, nav, pos, _flat(_enemy.pos))
		return

	# La garnison du château : pas en état, on l'évite.
	# De la salle du trône on ressort toujours : sa garnison ne suit pas au-dehors.
	if _enemy != null and _shuns(_enemy) and (gap > BOSS_CORNERED
			or (_enemy.kind != "" and _enemy.stats.has("domain"))):
		_flee(sim, nav, pos, _flat(_enemy.pos))
		return

	# Perdu de vue en lui tournant le dos : on finit de fuir, sinon on revenait le voir.
	if _enemy == null and mode == Mode.FLEE and sim.time < _flee_until \
			and sim.being(_fled).alive and _run_off(sim, nav, pos, _last_threat):
		return

	# 3. Le combat.
	if _enemy != null and sim.time >= sim.truce - 1.0 and not team.strayed(sim, f):
		if tactics.lie_in_wait(sim, self, nav, pos, gap, _enemy, safe) \
				or tactics.wait_for_mates(sim, self, nav, pos, gap, _enemy):
			return
		_fight(sim, nav, pos, gap)
		return

	# Échappé, encore mal en point : il se fait oublier.
	if _enemy == null and tactics.lie_low(sim, self, nav, pos, _last_threat, safe):
		return

	# Touché sans voir le tireur : on va voir de son côté.
	if sim.time - f.last_hurt_time < 4.0 and f.last_hurt_by > 0 and _armed():
		var shooter: Fighter = sim.being(f.last_hurt_by)
		if shooter.alive and pos.distance_to(_flat(shooter.pos)) < 90.0 and team.accepts(f, shooter):
			mode = Mode.HUNT
			_run = true
			_goal_y = shooter.pos.y
			if _approach(nav, pos, _flat(shooter.pos)):
				return

	# Monté puis perdu de vue : on va le chercher là-haut.
	if _enemy == null and sim.time - _high_time < CHASE_MEMORY and _armed() \
			and f.pos.distance_to(_high_at) > 3.0:
		mode = Mode.HUNT
		_run = true
		_goal_y = _high_at.y
		if _approach(nav, pos, _flat(_high_at)):
			return
		_goal_y = NAN

	# Des traces fraîches : un ennemi perdu de vue, ou du sang.
	if _enemy == null and team.leader == null and _armed() \
			and _ignored.get(-tracker.prey, 0.0) <= sim.time and tracker.follow(sim, self, nav, pos, safe):
		return

	# Un soin à donner au meneur blessé.
	if team.give(sim, self, nav, pos):
		return

	# Un repère posé par un coéquipier : on s'y rend.
	if _enemy == null and team.go_ping(sim, self, nav, pos, safe):
		return

	# Une musique ou un combat de boss entendu : aller y voir, et s'en mêler.
	if _enemy == null:
		_listen(sim)
	if _enemy == null and sim.time < _din_until and pos.length() <= safe and _din.length() <= safe:
		if pos.distance_to(_din) < DIN_ARRIVED:
			_din_until = 0.0
		else:
			mode = Mode.HUNT
			_run = true
			if not _approach(nav, pos, _din):
				_field(_din)
			return

	# Ramener un allié, ou troubler le rituel d'un autre.
	if _enemy == null and (_revive(sim, nav, pos, safe) or _disturb(sim, nav, pos, safe)):
		return

	# La quête du Dragon de brume.
	if _enemy == null and dragon.go(sim, self, nav, pos, safe):
		return

	# Une expédition contre un mini-boss : elle passe avant le butin du chemin.
	if raid.go(sim, self, nav, pos):
		return

	# 4. Le butin utile.
	if _pick_loot(sim, nav, pos, safe):
		return

	# Un coffre à fouiller, une fois le sol ramassé.
	if _find_chest(sim, nav, pos, safe):
		return

	# Un autel voisin, s'il n'a pas encore de pouvoir.
	if _enemy == null and powers.seek(sim, self, nav, pos, safe):
		mode = Mode.LOOT
		return

	# En équipe, on reste avec le meneur plutôt que d'aller de son côté.
	if team.leader != null:
		team.follow(sim, self, nav, pos, safe)
		return

	# 5. Le marchand voisin.
	if _find_trade(sim, nav, pos):
		return

	# 6. Voyager.
	_travel(sim, nav, pos, safe)
	team.wait(sim, self)


## Au début, sans protection : on passe son chemin tant qu'on n'est pas attaqué.
func _keeps_clear(sim: MatchSim, other: Fighter, gap: float) -> bool:
	return survival.keeps("calm") and other.kind == "" and sim.time < Survival.CALM_SECONDS \
			and sim.alive_count > Survival.CROWD and other.weapons[other.active_slot] != "" \
			and gap > Survival.CALM_GAP and f.armor + f.shield == 0 \
			and not (other.id == f.last_hurt_by and sim.time - f.last_hurt_time < CHASE_FORGET) \
			and not sim.loot_near(f.pos, LOOT_REACH).is_empty()


## En train de perdre un duel : on le rompt, pour un moment.
func _losing(sim: MatchSim) -> bool:
	if sim.time < _break_off_until:
		return true
	if not survival.keeps("break") or sim.time >= BOLD_AFTER or sim.alive_count <= Survival.CROWD \
			or _enemy.kind != "" \
			or sim.time < _break_off_until + Survival.BREAK_AGAIN \
			or f.hp >= Survival.BREAK_HP or _enemy.hp - f.hp < Survival.BREAK_BEHIND:
		return false
	_break_off_until = sim.time + Survival.BREAK_SECONDS
	return true


func _pressed(pos: Vector2) -> bool:
	return _enemy != null and pos.distance_to(_flat(_enemy.pos)) < ReviveRules.BOT_GUARD


## Le meneur bot a les jetons et un allié à terre : à l'église la plus proche.
func _revive(sim: MatchSim, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	if sim.team_size <= 1 or team.leader != null or f.mount != null or sim.revival.closed(sim) \
			or sim.revival.fallen(sim, f) == null or sim.revival.souls(sim, f) < ReviveRules.SOULS:
		return false
	var altar := Vector2.INF
	for church: Dictionary in sim.data.churches:
		var at: Vector2 = church.altar
		if at.length() <= safe and pos.distance_to(at) < minf(ReviveRules.BOT_REACH,
				pos.distance_to(altar)):
			altar = at
	if altar == Vector2.INF:
		return false
	mode = Mode.HUNT
	if sim.revival.state(sim, f) == "ready" and pos.distance_to(altar) < ReviveRules.REACH - 1.5:
		halt()
		f.intent.pickup = Rules.PICK_NEAREST
		return true
	_run = true
	if not _approach(nav, pos, altar):
		_field(altar)
	return true


## Un rituel adverse tout proche : on y va (la colonne de lumière se voit).
func _disturb(sim: MatchSim, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	if not _armed() or sim.time < sim.truce:
		return false
	for id: int in sim.revival.active:
		var other: Fighter = sim.fighters[id - 1]
		var at := _flat(other.pos)
		if Fighter.allied(f, other) or at.length() > safe or not team.accepts(f, other) \
				or pos.distance_to(at) > ReviveRules.BOT_HUNT:
			continue
		mode = Mode.HUNT
		_run = true
		_goal_y = other.pos.y
		if _approach(nav, pos, at):
			return true
		_goal_y = NAN
	return false


## Rayon à l'intérieur duquel il est prudent d'être maintenant : celui que la
## brume aura le temps qu'il faut pour le rejoindre, marge comprise.
func _safe_radius(sim: MatchSim, pos: Vector2) -> float:
	var lead := clampf((pos.length() - float(sim.mist.next_radius))
			/ (RUN_PACE * Rules.hurt_pace(f.hp)) + 20.0, 20.0, 220.0)
	var future: Dictionary = Rules.mist_at(sim.time + lead, sim.gate_time, sim.data.settings)
	var radius: float = minf(future.radius, sim.mist.radius)
	return maxf(radius - MIST_MARGIN, minf(SAFE_FLOOR, radius - MIST_EDGE))


func _armed() -> bool:
	for w in f.weapons:
		if w != "" and not Rules.is_weaponless(w) and (Rules.WEAPONS[w].speed == 0.0 or f.arrows > 0):
			return true
	return false


func _shuns(other: Fighter) -> bool:
	if other.kind == "" or dragon.hunting(other):
		return false
	if other.stats.get("outlaw", false):
		return _frail()
	if other.stats.has("domain"):
		return not _fit_for_lord()
	if other.stats.temper == "guard" and survival.keeps("guards"):
		return true # ils ne suivent pas loin
	return other.stats.has("moves") and (f.hp < raid.floor_hp(other) or f.armor < LairRaid.ARMOR
			or not _armed())



## En état d'affronter le seigneur et sa garde.
func _fit_for_lord() -> bool:
	return f.hp >= BOSS_HP and f.armor >= BOSS_ARMOR and _armed()


## La garnison tient-elle encore la salle du trône ?
static func _hall_held(sim: MatchSim) -> bool:
	for c in sim.population.casters:
		if c.alive and c.stats.has("domain"):
			return true
	return false


## Ce point est dans la salle tenue, et l'on n'est pas de taille à y entrer.
func _barred(sim: MatchSim, p: Vector2) -> bool:
	return ThroneHall.inside(p.x, p.y) and not _fit_for_lord() and _hall_held(sim)


## Trop faible pour des bandits : blessé, désarmé, ou mal protégé.
func _frail() -> bool:
	return f.hp < CAMP_HP or f.armor + f.shield < CAMP_GEAR or not _armed()


## Un luth en bandoulière (repris à un joueur parti) : il encombre une case d'arme, on le pose.
func _shed_instrument() -> void:
	for i in 2:
		if Rules.is_weaponless(f.weapons[i]):
			f.intent.drop = i


## Quelqu'un joue de la musique pas loin : elle le trahit, on va voir comme pour un combat.
func _listen(sim: MatchSim) -> void:
	if team.leader != null or not _armed() or sim.time < sim.truce:
		return
	var best := Rules.MUSIC_BOT_HEARING
	for other in sim.fighters_near(f.pos, Rules.MUSIC_BOT_HEARING):
		var gap := f.pos.distance_to(other.pos)
		if other != f and other.tune >= 0 and gap < best and not Fighter.allied(f, other):
			best = gap
			_din = _flat(other.pos)
			_din_until = sim.time + DIN_SECONDS


## Choisit l'ennemi visible le plus proche (l'ancien garde un avantage).
func _look(sim: MatchSim, pos: Vector2) -> void:
	var reach := UNARMED_SIGHT
	if _armed():
		# Prudents au début, pour que la partie dure : ils ne cherchent querelle de
		# loin qu'au fil du temps, à la fin, ou quand on les frappe.
		reach = lerpf(CALM_SIGHT, SIGHT, clampf((sim.time - 60.0) / BOLD_AFTER, 0.0, 1.0))
		if sim.gate_time >= 0.0:
			reach = SIGHT
	reach = maxf(reach * Weather.sight(sim.sky), UNARMED_SIGHT)
	if sim.time - f.last_hurt_time < 6.0:
		# Frappé : on riposte, sans pour autant voir toute la mêlée.
		reach = maxf(reach, 30.0)
	var near := sim.fighters_near(f.pos, reach)
	for c in sim.population.near(f.pos, SIGHT):
		# De dehors, rien n'atteint la garnison : inutile de la viser par la porte.
		if c.stats.has("domain") and not ThroneHall.inside(pos.x, pos.y):
			continue
		# Une créature n'est un ennemi que si elle attaque, ou si elle va le faire.
		if c.foe == f.id or (team.leader != null and c.foe == team.leader.id) \
				or (c.stats.temper == "hunter" and c.pos.distance_to(f.pos) < BEAST_SIGHT) \
				or (c.stats.has("moves") and c.foe != 0 and c.pos.distance_to(f.pos) < LAIR_SIGHT
				and not _shuns(c)):
			near.append(c)
	var quarry := raid.quarry(sim, f)
	if quarry != null and not quarry in near:
		near.append(quarry)
	var found: Fighter = null
	var best := INF
	var eye := f.pos + Vector3.UP * Rules.SHOT_HEIGHT
	for other in near:
		if other == f or not other.alive or Fighter.allied(f, other) or raid.friend(f, other) or dragon.friend(f, other):
			continue
		var score := pos.distance_to(_flat(other.pos))
		if other == _enemy:
			score *= 0.7
		if other.id == f.last_hurt_by:
			score *= 0.6
		if sim.revival.active.has(other.id):
			score *= 0.5
		score *= tactics.favours(other)
		if score >= best or _ignored.get(-other.id, 0.0) > sim.time or _gave_up(sim, other):
			continue
		var gap := pos.distance_to(_flat(other.pos))
		if other.crouched and other != _enemy and gap > reach * sim.sight_factor(other):
			continue
		if _overlooks(sim, other, gap) or not team.accepts(f, other) or _keeps_clear(sim, other, gap):
			continue
		if not sim.ground.line_clear(eye, other.pos + Vector3.UP * Rules.SHOT_HEIGHT):
			continue
		best = score
		found = other
	# Venir en aide passe avant le reste.
	var help := team.assist(sim, f)
	if help != null and _ignored.get(-help.id, 0.0) <= sim.time and not _gave_up(sim, help) \
			and not _overlooks(sim, help, pos.distance_to(_flat(help.pos))):
		found = help
	var told := false
	if found == null and sim.time >= sim.truce and _armed():
		help = tactics.called(pos)
		if help != null and team.accepts(f, help) and _ignored.get(-help.id, 0.0) <= sim.time \
				and not _gave_up(sim, help):
			found = help
			told = true
	_told = told
	if found != _enemy:
		_enemy = found
		_spotted = maxf(sim.time, sim.truce)
		_engaged = -1.0
	_enemy_seen = found != null


## Ne remarque pas quelqu'un de caché (buisson, hautes herbes, cultures) ou derrière un champ.
func _overlooks(sim: MatchSim, other: Fighter, dist: float) -> bool:
	return dist > (HIDDEN_TRACK if other == _enemy else HIDDEN_SIGHT) \
			and sim.unseen_from(f.pos + Vector3.UP * (Rules.SHOT_HEIGHT + f.lift), other)


func _ranged_slot() -> int:
	for i in 2:
		var w: String = f.weapons[i]
		if w != "" and Rules.WEAPONS[w].speed > 0.0:
			return i
	return -1


func _melee_slot() -> int:
	var best := -1
	for i in 2:
		var w: String = f.weapons[i]
		if (w == "" or Rules.WEAPONS[w].speed == 0.0) and not Rules.is_weaponless(w) \
				and (best < 0 or Rules.weapon_value(w) > Rules.weapon_value(f.weapons[best])):
			best = i
	return best


func _fight(sim: MatchSim, nav: NavGrid, pos: Vector2, gap: float) -> void:
	mode = Mode.FIGHT
	_goal_y = _enemy.pos.y
	var target := _flat(_enemy.pos)
	var ranged := _ranged_slot()
	var melee := _melee_slot()
	var slot := f.active_slot
	# Un échange coûte 0,3 s : on ne change pas au moindre pas.
	var far := 7.0 if f.active_slot == ranged else 9.0
	var lair_boss: bool = _enemy.kind != "" and _enemy.stats.has("moves")
	if ranged >= 0 and f.arrows > 0 and (melee < 0 or f.weapons[melee] == ""
			or (gap > far and sim.time >= _melee_until and not lair_boss and not tactics.pouncing(sim))):
		slot = ranged
	elif melee >= 0:
		slot = melee
	if slot != f.active_slot:
		f.intent.slot = slot
	_aim_noise = Vector2(sim.rng.randfn(0.0, 0.6), sim.rng.randfn(0.0, 0.6)).limit_length(1.0) * _error
	_aim_head = sim.rng.randf() < float(_level.head) * (0.5 + _skill)
	_aim_drop = clampf(sim.rng.randfn(1.0,
			lerpf(DROP_ERROR_WEAK, DROP_ERROR_SKILLED, _skill) * float(_level.drop)),
			DROP_GUESS_MIN, DROP_GUESS_MAX)
	if sim.rng.randf() < 0.12:
		_strafe = -_strafe

	var weapon: String = f.weapons[slot] if f.weapons[slot] != "" else "fists"
	var stats: Dictionary = Rules.WEAPONS[weapon]
	_run = true
	_watch_duel(sim, gap)
	if stats.speed > 0.0 and f.arrows > 0:
		var away := (pos - target).normalized()
		var spare := f.arrows <= ARROWS_SPARE and (melee < 0 or f.weapons[melee] == "")
		# Rien ne touche, ou le relief barre la ligne : on change de place en s'approchant.
		if _enemy.id != _mark_id or _enemy.hp < _mark_hp or f.arrows > _mark_arrows:
			_mark_id = _enemy.id
			_mark_arrows = f.arrows
		_mark_hp = _enemy.hp
		var dry := _mark_arrows - f.arrows >= DRY_SHOTS
		if gap > (SURE_SHOT if spare or dry else 45.0) or not _clear_shot(sim, nav, pos):
			_approach(nav, pos, target)
		else:
			var side := away.orthogonal() * _strafe
			var dir := side if gap > 14.0 else (away + side * 0.5).normalized()
			# Un pas de côté ne doit pas cacher la cible.
			if not nav.straight_clear(pos, pos + dir * 5.0) \
					or not _clear_shot(sim, nav, pos + dir * 5.0):
				_strafe = -_strafe
				dir = -side
			if nav.straight_clear(pos, pos + dir * 5.0) and _clear_shot(sim, nav, pos + dir * 5.0):
				_direct(pos + dir * 5.0)
			else:
				_move = Move.NONE
			_run = gap < 14.0
		return
	var reckless := sim.time < _reckless_until
	var opening := _exposed(_enemy)
	if not reckless and not opening and gap < 8.0:
		var away := target.direction_to(pos)
		if _winded or sim.time < _break_until:
			# Reculer au pas : courir retarde le retour de l'endurance.
			_run = not _winded
			if gap < 4.5:
				_step(sim, nav, pos, [away, away.rotated(0.9 * _strafe), away.rotated(-0.9 * _strafe)])
			else:
				_move = Move.NONE
			return
		if _enemy.guard and not Rules.WEAPONS[weapon].get("breaker", false) and gap < 4.0:
			if sim.time >= _wary_until:
				_wary_until = sim.time + 0.8
				_circle = sim.rng.randf() < 0.5
			if _circle:
				_run = false
				var side := away.orthogonal() * _strafe
				_step(sim, nav, pos, [side, -side])
				return
	if gap - _bulk() <= float(stats.range) * 0.8 and absf(_enemy.pos.y - f.pos.y) < Rules.MELEE_HEIGHT:
		if raid.masks(sim, f, _enemy):
			# Un compagnon devant : on le contourne.
			var side := target.direction_to(pos).orthogonal() * _strafe
			_step(sim, nav, pos, [side, -side])
			return
		_move = Move.NONE
		return
	var way := tactics.way_in(sim, nav, pos, target, gap, _enemy, _skill)
	if way != target and _approach(nav, pos, way):
		return
	if not _approach(nav, pos, team.around(sim, f, nav, target)):
		# Impossible à atteindre : on l'oublie un moment.
		_ignored[-_enemy.id] = sim.time + 8.0
		_enemy = null
		_move = Move.NONE


## La cible serait-elle en vue depuis ce point ?
func _clear_shot(sim: MatchSim, nav: NavGrid, at: Vector2) -> bool:
	var from := f.pos if at == _flat(f.pos) else _spot_at(nav, at, NAN)
	return sim.ground.line_clear(from + Vector3.UP * (Rules.SHOT_HEIGHT + f.lift),
			_enemy.pos + Vector3.UP * Rules.SHOT_HEIGHT)


## Un boss est large : on le touche de plus loin.
func _bulk() -> float:
	return _enemy.girth if _enemy.kind != "" and _enemy.stats.get("boss", false) else 0.0


## Ne peut pas répondre : il vacille, ou il a les mains prises par un soin.
static func _exposed(other: Fighter) -> bool:
	return other.stagger_left > 0.0 or other.heal_left > 0.0 or other.charge >= 0.0


## Un pas de côté ou en arrière : la première direction libre.
func _step(_sim: MatchSim, nav: NavGrid, pos: Vector2, directions: Array) -> void:
	for dir: Vector2 in directions:
		if nav.straight_clear(pos, pos + dir * 3.0):
			_direct(pos + dir * 3.0)
			return
	_move = Move.NONE


## Marche vers un point proche. Faux s'il n'y a pas de chemin court.
func _approach(nav: NavGrid, pos: Vector2, target: Vector2) -> bool:
	var way := nav.decks.route(f.pos, _spot_at(nav, target, _goal_y))
	if way.has("step"): # monter ou descendre : la grille n'y connaît rien
		_climb_goal = _spot_at(nav, target, _goal_y)
		_move = Move.CLIMB
		return true
	if way.has("to"):
		target = way.to
		if pos.distance_to(target) > CLIMB_FAR:
			_field(target)
			return true
	if nav.straight_clear(pos, target):
		_direct(target)
		return true
	if _move == Move.PATH and _path_goal.distance_to(target) < 6.0 and _path_at < _path.size():
		return true
	var boss: RefCounted = director.get_ref()
	if boss.paths_left <= 0:
		return true
	boss.paths_left -= 1
	var found := nav.path(pos, target)
	if found.is_empty():
		return false
	_path = found
	_path_at = 0
	_path_goal = target
	_move = Move.PATH
	return true


static func _spot_at(nav: NavGrid, target: Vector2, y: float) -> Vector3:
	return Vector3(target.x, nav.data.height_at(target.x, target.y) if is_nan(y) else y, target.y)


func _direct(target: Vector2) -> void:
	_move = Move.DIRECT
	_goal = target


func _field(target: Vector2) -> void:
	_move = Move.FIELD
	_to_gates = false
	_goal = target


## Vers le centre : la cour une fois les portes ouvertes, sinon les portes.
func _go_center(sim: MatchSim, nav: NavGrid, pos: Vector2) -> void:
	if _detouring(sim):
		return
	if nav.gates_open:
		# Tant que la brume laisse la cour, qui n'est pas de taille n'entre pas dans la salle.
		if float(sim.mist.radius) > float(Catalog.CASTLE.press_radius) and _barred(sim, Vector2.ZERO):
			var side := roundi(pos.angle() / (PI * 0.5))
			_field(Vector2(NavGrid.COURT, 0).rotated(side * PI * 0.5))
			return
		_field(Vector2.ZERO)
		# Dans la cour, la brume presse : droit vers le milieu.
		if maxf(absf(pos.x), absf(pos.y)) < 45.0 and nav.straight_clear(pos, pos * 0.7):
			_direct(pos * 0.7)
	else:
		_move = Move.FIELD
		_to_gates = true


func _flee(sim: MatchSim, nav: NavGrid, pos: Vector2, threat: Vector2) -> void:
	mode = Mode.FLEE
	_run = true
	if _enemy != null:
		_fled = _enemy.id
	# On renonce au village d'où vient la menace : y retourner ferait un va-et-vient.
	if _village >= 0:
		var v: Dictionary = sim.data.villages[_village]
		if threat.distance_to(v.pos) < float(v.radius) + THREAT_MARGIN:
			_visited[_village] = true
			_village = -1
	if sim.time >= _flee_until:
		_flee_until = sim.time + 6.0
		if pos.distance_to(threat) < 6.0 and f.stamina >= Rules.ROLL_COST \
				and sim.rng.randf() < FLEE_ROLL:
			_roll_away(sim, nav, threat, [0.0, 0.6, -0.6])
	var away := (pos - threat).normalized()
	# Chassé de la salle du trône : on ressort par la porte, la garnison ne suit pas.
	if _enemy != null and _enemy.kind != "" and _enemy.stats.has("domain") \
			and ThroneHall.inside(pos.x, pos.y) and float(sim.mist.radius) > ThroneHall.porch().length() \
			and _approach(nav, pos, ThroneHall.porch()):
		return
	if team.leader != null:
		var to := _flat(team.leader.pos) - pos
		if to.length() > Teamwork.FOLLOW_NEAR and to.normalized().dot(away) > -0.3 \
				and nav.straight_clear(pos, pos + to.limit_length(14.0)):
			_direct(pos + to.limit_length(14.0))
			return
		# Trop loin de lui : on le rejoint plutôt que de fuir seul, sauf à travers la menace.
		if to.length() > Teamwork.FLEE_LEASH and to.normalized().dot(away) > Teamwork.FLEE_THROUGH \
				and _approach(nav, pos, pos + to):
			return
	if tactics.retreat(sim, self, nav, pos, threat):
		return
	if _run_off(sim, nav, pos, threat):
		return
	# Acculé : on se bat.
	_fight(sim, nav, pos, pos.distance_to(threat))


## S'éloigne tout droit de la menace, au besoin de biais. Faux si rien n'est libre.
func _run_off(sim: MatchSim, nav: NavGrid, pos: Vector2, threat: Vector2) -> bool:
	var away := (pos - threat).normalized()
	for turn: float in [0.0, 0.6, -0.6, 1.3, -1.3, 2.0, -2.0]:
		var target := pos + away.rotated(turn * _strafe) * 14.0
		if target.length() < float(sim.mist.radius) and nav.straight_clear(pos, target):
			_direct(target)
			return true
	return false


## Règle « heal » : en début de partie seulement, ensuite il faut se battre.
func _careful_heal(sim: MatchSim) -> bool:
	return survival.keeps("heal") and sim.time < BOLD_AFTER


## Intérêt d'un objet, 0 s'il est inutile.
func _worth(item: Dictionary) -> float:
	if item.kind == "wings": # les bots ne planent pas
		return 0.0
	if item.kind == "soul":
		return ReviveRules.SOUL_WORTH
	if Rules.CONSUMABLES.has(item.kind):
		if Rules.bag_room(f.supplies, item.kind) > 0:
			if _careful_heal(director.get_ref().sim) and Rules.bag_count(f.supplies) == 0:
				return Survival.SEEK_WORTH
			return 2.5 if Rules.bag_count(f.supplies) < 2 else 1.0
		return 1.0 if _spare_supply(item.kind) >= 0 else 0.0
	match item.kind:
		"armor":
			return 3.0 * (int(item.amount) - f.armor) if int(item.amount) > f.armor else 0.0
		"shield":
			var gain := int(item.amount) - f.shield
			if gain <= 0:
				return 0.0
			for w in f.weapons:
				if w != "" and Rules.WEAPONS[w].hands == 1:
					return 3.0 * gain
			return 1.0 * gain
		"boots":
			return 2.0 * maxi(int(item.amount) - f.boots, 0)
		"arrows":
			return 2.0 if _ranged_slot() >= 0 and f.arrows < 25 else 0.0
		"weapon":
			var slot := _slot_for(item.item)
			if slot < 0:
				return 0.0
			var gain: float = Rules.weapon_value(item.item) - Rules.weapon_value(f.weapons[slot])
			var ranged: bool = Rules.WEAPONS[item.item].speed > 0.0
			# Manque-t-on d'une arme de cette sorte ?
			var lacking := true
			for w in f.weapons:
				if w != "" and (Rules.WEAPONS[w].speed > 0.0) == ranged:
					lacking = false
			if f.weapons[0] == "" and f.weapons[1] == "":
				return 12.0
			return maxf(gain, 2.0) if lacking else maxf(gain, 0.0)
	return 0.0


## Sac plein : objet (numéro à jeter) plus faible que ce soin, -1 s'il n'y en a pas
## ou si cette sorte est déjà au maximum.
func _spare_supply(kind: String) -> int:
	if f.supplies.get(kind, 0) >= int(Rules.CONSUMABLES[kind].stack):
		return -1
	var found := -1
	var weakest: float = Rules.CONSUMABLES[kind].heal
	var keys := Rules.CONSUMABLES.keys()
	for k in keys.size():
		if f.supplies.get(keys[k], 0) > 0 and float(Rules.CONSUMABLES[keys[k]].heal) < weakest:
			weakest = Rules.CONSUMABLES[keys[k]].heal
			found = 2 + k
	return found


## Case d'arme qu'occupera l'objet : une de tir et une de mêlée au mieux.
## -1 si l'on n'en veut pas.
func _slot_for(weapon: String) -> int:
	if Rules.is_instrument(weapon): # un bot ne fait pas de musique
		return -1
	var ranged: bool = Rules.WEAPONS[weapon].speed > 0.0
	var same := -1
	var empty := -1
	for i in 2:
		var w: String = f.weapons[i]
		if w == "":
			empty = i
		elif (Rules.WEAPONS[w].speed > 0.0) == ranged:
			if same < 0 or Rules.weapon_value(w) < Rules.weapon_value(f.weapons[same]):
				same = i
	if same >= 0 and Rules.weapon_value(weapon) <= Rules.weapon_value(f.weapons[same]):
		return -1
	if empty >= 0:
		return empty
	if same >= 0:
		return same
	# Deux armes de l'autre sorte : on lâche la moins bonne.
	return 0 if Rules.weapon_value(f.weapons[0]) <= Rules.weapon_value(f.weapons[1]) else 1


## « safe » : rien au-delà, sinon la brume en ferait revenir et l'on tournerait en rond.
func _pick_loot(sim: MatchSim, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	var item: Dictionary = sim.loot.get(_loot, {})
	if not item.is_empty() and (_worth(item) <= 0.0 or _ignored.get(_loot, 0.0) > sim.time
			or not team.may_take(item) or _flat(item.pos).length() > safe):
		item = {}
	if not item.is_empty() and sim.time - _loot_since > 15.0:
		_ignored[_loot] = sim.time + 60.0
		item = {}
	if item.is_empty():
		_loot = -1
		var best := 0.0
		var reach := Survival.SEEK_REACH if _careful_heal(sim) \
				and Rules.bag_count(f.supplies) == 0 else LOOT_REACH
		for candidate in sim.loot_near(f.pos, reach):
			if _ignored.get(candidate.id, 0.0) > sim.time or not team.may_take(candidate):
				continue
			var p := _flat(candidate.pos)
			if p.length() > safe or _barred(sim, p) \
					or (_frail() and sim.population.outlaws_near(p, CAMP_DANGER)):
				continue
			var score := _worth(candidate) / (pos.distance_to(p) + 6.0)
			if score > best:
				best = score
				item = candidate
		if item.is_empty():
			return false
		_loot = item.id
		_loot_since = sim.time
		_move = Move.NONE
	mode = Mode.LOOT
	_run = true
	var target := _flat(item.pos)
	_goal_y = item.pos.y
	_loot_gap = pos.distance_to(target)
	if _loot_gap <= Rules.PICKUP_RANGE - 0.3 and absf(item.pos.y - f.pos.y) < Rules.MELEE_HEIGHT:
		_move = Move.NONE
		if item.kind == "weapon":
			var slot := _slot_for(item.item)
			# Mains pleines : d'abord prendre en main l'arme à lâcher.
			if f.weapons[0] != "" and f.weapons[1] != "" and slot != f.active_slot:
				f.intent.slot = slot
				return true
		if item.owner >= 0 and (_skill >= BOLD_THIEF or survival.keeps("guards")) and not f.wanted \
				and sim.population.theft_seen(f):
			_ignored[_loot] = sim.time + 12.0 # on le voit : il reviendra plus tard
			_loot = -1
			return false
		if Rules.CONSUMABLES.has(item.kind) and Rules.bag_room(f.supplies, item.kind) == 0:
			f.intent.drop = _spare_supply(item.kind)
		f.intent.pickup = _loot
		return true
	if not _approach(nav, pos, target):
		_ignored[_loot] = sim.time + 90.0
		_loot = -1
		return false
	return true


func _travel(sim: MatchSim, nav: NavGrid, pos: Vector2, safe: float) -> void:
	_run = true
	mode = Mode.TRAVEL
	if _detouring(sim):
		return
	if nav.gates_open:
		if _hunt(sim, nav, pos, 80.0, safe):
			return
		# Les mieux armés vont défier le seigneur.
		if _skill >= BOSS_SKILL and _fit_for_lord() and _hall_held(sim) \
				and pos.length() < 70.0 and not ThroneHall.inside(pos.x, pos.y, 4.0):
			if not _approach(nav, pos, ThroneHall.threshold()):
				_field(Vector2.ZERO)
			return
		var court := Vector2(0, NavGrid.COURT).rotated(_patrol % 4 * PI * 0.5)
		if maxf(absf(pos.x), absf(pos.y)) >= 50.0:
			_field(court)
			return
		# Ronde autour du donjon, pour trouver les autres.
		if pos.distance_to(court) < 8.0:
			_patrol = (_patrol + 1) % 8
		elif not _approach(nav, pos, court):
			_field(court)
		return

	var villages := sim.data.villages
	if _village >= 0:
		var v: Dictionary = villages[_village]
		var centre: Vector2 = v.pos
		if _village_since < 0.0 and pos.distance_to(centre) < float(v.radius) * 0.6:
			_village_since = sim.time
		if pos.distance_to(centre) < 7.0 or centre.length() > safe \
				or (_village_since >= 0.0 and sim.time - _village_since > VILLAGE_STAY):
			_visited[_village] = true
			_village = -1
	if _village < 0 and _visited.size() < 4:
		var best := INF
		for i in villages.size():
			var centre: Vector2 = villages[i].pos
			var dist := pos.distance_to(centre)
			if not _visited.has(i) and dist < best and centre.length() < safe - 40.0:
				best = dist
				_village = i
				_village_since = -1.0
	var equipped := _armed() and f.hp > 60.0
	if equipped and (sim.time > 480.0 or (_village < 0 and sim.time > 240.0)) \
			and _hunt(sim, nav, pos, HUNT_REACH, safe):
		return
	if _find_horse(sim, nav, pos):
		return
	if _village >= 0:
		var centre: Vector2 = villages[_village].pos
		if pos.distance_to(centre) < 30.0 and _approach(nav, pos, centre):
			return
		_field(centre)
		return
	# Plus de village : ronde autour de l'enceinte, côté après côté.
	if pos.length() < 130.0:
		var front := _ring_point(_patrol)
		if pos.distance_to(front) > 90.0:
			_patrol = posmod(roundi(pos.angle() / (PI * 0.25)), 8)
			front = _ring_point(_patrol)
		if pos.distance_to(front) < 10.0:
			_patrol = (_patrol + 1) % 8
			front = _ring_point(_patrol)
		if _approach(nav, pos, front):
			return
		_patrol = (_patrol + 1) % 8
	_move = Move.FIELD
	_to_gates = true


## Ouvre un coffre proche : ce qui en tombe se ramasse ensuite comme le reste.
func _find_chest(sim: MatchSim, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	if f.mount != null and pos.length() > safe:
		return false
	var chest: Dictionary = sim.chests.list[_chest] if _chest >= 0 else {}
	if not chest.is_empty() and (chest.open or _ignored_chests.get(_chest, 0.0) > sim.time
			or not team.may_open(chest) or not chest.get("owner", 0) in [0, f.id]
			or (chest.stand as Vector2).length() > safe):
		chest = {}
	if sim.time - _chest_last > CHEST_PAUSE:
		_chest_since = sim.time
	_chest_last = sim.time
	if not chest.is_empty() and sim.time - _chest_since > CHEST_PATIENCE:
		_ignored_chests[_chest] = sim.time + 60.0
		chest = {}
	if chest.is_empty():
		_chest = -1
		var best := CHEST_SIGHT
		for other in sim.chests.list:
			var gap := pos.distance_to(other.stand)
			if gap < best and not other.open and _ignored_chests.get(other.id, 0.0) <= sim.time \
					and absf(other.pos.y - f.pos.y) < 4.0 and team.may_open(other) \
					and other.get("owner", 0) in [0, f.id] \
					and (other.stand as Vector2).length() < safe \
					and not (_frail() and sim.population.outlaws_near(other.stand, CAMP_DANGER)):
				best = gap
				chest = other
		if chest.is_empty():
			return false
		_chest = chest.id
		_chest_since = sim.time
		_move = Move.NONE
	mode = Mode.LOOT
	_run = true
	_loot_gap = pos.distance_to(chest.stand)
	if sim.chests.available(sim, f).get("id", -1) == chest.id:
		_move = Move.NONE
		if chest.village >= 0 and (_skill >= BOLD_THIEF or survival.keeps("guards")) and not f.wanted \
				and sim.population.seen(f, Catalog.WITNESS_SIGHT):
			_ignored_chests[_chest] = sim.time + 12.0 # on le voit : il reviendra plus tard
			_chest = -1
			return false
		f.intent.open = chest.id
		return true
	_goal_y = chest.floor # un coffre peut être à l'étage
	if (_loot_gap < 0.3 and absf(f.pos.y - chest.floor) < 1.0) or not _approach(nav, pos, chest.stand):
		_ignored_chests[_chest] = sim.time + 90.0
		_chest = -1
		return false
	return true


## Troque ce qu'il a en trop contre mieux. Jamais son arme, qu'il préfère garder.
func _find_trade(sim: MatchSim, nav: NavGrid, pos: Vector2) -> bool:
	if f.wanted or f.mount != null:
		return false
	for c in sim.population.near(f.pos, TRADE_SIGHT):
		if c.deals.is_empty() or _ignored.get(-c.id, 0.0) > sim.time:
			continue
		for k: int in c.deals.size():
			var deal: Dictionary = c.deals[k]
			if deal.give[0] == "weapon" or not _gains(deal):
				continue
			mode = Mode.LOOT
			_run = false
			_loot_gap = pos.distance_to(_flat(c.pos))
			if _loot_gap <= Trading.REACH - 0.5:
				if Trading.partner(sim, f) != c: # un autre, plus près, traite à sa place
					_ignored[-c.id] = sim.time + 20.0
					return false
				_move = Move.NONE
				f.intent.trade = k
				f.intent.trade_with = c.id
				_ignored[-c.id] = sim.time + TRADE_AGAIN
			elif not _approach(nav, pos, _flat(c.pos)):
				_ignored[-c.id] = sim.time + 60.0
				return false
			return true
	return false


func _gains(deal: Dictionary) -> bool:
	if Trading.problem(deal, Trading.belongings(f)) != "":
		return false
	if deal.give[0] == "arrows" and _ranged_slot() >= 0:
		return false
	# Entre deux soins, le plus fort ; l'équipement vaut toujours ses soins.
	if Rules.CONSUMABLES.has(deal.get[0]) and Rules.CONSUMABLES.has(deal.give[0]):
		return float(Rules.CONSUMABLES[deal.get[0]].heal) > float(Rules.CONSUMABLES[deal.give[0]].heal)
	return _worth({"kind": deal.get[0], "item": deal.get[1], "amount": deal.get[2]}) >= TRADE_WORTH


## Va chercher une monture libre toute proche, si le trajet est long.
func _find_horse(sim: MatchSim, nav: NavGrid, pos: Vector2) -> bool:
	var goal: Vector2 = sim.data.villages[_village].pos if _village >= 0 else Vector2.ZERO
	if f.mount != null:
		_horse = 0
	if f.mount != null or pos.distance_to(goal) < HORSE_TRIP or nav.decks.raised(f.pos) \
			or not team.may_ride(sim, f):
		return false
	if _horse != 0 and sim.time - _horse_since > HORSE_PATIENCE:
		_ignored[-_horse] = sim.time + 60.0
		_horse = 0
	var found: Fighter = null
	var best := HORSE_SIGHT
	for c in sim.population.near(f.pos, HORSE_SIGHT):
		var gap := pos.distance_to(_flat(c.pos))
		if gap < best and c.rider == 0 and not Riding.stats(c.kind).is_empty() and not c.stats.has("driven") \
				and _ignored.get(-c.id, 0.0) <= sim.time:
			best = gap
			found = c
	if found == null:
		_horse = 0
		return false
	if found.id != _horse:
		_horse = found.id
		_horse_since = sim.time
	if best < Riding.REACH - 0.5:
		# Impossible de se mettre en selle d'ici (dans l'eau profonde, par exemple).
		if Riding.available(sim, f) == null:
			_ignored[-found.id] = sim.time + 60.0
			_horse = 0
			return false
		_move = Move.NONE
		f.intent.mount = true
		return true
	if not _approach(nav, pos, _flat(found.pos)):
		_ignored[-found.id] = sim.time + 60.0
		return false
	return true


## Huit points en carré autour du château fermé.
static func _ring_point(i: int) -> Vector2:
	var p := Vector2.from_angle(i * PI * 0.25)
	return (p / maxf(absf(p.x), absf(p.y)) * GATE_PATROL).round()


## Va vers le combattant le plus proche, pour ne pas attendre la brume.
func _hunt(sim: MatchSim, nav: NavGrid, pos: Vector2, reach: float, safe: float) -> bool:
	if not _armed() or f.hp <= 40.0 or sim.time < 60.0:
		return false
	var prey: Fighter = null
	var best := INF
	for other in sim.fighters_near(f.pos, reach):
		if other == f or Fighter.allied(f, other) or _ignored.get(-other.id, 0.0) > sim.time \
				or _gave_up(sim, other) or _barred(sim, _flat(other.pos)) \
				or _keeps_clear(sim, other, pos.distance_to(_flat(other.pos))):
			continue
		var dist := pos.distance_to(_flat(other.pos))
		if dist < best and _flat(other.pos).length() < safe \
				and not _overlooks(sim, other, dist):
			best = dist
			prey = other
	if prey == null or best < 3.0:
		return false
	mode = Mode.HUNT
	_goal_y = prey.pos.y
	var target := _flat(prey.pos)
	if best < 50.0 and _approach(nav, pos, target):
		return true
	# Loin : par petits bonds en ligne droite, sinon par un chemin court.
	if _approach(nav, pos, pos + pos.direction_to(target) * 30.0):
		return true
	_ignored[-prey.id] = sim.time + 20.0
	return false


## Détour choisi par _check_stuck : on le suit avant de reprendre la route, sinon la
## décision suivante le remplacerait aussitôt.
func _detouring(sim: MatchSim) -> bool:
	return _move == Move.PATH and sim.time < _detour_until and _path_at < _path.size()


## Sans progrès depuis 5 s alors qu'on veut avancer : on change de chemin.
func _check_stuck(sim: MatchSim, nav: NavGrid, pos: Vector2) -> void:
	if _move == Move.NONE or mode == Mode.FIGHT or pos.distance_to(_anchor) > STUCK_DIST:
		_anchor = pos
		_anchor_time = sim.time
		return
	if sim.time - _anchor_time < STUCK_TIME:
		return
	_anchor = pos
	_anchor_time = sim.time
	if nav.decks.raised(f.pos): # là-haut, la grille ne propose aucun détour
		_move = Move.NONE
		return
	_stuck_count += 1
	if _loot >= 0:
		_ignored[_loot] = sim.time + 60.0
		_loot = -1
	if _chest >= 0:
		_ignored_chests[_chest] = sim.time + 60.0
		_chest = -1
	if _village >= 0 and _stuck_count % 3 == 0:
		_visited[_village] = true
		_village = -1
	_path_goal = Vector2.INF
	_way = Vector2.INF
	_move = Move.NONE
	# Peu d'essais : un A* qui échoue explore ses 400 cases.
	for attempt in 3:
		var target := pos + Vector2.from_angle(sim.rng.randf() * TAU) * sim.rng.randf_range(8.0, 20.0)
		var found := nav.path(pos, target)
		# La grille ignore les obstacles minces d'un plancher : un détour qui repart dans celui
		# qui nous retient n'en est pas un.
		if found.size() > 1 and _leg_clear(sim, pos, _first_away(found, pos)):
			_path = found
			_path_at = 0
			_move = Move.PATH
			_detour_until = sim.time + 3.0
			return
	# Pris contre un obstacle : quelques pas du premier côté vraiment libre.
	var turn := sim.rng.randi_range(0, 7)
	for k in 8:
		var out := pos + Vector2.from_angle(TAU * (turn + k) / 8.0) * ESCAPE.length
		if _leg_clear(sim, pos, out):
			_path = PackedVector2Array([out])
			_path_at = 0
			_move = Move.PATH
			_detour_until = sim.time + float(ESCAPE.seconds)
			return
	# Aucune case praticable autour : droit sur la plus proche.
	var near := nav.nearest_walkable(pos)
	if near >= 0:
		_direct(sim.data.cell_pos(near))
		_detour_until = sim.time + 2.0


## Le premier point d'un chemin qui demande vraiment un pas.
static func _first_away(points: PackedVector2Array, pos: Vector2) -> Vector2:
	for p in points:
		if p.distance_to(pos) > ESCAPE.step:
			return p
	return points[-1]


## Les premiers mètres vers « to » se marchent-ils, au sol tel qu'il est ?
func _leg_clear(sim: MatchSim, from: Vector2, to: Vector2) -> bool:
	var reach := minf(from.distance_to(to), float(ESCAPE.length))
	var way := from.direction_to(to)
	var at := f.pos
	for k in range(1, ceili(reach / float(ESCAPE.step)) + 1):
		var flat := from + way * minf(k * float(ESCAPE.step), reach)
		var next := Vector3(flat.x, at.y, flat.y)
		next.y = sim.ground.walk_y(at, next)
		if not sim.ground.can_move(at, next):
			return false
		at = next
	return true


# --- Conduite ---------------------------------------------------------------

func steer(sim: MatchSim, nav: NavGrid, dt: float) -> void:
	_obstacles = sim.ground.obstacles
	var intent := f.intent
	var pos := _flat(f.pos)
	var sprint := _sprints()
	var pace := (Riding.speed(Riding.stats(f.mount.kind), sprint, false) if f.mount != null
			else (Rules.RUN_SPEED if sprint else Rules.WALK_SPEED) * Rules.boot_pace(f.boots) \
			* Rules.hurt_pace(f.hp)) * dt
	var target := pos
	match _move:
		Move.DIRECT:
			target = _goal
		Move.PATH:
			while _path_at < _path.size() and (pos.distance_to(_path[_path_at]) <= _slack(nav, pace)
					or _obstacles.hides(pos, _path[_path_at])):
				_path_at += 1
			if _path_at < _path.size():
				target = _path[_path_at]
			else:
				_move = Move.NONE
				_detour_until = 0.0
		Move.FIELD:
			var field := nav.gate_field() if _to_gates else nav.ready_field(_goal)
			# Champ pas encore prêt : vers le centre en attendant.
			if field.is_empty():
				field = nav.gate_field()
			var next := _field_step(nav, field, pos, sim)
			if next != Vector2.INF:
				target = next
	# Escaliers et remparts : les points de passage priment sur la grille.
	if _move == Move.CLIMB:
		var way := nav.decks.route(f.pos, _climb_goal)
		if way.is_empty():
			_move = Move.NONE
		else:
			target = way.get("step", way.get("to"))
	elif _move != Move.NONE and nav.decks.holds(f.pos) != "":
		var final := _goal
		if _move == Move.PATH:
			final = _path[-1]
		elif _move == Move.FIELD and _to_gates:
			final = Vector2.ZERO
		var way := nav.decks.route(f.pos, _spot_at(nav, final, NAN))
		if way.has("step"):
			target = way.step
	var to := target - pos
	var dir := Vector2.ZERO
	if to.length() > 0.05:
		dir = to.normalized() * minf(1.0, to.length() / maxf(pace, 0.01))
	intent.move_dir = Vector3(dir.x, 0, dir.y)
	var room := raid.spacing(sim, f)
	if room != Vector3.ZERO:
		intent.move_dir = (intent.move_dir + room).limit_length()
	intent.crouch = (mode == Mode.FOLLOW and team.crouches(f)) \
			or (tactics.low and (mode == Mode.HIDE or mode == Mode.HEAL))
	intent.run = sprint and not intent.crouch
	intent.attack = false
	intent.hold = sim.time < _charge_until
	if f.stamina < WINDED_UNDER:
		_winded = true
	elif f.stamina >= RESTED:
		_winded = false
	# En fuite, on tourne le dos : reculer face à l'ennemi serait trop lent.
	var turned := mode == Mode.FLEE and _enemy != null and pos.distance_to(_flat(_enemy.pos)) > 3.0
	if _enemy != null and _enemy.alive and mode != Mode.HEAL and mode != Mode.HIDE and not turned:
		_shoot(sim, dt)
	else:
		intent.lower = f.draw >= 0.0
		if mode == Mode.HIDE and _move == Move.NONE and _enemy != null: # il guette
			intent.aim = Vector3(_enemy.pos.x - pos.x, 0, _enemy.pos.z - pos.y).normalized()
		if dir != Vector2.ZERO:
			intent.aim = Vector3(dir.x, 0, dir.y).normalized()
	dragon.steer(sim, f)
	_face_charge(sim, nav)
	_defend(sim, nav)
	if _dodge.steer(sim, nav, f): # sortir d'une zone passe avant le reste
		_charge_until = -1.0
	powers.steer(sim, self, _enemy, mode == Mode.FLEE, _skill)


## Court-on ? La course coûte : on garde une réserve, sauf si sa vie en dépend.
func _sprints() -> bool:
	if f.mount != null: # le galop ne coûte rien au cavalier
		return _run
	var reserve := 0.0
	if mode == Mode.FIGHT:
		reserve = CHASE_RESERVE
	elif mode == Mode.FOLLOW:
		reserve = FOLLOW_RESERVE
	elif mode != Mode.MIST and mode != Mode.FLEE:
		reserve = TRAVEL_RESERVE
	if reserve <= 0.0 or f.stamina >= reserve + SPRINT_AGAIN:
		_saving = false
	elif f.stamina < reserve:
		_saving = true
	return _run and not _saving


## Prochain point du champ. Il est gardé jusqu'à ce qu'on l'atteigne : recalculé à
## chaque pas, deux cases voisines pouvaient se renvoyer le bot sans fin. « sim » : la partie, pour
## contourner les camps ; sans elle, le chemin nu.
func _field_step(nav: NavGrid, field: PackedInt32Array, pos: Vector2, sim: MatchSim = null) -> Vector2:
	var goal := Vector2.ZERO if _to_gates else _goal
	if _way != Vector2.INF and goal == _way_goal:
		var gap := pos.distance_to(_way)
		if gap > WAY_REACHED and gap < WAY_LOST and not _obstacles.hides(pos, _way):
			return _way
	var next := nav.follow(field, pos)
	# Dans et contre une maison, les points sont serrés : on suit pas à pas.
	var tight := next == Vector2.INF or nav.homes.touch[nav.data.index_at(pos.x, pos.y)] == 1
	if sim != null and not tight and mode != Mode.MIST: # la brume tue plus sûrement que des bandits
		next = _skirt(sim, nav, pos, next)
	_way = Vector2.INF if tight else next
	_way_goal = goal
	return next


## Trop faible pour des bandits, il ne coupe pas devant chez eux : le prochain point de son
## chemin, ou un pas de côté tant que ce chemin s'approche trop.
func _skirt(sim: MatchSim, nav: NavGrid, pos: Vector2, next: Vector2) -> Vector2:
	var outlaw := sim.population.outlaw_by(pos, CAMP_DANGER) if _frail() else null
	if outlaw == null:
		_skirt_side = 0.0
		return next
	var away := pos - outlaw.home
	if next.distance_to(outlaw.home) >= minf(away.length(), CAMP_BERTH):
		return next
	if _skirt_side == 0.0:
		_skirt_side = 1.0 if away.cross(next - pos) >= 0.0 else -1.0
		_skirt_until = sim.time + SKIRT_SECONDS
	if sim.time > _skirt_until:
		return next
	var reach := maxf(away.length(), CAMP_BERTH)
	for side: float in [_skirt_side, -_skirt_side]:
		var aside := outlaw.home + away.normalized().rotated(side * SKIRT_STEP / reach) * reach
		if nav.straight_clear(pos, aside):
			_skirt_side = side
			return aside
	return next


## À quelle distance un point du chemin est atteint. Dans une maison, couper le coin
## ferait buter contre un meuble.
func _slack(nav: NavGrid, pace: float) -> float:
	return INDOOR_SLACK if nav.indoors(_path[_path_at]) else maxf(pace * 0.6, 0.8)


func _shoot(sim: MatchSim, dt: float) -> void:
	var intent := f.intent
	var weapon := f.weapon()
	var stats: Dictionary = Rules.WEAPONS[weapon]
	var from := f.pos + Vector3.UP * (Rules.SHOT_HEIGHT + f.lift)
	var at := _enemy.pos + Vector3.UP * (_enemy.lift + (HEAD_AIM - (_enemy.tall - _enemy.height())
			if _aim_head and _enemy.upright else minf(1.0, _enemy.height() * 0.6)))
	var dist := Vector2(at.x - from.x, at.z - from.z).length()
	var shot: bool = stats.speed > 0.0
	if shot:
		# Devance un peu la cible qui court.
		var ahead := Vector3(-sin(_enemy.heading), 0, -cos(_enemy.heading)) * _enemy.speed
		at += ahead * (dist / float(stats.speed)) * 0.8
	var aim := at - from
	if aim.length() < 0.01:
		return
	aim = aim.normalized()
	if shot:
		# Compense la chute, avec une erreur sur la distance.
		var bow := Rules.can_draw(weapon) and f.arrows > 0
		var power := 1.0
		if bow:
			power = Rules.draw_power(f.draw) if f.draw >= 0.0 else _draw_goal
		var speed: float = Rules.shot(weapon, power).speed
		var flat := Vector2(at.x - from.x, at.z - from.z)
		if flat.length() > 0.5:
			var pitch := Rules.launch_pitch(flat.length() * _aim_drop,
					(at.y - from.y) * _aim_drop, speed)
			var level := flat.normalized() * cos(pitch)
			aim = Rules.unzeroed(Vector3(level.x, sin(pitch), level.y), speed)
		aim = aim.rotated(Vector3.UP, _aim_noise.x)
		var side := aim.cross(Vector3.UP)
		if side.length() > 0.01:
			aim = aim.rotated(side.normalized(), _aim_noise.y * 0.3)
	else:
		# La hauteur compte : un coup à plat depuis un talus toucherait la tête.
		aim = aim.rotated(Vector3.UP, _aim_noise.x)
	intent.aim = aim
	if sim.time < sim.truce or sim.time - _spotted < _reaction:
		return
	var can: bool
	if shot:
		can = f.arrows > 0 and dist < float(stats.range) * 0.7 \
				and sim.ground.line_clear(from, _enemy.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		if can and team.blocks_shot(sim, f, _enemy.pos):
			can = false
			_strafe = -_strafe # on change de côté pour dégager la ligne
	else:
		# La portée est jugée après le pas de ce tic.
		can = dist - _bulk() <= float(stats.range) + minf(dt * Rules.RUN_SPEED * 0.5, 0.4) \
				and not raid.masks(sim, f, _enemy)
	# Répit du joueur : le premier coup ne part pas dès qu'il est à portée.
	if can and _enemy.human:
		if _engaged < 0.0 or sim.time - _in_reach_at > 3.0:
			_engaged = sim.time
		_in_reach_at = sim.time
		can = sim.time - _engaged >= maxf(_reaction, Rules.HUMAN_GRACE * float(_level.grace)) - 0.001
	if f.draw >= 0.0:
		# Arc bandé : on tient jusqu'à la puissance voulue, puis on lâche.
		intent.lower = not can
		intent.attack = can and Rules.draw_power(f.draw) < _draw_goal - 0.001
		return
	intent.attack = can and sim.time >= _rest_until \
			and _spends(sim, "fists" if shot and f.arrows <= 0 else weapon)
	_maybe_charge(sim, weapon)
	if intent.attack and Rules.can_draw(weapon):
		# Plus la cible est loin, plus on bande.
		_draw_goal = clampf(dist / DRAW_FULL_DIST + sim.rng.randfn(0.0, DRAW_JITTER),
				DRAW_LEAST, 1.0)


## De temps en temps, un coup de mêlée est chargé : surtout contre qui se garde ou
## ne peut pas répondre.
func _maybe_charge(sim: MatchSim, weapon: String) -> void:
	# Jamais contre un mini-boss : la marche lente de la charge empêche de sortir des zones.
	if f.intent.attack and f.cooldown < 0.001 and not f.busy() and Rules.can_charge(weapon) \
			and _bulk() == 0.0:
		var chance := _odds("charge")
		if _enemy.guard or _enemy.stagger_left > 0.0 or _enemy.heal_left > 0.0:
			chance *= 2.0
		if tactics.pouncing(sim):
			chance = maxf(chance, Tactics.POUNCE_CHARGE)
		_charge_until = -1.0
		if f.stamina >= Rules.WEAPONS[weapon].cost * Rules.CHARGE.cost + Rules.ROLL_COST \
				and _charge_rng.randf() < chance:
			_charge_until = sim.time + _charge_rng.randf_range(CHARGE_HOLD_MIN, CHARGE_HOLD_MAX)
	f.intent.hold = sim.time < _charge_until


## L'endurance et la prudence permettent-elles de frapper ?
func _spends(sim: MatchSim, weapon: String) -> bool:
	var stats: Dictionary = Rules.WEAPONS[weapon]
	var cost := float(stats.cost)
	if f.stamina < cost:
		return false
	# Ouverture : un ennemi qui vacille ou se soigne, frappé aussitôt.
	if _exposed(_enemy) or _enemy.hp < FINISH_HP:
		return true
	# Toujours garder de quoi rouler.
	if f.stamina - cost < Rules.ROLL_COST - 0.001:
		return false
	if stats.speed > 0.0 or sim.time < _reckless_until:
		return true
	if _winded or sim.time < _break_until:
		return false
	return not (_enemy.guard and not Rules.WEAPONS[weapon].get("breaker", false) and _circle and sim.time < _wary_until)
