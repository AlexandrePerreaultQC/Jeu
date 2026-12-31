extends RefCounted
## Traces au sol (pas, sabots, sang) : ce que le serveur en retient, les bots et les
## clients s'en servent. Aucun nœud. Tout se règle ici ; l'aspect est dans
## src/view/tracks_view.gd (docs/traces.md).
##
## Interface : setup, step (à chaque tic), add, message (réseau), latest (bots).

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")

## Une sorte = une entrée : « life » durée en secondes au sec, « gap » mètres entre deux
## traces, « see » distance à laquelle un joueur la voit.
const KINDS := {
	"foot": {"life": 75.0, "gap": 2.2, "see": 25.0},
	"hoof": {"life": 100.0, "gap": 2.8, "see": 25.0},
	"blood": {"life": 90.0, "gap": 3.0, "see": 25.0},
	"blood_light": {"life": 60.0, "gap": 8.0, "see": 20.0}, # une goutte de temps en temps
	"blood_heavy": {"life": 100.0, "gap": 4.5, "see": 25.0}, # flaques, en plus des gouttes
}
const RAIN_FADE := 5.0        ## sous l'averse, les traces vieillissent tant de fois plus vite
const CROUCH_GAP := 0.0       ## accroupi : facteur de l'écart des pas (0 : aucune trace)
const BLOOD_LIGHT := 90.0     ## PV sous lesquels on perd quelques gouttes
const BLOOD_UNDER := 50.0     ## PV sous lesquels on saigne en marchant
const BLOOD_HEAVY := 25.0     ## PV sous lesquels on saigne beaucoup
const HEAVY_GAP := 0.45       ## ... et l'écart des gouttes est ainsi réduit
const SLEEP_GAP := 2.0        ## combattant endormi, loin des humains : traces plus espacées
const LEAP := 4.0             ## plus loin que l'écart de tant : pas une marche continue
const AIRBORNE := 0.6         ## pieds plus haut que le sol : aucune trace
const RIVER_MARGIN := 2.0     ## distance au lit d'une rivière : c'est encore de l'eau
const CAPACITY := 8192        ## au-delà, la plus ancienne trace est remplacée
const CELL := 24.0            ## côté des cases de recherche

var clock := 0.0              ## « usure » : avance comme le temps, plus vite sous la pluie
var count := 0                ## traces posées depuis le début

var _pos := PackedVector3Array()
var _way := PackedFloat32Array()   ## sens de marche, comme Fighter.heading
var _born := PackedFloat32Array()  ## usure à la pose
var _kind := PackedByteArray()     ## indice dans KINDS
var _owner := PackedInt32Array()   ## ne quitte jamais le serveur
var _cells := {}                   ## Vector2i -> numéros, du plus ancien au plus récent
var _last := {}                    ## (combattant, sorte) -> place de sa dernière trace
var _names: Array = KINDS.keys()


func setup() -> void:
	clock = 0.0
	count = 0
	_pos.resize(CAPACITY)
	_way.resize(CAPACITY)
	_born.resize(CAPACITY)
	_kind.resize(CAPACITY)
	_owner.resize(CAPACITY)
	_cells.clear()
	_last.clear()


## sim : MatchSim ; moved : ceux qui ont avancé à ce tic.
func step(sim: RefCounted, moved: Array[Fighter]) -> void:
	clock += Rules.TICK * (1.0 + float(sim.sky.rain) * (RAIN_FADE - 1.0))
	for f in moved:
		# Ni les bêtes ni les habitants : des centaines, et ils noieraient les pistes.
		if f.kind != "" or not f.alive or f.speed < 0.5 or f.aboard != null:
			continue
		var spacing := SLEEP_GAP if not f.awake and not f.human else 1.0
		if f.mount != null:
			_walk(sim, f, "hoof", spacing)
		elif not f.crouched:
			_walk(sim, f, "foot", spacing)
		elif CROUCH_GAP > 0.0:
			_walk(sim, f, "foot", spacing * CROUCH_GAP)
		# Plus on est blessé, plus on saigne. Les bots ne suivent que « blood ».
		if f.hp < BLOOD_UNDER:
			_walk(sim, f, "blood", spacing * (HEAVY_GAP if f.hp < BLOOD_HEAVY else 1.0))
		elif f.hp < BLOOD_LIGHT:
			_walk(sim, f, "blood_light", spacing)
		if f.hp < BLOOD_HEAVY:
			_walk(sim, f, "blood_heavy", spacing)


func _walk(sim: RefCounted, f: Fighter, kind: String, spacing: float) -> void:
	var index := _names.find(kind)
	var key := f.id * KINDS.size() + index
	var at := Vector2(f.pos.x, f.pos.z)
	if not _last.has(key):
		_last[key] = at
		return
	var from: Vector2 = _last[key]
	var gap: float = float(KINDS[kind].gap) * spacing
	var dist := from.distance_to(at)
	if dist < gap:
		return
	_last[key] = at
	if dist <= gap + LEAP and can_mark(sim, f.pos):
		add(kind, f.pos, atan2(from.x - at.x, from.y - at.y), f.id)


## Le sol garde-t-il une marque ici ? Ni dans l'eau, ni sur un pont, ni dans une maison,
## ni en l'air.
func can_mark(sim: RefCounted, pos: Vector3) -> bool:
	var data: RefCounted = sim.data
	if data.height_at(pos.x, pos.z) < 0.0 or data.river_dist[data.index_at(pos.x, pos.z)] < RIVER_MARGIN:
		return false
	if sim.ground.on_bridge(pos.x, pos.z) or not sim.ground.homes.at(pos.x, pos.z).is_empty():
		return false
	return pos.y <= sim.ground.ground_y(pos.x, pos.z) + AIRBORNE


func add(kind: String, pos: Vector3, way: float, owner: int) -> void:
	var slot := count % CAPACITY
	if count >= CAPACITY: # la plus ancienne cède sa place
		var old: Array = _cells.get(_cell(_pos[slot]), [])
		if not old.is_empty() and old[0] == count - CAPACITY:
			old.pop_front()
	_pos[slot] = pos
	_way[slot] = way
	_born[slot] = clock
	_kind[slot] = _names.find(kind)
	_owner[slot] = owner
	var key := _cell(pos)
	if not _cells.has(key):
		_cells[key] = []
	_cells[key].append(count)
	count += 1


static func _cell(pos: Vector3) -> Vector2i:
	return Vector2i(floori(pos.x / CELL), floori(pos.z / CELL))


## Encore visible ?
func _fresh(id: int) -> bool:
	var slot := id % CAPACITY
	return id >= count - CAPACITY and clock - _born[slot] < float(KINDS[_names[_kind[slot]]].life)


## Numéros des traces encore visibles à moins de radius (distance horizontale).
func ids_near(pos: Vector3, radius: float) -> PackedInt32Array:
	var found := PackedInt32Array()
	for cx in range(floori((pos.x - radius) / CELL), floori((pos.x + radius) / CELL) + 1):
		for cz in range(floori((pos.z - radius) / CELL), floori((pos.z + radius) / CELL) + 1):
			var list: Variant = _cells.get(Vector2i(cx, cz))
			if list == null:
				continue
			while not list.is_empty() and not _fresh(list[0]):
				list.pop_front()
			for id: int in list:
				var p := _pos[id % CAPACITY]
				if (p.x - pos.x) * (p.x - pos.x) + (p.z - pos.z) * (p.z - pos.z) <= radius * radius \
						and _fresh(id):
					found.append(id)
	return found


## {kind, pos, way, born, owner}
func info(id: int) -> Dictionary:
	var slot := id % CAPACITY
	return {"kind": _names[_kind[slot]], "pos": _pos[slot], "way": _way[slot], "born": _born[slot],
			"owner": _owner[slot]}


## La plus récente trace proche, posée après l'usure « since » : d'un combattant donné
## (owner), ou d'une sorte donnée ; {} sinon. « skip » : numéros de combattants ignorés.
func latest(pos: Vector3, radius: float, since: float, owner := 0, kind := "",
		skip: Array = []) -> Dictionary:
	var best := -1
	for id in ids_near(pos, radius):
		var slot := id % CAPACITY
		if id <= best or _born[slot] < since or (owner != 0 and _owner[slot] != owner) \
				or (kind != "" and _names[_kind[slot]] != kind) or _owner[slot] in skip:
			continue
		best = id
	return {} if best < 0 else info(best)


## Les traces proches que ce joueur n'a pas encore reçues ({} s'il n'y en a pas), sauf
## celles de son équipe (« mine » : numéros) : on ne piste pas son allié par erreur. « sent » : sa mémoire (new_sent). Aucun nom ni numéro n'est envoyé.
func message(pos: Vector3, mine: Array, sent: Array) -> Dictionary:
	var reach := 0.0
	for spec: Dictionary in KINDS.values():
		reach = maxf(reach, spec.see)
	var at := PackedVector3Array()
	var way := PackedFloat32Array()
	var born := PackedFloat32Array()
	var kind := PackedByteArray()
	for id in ids_near(pos, reach):
		var slot := id % CAPACITY
		var p := _pos[slot]
		if sent[slot] == id or _owner[slot] in mine \
				or Vector2(p.x - pos.x, p.z - pos.z).length() > float(KINDS[_names[_kind[slot]]].see):
			continue
		sent[slot] = id
		at.append(p)
		way.append(_way[slot])
		born.append(_born[slot])
		kind.append(_kind[slot])
	return {} if at.is_empty() else {"k": "tracks", "at": at, "way": way, "born": born, "kind": kind}


static func new_sent() -> Array:
	var sent := []
	sent.resize(CAPACITY)
	sent.fill(-1)
	return sent
