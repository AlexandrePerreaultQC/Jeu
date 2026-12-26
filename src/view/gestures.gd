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
## maille debout ; guard : [main, direction, grip] pour parer sans bouclier.
const CARRY := {
	# Épée : au bout du bras, pointe vers le sol, un peu dehors pour rester visible de dos.
	"sword": {"rest": [Vector3(0.42, 0.95, -0.15), Vector3(0.38, -0.34, -0.86)],
			"run": [Vector3(0.40, 1.02, -0.08), Vector3(0.42, 0.85, -0.70)],
			"ready": [Vector3(0.27, 1.10, -0.33), Vector3(-0.02, 0.62, -0.78)], "swing": 0.55,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	"leech_blade": {"rest": [Vector3(0.42, 0.95, -0.15), Vector3(0.38, -0.34, -0.86)],
			"run": [Vector3(0.40, 1.02, -0.08), Vector3(0.42, 0.85, -0.70)],
			"ready": [Vector3(0.27, 1.10, -0.33), Vector3(-0.02, 0.62, -0.78)], "swing": 0.55,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	"frost_blade": {"rest": [Vector3(0.42, 0.95, -0.15), Vector3(0.38, -0.34, -0.86)],
			"run": [Vector3(0.40, 1.02, -0.08), Vector3(0.42, 0.85, -0.70)],
			"ready": [Vector3(0.27, 1.10, -0.33), Vector3(-0.02, 0.62, -0.78)], "swing": 0.55,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	"dagger": {"rest": [Vector3(0.40, 0.93, -0.12), Vector3(0.25, -0.30, -0.92)],
			"run": [Vector3(0.36, 1.05, -0.12), Vector3(0.25, 0.50, -0.90)],
			"ready": [Vector3(0.24, 1.17, -0.36), Vector3(-0.10, 0.36, -0.93)], "swing": 0.8,
			"guard": [Vector3(0.18, 1.28, -0.42), Vector3(-0.75, 0.60, -0.28), 0.0]},
	# Hache : pendue à la main, le fer vers le bas ; à deux mains pour frapper et garder.
	"axe": {"rest": [Vector3(0.42, 0.93, -0.10), Vector3(0.22, -0.40, -0.89)],
			"run": [Vector3(0.40, 1.04, -0.10), Vector3(0.24, 0.62, -0.75)],
			"ready": [Vector3(0.13, 1.10, -0.33), Vector3(0.10, 0.80, -0.59)], "swing": 0.5,
			"grip": -0.115, "grip_when": "ready", "edge": Vector3.DOWN,
			"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.42]},
	# Masse : posée sur l'épaule, tête en arrière.
	"mace": {"rest": [Vector3(0.36, 1.27, -0.27), Vector3(0.10, 0.58, 0.81)],
			"run": [Vector3(0.36, 1.27, -0.27), Vector3(0.10, 0.62, 0.78)],
			"ready": [Vector3(0.30, 1.14, -0.30), Vector3(0.10, 0.86, -0.50)], "swing": 0.08,
			"guard": [Vector3(0.24, 1.22, -0.40), Vector3(-0.72, 0.65, -0.24), 0.0]},
	"troll_club": {"rest": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.62, 0.77)],
			"run": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.66, 0.74)],
			"ready": [Vector3(0.13, 1.08, -0.32), Vector3(0.16, 0.88, -0.45)], "swing": 0.06,
			"grip": -0.16, "grip_when": "ready",
			"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.30]},
	"lordblade": {"rest": [Vector3(0.36, 1.24, -0.27), Vector3(0.10, 0.58, 0.81)],
			"run": [Vector3(0.36, 1.24, -0.27), Vector3(0.10, 0.62, 0.78)],
			"ready": [Vector3(0.13, 1.06, -0.33), Vector3(0.02, 0.74, -0.67)], "swing": 0.06,
			"grip": -0.20, "grip_when": "ready",
			"guard": [Vector3(0.20, 1.22, -0.38), Vector3(-0.74, 0.62, -0.24), -0.18]},
	# Marteau : sur l'épaule comme la masse du troll, à deux mains pour frapper.
	"warhammer": {"rest": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.62, 0.77)],
			"run": [Vector3(0.37, 1.30, -0.30), Vector3(0.12, 0.66, 0.74)],
			"ready": [Vector3(0.13, 1.08, -0.32), Vector3(0.16, 0.88, -0.45)], "swing": 0.06,
			"grip": -0.20, "grip_when": "ready",
			"guard": [Vector3(0.24, 1.14, -0.36), Vector3(-0.84, 0.53, -0.10), 0.30]},
	# Hallebarde : portée comme la lance, mais elle s'abat.
	"halberd": {"rest": [Vector3(0.47, 1.13, -0.17), Vector3(0.02, 0.99, -0.06)],
			"run": [Vector3(0.44, 0.93, -0.02), Vector3(0.05, 0.36, -0.93)],
			"ready": [Vector3(0.13, 1.10, -0.33), Vector3(0.10, 0.80, -0.59)], "swing": 0.2,
			"grip": -0.115, "grip_when": "ready",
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
	# Lance : plantée à côté de soi, à l'horizontale en courant, à deux mains en garde.
	"spear": {"rest": [Vector3(0.47, 1.13, -0.17), Vector3(0.02, 0.99, -0.06)],
			"run": [Vector3(0.44, 0.93, -0.02), Vector3(0.05, 0.36, -0.93)],
			"ready": [Vector3(0.25, 1.04, -0.02), Vector3(-0.60, 0.14, -0.79)], "swing": 0.25,
			"slide": [0.33, 0.40, 0.0], "grip": 0.36, "grip_when": "ready",
			"guard": [Vector3(0.25, 1.14, -0.34), Vector3(-0.90, 0.42, -0.10), 0.42]},
	# Luth : tenu par le manche, la caisse en avant et vers le sol.
	"lute": {"rest": [Vector3(0.42, 0.95, -0.12), Vector3(0.20, -0.62, -0.76)],
			"run": [Vector3(0.42, 0.98, -0.10), Vector3(0.25, -0.40, -0.88)],
			"ready": [Vector3(0.40, 1.02, -0.20), Vector3(0.20, 0.20, -0.95)], "swing": 0.5,
			"guard": [Vector3(0.22, 1.26, -0.40), Vector3(-0.70, 0.66, -0.26), 0.0]},
	# Arc : tenu par la poignée au bout du bras, couché le long du corps, la branche du haut
	# devant, le bois contre l'avant-bras et la corde dessous : le bras ne passe jamais entre
	# les deux. Direction : celle de la flèche ; up : la branche du haut. En garde, il se dresse.
	"bow": {"rest": [Vector3(0.43, 0.96, -0.10), Vector3(-0.22, 0.86, 0.45)],
			"run": [Vector3(0.43, 1.02, -0.06), Vector3(-0.25, 0.90, 0.36)],
			"ready": [Vector3(0.36, 1.08, -0.26), Vector3(-0.25, -0.15, -0.95)], "swing": 0.45,
			"up": Vector3(0.12, 0.45, -0.89), "crouch_up": Vector3(0.30, 0.16, -0.94)},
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
## La main gauche tient l'arme si « grip » est là et qu'elle est libre ; grip : [armé, impact].
## fist 0 : c'est le poing gauche qui frappe. flat : traînée d'estoc, sans largeur de lame.
const STRIKES := {
	"slash": [{ # taille de l'épaule droite à la hanche gauche
		"armed": [Vector3(0.44, 1.52, 0.10), Vector3(0.22, 0.80, 0.56), Vector3(0.08, -0.60, 0.06), -0.25, -0.05, Vector3(-0.20, 1.25, -0.38)],
		"mid": [Vector3(0.30, 1.46, -0.38), Vector3(0.62, 0.40, -0.67), Vector3(-0.08, -0.12, 0.0), 0.0, 0.05, Vector3(-0.36, 1.15, -0.16)],
		"hit": [Vector3(0.04, 1.25, -0.42), Vector3(0.24, 0.02, -0.97), Vector3(-0.22, 0.32, -0.05), 0.20, 0.13, Vector3(-0.42, 1.08, 0.08)],
		"follow": [Vector3(-0.07, 1.10, -0.22), Vector3(-0.78, -0.42, -0.46), Vector3(-0.28, 0.62, -0.08), 0.30, 0.15, Vector3(-0.46, 1.05, 0.16)]
	}, { # revers, de gauche à droite
		"armed": [Vector3(-0.11, 1.36, -0.30), Vector3(-0.72, 0.56, 0.42), Vector3(0.02, 0.62, -0.06), 0.28, -0.03, Vector3(-0.36, 1.06, -0.12)],
		"mid": [Vector3(0.03, 1.36, -0.43), Vector3(-0.70, 0.18, -0.69), Vector3(-0.10, 0.18, 0.0), 0.10, 0.06, Vector3(-0.40, 1.10, 0.02)],
		"hit": [Vector3(0.20, 1.28, -0.48), Vector3(-0.20, -0.06, -0.98), Vector3(-0.18, -0.24, 0.04), -0.12, 0.13, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.52, 1.18, -0.20), Vector3(0.90, -0.02, -0.42), Vector3(-0.14, -0.52, 0.06), -0.25, 0.13, Vector3(-0.38, 1.12, -0.10)]
	}],
	"chop": [{ # abattage à deux mains, par-dessus la tête
		"armed": [Vector3(0.09, 1.76, -0.02), Vector3(0.10, 0.42, 0.90), Vector3(0.24, -0.16, 0.0), -0.12, -0.08, Vector3(-0.22, 1.40, -0.36)],
		"mid": [Vector3(0.05, 1.70, -0.30), Vector3(0.0, 0.84, -0.54), Vector3(0.02, 0.0, 0.0), 0.0, 0.04, Vector3(-0.34, 1.20, -0.20)],
		"hit": [Vector3(0.02, 1.24, -0.40), Vector3(0.0, -0.10, -0.99), Vector3(-0.38, 0.08, 0.0), 0.08, 0.14, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.03, 1.05, -0.29), Vector3(-0.10, -0.66, -0.74), Vector3(-0.56, 0.14, 0.0), 0.10, 0.12, Vector3(-0.44, 1.02, 0.12)], "grip": [-0.115, -0.115]
	}, { # de biais, depuis l'épaule gauche
		"armed": [Vector3(-0.02, 1.70, -0.06), Vector3(-0.46, 0.42, 0.78), Vector3(0.18, 0.46, -0.04), 0.22, -0.06, Vector3(-0.36, 1.20, -0.20)],
		"mid": [Vector3(0.02, 1.62, -0.32), Vector3(-0.42, 0.68, -0.60), Vector3(0.0, 0.14, 0.0), 0.05, 0.04, Vector3(-0.38, 1.15, -0.10)],
		"hit": [Vector3(0.07, 1.22, -0.40), Vector3(0.06, -0.12, -0.99), Vector3(-0.34, -0.12, 0.03), -0.08, 0.14, Vector3(-0.42, 1.05, 0.05)],
		"follow": [Vector3(0.14, 1.00, -0.31), Vector3(0.40, -0.62, -0.68), Vector3(-0.46, -0.30, 0.05), -0.15, 0.12, Vector3(-0.42, 1.02, 0.10)], "grip": [-0.115, -0.115]
	}],
	"mace": [{ # la tête part de loin derrière l'épaule, tout le corps la suit
		"armed": [Vector3(0.40, 1.60, 0.12), Vector3(0.28, 0.34, 0.90), Vector3(0.20, -0.66, 0.08), -0.30, -0.10, Vector3(-0.16, 1.32, -0.42)],
		"mid": [Vector3(0.30, 1.62, -0.28), Vector3(0.34, 0.80, -0.50), Vector3(0.0, -0.16, 0.02), 0.0, 0.03, Vector3(-0.34, 1.18, -0.20)],
		"hit": [Vector3(0.07, 1.23, -0.43), Vector3(0.10, -0.12, -0.99), Vector3(-0.38, 0.30, -0.05), 0.20, 0.17, Vector3(-0.44, 1.10, 0.12)],
		"follow": [Vector3(-0.03, 1.07, -0.24), Vector3(-0.45, -0.70, -0.55), Vector3(-0.52, 0.52, -0.08), 0.28, 0.15, Vector3(-0.46, 1.10, 0.18)]
	}, {
		"armed": [Vector3(-0.08, 1.52, -0.22), Vector3(-0.62, 0.55, 0.56), Vector3(0.12, 0.64, -0.07), 0.30, -0.06, Vector3(-0.38, 1.08, -0.10)],
		"mid": [Vector3(0.05, 1.50, -0.42), Vector3(-0.55, 0.56, -0.62), Vector3(-0.04, 0.16, 0.0), 0.08, 0.05, Vector3(-0.40, 1.10, 0.0)],
		"hit": [Vector3(0.20, 1.24, -0.46), Vector3(-0.12, -0.10, -0.99), Vector3(-0.32, -0.24, 0.05), -0.12, 0.16, Vector3(-0.42, 1.12, 0.06)],
		"follow": [Vector3(0.46, 1.02, -0.22), Vector3(0.66, -0.52, -0.54), Vector3(-0.36, -0.50, 0.08), -0.25, 0.14, Vector3(-0.36, 1.12, -0.08)]
	}],
	# Lance : la main arrière pousse, le bois glisse dans la main gauche.
	"spear": [{
		"armed": [Vector3(0.30, 1.14, 0.20), Vector3(-0.68, 0.02, -0.73), Vector3(0.10, -0.76, 0.04), -0.35, -0.10, Vector3(0.0, 1.14, -0.20)],
		"mid": [Vector3(0.24, 1.20, -0.10), Vector3(-0.52, 0.09, -0.85), Vector3(-0.08, -0.55, 0.0), -0.20, 0.08, Vector3(0.0, 1.18, -0.36)],
		"hit": [Vector3(0.0, 1.24, -0.30), Vector3(-0.28, 0.20, -0.94), Vector3(-0.26, -0.28, -0.03), -0.05, 0.22, Vector3(0.0, 1.22, -0.45)],
		"follow": [Vector3(0.0, 1.24, -0.31), Vector3(-0.27, 0.19, -0.94), Vector3(-0.28, -0.26, -0.03), -0.05, 0.23, Vector3(0.0, 1.22, -0.45)], "grip": [0.36, 0.11], "flat": true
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

## Mort : genoux qui lâchent (buckle, s), puis chute (fall, s) en arrière ou en avant.
const DEATH := {"buckle": 0.30, "fall": 0.45, "drop": -0.30,
		"back": {"tilt": PI * 0.5, "chest": Vector3(0.12, 0.18, 0), "head": Vector3(0.10, 0.5, 0), "rise": 0.29,
			"hands": [Vector3(-0.62, 1.52, 0.10), Vector3(0.60, 1.20, 0.12)],
			"feet": [Vector3(-0.24, 0.14, 0.12), Vector3(0.18, 0.0, 0.17)]},
		"front": {"tilt": -PI * 0.5, "chest": Vector3(-0.05, -0.15, 0), "head": Vector3(0.10, 0.9, 0), "rise": 0.17,
			"hands": [Vector3(-0.42, 1.66, -0.14), Vector3(0.58, 1.25, -0.14)],
			"feet": [Vector3(-0.17, 0.04, 0.02), Vector3(0.24, 0.12, 0.10)]}}
