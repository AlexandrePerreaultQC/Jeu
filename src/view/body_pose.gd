extends RefCounted
## Une pose du corps entier, dans le repère du modèle (-Z devant, +X à droite, mètres et
## radians). body_motion.gd la remplit (marche, souffle), combat_anim.gd y pose l'arme et les
## coups, body_rig.gd l'applique aux os. Indices : 0 gauche, 1 droite.

var hips_at := Vector3.ZERO       ## déplacement du bassin ; les pieds restent où ils sont
var hips := Vector3.ZERO          ## inclinaison (x > 0 : en arrière), lacet, roulis
var chest := Vector3.ZERO         ## pareil pour le buste ; il ne suit pas le bassin
var head := Vector3.ZERO
var hands: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## poignets, dans le repère du buste
var poles: Array[Vector3] = [Vector3.BACK, Vector3.BACK] ## vers où pointent les coudes
var weapon := Basis.IDENTITY      ## arme de la main droite, dans le repère du buste
var slide := 0.0                  ## la main tient l'arme d'autant plus près de la pointe
var held := ""                    ## l'arme pour laquelle « slide » compte
var fist_axis := Vector3.FORWARD  ## manche serré par le poing droit, dans le repère du buste
var empty := 0.0                  ## 1 : la main droite ne tient plus rien, elle reste dans l'axe de son bras
var grip := 0.0                   ## où la main gauche tient l'arme, le long de sa pointe
var grip_k := 0.0                 ## 0 : main gauche libre, 1 : sur l'arme
var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## semelles, sous la cheville
var foot_turn: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## x > 0 : pointe levée
var knees: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## vers où pointent les genoux ; ZERO : du côté du pied
var limp := 0.0                   ## 1 : sans force, le pied suit la jambe (foot_turn, vu du tibia) au lieu du sol
var hang := Vector3.DOWN          ## vers où tombent jupes, manteaux et capes
var ride := false                 ## jambes en selle (riding.gd) au lieu des pieds au sol
var ride_twist := 0.0


func copy(from: RefCounted) -> void:
	hips_at = from.hips_at
	hips = from.hips
	chest = from.chest
	head = from.head
	weapon = from.weapon
	slide = from.slide
	held = from.held
	fist_axis = from.fist_axis
	empty = from.empty
	grip = from.grip
	grip_k = from.grip_k
	ride = from.ride
	ride_twist = from.ride_twist
	limp = from.limp
	hang = from.hang
	for i in 2:
		knees[i] = from.knees[i]
		hands[i] = from.hands[i]
		poles[i] = from.poles[i]
		feet[i] = from.feet[i]
		foot_turn[i] = from.foot_turn[i]


## Glisse vers « to » (k : 0 à 1).
func toward(to: RefCounted, k: float) -> void:
	hips_at = hips_at.lerp(to.hips_at, k)
	hips = hips.lerp(to.hips, k)
	chest = chest.lerp(to.chest, k)
	head = head.lerp(to.head, k)
	weapon = weapon.slerp(to.weapon, k)
	if held == to.held: # sinon, une autre arme : la main la prend là où elle se tient
		slide = lerpf(slide, to.slide, k)
	fist_axis = fist_axis.lerp(to.fist_axis, k)
	empty = lerpf(empty, to.empty, k)
	grip = lerpf(grip, to.grip, k)
	grip_k = lerpf(grip_k, to.grip_k, k)
	limp = lerpf(limp, to.limp, k)
	hang = hang.lerp(to.hang, k)
	for i in 2:
		knees[i] = knees[i].lerp(to.knees[i], k)
		hands[i] = hands[i].lerp(to.hands[i], k)
		poles[i] = poles[i].lerp(to.poles[i], k)
		feet[i] = feet[i].lerp(to.feet[i], k)
		foot_turn[i] = foot_turn[i].lerp(to.foot_turn[i], k)
