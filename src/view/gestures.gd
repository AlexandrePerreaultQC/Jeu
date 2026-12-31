extends RefCounted
## Tenue des armes et gestes de combat : que des données, lues par combat_anim.gd. Ajouter une
## arme = une entrée de CARRY ; un geste = une entrée de STRIKES, désignée par « strike » dans
## Rules.WEAPONS (ou par le nom de l'arme). Voir docs/animations.md.
##
## Repère du buste : -Z devant, +X à droite, mètres ; épaules à (±0,305 ; 1,375 ; 0), bras de
## 0,53 m. Le buste tourné, son devant tourne avec lui.

## Port de chaque arme. rest, run, ready (en garde) : [main, direction de la pointe] ; swing :
## part du balancement du bras à la marche. Facultatifs :
## slide : [repos, course, garde], la main plus près de la pointe, le long du manche (m) ;
## grip : main gauche sur le manche, à cette distance de la droite vers la pointe ; grip_when :
## « ready » (en garde et pendant les coups) ou « always » ; edge : côté du tranchant dans la
## maille (Vector3.RIGHT : fil selon X) ; up : l'arme se tient droite (arc, arbalète), sa
## maille debout (crouch_up, ready_up : accroupi, en garde) ; guard : [main, direction, grip] pour parer sans bouclier ; side : buste
## tourné en plus sur ses gardes (rad), pour qu'une arme longue pointe devant ; crouch : [main,
## direction, slide] accroupi, pour qu'une arme plantée n'entre pas dans le sol ; strike : son
## geste dans STRIKES, sinon celui de Rules.WEAPONS ; hold : « grip » et « slide » de ce geste,
## quand son manche n'a pas la même longueur ; ride : en selle, une arme à deux mains se tient
## d'une seule, l'autre aux rênes : rest [main, direction], slide, et strike, son geste en selle.
## En selle : la masse calée hors de l'épaule droite, la tête haute et loin de la sienne ; la
## hampe droite au flanc du cheval. Les coups passent à droite de l'encolure.
const RIDE_HEAVY := {"rest": [Vector3(0.44, 1.12, -0.24), Vector3(0.45, 0.89, 0.06)], "slide": -0.08,
		"strike": "ride_blow"}
const RIDE_LANCE := {"rest": [Vector3(0.50, 1.14, -0.26), Vector3(0.04, 0.96, -0.28)], "slide": -0.15,
		"strike": "ride_lance"}
const RIDE_HALBERD := {"rest": RIDE_LANCE.rest, "slide": RIDE_LANCE.slide, "strike": "ride_blow"}
## Toutes les armes à une main se tiennent pareil (demande d'Alexandre) : le poing près de la
## hanche, l'arme droit devant soi, la pointe à peine relevée ; plus haute en courant et en garde.
const ONE_HAND := {"rest": [Vector3(0.31, 0.98, -0.22), Vector3(0.0, 0.12, -0.99)],
		"run": [Vector3(0.33, 1.05, -0.16), Vector3(0.0, 0.42, -0.91)],
		"ready": [Vector3(0.27, 1.10, -0.33), Vector3(0.0, 0.62, -0.78)], "swing": 0.45,
		"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]}
## Pareil, le poing au bout d'un long manche : son pommeau ne bute pas contre le ventre.
const LONG_HILT := {"rest": ONE_HAND.rest, "run": ONE_HAND.run, "ready": ONE_HAND.ready, "swing": ONE_HAND.swing,
		"guard": ONE_HAND.guard, "slide": [-0.07, -0.07, -0.07], "hold": {"slide": [-0.07, -0.07]}}
## Hache : portée comme les armes à une main ; à deux mains pour frapper et garder.
const AXE := {"rest": [Vector3(0.31, 0.98, -0.22), Vector3(0.0, 0.12, -0.99)],
		"run": [Vector3(0.33, 1.05, -0.16), Vector3(0.0, 0.42, -0.91)],
		"ready": [Vector3(0.05, 1.19, -0.33), Vector3(0.14, 0.80, -0.58)], "swing": 0.5,
		"grip": -0.115, "grip_when": "ready", "edge": Vector3.DOWN, "ride": RIDE_HEAVY,
		"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.42]}
## Marteau : sur l'épaule comme la masse du troll, à deux mains pour frapper, au bout du manche.
const HAMMER := {"rest": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.62, 0.77)],
		"run": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.66, 0.74)],
		"ready": [Vector3(0.02, 1.28, -0.34), Vector3(0.20, 0.88, -0.43)], "swing": 0.06,
		"slide": [-0.10, -0.10, -0.06], "grip": -0.24, "grip_when": "ready", "edge": Vector3.DOWN, "strike": "maul", "ride": RIDE_HEAVY,
		"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.30]}
## Arme d'hast, accroupi : couchée le long du corps, tenue par son milieu.
const LOW := [Vector3(0.43, 1.00, -0.12), Vector3(0.04, 0.50, -0.86), 0.55]
## Lance : plantée à côté de soi, à l'horizontale en courant, à deux mains en garde.
const SPEAR := {"rest": [Vector3(0.47, 1.13, -0.17), Vector3(0.02, 0.99, -0.06)],
		"run": [Vector3(0.44, 0.93, -0.02), Vector3(0.05, 0.36, -0.93)],
		"ready": [Vector3(0.25, 1.04, -0.02), Vector3(-0.60, 0.14, -0.79)], "swing": 0.25,
		"slide": [0.30, 0.40, 0.0], "planted": true, "grip": 0.36, "grip_when": "ready", "side": -0.35, "strike": "spear", "ride": RIDE_LANCE,
		"crouch": LOW,
		"guard": [Vector3(0.25, 1.14, -0.34), Vector3(-0.90, 0.42, -0.10), 0.42]}
const TROLL_CLUB := {"rest": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.62, 0.77)],
		"run": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.66, 0.74)],
		"ready": [Vector3(0.02, 1.24, -0.34), Vector3(0.20, 0.88, -0.43)], "swing": 0.06,
		"grip": -0.16, "grip_when": "ready", "strike": "maul", "ride": RIDE_HEAVY, "hold": {"grip": [-0.16, -0.16], "slide": [0.0, 0.0]},
		"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.30]}
## La massue de mousse, au manche plus long : tenue un peu plus près du talon, qui ne bute pas contre le ventre.
const MOSS_CLUB := {"rest": TROLL_CLUB.rest, "run": TROLL_CLUB.run, "ready": TROLL_CLUB.ready, "swing": TROLL_CLUB.swing,
		"grip": TROLL_CLUB.grip, "grip_when": TROLL_CLUB.grip_when, "strike": TROLL_CLUB.strike, "guard": TROLL_CLUB.guard,
		"ride": RIDE_HEAVY,
		"slide": [-0.03, -0.03, -0.03], "hold": {"grip": TROLL_CLUB.hold.grip, "slide": [-0.03, -0.03]}}
const CARRY := {
	"sword": ONE_HAND, "leech_blade": ONE_HAND, "frost_blade": LONG_HILT, "dagger": ONE_HAND, "mace": ONE_HAND,
	"thorn_sword": ONE_HAND, "ninth_blade": ONE_HAND,
	"axe": AXE, "obsidian_axe": AXE, "warhammer": HAMMER, "menhir_hammer": HAMMER, "spear": SPEAR, "aurora_spear": SPEAR,
	# Massue du troll et lame du seigneur : posées sur l'épaule, tête en arrière.
	"troll_club": MOSS_CLUB, "wreck_club": TROLL_CLUB, "bell_club": TROLL_CLUB,
	"lordblade": {"rest": [Vector3(0.36, 1.24, -0.27), Vector3(0.10, 0.58, 0.81)],
			"run": [Vector3(0.36, 1.24, -0.27), Vector3(0.10, 0.62, 0.78)],
			"ready": [Vector3(0.02, 1.22, -0.35), Vector3(0.08, 0.74, -0.67)], "swing": 0.06,
			"slide": [0.0, 0.0, -0.12], "grip": -0.18, "grip_when": "ready", "strike": "greatsword", "ride": RIDE_HEAVY,
			"guard": [Vector3(0.0, 1.24, -0.38), Vector3(0.35, 0.92, -0.18), -0.18]},
	# Hallebarde : plantée comme la lance, portée par son milieu en courant. Pour frapper, la
	# main droite au talon et la gauche loin devant : tout le manche est devant le corps.
	"halberd": {"rest": [Vector3(0.47, 1.13, -0.17), Vector3(0.02, 0.99, -0.06)],
			"run": [Vector3(0.43, 0.92, -0.02), Vector3(0.05, 0.44, -0.90)],
			"ready": [Vector3(0.14, 1.05, -0.20), Vector3(-0.63, 0.50, -0.60)], "swing": 0.2,
			"slide": [0.30, 0.68, -0.30], "planted": true, "grip": 0.42, "grip_when": "ready", "side": -0.45, "edge": Vector3.DOWN,
			"ride": RIDE_HALBERD,
			"crouch": LOW,
			"guard": [Vector3(0.25, 1.14, -0.34), Vector3(-0.90, 0.42, -0.10), 0.42]},
	"cutlass": {"rest": [Vector3(0.42, 0.95, -0.15), Vector3(0.38, -0.34, -0.86)],
			"run": [Vector3(0.40, 1.02, -0.08), Vector3(0.42, 0.85, -0.70)],
			"ready": [Vector3(0.27, 1.10, -0.33), Vector3(-0.02, 0.62, -0.78)], "swing": 0.55,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	# Longue-vue : au bout du bras, lentille vers l'avant.
	"spyglass": {"rest": [Vector3(0.40, 0.93, -0.12), Vector3(0.20, -0.45, -0.87)],
			"run": [Vector3(0.38, 1.02, -0.10), Vector3(0.20, 0.10, -0.97)],
			"ready": [Vector3(0.26, 1.25, -0.34), Vector3(-0.05, 0.10, -0.99)], "swing": 0.6,
			"guard": [Vector3(0.16, 1.42, -0.36), Vector3(-0.05, 0.02, -0.99), 0.0]},
	# Luth : tenu par le manche, la caisse en avant et vers le sol.
	"lute": {"rest": [Vector3(0.42, 0.95, -0.12), Vector3(0.20, -0.62, -0.76)],
			"run": [Vector3(0.42, 0.98, -0.10), Vector3(0.25, -0.40, -0.88)],
			"ready": [Vector3(0.40, 1.02, -0.20), Vector3(0.20, 0.20, -0.95)], "swing": 0.5,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	# Arc au repos : retenu sur l'avant-bras, comme au creux du coude. Le bois passe par-dessus le
	# bras, sa branche arrière derrière l'épaule, et la corde file sous le bras. Direction : celle de
	# la flèche ; up : la branche du haut, vers l'arrière. En garde, il se dresse.
	"bow": {"rest": [Vector3(0.36, 1.16, -0.36), Vector3(0.12, 0.90, -0.42)],
			"run": [Vector3(0.37, 1.18, -0.34), Vector3(0.12, 0.90, -0.42)],
			"ready": [Vector3(0.36, 1.08, -0.26), Vector3(-0.25, -0.15, -0.95)], "swing": 0.08,
			"up": Vector3(-0.08, -0.42, -0.90), "crouch_up": Vector3(-0.08, -0.34, -0.94),
			"ready_up": Vector3(-0.10, 0.12, -0.98)},
	# Arbalète : basse, en travers du corps, tenue à deux mains.
	"crossbow": {"rest": [Vector3(0.15, 1.03, -0.21), Vector3(-0.76, -0.16, -0.63)],
			"run": [Vector3(0.15, 1.07, -0.22), Vector3(-0.78, 0.10, -0.62)],
			"ready": [Vector3(0.15, 1.12, -0.24), Vector3(-0.68, 0.02, -0.73)], "swing": 0.12,
			"grip": 0.25, "grip_when": "always", "up": Vector3.UP, "along": true},
}

## Viser. Dans le repère du modèle : eye : point d'où part la ligne de visée, à côté de la
## joue ; hold : la main de l'arme, d'autant devant ; twist : buste de biais. Arc : hold et
## twist passent de la corde au repos à la corde bandée ; brace : de la poignée à la corde ;
## pull : de combien on la tire ; tail : de l'empennage au milieu de la flèche.
const AIM := {
	"bow": {"eye": Vector3(0.07, 1.43, 0.0), "hold": [0.50, 0.70], "twist": [0.40, 0.92],
			"brace": 0.30, "pull": 0.32, "tail": 0.45, "elbow": Vector3(-0.9, 0.35, 0.6)},
	"crossbow": {"eye": Vector3(0.14, 1.415, 0.0), "hold": [0.24, 0.24], "twist": [-0.70, -0.70],
			"grip": 0.26, "kick": 0.07},
}

## Gestes de coup : une liste par style ; deux coups de suite prennent l'un puis l'autre.
## Chaque clé : [main, direction de la pointe, buste (bascule, lacet, roulis), bassin (lacet),
## avancée du bassin, main gauche]. « armed » : arme levée ; « mid » : milieu de la frappe ;
## « hit » : impact, la pointe sur la cible ; « follow » : le geste finit de l'autre côté.
## La main gauche tient l'arme si « grip » est là et qu'elle est libre ; grip : [armé, impact] ;
## slide : la main droite le long du manche, pareil (< 0 : vers le talon) ; sans effet quand
## une arme à deux mains est tenue d'une seule.
## fist 0 : c'est le poing gauche qui frappe. flat : traînée d'estoc, sans largeur de lame.
const STRIKES := {
	"slash": [{ # taille de l'épaule droite à la hanche gauche
		"armed": [Vector3(0.44, 1.52, 0.10), Vector3(0.22, 0.80, 0.56), Vector3(0.08, -0.60, 0.06), -0.25, -0.05, Vector3(-0.20, 1.25, -0.38)],
		"mid": [Vector3(0.30, 1.46, -0.38), Vector3(0.62, 0.40, -0.67), Vector3(-0.08, -0.12, 0.0), 0.0, 0.05, Vector3(-0.36, 1.15, -0.16)],
		"hit": [Vector3(0.04, 1.25, -0.42), Vector3(0.24, 0.02, -0.97), Vector3(-0.22, 0.32, -0.05), 0.20, 0.13, Vector3(-0.42, 1.08, 0.08)],
		"follow": [Vector3(-0.02, 1.10, -0.29), Vector3(-0.78, -0.36, -0.52), Vector3(-0.28, 0.62, -0.08), 0.30, 0.15, Vector3(-0.46, 1.05, 0.16)]
	}, { # revers, de gauche à droite
		"armed": [Vector3(-0.11, 1.36, -0.30), Vector3(-0.72, 0.56, 0.42), Vector3(0.02, 0.62, -0.06), 0.28, -0.03, Vector3(-0.36, 1.06, -0.12)],
		"mid": [Vector3(0.03, 1.36, -0.43), Vector3(-0.70, 0.18, -0.69), Vector3(-0.10, 0.18, 0.0), 0.10, 0.06, Vector3(-0.40, 1.10, 0.02)],
		"hit": [Vector3(0.20, 1.28, -0.48), Vector3(-0.20, -0.06, -0.98), Vector3(-0.18, -0.24, 0.04), -0.12, 0.13, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.52, 1.18, -0.20), Vector3(0.90, -0.02, -0.42), Vector3(-0.14, -0.52, 0.06), -0.25, 0.13, Vector3(-0.38, 1.12, -0.10)]
	}],
	# Grande épée : la taille du sabre, à deux mains ; les épaules tournent avec la lame.
	"greatsword": [{ # de l'épaule droite à la hanche gauche
		"armed": [Vector3(0.12, 1.62, -0.12), Vector3(0.42, 0.62, 0.66), Vector3(0.10, -0.60, 0.05), -0.25, -0.06, Vector3(-0.20, 1.25, -0.38)],
		"mid": [Vector3(0.10, 1.52, -0.38), Vector3(0.35, 0.55, -0.76), Vector3(-0.08, -0.14, 0.0), 0.0, 0.05, Vector3(-0.36, 1.15, -0.16)],
		"hit": [Vector3(0.0, 1.26, -0.42), Vector3(0.10, 0.10, -0.99), Vector3(-0.22, 0.25, -0.04), 0.18, 0.15, Vector3(-0.42, 1.08, 0.08)],
		"follow": [Vector3(-0.04, 1.14, -0.32), Vector3(-0.72, -0.24, -0.65), Vector3(-0.28, 0.55, -0.07), 0.28, 0.15, Vector3(-0.46, 1.05, 0.16)],
		"grip": [-0.18, -0.18], "slide": [-0.12, -0.12]
	}, { # de gauche à droite, à hauteur de poitrine
		"armed": [Vector3(-0.10, 1.36, -0.30), Vector3(-0.70, 0.45, 0.55), Vector3(0.02, 0.60, -0.05), 0.28, -0.04, Vector3(-0.36, 1.06, -0.12)],
		"mid": [Vector3(0.0, 1.36, -0.42), Vector3(-0.72, 0.15, -0.68), Vector3(-0.10, 0.18, 0.0), 0.10, 0.06, Vector3(-0.40, 1.10, 0.02)],
		"hit": [Vector3(0.10, 1.28, -0.44), Vector3(-0.12, 0.05, -0.99), Vector3(-0.16, -0.20, 0.04), -0.10, 0.15, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.24, 1.18, -0.36), Vector3(0.80, 0.0, -0.60), Vector3(-0.12, -0.50, 0.05), -0.25, 0.14, Vector3(-0.38, 1.12, -0.10)],
		"grip": [-0.18, -0.18], "slide": [-0.12, -0.12]
	}],
	"chop": [{ # abattage à deux mains, par-dessus la tête
		"armed": [Vector3(0.04, 1.77, -0.16), Vector3(0.12, 0.62, 0.77), Vector3(0.22, -0.16, 0.0), -0.12, -0.08, Vector3(-0.22, 1.40, -0.36)],
		"mid": [Vector3(0.05, 1.69, -0.34), Vector3(0.0, 0.83, -0.56), Vector3(0.02, 0.0, 0.0), 0.0, 0.04, Vector3(-0.34, 1.20, -0.20)],
		"hit": [Vector3(0.06, 1.33, -0.37), Vector3(0.08, 0.19, -0.98), Vector3(-0.27, 0.08, 0.0), 0.08, 0.15, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.06, 1.18, -0.36), Vector3(0.04, -0.18, -0.98), Vector3(-0.42, 0.14, 0.0), 0.10, 0.14, Vector3(-0.44, 1.02, 0.12)],
		"grip": [-0.115, -0.115]
	}, { # de biais, depuis l'épaule gauche
		"armed": [Vector3(-0.02, 1.62, -0.28), Vector3(-0.55, 0.66, 0.51), Vector3(0.14, 0.46, -0.04), 0.22, -0.06, Vector3(-0.36, 1.20, -0.20)],
		"mid": [Vector3(0.0, 1.62, -0.32), Vector3(-0.33, 0.66, -0.67), Vector3(0.0, 0.14, 0.0), 0.05, 0.04, Vector3(-0.38, 1.15, -0.10)],
		"hit": [Vector3(0.04, 1.29, -0.38), Vector3(-0.04, 0.15, -0.99), Vector3(-0.25, -0.10, 0.03), -0.08, 0.15, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.08, 1.15, -0.36), Vector3(0.11, -0.21, -0.97), Vector3(-0.38, -0.28, 0.05), -0.15, 0.13, Vector3(-0.42, 1.02, 0.10)],
		"grip": [-0.115, -0.115]
	}],
	# Marteaux et massue : la main droite glisse vers le talon, la tête finit au ras du sol.
	"maul": [{ # par-dessus la tête
		"armed": [Vector3(0.02, 1.74, -0.16), Vector3(0.14, 0.58, 0.80), Vector3(0.24, -0.20, 0.0), -0.14, -0.10, Vector3(-0.22, 1.40, -0.36)],
		"mid": [Vector3(0.03, 1.67, -0.34), Vector3(-0.01, 0.83, -0.56), Vector3(0.02, -0.05, 0.0), 0.0, 0.04, Vector3(-0.34, 1.20, -0.20)],
		"hit": [Vector3(0.06, 1.27, -0.36), Vector3(0.08, 0.18, -0.98), Vector3(-0.30, 0.08, 0.0), 0.08, 0.17, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.06, 1.16, -0.39), Vector3(0.07, -0.05, -1.0), Vector3(-0.50, 0.12, 0.0), 0.10, 0.16, Vector3(-0.44, 1.02, 0.12)],
		"grip": [-0.22, -0.12], "slide": [-0.06, -0.25]
	}, { # de biais, depuis l'épaule gauche
		"armed": [Vector3(-0.06, 1.60, -0.26), Vector3(-0.55, 0.62, 0.56), Vector3(0.16, 0.50, -0.05), 0.24, -0.08, Vector3(-0.36, 1.20, -0.20)],
		"mid": [Vector3(0.0, 1.58, -0.34), Vector3(-0.33, 0.62, -0.71), Vector3(0.0, 0.16, 0.0), 0.05, 0.04, Vector3(-0.38, 1.15, -0.10)],
		"hit": [Vector3(0.04, 1.25, -0.37), Vector3(-0.07, 0.16, -0.98), Vector3(-0.28, -0.12, 0.03), -0.08, 0.17, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.07, 1.12, -0.36), Vector3(0.09, -0.13, -0.99), Vector3(-0.42, -0.34, 0.05), -0.18, 0.15, Vector3(-0.42, 1.02, 0.10)],
		"grip": [-0.20, -0.12], "slide": [-0.06, -0.25]
	}],
	"mace": [{ # la tête part de loin derrière l'épaule, tout le corps la suit
		"armed": [Vector3(0.40, 1.60, 0.12), Vector3(0.28, 0.34, 0.90), Vector3(0.20, -0.66, 0.08), -0.30, -0.10, Vector3(-0.16, 1.32, -0.42)],
		"mid": [Vector3(0.30, 1.62, -0.28), Vector3(0.34, 0.80, -0.50), Vector3(0.0, -0.16, 0.02), 0.0, 0.03, Vector3(-0.34, 1.18, -0.20)],
		"hit": [Vector3(0.07, 1.23, -0.43), Vector3(0.10, -0.12, -0.99), Vector3(-0.38, 0.30, -0.05), 0.20, 0.17, Vector3(-0.44, 1.10, 0.12)],
		"follow": [Vector3(0.0, 1.09, -0.29), Vector3(-0.48, -0.46, -0.75), Vector3(-0.48, 0.52, -0.08), 0.28, 0.15, Vector3(-0.46, 1.10, 0.18)]
	}, {
		"armed": [Vector3(-0.08, 1.52, -0.22), Vector3(-0.62, 0.55, 0.56), Vector3(0.12, 0.64, -0.07), 0.30, -0.06, Vector3(-0.38, 1.08, -0.10)],
		"mid": [Vector3(0.05, 1.50, -0.42), Vector3(-0.55, 0.56, -0.62), Vector3(-0.04, 0.16, 0.0), 0.08, 0.05, Vector3(-0.40, 1.10, 0.0)],
		"hit": [Vector3(0.20, 1.24, -0.46), Vector3(-0.12, -0.10, -0.99), Vector3(-0.32, -0.24, 0.05), -0.12, 0.16, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.46, 1.02, -0.22), Vector3(0.66, -0.52, -0.54), Vector3(-0.36, -0.50, 0.08), -0.25, 0.14, Vector3(-0.36, 1.12, -0.08)]
	}],
	# Lance : le corps de profil, la main arrière pousse, le bois glisse dans la main gauche.
	"spear": [{
		"armed": [Vector3(0.19, 1.09, -0.17), Vector3(-0.87, 0.02, -0.50), Vector3(0.06, -1.05, 0.03), -0.42, -0.12, Vector3(0.0, 1.14, -0.20)],
		"mid": [Vector3(0.19, 1.13, -0.10), Vector3(-0.75, 0.10, -0.66), Vector3(-0.08, -0.85, 0.0), -0.30, 0.08, Vector3(0.0, 1.18, -0.36)],
		"hit": [Vector3(0.12, 1.17, -0.18), Vector3(-0.60, 0.21, -0.78), Vector3(-0.24, -0.65, -0.03), -0.16, 0.24, Vector3(0.0, 1.22, -0.45)],
		"follow": [Vector3(0.12, 1.17, -0.18), Vector3(-0.57, 0.22, -0.79), Vector3(-0.26, -0.62, -0.03), -0.15, 0.25, Vector3(0.0, 1.22, -0.45)],
		"grip": [0.54, 0.24], "flat": true
	}],
	# Hallebarde : le corps de profil, la main gauche mène le fer et la droite tire le talon.
	"halberd": [{ # abattage depuis l'épaule droite
		"armed": [Vector3(-0.10, 1.22, -0.31), Vector3(0.48, 0.86, 0.17), Vector3(0.08, -1.00, 0.04), -0.35, -0.08, Vector3(-0.20, 1.25, -0.38)],
		"mid": [Vector3(0.03, 1.26, -0.24), Vector3(-0.49, 0.77, -0.41), Vector3(-0.04, -0.92, 0.0), -0.25, 0.06, Vector3(-0.36, 1.15, -0.16)],
		"hit": [Vector3(0.13, 1.19, -0.16), Vector3(-0.73, 0.08, -0.68), Vector3(-0.20, -0.78, -0.03), -0.18, 0.17, Vector3(-0.42, 1.08, 0.08)],
		"follow": [Vector3(0.18, 1.12, -0.12), Vector3(-0.74, -0.06, -0.67), Vector3(-0.26, -0.66, -0.05), -0.14, 0.19, Vector3(-0.46, 1.05, 0.16)],
		"grip": [0.40, 0.42], "slide": [-0.52, -0.52]
	}, { # fauchage de gauche à droite, tout le corps tourne
		"armed": [Vector3(0.01, 1.11, -0.35), Vector3(-0.70, 0.41, 0.58), Vector3(0.03, 0.10, -0.05), 0.15, -0.04, Vector3(-0.36, 1.06, -0.12)],
		"mid": [Vector3(-0.04, 1.19, -0.24), Vector3(-0.95, 0.15, -0.26), Vector3(-0.08, -0.35, 0.0), -0.05, 0.06, Vector3(-0.40, 1.10, 0.02)],
		"hit": [Vector3(0.14, 1.18, -0.17), Vector3(-0.74, 0.13, -0.66), Vector3(-0.15, -0.80, 0.02), -0.25, 0.16, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.20, 1.14, -0.12), Vector3(-0.68, 0.07, -0.72), Vector3(-0.12, -1.20, 0.04), -0.38, 0.15, Vector3(-0.38, 1.12, -0.10)],
		"grip": [0.40, 0.42], "slide": [-0.52, -0.52]
	}],
	"thrust": [{ # estoc : la main part de la hanche, tout le côté droit suit
		"armed": [Vector3(0.38, 1.08, 0.12), Vector3(-0.20, 0.16, -0.97), Vector3(0.08, -0.62, 0.04), -0.30, -0.06, Vector3(-0.14, 1.26, -0.42)],
		"mid": [Vector3(0.32, 1.20, -0.20), Vector3(-0.06, 0.08, -0.99), Vector3(-0.06, -0.15, 0.0), 0.0, 0.08, Vector3(-0.30, 1.18, -0.24)],
		"hit": [Vector3(0.17, 1.30, -0.49), Vector3(0.30, 0.16, -0.94), Vector3(-0.20, 0.42, -0.04), 0.22, 0.20, Vector3(-0.42, 1.12, 0.05)],
		"follow": [Vector3(0.18, 1.29, -0.49), Vector3(0.30, 0.13, -0.94), Vector3(-0.22, 0.44, -0.04), 0.24, 0.21, Vector3(-0.42, 1.12, 0.08)], "flat": true
	}, { # coup de revers, court
		"armed": [Vector3(-0.08, 1.32, -0.32), Vector3(-0.80, 0.30, 0.10), Vector3(0.0, 0.50, -0.04), 0.22, -0.03, Vector3(-0.36, 1.10, -0.14)],
		"mid": [Vector3(0.06, 1.34, -0.45), Vector3(-0.72, 0.10, -0.69), Vector3(-0.10, 0.12, 0.0), 0.05, 0.07, Vector3(-0.40, 1.12, 0.0)],
		"hit": [Vector3(0.20, 1.31, -0.50), Vector3(-0.20, 0.0, -0.98), Vector3(-0.18, -0.20, 0.03), -0.10, 0.16, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.48, 1.22, -0.26), Vector3(0.72, -0.05, -0.69), Vector3(-0.14, -0.42, 0.05), -0.20, 0.16, Vector3(-0.38, 1.14, -0.10)]
	}],
	# En selle : la masse part de derrière l'épaule droite et s'abat au flanc du cheval, à côté
	# de l'encolure. La main gauche reste aux rênes.
	"ride_blow": [{
		"armed": [Vector3(0.48, 1.62, 0.02), Vector3(0.42, 0.70, 0.58), Vector3(0.08, -0.35, 0.05), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"mid": [Vector3(0.54, 1.55, -0.28), Vector3(0.45, 0.62, -0.64), Vector3(-0.08, -0.20, -0.04), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"hit": [Vector3(0.52, 1.24, -0.38), Vector3(0.40, -0.22, -0.89), Vector3(-0.22, -0.05, -0.14), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"follow": [Vector3(0.54, 1.08, -0.26), Vector3(0.38, -0.72, -0.58), Vector3(-0.28, 0.08, -0.20), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)]
	}],
	# Et la hampe se couche sous le bras, puis pique droit devant, au flanc.
	"ride_lance": [{
		"armed": [Vector3(0.44, 1.18, 0.02), Vector3(0.10, 0.04, -0.99), Vector3(0.05, -0.35, 0.0), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"mid": [Vector3(0.45, 1.20, -0.20), Vector3(0.10, 0.0, -0.99), Vector3(-0.08, -0.15, 0.0), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"hit": [Vector3(0.43, 1.20, -0.50), Vector3(0.09, -0.08, -0.99), Vector3(-0.20, 0.12, -0.05), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"follow": [Vector3(0.43, 1.18, -0.52), Vector3(0.09, -0.10, -0.99), Vector3(-0.22, 0.14, -0.05), 0.0, 0.0, Vector3(-0.11, 1.13, -0.36)],
		"flat": true
	}],
	"punch": [{ # direct du droit, l'épaule derrière
		"armed": [Vector3(0.34, 1.22, 0.08), Vector3(-0.1, 0.1, -0.99), Vector3(0.05, -0.55, 0.03), -0.25, -0.04, Vector3(-0.12, 1.36, -0.38)],
		"mid": [Vector3(0.28, 1.32, -0.26), Vector3(0.0, 0.1, -0.99), Vector3(-0.05, 0.0, 0.0), 0.05, 0.08, Vector3(-0.20, 1.32, -0.28)],
		"hit": [Vector3(0.24, 1.38, -0.51), Vector3(0.2, 0.0, -0.98), Vector3(-0.17, 0.55, -0.04), 0.28, 0.17, Vector3(-0.24, 1.28, -0.20)],
		"follow": [Vector3(0.21, 1.37, -0.50), Vector3(0.2, 0.0, -0.98), Vector3(-0.20, 0.62, -0.05), 0.32, 0.18, Vector3(-0.26, 1.26, -0.16)]
	}, { # crochet du gauche
		"armed": [Vector3(0.14, 1.34, -0.36), Vector3(-0.1, 0.1, -0.99), Vector3(0.02, 0.48, -0.03), 0.22, -0.03, Vector3(-0.40, 1.24, 0.02)],
		"mid": [Vector3(0.20, 1.32, -0.28), Vector3(0.0, 0.1, -0.99), Vector3(-0.06, 0.05, 0.0), 0.0, 0.06, Vector3(-0.46, 1.36, -0.34)],
		"hit": [Vector3(0.24, 1.28, -0.18), Vector3(0.0, 0.1, -0.99), Vector3(-0.14, -0.50, 0.04), -0.24, 0.15, Vector3(-0.20, 1.38, -0.52)],
		"follow": [Vector3(0.25, 1.27, -0.16), Vector3(0.0, 0.1, -0.99), Vector3(-0.15, -0.66, 0.05), -0.30, 0.15, Vector3(-0.02, 1.37, -0.44)], "fist": 0
	}],
}

## Poings en garde : [droite, gauche].
const FISTS_READY: Array[Vector3] = [Vector3(0.18, 1.27, -0.33), Vector3(-0.15, 1.32, -0.40)]

## Roulade : plonge, se met en boule, se déroule. ball : part du temps passée en boule.
const ROLL := {"chest": Vector3(-1.35, 0, 0), "hips": Vector3(0.55, 0, 0), "head": Vector3(-2.0, 0, 0),
		"drop": -0.02, "feet": [Vector3(-0.15, 0.52, -0.40), Vector3(0.15, 0.44, -0.34)], "toes": -0.7,
		"hands": [Vector3(-0.30, 0.98, -0.40), Vector3(0.32, 0.98, -0.36)],
		"blade": Vector3(0.80, 0.10, 0.55), "dive": 0.20, "rise": 0.30}

## Vacillement : le buste part en arrière, la tête suit, les bras tombent et cherchent l'appui.
const DAZE := {"chest": Vector3(0.20, 0.0, 0.10), "hips": Vector3(-0.05, 0, 0), "head": Vector3(0.40, 0.25, 0.20),
		"drop": -0.10, "speed": 7.0, "sway": 0.12,
		"hands": [Vector3(-0.58, 1.10, -0.16), Vector3(0.55, 1.02, -0.10)],
		"feet": [Vector3(-0.21, 0, 0.12), Vector3(0.20, 0, -0.10)]}
