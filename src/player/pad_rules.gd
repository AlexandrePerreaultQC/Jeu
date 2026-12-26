extends RefCounted
## Tout ce qui se règle à la manette : quel bouton fait quoi, comment il s'appelle, la
## sensibilité des sticks. Changer une commande = changer une entrée de BUTTONS.
##
## Un bouton est son numéro Godot (JOY_BUTTON_…), d'après sa PLACE sur la manette. Les
## gâchettes sont des axes : gamepad.gd en fait les boutons LT et RT ci-dessous.
## [MODIFIER, bouton] : le bouton pendant que MODIFIER est tenu. Le même bouton seul ne
## fait alors rien.

const LT := 100
const RT := 101
const MODIFIER := JOY_BUTTON_RIGHT_SHOULDER

## action de controls.gd -> bouton. Une action absente n'a pas de bouton.
const BUTTONS := {
	"jump": JOY_BUTTON_A,
	"roll": JOY_BUTTON_B,
	"interact": JOY_BUTTON_X,
	"power": [MODIFIER, LT],
	"mount": JOY_BUTTON_X,
	"swap": JOY_BUTTON_Y,
	"watch": JOY_BUTTON_Y,
	"attack": RT,
	"block": LT,
	"heal": JOY_BUTTON_LEFT_SHOULDER,
	"drop": MODIFIER,
	"run": JOY_BUTTON_LEFT_STICK,
	"crouch": JOY_BUTTON_RIGHT_STICK,
	"use_bandage": JOY_BUTTON_DPAD_UP,
	"use_food": JOY_BUTTON_DPAD_LEFT,
	"use_potion": JOY_BUTTON_DPAD_RIGHT,
	"trade": JOY_BUTTON_DPAD_DOWN,
	"map": JOY_BUTTON_BACK,
	"slot1": [MODIFIER, JOY_BUTTON_LEFT_SHOULDER],
	"slot2": [MODIFIER, JOY_BUTTON_Y],
	"lesson_next": [MODIFIER, JOY_BUTTON_A],
	"lesson_previous": [MODIFIER, JOY_BUTTON_X],
	"lesson_quit": [MODIFIER, JOY_BUTTON_DPAD_DOWN],
	"ping": [MODIFIER, RT],
	"help": [MODIFIER, JOY_BUTTON_BACK],
	"restart": [MODIFIER, JOY_BUTTON_START],
	"fly": [MODIFIER, JOY_BUTTON_B],
	"talk": [MODIFIER, JOY_BUTTON_LEFT_STICK],
	"mute": [MODIFIER, JOY_BUTTON_RIGHT_STICK],
}
## Actions sur le même bouton : le jeu choisit selon la situation (à pied, mort…).
const SHARED := [["interact", "mount"], ["swap", "watch"]]
## Étal ouvert : le bouton du premier échange, du second… (autant que Trading.DEALS).
const DEALS: Array[int] = [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT,
		JOY_BUTTON_LEFT_SHOULDER]

## Dans les menus.
const ACCEPT := JOY_BUTTON_A
const CANCEL := JOY_BUTTON_B
const MENU := JOY_BUTTON_START ## l'écran des commandes, comme F2
const ERASE := JOY_BUTTON_X    ## clavier à l'écran : efface une lettre

# --- Sticks ---------------------------------------------------------------------

const DEAD := 0.18               ## en deçà, le stick est au repos
const FULL := 0.95               ## au-delà, il est à fond
const TURN := Vector2(3.4, 2.2)  ## regard, radians par seconde, stick à fond
const CURVE := 1.8               ## plus grand : plus fin près du centre
const ZOOM := 8.0                ## recul de la caméra (m/s), MODIFIER tenu
const RUN_STOPS := 0.35          ## stick relâché sous cette part : on cesse de courir
const PRESS := 0.5               ## course d'une gâchette qui vaut un appui…
const RELEASE := 0.35            ## … et un relâchement
const WAKE := 0.45               ## stick poussé d'autant : on joue à la manette
const MOUSE_WAKE := 6.0          ## souris déplacée d'autant de pixels : retour au clavier
const REPEAT := Vector2(0.4, 0.13) ## menus, direction tenue : attente, puis cadence (s)
const SCROLL := 900.0            ## défilement d'une liste au stick droit (pixels/s)

# --- Noms -----------------------------------------------------------------------

## Marques reconnues au nom de la manette ; sinon, comme Xbox.
const BRANDS := {
	"playstation": ["ps3", "ps4", "ps5", "dualsense", "dualshock", "playstation", "sony"],
	"nintendo": ["nintendo", "switch", "joy-con"],
}
const NAMES := {
	"xbox": {JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y", LT: "LT", RT: "RT",
		JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB", JOY_BUTTON_LEFT_STICK: "L3",
		JOY_BUTTON_RIGHT_STICK: "R3", JOY_BUTTON_BACK: "Affichage", JOY_BUTTON_START: "Menu"},
	"playstation": {JOY_BUTTON_A: "Croix", JOY_BUTTON_B: "Rond", JOY_BUTTON_X: "Carré", JOY_BUTTON_Y: "Triangle",
		LT: "L2", RT: "R2", JOY_BUTTON_LEFT_SHOULDER: "L1", JOY_BUTTON_RIGHT_SHOULDER: "R1",
		JOY_BUTTON_LEFT_STICK: "L3", JOY_BUTTON_RIGHT_STICK: "R3", JOY_BUTTON_BACK: "Share",
		JOY_BUTTON_START: "Options"},
	"nintendo": {JOY_BUTTON_A: "B", JOY_BUTTON_B: "A", JOY_BUTTON_X: "Y", JOY_BUTTON_Y: "X", LT: "ZL", RT: "ZR",
		JOY_BUTTON_LEFT_SHOULDER: "L", JOY_BUTTON_RIGHT_SHOULDER: "R", JOY_BUTTON_LEFT_STICK: "Stick gauche",
		JOY_BUTTON_RIGHT_STICK: "Stick droit", JOY_BUTTON_BACK: "-", JOY_BUTTON_START: "+"},
}
const COMMON := {JOY_BUTTON_DPAD_UP: "Flèche haut", JOY_BUTTON_DPAD_DOWN: "Flèche bas",
		JOY_BUTTON_DPAD_LEFT: "Flèche gauche", JOY_BUTTON_DPAD_RIGHT: "Flèche droite"}
## Dans les petites cases du sac, où un nom ne tient pas.
const SIGNS := {JOY_BUTTON_DPAD_UP: "↑", JOY_BUTTON_DPAD_DOWN: "↓", JOY_BUTTON_DPAD_LEFT: "←",
		JOY_BUTTON_DPAD_RIGHT: "→"}
const WALK := "Stick gauche"


static func brand_of(joy_name: String) -> String:
	var low := joy_name.to_lower()
	for brand: String in BRANDS:
		if BRANDS[brand].any(func(word: String) -> bool: return low.contains(word)):
			return brand
	return "xbox"


static func name_of(button: int, brand: String) -> String:
	return NAMES[brand].get(button, COMMON.get(button, "?"))


## Un stick : repos au centre, à fond avant le bord, fin entre les deux (curve > 1).
static func shape(stick: Vector2, curve := 1.0) -> Vector2:
	var push := clampf((stick.length() - DEAD) / (FULL - DEAD), 0.0, 1.0)
	return stick.normalized() * pow(push, curve)
