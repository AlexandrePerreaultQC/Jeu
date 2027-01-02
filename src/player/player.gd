extends CharacterBody3D
## Personnage à la troisième personne.
## Le mouvement ne lit que « l'intention » (set_intent) : le clavier l'écrit pour
## le joueur local, les bots et le réseau l'écriront de la même façon.

const IslandData := preload("res://src/world/island_data.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const Rules := preload("res://src/game/rules.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Riding := preload("res://src/game/riding.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")
const Footing := preload("res://src/view/footing.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const MouseSettings := preload("res://src/player/mouse_settings.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Interaction := preload("res://src/player/interaction.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")

## Geste demandé : « pickup », « slot », « heal », « roll », « swap », « drop », « mount », « trade » ou « power ».
signal ping_requested(pos: Vector3)
signal action_requested(action: String, value: int)

const WALK_SPEED := 4.2
const RUN_SPEED := 7.5
const SWIM_SPEED := 2.6
const SWIM_RUN_SPEED := 3.6
const FLY_SPEED := 30.0
const FLY_FAST_SPEED := 120.0
const JUMP_SPEED := 6.5
const GRAVITY := 18.0
const MAX_FLOOR_ANGLE := 48.0 ## degrés
const STEP_HEIGHT := 0.4      ## marche franchie sans sauter (bord de pont, pierre)
const WEDGED_AFTER := 0.25    ## s sans bouger, « en chute » entre deux parois : il peut sauter pour en sortir
const WEDGED_MOVE := 0.02     ## m par pas de physique, au plus, quand il est ainsi pris
const SWIM_Y := -1.25         ## hauteur des pieds à la nage (mer à y = 0)
const SWIM_SINK := 3.0        ## on ne s'enfonce pas plus vite (m/s)
const MIN_GAP := Rules.MIN_SEPARATION
const AIM_BLEND := 0.15       ## secondes pour passer en visée
const SCOPE_BLEND := 0.2      ## secondes pour porter la longue-vue à l'œil
const SEAT_BLEND := 0.5       ## secondes par mètre pour suivre la montée en selle
const AIM_DISTANCE := 2.6     ## recul de la caméra en visée
const AIM_SHOULDER := 0.85     ## décalage vers l'épaule droite
## Un combattant à moins de cet angle de la verticale du réticule donne la distance
## où la flèche rejoint la visée (assez large pour devancer une cible qui court).
const AIM_CONVERGE_ANGLE := 12.0 ## degrés
const AIM_CONVERGE_MIN := 1.0    ## mètres devant le personnage
const FOV := 70.0
const AIM_FOV := 48.0
const ZOOM_RANGE := Vector2(2.0, 16.0)  ## recul de la caméra, au plus près et au plus loin
const PITCH_RANGE := Vector2(-1.35, 1.0) ## regard, vers le bas et vers le haut
const PIVOT_HEIGHT := 2.25    ## la visée, au centre de l'écran, passe au-dessus de la tête
const AIM_PIVOT_HEIGHT := 2.0
const CEILING_ROOM := 0.45    ## m laissés entre le pivot de la caméra et un plafond
const CEILING_PROBE := 1.0    ## m au-dessus des pieds : d'où l'on cherche ce plafond
const CEILING_RISE := 3.0     ## m/s : la caméra descend d'un coup, puis remonte en douceur
const CROUCH_CAMERA_DROP := 0.35 ## la caméra descend un peu avec le joueur accroupi
const RESCUE_DEPTH := 3.0     ## sous le relief de plus que cela : on replace le joueur

## À fixer avant add_child : clavier, souris et caméra.
var local_control := true
var data: IslandData

# Intention
var move_dir := Vector3.ZERO ## direction voulue dans le monde, longueur <= 1
var wants_jump := false
var wants_run := false
var wants_descend := false   ## vol libre seulement
var wants_attack := false    ## maintenu
var wants_block := false     ## maintenu
var wants_crouch := false    ## bascule ; courir ou sauter relève
var crouching := false       ## réellement accroupi en ce moment
var crouch_blend := 0.0      ## 0 debout à 1 accroupi, pour la pose
var combat: Dictionary = {}  ## copie de client.me ; vide en promenade
var controls_enabled := true ## faux après la mort
var healing := false         ## un soin en cours empêche de courir
var aiming := false          ## visée à l'arc ou à l'arbalète
var scoping := false         ## l'œil à la longue-vue
var aim_pitch := 0.0         ## hauteur de la visée (radians), pour la pose
var allow_fly := false       ## vol libre, en promenade seulement
var blockers := PackedVector3Array() ## pieds des combattants proches, à ne pas traverser
var targets := PackedVector3Array()  ## pieds des combattants vus, pour la visée

## Qualités de ma monture (`ride` du catalogue), {} à pied.
var ride := {}
var ride_heading := 0.0     ## la monture regarde où elle va, le cavalier où il vise
var ride_speed := 0.0       ## m/s le long de la monture, < 0 à reculons
## En selle, jusqu'où le buste suit le regard (rad) : au repos, et arme en main.
const GlideRules := preload("res://src/powers/glide_rules.gd")
const Wings := preload("res://src/view/powers/wings.gd")
const RIDE_LOOK := {"idle": 1.0, "busy": 2.1}
var sit := ""               ## assis sur une charrette (body_motion.gd SEATS) : "driver", "passenger" ou ""
var aboard := ""            ## sorte de la charrette dont je suis passager
var seat_at := Vector3.INF  ## sa place passager telle qu'on la voit (match_view.gd)

var trading := false        ## le panneau d'échange est ouvert : les chiffres choisissent
var input_blocked := false  ## un écran est ouvert par-dessus la partie : on ne bouge plus
var pickable := false       ## il y a à prendre ou à ouvrir ici (main.gd)
var _mount_hold := 0.0      ## voir Interaction.MOUNT_HOLD

var flying := false
var swimming := false
var leaping: bool: ## en plein grand saut (lu par la vue)
	get:
		return _leap_left > 0.0
var clock := 0.0           ## heure de la partie (main.gd) : le vent de la montagne du dragon en dépend
var blown := false         ## une rafale m'emporte en ce moment
var heading := 0.0 ## rotation Y du personnage ; l'avant est -Z
var rescue_count := 0

var _yaw: Node3D
var _pitch: Node3D
var _arm: SpringArm3D
var _camera: Camera3D
var _ceiling_drop := 0.0 ## m dont le pivot est abaissé sous un plafond
var _model: BodyRig
var motion := BodyMotion.new() ## ma démarche, reprise par match_view.gd
var _pose := BodyPose.new()
var _last_heading := 0.0
var _distance := 5.0     ## recul choisi à la molette
var online_camera := false ## partie en réseau : caméra bornée (Rules.ONLINE_CAMERA_*)
var _aim_blend := 0.0
var _scope_blend := 0.0
var _scope_fov := FOV
var _seat := 0.0         ## hauteur de selle suivie par la caméra
var _pad_run := false        ## manette : un appui fait courir jusqu'à relâcher le stick
var _capture_click := false ## le clic qui reprend la souris n'attaque pas
var _roll_wait := 0.0    ## roulade demandée, encore valable
var _roll_left := 0.0    ## roulade en cours, chez le joueur
var _roll_dir := Vector3.ZERO
var _roll_dashing := false ## la roulade en cours est un Dash
var _jump_held := false ## un grand saut par appui
var _leap_left := 0.0     ## grand saut en cours, chez le joueur
var gliding := false       ## ailes ouvertes
var loot_items: Array = []  ## le butin connu, pour savoir ce qu'on vise (main.gd)
var _glided := false       ## a plané depuis son dernier appui : le château lui reste fermé
var _wings: Wings = null
var _wedged := 0.0        ## s passées pendu entre deux parois trop raides pour s'y tenir
var _leap_dir := Vector3.ZERO
## Coup ou échange parti d'ici, pas encore visible dans « combat » : une roulade
## demandée entre-temps serait refusée par le serveur, on ne l'anime pas.
var _busy_left := 0.0


func _ready() -> void:
	# Seul le corps est lissé entre deux pas de physique (il entraîne le reste) : ce qui
	# tourne ou s'anime à chaque image, caméra comprise, ne doit pas l'être une seconde fois.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	child_entered_tree.connect(func(child: Node) -> void:
		child.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF)
	collision_layer = 2
	collision_mask = 1
	floor_max_angle = deg_to_rad(MAX_FLOOR_ANGLE)
	floor_snap_length = 0.5
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.8
	shape.shape = capsule
	shape.position.y = 0.9
	add_child(shape)
	_build_model()
	action_requested.connect(_note_swap)
	if local_control:
		_build_camera()
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func set_intent(direction: Vector3, jump: bool, run: bool) -> void:
	move_dir = direction.limit_length(1.0)
	wants_jump = jump
	wants_run = run


## Pose le personnage et le tourne (avec la caméra) vers un point.
func place(pos: Vector3, look_at_point: Vector3) -> void:
	# Posé au sol, mais sous les triangles de la collision : on serait pris dans le relief.
	# (Plus bas que le sol, c'est une grotte : on n'y touche pas.)
	if data != null and pos.y >= data.height_at(pos.x, pos.z) - 0.05:
		pos.y = maxf(pos.y, data.surface_at(pos.x, pos.z))
	global_position = pos
	velocity = Vector3.ZERO
	var to := look_at_point - pos
	heading = atan2(-to.x, -to.z)
	_model.rotation.y = heading
	if _yaw:
		_yaw.rotation.y = heading
	reset_physics_interpolation()


## Direction de frappe ou de tir : vers ce qui est au centre de l'écran.
func aim_direction() -> Vector3:
	if _camera == null or not is_inside_tree():
		return Vector3.FORWARD.rotated(Vector3.UP, heading)
	var dir := -_camera.global_basis.z
	var from := _camera.global_position
	var origin := global_position + Vector3.UP * (Rules.SHOT_HEIGHT + saddle())
	# Arme de tir : la caméra est sur le côté et la flèche tombe, le décor derrière
	# la cible ne dit donc rien. On rejoint le réticule à la distance du combattant.
	if _holds_ranged():
		var dist := _target_distance(from, origin, dir)
		if dist > 0.0:
			return (from + dir * dist - origin).normalized()
	# On part de la hauteur du personnage, pour ignorer ce qui est derrière lui.
	var start := from + dir * maxf((origin - from).dot(dir), 0.0)
	var target := start + dir * 90.0
	var query := PhysicsRayQueryParameters3D.create(start, target, 1 | 8, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		target = hit.position
	var aim := target - origin
	if aim.length() < 0.5 or aim.dot(dir) <= 0.0:
		return dir
	return aim.normalized()


## Le combattant sous le réticule : son numéro (fighter_view.gd, « AIMED »), 0 s'il n'y en a pas à moins de reach mètres de moi
## ou si un mur, le relief ou une bête est devant.
func aimed_fighter(reach: float) -> int:
	if _camera == null or not is_inside_tree():
		return 0
	var dir := -_camera.global_basis.z
	var from := _camera.global_position + dir * maxf((global_position - _camera.global_position).dot(dir), 0.0)
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * reach, 1 | FighterView.AIM_LAYER | FighterView.NAME_LAYER, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return 0 if hit.is_empty() else int(hit.collider.get_meta(FighterView.AIMED, 0))


## D'où regarde la caméra.
func eye() -> Vector3:
	return _camera.global_position if _camera != null else global_position


## Ce que vise le centre de l'écran, pour y poser un repère.
func ping_point() -> Vector3:
	if _camera == null or not is_inside_tree():
		return global_position
	var dir := -_camera.global_basis.z
	# À partir du personnage : ce qui est entre la caméra et lui ne compte pas.
	var from := _camera.global_position \
			+ dir * maxf((global_position - _camera.global_position).dot(dir), 0.0)
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * PingRules.RANGE, 1 | 8,
			[get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit.position if not hit.is_empty() else from + dir * PingRules.FALLBACK


## Hauteur de la selle, 0 à pied.
func saddle() -> float:
	return ride.get("saddle", 0.0)


## Monture et marchand, d'après le serveur.
func _read_state() -> void:
	var before := ride.is_empty()
	trading = trading and controls_enabled and not combat.get("trade", {}).is_empty()
	aboard = combat.get("aboard", "")
	ride = Riding.stats(aboard if aboard != "" else combat.get("mount", ""))
	sit = "passenger" if aboard != "" else ride.get("sit", "")
	if before and not ride.is_empty():
		ride_heading = heading


func _holds_ranged() -> bool:
	if combat.is_empty() or combat.arrows <= 0:
		return false
	var held: String = combat.weapons[combat.slot]
	return held != "" and Rules.can_aim(held)


## Longueur, le long de la visée, jusqu'à l'aplomb du combattant le plus proche de
## la verticale du réticule ; -1 s'il n'y en a pas.
func _target_distance(from: Vector3, origin: Vector3, dir: Vector3) -> float:
	var level := Vector2(dir.x, dir.z).length()
	if level < 0.1:
		return -1.0
	var forward := Vector2(dir.x, dir.z) / level
	var near := Vector2(origin.x - from.x, origin.z - from.z).dot(forward) + AIM_CONVERGE_MIN
	var best := deg_to_rad(AIM_CONVERGE_ANGLE)
	var found := -1.0
	for target in targets:
		var to := Vector2(target.x - from.x, target.z - from.z)
		var ahead := to.dot(forward)
		if ahead < near:
			continue
		var angle := atan2(absf(forward.cross(to)), ahead)
		if angle < best:
			best = angle
			found = ahead / level
	return found


## Main droite : l'arme y est accrochée par l'affichage.
func hand_anchor() -> Node3D:
	return _model.hand


## Modèle entier : l'affichage y pose les animations de combat.
func body() -> Node3D:
	return _model


## Buste : le bouclier y est accroché par l'affichage, qui le tient à l'avant-bras.
func shield_anchor() -> Node3D:
	return _model.chest


## Traverse tout, pour suivre un allié une fois mort.
func set_ghost(on: bool) -> void:
	collision_mask = 0 if on or flying else 1


func set_flying(value: bool) -> void:
	flying = value
	velocity = Vector3.ZERO
	collision_mask = 0 if value else 1


# --- Clavier et souris -------------------------------------------------------

## La souris est-elle prise par le jeu ? (Sans écran, elle ne peut pas l'être : les tests
## remplacent cette méthode.)
func _mouse_captured() -> bool:
	return Input.mouse_mode == Input.MOUSE_MODE_CAPTURED


func _read_keyboard() -> void:
	if not controls_enabled or input_blocked:
		set_intent(Vector3.ZERO, false, false)
		wants_attack = false
		wants_block = false
		wants_descend = false
		return
	var pressed := Controls.held("attack")
	# Étal ouvert, un clic ne frappe pas (on croirait cliquer sur l'offre) : on le laisse
	# passer jusqu'au relâchement. Un arc déjà bandé reste bandé. Fermer l'étal suffit.
	_capture_click = pressed and (_capture_click or (trading and not _drawing()))
	wants_attack = pressed and not _capture_click and _mouse_captured()
	wants_block = _mouse_captured() and Controls.held("block")
	var x := float(Controls.held("right")) - float(Controls.held("left"))
	var z := float(Controls.held("back")) - float(Controls.held("forward"))
	var stick := Controls.pad_stick(true)
	_pad_run = _pad_run and stick.length() >= Pad.RUN_STOPS and not wants_crouch
	var local := Vector3(x + stick.x, 0.0, z + stick.y).limit_length(1.0)
	var basis_used := _camera.global_basis if flying else _yaw.global_basis
	set_intent(basis_used * local, Controls.held("jump"), Controls.held("run") or _pad_run)
	wants_descend = Controls.held("crouch") or Controls.held("roll")


## Le regard au stick droit ; MODIFIER tenu, il recule ou rapproche la caméra.
func _look_with_pad(delta: float) -> void:
	if input_blocked or not Controls.pad_active or not _mouse_captured():
		return
	if Controls.pad_down(Pad.MODIFIER):
		_distance = clampf(_distance + Controls.pad_stick(false).y * Pad.ZOOM * delta, ZOOM_RANGE.x, ZOOM_RANGE.y)
		return
	var turn := Controls.pad_stick(false, Pad.CURVE) * Pad.TURN * delta * (_camera.fov / FOV)
	_yaw.rotation.y -= turn.x
	_pitch.rotation.x = clampf(_pitch.rotation.x - turn.y, PITCH_RANGE.x, PITCH_RANGE.y)


func _unhandled_input(event: InputEvent) -> void:
	if not local_control or input_blocked:
		return
	var captured := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and captured:
		var motion: Vector2 = MouseSettings.turn(event.screen_relative)
		motion *= _camera.fov / FOV # plus fin en visée
		_yaw.rotation.y -= motion.x
		_pitch.rotation.x = clampf(_pitch.rotation.x - motion.y, PITCH_RANGE.x, PITCH_RANGE.y)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_distance = maxf(_distance - 0.8, ZOOM_RANGE.x)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_distance = minf(_distance + 0.8, ZOOM_RANGE.y)
		elif event.button_index == MOUSE_BUTTON_LEFT and not captured:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			_capture_click = true
		elif captured:
			_press(event, captured)
	elif event is InputEventJoypadButton and event.pressed:
		if captured or _mouse_captured():
			_press(event, true)
		else: # comme le clic : le premier appui reprend la main, sans agir
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			_capture_click = true
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == Controls.CANCEL_KEY:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		else:
			_press(event, captured)


## Un appui sur une touche ou un bouton choisi dans les commandes.
func _press(event: InputEvent, captured: bool) -> void:
	if allow_fly and Controls.hit(event, "fly"):
		set_flying(not flying)
		return
	if not controls_enabled:
		return
	if not allow_fly and Controls.hit(event, "crouch"): # en promenade : descendre
		wants_crouch = not wants_crouch
	if event is InputEventJoypadButton and Controls.hit(event, "run"):
		_pad_run = not _pad_run
		wants_crouch = wants_crouch and not _pad_run
	if trading and Controls.deal_hit(event) >= 0:
		if Controls.deal_hit(event) < combat.trade.deals.size():
			action_requested.emit("trade", Controls.deal_hit(event))
		return
	# Armes puis soins ; « jeter » tenu : on jette. Étal ouvert, ils ont déjà choisi l'échange.
	var numbered := Controls.numbered()
	for number in numbered.size():
		if not Controls.hit(event, numbered[number]):
			continue
		if Controls.held("drop"):
			action_requested.emit("drop", number)
		elif number < 2:
			action_requested.emit("slot", number)
		else:
			action_requested.emit("heal", number - 1)
	var pick := Controls.hit(event, "interact")
	var mount := Controls.hit(event, "mount")
	if pick and mount: # la même touche : une seule des deux, selon la situation
		mount = interact_action() == "mount"
		pick = not mount
	if pick:
		if pickable:
			_mount_hold = Interaction.MOUNT_HOLD
		action_requested.emit("pickup", _aimed_loot())
	if mount:
		action_requested.emit("mount", 0)
	if Controls.hit(event, "ping"):
		ping_requested.emit(ping_point())
	if Controls.hit(event, "trade"):
		trading = not trading and not combat.get("trade", {}).is_empty()
	if Controls.hit(event, "heal"):
		action_requested.emit("heal", 0)
	if captured and Controls.hit(event, "swap"):
		action_requested.emit("swap", 0)
	if captured and Controls.hit(event, "roll"):
		request_roll()
	if captured and Controls.hit(event, "power"):
		request_power()


## « mount » ou « pickup » : ce que ferait maintenant la touche partagée (et l'aide).
func interact_action() -> String:
	return Interaction.choose(combat, pickable, trading or _mount_hold > 0.0)


## Utilise le pouvoir des autels. Le Dash est une roulade ; le reste attend le serveur.
func request_power() -> void:
	if not controls_enabled or flying or combat.is_empty():
		return
	var key: String = combat.get("power", "")
	if key == "dash":
		request_roll()
	elif key != "":
		action_requested.emit("power", _facing_angle())


## Direction d'un geste : celle du déplacement voulu, sinon droit devant.
func _facing_angle() -> int:
	var dir := Vector3(move_dir.x, 0.0, move_dir.z)
	if dir.length_squared() < 0.0001:
		var aim := aim_direction()
		dir = Vector3(aim.x, 0.0, aim.z)
	if dir.length_squared() < 0.0001:
		dir = Vector3.FORWARD.rotated(Vector3.UP, heading)
	return posmod(roundi(rad_to_deg(atan2(-dir.x, -dir.z))), 360)


## Le saut part tout de suite : grand (mêmes conditions que le serveur, qui peut encore le
## refuser), ou petit sans le souffle pour le payer.
func _start_jump(delta: float) -> void:
	_leap_left = maxf(_leap_left - delta, 0.0)
	if _leap_left > 0.0 and (swimming or (is_on_floor() and _leap_left < Rules.jump_seconds() - 0.2)):
		_leap_left = 0.0
	var pressed := wants_jump and not _jump_held
	_jump_held = wants_jump
	if pressed and not ride.is_empty() and is_on_floor() and not swimming:
		velocity.y = sqrt(2.0 * GRAVITY * Riding.hop_height(ride)) # la monture saute
	if not pressed or not ride.is_empty() or swimming or not (is_on_floor() or _wedged > WEDGED_AFTER) or _leap_left > 0.0 \
			or _roll_left > 0.0:
		return
	if not combat.is_empty() and combat.stamina < Rules.JUMP.cost:
		velocity.y = JUMP_SPEED
		return
	var angle := -1 if Vector3(move_dir.x, 0.0, move_dir.z).length_squared() < 0.0001 \
			else _facing_angle()
	_leap_dir = Vector3.ZERO if angle < 0 else Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(angle))
	_leap_left = Rules.jump_seconds()
	velocity.y = Rules.jump_up()
	action_requested.emit("jump", angle)
	if not combat.is_empty(): # compté tout de suite, sans attendre le serveur
		combat.stamina = maxf(combat.stamina - float(Rules.JUMP.cost), 0.0)


## L'objet visé qui servirait, ou Rules.PICK_NEAREST : un coffre, une église ou un autel gardent la touche.
func _aimed_loot() -> int:
	if _camera == null or combat.is_empty() or not combat.get("chest_near", {}).is_empty() \
			or combat.get("church", "") == "ready" or int(combat.get("altar_near", -1)) >= 0:
		return Rules.PICK_NEAREST
	var item := Rules.aimed_pickup(loot_items, _camera.global_position, -_camera.global_basis.z,
			global_position, combat)
	return Rules.PICK_NEAREST if item.is_empty() else int(item.id)


## Demande de roulade, gardée un court instant si un geste est en cours.
func request_roll() -> void:
	if controls_enabled and not flying and ride.is_empty():
		_roll_wait = Rules.ROLL_BUFFER


## Direction de la roulade : celle du déplacement voulu, sinon en arrière de la
## visée. En degrés, 0 vers -Z, comme « heading ».
func _roll_angle() -> int:
	var dir := Vector3(move_dir.x, 0.0, move_dir.z)
	if dir.length_squared() < 0.0001:
		var aim := aim_direction()
		dir = Vector3(-aim.x, 0.0, -aim.z)
	if dir.length_squared() < 0.0001:
		dir = Vector3.BACK.rotated(Vector3.UP, heading)
	return posmod(roundi(rad_to_deg(atan2(-dir.x, -dir.z))), 360)


## La roulade part tout de suite, sans attendre le serveur.
func _start_roll(delta: float) -> void:
	_roll_left = maxf(_roll_left - delta, 0.0)
	if _roll_left < 0.001:
		_roll_left = 0.0
	if _roll_wait <= 0.0:
		return
	_roll_wait -= delta
	if not controls_enabled or flying or swimming or not is_on_floor() or _roll_left > 0.0:
		return
	if not combat.is_empty():
		var cost: float = PowerRules.POWERS.dash.cost if combat.get("power", "") == "dash" else Rules.ROLL_COST
		if combat.stamina < cost:
			# Le serveur refuse et le signale (« tired »).
			_roll_wait = 0.0
			action_requested.emit("roll", _roll_angle())
			return
		if roll_must_wait(combat, _busy_left, wants_attack):
			return
	var angle := _roll_angle()
	_roll_dir = Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(angle))
	_roll_dashing = combat.get("power", "") == "dash"
	_roll_left = PowerRules.POWERS.dash.seconds if _roll_dashing else Rules.ROLL_SECONDS
	_roll_wait = 0.0
	action_requested.emit("roll", angle)


## La roulade demandée doit-elle attendre ? Tant que le clic est tenu, elle annule la
## charge ; relâché, le coup part (même si l'instantané dit encore « en charge »).
static func roll_must_wait(state: Dictionary, busy_left: float, holding: bool) -> bool:
	var charging: bool = holding and state.get("charge", -1.0) >= 0.0
	return (not charging and (busy_left > 0.0 or state.windup > 0.0)) or state.recover > 0.0 \
			or state.stagger > 0.0 or state.roll_left > 0.0 or state.get("cast_left", 0.0) > 0.0


## Retient un coup qui part (à appeler à chaque pas physique).
func _note_attack(delta: float) -> void:
	_busy_left = maxf(_busy_left - delta, 0.0)
	if not wants_attack or combat.is_empty() or _busy_left > 0.0 or _roll_left > 0.0 \
			or combat.cooldown > 0.0 or combat.windup > 0.0 or combat.recover > 0.0 \
			or combat.stagger > 0.0 or combat.roll_left > 0.0 or combat.get("cast_left", 0.0) > 0.0:
		return
	var held: String = combat.weapons[combat.slot]
	if Rules.is_weaponless(held): # on joue ou l'on regarde, on ne frappe pas
		return
	if held == "" or (Rules.WEAPONS[held].speed > 0.0 and combat.arrows <= 0):
		held = "fists"
	var stats: Dictionary = Rules.WEAPONS[held]
	if Rules.can_draw(held): # bander n'empêche pas de rouler
		return
	if combat.stamina >= stats.cost:
		_busy_left = stats.windup + Rules.RECOVERY


func _note_swap(action: String, value: int) -> void:
	if not combat.is_empty() and (action == "swap" or (action == "slot" and value != combat.slot)):
		_busy_left += Rules.SWAP_SECONDS


## Vitesse au sol : mêmes ralentis que ceux du serveur.
func _ground_speed() -> float:
	if not ride.is_empty():
		return Riding.speed(ride, wants_run, combat.stagger > 0.0)
	var guarding := false
	var swinging := false
	var staggered := false
	if not combat.is_empty():
		var weapon: String = combat.weapons[combat.slot]
		guarding = wants_block and combat.stamina > 0.0 and not combat.get("guard_lock", false) \
				and Rules.can_guard(weapon if weapon != "" else "fists", combat.shield)
		swinging = combat.windup > 0.0
		staggered = combat.stagger > 0.0
	var speed := Rules.move_speed(_may_run(), healing, guarding, swinging, staggered, aiming or scoping,
			_drawing(), crouching, combat.get("hp", Rules.MAX_HP), combat.get("boots", 0))
	if _may_run() and combat.get("sprint_left", 0.0) > 0.0:
		speed *= float(PowerRules.POWERS.sprint.pace)
	if combat.get("cast_left", 0.0) > 0.0:
		speed = minf(speed, PowerRules.POWERS.fire.move)
	return minf(speed, Rules.CHARGE.speed) if combat.get("charge", -1.0) >= 0.0 else speed


## Course voulue et souffle suffisant (le serveur juge de même).
func _may_run() -> bool:
	return wants_run and (combat.is_empty() or combat.get("sprint_left", 0.0) > 0.0
			or (not combat.get("winded", false) and not combat.has("air")
			and combat.get("stamina", Rules.MAX_STAMINA) > 0.0))


## L'arc est bandé, ou va l'être : sans attendre le serveur.
func _drawing() -> bool:
	if combat.is_empty() or _roll_left > 0.0 \
			or not Rules.can_draw(combat.weapons[combat.slot]) \
			or combat.arrows <= 0:
		return false
	return combat.get("draw", -1.0) >= 0.0 or (wants_attack and combat.cooldown <= 0.0
			and combat.stamina >= Rules.WEAPONS[combat.weapons[combat.slot]].cost)


## Mêmes conditions que le serveur (MatchSim._crouches).
func _update_crouch(delta: float) -> void:
	if not controls_enabled or wants_jump or not ride.is_empty() \
			or (wants_run and move_dir != Vector3.ZERO):
		wants_crouch = false
	crouching = wants_crouch and not combat.has("air") and not flying and not swimming and _roll_left <= 0.0 \
			and not wants_attack and not wants_block
	if crouching and not combat.is_empty():
		crouching = combat.windup <= 0.0 and combat.stagger <= 0.0 and combat.roll_left <= 0.0 \
				and combat.get("draw", -1.0) < 0.0
	crouch_blend = 0.0 if not ride.is_empty() else move_toward(crouch_blend,
			1.0 if crouching else 0.0, delta / BodyMotion.CROUCH_BLEND)


# --- Visée -------------------------------------------------------------------

## Mêmes conditions que le serveur : bouton de garde tenu avec une arme de tir.
func _update_aim(delta: float) -> void:
	aiming = false
	if wants_block and controls_enabled and not flying and _roll_left <= 0.0 \
			and not combat.is_empty() and combat.stagger <= 0.0 and combat.roll_left <= 0.0:
		var held: String = combat.weapons[combat.slot]
		aiming = held != "" and Rules.can_aim(held)
	_aim_blend = move_toward(_aim_blend, 1.0 if aiming else 0.0, delta / AIM_BLEND)
	if _camera == null:
		return
	var k := smoothstep(0.0, 1.0, _aim_blend)
	_camera.fov = lerpf(FOV, AIM_FOV, k)
	_arm.spring_length = lerpf(camera_reach(), AIM_DISTANCE, k)
	_arm.position.x = AIM_SHOULDER * k
	_seat = move_toward(_seat, saddle(), delta / SEAT_BLEND)
	var height := lerpf(PIVOT_HEIGHT, AIM_PIVOT_HEIGHT, k) + _seat - CROUCH_CAMERA_DROP * crouch_blend
	var room := _under_ceiling(height)
	_ceiling_drop = maxf(move_toward(_ceiling_drop, 0.0, CEILING_RISE * delta), height - room)
	_yaw.position.y = height - _ceiling_drop
	_update_scope(delta)


## Le bras de la caméra part du pivot : sous une voûte basse, un saut le ferait passer au
## travers et l'on verrait par-dessus le plafond. On le garde donc dessous.
func _under_ceiling(height: float) -> float:
	var probe := CEILING_PROBE + _seat
	var query := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * probe,
			global_position + Vector3.UP * (height + CEILING_ROOM), 1, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return height
	return maxf(probe, hit.position.y - global_position.y - CEILING_ROOM)


## La longue-vue : l'œil à la lunette, la caméra revient sur le personnage, qu'on cache.
func _update_scope(delta: float) -> void:
	var glass := {}
	if (wants_block or wants_attack) and controls_enabled and not flying and not swimming \
			and _roll_left <= 0.0 and not combat.is_empty() and combat.stagger <= 0.0 and combat.roll_left <= 0.0:
		glass = Rules.scope(combat.weapons[combat.slot])
	scoping = not glass.is_empty()
	_scope_blend = move_toward(_scope_blend, 1.0 if scoping else 0.0, delta / SCOPE_BLEND)
	_model.visible = _scope_blend < 0.5
	if _scope_blend <= 0.0:
		return
	var k := smoothstep(0.0, 1.0, _scope_blend)
	if scoping:
		_scope_fov = glass.fov
	_camera.fov = lerpf(_camera.fov, _scope_fov, k)
	_arm.spring_length = lerpf(_arm.spring_length, 0.0, k)
	_arm.position.x = lerpf(_arm.position.x, 0.0, k)

## Recul de la caméra : la molette, bornée en réseau en longueur et en hauteur.
func camera_reach() -> float:
	if not online_camera:
		return _distance
	var reach := minf(_distance, Rules.ONLINE_CAMERA_DISTANCE)
	var down := sin(-_pitch.rotation.x)
	if down > 0.0:
		reach = minf(reach, (Rules.ONLINE_CAMERA_CEILING - PIVOT_HEIGHT) / down)
	return reach


# --- Mouvement ---------------------------------------------------------------

func _process(delta: float) -> void:
	if local_control:
		_look_with_pad(delta)
	# La silhouette s'anime à chaque image affichée, pas seulement à chaque pas de physique.
	_animate(delta)


func _physics_process(delta: float) -> void:
	if local_control:
		_read_keyboard()
	_read_state()
	_mount_hold = Interaction.MOUNT_HOLD if pickable else maxf(_mount_hold - delta, 0.0)
	_update_crouch(delta)
	_update_aim(delta)
	if flying:
		_roll_wait = 0.0
		_roll_left = 0.0
		_leap_left = 0.0
		_fly(delta)
	elif aboard != "":
		_note_attack(delta)
		_be_carried(delta)
	else:
		_note_attack(delta)
		_start_roll(delta)
		_start_jump(delta)
		_walk_or_swim(delta)
		_keep_apart(delta)
	_keep_in_world()


## Passager d'une charrette : porté à sa place, sans marcher ni sauter.
func _be_carried(delta: float) -> void:
	_roll_wait = 0.0
	_roll_left = 0.0
	_leap_left = 0.0
	swimming = false
	var at: Vector3 = seat_at if seat_at.is_finite() else combat.get("aboard_pos", global_position)
	var before := global_position
	global_position = before.lerp(at, minf(delta * 15.0, 1.0)) if before.distance_to(at) < 6.0 else at
	# Sa vitesse fait rouler la pose au pas de la charrette.
	velocity = (global_position - before) / maxf(delta, 0.001)
	velocity.y = 0.0


func _fly(delta: float) -> void:
	var dir := move_dir + Vector3.UP * (float(wants_jump) - float(wants_descend))
	velocity = dir.limit_length(1.0) * (FLY_FAST_SPEED if wants_run else FLY_SPEED)
	global_position += velocity * delta
	swimming = false


func _walk_or_swim(delta: float) -> void:
	var p := global_position
	# Seule la mer est profonde : les rivières se traversent à gué.
	swimming = data != null and p.y <= SWIM_Y + 0.15 and data.height_at(p.x, p.z) < SWIM_Y
	var flat := Vector3(move_dir.x, 0.0, move_dir.z).limit_length(1.0)
	var speed := _ground_speed()
	if combat.get("chill", 0.0) > 0.0 and ride.is_empty(): # gelé : le serveur juge de même
		speed *= Rules.CHILL_PACE
	if swimming:
		speed = minf(SWIM_RUN_SPEED if _may_run() else SWIM_SPEED, speed)
	var wade := 1.0 if swimming or data == null else Rules.wade_pace(data.water_depth(p))
	speed *= wade
	if _roll_left > 0.0:
		flat = _roll_dir
		speed = (PowerRules.POWERS.dash.speed if _roll_dashing else Rules.ROLL_SPEED) * wade
		# On ne traverse pas un combattant.
		for other in blockers:
			var to := Vector2(other.x - p.x, other.z - p.z)
			if to.length() < MIN_GAP + speed * delta and to.dot(Vector2(flat.x, flat.z)) > 0.0 \
					and absf(other.y - p.y) < Rules.MELEE_HEIGHT:
				speed = 0.0
	elif _leap_left > 0.0 and _leap_dir != Vector3.ZERO:
		flat = _leap_dir
		speed = maxf(speed, Rules.JUMP.speed * wade
				* (Rules.CHILL_PACE if combat.get("chill", 0.0) > 0.0 else 1.0))
	elif _camera != null and ride.is_empty() and flat != Vector3.ZERO: # reculer est plus lent
		speed *= Rules.pace_factor(flat, aim_direction())
	var pace := Vector2(flat.x, flat.z) * speed
	if not ride.is_empty(): # elle a de l'élan, tourne peu à peu et recule
		var wish := Vector2(flat.x, flat.z).normalized()
		var back := _yaw == null or wish.dot(Vector2.UP.rotated(-_yaw.rotation.y)) < -0.5
		var step := Riding.steer(ride, ride_heading, Vector2(velocity.x, velocity.z), wish,
				speed * flat.length(), back, delta)
		ride_heading = step.heading
		ride_speed = step.speed
		pace = step.velocity
	if data != null: # contre une rafale, rien ne remonte : ni bottes, ni monture, ni roulade
		var gust := DragonWind.push(data.dragon, p, clock)
		blown = gust != Vector3.ZERO
		pace = DragonWind.blown(gust, pace)
	pace = _glide(pace, delta)
	velocity.x = pace.x
	velocity.z = pace.y
	if gliding:
		velocity.y = maxf(velocity.y, -float(GlideRules.GLIDE.sink))
	if swimming:
		velocity.y = maxf(velocity.y, -SWIM_SINK) # tombé de haut, on ne coule pas au fond
		velocity.y = move_toward(velocity.y, clampf((SWIM_Y - p.y) * 4.0, -3.0, 3.0), 30.0 * delta)
	elif not is_on_floor():
		velocity.y = maxf(velocity.y - GRAVITY * delta, -50.0)
	var grounded := is_on_floor()
	var before := global_transform
	var wanted := Vector3(velocity.x, 0.0, velocity.z) * delta
	move_and_slide()
	var falls := not is_on_floor() and not swimming and velocity.y <= 0.0
	_wedged = _wedged + delta if falls and global_position.distance_to(before.origin) < WEDGED_MOVE else 0.0
	if grounded and velocity.y <= 0.0 and is_on_wall() and flat.length() > 0.1:
		_try_step(before, wanted)


## Les ailes : saut tenu en tombant de haut. Elles restent ouvertes tant qu'on le tient.
func _glide(pace: Vector2, delta: float) -> Vector2:
	if is_on_floor() or swimming:
		_glided = false
	gliding = bool(combat.get("glide", false)) and controls_enabled and wants_jump and ride.is_empty() \
			and not swimming and not is_on_floor() and velocity.y <= 0.0 and _roll_left <= 0.0 \
			and (gliding or not test_move(global_transform, Vector3.DOWN * float(GlideRules.GLIDE.min_height)))
	if gliding:
		_glided = true
		_leap_left = 0.0
		var way := Vector2(move_dir.x, move_dir.z)
		if way.length_squared() < 0.01 and _yaw != null:
			way = Vector2.UP.rotated(-_yaw.rotation.y)
		pace = way.normalized() * float(GlideRules.GLIDE.speed)
	_show_wings()
	return GlideRules.keep_out(global_position, pace, delta) if _glided else pace


func _show_wings() -> void:
	if gliding and _wings == null:
		_wings = Wings.new()
		_wings.position = Vector3(0.0, 1.35, 0.22)
		_model.add_child(_wings)
	if _wings != null:
		_wings.visible = gliding


## S'écarte des autres combattants, sans entrer dans les murs. Fait chez le joueur :
## le serveur n'a ainsi jamais à corriger sa position.
func _keep_apart(delta: float) -> void:
	for other in blockers:
		if absf(other.y - global_position.y) >= Rules.MELEE_HEIGHT:
			continue
		var away := Vector2(global_position.x - other.x, global_position.z - other.z)
		var gap := away.length()
		if gap >= MIN_GAP:
			continue
		var dir := away / gap if gap > 0.001 else Vector2.DOWN.rotated(-heading)
		var push := minf(MIN_GAP - gap, RUN_SPEED * delta)
		var hit := move_and_collide(Vector3(dir.x, 0.0, dir.y) * push)
		if hit != null: # pente ou mur : on glisse le long
			move_and_collide(hit.get_remainder().slide(hit.get_normal()))


## Monte une petite marche : on essaie plus haut, on avance, puis on redescend.
func _try_step(before: Transform3D, wanted: Vector3) -> void:
	var gained := (global_position - before.origin).dot(wanted.normalized())
	if gained > wanted.length() * 0.5:
		return
	var up := Vector3.UP * STEP_HEIGHT
	if test_move(before, up):
		return
	var raised := before.translated(up)
	# Un peu plus loin que le pas normal, pour que la capsule dépasse le rebord.
	var ahead := wanted.normalized() * maxf(wanted.length(), 0.2)
	if test_move(raised, ahead):
		return
	var landed := KinematicCollision3D.new()
	if not test_move(raised.translated(ahead), -up, landed):
		return
	if landed.get_normal().angle_to(Vector3.UP) > floor_max_angle:
		return
	global_position = raised.origin + ahead + landed.get_travel()
	apply_floor_snap()


func _keep_in_world() -> void:
	var p := global_position
	var limit := IslandData.HALF - 4.0
	p.x = clampf(p.x, -limit, limit)
	p.z = clampf(p.z, -limit, limit)
	if data != null:
		var ground := data.height_at(p.x, p.z)
		if flying:
			p.y = maxf(p.y, maxf(ground, 0.0) + 0.5)
		elif p.y < ground - RESCUE_DEPTH:
			p.y = ground + 0.5
			velocity = Vector3.ZERO
			rescue_count += 1
	if p != global_position:
		global_position = p


# --- Apparence ---------------------------------------------------------------

func _animate(delta: float) -> void:
	var flat := Vector2(velocity.x, velocity.z)
	var speed := flat.length()
	if speed > 0.3 and _roll_left <= 0.0 and (ride.is_empty() or sit != "" or _yaw == null):
		var way := ride_heading if not ride.is_empty() else atan2(-velocity.x, -velocity.z)
		heading = lerp_angle(heading, way, minf(delta * 12.0, 1.0))
		_model.rotation.y = heading
	var swinging: bool = not combat.is_empty() and combat.windup > 0.0
	# À reculons, on reste tourné vers ce qu'on regarde.
	var backing: bool = _yaw != null and speed > 0.3 and Vector2(velocity.x, velocity.z).normalized().dot(
			Vector2.UP.rotated(-_yaw.rotation.y)) < -0.1
	var drawing: bool = not combat.is_empty() and combat.get("draw", -1.0) >= 0.0
	# Assis, on fait face à la route tant qu'on ne se sert pas de son arme.
	if sit != "" and not (wants_attack or wants_block or swinging or drawing):
		heading = rotate_toward(heading, heading + angle_difference(heading, ride_heading), delta * BodyMotion.TURN_SPEED)
		_model.rotation.y = heading
		backing = false
	var mounted := not ride.is_empty() and sit == "" and _yaw != null
	if mounted: # le buste se tourne vers ce qu'on regarde ou frappe, les jambes restent à la monture
		var most: float = RIDE_LOOK.busy if wants_attack or wants_block or swinging or drawing else RIDE_LOOK.idle
		var look := angle_difference(ride_heading, _yaw.rotation.y)
		var wanted := ride_heading + clampf(look, -most, most)
		heading = rotate_toward(heading, heading + angle_difference(heading, wanted), delta * BodyMotion.TURN_SPEED)
		_model.rotation.y = heading
	elif (wants_attack or wants_block or swinging or drawing or backing) and _yaw != null \
			and _roll_left <= 0.0:
		# Demi-tour rapide mais continu, sans saut de pose.
		heading = rotate_toward(heading, heading + angle_difference(heading, _yaw.rotation.y),
				delta * BodyMotion.TURN_SPEED)
		_model.rotation.y = heading
	aim_pitch = 0.0
	if (aiming or drawing) and _camera != null and _roll_left <= 0.0: # regarde la cible, pas l'axe de la caméra
		var aim := aim_direction()
		var toward := atan2(-aim.x, -aim.z)
		if mounted: # en selle, le buste ne se tord pas plus qu'à l'épée, et sans saut
			toward = ride_heading + clampf(angle_difference(ride_heading, toward), -RIDE_LOOK.busy, RIDE_LOOK.busy)
			toward = rotate_toward(heading, heading + angle_difference(heading, toward), delta * BodyMotion.TURN_SPEED)
		heading = toward
		_model.rotation.y = heading
		aim_pitch = asin(clampf(aim.y, -1.0, 1.0))
	_move_body(delta)


## La marche, le souffle, le saut (body_motion.gd). match_view.gd reprend « motion » pour y
## ajouter l'arme et les coups.
func _move_body(delta: float) -> void:
	if delta <= 0.0:
		return
	var afoot := ride.is_empty() and not swimming and not flying
	var turn := angle_difference(_last_heading, _model.rotation.y) / delta
	_last_heading = _model.rotation.y
	motion.advance(delta, {"velocity": Vector3.ZERO if flying else Basis(Vector3.UP, -_model.rotation.y) * velocity,
			"turn": turn, "crouched": crouching, "airborne": afoot and not is_on_floor(), "fall": -velocity.y,
			"swimming": swimming, "mounted": not ride.is_empty(), "leaping": leaping and not is_on_floor(),
			"depth": data.water_depth(global_position) if data != null and afoot else 0.0,
			"slope": Footing.under(_model, Footing.PERSON.long, Footing.PERSON.wide) if afoot and is_on_floor() else Vector3.ZERO,
			"saddle_twist": wrapf(ride_heading - _model.rotation.y, -PI, PI), "seated": sit})
	motion.fill(_pose)
	motion.stand(_pose)
	_model.pose(_pose)


## Mon apparence (cosmetics.gd) ; à appeler après add_child.
func set_look(look: Dictionary) -> void:
	var mine := Cosmetics.clean(look)
	_model.set_person(mine)
	_model.dress(Body.look_colors(mine), Cosmetics.OUTFITS[mine.outfit].pattern, mine.crest)


## L'armure et les bottes portées (match_view.gd).
func wear(armor: int, boots: int) -> void:
	_model.wear(armor, boots)


## Mêmes formes que les autres (body_rig.gd). Le poing droit s'oriente avec l'arme.
func _build_model() -> void:
	_model = BodyRig.new()
	add_child(_model)
	_model.build()
	set_look(Cosmetics.default_look())


func _build_camera() -> void:
	_yaw = Node3D.new()
	_yaw.position.y = PIVOT_HEIGHT
	add_child(_yaw)
	_pitch = Node3D.new()
	_pitch.rotation.x = -0.25
	_yaw.add_child(_pitch)
	_arm = SpringArm3D.new()
	var probe := SphereShape3D.new()
	probe.radius = 0.25
	_arm.shape = probe
	_arm.spring_length = _distance
	_arm.collision_mask = 1
	_arm.add_excluded_object(get_rid())
	_pitch.add_child(_arm)
	_camera = Camera3D.new()
	_camera.far = 4000.0
	_camera.fov = FOV
	_arm.add_child(_camera)
	_camera.make_current()
