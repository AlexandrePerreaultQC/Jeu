extends RefCounted
## Animaux et habitants : tout ce qui se règle, sans aucun code. Mode d'emploi : docs/creatures.md.

## temper, le caractère :
##   shy     fuit tout combattant qui approche ;
##   tame    se laisse approcher, ne fuit que les coups ;
##   defend  laisse tranquille, mais charge qui vient à moins de `close` ou le frappe ;
##   hunter  attaque ce qu'il remarque ;
##   meek    habitant paisible : fuit les coups et les hors-la-loi ;
##   guard   habitant en armes : n'attaque que les hors-la-loi et qui le frappe ;
##   escort  garde du convoi : n'attaque que qui a touché au convoi.
## convoy : fait partie du convoi (convoy.gd) ; le frapper n'est un crime que pour l'escorte.
## driven : pas de cerveau, convoy.gd la déplace. cart : dessinée par view/cart_view.gd.
## pace : facteur des vitesses de marche et de course. notice : distance (m) où il remarque.
## leash : distance de chez lui où il abandonne. roam : promenade autour de chez lui.
## strength : facteur des dégâts de son arme. girth : rayon en plus d'un corps humain.
## tall : hauteur du corps. grace : secondes à portée avant son premier coup.
## climbs : monte aux remparts, aux tours et à l'étage ; les autres restent au sol.
## ride : se monte. walk et run : vitesses en selle (m/s) ; grip : reprise et freinage
## (m/s²) ; saddle : hauteur dont le cavalier est relevé. Le reste : src/game/riding.gd.
## stall : marchand, et nom de son étal dans src/game/trading.gd.
## drops : [sorte d'objet, objet, quantité, chance].
## outlaw : hors-la-loi d'un lieu (PlaceCatalog « crew ») : ce n'est pas un témoin, et le
## frapper ou le tuer n'est pas un crime.
## livestock : bétail d'un lieu ; son nombre suit le réglage « animals ».
## view : silhouette à part parmi les habitants (creatures_view.gd). archer : tire avec cette
## arme (archery.gd) ; aim : ses propres réglages, par-dessus ceux de RANGED.
## domain : demi-côté de la salle gardée. entry : on ne la blesse qu'entré d'au moins tant de
## m depuis la porte ; heal_after, heal : sans personne d'entré depuis tant de secondes, elle
## reprend cette part de sa vie par seconde. defers : ne frappe pas pendant que celui-ci arme.
## pursuit : distance (m) jusqu'où il poursuit son adversaire. Attaqué de loin, il charge,
## avec ceux de sa bande, au lieu d'abandonner à 1,8 fois « notice ».
## swing : ses propres temps de coup, à la place de ceux de l'arme.
## domain : garnison de la salle du trône. Elle ne s'en prend qu'à qui se trouve à moins de
## `domain` m du centre (en x et en z) et n'en sort pas ; ce qui vient de dehors ne la
## blesse pas, et la frapper n'est pas un crime. still : ne se promène pas, attend à sa
## place. reset : secondes sans intrus après lesquelles elle reprend toute sa vie.
## boss : sa vie s'affiche au-dessus de lui ; `fallen` est annoncé à sa mort. fierce :
## sous la moitié de sa vie, il accélère (boss_catalog.gd). own : ses attaques à lui, en plus de
## celles de « moves » que d'autres versions du même boss partagent.
const Language := preload("res://src/text/language.gd")

## Attaques communes à toutes les versions d'un même boss (boss_catalog.gd) ; chacune y ajoute
## les siennes dans « own ».
const TROLL_MOVES: Array[String] = ["troll_slam", "troll_sweep", "troll_boulder", "troll_stomp",
		"troll_shockwave", "troll_backhand", "troll_charge", "troll_jump", "troll_rockfall", "troll_fissure",
		"troll_clap", "troll_quakes", "troll_implosion", "troll_hammering", "troll_ringfall", "troll_landslide",
		"troll_uproot", "troll_flail", "troll_tremor", "troll_furrows"]
const MAGE_MOVES: Array[String] = ["mage_blink", "mage_nova", "mage_embers", "mage_bolt", "mage_bolt2",
		"mage_fan", "mage_cross", "mage_cage", "mage_comet", "mage_trail", "mage_hail", "mage_burst",
		"mage_flames", "mage_spiral", "mage_checker", "mage_prison", "mage_ripples", "mage_sweeplight",
		"mage_lattice", "mage_meteors", "mage_thorns", "mage_curtain"]
const KNIGHT_MOVES: Array[String] = ["knight_charge", "knight_whirl", "knight_cleave", "knight_javelin",
		"knight_thrust", "knight_backhand", "knight_leap", "knight_ward", "knight_cross", "knight_blades",
		"knight_vault", "knight_combo", "knight_cyclone", "knight_judgment", "knight_phalanx",
		"knight_graves", "knight_palisade", "knight_furrow", "knight_siege", "knight_scythe"]
const DRAGON_MOVES: Array[String] = ["dragon_breath", "dragon_bite", "dragon_tail", "dragon_pounce",
		"dragon_rain", "dragon_slam", "dragon_claw", "dragon_backclaw", "dragon_wings", "dragon_fork",
		"dragon_stomp", "dragon_rift", "dragon_cage", "dragon_hail", "dragon_blizzard", "dragon_waves",
		"dragon_sweepbreath", "dragon_glaciers", "dragon_crown", "dragon_encircle", "dragon_lash",
		"dragon_avalanche"]

const KINDS := {
	"rabbit": {"name": "un lapin", "temper": "shy", "hp": 8.0, "pace": 1.12, "notice": 13.0,
			"roam": 14.0, "leash": 90.0, "tall": 0.4, "girth": 0.0,
			"drops": [["food", "", 1, 1.0]]},
	"fox": {"name": "un renard", "temper": "shy", "hp": 22.0, "pace": 1.25, "notice": 18.0,
			"roam": 22.0, "leash": 130.0, "tall": 0.65, "girth": 0.1,
			"drops": [["food", "", 1, 1.0]]},
	"sheep": {"name": "un mouton", "temper": "tame", "livestock": true, "hp": 30.0, "pace": 0.8, "notice": 10.0,
			"roam": 2.5, "leash": 60.0, "tall": 0.95, "girth": 0.25,
			"drops": [["food", "", 1, 1.0], ["food", "", 1, 0.3]]},
	"deer": {"name": "un cerf", "temper": "shy", "hp": 40.0, "pace": 1.2, "notice": 26.0,
			"roam": 25.0, "leash": 160.0, "tall": 1.5, "girth": 0.25,
			"drops": [["food", "", 1, 1.0], ["food", "", 1, 0.5]]},
	"boar": {"name": "un sanglier", "temper": "defend", "hp": 75.0, "pace": 1.0, "notice": 16.0,
			"close": 6.0, "weapon": "tusks", "strength": 1.0, "grace": 0.3,
			"roam": 16.0, "leash": 35.0, "tall": 0.95, "girth": 0.25,
			"drops": [["food", "", 1, 1.0]]},
	"wolf": {"name": "un loup", "temper": "hunter", "hp": 50.0, "pace": 1.05, "notice": 20.0,
			"weapon": "fangs", "strength": 1.0, "grace": 0.4,
			"roam": 25.0, "leash": 65.0, "tall": 0.95, "girth": 0.2,
			"drops": [["food", "", 1, 0.6]]},
	"bear": {"name": "un ours", "temper": "hunter", "hp": 190.0, "pace": 0.98, "notice": 15.0,
			"weapon": "claws", "strength": 1.0, "grace": 0.5,
			"roam": 20.0, "leash": 50.0, "tall": 1.4, "girth": 0.55,
			"drops": [["food", "", 2, 1.0], ["food", "", 2, 1.0]]},

	# Les monstres des grottes (world/cave_catalog.gd « crew »). Leur silhouette :
	# view/cave_beast_view.gd.
	"bat": {"name": "une chauve-souris géante", "temper": "hunter", "hp": 20.0, "pace": 1.1, "notice": 15.0,
			"weapon": "fangs", "strength": 0.55, "grace": 0.6,
			"roam": 7.0, "leash": 38.0, "tall": 1.8, "girth": 0.1, "drops": []},
	"spider": {"name": "une araignée des cavernes", "temper": "hunter", "hp": 45.0, "pace": 0.98, "notice": 16.0,
			"weapon": "fangs", "strength": 0.95, "grace": 0.5,
			"roam": 6.0, "leash": 38.0, "tall": 0.9, "girth": 0.4,
			"drops": [["bandage", "", 1, 0.5]]},
	"brood_spider": {"name": "une araignée mère", "temper": "hunter", "hp": 130.0, "pace": 0.9, "notice": 18.0,
			"weapon": "claws", "strength": 0.75, "grace": 0.7, "armor": 1,
			"roam": 4.0, "leash": 34.0, "tall": 1.5, "girth": 0.8,
			"drops": [["potion", "", 1, 1.0], ["bandage", "", 2, 1.0]]},

	# Les gobelins, par bandes ; une part fait le tour des galeries (CaveCatalog « patrol »).
	# Seuls ils cèdent vite : c'est le nombre, et le chef, qui font le danger.
	"goblin": {"name": "un gobelin", "temper": "hunter", "resident": true, "outlaw": true, "view": "goblin",
			"hp": 34.0, "pace": 1.04, "notice": 17.0, "weapon": "dagger", "strength": 0.42, "grace": 0.55,
			"swing": {"cooldown": 1.1}, "roam": 5.0, "leash": 45.0, "tall": 1.35,
			"drops": [["weapon", "dagger", 0, 0.3], ["food", "", 1, 0.35], ["bandage", "", 1, 0.25]],
			"look": {"skin": Color(0.40, 0.52, 0.22), "tunic": Color(0.42, 0.24, 0.16), "scale": 0.76, "hat": "none",
					"tunics": [Color(0.42, 0.24, 0.16), Color(0.36, 0.33, 0.26), Color(0.48, 0.16, 0.12)],
					"hats": ["none", "rag", "pot"]}},
	"goblin_archer": {"name": "un gobelin archer", "temper": "hunter", "resident": true, "outlaw": true, "view": "goblin",
			"hp": 28.0, "pace": 1.0, "notice": 21.0, "weapon": "dagger", "strength": 0.4, "grace": 0.7,
			"archer": "bow", "aim": {"strength": 0.36, "grace": 0.9}, "roam": 4.0, "leash": 45.0, "tall": 1.35,
			"drops": [["arrows", "", 8, 0.6], ["food", "", 1, 0.3]],
			"look": {"skin": Color(0.47, 0.55, 0.26), "tunic": Color(0.26, 0.31, 0.22), "scale": 0.74, "hat": "rag"}},
	"goblin_chief": {"name": "un chef gobelin", "temper": "hunter", "resident": true, "outlaw": true, "view": "goblin",
			"hp": 95.0, "pace": 1.0, "notice": 19.0, "weapon": "mace", "armor": 1, "shield": 1, "strength": 0.55,
			"grace": 0.5, "swing": {"cooldown": 1.4}, "block": 0.25, "roam": 3.0, "leash": 45.0, "tall": 1.7,
			"drops": [["weapon", "mace", 0, 0.7], ["potion", "", 1, 1.0], ["shield", "", 2, 0.4]],
			"look": {"skin": Color(0.32, 0.43, 0.20), "tunic": Color(0.46, 0.12, 0.10), "scale": 0.97, "hat": "bones"}},

	"pony": {"name": "un poney", "temper": "tame", "hp": 60.0, "pace": 1.1, "notice": 10.0,
			"roam": 14.0, "leash": 90.0, "tall": 1.2, "girth": 0.3,
			"ride": {"walk": 5.0, "run": 9.8, "grip": 11.0, "saddle": 0.32},
			"drops": [["food", "", 2, 1.0]]},
	"horse": {"name": "un cheval", "temper": "tame", "hp": 90.0, "pace": 1.25, "notice": 10.0,
			"roam": 16.0, "leash": 120.0, "tall": 1.4, "girth": 0.35,
			"ride": {"walk": 5.0, "run": 11.3, "grip": 11.0, "saddle": 0.6},
			"drops": [["food", "", 2, 1.0]]},
	"courser": {"name": "un coursier", "temper": "tame", "hp": 110.0, "pace": 1.35, "notice": 10.0,
			"roam": 18.0, "leash": 140.0, "tall": 1.45, "girth": 0.35,
			"ride": {"walk": 5.2, "run": 13.0, "grip": 14.0, "saddle": 0.68},
			"drops": [["food", "", 2, 1.0]]},
	"warhorse": {"name": "un destrier en armure", "temper": "tame", "hp": 130.0, "pace": 1.2, "notice": 10.0,
			"armor": 2, "roam": 14.0, "leash": 110.0, "tall": 1.5, "girth": 0.4,
			"ride": {"walk": 5.0, "run": 12.0, "grip": 10.0, "saddle": 0.7},
			"drops": [["food", "", 2, 1.0]]},

	"pauper": {"name": "un pauvre", "temper": "meek", "resident": true, "hp": 45.0, "pace": 0.85,
			"notice": 14.0, "roam": 12.0, "leash": 70.0,
			"drops": [["bandage", "", 1, 0.4]],
			"look": {"tunic": Color(0.42, 0.36, 0.28), "hat": "none",
					"tunics": [Color(0.42, 0.36, 0.28), Color(0.50, 0.44, 0.34), Color(0.33, 0.30, 0.27),
							Color(0.46, 0.33, 0.24)],
					"hats": ["none", "none", "coif"]}},
	# La taverne (home_catalog.gd « crew »). post : se tient à sa place et y revient ;
	# plays : y joue les airs de son répertoire ; calm : secondes de calme avant d'y
	# revenir de bon cœur ; earshot : des coups donnés à cette distance l'effraient.
	"musician": {"name": "un musicien", "temper": "meek", "resident": true, "hp": 50.0, "pace": 0.95,
			"notice": 14.0, "roam": 1.0, "leash": 40.0, "weapon": "lute",
			"post": true, "plays": "tavern", "loops": 4, "calm": 12.0, "earshot": 9.0,
			"drops": [["weapon", "lute", 0, 1.0], ["food", "", 1, 0.4]],
			"look": {"tunic": Color(0.74, 0.24, 0.36), "hat": "feather"}},
	"patron": {"name": "un habitué", "temper": "meek", "resident": true, "hp": 55.0, "pace": 0.85,
			"notice": 12.0, "roam": 1.0, "leash": 40.0, "post": true, "calm": 8.0, "earshot": 9.0,
			"drops": [["food", "", 1, 0.6]],
			"look": {"tunic": Color(0.55, 0.38, 0.22), "hat": "none"}},
	"farmer": {"name": "un fermier", "temper": "meek", "resident": true, "hp": 60.0, "pace": 0.9,
			"notice": 14.0, "roam": 16.0, "leash": 70.0,
			"drops": [["food", "", 1, 0.8], ["bandage", "", 1, 0.3]],
			"look": {"tunic": Color(0.47, 0.56, 0.30), "hat": "straw",
					"tunics": [Color(0.47, 0.56, 0.30), Color(0.58, 0.47, 0.24), Color(0.38, 0.46, 0.40),
							Color(0.56, 0.38, 0.24)],
					"hats": ["straw", "straw", "coif", "none"]}},
	# Les nouveaux venus des villages (NEWCOMERS). « tunics » et « hats » : variantes de
	# tenue, choisies d'après le numéro de l'habitant (affichage seulement).
	"villager": {"name": "un artisan", "temper": "meek", "resident": true, "hp": 55.0, "pace": 0.88,
			"notice": 14.0, "roam": 14.0, "leash": 70.0,
			"drops": [["food", "", 1, 0.4]],
			"look": {"tunic": Color(0.62, 0.34, 0.22), "hat": "coif",
					"tunics": [Color(0.62, 0.34, 0.22), Color(0.30, 0.40, 0.52), Color(0.66, 0.54, 0.26),
							Color(0.36, 0.45, 0.34), Color(0.52, 0.30, 0.34)],
					"hats": ["coif", "none", "cap"]}},
	"burgher": {"name": "un bourgeois", "temper": "meek", "resident": true, "hp": 60.0, "pace": 0.83,
			"notice": 14.0, "roam": 14.0, "leash": 60.0,
			"drops": [["bandage", "", 1, 0.3]],
			"look": {"tunic": Color(0.28, 0.20, 0.42), "hat": "velvet",
					"tunics": [Color(0.28, 0.20, 0.42), Color(0.56, 0.24, 0.14), Color(0.12, 0.36, 0.38),
							Color(0.50, 0.40, 0.12), Color(0.34, 0.12, 0.22)],
					"hats": ["velvet", "coif", "none", "cap"]}},
	"militia": {"name": "un milicien", "temper": "guard", "climbs": true, "resident": true, "hp": 80.0, "pace": 0.92,
			"notice": 28.0, "weapon": "spear", "armor": 1, "strength": 0.6, "grace": 0.5, "block": 0.25,
			"roam": 22.0, "leash": 90.0,
			"drops": [["weapon", "spear", 0, 0.7], ["armor", "", 1, 0.5], ["bandage", "", 1, 0.5]],
			"look": {"tunic": Color(0.38, 0.42, 0.48), "hat": "kettle"}},
	"pedlar": {"name": "un colporteur", "temper": "meek", "resident": true, "hp": 60.0, "pace": 0.88,
			"notice": 14.0, "roam": 10.0, "leash": 60.0, "stall": "pedlar",
			"drops": [["bandage", "", 2, 1.0], ["food", "", 2, 0.8], ["arrows", "", 10, 0.5]],
			"look": {"tunic": Color(0.20, 0.42, 0.30), "hat": "velvet"}},
	"merchant": {"name": "un riche marchand", "stall": "merchant", "temper": "meek", "resident": true, "hp": 70.0, "pace": 0.85,
			"notice": 16.0, "roam": 14.0, "leash": 60.0,
			"drops": [["armor", "", 2, 0.5], ["bandage", "", 2, 1.0], ["arrows", "", 10, 0.6]],
			"look": {"tunic": Color(0.48, 0.13, 0.42), "hat": "velvet"}},
	"soldier": {"name": "un soldat", "temper": "guard", "climbs": true, "resident": true, "hp": 100.0, "pace": 0.95,
			"notice": 34.0, "weapon": "sword", "armor": 2, "shield": 1, "strength": 0.75, "grace": 0.4,
			"block": 0.45, "roam": 28.0, "leash": 110.0,
			"drops": [["weapon", "sword", 0, 0.7], ["armor", "", 2, 0.5], ["shield", "", 1, 0.5],
					["bandage", "", 1, 0.6]],
			"look": {"tunic": Color(0.13, 0.24, 0.47), "hat": "kettle"}},

	# Camps : réglés avec tools/bench_camps.gd (seul contre un camp au corps à corps, un
	# joueur bien équipé gagne environ une fois sur deux, un joueur moyen une à trois sur dix).
	"bandit": {"name": "un bandit", "temper": "hunter", "resident": true, "outlaw": true,
			"hp": 60.0, "pace": 1.02, "notice": 20.0, "weapon": "axe", "strength": 0.38, "grace": 0.55,
			"swing": {"cooldown": 1.7}, "block": 0.15, "roam": 4.0, "leash": 55.0, "pursuit": 100.0,
			"drops": [["weapon", "axe", 0, 0.5], ["food", "", 1, 0.5], ["bandage", "", 1, 0.5]],
			"look": {"tunic": Color(0.17, 0.13, 0.11), "hat": "hood", "sash": true}},
	"bandit_chief": {"name": "un chef de bandits", "temper": "hunter", "resident": true, "outlaw": true,
			"hp": 84.0, "pace": 1.02, "notice": 22.0, "weapon": "sword", "armor": 1, "strength": 0.5,
			"grace": 0.5, "swing": {"cooldown": 1.5}, "block": 0.3, "roam": 3.0, "leash": 55.0, "pursuit": 100.0,
			"tall": 1.95,
			"drops": [["weapon", "sword", 0, 0.8], ["armor", "", 1, 0.6], ["bandage", "", 2, 0.8]],
			"look": {"tunic": Color(0.17, 0.13, 0.11), "hat": "hood_chief", "scale": 1.12, "sash": true, "collar": true}},

	# Naufrageurs : ils gardent leur épave, près des plages ; moins forts que les bandits.
	"wrecker": {"name": "un naufrageur", "temper": "hunter", "resident": true, "outlaw": true,
			"hp": 50.0, "pace": 1.0, "notice": 16.0, "weapon": "dagger", "strength": 0.34, "grace": 0.65,
			"swing": {"cooldown": 1.7}, "block": 0.1, "roam": 3.0, "leash": 40.0, "pursuit": 70.0,
			"drops": [["weapon", "dagger", 0, 0.4], ["food", "", 1, 0.5], ["bandage", "", 1, 0.5]],
			"look": {"tunic": Color(0.12, 0.24, 0.27), "hat": "hood", "sash": true}},
	"wreck_master": {"name": "un maître naufrageur", "temper": "hunter", "resident": true, "outlaw": true,
			"hp": 75.0, "pace": 1.02, "notice": 18.0, "weapon": "cutlass", "armor": 1, "strength": 0.45,
			"grace": 0.55, "swing": {"cooldown": 1.5}, "block": 0.25, "roam": 2.0, "leash": 40.0, "pursuit": 70.0,
			"tall": 1.95,
			"drops": [["weapon", "cutlass", 0, 1.0], ["potion", "", 1, 0.6], ["bandage", "", 2, 0.8],
					["weapon", "spyglass", 0, 0.7]],
			"look": {"tunic": Color(0.12, 0.24, 0.27), "hat": "hood_chief", "scale": 1.1, "sash": true, "collar": true}},

	# Mini-boss, un par repaire (world/lair_catalog.gd). moves : leurs attaques
	# (boss_catalog.gd). leash : il s'en prend à qui est à cette distance du milieu de son
	# repaire ; pursuit : jusqu'où il riposte à qui le frappe ; arena : il ne s'en éloigne pas.
	# think : tics entre deux décisions ; turn : vivacité du demi-tour à l'écran.
	# keep : distance qu'il garde. figure : silhouette (view/boss_view.gd).
	"troll": {"name": "le troll des cavernes", "temper": "hunter", "boss": true,
			"fallen": "Le troll des cavernes est tombé !",
			"moves": TROLL_MOVES, "own": ["moss_log", "moss_roots", "moss_brambles", "moss_spores", "moss_grove"],
			"hp": 240.0, "pace": 0.82, "think": 2, "turn": 14.0, "notice": 26.0, "armor": 1, "roam": 5.0,
			"leash": 22.0, "pursuit": 60.0, "arena": 13.0, "den": 20.0, "keep": 3.0, "tall": 3.6, "girth": 0.9,
			"figure": "troll",
			"sleep": {"how": "lying", "range": 14.0, "sneak": 2.5, "rise": 1.8},
			"drops": [["weapon", "troll_club", 0, 1.0], ["potion", "", 2, 1.0], ["food", "", 3, 1.0]]},
	# Les trois trolls : même force et mêmes coups de base, chacun les siens (« own »).
	"troll_epaves": {"name": "le troll des épaves", "temper": "hunter", "boss": true,
			"fallen": "Le troll des épaves a sombré !",
			"moves": TROLL_MOVES, "own": ["wreck_anchor", "wreck_tide", "wreck_surf", "wreck_whirlpool",
					"wreck_net"],
			"hp": 240.0, "pace": 0.82, "think": 2, "turn": 14.0, "notice": 26.0, "armor": 1, "roam": 5.0,
			"leash": 22.0, "pursuit": 60.0, "arena": 13.0, "den": 20.0, "keep": 3.0, "tall": 3.6, "girth": 0.9,
			"figure": "troll_epaves",
			"sleep": {"how": "lying", "range": 14.0, "sneak": 2.5, "rise": 1.8},
			"drops": [["weapon", "wreck_club", 0, 1.0], ["potion", "", 2, 1.0], ["food", "", 3, 1.0]]},
	"troll_clochers": {"name": "le troll des clochers", "temper": "hunter", "boss": true,
			"fallen": "Le troll des clochers s'est tu !",
			"moves": TROLL_MOVES, "own": ["bell_toll", "bell_panes", "bell_rose", "bell_wax", "bell_rays"],
			"hp": 240.0, "pace": 0.82, "think": 2, "turn": 14.0, "notice": 26.0, "armor": 1, "roam": 5.0,
			"leash": 22.0, "pursuit": 60.0, "arena": 13.0, "den": 20.0, "keep": 3.0, "tall": 3.6, "girth": 0.9,
			"figure": "troll_clochers",
			"sleep": {"how": "lying", "range": 14.0, "sneak": 2.5, "rise": 1.8},
			"drops": [["weapon", "bell_club", 0, 1.0], ["potion", "", 2, 1.0], ["food", "", 3, 1.0]]},
	# Un boss en plusieurs versions : mêmes attaques communes (« moves ») et même force, chacune
	# avec ses attaques à elle (« own ») et son butin. Laquelle attend sur l'île : lair_plan.gd.
	"sorcerer": {"name": "le porteur de menhirs", "temper": "hunter", "boss": true,
			"fallen": "Le porteur de menhirs est tombé !",
			"moves": MAGE_MOVES, "own": ["menhir_fall", "menhir_ring", "menhir_crush", "menhir_roll",
					"menhir_roll2", "menhir_rows", "rune_wells", "rune_flood"],
			"hp": 330.0, "pace": 0.68, "notice": 28.0, "roam": 5.0,
			"leash": 22.0, "pursuit": 60.0, "arena": 13.0, "den": 18.0, "keep": 9.0, "tall": 2.4, "girth": 0.2,
			"figure": "sorcerer",
			"sleep": {"how": "vanished", "range": 12.0, "sneak": 12.0, "rise": 2.0},
			"drops": [["weapon", "menhir_hammer", 0, 1.0], ["potion", "", 2, 1.0]]},
	"sorcerer_raven": {"name": "le sorcier-corbeau", "temper": "hunter", "boss": true,
			"fallen": "Le sorcier-corbeau est tombé !",
			"moves": MAGE_MOVES, "own": ["raven_dive", "raven_dive2", "raven_storm", "raven_feathers",
					"raven_drain", "raven_wisps", "raven_eclipse"],
			"hp": 330.0, "pace": 0.68, "notice": 28.0, "roam": 5.0,
			"leash": 22.0, "pursuit": 60.0, "arena": 13.0, "den": 18.0, "keep": 9.0, "tall": 2.4, "girth": 0.2,
			"figure": "raven",
			"sleep": {"how": "vanished", "range": 12.0, "sneak": 12.0, "rise": 2.0},
			"drops": [["weapon", "leech_blade", 0, 1.0], ["potion", "", 2, 1.0]]},
	"cursed_knight": {"name": "le Gisant", "temper": "hunter", "boss": true,
			"fallen": "Le Gisant est retombé !",
			"moves": KNIGHT_MOVES, "own": ["tomb_slab", "tomb_shards", "tomb_shards2", "tomb_rays", "tomb_rows",
					"tomb_light"],
			"hp": 420.0, "pace": 0.78, "notice": 28.0, "armor": 2, "roam": 6.0,
			"leash": 23.0, "pursuit": 60.0, "arena": 15.0, "den": 20.0, "keep": 2.5, "tall": 2.6, "girth": 0.45,
			"figure": "knight",
			"sleep": {"how": "buried", "range": 13.0, "sneak": 13.0, "rise": 2.6},
			"drops": [["shield", "", 3, 1.0], ["armor", "", 3, 1.0], ["potion", "", 1, 1.0]]},
	"knight_thorns": {"name": "le chevalier aux ronces", "temper": "hunter", "boss": true,
			"fallen": "Le chevalier aux ronces est tombé !",
			"moves": KNIGHT_MOVES, "own": ["thorn_snare", "thorn_hedge", "thorn_garden", "thorn_whip",
					"thorn_bloom", "thorn_bloom2"],
			"hp": 420.0, "pace": 0.78, "notice": 28.0, "armor": 2, "roam": 6.0,
			"leash": 23.0, "pursuit": 60.0, "arena": 15.0, "den": 20.0, "keep": 2.5, "tall": 2.6, "girth": 0.45,
			"figure": "thorns",
			"sleep": {"how": "buried", "range": 13.0, "sneak": 13.0, "rise": 2.6},
			"drops": [["weapon", "thorn_sword", 0, 1.0], ["armor", "", 3, 1.0], ["potion", "", 1, 1.0]]},
	"knight_swords": {"name": "l'armure aux neuf épées", "temper": "hunter", "boss": true,
			"fallen": "L'armure aux neuf épées s'est effondrée !",
			"moves": KNIGHT_MOVES, "own": ["nine_fall", "nine_fan", "nine_wheel", "nine_vanish", "nine_backstab",
					"nine_grid", "nine_fire"],
			"hp": 420.0, "pace": 0.78, "notice": 28.0, "armor": 2, "roam": 6.0,
			"leash": 23.0, "pursuit": 60.0, "arena": 15.0, "den": 20.0, "keep": 2.5, "tall": 2.6, "girth": 0.45,
			"figure": "swords",
			"sleep": {"how": "buried", "range": 13.0, "sneak": 13.0, "rise": 2.6},
			"drops": [["weapon", "ninth_blade", 0, 1.0], ["armor", "", 3, 1.0], ["potion", "", 1, 1.0]]},

	# L'idole de la météorite (game/meteor.gd) : elle n'existe qu'une fois la météorite tombée.
	# roams : sans repaire, son « chez-lui » le suit ; hunt : il marche vers qui est aussi
	# près. monster : les gardes l'attaquent (et lui les frappe).
	"magma_golem": {"name": "l'idole d'obsidienne", "temper": "hunter", "boss": true,
			"fallen": "L'idole d'obsidienne s'est brisée !", "monster": true, "roams": true, "summoned": true,
			"moves": ["magma_fist", "magma_sweep", "magma_backhand", "magma_stomp", "magma_shockwave",
					"magma_charge", "magma_leap", "magma_boulder", "magma_eruption", "magma_fissure",
					"magma_fan", "magma_breath", "magma_burst",
					"magma_ripples", "magma_spiral", "magma_chain", "magma_ringfire",
					"magma_rampart", "magma_hammer", "magma_geysers"],
			"own": ["glass_rows", "glass_mane", "glass_mane2", "glass_tears", "glass_whorl", "glass_flood"],
			"hp": 650.0, "pace": 0.8, "think": 2, "turn": 8.0, "notice": 60.0, "armor": 1, "roam": 6.0,
			"leash": 60.0, "pursuit": 60.0, "hunt": 140.0, "arena": 30.0, "keep": 3.2, "tall": 4.4,
			"girth": 1.0, "reset": 90.0, "figure": "magma",
			"drops": [["weapon", "obsidian_axe", 0, 1.0], ["armor", "", 3, 1.0], ["potion", "", 3, 1.0],
					["food", "", 3, 1.0]]},

	# Le Dragon de brume, boss caché (world/dragon_catalog.gd) : il n'existe qu'une fois son
	# œuf brisé (game/dragon_quest.gd). view : sa vue à part (creatures_view.gd). din : faux,
	# les bots n'accourent pas à son combat. summoned : aucun au début de la partie. wingspan : pour l'affichage.
	"mist_dragon": {"name": "le Vieux Roi des glaces", "temper": "hunter", "boss": true, "view": "dragon", "din": false,
			"summoned": true, "fallen": "Le Vieux Roi des glaces est tombé !",
			"moves": DRAGON_MOVES, "own": ["king_harpoons", "king_ridges", "king_frost", "king_crystals", "king_roar"],
			"hp": 820.0, "pace": 0.9, "think": 2, "turn": 5.0, "notice": 40.0, "armor": 2, "roam": 0.0,
			"leash": 34.0, "pursuit": 70.0, "arena": 17.0, "den": 40.0, "keep": 5.0, "tall": 4.4, "girth": 1.7,
			"reset": 40.0, "fierce": true, "still": true,
			"drops": [["weapon", "frost_blade", 0, 1.0], ["potion", "", 2, 1.0], ["armor", "", 3, 1.0]]},
	"aurora_dragon": {"name": "le Dragon des aurores", "temper": "hunter", "boss": true, "view": "dragon", "din": false,
			"summoned": true, "fallen": "Le Dragon des aurores est tombé !",
			"moves": DRAGON_MOVES, "own": ["aurora_curtains", "aurora_stars", "aurora_whorl", "aurora_trail", "aurora_night"],
			"hp": 820.0, "pace": 0.9, "think": 2, "turn": 5.0, "notice": 40.0, "armor": 2, "roam": 0.0,
			"leash": 34.0, "pursuit": 70.0, "arena": 17.0, "den": 40.0, "keep": 5.0, "tall": 4.4, "girth": 1.7,
			"reset": 40.0, "fierce": true, "still": true,
			"drops": [["weapon", "aurora_spear", 0, 1.0], ["potion", "", 2, 1.0], ["armor", "", 3, 1.0]]},
	"hill_dragon": {"name": "le Dormeur sous la colline", "temper": "hunter", "boss": true, "view": "dragon", "din": false,
			"summoned": true, "fallen": "Le Dormeur sous la colline est tombé !",
			"moves": DRAGON_MOVES, "own": ["hill_rocks", "hill_pines", "hill_stones", "hill_crush", "hill_roots", "hill_bury"],
			"hp": 820.0, "pace": 0.9, "think": 2, "turn": 5.0, "notice": 40.0, "armor": 2, "roam": 0.0,
			"leash": 34.0, "pursuit": 70.0, "arena": 17.0, "den": 40.0, "keep": 5.0, "tall": 4.4, "girth": 1.7,
			"reset": 40.0, "fierce": true, "still": true,
			"drops": [["shield", "", 4, 1.0], ["potion", "", 2, 1.0], ["armor", "", 3, 1.0]]},

	# Le convoi (convoy.gd) : sa charrette et ses gardes, en plus, le temps de l'événement.
	"cart": {"name": "la charrette du convoi", "temper": "tame", "convoy": true, "driven": true,
			"cart": true, "hp": 320.0, "pace": 1.0, "notice": 0.0, "roam": 0.0, "leash": 0.0,
			"tall": 1.6, "girth": 0.8, "drops": []},
	"convoy_guard": {"name": "un garde du convoi", "temper": "escort", "resident": true,
			"convoy": true, "escort": true, "hp": 85.0, "pace": 1.0, "notice": 26.0, "weapon": "spear",
			"armor": 1, "strength": 0.6, "grace": 0.5, "block": 0.25, "roam": 0.0, "leash": 40.0,
			"drops": [["weapon", "spear", 0, 0.7], ["armor", "", 2, 0.5], ["bandage", "", 1, 0.5]],
			"look": {"tunic": Color(0.16, 0.34, 0.24), "hat": "kettle"}},

	"lord": {"name": "le seigneur du château", "temper": "hunter", "resident": true, "boss": true,
			"fallen": "Le seigneur du château est tombé !",
			"moves": ["lord_slash", "lord_backslash", "lord_finisher", "lord_leap", "lord_charge", "lord_quake",
					"lord_thrust", "lord_spin", "lord_crown", "lord_flank", "lord_backflank", "lord_cross",
					"lord_swords", "lord_rift", "lord_feint",
					"lord_waltz", "lord_tides", "lord_decree", "lord_gallery",
					"lord_checkmate", "lord_march", "lord_banish"],
			"hp": 420.0, "pace": 1.02, "notice": 60.0, "weapon": "lordblade", "armor": 2,
			"strength": 0.9, "roam": 0.0, "leash": 120.0, "pursuit": 60.0, "arena": 30.0,
			"keep": 2.4, "domain": 18.0, "still": true, "reset": 8.0, "fierce": true,
			"entry": 3.0, "heal_after": 1.5, "heal": 0.12,
			"sleep": {"how": "seated", "range": 35.0, "sneak": 12.0, "rise": 1.4, "seat": Vector2(0, -16.2)},
			"tall": 2.3, "girth": 0.3,
			"drops": [["weapon", "lordblade", 0, 1.0], ["armor", "", 3, 1.0], ["shield", "", 2, 1.0],
					["potion", "", 2, 1.0]],
			"look": {"tunic": Color(0.55, 0.05, 0.08), "hat": "lord", "cape": Color(0.34, 0.02, 0.05),
					"scale": 1.25}},
	"castle_guard": {"name": "un garde du château", "temper": "hunter", "resident": true,
			"hp": 60.0, "pace": 0.95, "notice": 12.0, "weapon": "sword", "armor": 1,
			"strength": 0.45, "grace": 0.7, "swing": {"cooldown": 1.5}, "block": 0.15, "roam": 0.0, "leash": 120.0,
			"domain": 18.0, "still": true, "reset": 8.0, "defers": "lord",
			"entry": 3.0, "heal_after": 1.5, "heal": 0.12,
			"drops": [["bandage", "", 2, 0.8], ["potion", "", 1, 0.35], ["armor", "", 2, 0.4]],
			"look": {"tunic": Color(0.55, 0.05, 0.08), "hat": "greathelm"}},
}

## La garnison, dans la salle du trône dès le début (sa porte est close) : chaque ligne,
## sorte et place (m) par rapport au centre ; le trône et la porte se font face sur z.
## press_radius : quand la brume finale se resserre à ce rayon, même les bots mal armés entrent
## dans la salle. yield_radius : à ce rayon la garnison se retirerait ; 0 : jamais, le seigneur
## reste jusqu'au bout.
const CASTLE := {
	"crew": [["lord", Vector2(0, -12)], ["castle_guard", Vector2(-10, -7)],
			["castle_guard", Vector2(10, -7)]],
	"announce": "Le seigneur attend dans la salle du trône. Y entrer n'est pas obligé.",
	"press_radius": 40.0,
	"yield_radius": 0.0,
	"yield_announce": "La brume gagne le trône : le seigneur et sa garde se retirent.",
}

## Animaux : nombre de groupes sur l'île, taille d'un groupe, et bande de distance au
## rivage (0 : plage, 1 : centre ; la côte finit à 0,27 et l'arrière-pays à 0,55).
const WILDLIFE: Array[Dictionary] = [
	{"kind": "rabbit", "groups": 16, "size": [1, 3], "from": 0.04, "to": 0.40},
	{"kind": "deer", "groups": 9, "size": [2, 3], "from": 0.08, "to": 0.48},
	{"kind": "boar", "groups": 12, "size": [1, 2], "from": 0.27, "to": 0.60},
	{"kind": "wolf", "groups": 7, "size": [2, 3], "from": 0.50, "to": 1.0},
	{"kind": "bear", "groups": 7, "size": [1, 1], "from": 0.58, "to": 1.0},
	{"kind": "pony", "groups": 9, "size": [1, 2], "from": 0.04, "to": 0.27},
	{"kind": "horse", "groups": 6, "size": [1, 2], "from": 0.27, "to": 0.55},
	{"kind": "courser", "groups": 3, "size": [1, 1], "from": 0.55, "to": 1.0},
	{"kind": "warhorse", "groups": 3, "size": [1, 1], "from": 0.55, "to": 1.0},
	{"kind": "fox", "groups": 9, "size": [1, 2], "from": 0.05, "to": 0.32, "late": true},
]
const DANGEROUS: Array[String] = ["defend", "hunter"] ## caractères tenus loin des départs
const WILD_VILLAGE_GAP := 25.0   ## écart entre un animal et un village
const WILD_SPAWN_GAP := 60.0     ## écart entre une bête dangereuse et un départ

## Habitants d'un village, selon son niveau (1 : côte, 3 : près du château).
const VILLAGERS := {
	1: {"pauper": 2, "farmer": 3, "pedlar": 1},
	2: {"farmer": 2, "pauper": 1, "militia": 3, "pedlar": 1},
	3: {"merchant": 3, "soldier": 5},
}
## Les nouveaux venus : chaque village reçoit, en plus de ses habitants paisibles,
## (« factor » - 1) fois autant de gens ordinaires (ni gardes, ni marchands, qui doubleraient
## les étals et leur butin), pris dans la liste de son niveau, à tour de rôle. Le musicien
## (« plays ») reste seul. Les gardes ne changent pas.
const CIVILIANS := {"factor": 2.0}
const NEWCOMERS := {
	1: ["farmer", "pauper", "villager"],
	2: ["farmer", "villager", "pauper"],
	3: ["burgher", "burgher", "villager"],
}

## Gardes armés à distance : « share » des gardes d'un lieu (au moins un, sans en ajouter)
## porte l'arme « weapon ». Clé : niveau du village, ou « castle » pour la garnison.
const ARCHERS := {
	2: {"weapon": "bow", "share": 0.34},
	3: {"weapon": "crossbow", "share": 0.4},
}
## Ce que change chaque arme à distance (de Rules.WEAPONS). « stats » remplace des valeurs
## de KINDS : strength (part des dégâts), swing (élan et délai entre deux tirs, s), grace,
## block. range : distance d'où il tire ; draw : secondes de bande ; spread : imprécision
## (degrés) ; lead : part du déplacement de la cible qu'il devance ; drop : chance de
## laisser l'arme.
const RANGED := {
	"bow": {"range": 26.0, "draw": 0.9, "spread": 3.0, "lead": 0.6, "drop": 0.7,
			"stats": {"strength": 0.55, "swing": {"cooldown": 2.8}, "grace": 0.8, "block": 0.0}},
	"crossbow": {"range": 30.0, "draw": 0.0, "spread": 2.5, "lead": 0.6, "drop": 0.7,
			"stats": {"strength": 0.5, "swing": {"windup": 0.6, "cooldown": 4.0}, "grace": 0.8,
					"block": 0.0}},
}
const INDOORS := 0.4            ## part des habitants paisibles qui se tiennent chez eux

const NIGHT_NOTICE := 0.7       ## de nuit, les chasseurs remarquent d'autant plus loin
const SNEAK_NOTICE := 0.55      ## part de `notice` contre qui marche au lieu de courir
const HELP_RADIUS := 32.0       ## les semblables à cette distance viennent en renfort

## Crimes : ce qu'il faut pour être vu, et par qui.
const WITNESS_SIGHT := 16.0     ## vol vu par un habitant à cette distance
const ASSAULT_SIGHT := 28.0     ## coup porté à un habitant
const WITNESS_ANGLE := 100.0    ## demi-angle de vue, en degrés
const WITNESS_NEAR := 3.0       ## plus près, il remarque même de dos

## Durée de l'avis de recherche, en secondes, après le dernier crime vu.
const WANTED_SECONDS := 90.0

## Hors-la-loi : les gardes le cherchent, même sans le voir, et le suivent plus loin.
const MONSTER_SIGHT := 45.0  ## un garde attaque un monstre aussi près
const ALARM_RADIUS := 90.0      ## au moment du crime, les gardes à cette distance accourent
const SEEK_RADIUS := 60.0       ## ensuite, un garde part à sa recherche dès cette distance
const SEEK_LEASH := 2.0         ## facteur de `leash` pendant cette recherche

## La laisse des gardes de village (leash.gd). beyond : mètres au-delà du bord du village
## où ils abandonnent la poursuite et cessent de tirer ; slack : il faut revenir d'autant
## en deçà pour qu'ils reprennent (pas d'aller-retour au bord) ; contact : qui les frappe
## de si près reçoit une riposte même au-delà, sans qu'ils avancent.
const VILLAGE_LEASH := {"beyond": 40.0, "slack": 8.0, "contact": 2.5}


static func is_resident(kind: String) -> bool:
	return KINDS[kind].get("resident", false)


## Toutes les attaques d'un boss : les communes, puis les siennes. stats : sa ligne de KINDS.
static func moves_of(stats: Dictionary) -> Array:
	return stats.get("moves", []) + stats.get("own", [])


## Les armes qu'on ne prend qu'à un boss : elles ne traînent nulle part ailleurs.
static func boss_weapons() -> Array[String]:
	var out: Array[String] = []
	for kind: String in KINDS:
		if KINDS[kind].has("moves"):
			for drop: Array in KINDS[kind].drops:
				if drop[0] == "weapon" and not drop[1] in out:
					out.append(drop[1])
	return out


## « Un loup » : pour commencer une phrase.
static func title(kind: String) -> String:
	var text := Language.t(KINDS[kind].name)
	return text.substr(0, 1).to_upper() + text.substr(1)
