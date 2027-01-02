extends SceneTree
## Fluidité à 144 images par seconde : mon corps, et la caméra avec lui, avancent à chaque
## image et non à chaque pas de physique (60 par seconde).
## godot --headless --fixed-fps 144 --path . -s tests/smooth_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Player := preload("res://src/player/player.gd")
const Smooth := preload("res://src/view/smooth.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Rules := preload("res://src/game/rules.gd")
const Fullscreen := preload("res://src/view/fullscreen.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const PATH := "user://smooth_test.json"

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _run() -> void:
	await process_frame
	physics_interpolation = true
	var world := Node3D.new()
	world.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	root.add_child(world)
	var floor_body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(400, 2, 400)
	shape.shape = box
	shape.position.y = -1.0
	floor_body.add_child(shape)
	world.add_child(floor_body)
	var player := Player.new()
	world.add_child(player)
	player.local_control = false
	player.place(Vector3(0, 0.05, 0), Vector3(0, 0, -10))
	for k in 60:
		player.set_intent(Vector3(0, 0, -1), false, true)
		await process_frame
	var camera: Camera3D = player._camera
	var steps: Array[float] = []
	var last := camera.get_global_transform_interpolated().origin
	for k in 144:
		player.set_intent(Vector3(0, 0, -1), false, true)
		await process_frame
		var at := camera.get_global_transform_interpolated().origin
		steps.append(last.distance_to(at))
		last = at
	var mean := 0.0
	for s in steps:
		mean += s / steps.size()
	var still := steps.filter(func(s: float) -> bool: return s < mean * 0.5).size()
	_check(mean > 0.03, "le joueur n'avance pas (%.3f m par image)" % mean)
	_check(still <= 3, "%d images sur %d sans avancer : saccades" % [still, steps.size()])
	_check(steps.max() < mean * 1.7, "à-coup de %.3f m pour %.3f en moyenne" % [steps.max(), mean])
	# Une rotation adoucie fait le même chemin par seconde à 60 et à 144 images.
	var slow := 1.0
	var fast := 1.0
	for k in 60:
		slow *= 1.0 - Smooth.share(0.25, 1.0 / 60.0)
	for k in 144:
		fast *= 1.0 - Smooth.share(0.25, 1.0 / 144.0)
	_check(absf(slow - fast) < 0.001, "rotation différente selon la cadence")
	_contact()
	_settings()
	_full_screen()
	await _buttons()
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ fluidité : %s (%.3f m par image, %d arrêt(s), %d échec(s), %d erreur(s))" % [
			"ÉCHEC" if failed else "OK", mean, still, _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## Au corps à corps, à la portée de chaque arme, la pointe arrive sur la cible à l'impact ;
## de près, aucun pas ; après le coup, le corps revient à sa place.
func _contact() -> void:
	for weapon: String in ["fists", "dagger", "axe", "sword", "mace", "spear", "warhammer", "halberd", "cutlass"]:
		var stats: Dictionary = Rules.WEAPONS[weapon]
		var length := FighterView.weapon_reach(weapon)
		var tip := CombatAnim.strike_point(weapon, length)
		var anim := CombatAnim.new()
		anim.equip(weapon)
		anim.play_attack(weapon)
		anim.close_in(stats.range, length)
		anim.advance(stats.windup)
		_pose(anim)
		var short: float = float(stats.range) - float(CombatAnim.CONTACT.body) - (anim.advanced - tip.z)
		_check(short < 0.05, "%s : la pointe s'arrête à %.2f m de la cible" % [weapon, short])
		anim.advance(Rules.RECOVERY + 0.01)
		_pose(anim)
		_check(anim.advanced < 0.001, "%s : le pas reste après le coup" % weapon)
		anim.play_attack(weapon)
		anim.close_in(0.8, length)
		_check(anim.step == 0.0, "%s : un pas de trop de près" % weapon)


## Le combat posé par-dessus un corps immobile, comme à l'écran.
func _pose(anim: CombatAnim) -> void:
	var motion := BodyMotion.new()
	var pose := BodyPose.new()
	motion.fill(pose)
	anim.apply(pose, motion)


## Le choix se garde, à côté de l'affichage et des ombres, sans les effacer.
func _settings() -> void:
	DirAccess.remove_absolute(PATH)
	_check(DisplaySettings.load_cap(PATH) == DisplaySettings.DEFAULT_CAP
			and DisplaySettings.load_vsync(PATH), "réglage d'usine")
	DisplaySettings.save_choice("leger", PATH)
	DisplaySettings.save_frames(144, false, PATH)
	_check(DisplaySettings.load_choice(PATH) == "leger" and DisplaySettings.load_cap(PATH) == 144
			and not DisplaySettings.load_vsync(PATH), "144 sans synchro, affichage gardé")
	DisplaySettings.save_choice("normal", PATH)
	_check(DisplaySettings.load_cap(PATH) == 144, "changer l'affichage a oublié la cadence")
	for bad: Variant in [7, -1, 60.5, "144", null]:
		_check(DisplaySettings.clean_cap(bad) == DisplaySettings.DEFAULT_CAP, "cadence %s" % str(bad))
	DirAccess.remove_absolute(PATH)


## F11 et Alt+Entrée, pas Entrée seule ; le choix se garde sans effacer les autres réglages.
func _full_screen() -> void:
	DisplaySettings.save_choice("leger", PATH)
	var full := Fullscreen.new()
	root.add_child(full)
	full.path = PATH
	full.restore()
	_check(not full.on, "plein écran sans l'avoir demandé")
	for press: Array in [[KEY_F11, false, true], [KEY_ENTER, false, true], [KEY_ENTER, true, false], [KEY_F11, false, true]]:
		var event := InputEventKey.new()
		event.keycode = press[0]
		event.alt_pressed = press[1]
		event.pressed = true
		root.push_input(event)
		_check(full.on == press[2], "touche %s, Alt %s : %s" % [press[0], press[1], full.on])
	_check(Fullscreen.load_choice(PATH) and DisplaySettings.load_choice(PATH) == "leger", "plein écran gardé, affichage aussi")
	full.free()
	DirAccess.remove_absolute(PATH)


## Les trois boutons font le tour des choix et la manette peut s'y arrêter.
func _buttons() -> void:
	var main: Node = load("res://src/main.gd").new()
	var box := VBoxContainer.new()
	root.add_child(box)
	main._add_frame_buttons(box)
	var buttons := box.find_children("*", "Button", true, false)
	_check(buttons.size() == 3, "trois boutons")
	var before := Engine.max_fps
	var seen := {}
	for k in DisplaySettings.FRAME_CAPS.size():
		buttons[0].pressed.emit()
		seen[Engine.max_fps] = true
	_check(seen.size() == DisplaySettings.FRAME_CAPS.size(), "toutes les cadences : %s" % [seen.keys()])
	buttons[1].pressed.emit()
	_check(not main.vsync, "synchro coupée")
	for wanted: bool in [true, false]:
		buttons[2].pressed.emit()
		_check(main._fullscreen.on == wanted, "plein écran : %s attendu" % wanted)
		_check(buttons[2].text.ends_with(DisplaySettings.ON if wanted else DisplaySettings.OFF), "bouton : " + buttons[2].text)
	for button: Button in buttons:
		_check(button.focus_mode != Control.FOCUS_NONE, "hors d'atteinte à la manette")
	Engine.max_fps = before
	box.free() # le menu se refait : l'ancien bouton n'écoute plus
	main._fullscreen.toggle()
	main._fullscreen.free()
	main.free()
	await process_frame


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : " + what)
