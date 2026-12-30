extends Node3D
## Un mini-boss : sa silhouette (SHAPES), sa vie, et surtout ses attaques annoncées au sol. Où on le voit :
## boss_path.gd ; ses pas et son souffle : boss_motion.gd ; ses gestes : boss_gestures.gd ; la pose qui en
## sort : boss_posture.gd ; son buste souple : boss_flex.gd. Ici, on pose les pièces et on soulève la poussière.
## Mêmes méthodes que les autres vues de créatures (creatures_view.gd).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Body := preload("res://src/view/body_parts.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")
const Dust := preload("res://src/view/dust.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")
const BossMotion := preload("res://src/view/boss_motion.gd")
const WindedMark := preload("res://src/view/winded_mark.gd")
const WakeMarks := preload("res://src/view/wake_marks.gd")
const Hinges := preload("res://src/view/hinges.gd")
const BossPath := preload("res://src/view/boss_path.gd")
const BossPosture := preload("res://src/view/boss_posture.gd")
const BossFlex := preload("res://src/view/boss_flex.gd")
const Footing := preload("res://src/view/footing.gd")
const BodyLights := preload("res://src/view/body_lights.gd")
const Tether := preload("res://src/view/tether.gd")

## model : nom de son image et début du nom de ses pièces (tools/concepts/ia) ; size : facteur de
## taille ; arm : [écart à l'axe, hauteur de l'épaule] ; hip : [écart, hauteur] ; held : son arme ;
## club : la pièce de son arme à lui, avec son image ; lights : ses lumières (body_lights.gd, repère
## du modèle à la taille 1) ; on : ce qui les porte, la poitrine sinon « head » (sa tête), « hands » (une à
## chaque main) ou « held » (son arme) ; open : il vit dehors, le jour les adoucit ; rest : sa pose à
## lui au repos et en marche (REST de boss_gestures.gd sinon).
const DRAGS := {"wrist": -2.7, "down": 1.0, "around": 2.75, "lean": -0.10, "head": 0.06, "elbow_r": 0.15, "elbow_l": 0.45, "dip": 0.05} ## il traîne sa massue derrière lui
const LOW_GUARD := {"r": Vector3(0.18, 0, 0.06), "wrist": -0.62, "elbow_r": 0.55, "elbow_l": 0.35} ## l'épée basse, pointe devant
const CASTS := {"r": Vector3(0.30, 0, 0.22), "l": Vector3(0.30, 0, -0.22), "elbow_r": 0.85, "elbow_l": 0.85, "lean": -0.06, "head": 0.04} ## les mains ouvertes devant lui
const SHAPES := {
	# Les trois trolls : mêmes mesures et mêmes gestes, chacun son allure, sa massue et ses lumières.
	"troll": {"model": "troll_mousse", "size": 2.55, "arm": [0.52, 1.35], "hip": [0.22, 0.7], "rest": DRAGS,
			"held": "troll_club", "club": "massue_mousse", "lights": [ # la pierre gravée sur son torse
			{"at": Vector3(-0.07, 1.16, -0.40), "color": Color(0.35, 1.0, 0.9), "energy": 0.8, "range": 2.0}]},
	"troll_epaves": {"model": "troll_epaves", "size": 2.55, "arm": [0.52, 1.35], "hip": [0.22, 0.7], "rest": DRAGS,
			"held": "troll_club", "club": "massue_epaves", "lights": [ # sa lanterne
			{"at": Vector3(-0.12, 1.74, -0.54), "color": Color(1.0, 0.70, 0.38), "energy": 1.8, "range": 3.5, "flicker": true}]},
	"troll_clochers": {"model": "troll_clochers", "size": 2.55, "arm": [0.52, 1.35], "hip": [0.22, 0.7], "rest": DRAGS,
			"held": "troll_club", "club": "massue_clochers", "lights": [ # les bougies de son clocher
			{"at": Vector3(0.0, 2.04, 0.28), "color": Color(1.0, 0.66, 0.34), "energy": 1.7, "range": 3.8, "flicker": true},
			{"at": Vector3(0.02, 1.94, -0.20), "color": Color(1.0, 0.66, 0.34), "energy": 1.1, "range": 2.8, "on": "head", "flicker": true}]},
	# Les deux sorciers : l'un porte ses pierres levées, l'autre ses plumes et ses feux follets.
	"sorcerer": {"model": "sorcier_menhirs", "size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "rest": CASTS, "held": "", "open": true, "lights": [
			{"at": Vector3(0.0, 1.95, 0.02), "color": Color(0.25, 0.62, 1.0), "energy": 1.5, "range": 1.7},
			{"at": Vector3(0.0, -0.80, -0.16), "color": Color(0.25, 0.62, 1.0), "energy": 0.9, "range": 1.3, "on": "hands"}]},
	"raven": {"model": "sorcier_corbeau", "size": 1.3, "arm": [0.34, 1.38], "hip": [0.13, 0.7], "rest": CASTS, "held": "", "open": true, "lights": [
			{"at": Vector3(0.0, 1.62, -0.52), "color": Color(0.35, 1.0, 0.45), "energy": 1.0, "range": 1.3, "on": "head"},
			{"at": Vector3(0.0, -0.80, -0.16), "color": Color(0.35, 1.0, 0.45), "energy": 1.1, "range": 1.5,
					"on": "hands", "flicker": true}]},
	# L'idole de la météorite : la lave luit entre ses plaques de verre noir.
	"magma": {"model": "golem_obsidienne", "size": 2.45, "arm": [0.60, 1.40], "hip": [0.25, 0.70], "held": "",
			"rest": {"lean": -0.12, "head": 0.06, "elbow_r": 0.5, "elbow_l": 0.5, "dip": 0.05}, "open": true, "lights": [
			{"at": Vector3(0.0, 1.33, -0.55), "color": Color(1.0, 0.16, 0.12), "energy": 2.2, "range": 2.6, "flicker": true},
			{"at": Vector3(0.0, 1.94, 0.31), "color": Color(1.0, 0.16, 0.12), "energy": 1.8, "range": 2.6, "on": "head"},
			{"at": Vector3(0.0, -0.62, -0.30), "color": Color(1.0, 0.20, 0.13), "energy": 0.9, "range": 1.7, "on": "hands"}]},
	# Les trois chevaliers maudits : mêmes mesures, chacun son armure, son épée et sa lumière.
	"knight": {"model": "chevalier_gisant", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85], "rest": LOW_GUARD,
			"held": "sword", "club": "epee_gisant", "open": true, "lights": [ # le vitrail dans son dos, et ses fêlures
			{"at": Vector3(0.25, 1.79, 0.09), "color": Color(0.54, 0.30, 1.0), "energy": 1.4, "range": 1.7},
			{"at": Vector3(-0.25, 1.79, 0.09), "color": Color(0.54, 0.30, 1.0), "energy": 1.4, "range": 1.7},
			{"at": Vector3(0.0, 0.0, -0.45), "color": Color(0.63, 0.38, 1.0), "energy": 0.7, "range": 1.2, "on": "held"}]},
	"thorns": {"model": "chevalier_ronces", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85], "rest": LOW_GUARD,
			"held": "sword", "club": "epee_ronces", "open": true, "lights": [ # la rose de braise dans sa poitrine
			{"at": Vector3(-0.12, 1.21, -0.37), "color": Color(1.0, 0.29, 0.11), "energy": 1.7, "range": 1.7, "flicker": true},
			{"at": Vector3(0.0, 1.95, -0.22), "color": Color(1.0, 0.35, 0.13), "energy": 0.8, "range": 1.0, "on": "head"}]},
	"swords": {"model": "chevalier_epees", "size": 1.35, "arm": [0.42, 1.42], "hip": [0.16, 0.85], "rest": LOW_GUARD,
			"held": "sword", "club": "epee_neuvieme", "open": true, "lights": [ # le feu froid qui l'anime
			{"at": Vector3(0.0, 2.10, 0.07), "color": Color(0.13, 0.78, 0.85), "energy": 1.6, "range": 1.8, "on": "head", "flicker": true},
			{"at": Vector3(0.0, 1.45, 0.55), "color": Color(0.13, 0.78, 0.85), "energy": 1.6, "range": 1.8},
			{"at": Vector3(0.0, 0.0, -0.50), "color": Color(0.13, 0.78, 0.85), "energy": 0.9, "range": 1.3, "on": "held"}]},
}
const BAR := 10
const TURN := 10.0           ## vivacité du demi-tour, sans « turn » dans le catalogue
const EASE := 11.0           ## vivacité du retour à la marche
const CHAINED := 0.15        ## s : l'attaque suivante s'annonce à l'instant où celle-ci porte, à si peu près
const DEATH_SECONDS := 5.0
const FLAT := 0.92           ## en mourant, il touche le sol à cette part de sa chute
const DASH_SECONDS := BossPath.CHARGE_SECONDS
const DASH_PACE := 2.2       ## pendant une charge, il court à tant de fois son pas de marche
const HAND := Vector3(0, -0.72, 0) ## la poignée de son arme, sous l'épaule (à sa taille 1)
const HUG := 0.55            ## ce qu'il va lancer passe devant ses paumes de tant de sa demi-largeur
const LET_GO := 4.5          ## il lâche son arme pour prendre autre chose, puis la reprend (par seconde)
const GRIP := 0.4            ## le poignet suit cette part du pli du coude
const STANCE := 0.5          ## part du tassement d'un geste prise en fente, un pied devant
const LOOSE := 6.0           ## ses bras passent de la marche au geste, et retour (par seconde)
const STEADY := [0.5, 0.7]   ## la main armée se balance moins (part perdue) : son arme levée, traînée par terre
const RISEN := 1.15          ## à l'écran, il se lève un peu plus vite pour rattraper les nouvelles
const BENT := 1.4            ## m : marge d'affichage, son buste plié sort de sa boîte au repos
const LIGHT_FADE := 40.0     ## au-delà, ses lumières s'éteignent (m)
const DUST_EVERY := 1.6      ## en chargeant, un nuage de poussière tous les tant de mètres
const HEAVY := 1.9           ## à cette taille, ses chocs soulèvent toute la terre qu'ils peuvent (dust.gd)
const SIGHT := 1.0           ## m : un rocher plus haut que cela arrête son arme lancée (comme CHEST de boss_moves.gd)
const BAR_PIXEL := 0.008

var delay := 0.15
var dying := false

var _kind := ""
var _shape: Dictionary
var _joints: Dictionary      ## coudes, genoux et chevilles (hinges.gd)
var _figure: Node3D          ## tout son corps : il tourne sur lui-même, sort de terre
var _rig: Node3D             ## son bassin
var _body: MeshInstance3D    ## bassin, buste, tête et robe d'une seule maille
var _chest: Node3D           ## ce que porte sa poitrine : bras, lumières
var _crown: Node3D           ## … et sa tête
var _arms: Array[Node3D] = []
var _hands: Array[Node3D] = [] ## au bout de chaque bras : ce qu'il y porte de lumières
var _legs: Array[Node3D] = []
var _bar: Label3D
var _turn := 0.0
var _last_turn := 0.0
var _gesture := ""           ## geste d'attaque en cours (boss_gestures.gd)
var _elapsed := 0.0          ## secondes depuis son annonce
var _windup := 1.0
var _slammed := false        ## son arme a touché le sol, pour ce geste
var _rest: Dictionary = Gestures.REST ## sa pose à lui quand il n'attaque pas
var _pose: Dictionary = Gestures.REST
var _from: Dictionary = Gestures.REST ## pose au départ du geste
var _loose := 1.0            ## part de la marche dans ses bras, 0 pendant un geste
var _held: MeshInstance3D    ## l'arme au poing, s'il en a une
var _reach := 0.0            ## de sa poignée à son bout (m, taille 1)
var _tail := 0.0             ## … et à l'autre bout, derrière son poing
var _thick := 0.0            ## et ce que ce bout a sous son axe, posé au sol
var _tether := Tether.new()  ## … quand il la lance au bout d'une corde
var _prop: MeshInstance3D    ## ce qu'un geste lui met dans les mains
var _load := Transform3D.IDENTITY ## … tourné et mis à sa taille
var _bulk := 0.0             ## … sa demi-largeur (m, taille 1)
var _dropped := 0.0          ## part de son arme posée par terre pendant ce temps
var _lying := Transform3D.IDENTITY ## … où, dans le monde
var _path := BossPath.new()
var _motion := BossMotion.new()
var _posture := BossPosture.new()
var _flex: BossFlex
var _trod := Vector4.INF     ## où le relief a été lu, et tourné vers où
var _dead := 0.0
var _thuds := 0              ## en mourant : 1 à genoux, 2 au sol
var _dusted := 0.0           ## mètres de charge déjà semés de poussière
var _marks := ZoneMarks.new() ## les zones annoncées, au sol
var _winded := WindedMark.new()
var _wake := 1.0             ## part faite de son lever : 0 endormi, 1 debout (boss_wake.gd)
var _woken := 1.0            ## … à l'écran
var _wake_marks := WakeMarks.new()
var _lights := BodyLights.new()


func setup(info: Dictionary) -> void:
	_kind = info.kind
	_shape = SHAPES[Catalog.KINDS[_kind].figure]
	_rest = Gestures.REST.merged(_shape.get("rest", {}), true)
	_pose = _rest
	position = info.pos
	_path.start(position)
	_turn = info.get("heading", 0.0)
	rotation.y = _turn
	_last_turn = _turn
	_build()
	_marks.accent = _shape.lights[0].color
	add_child(_marks)
	var tall := float(Catalog.KINDS[_kind].tall)
	_winded.setup(_flex.mouth(), tall + 1.4, float(_shape.size), _crown)
	add_child(_winded)
	_wake_marks.setup(Catalog.KINDS[_kind].get("sleep", {}).get("how", ""), tall, _shape.lights[0].color)
	add_child(_wake_marks)
	_woken = info.get("wake", 1.0)
	apply(info)
	_process(0.0) # posé dès sa création : sinon son arme saute au poing à la première image


func apply(info: Dictionary) -> void:
	if dying:
		return
	_wake = info.get("wake", 1.0)
	_wake_marks.show_wake(_wake)
	_bar.visible = _wake >= 1.0
	_path.hear(info.get("pos", _path.place()))
	_turn = info.get("heading", _turn)
	if info.has("health"):
		var full := clampi(ceili(float(info.health) * BAR), 0, BAR)
		_bar.text = "%s\n%s%s" % [Catalog.title(_kind), "■".repeat(full), "□".repeat(BAR - full)]


func play_attack(_weapon: String) -> void:
	pass # ses attaques s'annoncent par play_warn


func play_hurt() -> void:
	_motion.flinch()


func play_block(_parry: bool, _broken: bool) -> void:
	pass


func play_death() -> void:
	dying = true
	_path.stop()
	_winded.stop()
	_prop.visible = false
	_bar.visible = false
	_marks.clear()


## Les zones de l'attaque qui se prépare (boss_moves.zones_for), dans « seconds ».
func play_warn(move: String, zones: Array, seconds: float) -> void:
	if dying:
		return
	if _gesture != "" and not _slammed and _elapsed > _windup - CHAINED: # enchaîné : la précédente vient de tomber
		_hit_ground()
	_gesture = Moves.MOVES[move].get("gesture", "")
	_elapsed = 0.0
	_slammed = false
	_windup = maxf(seconds, 0.01)
	_from = _pose.duplicate()
	_path.expect(Moves.MOVES[move].get("effect", ""), seconds, zones[0].pos if not zones.is_empty() else Vector3.INF, _gesture)
	_marks.show_zones(move, zones, seconds)
	_winded.stop()
	var how: Dictionary = Gestures.GESTURES.get(_gesture, {})
	if how.has("flies") and _held != null and not zones.is_empty() and is_inside_tree(): # il lance son arme au bout de la zone
		var zone: Dictionary = zones[0]
		var way := Vector3(zone.dir.x, 0, zone.dir.y)
		var far := float(zone.length)
		if Moves.MOVES[move].get("sight", false): # un rocher en protège : elle s'y arrête
			far = _clear(zone.pos, way, far)
		_tether.cast(how.flies, _windup, _path.at, zone.pos + way * far, float(_shape.size), _reach, _tail, _thick)
	if how.get("throws", false): # il soulève ce qu'il va lancer
		var load := ZoneThings.held(Moves.MOVES[move])
		_prop.mesh = load.mesh
		_prop.material_override = load.paint
		_load = load.at
		_bulk = _load.basis.get_scale().x * load.mesh.get_aabb().size.x * 0.5


## Jusqu'où va ce qui part de « from » vers « way », au plus « far » : un rocher ou la paroi l'arrête (m).
func _clear(from: Vector3, way: Vector3, far: float) -> float:
	var eye := from + Vector3.UP * SIGHT
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(eye, eye + way * far, Footing.FLOORS))
	return far if hit.is_empty() else minf(far, maxf(eye.distance_to(hit.position), _reach * float(_shape.size)))


## Il reprend son souffle, « seconds » durant ; spent : à bout.
func play_rest(seconds: float, spent: bool) -> void:
	if not dying:
		_winded.start(seconds, spent)


## Vrai pendant qu'on le voit foncer.
func charging() -> bool:
	return _path.charging


## La terre jaillit en « at » (dans le monde) : son arme, ses pieds ou son corps viennent d'y tomber. hard :
## 1 pour un grand coup.
func _crash(at: Vector3, hard := 1.0) -> void:
	_motion.shock(hard)
	if not is_inside_tree():
		return
	var size := float(_shape.size)
	Dust.burst(self, Vector3(at.x, _path.at.y, at.z), size, hard * minf(size / HEAVY, 1.0))


## Vrai tant qu'une zone est au sol.
func telling() -> bool:
	return _marks.busy()


func _process(delta: float) -> void:
	_lights.update(delta)
	_tether.advance(delta, dying)
	var gone := _advance_path(delta)
	var turn := angle_difference(_last_turn, rotation.y) / delta if delta > 0.0 else 0.0
	_last_turn = rotation.y
	if dying:
		_fall(delta)
	elif _woken < 1.0:
		_rise(delta, turn)
	else:
		_animate(delta, gone, turn)
	_show()


## Le mène où on doit le voir ; rend le chemin fait, dans son repère.
func _advance_path(delta: float) -> Vector3:
	var was := _path.at
	_path.advance(delta, delay)
	if not dying:
		rotation.y = lerp_angle(rotation.y, _turn,
				minf(delta * float(Catalog.KINDS[_kind].get("turn", TURN)), 1.0))
	if _path.vanished.is_finite(): # disparu, reparu : un tourbillon à chaque bout
		for at: Vector3 in [_path.vanished, _path.at]:
			for k in 3:
				Dust.puff(self, at + Vector3.UP * k * 0.8, 1.2, Vector3.ZERO, Color(_shape.lights[0].color, Dust.EARTH.a))
		was = _path.at
	if _path.landed:
		_crash(global_transform * Vector3.ZERO if is_inside_tree() else position)
	if _path.charging:
		while _dusted <= _path.length * _path.part:
			Dust.puff(self, was)
			_dusted += DUST_EVERY
	else:
		_dusted = 0.0
	position = _path.at + Vector3.UP * _path.high
	if not _path.flying() and Footing.stale(_trod, was, rotation.y):
		_trod = Vector4(was.x, was.y, was.z, rotation.y)
		_posture.ground = Footing.under(self, float(_shape.hip[1]) * float(_shape.size) * 0.4, float(_shape.hip[0]) * float(_shape.size))
	return (_path.at - was) * Basis(Vector3.UP, rotation.y)


## Le geste d'attaque en cours, par-dessus la marche et le souffle.
func _animate(delta: float, gone: Vector3, turn: float) -> void:
	var prop := false
	if _winded.left > 0.0 and _gesture != "" and _elapsed >= _windup + Gestures.follow_time(_gesture):
		_gesture = "" # essoufflé : sitôt sa frappe finie, il se plie et halète
	if _path.charging:
		var way: Dictionary = Gestures.GESTURES.get(_path.doing, {}).get("rush", Gestures.GESTURES.rally.rush)
		_pose = Gestures.mix(_pose, Gestures.REST.merged(way, true), minf(delta * EASE, 1.0))
		if _path.overtaken(): # la suivante est déjà annoncée : il l'armera dans le temps qu'il lui reste
			_windup = maxf(_windup - delta, 0.01)
			_from = _pose
		else:
			_elapsed = INF # la charge prend la place de la fin du geste
		gone = Vector3(0, 0, -float(BossMotion.STYLES[Catalog.KINDS[_kind].figure].full) * DASH_PACE * delta)
	elif _gesture != "" and _elapsed < Gestures.length(_gesture, _windup):
		_elapsed += delta
		_pose = Gestures.sample(_gesture, _elapsed, _windup, _from, _rest)
		prop = Gestures.GESTURES[_gesture].get("throws", false) \
				and _elapsed > Gestures.gather_time(_gesture, _windup) * 0.8 \
				and _elapsed < _windup - Gestures.swing_time(_gesture, _windup) * 0.5
	else:
		_gesture = ""
		var calm := Gestures.panting(_rest, _winded.time, _winded.weight()) if _winded.left > 0.0 else _rest
		_pose = Gestures.mix(_pose, calm, minf(delta * EASE, 1.0))
	_loose = move_toward(_loose, 1.0 if _gesture == "" else 0.0, delta * LOOSE)
	_step(delta, gone, turn, _gesture != "")
	if prop and not _prop.visible and is_inside_tree(): # il l'arrache du sol
		Dust.puff(self, to_global(Vector3(0, 0, -0.8 * float(_shape.size))), 0.8)
	_prop.visible = prop
	var busy_hands: bool = _gesture != "" and Gestures.GESTURES[_gesture].get("throws", false) and _elapsed < _windup
	_dropped = move_toward(_dropped, 1.0 if busy_hands else 0.0, delta * LET_GO)
	if _gesture != "" and _elapsed >= _windup and not _slammed:
		_slammed = true
		_hit_ground()


## Ses jambes et son corps suivent sa pose et le chemin fait.
func _step(delta: float, gone: Vector3, turn: float, busy: bool) -> void:
	var fly := float(_pose.fly) * float(_shape.size)
	_motion.busy = busy
	_motion.rushing = _path.charging
	_motion.crouch = float(_pose.dip) * STANCE
	_motion.raised = _pose.foot
	_motion.height = _path.high + (fly if fly > 0.02 else 0.0)
	_motion.reaching = _path.reaching
	_motion.gliding = fly > 0.02
	_motion.advance(delta, gone, turn)
	_posture.stand(delta, _motion, _pose)
	_figure.position.y = fly
	_figure.rotation.y = _pose.spin


## Sa frappe vient de tomber : là où elle touche le sol, la terre jaillit.
func _hit_ground() -> void:
	var data: Dictionary = Gestures.GESTURES[_gesture]
	if data.has("slam"):
		_show()
		var tip := Vector3(0, 0, -float(data.slam)) * float(_shape.size)
		_crash(_tip() if _held != null and is_inside_tree() else to_global(tip) if is_inside_tree() else tip)
	elif data.raise.has("foot") and is_inside_tree():
		_crash(to_global(_motion.feet[0]), 0.8)


## Pas encore debout : endormi, sous terre, ou en train d'apparaître.
func _rise(delta: float, turn: float) -> void:
	var sleep: Dictionary = Catalog.KINDS[_kind].sleep
	if _wake > 0.0:
		_woken = move_toward(_woken, _wake, delta * RISEN / float(sleep.rise))
	_wake_marks.advance(delta)
	_pose = Gestures.waking(sleep.how, _woken, _wake_marks.time, _rest)
	_loose = 0.0
	_step(delta, Vector3.ZERO, turn, true)
	var data: Dictionary = Gestures.WAKE[sleep.how]
	if data.has("rise"):
		_figure.position.y = -float(Catalog.KINDS[_kind].tall) * 1.05 * (1.0 - smoothstep(0.0, float(data.rise), _woken))
	_figure.scale = Vector3.ONE * (lerpf(0.05, 1.0, smoothstep(0.0, float(data.whole), _woken)) if data.has("whole") else 1.0)


## Sa mort : les genoux lâchent, puis il bascule et s'étale ; la terre vole sous ses genoux, puis sous lui.
func _fall(delta: float) -> void:
	_dead += delta
	_loose = 1.0
	_pose = Gestures.mix(_pose, Gestures.REST.merged(Gestures.LIMP, true).merged({"down": 1.0, "around": _pose.around}, true), minf(delta * 5.0, 1.0))
	if _path.flying(): # tué en plein bond : il s'écrase d'abord
		_step(delta, Vector3.ZERO, 0.0, true)
		return
	_motion.die()
	_motion.advance(delta, Vector3.ZERO, 0.0)
	_posture.collapse(_motion)
	_figure.position.y = move_toward(_figure.position.y, 0.0, delta * 4.0)
	if _thuds < 1 and _motion.kneel >= 1.0 or _thuds < 2 and _motion.fall >= FLAT:
		_thuds += 1
		if is_inside_tree():
			_crash(to_global(_posture.hips), 0.45 if _thuds < 2 else 1.0)
	if _dead > DEATH_SECONDS:
		queue_free()


## Pose les pièces : bassin, buste et tête, bras, arme, jambes.
func _show() -> void:
	var p := _posture
	var m := _motion
	var size := float(_shape.size)
	_rig.transform = Transform3D(p.pelvis * Basis.from_scale(Vector3.ONE * size), p.hips - p.pelvis * Vector3(0, float(_shape.hip[1]) * size, 0))
	_body.scale.z = m.squash
	_flex.bend(_body, Quaternion(p.pelvis.inverse() * p.chest), Quaternion(p.chest.inverse() * p.head), m.rise / size, m.swell,
			m.cloth, Vector2(_stride(0), _stride(1)), m.fall * float(m.death().way))
	_chest.transform = _flex.chest()
	_crown.transform = _flex.crown()
	for k in 2:
		var loose := _loose
		if k == 0 and _held != null:
			loose *= 1.0 - lerpf(STEADY[0], STEADY[1], _pose.down)
		_arms[k].rotation = (_pose.r if k == 0 else _pose.l) + m.arms[k] * loose
		var bent := float(_pose.elbow_r if k == 0 else _pose.elbow_l) + m.elbows[k] * loose
		Hinges.bend(_arms[k], bent)
		_hands[k].transform = Transform3D(Basis(Vector3.RIGHT, bent), Hinges.turned(Vector3.ZERO, _joints.elbow, bent))
		var at := p.hip(k)
		var leg: Array = Hinges.reach(_joints, p.legs[k].inverse() * (p.ankles[k] - at) / size, p.pitches[k] - Hinges.pitch_of(p.legs[k]))
		_legs[k].transform = Transform3D(p.legs[k] * (leg[0] as Basis) * Basis.from_scale(Vector3.ONE * size), at)
		Hinges.bend(_legs[k], leg[1], leg[2])
	if _held != null:
		_grip(_hands[0].transform * HAND, float(_pose.wrist) + float(_pose.elbow_r) * GRIP)
		_lay_aside()
		if is_inside_tree():
			_held.global_transform = _tether.carry(_held.global_transform)
	if _prop.visible: # entre ses paumes
		var middle := (_arms[0].transform * _hands[0].transform * HAND + _arms[1].transform * _hands[1].transform * HAND) * 0.5
		var out := (middle - Vector3(0, _shape.arm[1], 0)).normalized()
		_prop.transform = Transform3D(Basis.IDENTITY, middle + out * _bulk * HUG) * _load


## Pendant qu'il porte autre chose, son arme reste par terre à côté de lui ; puis elle revient dans sa main.
func _lay_aside() -> void:
	if _dropped <= 0.0 or not is_inside_tree():
		_lying = Transform3D.IDENTITY
		return
	var hand := _held.global_transform
	if _lying == Transform3D.IDENTITY: # là où il la lâche, à plat
		var size := float(_shape.size)
		var along := Vector3(-hand.basis.z.x, 0, -hand.basis.z.z)
		along = along.normalized() if along.length() > 0.001 else -global_basis.z.normalized()
		_lying = Transform3D(Basis.looking_at(along) * Basis.from_scale(Vector3.ONE * size), Vector3(hand.origin.x, _path.at.y + _thick * size, hand.origin.z))
	var now := hand.interpolate_with(_lying, smoothstep(0.0, 1.0, _dropped))
	var way := -now.basis.z.normalized()
	now.basis = Basis(Quaternion(way, _cleared(way, now.origin.y - _path.at.y))) * now.basis
	_held.global_transform = now


## Où est ce pied, en long, par rapport à la hanche (taille 1) : l'étoffe suit la jambe.
func _stride(k: int) -> float:
	return (_posture.pelvis.inverse() * (_posture.ankles[k] - _posture.hip(k))).z / float(_shape.size)


## Pose l'arme dans son poing (« hold », repère du bras), inclinée de « angle » ; « down » de sa pose mène son
## bout au sol, vers « around », et ce bout ne passe jamais dessous.
func _grip(hold: Vector3, angle: float) -> void:
	var arm := _rig.transform * _chest.transform * _arms[0].transform
	var basis := arm.basis.orthonormalized() * Basis(Vector3.RIGHT, angle)
	var way := -basis.z
	var high := (arm * hold).y + _figure.position.y + _path.high
	var around := float(_pose.around)
	var to := way.slerp(_cleared(Vector3(sin(around), -INF, -cos(around)), high), float(_pose.down)).normalized()
	if _figure.position.y >= 0.0: # sous terre, elle reste le long de son corps
		to = _cleared(to, high)
	if to.distance_to(way) > 0.001:
		basis = Basis(Quaternion(way, to)) * basis
	_held.transform = Transform3D(arm.basis.orthonormalized().inverse() * basis, hold)


## Vers où pointe son arme, tenue à « high » du sol : redressée s'il le faut, pour que son bout le touche au plus.
func _cleared(way: Vector3, high: float) -> Vector3:
	var size := float(_shape.size)
	var low := clampf((_thick * size - high) / (_reach * size), -1.0, 1.0) # pente (sinus) où son bout touche le sol
	if way.y >= low:
		return way
	var side := Vector3(way.x, 0, way.z)
	side = side.normalized() if side.length() > 0.05 else Vector3.RIGHT
	return side * sqrt(1.0 - low * low) + Vector3.UP * low


## Le bout de son arme, dans le monde.
func _tip() -> Vector3:
	return _held.to_global(Vector3(0, 0, -_reach))


# --- Silhouettes -------------------------------------------------------------

## Une pièce peinte, à son image à lui sauf si « paint » en nomme une autre.
func _part(parent: Node3D, piece: String, at := Vector3.ZERO, paint := "") -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = Body.piece(piece)
	node.material_override = Body.own_paint({}, _shape.model if paint == "" else paint)
	node.position = at
	parent.add_child(node)
	return node


func _build() -> void:
	var size := float(_shape.size)
	var figure: String = _shape.model
	_joints = Hinges.of(figure)
	_flex = BossFlex.new(figure)
	_posture.setup(figure, _shape.hip, size)
	_figure = _node(self)
	_rig = _node(_figure)
	_body = _part(_rig, figure + "_corps")
	_body.extra_cull_margin = BENT
	_flex.dress(_body)
	_chest = _node(_rig)
	_crown = _node(_rig)
	for side: float in [1.0, -1.0]:
		var arm := _part(_chest, figure + "_bras", Vector3(side * float(_shape.arm[0]), _shape.arm[1], 0))
		arm.extra_cull_margin = BENT * 0.5
		Hinges.hinge(arm, _joints.elbow)
		_arms.append(arm)
		_hands.append(_node(arm))
		# Les jambes ne suivent pas le bassin : elles vont de lui à leurs pieds.
		var leg := _part(_figure, figure + "_jambe")
		leg.extra_cull_margin = BENT * 0.5
		Hinges.hinge(leg, _joints.knee, _joints.ankle)
		_legs.append(leg)
	if _shape.held != "":
		_held = MeshInstance3D.new()
		_held.mesh = Body.piece(_shape.club)
		_held.material_override = Body.own_paint({}, _shape.club)
		_held.position = HAND
		var box := _held.mesh.get_aabb()
		_reach = -box.position.z
		_tail = box.end.z
		_thick = minf(box.size.x, box.size.y) * 0.3
		_arms[0].add_child(_held)
	add_child(_tether)
	_lights.start(_shape.get("open", false), LIGHT_FADE)
	for lamp: Dictionary in _shape.get("lights", []):
		var bearers: Array = {"hands": _hands, "held": [_held], "head": [_crown]}.get(lamp.get("on", ""), [_chest])
		for bearer: Node3D in bearers:
			_lights.add(bearer, lamp)
	_prop = MeshInstance3D.new()
	_prop.visible = false
	_chest.add_child(_prop)
	_motion.start(Catalog.KINDS[_kind].figure, float(_shape.hip[1]) * size, float(_shape.hip[0]) * size, float(hash(_kind) % 97))
	_bar = Label3D.new()
	_bar.modulate = Color(1.0, 0.82, 0.3)
	_bar.outline_size = 14
	_bar.font_size = 56
	_bar.pixel_size = BAR_PIXEL
	_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bar.position.y = float(Catalog.KINDS[_kind].tall) + 0.9
	add_child(_bar)


func _node(parent: Node3D) -> Node3D:
	var node := Node3D.new()
	parent.add_child(node)
	return node
