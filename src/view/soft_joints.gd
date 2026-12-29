extends RefCounted
## Cou, épaules, coudes, poignets et genoux souples des personnages détaillés : une manche est cousue au
## buste et passe le coude d'un seul tenant, elle ne tourne donc pas d'un bloc. Chaque sommet garde
## deux parts, rangées dans sa couleur par graver.gd : le bleu, de combien l'os d'avant le tient
## encore (le buste, pour le haut du bras) ; 1 moins l'alpha, de combien il suit déjà l'os d'après
## (l'avant-bras). shaders/body_bend.gdshaderinc le tourne d'autant et body_rig.gd donne les rotations à
## chaque pose. Un maillage sans parts (bleu 0, alpha 1) reste raide. Apparence seule.
## Au poignet, l'avant-bras et la main se partagent le même pli : chacun suit l'autre au-delà de la
## jointure, si bien que la peau et la manchette plient ensemble, quel que soit l'angle du manche.
## Au buste, ce qui est posé sur les bras (châle, cape, collet, fourrure) les suit exactement comme la
## manche qu'il couvre : elle ne passe jamais au travers. Le bleu est la part du bras droit, 1 moins
## l'alpha celle du gauche.
## Au cou, le bas de ce que porte la tête (gorge, barbe, capuche, voile) reste posé sur le buste : quand
## elle tourne, la peau ne sort pas du col et une longue barbe ne traverse pas la poitrine.
## Sous la ceinture, ce qui pend (jupe, robe, pans de manteau) n'est cousu à aucun os : les genoux et
## les talons le poussent (hang) et il retombe d'aplomb. Le bleu dit alors de combien le sommet pend
## (m), 1 moins l'alpha s'il est devant (0) ou derrière (1).
## À la taille (WAIST), le corps passe du bassin à la poitrine, et la jupe plie comme le buste : la ceinture
## reste cousue, et un manteau, une veste ou une cape ne croise pas la jupe qu'il couvre. Entre ces deux
## hauteurs, le bleu est nul et 1 moins l'alpha dit de combien le bassin tient encore le sommet.

const Body := preload("res://src/view/body_parts.gd")

## Réglages du corps humain (m). armpit : creux de l'aisselle droite, vu de l'épaule (x, y) ; la
## manche s'ouvre en éventail autour de lui, de l'emmanchure (debout) jusqu'au bras (couché).
## fan : longueur de manche que vaut tout l'éventail ; sewn, free : sur cette longueur, où la manche
## se décolle du buste et où le bras l'emporte tout à fait ; elbow, knee, wrist : demi-hauteur du
## pli ; elbow_at, knee_at : hauteur du coude vu de l'épaule, du genou vu de la hanche ; wrist_at :
## de la poignée à la jointure du poignet ; hold : la poignée, vue du coude ; cuff : à cette
## distance de l'os (de, à), une manche large cesse de plier avec la main ; over : ce que porte le
## bras au buste, à cette distance de son axe (de, à) et à cette hauteur vue de l'épaule (over_low,
## de bas en haut) ; flank : coincé entre le bras et le corps (à moins de tant devant ou derrière son
## axe : de, à), c'est le flanc du buste, il ne suit pas le bras ; neck : de quelle hauteur à quelle
## autre le cou passe du buste à la tête.
const HUMAN := {"armpit": Vector2(-0.078, -0.103), "fan": 0.10, "sewn": 0.010, "free": 0.185,
		"elbow": 0.060, "knee": 0.070, "elbow_at": Body.ELBOW.y, "knee_at": Body.KNEE.y,
		"wrist": 0.024, "wrist_at": 0.082, "cuff": Vector2(0.050, 0.085), "hold": Body.HAND - Body.ELBOW,
		"over": Vector2(0.105, 0.145), "over_low": Vector2(-0.30, -0.20), "flank": Vector2(0.04, 0.08), "neck": Vector2(1.425, 1.525)}
## Ce qui change pour des bras nus : la boule de l'épaule monte avec le bras, et rien du buste ne repose dessus.
const BARE := {"sewn": 0.004, "free": 0.100, "over": Vector2(-2.0, -1.0)}
## Pour une cape qui pend derrière les bras : ils ne lèvent que ce qui est posé sur l'épaule.
const CLOAKED := {"over_low": Vector2(-0.12, -0.04)}
## Réglages de ce qui pend (m, rad). Vu de côté, chaque panneau, devant et derrière, est un fil tendu
## depuis la ceinture qui passe au large du genou et de la cheville, puis tombe d'aplomb. top : hauteur
## de la ceinture ; out : de l'axe du corps au tissu, à la ceinture ; back : demi-épaisseur du passage
## de devant à derrière, à la ceinture, puis de combien il s'élargit par mètre plus bas ; knee, ankle : place que prend la jambe autour de ses os ; heel : derrière, cette
## place est centrée là, vue de la cheville, pour que le talon n'en sorte pas.
## Évasement au repos, à cette distance de la ceinture : flare (de combien il s'ouvre, à partir d'où,
## au plus), puis low entre le genou et la cheville. relax : sous un genou qui le pousse, le tissu
## rentre de cette part ; pull : un panneau poussé tire l'autre d'autant ; soft : arrondi des contacts ;
## round : l'arrondi à la ceinture (ROUND.x, body_bend.gdshaderinc), qui ramène le tissu vers la jambe levée ;
## lie : quand le corps bascule, de combien l'étoffe se rabat au plus sur les jambes ; flat : couché sur
## le côté, quelle part de ce qui en dépasse s'affaisse dessus.
const SKIRT := {"top": 0.90, "out": 0.12, "back": Vector2(0.09, 0.10), "knee": 0.10, "ankle": 0.075, "heel": Vector3(0, -0.03, 0.05),
		"flare": Vector3(0.34, 0.27, 0.05), "low": 0.05, "relax": 0.3, "pull": 0.2, "soft": 0.10, "round": 0.05, "lie": 0.35, "flat": 0.8}
const ASIDE := 0.95 ## une jambe ne s'écarte jamais tout à fait à l'horizontale (sinus)
## Une cuisse levée écarte le tissu qui la touche. bent : de quand à quand (1 moins le cosinus de son angle) ;
## room : à cette distance de sa peau (m) ; most : son rayon, sans compter ce qui dépasse seul.
const THIGH := {"bent": Vector2(0.06, 0.35), "room": 0.008, "most": 0.97}
const THIGHS: Array[StringName] = [&"hang_thigh_left", &"hang_thigh_right"]
const HANGS := 10.0 ## hauteur sous laquelle tout pend, pour une pièce qui n'est que jupe
## Hauteurs entre lesquelles le ventre plie (m) : le corps suit le bassin en bas, la poitrine en haut.
const WAIST := Vector2(0.82, 1.07)
const HEM := 0.004 ## ce qui pend de moins que cela (m) ne pend pas encore : le plus petit bleu qu'un sommet garde
const PANELS: Array[Array] = [[&"hang_front_left", &"hang_back_left"], [&"hang_front_right", &"hang_back_right"]]
## Matières dures : un morceau d'un seul tenant (boucle, rivet, épaulière) ne se tord pas, il prend
## les parts de son milieu.
const HARD: Array[String] = ["metal", "os", "bois", "ecorce", "bouleau", "roche", "lueur", "bouclier", "corne", "ivoire", "boucle", "perle"]
## Sauf celles-ci : une cotte de mailles suit le bras comme une étoffe.
const SUPPLE: Array[String] = ["metal_maille"]
## Un long objet raide qui pend à la ceinture (un fourreau, ses garnitures et ses courroies) : il suit le pan de
## derrière d'un seul élan, sans plier au genou. STIFF_MARK : le vert de ses sommets, pour body_bend.gdshaderinc.
const STIFF := "fourreau_long"
const STIFF_MARK := 0.5
## Une facette ne plie pas : plus longue que cela à la taille ou dessous (m), elle coupe au plus court quand la
## jambe pousse le tissu, et sa doublure ou la jupe du dessous sort au travers.
const CREASE := 0.065


static var _girths := {} ## maille d'une cuisse -> son rayon, déjà mesuré


## Les parts des sommets d'une surface : x pour l'os d'avant, y pour l'os d'après. Vide si la pièce
## (torse, bras_d, avant_bras_g, cuisse_d, tibia_g…) ne plie pas. material : nom de la matière Blender.
static func weights(arrays: Array, piece: String, material: String, joints := HUMAN) -> PackedVector2Array:
	var limb := _limb(piece)
	if limb == "":
		return PackedVector2Array()
	var place: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var hard := _hard(material)
	var rigid := is_stiff(material)
	var loads: Array = joints.get("loads", []) if limb == "torse" else []
	var middles := PackedVector3Array() # le milieu et le haut du morceau de chaque sommet
	var tops := PackedFloat32Array()
	if hard or not loads.is_empty():
		var lumps := _lumps(place, arrays[Mesh.ARRAY_INDEX])
		middles = lumps[0]
		tops = lumps[1]
	var side := -1.0 if piece.ends_with("_g") else 1.0
	var out := PackedVector2Array()
	out.resize(place.size())
	for i in place.size():
		if loads.any(func(box: AABB) -> bool: return box.has_point(middles[i])):
			continue # la poitrine porte ce morceau d'un bloc
		var p := middles[i] if hard else place[i]
		match limb:
			"bras":
				out[i] = Vector2(_held(Vector2(p.x * side, p.y), joints), _past(p.y - float(joints.elbow_at), joints.elbow))
			"avant_bras":
				out[i] = Vector2(1.0 - _past(p.y, joints.elbow), _hand_part(p, joints))
			"cuisse":
				out[i] = Vector2(0.0, _past(p.y - float(joints.knee_at), joints.knee))
			"tibia":
				out[i] = Vector2(1.0 - _past(p.y, joints.knee), 0.0)
			"poing":
				out[i] = Vector2(0.0, _past(p.x * side + float(joints.wrist_at), joints.wrist))
			"tete":
				out[i] = Vector2(1.0 - smoothstep(joints.neck.x, joints.neck.y, p.y), 0.0)
			"bas":
				out[i] = _hung(p, rigid)
			"torse":
				if hard and tops[i] > WAIST.y and 2.0 * p.y - tops[i] < WAIST.y:
					continue # une pièce dure qui monte jusqu'à la poitrine y tient d'un bloc
				out[i] = _hung(p, rigid) if p.y < WAIST.y else Vector2(_carried(p - Body.SHOULDER, joints),
						_carried(Vector3(-p.x, p.y, p.z) - Body.SHOULDER, joints))
	return out


## La même surface, dont ce qui pend a des facettes assez petites pour plier (CREASE). Deux facettes voisines
## coupent leur arête commune au même milieu : rien ne s'ouvre.
static func refined(arrays: Array, piece: String, material: String) -> Array:
	if not _limb(piece) in ["torse", "bas"] or _hard(material) or is_stiff(material):
		return arrays
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV]:
		out[kind] = arrays[kind].duplicate()
	var middles := {} # arête (le plus petit sommet d'abord) -> son milieu
	var whole := PackedInt32Array()
	var left: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	while not left.is_empty():
		var cut := PackedInt32Array()
		for t in range(0, left.size(), 3):
			var middle := PackedInt32Array()
			for k in 3:
				middle.append(_middle(out, left[t + k], left[t + (k + 1) % 3], middles))
			var first := 0 # un coin dont l'arête est coupée, juste après une arête entière s'il y en a une
			while first < 3 and (middle[first] < 0 or (middle[(first + 2) % 3] >= 0 and middle.has(-1))):
				first += 1
			if first == 3:
				whole.append_array(left.slice(t, t + 3))
				continue
			var a := left[t + first]
			var b := left[t + (first + 1) % 3]
			var c := left[t + (first + 2) % 3]
			var ab := middle[first]
			var bc := middle[(first + 1) % 3]
			var ca := middle[(first + 2) % 3]
			if bc < 0:
				cut.append_array([a, ab, c, ab, b, c])
			elif ca < 0:
				cut.append_array([ab, b, bc, a, ab, bc, a, bc, c])
			else:
				cut.append_array([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca])
		left = cut
	out[Mesh.ARRAY_INDEX] = whole
	return out


## Le sommet au milieu d'une arête trop longue qui pend, ajouté à la surface la première fois ; -1 : elle reste entière.
static func _middle(arrays: Array, a: int, b: int, middles: Dictionary) -> int:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	if minf(at[a].y, at[b].y) >= WAIST.y or at[a].distance_to(at[b]) <= CREASE:
		return -1
	var edge := Vector2i(mini(a, b), maxi(a, b))
	if not middles.has(edge):
		middles[edge] = at.size()
		for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV]:
			var half: Variant = (arrays[kind][a] + arrays[kind][b]) / 2.0
			arrays[kind].append(half.normalized() if kind == Mesh.ARRAY_NORMAL else half)
	return middles[edge]


## Les réglages d'un modèle : ceux du corps humain, avec les cotes de son fichier .json (« aisselle » :
## [x, y] ; « coude », « genou » : hauteurs ; « main » : la poignée, vue du coude ; « cou » : [bas, haut] ;
## « bras_nus » : BARE ; « cape » : CLOAKED ; « charge » : des boîtes, deux coins chacune. Une hotte, une couverture
## roulée ou un plateau ne plie pas avec la taille : la poitrine porte d'un bloc les morceaux qui y ont leur milieu).
static func joints_of(path: String) -> Dictionary:
	var joints := HUMAN.duplicate()
	var sizes: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if sizes is Dictionary:
		if sizes.has("aisselle"):
			joints.armpit = Vector2(sizes.aisselle[0], sizes.aisselle[1])
		if sizes.get("bras_nus", false):
			joints.merge(BARE, true)
		if sizes.get("cape", false):
			joints.merge(CLOAKED, true)
		joints.elbow_at = sizes.get("coude", joints.elbow_at)
		joints.knee_at = sizes.get("genou", joints.knee_at)
		if sizes.has("main"):
			joints.hold = Vector3(sizes.main[0], sizes.main[1], sizes.main[2])
		if sizes.has("cou"):
			joints.neck = Vector2(sizes.cou[0], sizes.cou[1])
		joints.loads = []
		for box: Array in sizes.get("charge", []):
			var corners := box.map(func(at: Array) -> Vector3: return Vector3(at[0], at[1], at[2]))
			joints.loads.append(AABB(corners[0], corners[1] - corners[0]).abs())
	return joints


## La couleur d'un sommet avec ses parts.
static func painted(color: Color, parts: Vector2) -> Color:
	return Color(color.r, color.g, parts.x, 1.0 - parts.y)


## Tourne une pièce selon sa pose : bone, son os ; before : l'os d'avant le tient encore ; after :
## l'os d'après (null : aucun).
static func bend(node: MeshInstance3D, bone: Node3D, before: bool, after: Node3D) -> void:
	if before:
		node.set_instance_shader_parameter(&"joint_held", _turn(bone.basis.transposed()))
	if after != null:
		node.set_instance_shader_parameter(&"joint_next", _turn(after.basis))
		node.set_instance_shader_parameter(&"joint_next_at", after.position)


## Ce qui est posé sur les épaules suit les bras (droit, gauche).
static func bend_torso(nodes: Array[MeshInstance3D], right: Node3D, left: Node3D) -> void:
	var turns := [_turn(right.basis), _turn(left.basis)]
	for node in nodes:
		node.set_instance_shader_parameter(&"joint_held", turns[0])
		node.set_instance_shader_parameter(&"joint_held_at", right.position)
		node.set_instance_shader_parameter(&"joint_next", turns[1])
		node.set_instance_shader_parameter(&"joint_next_at", left.position)


## Le bas de la gorge, d'une barbe ou d'une capuche reste au buste. neck : la tête vue du buste. Une coiffure
## mise à l'échelle d'une autre tête tourne pourtant autour du même point.
static func bend_neck(nodes: Array[MeshInstance3D], neck: Basis) -> void:
	var turned := _turn(neck.transposed())
	for node in nodes:
		var own := Transform3D(node.basis, Vector3.ZERO if node.position == -Body.NECK else node.position)
		node.set_instance_shader_parameter(&"joint_held", turned)
		node.set_instance_shader_parameter(&"joint_held_at", own.affine_inverse() * Body.NECK)


## Rayon d'une cuisse autour de son os (m). Mesuré une fois par maille.
static func girth(thigh: Mesh) -> float:
	if not _girths.has(thigh):
		var found := PackedFloat32Array()
		for s in (thigh.get_surface_count() if thigh != null else 0):
			for at: Vector3 in thigh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				found.append((at - Vector3(0, minf(at.y, 0.0), 0)).length())
		found.sort()
		_girths[thigh] = found[int(found.size() * float(THIGH.most))] if not found.is_empty() else 0.0
	return _girths[thigh]


## Pose ce qui pend sur ces pièces : hips, le bassin dans le modèle ; thighs, shins et feet : cuisses, tibias et
## pieds (gauche, droite), vus du bassin ; thick : rayon des cuisses (m) ; down : le bas, vu du modèle (un corps
## qui tombe).
static func hang(nodes: Array[MeshInstance3D], hips: Basis, thighs: Array[Basis], shins: Array[Basis], feet: Array[Basis], thick := 0.0, down := Vector3.DOWN) -> void:
	var fallen := hips.transposed() * down
	var lean := _lean(fallen) # le tissu tombe d'aplomb même si le corps penche
	var flat := smoothstep(SKIRT.lie, 1.0, absf(fallen.x)) # couché sur le côté : il se pose sur les jambes
	var plumb := Vector2(_drape(lean), _drape(-lean)) # devant, derrière : vers le dehors
	var hip := float(SKIRT.top) - Body.HIP.y
	var sides := Vector4.ZERO
	for i in 2:
		var knee := thighs[i] * Body.KNEE
		var ankle := knee + shins[i] * Body.ANKLE
		var heel := ankle + feet[i] * SKIRT.heel
		var front := _panel(plumb.x, Vector2(-knee.z, hip - knee.y), Vector2(-ankle.z, hip - ankle.y))
		var behind := _panel(plumb.y, Vector2(knee.z, hip - knee.y), Vector2(heel.z, hip - heel.y))
		var pushed := Vector2(maxf(front.x - plumb.x, 0.0), maxf(behind.x - plumb.y, 0.0)) * float(SKIRT.pull)
		front.x -= pushed.y
		behind.x -= pushed.x
		# Vers le côté, le tissu suit la jambe qui s'écarte, celle qui se croise seulement s'il est posé dessus.
		var side := -1.0 if i == 0 else 1.0
		var bones := Vector2(knee.x, ankle.x) * side
		var aside := Vector2(_most(0.0, bones.x, 0.02), _most(0.0, bones.y, 0.02)).lerp(bones, flat) * side
		sides[2 * i] = clampf(aside.x / -Body.KNEE.y, -ASIDE, ASIDE)
		sides[2 * i + 1] = clampf((aside.y - aside.x) / -Body.ANKLE.y, -ASIDE, ASIDE)
		var way := knee.normalized()
		var push := (thick + float(THIGH.room)) * smoothstep(THIGH.bent.x, THIGH.bent.y, 1.0 + way.y)
		for node in nodes:
			node.set_instance_shader_parameter(PANELS[i][0], front)
			node.set_instance_shader_parameter(PANELS[i][1], behind)
			node.set_instance_shader_parameter(THIGHS[i], Vector4(way.x, way.y, way.z, push))
	for node in nodes:
		node.set_instance_shader_parameter(&"hang_sides", sides)
		node.set_instance_shader_parameter(&"hang_flat", flat * float(SKIRT.flat))


## Dit d'où pend une pièce : top, la hauteur sous laquelle tout y pend.
static func hang_from(node: MeshInstance3D, top: float) -> void:
	node.set_instance_shader_parameter(&"hang_top", top)


## Plie la taille : le bas de ce que porte le buste suit le bassin, le haut de ce que porte le bassin suit la poitrine.
static func bend_waist(above: Array[MeshInstance3D], below: Array[MeshInstance3D], chest: Basis, hips: Basis) -> void:
	var turns := [_turn(chest.transposed() * hips), _turn(hips.transposed() * chest)]
	for node in above:
		node.set_instance_shader_parameter(&"waist_turn", turns[0])
	for node in below:
		node.set_instance_shader_parameter(&"waist_turn", turns[1])


## Rentre une étoffe sous ce qui la couvre : voir « tight », body_bend.gdshaderinc.
static func tuck(node: MeshInstance3D, how: Vector4) -> void:
	node.set_instance_shader_parameter(&"tight", how)


## Vers où tombe un panneau quand l'aplomb s'écarte de lean : il se rabat un peu sur les jambes, ou s'en
## écarte ; couché dessus, le sol l'arrête et le ramène à plat.
static func _drape(lean: float) -> float:
	var lie: float = SKIRT.lie
	return clampf(lean, -lie, lie) * (1.0 - smoothstep(lie, PI / 2.0, lean))


## Un panneau de tissu vu de côté : x, son angle avec l'aplomb de la ceinture au pli ; y, son angle après
## le pli ; z, la longueur jusqu'au pli. plumb : l'aplomb ; knee, ankle : où sont les os (vers le
## dehors, sous la ceinture).
static func _panel(plumb: float, knee: Vector2, ankle: Vector2) -> Vector3:
	var out := Vector2(SKIRT.out, 0.0)
	var past_knee := knee - out
	var past_ankle := ankle - out
	var far := Vector2(past_knee.length(), past_ankle.length())
	var by_knee := _graze(past_knee, SKIRT.knee) - _flare(far.x)
	var by_ankle := _graze(past_ankle, SKIRT.ankle) - _flare(far.y)
	var soft: float = SKIRT.soft
	var high := _most(plumb, _most(by_knee, by_ankle, soft / 2.0), soft)
	var heel := smoothstep(-0.10, 0.10, by_ankle - by_knee) # c'est le talon qui pousse, pas le genou
	var drop := plumb - float(SKIRT.relax) * (high - plumb)
	var fold := Vector2.from_angle(PI / 2.0 - high - _flare(far.x)) * far.x # où le tissu passe le genou
	var rest := past_ankle - fold
	var low := lerpf(_most(drop, minf(_tangent(Vector2(rest.x, maxf(rest.y, 0.02)), SKIRT.ankle) - float(SKIRT.low), 1.7), soft), drop, heel)
	var reach := lerpf(far.x, far.y, heel)
	var wide := lerpf(SKIRT.knee, SKIRT.ankle, heel)
	return Vector3(high, low, sqrt(maxf(reach * reach - wide * wide, 0.01)) + wide * tan(clampf(high - low, 0.0, 1.7) / 2.0))


## Plie un poignet : fore, la maille de l'avant-bras ; fist, celle de la main ; hold, la poignée vue
## du coude ; hand, le sens de la main (du poignet vers les doigts) vu du coude ; side : 1 à droite,
## -1 à gauche ; at : de la poignée à la jointure.
static func bend_wrist(fore: MeshInstance3D, fist: MeshInstance3D, hold: Vector3, hand: Basis, side: float, at: float) -> void:
	var arm := hold.normalized()
	var fingers := hand.x * side
	fore.set_instance_shader_parameter(&"joint_next", _packed(Quaternion(arm, fingers)))
	fore.set_instance_shader_parameter(&"joint_next_at", hold - arm * at)
	var palm := Vector3(side, 0, 0)
	fist.set_instance_shader_parameter(&"joint_next", _packed(Quaternion(palm, hand.transposed() * arm)))
	fist.set_instance_shader_parameter(&"joint_next_at", -palm * at)


static func _turn(basis: Basis) -> Vector4:
	return _packed(basis.get_rotation_quaternion())


static func _packed(q: Quaternion) -> Vector4:
	return Vector4(q.x, q.y, q.z, q.w) if q.w >= 0.0 else Vector4(-q.x, -q.y, -q.z, -q.w)


static func _limb(piece: String) -> String:
	for limb: String in ["avant_bras", "bras", "cuisse", "tibia", "poing", "torse", "tete", "bas"]:
		if limb in piece:
			return limb
	return ""


## Ce que le buste tient encore : 1 à l'emmanchure, 0 là où le bras est libre.
static func _held(p: Vector2, joints: Dictionary) -> float:
	var from: Vector2 = p - joints.armpit
	var along := float(joints.fan) * clampf(atan2(from.x, from.y) / (PI / 2.0), 0.0, 1.0) if from.y > 0.0 \
			else float(joints.fan) - from.y
	return 1.0 - smoothstep(joints.sewn, joints.free, along)


## De combien un point du buste (vu de l'épaule droite) suit le bras sur lequel il est posé.
static func _carried(p: Vector3, joints: Dictionary) -> float:
	var armpit: Vector2 = joints.armpit
	var from := lerpf(armpit.x + 0.015, armpit.x - 0.02, smoothstep(joints.flank.x, joints.flank.y, absf(p.z)))
	var beyond := smoothstep(from, armpit.x + 0.05, p.x) * smoothstep(joints.over_low.x, joints.over_low.y, p.y)
	if beyond <= 0.0:
		return 0.0
	var near := 1.0 - smoothstep(joints.over.x, joints.over.y, Vector2(p.x, p.z).length())
	return beyond * near * (1.0 - _held(Vector2(p.x, p.y), joints))


## De combien un point de l'avant-bras (vu du coude) suit la main : la peau et la manchette, pas le
## bas d'une manche large.
static func _hand_part(p: Vector3, joints: Dictionary) -> float:
	var hold: Vector3 = joints.hold
	var way := hold.normalized()
	var along := p.dot(way)
	var loose := smoothstep(joints.cuff.x, joints.cuff.y, (p - way * along).length())
	return _past(hold.length() - float(joints.wrist_at) - along, joints.wrist) * (1.0 - loose)


## Ce qui pend : de combien sous la ceinture, et devant (0) ou derrière (1). Au-dessus : 0, et de combien le
## bassin le tient encore. rigid : un fourreau, tout entier derrière.
static func _hung(p: Vector3, rigid := false) -> Vector2:
	var fall := float(SKIRT.top) - p.y
	if fall < HEM:
		return Vector2(0.0, 1.0 - smoothstep(WAIST.x, WAIST.y, p.y))
	var side: float = SKIRT.back.x + SKIRT.back.y * fall
	return Vector2(minf(fall, 1.0), 1.0 if rigid else smoothstep(-side, side, p.z))


## L'angle d'une direction avec la verticale, vers l'avant du modèle.
static func _lean(way: Vector3) -> float:
	return atan2(-way.z, -way.y)


## Angle du fil qui frôle le genou ou le talon, au large de ce que l'arrondi à la ceinture lui reprend.
static func _graze(middle: Vector2, radius: float) -> float:
	return _tangent(middle, radius + float(SKIRT.round) * sin(maxf(_tangent(middle, radius), 0.0)))


## Angle avec la verticale du fil tendu depuis l'origine qui frôle un rond (x : vers le dehors, y : vers le bas).
static func _tangent(middle: Vector2, radius: float) -> float:
	return atan2(middle.x, middle.y) + asin(minf(radius / middle.length(), 1.0))


## Évasement du tissu au repos, entre la ceinture et cette distance.
static func _flare(far: float) -> float:
	var flare: Vector3 = SKIRT.flare
	return clampf(flare.x * (1.0 - flare.y / maxf(far, 0.05)), 0.0, flare.z)


## Le plus grand des deux, sans cassure quand ils se croisent.
static func _most(a: float, b: float, soft: float) -> float:
	return 0.5 * (a + b + sqrt((a - b) * (a - b) + soft * soft))


## 0 bien au-dessus d'une articulation, 1 bien au-dessous, la moitié juste dessus.
static func _past(above: float, blend: float) -> float:
	return smoothstep(blend, -blend, above)


## Une matière dure, dont chaque morceau reste d'un bloc.
static func _hard(material: String) -> bool:
	var is_a := func(start: String) -> bool: return material.begins_with(start)
	return HARD.any(is_a) and not SUPPLE.any(is_a) and not is_stiff(material)


## La matière d'un long objet raide (STIFF).
static func is_stiff(material: String) -> bool:
	return STIFF in material


## Le morceau d'un seul tenant auquel appartient chaque sommet : son milieu, puis la hauteur de son sommet.
static func _lumps(at: PackedVector3Array, index: PackedInt32Array) -> Array:
	var owner := PackedInt32Array()
	owner.resize(at.size())
	var welded := {} # position -> premier sommet à cet endroit (les coutures coupent la maille)
	for i in at.size():
		owner[i] = welded.get_or_add(Vector3i((at[i] * 10000.0).round()), i)
	for t in range(0, index.size(), 3):
		for k: int in [1, 2]:
			owner[_root(owner, index[t + k])] = _root(owner, index[t])
	var boxes := {}
	for i in at.size():
		var root := _root(owner, i)
		boxes[root] = (boxes[root] as AABB).expand(at[i]) if boxes.has(root) else AABB(at[i], Vector3.ZERO)
	var middles := PackedVector3Array()
	var tops := PackedFloat32Array()
	middles.resize(at.size())
	tops.resize(at.size())
	for i in at.size():
		var box: AABB = boxes[_root(owner, i)]
		middles[i] = box.get_center()
		tops[i] = box.end.y
	return [middles, tops]


static func _root(owner: PackedInt32Array, i: int) -> int:
	while owner[i] != i:
		owner[i] = owner[owner[i]]
		i = owner[i]
	return i
