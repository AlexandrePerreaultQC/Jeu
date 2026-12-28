extends RefCounted
## Qui dit quoi, et quand. Tout se calcule chez le joueur, d'après ce que son client sait
## déjà : rien de plus sur le réseau, et le serveur n'en sait rien. Les bots n'entendent
## rien. Aucun nœud : speech_view.gd affiche, les tests s'en servent tels quels.
##
## Une parole ne trahit personne : seul mon personnage peut être interpellé, et seulement
## si l'habitant le perçoit (ni caché, devant lui, sans mur, accroupi de plus près). Les
## remarques et conversations sont tirées du numéro d'île, de l'habitant et de l'heure de
## la partie : deux joueurs voisins lisent les mêmes.

const Language := preload("res://src/text/language.gd")
const IslandData := preload("res://src/world/island_data.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const Weather := preload("res://src/world/weather.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const Folk := preload("res://src/creatures/folk.gd")
const Lines := preload("res://src/dialogue/lines.gd")
const Characters := preload("res://src/dialogue/characters.gd")
const TalkRules := preload("res://src/dialogue/talk_rules.gd")
const Voice := preload("res://src/dialogue/voice.gd")

signal said(bubble: Dictionary) ## une réplique commence

## Répliques à l'écran : {id, name, trade, text, line, situation, cry, priority, start, until,
## syllables (sa voix, voice.gd), target (Vector3 vers qui il se tourne, INF : personne),
## partner (numéro de qui l'écoute, 0 sinon)}
var bubbles: Array[Dictionary] = []

var ground: SimGround
var _data: IslandData
var _client: MatchClient
var _weather := Weather.new()
var _seed := 0
var _clock := 0.0
var _think := 0.0
var _speakers := {}             ## numéro -> mémoire de cet habitant
var _recent: Array[String] = []
var _talks: Array[Dictionary] = [] ## conversations : {a, b, lines, next, at}
var _fights: Array[Dictionary] = [] ## {pos, until}
var _busy := {}                 ## numéro -> instant jusqu'où il se bat
var _events: Array[Array] = []  ## [situation, numéro ou 0] en attente
var _greet_at := -INF
var _warn_at := {}              ## sorte d'avertissement -> instant du dernier
var _wanted_at := -INF
var _calm_at := -INF
var _music_at := -INF
var _ambient_at := -INF
var _chat_at := -INF
var _gates_at := -INF
var _gates_were := false
var _over := false
# Moi, au dernier tour.
var _me := Vector3.ZERO
var _alive := false
var _crouched := false
var _sky := {}
var _time := 0.0


func setup(data: IslandData, client: MatchClient, walls: SimGround = null) -> void:
	_data = data
	_client = client
	_seed = data.seed_value
	ground = walls
	if ground == null:
		ground = SimGround.new()
		ground.setup(data)
	_weather.setup(data.seed_value, client.match_seed, data.settings)
	_gates_were = client.gates_open
	client.crime_seen.connect(func(crime: String) -> void: _events.append([crime, 0])) # theft, assault
	client.traded.connect(func() -> void: _events.append(["after_trade", client.me.trade.get("id", 0)]))
	client.fighter_attacked.connect(func(id: int, _weapon: String) -> void: _violence(id))
	client.fighter_hurt.connect(func(id: int, by: int, _amount: float) -> void:
		if by > 0: # la brume n'est pas un combat
			_violence(id)
			_violence(by))
	client.creature_slain.connect(func(id: int, _by: int, _kind: String) -> void: _silence(id))
	client.match_over.connect(func(_winner: int) -> void:
		_over = true
		clear())


func clear() -> void:
	bubbles.clear()
	_talks.clear()
	_events.clear()


## delta : temps écoulé ; at : mes pieds (ou la caméra, mort) ; crouched : accroupi.
func update(delta: float, at: Vector3, crouched: bool) -> void:
	_clock += delta
	_me = at
	_crouched = crouched
	_alive = _client.me.alive
	_time = _client.time
	if _over:
		return
	_drop_old()
	_think -= delta
	if _think > 0.0:
		return
	_think = TalkRules.THINK
	ground.gates_open = _client.gates_open
	_sky = _weather.at(_time)
	if _client.gates_open and not _gates_were:
		_gates_at = _clock
	_gates_were = _client.gates_open
	_fights = _fights.filter(func(f: Dictionary) -> bool: return f.until > _clock)
	var near := _near()
	_answer_events(near)
	if _alive:
		_address(near)
	_continue_talks()
	# Dans l'ordre des numéros : le même chez tous les joueurs, où qu'ils soient.
	var order := near.duplicate()
	order.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.id < b.id)
	_chat(order)
	_ambient(order)


# --- Qui peut parler ------------------------------------------------------------

## Les habitants qui ont des répliques, à portée d'oreille, du plus proche au plus loin.
func _near() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for info: Dictionary in _client.creatures.values():
		if Lines.ROLES.has(info.kind) and info.pos.distance_to(_me) <= TalkRules.HEAR:
			out.append(info)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return a.pos.distance_squared_to(_me) < b.pos.distance_squared_to(_me))
	return out


func speaker(info: Dictionary) -> Dictionary:
	if not _speakers.has(info.id):
		var made := Characters.of(_seed, info.id, Folk.entry(info.kind, info.get("breed", 0)))
		made.merge({"recent": [], "greeted": -INF, "hailed": -INF, "warned": {}, "slot": -1,
				"chat_slot": -1})
		_speakers[info.id] = made
	return _speakers[info.id]


## Libre de parler : vivant, à pied, ne se battant pas. Un cri est permis à qui court.
func free_to_talk(info: Dictionary, cry := false) -> bool:
	if info.get("sleep", false) or info.get("rider", 0) != 0 or info.get("stagger", false) or info.get("guard", false):
		return false
	if _busy.get(info.id, -INF) > _clock:
		return false
	return cry or float(info.get("speed", 0.0)) <= TalkRules.TALK_SPEED


## Cet habitant me perçoit-il, à moins de `reach` m ? Mêmes règles qu'un témoin : devant
## lui ou tout près, sans mur ; accroupi de plus près ; caché, jamais. as_witness : juge
## comme le serveur juge un témoin, que la nuit, le temps et la hauteur ne gênent pas.
func perceives(info: Dictionary, reach: float, as_witness := false) -> bool:
	if not _alive or _client.me.get("hidden", false) or info.get("sleep", false):
		return false
	var to := Vector2(_me.x - info.pos.x, _me.z - info.pos.z)
	var low := Rules.CROUCH_WITNESS if _crouched else 1.0
	var gap := to.length()
	if gap > reach * low:
		return false
	if not as_witness and (gap > reach * low * Weather.sight(_sky) or absf(_me.y - info.pos.y) > 3.0):
		return false
	if gap > Creatures.WITNESS_NEAR * low:
		var ahead := Vector2(0, -1).rotated(-float(info.heading))
		if absf(ahead.angle_to(to)) > deg_to_rad(Creatures.WITNESS_ANGLE):
			return false
	var eye := Vector3.UP * TalkRules.EYE
	return ground.line_clear(info.pos + eye, _me + eye)


func _speaking(id: int) -> bool:
	return bubbles.any(func(b: Dictionary) -> bool: return b.id == id) \
			or _talks.any(func(t: Dictionary) -> bool: return t.a == id or t.b == id)


static func _is_guard(info: Dictionary) -> bool:
	return Creatures.KINDS[info.kind].temper == "guard"


# --- Ce qui me vise -------------------------------------------------------------

func _answer_events(near: Array[Dictionary]) -> void:
	for event: Array in _events:
		var situation: String = event[0]
		var rule: Dictionary = TalkRules.SITUATIONS[situation]
		var chosen := {}
		for info in near:
			if not free_to_talk(info, rule.get("cry", false)):
				continue
			if situation == "after_trade":
				# Le marchand avec qui je viens de traiter.
				if info.id == event[1] or (event[1] == 0 and info.kind in ["pedlar", "merchant"]
						and perceives(info, rule.range)):
					chosen = info
					break
			elif perceives(info, rule.range):
				if chosen.is_empty() or (_is_guard(info) and not _is_guard(chosen)):
					chosen = info
		if not chosen.is_empty():
			say(chosen, situation, _me)
	_events.clear()


## Avertissements des gardes, cris, puis saluts et appels. Une seule réplique par tour.
func _address(near: Array[Dictionary]) -> void:
	var me: Dictionary = _client.me
	var held: String = me.weapons[me.slot]
	var armed := held != "" and held != "fists" and not Rules.is_weaponless(held) # un luth n'inquiète personne
	if me.wanted:
		if _clock - _wanted_at >= TalkRules.WANTED_GAP:
			for info in near:
				if free_to_talk(info, true) and not _speaking(info.id) \
						and perceives(info, TalkRules.SITUATIONS.wanted.range):
					if say(info, "wanted", _me):
						_wanted_at = _clock
					return
		return # ni bonjour ni marchandage à un hors-la-loi
	if me.has("air") and _clock - _music_at >= TalkRules.MUSIC_GAP:
		var tune := "music_armed" if _weapon_on_back(me) else "music"
		for info in near:
			if free_to_talk(info) and not _speaking(info.id) \
					and perceives(info, TalkRules.SITUATIONS[tune].range):
				if say(info, tune, _me):
					_music_at = _clock
					return
	var due: Array[String] = [] # avertissements mérités, dans l'ordre de TalkRules.WARNINGS
	var deserved := {"warn_chest": _tempted(), "warn_weapon": armed}
	for situation in TalkRules.WARNINGS:
		if deserved[situation]:
			due.append(situation)
	if _warn(near, due):
		return
	for info in near:
		if not free_to_talk(info) or _speaking(info.id):
			continue
		var who := speaker(info)
		# Tant que je reste dans ses parages, il se souvient de m'avoir salué.
		if _clock - who.greeted < TalkRules.REGREET:
			who.greeted = _clock
		if _is_guard(info):
			# Qui a de quoi me reprendre ne me salue pas.
			if due.any(func(s: String) -> bool:
					return perceives(info, TalkRules.SITUATIONS[s].range, true)):
				continue
		elif armed and perceives(info, TalkRules.FEAR_WEAPON) \
				and _clock - who.warned.get("fear", -INF) >= TalkRules.WARN_AGAIN:
			if say(info, "fear", _me):
				who.warned["fear"] = _clock
				return
			continue
		_greet(info, who)


## Un garde me prévient. Chaque sorte d'avertissement a ses propres délais : avoir été
## repris pour une arme ne dispense pas d'être prévenu devant un coffre.
func _warn(near: Array[Dictionary], due: Array[String]) -> bool:
	for situation in due:
		if _clock - _warn_at.get(situation, -INF) < TalkRules.WARN_GAP:
			continue
		for info in near:
			if not _is_guard(info) or not free_to_talk(info) or _warning(info.id, situation):
				continue
			var who := speaker(info)
			if _clock - who.warned.get(situation, -INF) >= TalkRules.WARN_AGAIN \
					and perceives(info, TalkRules.SITUATIONS[situation].range, true) \
					and say(info, situation, _me):
				_warn_at[situation] = _clock
				who.warned[situation] = _clock
				return true
	return false


## Est-il déjà en train de prononcer un avertissement aussi grave ou plus grave ?
func _warning(id: int, situation: String) -> bool:
	var rank := TalkRules.WARNINGS.find(situation)
	return bubbles.any(func(b: Dictionary) -> bool:
		var other := TalkRules.WARNINGS.find(b.situation)
		return b.id == id and other >= 0 and other <= rank)


func _greet(info: Dictionary, who: Dictionary) -> void:
	if _clock - _greet_at < TalkRules.GREET_GAP:
		return
	var seller: bool = Creatures.KINDS[info.kind].has("stall")
	var fresh: bool = who.greeted == -INF or _clock - who.greeted >= TalkRules.REGREET
	var situation := ""
	if fresh:
		if _client.me.get("crown", false):
			situation = "crown"
		elif _client.me.get("mount", "") != "":
			situation = "mounted"
		elif seller:
			situation = "hail"
		elif _is_guard(info) and _clock - _calm_at >= TalkRules.CALM_GAP \
				and _roll(info.id, int(_time / TalkRules.PERIOD)) < TalkRules.CALM_SHARE:
			situation = "calm"
		else:
			situation = "welcome"
	elif seller and _client.me.trade.is_empty() and _clock - who.hailed >= TalkRules.HAIL_AGAIN \
			and _client.me.get("mount", "") == "":
		situation = "hail"
	if situation == "" or not perceives(info, TalkRules.SITUATIONS[situation].range):
		return
	if say(info, situation, _me):
		_greet_at = _clock
		who.greeted = _clock
		if seller:
			who.hailed = _clock
		if situation == "calm":
			_calm_at = _clock


## Une arme qui frappe rangée dans l'autre case ?
static func _weapon_on_back(me: Dictionary) -> bool:
	var other: String = me.weapons[1 - int(me.slot)]
	return other != "" and not Rules.is_weaponless(other)


## Suis-je près de ce qui appartient au village ?
func _tempted() -> bool:
	if _client.me.chest_near.get("owned", false):
		return true
	for item: Dictionary in _client.loot.values():
		if item.get("owner", -1) >= 0 and item.pos.distance_to(_me) <= TalkRules.OWNED_NEAR:
			return true
	return false


# --- Remarques et conversations ---------------------------------------------------

## Un nombre entre 0 et 1, le même chez tous les joueurs.
func _roll(id: int, slot: int, salt := 0) -> float:
	return float(posmod(hash([_seed, _client.match_seed, id, slot, salt]), 10007)) / 10007.0


## Deux voisins arrêtés engagent la conversation.
func _chat(near: Array[Dictionary]) -> void:
	for info in near:
		if _clock - _chat_at < TalkRules.CHAT_GAP:
			return
		var t: float = _time + _roll(info.id, 0, 6) * TalkRules.CHAT_PERIOD
		var slot := int(t / TalkRules.CHAT_PERIOD)
		var who := speaker(info)
		if who.chat_slot == slot:
			continue
		who.chat_slot = slot
		if _roll(info.id, slot, 7) >= TalkRules.CHAT_CHANCE * float(who.talk) \
				or not _standing(info) or not free_to_talk(info) or _speaking(info.id):
			continue
		var partner := _partner(info, near)
		if not partner.is_empty() and _start_talk(info, partner, slot):
			_chat_at = _clock
			_ambient_at = _clock


func _ambient(near: Array[Dictionary]) -> void:
	for info in near:
		var t: float = _time + _roll(info.id, 0, 1) * TalkRules.PERIOD
		var slot := int(t / TalkRules.PERIOD)
		var who := speaker(info)
		if who.slot == slot:
			continue
		# L'occasion se prend à son heure : la même chez tous.
		if fposmod(t, TalkRules.PERIOD) > 1.5:
			continue
		who.slot = slot
		if _roll(info.id, slot, 2) >= TalkRules.AMBIENT_CHANCE * float(who.talk):
			continue
		if _clock - _ambient_at < TalkRules.AMBIENT_GAP or not free_to_talk(info) or _speaking(info.id):
			continue
		var topic := _topic(info, slot)
		if say(info, topic if topic != "" else "idle", Vector3.INF, slot):
			_ambient_at = _clock


## Ce qui se passe autour de lui, "" s'il n'y a rien à dire.
func _topic(info: Dictionary, slot: int) -> String:
	var role: String = Lines.ROLES[info.kind][0]
	if _beast_near(info.pos) and role in TalkRules.SITUATIONS.fear.roles:
		return "fear"
	for fight: Dictionary in _fights:
		if fight.pos.distance_to(info.pos) <= TalkRules.FIGHT_NEAR:
			return "fight"
	var mist: Dictionary = _client.mist
	var edge: float = float(mist.radius) - Vector2(info.pos.x, info.pos.z).length()
	var topics: Array[String] = []
	if edge < TalkRules.MIST_NEAR:
		topics.append("mist")
	if _clock - _gates_at < TalkRules.GATES_SECONDS:
		topics.append("gates")
	if _sky.get("rain", 0.0) >= TalkRules.RAIN:
		topics.append("rain")
	if _sky.get("night", 0.0) >= TalkRules.NIGHT:
		topics.append("night")
	if topics.is_empty() or _roll(info.id, slot, 3) >= TalkRules.TOPIC_SHARE:
		return ""
	return topics[int(_roll(info.id, slot, 4) * topics.size())]


func _beast_near(at: Vector3) -> bool:
	for info: Dictionary in _client.creatures.values():
		var stats: Dictionary = Creatures.KINDS[info.kind]
		if stats.temper == "hunter" and not stats.has("domain") \
				and info.pos.distance_to(at) <= TalkRules.BEAST_NEAR:
			return true
	return false


func _partner(info: Dictionary, near: Array[Dictionary]) -> Dictionary:
	var found := {}
	var best := TalkRules.PARTNER
	var eye := Vector3.UP * TalkRules.EYE
	for other in near:
		var gap: float = other.pos.distance_to(info.pos)
		if other.id != info.id and gap < best and _standing(other) and free_to_talk(other) \
				and not _speaking(other.id) \
				and ground.line_clear(info.pos + eye, other.pos + eye):
			best = gap
			found = other
	return found


## Arrêté : on ne lance pas une conversation en se croisant.
static func _standing(info: Dictionary) -> bool:
	return float(info.get("speed", 0.0)) < TalkRules.STANDING


func _start_talk(a: Dictionary, b: Dictionary, slot: int) -> bool:
	var pool: Array[Dictionary] = []
	for talk: Dictionary in Lines.CHATTER:
		if Lines.ROLES[a.kind][0] in talk.get("who", Lines.FAMILIAR) \
				and Lines.ROLES[b.kind][0] in talk.get("with", Lines.FAMILIAR) \
				and talk.lines.all(_holds):
			pool.append(talk)
	if pool.is_empty():
		return false
	var at := int(_roll(a.id, slot, 5) * pool.size())
	for k in pool.size():
		var lines: Array = pool[(at + k) % pool.size()].lines
		if not lines[0] in _recent:
			_talks.append({"a": a.id, "b": b.id, "lines": lines, "next": 0, "at": _clock})
			_continue_talks()
			return true
	return false


func _continue_talks() -> void:
	for k in range(_talks.size() - 1, -1, -1):
		var talk := _talks[k]
		var a: Dictionary = _client.creatures.get(talk.a, {})
		var b: Dictionary = _client.creatures.get(talk.b, {})
		if a.is_empty() or b.is_empty() or not free_to_talk(a) or not free_to_talk(b) \
				or a.pos.distance_to(b.pos) > TalkRules.PARTNER_LOST:
			_talks.remove_at(k)
			continue
		if _clock < talk.at:
			continue
		if talk.next >= talk.lines.size():
			_talks.remove_at(k)
			continue
		var mine: Dictionary = a if talk.next % 2 == 0 else b
		var other: Dictionary = b if talk.next % 2 == 0 else a
		var text: String = talk.lines[talk.next]
		if not _show(mine, "chatter", text, TalkRules.CHATTER_PRIORITY, false, other.pos, other.id):
			_talks.remove_at(k)
			continue
		talk.next += 1
		talk.at = _clock + duration(text) + TalkRules.PAUSE


# --- Dire -----------------------------------------------------------------------

static func duration(text: String) -> float:
	return TalkRules.BASE_SECONDS + TalkRules.PER_SIGN * text.length()


## Les répliques d'un habitant pour cette situation : celles de ses rôles, les communes et
## celles de son caractère. Vide si la situation ne le concerne pas.
static func pool(kind: String, trait_key: String, situation: String) -> Array[String]:
	var out: Array[String] = []
	var table: Dictionary = Lines.LINES[situation]
	for role: String in Lines.ROLES.get(kind, []):
		if role in TalkRules.SITUATIONS[situation].roles:
			out.append_array(table.get(role, []))
	if out.is_empty():
		return out
	out.append_array(table.get("any", []))
	out.append_array(Lines.TRAIT_LINES.get(trait_key, {}).get(situation, []))
	return out


## La situation présente ne contredit-elle pas cette réplique ? (Lines.WHEN)
func _holds(text: String) -> bool:
	var facts := {"night": _sky.get("night", 0.0), "rain": _sky.get("rain", 0.0),
			"fog": _sky.get("fog", 0.0), "gates": 1.0 if _client.gates_open else 0.0}
	for need: String in Lines.WHEN.get(text, []):
		var rule: Array = TalkRules.NEEDS[need]
		if facts[rule[0]] > rule[1]:
			return false
	return true


## Fait dire à cet habitant une réplique qu'on n'a pas entendue depuis un moment. Faux s'il
## n'en a pas de neuve ou si les bulles sont prises par plus important. slot : pour que
## tous les joueurs tirent la même (-1 : au fil de sa mémoire).
func say(info: Dictionary, situation: String, target: Vector3, slot := -1) -> bool:
	var who := speaker(info)
	var lines: Array[String] = pool(info.kind, who.trait, situation).filter(_holds)
	if lines.is_empty():
		return false
	var at := posmod(hash([_seed, _client.match_seed, info.id, slot if slot >= 0 else who.recent.size(),
			situation, int(_time / TalkRules.PERIOD)]), lines.size())
	var rule: Dictionary = TalkRules.SITUATIONS[situation]
	var cry: bool = rule.get("cry", false)
	for k in lines.size():
		var text := lines[(at + k) % lines.size()]
		if not text in _recent and not text in who.recent:
			return _show(info, situation, text, rule.priority, cry, target)
	if int(rule.priority) < 7: # rien de neuf : il se tait
		return false
	# Un avertissement ou un cri doit toujours partir : la plus ancienne revient.
	var oldest := ""
	for text in lines:
		if not bubbles.any(func(b: Dictionary) -> bool: return b.line == text) \
				and (oldest == "" or _recent.rfind(text) < _recent.rfind(oldest)):
			oldest = text
	return oldest != "" and _show(info, situation, oldest, rule.priority, cry, target)


func _show(info: Dictionary, situation: String, text: String, priority: int, cry: bool,
		target: Vector3, partner := 0) -> bool:
	# Une seule bulle par habitant, et pas plus que MAX_BUBBLES : la moins importante cède.
	var replaced := -1
	for k in bubbles.size():
		if bubbles[k].id == info.id:
			if bubbles[k].priority > priority:
				return false
			replaced = k
	if replaced < 0 and bubbles.size() >= TalkRules.MAX_BUBBLES:
		for k in bubbles.size():
			if bubbles[k].priority < priority and (replaced < 0 or bubbles[k].priority < bubbles[replaced].priority):
				replaced = k
		if replaced < 0:
			return false
	if replaced >= 0:
		bubbles.remove_at(replaced)
	var who := speaker(info)
	who.recent.append(text)
	if who.recent.size() > TalkRules.RECENT_PER_SPEAKER:
		who.recent.pop_front()
	_recent.append(text)
	if _recent.size() > TalkRules.RECENT:
		_recent.pop_front()
	var trades: Dictionary = Lines.TRADES_FEMININE if who.feminine else Lines.TRADES
	# « line » : la réplique en français, la clé ; « text » : ce qu'on lit.
	var bubble := {"id": info.id, "name": who.name, "trade": Language.t(trades[Lines.ROLES[info.kind][0]]),
			"text": Language.t(text), "line": text, "situation": situation, "cry": cry, "priority": priority, "start": _clock,
			"until": _clock + duration(text), "syllables": Voice.of(who, text, situation, duration(text)),
			"target": target, "partner": partner}
	bubbles.append(bubble)
	said.emit(bubble)
	return true


## Secondes depuis qu'une réplique a commencé.
func since(bubble: Dictionary) -> float:
	return _clock - float(bubble.start)


func _drop_old() -> void:
	for k in range(bubbles.size() - 1, -1, -1):
		var b := bubbles[k]
		var info: Dictionary = _client.creatures.get(b.id, {})
		if _clock >= b.until or info.is_empty() or not free_to_talk(info, b.cry):
			bubbles.remove_at(k)


## Un coup donné ou reçu : les intéressés se taisent, les voisins en parleront.
func _violence(id: int) -> void:
	var pos: Variant = null
	if _client.creatures.has(id):
		_silence(id)
		pos = _client.creatures[id].pos
	elif _client.fighters.has(id):
		pos = _client.fighters[id].pos
	elif id == _client.my_id:
		pos = _me
	if pos != null:
		_fights.append({"pos": pos, "until": _clock + TalkRules.FIGHT_SECONDS})


func _silence(id: int) -> void:
	_busy[id] = _clock + TalkRules.BUSY_SECONDS
	bubbles = bubbles.filter(func(b: Dictionary) -> bool: return b.id != id)
