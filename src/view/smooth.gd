extends RefCounted
## Fluidité de ce qu'on voit, à toute cadence d'affichage : dates des positions reçues et
## rotations adoucies.

const BodyMotion := preload("res://src/view/body_motion.gd")

const REFERENCE_FPS := 60.0 ## cadence à laquelle les parts « par image » ont été réglées


## Date d'une position arrivée au dernier pas de physique, sur l'horloge d'une vue : sans
## cela, elle est arrondie à l'image affichée et la marche avance par à-coups.
static func stamp(clock: float) -> float:
	return clock - Engine.get_physics_interpolation_fraction() / Engine.physics_ticks_per_second


## « part » du chemin restant à chaque image à 60 images/s, la même par seconde à 144.
static func share(part: float, delta: float) -> float:
	return 1.0 - pow(1.0 - part, delta * REFERENCE_FPS)


## Vers « target » sans saut, à la vitesse de rotation des silhouettes.
static func turn(from: float, target: float, delta: float) -> float:
	return rotate_toward(from, from + angle_difference(from, target),
			delta * BodyMotion.TURN_SPEED)
