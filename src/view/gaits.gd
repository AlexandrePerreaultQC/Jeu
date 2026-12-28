extends RefCounted
## L'allure propre à une personne (src/creatures/folk.gd) : comment elle marche, court et se tient
## debout, par-dessus la démarche de tous (body_motion.gd). Apparence seule : ni sa vitesse ni ce
## qu'on touche ne changent. Un modèle = une entrée ; ce qu'elle ne dit pas est dans PLAIN.

## Parts de la démarche commune, 1 comme tout le monde. quick : cadence, des pas plus vifs sont plus
## courts ; lift : hauteur du pied ; bob : rebond ; roll : hanches qui roulent et poids d'une jambe à
## l'autre (chaloupé, dandinement) ; twist : bassin et épaules qui se croisent ; arms : balancement
## des bras ; wide : écart des pieds.
## Écarts en plus. stoop : dos voûté, < 0 cambré (rad), les bras pendent d'aplomb ; chin : menton levé
## (rad) ; tilt : tête penchée vers la gauche (rad) ; bend : genoux fléchis (m) ; toes : pieds en dehors
## (rad) ; limp : boite de la jambe droite, de 0 à 1, ou de la gauche, de 0 à -1.
const PLAIN := {"quick": 1.0, "lift": 1.0, "bob": 1.0, "roll": 1.0, "twist": 1.0, "arms": 1.0, "wide": 1.0,
		"stoop": 0.0, "chin": 0.0, "tilt": 0.0, "bend": 0.0, "toes": 0.0, "limp": 0.0}
const GAITS := {
	# Il traîne les pieds, le dos rond ; il lui reste un peu du pas des marins.
	"pauvre_pecheur": {"quick": 0.95, "lift": 0.7, "bob": 0.7, "roll": 1.4, "arms": 0.7, "wide": 1.15, "stoop": 0.16, "chin": -0.05, "bend": 0.02},
	# Pliée sous son fagot, à petits pas.
	"pauvre_fagots": {"quick": 1.16, "lift": 0.75, "bob": 0.7, "roll": 1.2, "arms": 0.5, "stoop": 0.24, "chin": 0.08, "bend": 0.03},
	# Une jambe de bois ; droit quand même, il a servi.
	"pauvre_veteran": {"quick": 0.95, "roll": 1.4, "arms": 0.7, "stoop": 0.03, "bend": 0.02, "limp": -0.7},
	# Aveugle : il lève les pieds et tâte le sol, le menton haut.
	"musicien_vielle": {"quick": 1.12, "lift": 1.35, "bob": 0.6, "roll": 0.8, "wide": 1.15, "stoop": 0.06, "chin": 0.10, "bend": 0.01},
	# Elle glisse comme la brume.
	"musicien_harpe": {"quick": 1.08, "lift": 0.75, "bob": 0.4, "roll": 1.05, "wide": 0.7, "stoop": -0.03, "chin": 0.03},
	# Un bouffon : tout rebondit, la pointe des pieds en dehors.
	"musicien_luth": {"quick": 1.06, "lift": 1.6, "bob": 1.9, "roll": 1.6, "twist": 1.4, "stoop": -0.04, "chin": 0.06, "toes": 0.35},
	# Un gaillard, et déjà quelques cornes de bière.
	"habitue_bucheron": {"quick": 0.92, "lift": 1.1, "bob": 1.2, "roll": 1.7, "arms": 1.2, "wide": 1.35, "stoop": -0.03, "toes": 0.12},
	# Souple, un pied devant l'autre.
	"habitue_tricheuse": {"quick": 1.03, "bob": 0.8, "roll": 1.35, "twist": 1.25, "wide": 0.75, "stoop": 0.02, "chin": -0.04},
	# Cassé par l'âge, il va à petits pas derrière sa canne.
	"habitue_pipe": {"quick": 1.22, "lift": 0.6, "bob": 0.6, "roll": 1.15, "arms": 0.5, "wide": 1.1, "stoop": 0.22, "chin": 0.06, "bend": 0.03, "limp": 0.3},
	# Le pas lent et long des labours.
	"fermier_semeur": {"quick": 0.93, "lift": 1.2, "bob": 1.1, "roll": 1.3, "wide": 1.2, "stoop": 0.08, "bend": 0.01, "toes": 0.10},
	# Lourd d'épaules, campé sur ses jambes.
	"artisan_pierre": {"quick": 0.93, "roll": 1.4, "twist": 1.15, "arms": 1.2, "wide": 1.3, "stoop": 0.05, "toes": 0.08},
	# Le dos rond de qui reste assis, à petits pas pressés.
	"artisan_souliers": {"quick": 1.12, "lift": 0.85, "bob": 0.8, "roll": 0.8, "arms": 0.8, "stoop": 0.17, "chin": 0.04},
	# Raide dans sa robe, il se hâte lentement.
	"bourgeois_notaire": {"quick": 1.14, "lift": 0.8, "bob": 0.6, "roll": 0.6, "twist": 0.7, "arms": 0.6, "stoop": 0.07, "chin": -0.05},
	# Elle mène trois navires : droite, le pas sûr.
	"bourgeois_armatrice": {"quick": 1.06, "bob": 0.7, "roll": 1.2, "arms": 0.8, "wide": 1.1, "stoop": -0.05, "chin": 0.06},
	# Il se pavane, cambré, sur la pointe.
	"bourgeois_elegant": {"quick": 1.04, "lift": 1.15, "bob": 1.4, "roll": 1.35, "twist": 1.25, "wide": 0.75, "stoop": -0.07, "chin": 0.09, "toes": 0.20},
	# Sans secousse : ses oiseaux dorment.
	"colporteur_oiseleur": {"quick": 1.04, "lift": 1.15, "bob": 0.4, "roll": 0.7, "twist": 0.7, "arms": 0.4, "stoop": 0.08, "bend": 0.02},
	# Une armoire sur le dos : penché, il se balance d'une jambe sur l'autre.
	"colporteur_herboriste": {"quick": 1.05, "lift": 0.9, "bob": 0.7, "roll": 1.4, "arms": 0.6, "wide": 1.1, "stoop": 0.16, "chin": 0.05, "bend": 0.015},
	# L'éventaire le tire en avant : il se cambre, sans rien renverser.
	"marchand_epices": {"quick": 1.12, "lift": 0.85, "bob": 0.4, "roll": 0.9, "twist": 0.5, "arms": 0.4, "wide": 1.1, "stoop": -0.08, "chin": 0.02},
	# Large et content de lui.
	"marchand_fourrures": {"quick": 0.92, "bob": 1.1, "roll": 1.7, "arms": 1.1, "wide": 1.35, "stoop": -0.06, "chin": 0.05, "toes": 0.15},
	# À pas menus sous sa robe, la tête immobile.
	"marchand_soies": {"quick": 1.18, "lift": 0.7, "bob": 0.4, "roll": 1.15, "twist": 0.8, "arms": 0.6, "wide": 0.75, "stoop": -0.04, "chin": 0.04},
	# Trente hivers de rondes : le pas égal, le dos un peu rond.
	"milicien_sergent": {"quick": 0.94, "bob": 0.8, "roll": 1.2, "arms": 0.8, "wide": 1.1, "stoop": 0.05, "chin": 0.02},
	# Engagé d'hier : il trotte trop vite, le menton levé pour voir sous son casque.
	"milicien_recrue": {"quick": 1.12, "lift": 1.25, "bob": 1.3, "roll": 0.9, "wide": 0.9, "stoop": 0.03, "chin": 0.10, "toes": 0.06},
	# Au pas, bien droit : il monte la garde même en marchant.
	"soldat_sentinelle": {"quick": 0.95, "bob": 0.8, "roll": 0.7, "arms": 0.8, "wide": 1.1, "stoop": -0.04, "chin": 0.03},
	# Un vieux tireur sous son pavois : lourd, un peu penché.
	"soldat_arbaletrier": {"quick": 0.93, "lift": 0.9, "roll": 1.4, "arms": 0.7, "wide": 1.2, "stoop": 0.09, "chin": 0.02, "bend": 0.015},
	# Droit dans son armure, le pas compté.
	"garde_braises": {"quick": 0.94, "bob": 0.8, "roll": 0.7, "arms": 0.7, "wide": 1.15, "stoop": -0.03},
	# Trente ans de route : une jambe raide et le dos un peu rond.
	"garde_routier": {"quick": 0.96, "roll": 1.3, "stoop": 0.06, "bend": 0.015, "limp": -0.55},
	# Lent, cambré, le menton haut.
	"seigneur_noir": {"quick": 0.92, "bob": 0.7, "roll": 0.8, "twist": 1.2, "wide": 1.2, "stoop": -0.06, "chin": 0.05},
	# Il rôde plié en deux, sans rebond.
	"bandit_embusque": {"lift": 1.2, "bob": 0.5, "arms": 0.7, "wide": 1.1, "stoop": 0.22, "chin": 0.04, "bend": 0.05},
	# Sorti du gibet : le cou de travers, l'épaule qui roule.
	"bandit_gibet": {"roll": 1.6, "twist": 1.35, "arms": 1.25, "wide": 1.1, "stoop": 0.08, "tilt": 0.20},
	# Hautaine : un pied devant l'autre, les hanches qui roulent.
	"chef_ronce": {"roll": 1.4, "twist": 1.15, "wide": 0.7, "bend": 0.015, "stoop": -0.06, "chin": 0.07},
	# Un mort qui glisse : ni rebond, ni bras.
	"chef_suaire": {"quick": 0.92, "lift": 0.7, "bob": 0.3, "roll": 0.5, "twist": 0.6, "arms": 0.45, "stoop": 0.05, "chin": -0.08},
	# Des marins : le pas chaloupé, jambes écartées comme sur un pont.
	"naufrageur_feux": {"roll": 1.8, "arms": 1.15, "wide": 1.35, "stoop": 0.07, "toes": 0.12},
	"naufrageur_cloche": {"quick": 0.86, "lift": 1.25, "bob": 1.4, "roll": 1.6, "arms": 0.8, "wide": 1.4, "stoop": 0.10, "bend": 0.02}, # semelles de plomb
	"naufrageur_requins": {"quick": 1.05, "bob": 0.8, "roll": 0.9, "twist": 1.3, "stoop": 0.13, "bend": 0.03}, # souple, à l'affût
	"maitre_baudroie": {"quick": 0.84, "lift": 1.2, "bob": 1.4, "roll": 1.7, "arms": 0.8, "wide": 1.4, "stoop": 0.07, "bend": 0.02},
	"maitre_baleinier": {"roll": 1.7, "twist": 1.15, "bend": 0.01, "arms": 1.15, "wide": 1.35, "stoop": -0.03, "toes": 0.12},
	# Les gobelins : voûtés, genoux pliés, à petits pas vifs, les pieds en canard.
	"gobelin_houppe": {"quick": 1.10, "lift": 1.25, "bob": 1.4, "roll": 1.5, "arms": 1.2, "wide": 1.3, "stoop": 0.30, "chin": 0.05, "bend": 0.07, "toes": 0.25},
	"gobelin_couteaux": {"quick": 1.06, "lift": 1.1, "bob": 1.1, "roll": 1.3, "arms": 1.1, "wide": 1.45, "stoop": 0.24, "bend": 0.08, "toes": 0.30},
	"gobelin_champignons": {"quick": 1.18, "lift": 1.4, "bob": 1.6, "roll": 1.2, "arms": 0.9, "wide": 1.1, "stoop": 0.26, "bend": 0.06, "toes": 0.15},
	"gobelin_fourchettes": {"quick": 1.12, "lift": 1.2, "bob": 1.2, "roll": 1.3, "wide": 1.2, "stoop": 0.24, "bend": 0.06, "toes": 0.22},
	# Le roi Casserole : le ventre en avant, il se dandine.
	"roi_casserole": {"quick": 1.06, "lift": 1.1, "bob": 1.2, "roll": 2.4, "twist": 0.8, "arms": 0.8, "wide": 1.6, "stoop": -0.10, "bend": 0.05, "toes": 0.40},
	# La vieille Amanite : cassée en deux, elle trottine sans lever les pieds.
	"vieille_amanite": {"quick": 1.30, "lift": 0.55, "bob": 0.6, "roll": 1.3, "arms": 0.5, "wide": 1.1, "stoop": 0.40, "chin": 0.08, "bend": 0.06, "toes": 0.15, "limp": 0.4},
}

static var _whole := {} ## modèle -> ses réglages complets


static func of(model: String) -> Dictionary:
	if not GAITS.has(model):
		return PLAIN
	if not _whole.has(model):
		_whole[model] = PLAIN.merged(GAITS[model], true)
	return _whole[model]
