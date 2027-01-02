extends Node3D
## Affichage de la partie : combattants, butin, flèches, brume et arme du joueur.
## Ne lit que MatchClient.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const PingView := preload("res://src/view/ping_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const MistView := preload("res://src/view/mist_view.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const CartView := preload("res://src/view/cart_view.gd")
const BellView := preload("res://src/view/bell_view.gd")
const WorkView := preload("res://src/view/work_view.gd")
const ShuttersView := preload("res://src/view/shutters_view.gd")
const DragonSiteView := preload("res://src/view/dragon_site_view.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const Body := preload("res://src/view/body_parts.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const TracksView := preload("res://src/view/tracks_view.gd")
const CrownView := preload("res://src/view/crown_view.gd")
const SpeechView := preload("res://src/view/speech_view.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")
const HitBurst := preload("res://src/view/hit_burst.gd")
const Rules := preload("res://src/game/rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const PowerView := preload("res://src/view/power_view.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const CosmeticMesh := preload("res://src/view/cosmetic_mesh.gd")

const FORESEEN := -1       ## numéro de ma flèche tant que le serveur ne l'a pas annoncée
const ANSWER_SECONDS := 0.4 ## arrivée quelque part, ma flèche y attend la réponse du serveur
const BODY_NEAR := 0.7     ## m : elle touche un corps
const GRACE := 0.25        ## avant de retirer un disparu : le message de mort peut suivre
const STUCK_SECONDS := 4.0 ## flèche plantée
const MAX_FLIGHT := 2.5

var mist: MistView
var work: WorkView ## forgerons et pêcheurs à leur poste
var tracks: TracksView
var bodies := {}      ## id -> ce qui change le corps de ce combattant (fighter_view.gd, setup), à donner avant setup()
var speech: SpeechView     ## ce que disent les habitants
var _crown: CrownView      ## la mienne, si je la porte

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _fighters := {}  ## id -> FighterView
var _creatures: CreaturesView
var _missing := {}   ## id -> secondes d'absence
var _dead := {}      ## id -> true
var _reborn := {} ## revenus à l'église, pas encore revus : ils brilleront
var rituals := RitualView.new() ## colonnes de lumière des résurrections
var pings := PingView.new() ## repères de l'équipe
var _loot := {}      ## id -> LootView
var _arrows := {}    ## numéro -> {node, dir, speed, age, end, left, gone}
var _held: MeshInstance3D
var _held_weapon := ""
var _fist: MeshInstance3D  ## mon poing droit, qui tourne avec l'arme
var _lute: MeshInstance3D  ## l'instrument que je joue, tenu à deux mains
var _worn := Vector2i(-1, -1) ## armure et bottes sur mon corps
var _mine := Cosmetics.default_look() ## mon apparence
var _swoosh: MeshInstance3D
var _anim := CombatAnim.new()
var _pose := BodyPose.new()
var _shield: MeshInstance3D
var _shield_level := 0
var _back: MeshInstance3D
var _back_weapon := ""
var _nock: MeshInstance3D
const HOP_TILT := 0.035       ## rad par m/s de montée ou de chute en selle
const HOP_TILT_MAX := 0.22
const HOP_TILT_EASE := 14.0  ## vivacité du mouvement, la même à toute cadence d'images

var _horse: Node3D         ## monture du joueur : une bête ou la charrette
var _horse_shown := ""       ## sorte et race de la monture affichée
var _sparks: MeshInstance3D
var _spark_time := -1.0
var _spark_parry := false
var feel := HitFeel.load_settings() ## secousse et arrêt d'image : {shake, stop}
var _bursts := {}     ## id touché -> éclat en cours
var _shake := 0.0     ## amplitude de la secousse, en mètres
var _shake_time := 0.0
var _freeze := 0.0    ## arrêt d'image de mon geste
var _kick := ""       ## mon recul (clé de HitFeel.FEEL)
var _kick_time := 0.0
var _kick_heft := 1.0
var _kick_from := Vector3.INF
var _predicted := 0.0 ## roulade déjà montrée sans attendre le serveur (secondes restantes)


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_data = data
	_client = client
	_player = player
	_mine = Cosmetics.decode(client.my_look)
	LootView.island = data.seed_value
	add_child(rituals)
	add_child(pings)
	client.fighter_revived.connect(_on_revived)
	var powers := PowerView.new()
	powers.body_of = _body_of
	powers.shaken.connect(_on_blast_near)
	add_child(powers)
	powers.setup(data, client, player)
	mist = MistView.new()
	add_child(mist)
	mist.setup(client)
	tracks = TracksView.new()
	add_child(tracks)
	tracks.setup(data, client)
	var bells := BellView.new()
	add_child(bells)
	bells.setup(data, client)
	var summit := DragonSiteView.new()
	add_child(summit)
	summit.setup(data, client)
	var creatures := CreaturesView.new()
	_creatures = creatures
	add_child(creatures)
	creatures.setup(client, data)
	work = WorkView.new()
	add_child(work)
	work.setup(data, client, creatures)
	var shutters := ShuttersView.new()
	add_child(shutters)
	shutters.setup(data, client, player)
	speech = SpeechView.new()
	add_child(speech)
	speech.setup(data, client, player, creatures)
	_swoosh = MeshInstance3D.new()
	_swoosh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_swoosh.visible = false
	add_child(_swoosh)
	_sparks = MeshInstance3D.new()
	_sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sparks.visible = false
	add_child(_sparks)
	_anim.guard_x = -0.3 # sinon le corps le cache à la caméra
	client.fighter_blocked.connect(_on_blocked)
	client.fighter_rolled.connect(_on_rolled)
	client.fighter_dashed.connect(_on_dashed)
	if player.has_signal("action_requested"):
		player.action_requested.connect(_on_action)
	client.fighter_attacked.connect(_on_attacked)
	client.charge_cancelled.connect(_on_cancelled)
	client.fighter_hurt.connect(_on_hurt)
	client.headshot.connect(_on_headshot)
	client.technique.connect(_on_technique)
	client.fighter_died.connect(_on_died)
	client.arrow_fired.connect(_on_arrow_fired)
	client.bow_loosed.connect(_on_bow_loosed)
	client.arrow_ended.connect(_on_arrow_ended)


func _process(delta: float) -> void:
	if _client == null:
		return
	_sync_fighters(delta)
	rituals.sync(_client.rituals)
	pings.sync(_client.pings)
	_wear_uniform()
	_sync_loot()
	_move_arrows(delta)
	if is_instance_valid(_player) and _player.is_inside_tree():
		mist.set_viewer(_player.global_position)
		tracks.set_viewer(_player.global_position)
		_update_crown()
		_update_player(delta)
	_update_shake(delta)


func _sync_fighters(delta: float) -> void:
	for id in _client.fighters:
		if _dead.has(id) or id == _client.my_id:
			continue
		var info: Dictionary = _client.fighters[id]
		var ally: bool = _client.is_ally(id)
		var look: String = _client.looks.get(id, "")
		_missing.erase(id)
		if _fighters.has(id):
			_fighters[id].set_look(look, ally)
			_fighters[id].delay = _client.view_delay
			_fighters[id].apply(info)
		else:
			var view := FighterView.new()
			view.delay = _client.view_delay
			view.seat_of = _creatures.seat_of.bind(id)
			view.carried = _carried_place.bind(id)
			add_child(view)
			info = info.duplicate()
			info["look"] = look
			info["ally"] = ally
			info.merge(bodies.get(id, {}))
			view.setup(info)
			if ally:
				view.mark_ally(Rules.ALLY_COLOR)
			view.answer_to(id)
			_fighters[id] = view
			if _reborn.erase(id):
				rituals.shine(view)
	for id in _fighters.keys():
		if _client.fighters.has(id):
			continue
		_missing[id] = float(_missing.get(id, 0.0)) + delta
		if _missing[id] >= GRACE:
			_fighters[id].queue_free()
			_fighters.erase(id)
			_missing.erase(id)


## En équipes à tenue commune, ma tenue est celle que le serveur donne à l'équipe.
func _wear_uniform() -> void:
	var code: String = _client.looks.get(_client.my_id, "")
	if code == "" or not Rules.MODES[_client.mode].get("uniform", false) \
			or code == Cosmetics.encode(_mine) or not _player.has_method("set_look"):
		return
	_mine = Cosmetics.decode(code)
	_player.set_look(_mine)


## Revenu à l'église : on le revoit.
func _on_revived(id: int, _by: int) -> void:
	_dead.erase(id)
	_reborn[id] = true
	if id == _client.my_id and is_instance_valid(_player):
		_player.visible = true
		_reborn.erase(id)
		rituals.shine(_player)


func _sync_loot() -> void:
	for id in _client.loot:
		if not _loot.has(id):
			var view := LootView.new()
			add_child(view)
			view.setup(_client.loot[id])
			_loot[id] = view
		else:
			_loot[id].position = _client.loot[id].pos
	for id in _loot.keys():
		if not _client.loot.has(id):
			_loot[id].queue_free()
			_loot.erase(id)


func _on_attacked(id: int, weapon: String) -> void:
	if id == _client.my_id:
		_anim.play_attack(weapon)
		if not Rules.WEAPONS[weapon].speed > 0.0 and _saddle() <= 0.0 and is_instance_valid(_player):
			var gap := _gap_ahead(id, _player.global_position, _player.heading, weapon)
			_anim.close_in(gap, FighterView.weapon_reach(weapon))
	elif _fighters.has(id):
		_fighters[id].play_attack(weapon)
		var info: Dictionary = _client.fighters.get(id, {})
		if not Rules.WEAPONS[weapon].speed > 0.0 and info.get("mount", "") == "" and info.has("pos"):
			_fighters[id].close_in(_gap_ahead(id, info.pos, info.heading, weapon))


## Distance du corps que ce coup peut toucher, droit devant ; 0 s'il n'y en a pas.
func _gap_ahead(by: int, from: Vector3, heading: float, weapon: String) -> float:
	var forward := Vector2(0, -1).rotated(-heading)
	var reach: float = Rules.WEAPONS[weapon].range
	var best := 0.0
	for id: int in _client.fighters.keys() + _client.creatures.keys() + [_client.my_id]:
		var at := _where(id)
		if id == by or at == Vector3.INF or absf(at.y - from.y) >= Rules.MELEE_HEIGHT:
			continue
		var to := Vector2(at.x - from.x, at.z - from.z)
		var gap := to.length()
		if gap <= reach + 0.3 and absf(forward.angle_to(to)) < CombatAnim.CONTACT.turn_max * 2.0 \
				and (best == 0.0 or gap < best):
			best = gap
	return best


func _on_cancelled(id: int) -> void:
	if id == _client.my_id:
		_anim.cancel()
	elif _fighters.has(id):
		_fighters[id].cancel_attack()


func _on_blocked(id: int, by: int, parry: bool, broken: bool) -> void:
	if id == _client.my_id:
		_anim.play_block()
		_spark_time = 0.0
		_spark_parry = parry
		_sparks.mesh = FighterView.spark_mesh(parry, broken)
	elif _fighters.has(id):
		_fighters[id].play_block(parry, broken)
	_feel("parry" if parry else "break" if broken else "block", id, by)


## La roulade part tout de suite chez le joueur : son animation aussi, comme celle du Dash qui
## la remplace. « value » est l'angle en degrés ; sans assez d'endurance, la demande ne sert
## qu'à signaler la fatigue.
func _on_action(action: String, value: int) -> void:
	if action != "roll":
		return
	var dir := Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(value))
	var stamina: float = _client.me.get("stamina", 0.0)
	if _client.me.get("power", "") == "dash":
		if stamina >= PowerRules.POWERS.dash.cost:
			_anim.powers.play_dash(Basis(Vector3.UP, -_player_yaw()) * dir)
	elif stamina >= Rules.ROLL_COST:
		_anim.play_roll(dir)
		_predicted = Rules.ROLL_SECONDS + 0.3


func _on_rolled(id: int, dir: Vector3) -> void:
	if id == _client.my_id:
		if _predicted <= 0.0:
			_anim.play_roll(dir)
	elif _fighters.has(id):
		_fighters[id].play_roll(dir)


func _on_dashed(id: int, dir: Vector3) -> void:
	if _fighters.has(id):
		_fighters[id].play_dash(dir)


## Un combattant ou un habitant, tel qu'on le voit ; null pour moi, une bête ou un absent.
func _person_of(id: int) -> FighterView:
	return _fighters[id] if _fighters.has(id) else _creatures.person(id)


## Le corps d'un combattant, pour les effets qui s'y accrochent ; null si on ne le voit pas.
func _body_of(id: int) -> Node3D:
	if id == _client.my_id:
		return _player.body() if _player.has_method("body") else null
	return _fighters[id].rig() if _fighters.has(id) else null


func _on_hurt(id: int, by: int, _amount: float) -> void:
	if by == 0: # la brume, une plaie : un sursaut, ni éclat ni secousse
		var struck := _person_of(id)
		if struck != null:
			struck.play_hurt()
		return
	_feel("hit", id, by)


## Suit fighter_hurt : le coup à la tête remplace le coup ordinaire.
func _on_headshot(id: int, by: int) -> void:
	_feel("head", id, by)


## Un coup de technique se sent plus lourd (« technique » dans hit_feel.gd).
func _on_technique(id: int, by: int, _key: String) -> void:
	_feel("technique", id, by)


## Arme de celui qui frappe, "" s'il est inconnu.
func _weapon_of(id: int) -> String:
	if id == _client.my_id:
		return _anim.equipped
	return _fighters[id].anim.equipped if _fighters.has(id) else ""


## Place des pieds d'un être vu, INF s'il ne l'est pas.
func _where(id: int) -> Vector3:
	if id == _client.my_id:
		return _player.global_position if is_instance_valid(_player) and _player.is_inside_tree() \
				else Vector3.INF
	if _fighters.has(id):
		return _fighters[id].position
	return _client.creatures[id].pos if _client.creatures.has(id) else Vector3.INF


## Le coup « kind » de « by » sur « id » : recul et éclat pour tous ceux qui le voient ;
## secousse et arrêt d'image seulement si je l'ai donné ou reçu.
func _feel(kind: String, id: int, by: int) -> void:
	var data: Dictionary = HitFeel.FEEL[kind]
	var weapon := _weapon_of(by)
	var heft := HitFeel.weight(weapon)
	var from := _where(by)
	var at := _where(id)
	var mine := id == _client.my_id
	var struck := _person_of(id)
	if mine:
		_kick = kind
		_kick_time = 0.0
		_kick_heft = heft
		_kick_from = from
	elif struck != null:
		# La garde a déjà son geste et ses étincelles : on n'ajoute que le recul.
		if data.burst.is_empty():
			struck.kick(kind, from, heft)
		else:
			struck.play_hurt(kind, from, heft)
	if not data.burst.is_empty() and at != Vector3.INF:
		_burst(kind, id, at, from)
	var dealt := by == _client.my_id
	if not mine and not dealt:
		return
	_shake = maxf(_shake, minf(float(data.shake_take if mine else data.shake_deal) * heft,
			HitFeel.SHAKE_MAX) * float(feel.shake))
	_shake_time = 0.0
	if not feel.stop or (dealt and Rules.WEAPONS.get(weapon, {}).get("speed", 0.0) > 0.0):
		return # à distance, mon tir est déjà parti
	var stop: float = data.stop
	_freeze = maxf(_freeze, stop)
	var other: int = by if mine else id
	if _fighters.has(other):
		_fighters[other].freeze(stop)


func _burst(kind: String, id: int, at: Vector3, from: Vector3) -> void:
	if is_instance_valid(_bursts.get(id)):
		_bursts[id].free()
	var burst := HitBurst.new()
	burst.setup(kind)
	add_child(burst)
	var toward := Vector3.ZERO
	if from != Vector3.INF:
		toward = Vector3(from.x - at.x, 0, from.z - at.z).normalized() * HitFeel.BURST_FRONT
	burst.position = at + toward + Vector3.UP * float(HitFeel.FEEL[kind].burst.height)
	_bursts[id] = burst


## Une boule de feu éclate : l'image tremble, de moins en moins avec la distance.
func _on_blast_near(distance: float) -> void:
	var near := 1.0 - clampf(distance / float(HitFeel.BLAST.far), 0.0, 1.0)
	if near > 0.0:
		_shake = maxf(_shake, float(HitFeel.BLAST.shake) * near * float(feel.shake))
		_shake_time = 0.0


## Secousse : décale seulement l'image, ni la caméra ni la visée ne bougent.
func _update_shake(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or (_shake <= 0.0 and camera.h_offset == 0.0 and camera.v_offset == 0.0):
		return
	_shake_time += delta
	var left := maxf(1.0 - _shake_time / HitFeel.SHAKE_SECONDS, 0.0)
	var wave := _shake_time * HitFeel.SHAKE_SPEED
	camera.h_offset = sin(wave) * _shake * left
	camera.v_offset = cos(wave * 1.3) * _shake * left * 0.7
	if left <= 0.0:
		_shake = 0.0


func _on_died(id: int, _by: int, _cause: String, _rank: int) -> void:
	if _dead.has(id):
		return
	_dead[id] = true
	_missing.erase(id)
	if id == _client.my_id:
		_fall_player()
	elif _fighters.has(id):
		_fighters[id].play_death() # la vue se supprime seule
		_fighters.erase(id)


## Le joueur mort disparaît au profit d'un corps qui tombe, à ses couleurs.
func _fall_player() -> void:
	if not is_instance_valid(_player) or not _player.is_inside_tree():
		return
	var heading: Variant = _player.get("heading")
	var corpse := FighterView.new()
	add_child(corpse)
	# La partie l'a déjà mis à pied : c'est la monture encore affichée qui dit d'où il tombe.
	corpse.setup({"id": _client.my_id, "pos": _player.global_position,
			"heading": 0.0 if heading == null else heading, "armor": _client.me.armor,
			"boots": _client.me.get("boots", 0), "mount": _horse_shown.get_slice("/", 0),
			"look": Cosmetics.encode(_mine)})
	var velocity: Variant = _player.get("velocity")
	corpse.stand_in(_player.body().global_transform, _pose, Vector3.ZERO if velocity == null else velocity,
			_kick_from if _kick != "" else Vector3.INF)
	corpse.play_death()
	_anim.stop()
	_kick = ""
	_update_horse("")
	_reset_player()
	_player.visible = false
	_sparks.visible = false
	_swoosh.visible = false
	_hide_extras()
	if _held != null:
		_held.visible = false


# --- Flèches ----------------------------------------------------------------

func _on_arrow_fired(arrow: int, by: int, from: Vector3, dir: Vector3, speed: float, weapon: String) -> void:
	var age := 0.0
	if _client.foreseen: # elle vole déjà : la vraie prend sa place, là où elle en est
		age = _arrows[FORESEEN].age if _arrows.has(FORESEEN) else 0.0
	else:
		_on_attacked(by, weapon)
	if by == _client.my_id:
		_free_arrow(FORESEEN)
	_fly(arrow, from, dir, speed, weapon, age, by == _client.my_id)


## Ma flèche, au relâchement : même départ que chez le serveur, sans son écart de tir.
func _on_bow_loosed(weapon: String, power: float, aim: Vector3) -> void:
	_on_attacked(_client.my_id, weapon)
	var speed: float = Rules.shot(weapon, power).speed
	var from := _player.global_position + Vector3.UP * (Rules.SHOT_HEIGHT + _saddle())
	_fly(FORESEEN, from, Rules.zeroed(aim, speed), speed, weapon, 0.0, true)


## « mine » : elle est en avance sur le serveur, et attend sa réponse là où elle touche.
func _fly(arrow: int, from: Vector3, dir: Vector3, speed: float, weapon: String, age: float,
		mine: bool) -> void:
	_free_arrow(arrow)
	var node := MeshInstance3D.new()
	node.mesh = LootView.arrow_mesh(weapon)
	node.visibility_range_end = 200.0
	add_child(node)
	var d := dir.normalized()
	_arrows[arrow] = {"node": node, "from": from, "dir": d, "speed": speed, "age": age, "end": null,
			"end_at": INF, "stuck": -1.0, "wait": ANSWER_SECONDS if mine else 0.0}
	_place_arrow(node, from, d, speed, age)


## Sur sa courbe, pointée dans le sens du vol.
func _place_arrow(node: Node3D, from: Vector3, dir: Vector3, speed: float, t: float) -> void:
	var way := (dir * speed + Vector3.DOWN * Rules.ARROW_GRAVITY * t).normalized()
	var up := Vector3.UP if absf(way.y) < 0.99 else Vector3.RIGHT
	node.transform = Transform3D(Basis.looking_at(way, up), Rules.arrow_point(from, dir, speed, t))


func _on_arrow_ended(arrow: int, pos: Vector3) -> void:
	if not _arrows.has(arrow):
		return
	var a: Dictionary = _arrows[arrow]
	a.end = pos
	# Instant d'arrivée : la vitesse horizontale ne change pas en vol.
	var flat := Vector2(a.dir.x, a.dir.z).length() * float(a.speed)
	var from: Vector3 = a.from
	a.end_at = Vector2(pos.x - from.x, pos.z - from.z).length() / flat if flat > 1.0 \
			else from.distance_to(pos) / float(a.speed)


func _move_arrows(delta: float) -> void:
	for id in _arrows.keys():
		var a: Dictionary = _arrows[id]
		var node: Node3D = a.node
		if a.stuck >= 0.0:
			a.stuck += delta
			if a.stuck >= STUCK_SECONDS:
				_free_arrow(id)
			continue
		if a.end == null and float(a.wait) > 0.0 and _touches(a, delta):
			a.wait -= delta
			continue
		a.age += delta
		_place_arrow(node, a.from, a.dir, a.speed, minf(a.age, a.end_at))
		if a.end != null and a.age >= float(a.end_at):
			node.position = a.end
			a.stuck = 0.0
		elif a.age > (NetRules.GUESS_SECONDS if id == FORESEEN else MAX_FLIGHT):
			_free_arrow(id)


## Le décor ou un corps est-il sur son chemin pendant ce pas ?
func _touches(a: Dictionary, delta: float) -> bool:
	var from := Rules.arrow_point(a.from, a.dir, a.speed, a.age)
	var to := Rules.arrow_point(a.from, a.dir, a.speed, float(a.age) + delta)
	for feet in _client.bodies():
		var chest := feet + Vector3.UP * Rules.SHOT_HEIGHT
		if Geometry3D.get_closest_point_to_segment(chest, from, to).distance_to(chest) < BODY_NEAR:
			return true
	return is_inside_tree() and not get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, 1)).is_empty()


func _free_arrow(id: int) -> void:
	if _arrows.has(id):
		_arrows[id].node.queue_free()
		_arrows.erase(id)


# --- Combat du joueur -------------------------------------------------------

func _update_crown() -> void:
	var wears: bool = _client.me.alive and _client.me.get("crown", false)
	if wears and _crown == null and _player.has_method("body"):
		_crown = CrownView.new()
		_crown.size = CrownView.OWN_SIZE
		_crown.position = Vector3.UP * CrownView.OWN_HEIGHT - Body.NECK
		_player.body().neck.add_child(_crown) # elle suit la tête
	if _crown != null:
		_crown.visible = wears


## L'arme est accrochée à la main du joueur et le bouclier à son avant-bras ; player.gd
## anime la marche, les poses de combat sont imposées ici.
func _update_player(delta: float) -> void:
	var anchor: Node3D = _player.hand_anchor() if _player.has_method("hand_anchor") else null
	if anchor == null:
		return
	if not is_instance_valid(_held):
		_held = _carried(anchor)
		_held_weapon = ""
		_fist = _player.body().fist
	var me: Dictionary = _client.me
	if not me.alive:
		_held.visible = false
		_fist.visible = false
		if is_instance_valid(_lute):
			_lute.visible = false
		if is_instance_valid(_shield):
			_shield.visible = false
		_hide_extras()
		return
	var weapons: Array = me.weapons
	var weapon: String = weapons[clampi(me.slot, 0, weapons.size() - 1)]
	_anim.equip(weapon if weapon != "" else "fists")
	_anim.shield = me.get("shield", 0)
	_anim.guard = me.get("guard", false)
	_anim.stagger = float(me.get("stagger", 0.0)) > 0.0
	_anim.aiming = _player.get("aiming") == true
	var draw: float = me.get("draw_seen", me.get("draw", -1.0))
	_anim.draw = Rules.draw_shown(draw) if draw >= 0.0 else -1.0
	var stowed: String = weapons[1 - clampi(me.slot, 0, 1)] if weapons.size() > 1 else ""
	_anim.stowed = stowed
	_anim.charge = me.get("charge", -1.0)
	_anim.playing = me.has("air")
	_anim.powers.casting = float(me.get("cast_left", 0.0)) > 0.0
	_anim.powers.praying = float(me.get("channel", -1.0)) >= 0.0
	var pitch: Variant = _player.get("aim_pitch")
	_anim.elevation = float(pitch) if pitch != null and (_anim.aiming or draw >= 0.0) else 0.0
	_predicted = maxf(_predicted - delta, 0.0)
	_anim.advance(0.0 if _freeze > 0.0 else delta)
	_freeze = maxf(_freeze - delta, 0.0)
	if _anim.shown != _held_weapon:
		_held_weapon = _anim.shown
		_held.mesh = LootView.weapon_mesh(_held_weapon)
	if _held_weapon == "bow": # la corde suit la main qui bande
		_held.mesh = LootView.weapon_mesh("bow", _anim.string_pull())
	_held.visible = not _anim.put_away
	_fist.visible = true
	var worn := Vector2i(me.armor, me.get("boots", 0))
	if worn != _worn:
		_worn = worn
		_player.wear(worn.x, worn.y)
	_anim.back_z = _player.body().back_z

	# La démarche vient de player.gd ; l'arme, les coups et la garde se posent dessus.
	var motion: BodyMotion = _player.get("motion")
	if motion == null:
		motion = BodyMotion.new()
	motion.want_ready = _anim.on_guard()
	_update_kick(delta)
	var sit: String = _player.get("sit") if _player.get("sit") != null else ""
	_anim.rest_seated(sit)
	if me.has("aboard"):
		var place := _creatures.passenger_place(int(me.aboard_id))
		_player.seat_at = place.get("pos", me.aboard_pos)
		_player.ride_heading = place.get("heading", me.aboard_heading + PI)
	elif _player.get("seat_at") != null:
		_player.seat_at = Vector3.INF
	motion.fill(_pose)
	_anim.apply(_pose, motion)
	if FighterView.stands(_held_weapon):
		motion.plant(_pose, FighterView.butt_of(_held.mesh))
	_player.body().pose(_pose)
	_update_shield(_player.shield_anchor() if _player.has_method("shield_anchor") else null)
	_update_body()
	_update_lute()
	_update_horse(me.get("mount", ""), me.get("mount_breed", 0))
	_update_extras()

	var trail := _anim.swoosh()
	_swoosh.visible = trail.visible
	if trail.visible:
		_swoosh.mesh = FighterView.trail_mesh(_anim.attack_weapon, trail.frame, _anim.variant, _saddle() > 0.0)
		_swoosh.global_transform = Transform3D(Basis(Vector3.UP, _player_yaw()),
				_player.get_global_transform_interpolated().origin) * _anim.trail_place(_saddle())
	_update_sparks(delta)


func _player_yaw() -> float:
	var heading: Variant = _player.get("heading")
	return 0.0 if heading == null else float(heading)


func _saddle() -> float:
	return _player.saddle() if _player.has_method("saddle") else 0.0


## La place de passager du combattant « id », d'après la charrette affichée.
func _carried_place(id: int) -> Dictionary:
	return _creatures.passenger_place(int(_client.fighters.get(id, {}).get("aboard_id", 0)))


## La monture du joueur le suit sans retard : elle est accrochée à lui. breed : sa race (breeds.gd).
func _update_horse(kind: String, breed := 0) -> void:
	var wanted := "" if kind == "" else "%s/%d" % [kind, breed]
	if wanted != _horse_shown:
		_horse_shown = wanted
		if is_instance_valid(_horse):
			_horse.queue_free()
		_horse = null
		if kind != "":
			_horse = CreaturesView.make(kind)
			if _horse is CartView: # le chariot que je conduis reste celui de son lieu de départ
				_horse.style = CartView.style_of(_data, _client.convoy_from, _player.position)
			_player.add_child(_horse)
			_horse.setup({"id": 0, "kind": kind, "breed": breed, "pos": Vector3.ZERO,
					"heading": _player.ride_heading, "speed": 0.0})
			_horse.set_coat(_mine.horse)
	if _horse != null:
		var velocity: Vector3 = _player.velocity
		var along := Vector2(velocity.x, velocity.z).length()
		if _player.get("ride_speed") != null and float(_player.get("ride_speed")) < 0.0:
			along = -along # à reculons, les pas et les roues tournent à l'envers
		_horse.lead(_player.ride_heading, along)
		# Au saut, l'avant se lève puis pique.
		var tip := 0.0 if _player.is_on_floor() else clampf(velocity.y * HOP_TILT, -HOP_TILT_MAX, HOP_TILT_MAX)
		_horse.rotation.x = lerpf(_horse.rotation.x, tip, 1.0 - exp(-HOP_TILT_EASE * get_process_delta_time()))
	var motion: BodyMotion = _player.get("motion")
	if motion != null: # le cavalier suit sa selle
		motion.seat = _horse.seat() if _horse != null else {}


func _update_shield(hold: Node3D) -> void:
	if hold == null:
		return
	if not is_instance_valid(_shield):
		_shield = _carried(hold)
		_shield_level = 0
	if _anim.shield != _shield_level and _anim.shield > 0:
		_shield.mesh = CosmeticMesh.shield(_anim.shield, _mine.crest)
	_shield_level = _anim.shield
	_shield.visible = _shield_level > 0
	_shield.transform = _anim.shield_transform(_player.body())


## Ce que je tiens ou porte, éclairé comme mon corps par ma monture.
func _carried(hold: Node3D) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.layers |= BreedLooks.BODIES
	hold.add_child(node)
	return node


## Arme rangée au dos et flèche encochée.
func _update_extras() -> void:
	var body: Node3D = _player.body().chest if _player.has_method("body") else null
	if body == null:
		return
	if not is_instance_valid(_back):
		_back = _carried(body)
		_back_weapon = ""
		_nock = _carried(body)
		_nock.mesh = LootView.arrow_mesh("bow")
	var stowed := _anim.back_weapon()
	if stowed != _back_weapon:
		_back_weapon = stowed
		_back.mesh = LootView.weapon_mesh(stowed) if stowed != "" else null
	_back.visible = stowed != ""
	if stowed != "":
		_back.transform = _anim.back_transform()
	_nock.visible = _anim.nocked()
	if _nock.visible:
		_nock.transform = _anim.nock_transform()


## Pendant qu'on joue, l'instrument quitte la main et se tient en travers du ventre.
func _update_lute() -> void:
	var body: Node3D = _player.body().chest if _player.has_method("body") else null
	if body == null:
		return
	if not is_instance_valid(_lute):
		_lute = _carried(body)
	var playing := _anim.playing_now()
	_lute.visible = playing
	_held.visible = not playing and not _anim.put_away
	if playing:
		_lute.mesh = LootView.weapon_mesh(_anim.shown)
		_lute.transform = _anim.lute_transform()


func _hide_extras() -> void:
	if is_instance_valid(_back):
		_back.visible = false
		_nock.visible = false


## Roulade, selle et pas vers la cible ; l'orientation (rotation.y) reste à player.gd.
func _update_body() -> void:
	var body: Node3D = _player.body() if _player.has_method("body") else null
	if body == null:
		return
	if _anim.rolling():
		body.transform = _anim.roll_transform(_player_yaw())
		return
	_reset_player()
	body.position = Vector3.UP * _saddle() + Vector3.FORWARD.rotated(Vector3.UP, _player_yaw()) \
			* (_anim.advanced if _saddle() <= 0.0 else 0.0)


## Mon recul : le buste plie sous le coup, les pieds restent au sol.
func _update_kick(delta: float) -> void:
	if _kick == "":
		return
	_kick_time += delta
	var away := Vector3.BACK
	if _kick_from != Vector3.INF:
		var d := Basis(Vector3.UP, -_player_yaw()) * (_player.global_position - _kick_from)
		d.y = 0.0
		if d.length_squared() > 0.0001:
			away = d.normalized()
	var back := HitFeel.recoil(_kick, _kick_heft, away, _kick_time)
	_anim.kick(back.tilt, back.offset)
	if _kick_time >= float(HitFeel.FEEL[_kick].seconds):
		_kick = ""


## Remet le modèle debout, sans toucher à son orientation au-delà de celle du joueur.
func _reset_player() -> void:
	var body: Node3D = _player.body() if _player.has_method("body") else null
	if body == null:
		return
	if not body.position.is_zero_approx() or absf(body.rotation.z) > 0.001 \
			or not is_zero_approx(body.rotation.x):
		body.position = Vector3.ZERO
		body.rotation = Vector3(0, _player_yaw(), 0)


func _update_sparks(delta: float) -> void:
	if _spark_time < 0.0:
		_sparks.visible = false
		return
	_spark_time += delta
	var k := _spark_time / (0.32 if _spark_parry else 0.22)
	var yaw := _player_yaw()
	_sparks.visible = k < 1.0
	_sparks.global_position = _player.get_global_transform_interpolated().origin + Vector3.UP * (1.3 + _saddle()) \
			+ Vector3.FORWARD.rotated(Vector3.UP, yaw) * 0.66
	_sparks.rotation.y = yaw
	_sparks.scale = Vector3.ONE * lerpf(0.5, 1.25, sqrt(minf(k, 1.0)))
	if k >= 1.0:
		_spark_time = -1.0
