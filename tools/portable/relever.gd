extends SceneTree
## Relève un habitant (src/creatures/folk.gd) tel que le jeu le montre, pour en faire un modèle ordinaire
## (rendre_portable.py) : ses pièces avec leurs parts de souplesse (soft_joints.gd), son image, et ses
## gestes image par image, avec son allure (gaits.gd) et son maintien (bearing.gd). Rien n'est affiché.
## godot --headless --path . -s tools/portable/relever.gd -- --modele=soldat_sentinelle --out=<dossier>

const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const Motion := preload("res://src/view/body_motion.gd")
const Bearing := preload("res://src/view/bearing.gd")
const Combat := preload("res://src/view/combat_anim.gd")
const Collapse := preload("res://src/view/collapse.gd")
const Gestures := preload("res://src/view/gestures.gd")
const Decor := preload("res://src/view/decor.gd")
const Rules := preload("res://src/game/rules.gd")

const RATE := 60 ## images par seconde : l'impact d'un coup (0,25 s) tombe sur une image
const WARM := 3.0 ## s : il prend sa pose avant qu'on le relève
## Un geste par entrée. seconds : sa durée ; melt : sur combien de secondes la fin se fond dans le début,
## pour boucler ; turns : pas complets par seconde (l'allure en découle) ; guard : l'arme prête ; act : son
## geste à lui, de temps en temps ; death : comment il tombe. Ses coups s'y ajoutent (_strikes).
const CLIPS := {
	"Repos": {"seconds": 8.0, "melt": 1.0},
	"Habitude": {"act": true},
	"Marche": {"turns": 1.0},
	"Course": {"turns": 1.5},
	"Garde": {"seconds": 8.0, "melt": 1.0, "guard": true},
	"Mort": {"death": "back"},
}
## Ce que soft_joints.gd (hang) dit de l'étoffe sous la ceinture, dans cet ordre : le bassin la porte.
const CLOTH: Array[StringName] = [&"hang_front_left", &"hang_front_right", &"hang_back_left", &"hang_back_right", &"hang_sides"]
const DEATH_HOLD := 0.35 ## s : il reste au sol à la fin de sa chute
const AIM := 0.6 ## s : il vise avant de tirer

var _view: Node3D
var _weapon := ""


func _initialize() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	var who := _find(args.modele)
	if who.is_empty():
		push_error("%s n'est pas un modèle de folk.gd" % args.modele)
		quit(1)
		return
	var stats: Dictionary = Catalog.KINDS[who.kind]
	_weapon = FolkLooks.arms(who.kind, who.breed)[0]
	_view = CreaturesView.make(who.kind)
	root.add_child(_view)
	_view.setup({"id": 1, "kind": who.kind, "breed": who.breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "weapon": _weapon,
			"armor": stats.get("armor", 0), "shield": stats.get("shield", 0)})
	_view.set_process(false)
	var clips := CLIPS.duplicate()
	clips.merge(_strikes())
	var out := {"model": args.modele, "rate": RATE, "scale": _view.scale.x, "clips": {}}
	for name: String in clips:
		var clip := _record(clips[name])
		if not clip.is_empty():
			out.clips[name] = clip
	_record({"seconds": 0.0}) # tranquille, il a tout sur lui
	out.pieces = _pieces()
	_record({"seconds": 0.0, "guard": true}) # au repos strict, il tient son arme et son bouclier comme en garde
	_view._rig.rest()
	_view._shield.transform = _view.anim.shield_transform(_view._rig)
	out.rest = _bones()
	DirAccess.make_dir_recursive_absolute(args.out)
	Decor._read(load(Decor.PICTURES % args.modele), 1.0).save_png("%s/%s.png" % [args.out, args.modele])
	var file := FileAccess.open("%s/%s.json" % [args.out, args.modele], FileAccess.WRITE)
	file.store_string(JSON.stringify(out))
	file.close()
	print("%s : %d pièces, gestes %s" % [args.modele, out.pieces.size(), ", ".join(PackedStringArray(out.clips.keys()))])
	_view.free()
	quit()


## La sorte de personne qui porte ce modèle, et son rang parmi les siens.
static func _find(model: String) -> Dictionary:
	for kind: String in Folk.LOOKS:
		for breed in Folk.of(kind).size():
			if Folk.entry(kind, breed).model == model:
				return {"kind": kind, "breed": breed}
	return {}


## Un geste par façon de frapper avec son arme ; un tir, s'il en a une qui tire.
func _strikes() -> Dictionary:
	if Combat.is_ranged(_weapon):
		return {"Tir": {"strike": 0, "aim": AIM}}
	var out := {}
	for k: int in Gestures.STRIKES[Combat.style(_weapon)].size():
		out["Attaque_%d" % (k + 1)] = {"strike": k}
	return out


# --- Gestes ------------------------------------------------------------------

## Les images d'un geste ; rien s'il ne l'a pas.
func _record(clip: Dictionary) -> Dictionary:
	var own: Dictionary = Bearing.BEARINGS.get(_view._model, {})
	var act: Dictionary = own.get("act", {})
	if clip.has("act") and not act.has("every"):
		return {}
	var anim: RefCounted = _view.anim
	var motion: RefCounted = _view._motion
	anim.stop()
	_view._speed = 0.0
	var seconds: float = clip.get("seconds", 0.0)
	if clip.has("turns"): # le pas dure un nombre entier d'images ; un petit corps va moins vite
		_view._speed = _view.scale.y * (float(clip.turns) / float(motion.manner.quick) - float(Motion.STEP.cadence)) / float(Motion.STEP.cadence_speed)
		seconds = 1.0 / float(clip.turns)
	if _view._bearing != null: # son geste ne vient que quand on le demande
		_view._bearing._how = own.merged({"act": act if clip.has("act") else {}}, true)
	for k in int(WARM * RATE):
		if clip.has("act"): # il commence juste à la première image relevée
			_view._bearing._clock = float(act.every) - _view._bearing._late - float(int(WARM * RATE) - k) / RATE
		_step(clip)
	if clip.has("death"):
		return {"frames": _fall(clip.death)}
	var out := {"frames": [], "speed": _view._speed}
	if clip.has("act"):
		seconds = float(act.seconds) + Bearing.ACT_BLEND
	if clip.has("aim"):
		for k in int(float(clip.aim) * RATE):
			anim.aiming = true
			_step(clip)
			out.frames.append(_bones())
	if clip.has("strike"):
		_view.play_attack(_weapon)
		anim.aiming = false
		anim.variant = clip.strike
		seconds = anim.windup() + Rules.RECOVERY + Combat.SETTLE
		out.impact = float(clip.get("aim", 0.0)) + anim.windup()
	if clip.has("turns") or clip.has("melt"):
		out.melt = roundi(float(clip.get("melt", 0.0)) * RATE)
	for k in roundi((seconds + float(clip.get("melt", 0.0))) * RATE) + 1:
		if k > 0:
			_step(clip)
		out.frames.append(_bones())
	return out


func _step(clip: Dictionary) -> void:
	if clip.get("guard", false) or clip.has("strike") or clip.has("death"):
		_view.anim._alert = maxf(_view.anim._alert, 1.0)
	if clip.has("turns"): # ni son souffle ni ses petits mouvements ne tombent rond dans un pas
		_view._motion._clock = 0.0
		if _view._bearing != null:
			_view._bearing._clock = 0.0
	_view._way = Vector3.FORWARD
	_view._clock += 1.0 / RATE
	_view._animate(1.0 / RATE)


func _fall(way: String) -> Array:
	var fall := Collapse.new()
	fall.start(way, _view._pose, false, Collapse.thickness(_view._rig, way), false)
	var frames := []
	for k in ceili((Collapse.SECONDS + DEATH_HOLD) * RATE) + 1:
		fall.fill(_view._pose, float(k) / RATE)
		_view._rig.pose(_view._pose)
		frames.append(_bones())
	return frames


## Où est chaque articulation, vue de la personne.
func _joints() -> Dictionary:
	var rig: Node3D = _view._rig
	var out := {"hips": rig.hips, "chest": rig.chest, "neck": rig.neck, "weapon": rig.hand, "shield": _view._shield}
	for i in 2:
		var side: String = ["_l", "_r"][i]
		out.merge({"arm" + side: rig.arms[i], "elbow" + side: rig.elbows[i], "wrist" + side: rig.wrists[i], "leg" + side: rig.legs[i],
				"knee" + side: rig.knees[i], "ankle" + side: rig.ankles[i]})
	return out


func _bones() -> Dictionary:
	var out := {}
	var joints := _joints()
	for name: String in joints:
		out[name] = _numbers(_from_view(joints[name]))
	out.cloth = []
	for name in CLOTH: # comment tombe l'étoffe
		var way: Variant = _view._rig.skirt.get_instance_shader_parameter(name)
		for k in 4 if way is Vector4 else 3:
			out.cloth.append(way[k])
	return out


func _from_view(node: Node3D) -> Transform3D:
	var out := node.transform
	while node.get_parent() != _view:
		node = node.get_parent()
		out = node.transform * out
	return out


static func _numbers(t: Transform3D) -> Array:
	return [t.basis.x.x, t.basis.x.y, t.basis.x.z, t.basis.y.x, t.basis.y.y, t.basis.y.z, t.basis.z.x, t.basis.z.y, t.basis.z.z,
			t.origin.x, t.origin.y, t.origin.z]


# --- Pièces ------------------------------------------------------------------

## Tout ce qu'on voit de la personne, chaque pièce avec l'articulation qui la porte. part : la maille où la ranger.
func _pieces() -> Array:
	var names := {}
	var joints := _joints()
	for name: String in joints:
		names[joints[name]] = name
	var parts := {_view._weapon_node: "Arme", _view._shield: "Bouclier", _view._kept: "Main_gauche"}
	var out := []
	for node: MeshInstance3D in _view._rig.find_children("*", "MeshInstance3D", true, false):
		if node.mesh == null or not node.is_visible_in_tree():
			continue
		var holder: Node3D = node
		var place := Transform3D.IDENTITY
		while not names.has(holder):
			place = holder.transform * place
			holder = holder.get_parent()
		for k in node.mesh.get_surface_count():
			var paint := node.get_active_material(k) as ShaderMaterial
			if paint == null: # une corde ou un galon que le code dessine
				print("laissé : une surface sans image sur ", names[holder])
				continue
			var arrays := node.mesh.surface_get_arrays(k)
			out.append({"joint": names[holder], "part": parts.get(node, "Corps"), "place": _numbers(place),
					"at": _packed(arrays[Mesh.ARRAY_VERTEX]), "normal": _packed(arrays[Mesh.ARRAY_NORMAL]), "uv": _packed(arrays[Mesh.ARRAY_TEX_UV]),
					"color": _packed(arrays[Mesh.ARRAY_COLOR]), "index": _packed(arrays[Mesh.ARRAY_INDEX])})
	return out


static func _packed(values: Variant) -> String:
	return Marshalls.raw_to_base64(values.to_byte_array())
