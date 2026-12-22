extends RefCounted
## La partie, telle que le serveur la calcule. Aucun nœud, aucune horloge réelle.

const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const LootTable := preload("res://src/game/loot_table.gd")

const LOOT_HASH := 32.0
const BODY_LOW := 0.2        ## bas et haut de l'axe du corps, pour les flèches
const BODY_HIGH := 1.8
const CHEST := 1.0           ## hauteur de la ligne de vue en mêlée
const CLAIM_SPEED := Rules.RUN_SPEED * 1.15
const CLAIM_MARGIN := 1.0
const CLAIM_BANK := 0.5      ## secondes d'avance au plus, pour les paquets groupés
const SWIM_Y := -1.25        ## hauteur des pieds d'un humain à la nage

var data: IslandData
var ground: SimGround
var rng := RandomNumberGenerator.new()
var tick := 0
var time := 0.0
var gate_time := -1.0
var mist: Dictionary = {}
var fighters: Array[Fighter] = []
var alive_count := 0
var loot: Dictionary = {}
var winner_id := 0
var events: Array[Dictionary] = []
var refused: Array[int] = [] ## humains dont la position proposée a été refusée à ce tic

var _next_loot := 1
var _next_arrow := 1
var _arrows: Array[Dictionary] = []
var _loot_cells := {}        ## Vector2i -> Array des numéros d'objets
var _budget := {}            ## id humain -> mètres qu'il peut encore parcourir
var _damage: Array[Dictionary] = []


func setup(island: IslandData, match_seed: int, humans: int) -> void:
	data = island
	ground = SimGround.new()
	ground.setup(data)
	rng.seed = hash([data.seed_value, match_seed])
	tick = 0
	time = 0.0
	gate_time = -1.0
	mist = Rules.mist_at(0.0, -1.0)
	winner_id = 0
	events.clear()
	refused.clear()
	loot.clear()
	_loot_cells.clear()
	_arrows.clear()
	_budget.clear()
	_next_loot = 1
	_next_arrow = 1
	fighters.clear()
	# Les plages sont tirées au sort.
	var order := range(data.spawns.size())
	for k in range(order.size() - 1, 0, -1):
		var j := rng.randi_range(0, k)
		var swap: int = order[k]
		order[k] = order[j]
		order[j] = swap
	for n in Rules.FIGHTERS:
		var f := Fighter.new()
		f.id = n + 1
		f.human = n < humans
		var spawn: Vector3 = data.spawns[order[n % order.size()]]
		f.pos = Vector3(spawn.x, ground.ground_y(spawn.x, spawn.z), spawn.z)
		f.heading = atan2(f.pos.x, f.pos.z)
		fighters.append(f)
	alive_count = fighters.size()
	LootTable.fill(self)
	_update_awake()


func step_dt(f: Fighter) -> float:
	if not f.alive or winner_id != 0:
		return 0.0
	if f.awake or f.human:
		return Rules.TICK
	if (tick + 1 + f.id) % Rules.SLEEP_TICKS == 0:
		return Rules.TICK * Rules.SLEEP_TICKS
	return 0.0


func step() -> void:
	events.clear()
	refused.clear()
	if winner_id != 0:
		return
	var turns: Array[Fighter] = []
	var spans := PackedFloat32Array()
	var hp_before := {}
	for f in fighters:
		if not f.alive:
			continue
		hp_before[f.id] = f.hp
		var dt := step_dt(f)
		if dt > 0.0:
			turns.append(f)
			spans.append(dt)
	tick += 1
	time = tick * Rules.TICK
	mist = Rules.mist_at(time, gate_time)
	_damage.clear()
	for k in turns.size():
		_act(turns[k], spans[k])
	for k in turns.size():
		_move(turns[k], spans[k])
	_separate()
	for k in turns.size():
		var f := turns[k]
		f.cooldown = maxf(f.cooldown - spans[k], 0.0)
		if f.intent.attack and f.cooldown < 0.001:
			_attack(f)
		elif f.heal_left > 0.0:
			f.heal_left -= spans[k]
			if f.heal_left < 0.001:
				f.heal_left = 0.0
				f.hp = minf(f.hp + Rules.HEAL_AMOUNT, Rules.MAX_HP)
				f.bandages -= 1
	_move_arrows()
	for k in turns.size():
		_mist_damage(turns[k], spans[k])
	_resolve(hp_before)
	if winner_id == 0 and gate_time < 0.0 \
			and (alive_count <= Rules.GATE_SURVIVORS or time >= Rules.GATE_TIME - 0.001):
		gate_time = time
		ground.gates_open = true
		events.append({"t": "gates"})
	_update_awake()


func _update_awake() -> void:
	var humans: Array[Vector3] = []
	for f in fighters:
		if f.human and f.alive:
			humans.append(f.pos)
	var radius := Rules.WAKE_RADIUS * Rules.WAKE_RADIUS
	for f in fighters:
		var awake := f.human
		if not awake:
			for p in humans:
				if p.distance_squared_to(f.pos) < radius:
					awake = true
					break
		f.awake = awake


# --- Gestes -----------------------------------------------------------------

func _act(f: Fighter, _dt: float) -> void:
	var i := f.intent
	if i.slot >= 0:
		if i.slot < 2:
			f.active_slot = i.slot
		i.slot = -1
	if i.pickup >= 0:
		_pickup(f, i.pickup)
		i.pickup = -1
	if i.heal:
		if f.bandages > 0 and f.hp < Rules.MAX_HP and f.heal_left <= 0.0:
			f.heal_left = Rules.HEAL_SECONDS
		i.heal = false


func _move(f: Fighter, dt: float) -> void:
	var i := f.intent
	var before := f.pos
	if f.human:
		if i.has_claim:
			i.has_claim = false
			_apply_claim(f, i.claim)
		_budget[f.id] = minf(_budget.get(f.id, CLAIM_MARGIN) + CLAIM_SPEED * dt,
				CLAIM_MARGIN + CLAIM_SPEED * CLAIM_BANK)
	else:
		var dir := Vector3(i.move_dir.x, 0.0, i.move_dir.z).limit_length(1.0)
		if dir != Vector3.ZERO:
			var speed := Rules.RUN_SPEED if i.run and f.heal_left <= 0.0 else Rules.WALK_SPEED
			var step := dir * speed * dt
			# Un combattant déjà dans une case bloquée doit pouvoir en sortir.
			var stuck := not ground.is_free(f.pos.x, f.pos.z)
			var to := f.pos + step
			if not stuck and not ground.is_free(to.x, to.z):
				if step.x != 0.0 and ground.is_free(to.x, f.pos.z):
					to = Vector3(to.x, f.pos.y, f.pos.z)
				elif step.z != 0.0 and ground.is_free(f.pos.x, to.z):
					to = Vector3(f.pos.x, f.pos.y, to.z)
				else:
					to = f.pos
			var limit := IslandData.HALF - 4.0
			to.x = clampf(to.x, -limit, limit)
			to.z = clampf(to.z, -limit, limit)
			to.y = ground.ground_y(to.x, to.z)
			f.pos = to
	var moved := Vector2(f.pos.x - before.x, f.pos.z - before.z)
	f.speed = moved.length() / dt
	if moved.length_squared() > 0.0001:
		f.heading = atan2(-moved.x, -moved.y)
	if i.attack and (i.aim.x != 0.0 or i.aim.z != 0.0):
		f.heading = atan2(-i.aim.x, -i.aim.z)


## Écarte les vivants qui se chevauchent. Le serveur ne déplace jamais un humain
## (sa position serait ensuite refusée) : c'est le bot qui cède, et deux humains
## s'écartent chacun chez soi (player.gd).
func _separate() -> void:
	var gap := Rules.MIN_SEPARATION
	for i in fighters.size():
		var a := fighters[i]
		if not a.alive:
			continue
		for j in range(i + 1, fighters.size()):
			var b := fighters[j]
			if not b.alive or (a.human and b.human):
				continue
			var dx := b.pos.x - a.pos.x
			var dz := b.pos.z - a.pos.z
			if dx * dx + dz * dz >= gap * gap or absf(b.pos.y - a.pos.y) >= Rules.MELEE_HEIGHT:
				continue
			var dist := sqrt(dx * dx + dz * dz)
			# Exactement au même point : une direction tirée des numéros.
			var away := Vector2(dx, dz) / dist if dist > 0.001 \
					else Vector2.from_angle(a.id * 2.4 + b.id)
			var push := away * (gap - dist + 0.001)
			if a.human:
				_push(b, push)
			elif b.human:
				_push(a, -push)
			else:
				# Si l'un est contre un mur, l'autre fait tout le chemin.
				var moved_a := _push(a, -push * 0.5)
				var moved_b := _push(b, push * (0.5 if moved_a else 1.0))
				if moved_a and not moved_b:
					_push(a, -push * 0.5)


## Pousse un bot sans l'enfoncer dans un obstacle : au besoin le long du mur.
func _push(f: Fighter, offset: Vector2) -> bool:
	var free := ground.is_free(f.pos.x, f.pos.z)
	var side := offset.orthogonal()
	for step: Vector2 in [offset, Vector2(offset.x, 0.0), Vector2(0.0, offset.y), side, -side]:
		var x := f.pos.x + step.x
		var z := f.pos.z + step.y
		if step.length_squared() < 0.0001 or (free and not ground.is_free(x, z)):
			continue
		f.pos = Vector3(x, ground.ground_y(x, z), z)
		return true
	return false


func _apply_claim(f: Fighter, claim: Vector3) -> void:
	var dist := Vector2(claim.x - f.pos.x, claim.z - f.pos.z).length()
	var budget: float = _budget.get(f.id, CLAIM_MARGIN)
	var limit := IslandData.HALF - 3.9
	var ok := claim.is_finite() and dist <= budget + 0.001 \
			and absf(claim.x) <= limit and absf(claim.z) <= limit
	if ok:
		var floor_y := maxf(ground.ground_y(claim.x, claim.z), SWIM_Y)
		ok = claim.y >= floor_y - 2.0 and claim.y <= floor_y + 15.0
	if ok and gate_time < 0.0:
		var half := IslandData.CASTLE_HALF
		ok = (maxf(absf(claim.x), absf(claim.z)) < half) == (maxf(absf(f.pos.x), absf(f.pos.z)) < half)
	if ok:
		f.pos = claim
		_budget[f.id] = budget - dist
	else:
		refused.append(f.id)


func _attack(f: Fighter) -> void:
	f.heal_left = 0.0 # attaquer annule le soin sans consommer le bandage
	var key := f.weapon()
	var stats: Dictionary = Rules.WEAPONS[key]
	if stats.speed > 0.0 and f.arrows <= 0:
		key = "fists"
		stats = Rules.WEAPONS[key]
	f.cooldown = stats.cooldown
	events.append({"t": "attack", "id": f.id, "weapon": key})
	var aim := f.intent.aim.normalized() if f.intent.aim.length_squared() > 0.0001 \
			else Vector3.FORWARD.rotated(Vector3.UP, f.heading)
	if stats.speed > 0.0:
		_shoot(f, key, stats, aim)
		return
	var flat := Vector2(aim.x, aim.z)
	if flat.length_squared() < 0.0001:
		flat = Vector2(0, -1).rotated(-f.heading)
	var best: Fighter = null
	var best_dist: float = stats.range + 0.001
	for other in fighters:
		if other == f or not other.alive:
			continue
		var to := Vector2(other.pos.x - f.pos.x, other.pos.z - f.pos.z)
		var dist := to.length()
		if dist > best_dist or absf(other.pos.y - f.pos.y) >= Rules.MELEE_HEIGHT:
			continue
		if dist > 0.05 and absf(flat.angle_to(to)) > deg_to_rad(stats.angle) + 0.001:
			continue
		if not ground.line_clear(f.pos + Vector3.UP * CHEST, other.pos + Vector3.UP * CHEST):
			continue
		best = other
		best_dist = dist
	if best != null:
		_hit(best, f.id, stats.damage, key)


func _shoot(f: Fighter, key: String, stats: Dictionary, aim: Vector3) -> void:
	f.arrows -= 1
	var from := f.pos + Vector3.UP * Rules.SHOT_HEIGHT
	var reach: float = stats.range * ground.ray_hit(from, from + aim * stats.range)
	_arrows.append({"id": _next_arrow, "by": f.id, "weapon": key, "from": from, "dir": aim,
			"speed": stats.speed, "done": 0.0, "reach": reach})
	events.append({"t": "arrow", "arrow": _next_arrow, "by": f.id, "from": from, "dir": aim,
			"speed": stats.speed, "weapon": key})
	_next_arrow += 1


func _move_arrows() -> void:
	var kept: Array[Dictionary] = []
	for a in _arrows:
		var from: Vector3 = a.from + a.dir * a.done
		var done: float = minf(a.done + a.speed * Rules.TICK, a.reach)
		var to: Vector3 = a.from + a.dir * done
		var hit: Fighter = null
		var hit_at := INF
		var hit_pos := to
		var middle := (from + to) * 0.5
		var near := from.distance_to(to) * 0.5 + 3.0
		for f in fighters:
			if not f.alive or f.id == a.by or f.pos.distance_squared_to(middle) > near * near:
				continue
			var pair := Geometry3D.get_closest_points_between_segments(from, to,
					f.pos + Vector3.UP * BODY_LOW, f.pos + Vector3.UP * BODY_HIGH)
			if pair[0].distance_to(pair[1]) < Rules.ARROW_HIT_RADIUS:
				var along := from.distance_to(pair[0])
				if along < hit_at:
					hit = f
					hit_at = along
					hit_pos = pair[0]
		if hit != null:
			_hit(hit, a.by, Rules.WEAPONS[a.weapon].damage, a.weapon)
			events.append({"t": "arrow_end", "arrow": a.id, "pos": hit_pos})
		elif done >= a.reach:
			events.append({"t": "arrow_end", "arrow": a.id, "pos": to})
		else:
			a.done = done
			kept.append(a)
	_arrows = kept


## Coup d'arme : les dégâts sont appliqués à la fin du tic, tous ensemble.
func _hit(target: Fighter, by: int, damage: float, cause: String) -> void:
	if time <= Rules.TRUCE:
		return
	if target.human and not fighters[by - 1].human:
		damage *= Rules.BOT_VS_HUMAN
	_damage.append({"to": target, "by": by, "amount": damage * Rules.ARMOR_FACTOR[target.armor],
			"cause": cause})


func _mist_damage(f: Fighter, dt: float) -> void:
	var radius: float = mist.radius
	if radius > 0.0 and f.pos.x * f.pos.x + f.pos.z * f.pos.z <= radius * radius:
		return
	_damage.append({"to": f, "by": 0, "amount": mist.damage * dt, "cause": "mist",
			# Un seul événement par seconde passée dans la brume.
			"silent": floori(time + 0.001) == floori(time - dt + 0.001)})


func _resolve(hp_before: Dictionary) -> void:
	var dead: Array[Fighter] = []
	var killer := {}
	for d in _damage:
		var f: Fighter = d.to
		if f.hp <= 0.0001:
			continue
		f.hp -= d.amount
		if d.by != 0:
			f.last_hurt_by = d.by
			f.last_hurt_time = time
		if not d.get("silent", false):
			events.append({"t": "hurt", "id": f.id, "by": d.by,
					"amount": mist.damage if d.cause == "mist" else d.amount})
		if f.hp <= 0.0001:
			f.hp = 0.0
			dead.append(f)
			killer[f.id] = d
	if not dead.is_empty():
		for f in dead:
			var by: int = killer[f.id].by
			if by != 0:
				fighters[by - 1].kills += 1
		# Du mieux classé au moins bien classé.
		dead.sort_custom(func(a: Fighter, b: Fighter) -> bool:
			if not is_equal_approx(hp_before[a.id], hp_before[b.id]):
				return hp_before[a.id] > hp_before[b.id]
			if a.kills != b.kills:
				return a.kills > b.kills
			return a.id < b.id)
		var after := alive_count - dead.size()
		if after == 0:
			# Tous morts au même tic : le premier reste debout et gagne.
			dead.pop_front().hp = 1.0
			after = 1
		for k in dead.size():
			var f := dead[k]
			f.rank = after + 1 + k
			_die(f, killer[f.id].by, killer[f.id].cause)
		alive_count = after
	if alive_count <= 1:
		for f in fighters:
			if f.alive:
				winner_id = f.id
				f.rank = 1
				events.append({"t": "over", "winner": f.id})
				break


func _die(f: Fighter, by: int, cause: String) -> void:
	f.alive = false
	f.speed = 0.0
	f.heal_left = 0.0
	events.append({"t": "died", "id": f.id, "by": by, "cause": cause, "rank": f.rank})
	for key in f.weapons:
		if key != "":
			_drop(f.pos, "weapon", key, 0)
	if f.armor > 0:
		_drop(f.pos, "armor", "", f.armor)
	if f.bandages > 0:
		_drop(f.pos, "bandage", "", f.bandages)
	if f.arrows > 0:
		_drop(f.pos, "arrows", "", f.arrows)
	f.weapons = ["", ""]
	f.armor = 0
	f.bandages = 0
	f.arrows = 0


# --- Butin ------------------------------------------------------------------

func add_loot(kind: String, item: String, amount: int, pos: Vector3) -> int:
	var id := _next_loot
	_next_loot += 1
	loot[id] = {"id": id, "kind": kind, "item": item, "amount": amount, "pos": pos}
	var key := Vector2i(floori(pos.x / LOOT_HASH), floori(pos.z / LOOT_HASH))
	if not _loot_cells.has(key):
		_loot_cells[key] = []
	_loot_cells[key].append(id)
	return id


func remove_loot(id: int) -> void:
	if not loot.has(id):
		return
	var pos: Vector3 = loot[id].pos
	_loot_cells[Vector2i(floori(pos.x / LOOT_HASH), floori(pos.z / LOOT_HASH))].erase(id)
	loot.erase(id)


## Pose un objet à côté d'un point, sur une case libre.
func _drop(around: Vector3, kind: String, item: String, amount: int) -> void:
	var at := around
	for attempt in 6:
		var offset := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.5, 1.2)
		if ground.is_free(around.x + offset.x, around.z + offset.y):
			at = around + Vector3(offset.x, 0.0, offset.y)
			break
	at.y = ground.ground_y(at.x, at.z)
	add_loot(kind, item, amount, at)


func _pickup(f: Fighter, id: int) -> void:
	var item: Dictionary
	if id == Rules.PICK_NEAREST:
		item = Rules.nearest_pickup(f.pos, loot_near(f.pos, Rules.PICKUP_RANGE),
				f.armor, f.bandages, f.arrows, f.shield)
	elif loot.has(id) and Rules.in_reach(f.pos, loot[id].pos):
		item = loot[id]
	if item.is_empty() or not Rules.wants(item, f.armor, f.bandages, f.arrows, f.shield):
		return
	events.append({"t": "picked", "id": f.id, "loot": item.id})
	match item.kind:
		"weapon":
			remove_loot(item.id)
			f.arrows = mini(f.arrows + item.amount, Rules.MAX_ARROWS)
			var slot := f.active_slot
			if f.weapons[slot] != "":
				if f.weapons[1 - slot] == "":
					slot = 1 - slot
				else:
					_drop(f.pos, "weapon", f.weapons[slot], 0)
			f.weapons[slot] = item.item
		"armor":
			remove_loot(item.id)
			if f.armor > 0:
				_drop(f.pos, "armor", "", f.armor)
			f.armor = item.amount
		"bandage", "arrows":
			var most := Rules.MAX_BANDAGES if item.kind == "bandage" else Rules.MAX_ARROWS
			var have := f.bandages if item.kind == "bandage" else f.arrows
			var taken := mini(item.amount, most - have)
			if item.kind == "bandage":
				f.bandages += taken
			else:
				f.arrows += taken
			item.amount -= taken
			if item.amount <= 0:
				remove_loot(item.id)


# --- Recherche --------------------------------------------------------------

## Vivants à moins de radius (distance horizontale). Cinquante combattants :
## les parcourir tous coûte moins qu'entretenir une grille.
func fighters_near(pos: Vector3, radius: float) -> Array[Fighter]:
	var found: Array[Fighter] = []
	for f in fighters:
		var dx := f.pos.x - pos.x
		var dz := f.pos.z - pos.z
		if f.alive and dx * dx + dz * dz <= radius * radius:
			found.append(f)
	return found


func loot_near(pos: Vector3, radius: float) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for cx in range(floori((pos.x - radius) / LOOT_HASH), floori((pos.x + radius) / LOOT_HASH) + 1):
		for cz in range(floori((pos.z - radius) / LOOT_HASH), floori((pos.z + radius) / LOOT_HASH) + 1):
			var list: Variant = _loot_cells.get(Vector2i(cx, cz))
			if list == null:
				continue
			for id: int in list:
				var item: Dictionary = loot[id]
				var p: Vector3 = item.pos
				if (p.x - pos.x) * (p.x - pos.x) + (p.z - pos.z) * (p.z - pos.z) <= radius * radius:
					found.append(item)
	return found


func drop_human(id: int) -> void:
	if id < 1 or id > fighters.size() or not fighters[id - 1].human:
		return
	var f := fighters[id - 1]
	f.human = false
	f.intent = Fighter.Intent.new()
	_budget.erase(id)
