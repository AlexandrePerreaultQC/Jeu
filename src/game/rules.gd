extends RefCounted
## Règles chiffrées de la partie. Aucun état.
## Ce que le joueur peut changer sans toucher au code : match_settings.gd.

const MatchSettings := preload("res://src/game/match_settings.gd")

const TICK := 0.05            ## secondes par tic
const SLEEP_TICKS := 4        ## un combattant endormi avance un tic sur 4
const WAKE_RADIUS := 200.0
const SNAPSHOT_TICKS := 2
const SEE_FIGHTERS := 250.0
## Caméra en partie en réseau : player.gd la borne, visibility.gd envoie ce qu'elle voit.
const ONLINE_CAMERA_DISTANCE := 6.0 ## m : recul au plus (hors ligne : 16 m à la molette)
const ONLINE_CAMERA_CEILING := 7.5  ## m au-dessus des pieds (ou de la selle), au plus
const SEE_LOOT := 120.0
const SEE_CREATURES := 130.0

const FIGHTERS := 50
const MAX_HP := 100.0
const TRUCE := 15.0
const WALK_SPEED := 4.2
const RUN_SPEED := 7.5
const PICKUP_RANGE := 2.5
const PICK_NEAREST := 0       ## les numéros d'objets commencent à 1
const MAX_BANDAGES := 5
## Objets de soin, rangés dans le sac (« food » : butin des villages et viande des bêtes). « heal » : PV rendus à la fin de l'utilisation,
## qui dure « seconds » ; « stack » : nombre maximal de cette sorte. L'ordre donne les
## touches 3, 4, 5. Une nouvelle sorte : une entrée ici, sa forme dans loot_view.gd,
## son poids dans « supplies » de LOOT et sa touche dans player.gd.
const CONSUMABLES := {
	"bandage": {"name": "Bandage", "heal": 40.0, "seconds": 3.0, "stack": MAX_BANDAGES},
	"food": {"name": "Nourriture", "heal": 20.0, "seconds": 2.0, "stack": 5},
	"potion": {"name": "Potion", "heal": 80.0, "seconds": 4.0, "stack": 2},
}
const BAG_SIZE := 6            ## objets de soin au total dans le sac, sans notion de poids
## Pendant un soin on marche. Avoir avancé de HEAL_BREAK mètres de plus que ne le
## permet la marche (marge de HEAL_PACE comprise) l'annule.
const HEAL_PACE := 1.15
const HEAL_BREAK := 1.5
const MAX_ARROWS := 40
const WEAPON_ARROWS := 12
const ARROW_BUNDLE := 10
const ARMOR_FACTOR: Array[float] = [1.0, 0.8, 0.65, 0.5]
## Bottes : niveaux 1 à 3, comme les armures (0 : pieds nus). BOOT_PACE : facteur de la
## marche et de la course à pied seulement (ni roulade, ni nage, ni selle). Les meilleures
## restent nettement sous le plus lent des chevaux (creature_catalog.gd « ride »). Le dernier
## facteur dépasse MatchSim.CLAIM_SLACK : sans bottes, cette vitesse-là est refusée.
const BOOT_NAMES: Array[String] = ["", "Bottes de cuir", "Bottes ferrées", "Bottes de messager"]
const BOOT_PACE: Array[float] = [1.0, 1.06, 1.12, 1.18]
const MELEE_HEIGHT := 2.0
const SHOT_HEIGHT := 1.4
const ARROW_HIT_RADIUS := 0.6
## Visée à l'arc et à l'arbalète (humains).
const AIM_SPEED := 2.6         ## m/s en visant
const HIP_SPREAD := 2.0        ## écart maximal, en degrés, d'un tir en marchant sans viser
## Flèches et carreaux : ils tombent. La visée est réglée (« zéro ») à ARROW_ZERO
## mètres : la ligne de départ est relevée d'au plus ARROW_ZERO_MAX degrés, si bien
## qu'une flèche peu bandée, lente, tombe plus court.
const ARROW_GRAVITY := 9.8
const ARROW_ZERO := 10.0
const ARROW_ZERO_MAX := 2.0
## Arme à bander : celle qui porte une entrée « draw » dans WEAPONS. Puissance nulle
## sous DRAW_MIN, pleine à DRAW_FULL secondes. Les chiffres de l'arme valent à pleine
## puissance, ceux de « draw » (BOW_WEAK pour l'arc) à puissance nulle.
const DRAW_MIN := 0.2
const DRAW_FULL := 1.0
const DRAW_SPEED := 3.0        ## m/s au plus, arc bandé
const DRAW_UPKEEP := 6.0       ## endurance par seconde au-delà de la pleine puissance
const BOW_WEAK := {"damage": 10.0, "speed": 25.0, "range": 35.0}
## Part de la vitesse gardée selon l'angle entre la marche et la visée.
const SIDE_FACTOR := 0.85
const BACK_FACTOR := 0.6
const PACE_CONE := 0.7          ## cosinus de 45 degrés : « devant » et « en arrière »

## Discrétion : accroupi (touche C) et cachettes (buissons, hautes herbes).
const CROUCH_SPEED := 1.9      ## m/s au plus, accroupi (sous HIDE_SPEED : on reste caché)
const CROUCH_DROP := 0.4       ## mètres dont le corps et la tête descendent
const CROUCH_SIGHT := 0.7      ## à découvert : part de la portée de vue des bots et des créatures
const CROUCH_WITNESS := 0.5    ## part des distances auxquelles un témoin remarque un voleur
const HIDE_SPEED := WALK_SPEED * 0.5 ## plus vite, le feuillage remue et trahit
const HIDE_AGAIN := 3.0        ## secondes sans coup donné ni reçu avant d'être de nouveau caché

## Coup à la tête : facteurs de dégâts et zone, en mètres depuis les pieds et l'axe.
const HEAD_ARROW := 1.75
const HEAD_MELEE := 1.4
const HEAD_LOW := 1.5
const HEAD_HIGH := 1.95
const HEAD_RADIUS := 0.35      ## flèches : distance horizontale à l'axe du corps

const MIN_SEPARATION := 0.8   ## écart horizontal minimal entre deux combattants vivants
const BOT_VS_HUMAN := 0.6     ## part des dégâts d'un bot qui atteint un humain
const HUMAN_GRACE := 1.0      ## secondes au moins avant le premier coup d'un bot sur un humain

const MAX_STAMINA := 100.0
const STAMINA_DELAY := 0.8
const STAMINA_REGEN := 25.0
## Courir coûte (20 s de course à plein) ; rien ne revient pendant la course. À zéro
## on marche jusqu'à RUN_REARM. Ni les bêtes ni les habitants ne sont concernés.
const RUN_DRAIN := 5.0          ## endurance par seconde de course
const RUN_REARM := 25.0
## Blessé, on ralentit : progressivement sous HURT_BELOW PV, jusqu'à HURT_SLOWEST
## fois la vitesse à 0 PV (marche, course et gestes ; pas la roulade ni la nage).
const HURT_BELOW := 75.0
const HURT_SLOWEST := 0.85
const RECOVERY := 0.2          ## après l'impact
## Attaque chargée (mêlée) : tenir l'attaque lève l'arme, relâcher frappe.
## raise : part de l'élan passée à armer (là se décide la charge) ; grace : tenue sans
## effet ; full : tenue pour la pleine charge ; hold : au-delà, le coup part seul ;
## damage et cost : facteurs à pleine charge ; upkeep : endurance par seconde ensuite ;
## lag : secondes tolérées avant que le serveur impose speed à un humain (latence) ;
## speed : marche au plus ; broken_by : dégâts reçus d'un coup qui annulent la charge.
const CHARGE := {"raise": 0.7, "grace": 0.1, "full": 1.0, "hold": 3.0, "damage": 1.5,
		"cost": 1.8, "upkeep": 6.0, "speed": 3.0, "broken_by": 15.0, "lag": 0.5}
const SWAP_SECONDS := 0.3
const ROLL_COST := 25.0
const ROLL_SECONDS := 0.45
const ROLL_SAFE := 0.3
const ROLL_SPEED := 9.0
const ROLL_BUFFER := 0.25
const GUARD_ANGLE := 60.0      ## demi-angle en degrés
const GUARD_SPEED := 3.0
const PARRY_WINDOW := 0.12
const PARRY_REST := 0.5
const PARRY_GAIN := 15.0
const PARRY_STAGGER := 0.8
const BREAK_STAGGER := 1.0
const STAGGER_SPEED := 2.0
const GUARD_UPKEEP := 4.0       ## endurance par seconde de garde tenue
const GUARD_REARM := 20.0       ## après une garde tombée : endurance avant de la relever
const STAGGER_REST := 1.5       ## après une garde brisée, pas d'autre vacillement
const ARROW_SHIELD_DRAIN := 2.0 ## flèche ou carreau arrêté par un bouclier
const ENGAGED_SECONDS := 3.0
const ENGAGE_RADIUS := 6.0
## Indice : niveau du bouclier ; 0 = arme seule (« leak » vient alors de l'arme).
const SHIELD_NAMES: Array[String] = ["", "Bouclier de bois", "Bouclier de fer", "Écu maudit",
		"Pavois de la colline"]
const SHIELD_LEAK: Array[float] = [1.0, 0.2, 0.1, 0.03, 0.02]
const SHIELD_DRAIN: Array[float] = [1.0, 0.7, 0.5, 0.35, 0.28]

const GATE_SURVIVORS := 10
const MAX_PLAYERS_GATE := 50  ## partie pleine, pour laquelle valent les deux seuils de survivants
const GATE_TIME := 1200.0
## Annonce anticipée de l'ouverture : à ce temps avant GATE_TIME, ou à ce nombre de vivants.
const GATE_WARNING_SECONDS := 60.0
const GATE_WARNING_SURVIVORS := 13

## Objets de base, et objets de base en bois (ceux qu'on trouve dans les scieries) :
## [sorte d'objet, objet, quantité ou niveau], comme le butin.
const BASIC_ITEMS := [["weapon", "dagger", 0], ["weapon", "axe", 0], ["food", "", 1],
		["bandage", "", 1], ["arrows", "", ARROW_BUNDLE]]
const WOOD_ITEMS := [["weapon", "bow", WEAPON_ARROWS], ["weapon", "spear", 0], ["weapon", "axe", 0],
		["shield", "", 1], ["arrows", "", ARROW_BUNDLE]]

## angle : demi-angle en degrés ; speed > 0 : arme de tir. hands : mains prises ;
## windup : élan (s) ; cost : endurance ; crush : poids sur la garde ; leak : part des
## dégâts qui passe quand on garde avec cette arme seule.
## Fiche d'une arme de joueur : value : valeur pour les bots ; tier : rang du butin (halo) ;
## middle : centre de la maille sur son axe Z (pour la porter au dos) ; blade : portée
## pointe en bas ; thin_x : maille mince selon X ; breaker : les bots frappent la garde avec.
## Effets d'un coup qui blesse, pour une arme ou une attaque de boss : leech : PV rendus à celui
## qui frappe ; chill : secondes pendant lesquelles la victime est ralentie (CHILL_PACE) ;
## bleed : PV perdus ensuite en saignant (wounds.gd) ; pierce : part de l'armure que le coup
## ignore, de 0 à 1. techniques : ses propres bonus à la place de ceux de techniques.gd.
const WEAPONS := {
	"fists": {"name": "Poings", "damage": 8.0, "range": 1.6, "cooldown": 0.6, "angle": 50.0, "speed": 0.0,
			"strike": "punch", "hands": 1, "windup": 0.15, "cost": 6.0, "crush": 0.5, "leak": 0.8},
	"dagger": {"name": "Dague", "damage": 18.0, "range": 1.8, "cooldown": 0.5, "angle": 50.0, "speed": 0.0,
			"strike": "thrust", "hands": 1, "windup": 0.15, "cost": 8.0, "crush": 0.6, "leak": 0.65,
			"value": 1.0, "tier": 0, "middle": -0.2, "blade": true},
	"axe": {"name": "Hache", "damage": 34.0, "range": 2.2, "cooldown": 1.0, "angle": 50.0, "speed": 0.0,
			"strike": "chop", "hands": 1, "windup": 0.4, "cost": 22.0, "crush": 1.6, "leak": 0.5,
			"value": 3.0, "tier": 1, "middle": -0.35, "thin_x": true, "breaker": true},
	"sword": {"name": "Épée", "damage": 28.0, "range": 2.4, "cooldown": 0.75, "angle": 50.0, "speed": 0.0,
			"strike": "slash", "hands": 1, "windup": 0.25, "cost": 14.0, "crush": 1.0, "leak": 0.4,
			"value": 4.0, "tier": 2, "middle": -0.43, "blade": true},
	# Peu de portée, mais elle écrase les gardes : la réponse aux boucliers.
	"mace": {"name": "Masse d'armes", "damage": 30.0, "range": 2.0, "cooldown": 0.95, "angle": 50.0, "speed": 0.0,
			"strike": "chop", "hands": 1, "windup": 0.35, "cost": 18.0, "crush": 2.1, "leak": 0.45,
			"value": 3.6, "tier": 2, "middle": -0.4, "breaker": true},
	# Lourdes, à deux mains : pas de bouclier, mais de quoi briser une garde ou tenir à distance.
	"warhammer": {"name": "Marteau de guerre", "damage": 46.0, "range": 2.4, "cooldown": 1.4, "angle": 50.0, "speed": 0.0,
			"strike": "chop", "hands": 2, "windup": 0.55, "cost": 24.0, "crush": 2.9, "leak": 0.45,
			"value": 3.9, "tier": 2, "middle": -0.35, "thin_x": true, "breaker": true},
	"halberd": {"name": "Hallebarde", "damage": 34.0, "range": 3.0, "cooldown": 1.15, "angle": 60.0, "speed": 0.0,
			"strike": "chop", "hands": 2, "windup": 0.4, "cost": 19.0, "crush": 1.4, "leak": 0.45,
			"value": 3.7, "tier": 2, "middle": -0.6, "thin_x": true},
	# Vif et peu coûteux, mauvais contre les gardes. Ne se trouve que sur les épaves des naufrageurs.
	"cutlass": {"name": "Sabre d'abordage", "damage": 22.0, "range": 2.1, "cooldown": 0.55, "angle": 55.0, "speed": 0.0,
			"strike": "slash", "hands": 1, "windup": 0.18, "cost": 10.0, "crush": 0.6, "leak": 0.45,
			"value": 3.4, "tier": 2, "middle": -0.33, "blade": true},
	"spear": {"name": "Lance", "damage": 26.0, "range": 3.2, "cooldown": 0.9, "angle": 25.0, "speed": 0.0,
			"strike": "thrust", "hands": 2, "windup": 0.25, "cost": 14.0, "crush": 0.9, "leak": 0.45,
			"value": 3.2, "tier": 1, "middle": -0.6},
	"bow": {"name": "Arc", "damage": 30.0, "range": 70.0, "cooldown": 1.2, "angle": 0.0, "speed": 45.0,
			"hands": 2, "windup": 0.0, "cost": 10.0, "crush": 0.8, "leak": 1.0,
			"value": 3.0, "tier": 1, "middle": 0.0, "thin_x": true,
			"draw": BOW_WEAK},
	"crossbow": {"name": "Arbalète", "damage": 55.0, "range": 90.0, "cooldown": 2.6, "angle": 0.0, "speed": 60.0,
			"hands": 2, "windup": 0.0, "cost": 6.0, "crush": 1.2, "leak": 1.0,
			"value": 4.0, "tier": 3, "middle": 0.0},
	# Arme du seigneur du château : la meilleure de mêlée, qu'il laisse en mourant. Lui la
	# manie bien plus lentement (« swing » dans creature_catalog.gd).
	"lordblade": {"name": "Lame du seigneur", "damage": 42.0, "range": 2.8, "cooldown": 0.8, "angle": 70.0,
			"speed": 0.0, "strike": "slash", "hands": 1, "windup": 0.3, "cost": 16.0, "crush": 1.5, "leak": 0.45,
			"value": 4.5, "tier": 3, "middle": -0.6, "blade": true},
	# Équipement unique des mini-boss (creature_catalog.gd « drops »).
	"troll_club": {"name": "Massue du troll", "damage": 40.0, "range": 2.6, "cooldown": 1.25, "angle": 60.0,
			"speed": 0.0, "strike": "chop", "hands": 2, "windup": 0.5, "cost": 24.0, "crush": 2.6, "leak": 0.45,
			"value": 4.3, "tier": 3, "middle": -0.6, "breaker": true},
	"wreck_club": {"name": "Massue d'épave", "damage": 40.0, "range": 2.6, "cooldown": 1.25, "angle": 60.0,
			"speed": 0.0, "strike": "chop", "hands": 2, "windup": 0.5, "cost": 24.0, "crush": 2.6, "leak": 0.45,
			"value": 4.3, "tier": 3, "middle": -0.6, "breaker": true},
	"bell_club": {"name": "Massue au clocher", "damage": 40.0, "range": 2.6, "cooldown": 1.25, "angle": 60.0,
			"speed": 0.0, "strike": "chop", "hands": 2, "windup": 0.5, "cost": 24.0, "crush": 2.6, "leak": 0.45,
			"value": 4.3, "tier": 3, "middle": -0.6, "breaker": true},
	"leech_blade": {"name": "Lame-sangsue", "damage": 23.0, "range": 2.3, "cooldown": 0.7, "angle": 50.0,
			"speed": 0.0, "strike": "slash", "hands": 1, "windup": 0.25, "cost": 13.0, "crush": 0.8, "leak": 0.45,
			"value": 4.4, "tier": 3, "middle": -0.4, "blade": true, "leech": 6.0},
	"frost_blade": {"name": "Lame de givre", "damage": 33.0, "range": 2.6, "cooldown": 0.75, "angle": 55.0,
			"speed": 0.0, "strike": "slash", "hands": 1, "windup": 0.25, "cost": 14.0, "crush": 1.2, "leak": 0.4,
			"value": 4.6, "tier": 3, "middle": -0.5, "blade": true, "chill": 2.5},
	# Le plus lourd des coups, et le plus lent : aucune garde n'y tient longtemps.
	"menhir_hammer": {"name": "Marteau-menhir", "damage": 52.0, "range": 2.5, "cooldown": 1.55, "angle": 55.0,
			"speed": 0.0, "strike": "chop", "hands": 2, "windup": 0.65, "cost": 28.0, "crush": 3.6, "leak": 0.45,
			"value": 4.3, "tier": 3, "middle": -0.55, "breaker": true},
	"thorn_sword": {"name": "Épée aux ronces", "damage": 25.0, "range": 2.4, "cooldown": 0.75, "angle": 55.0,
			"speed": 0.0, "strike": "slash", "hands": 1, "windup": 0.25, "cost": 14.0, "crush": 0.9, "leak": 0.42,
			"value": 4.4, "tier": 3, "middle": -0.45, "blade": true, "bleed": 12.0},
	# L'arme de la trahison : légère, terrible dans le dos.
	"ninth_blade": {"name": "Neuvième lame", "damage": 25.0, "range": 2.4, "cooldown": 0.65, "angle": 50.0,
			"speed": 0.0, "strike": "slash", "hands": 1, "windup": 0.2, "cost": 12.0, "crush": 0.8, "leak": 0.45,
			"value": 4.5, "tier": 3, "middle": -0.45, "blade": true, "techniques": {"back": 1.7}},
	"obsidian_axe": {"name": "Hache d'obsidienne", "damage": 36.0, "range": 2.4, "cooldown": 1.0, "angle": 55.0,
			"speed": 0.0, "strike": "chop", "hands": 1, "windup": 0.4, "cost": 20.0, "crush": 1.7, "leak": 0.48,
			"value": 4.5, "tier": 3, "middle": -0.4, "thin_x": true, "breaker": true, "pierce": 0.6},
	# La plus longue des armes de main.
	"aurora_spear": {"name": "Lance des aurores", "damage": 30.0, "range": 3.6, "cooldown": 0.9, "angle": 26.0,
			"speed": 0.0, "strike": "thrust", "hands": 2, "windup": 0.25, "cost": 14.0, "crush": 1.1, "leak": 0.42,
			"value": 4.5, "tier": 3, "middle": -0.65},
	# « instrument » : se porte, se jette et se ramasse comme une arme, mais ne frappe, ne
	# garde et ne pare rien ; le clic gauche joue un air (music.gd). « plays » : son
	# répertoire dans tunes.gd. Qui décide si un combattant est armé doit l'écarter avec
	# is_instrument().
	"lute": {"name": "Luth", "damage": 0.0, "range": 0.0, "cooldown": 0.4, "angle": 0.0, "speed": 0.0,
			"hands": 2, "windup": 0.0, "cost": 0.0, "crush": 0.0, "leak": 1.0,
			"value": 0.0, "tier": 2, "middle": -0.3, "instrument": true,
			"plays": "traveller"},
	# « tool » : un objet qui se tient dans une case d'arme sans frapper ni garder.
	# « scope » : attaque ou garde tenue, on regarde à travers ; « fov » : champ de vision
	# (degrés, plus petit grossit plus). Qui décide si l'on est armé : is_weaponless().
	"spyglass": {"name": "Longue-vue", "damage": 0.0, "range": 0.0, "cooldown": 0.4, "angle": 0.0, "speed": 0.0,
			"hands": 1, "windup": 0.0, "cost": 0.0, "crush": 0.0, "leak": 1.0,
			"value": 0.0, "tier": 2, "middle": -0.12, "tool": true, "scope": {"fov": 14.0}},
	# Armes naturelles des animaux.
	"tusks": {"name": "Défenses", "damage": 18.0, "range": 1.9, "cooldown": 1.5, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.35, "cost": 12.0, "crush": 1.2, "leak": 1.0},
	"fangs": {"name": "Crocs", "damage": 11.0, "range": 1.8, "cooldown": 1.0, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.3, "cost": 8.0, "crush": 0.7, "leak": 1.0},
	"claws": {"name": "Griffes", "damage": 32.0, "range": 2.2, "cooldown": 1.7, "angle": 60.0, "speed": 0.0,
			"hands": 1, "windup": 0.55, "cost": 16.0, "crush": 1.7, "leak": 1.0},
}

## Attaques des mini-boss (creatures/boss_catalog.gd) : ce ne sont pas des armes, on ne les
## tient pas. crush : ce qu'elles coûtent au bouclier ; unblockable : à esquiver.
const ATTACKS := {
	# Pouvoir des autels (src/powers) ; « speed » : un bouclier l'arrête, pas une arme.
	"fireball": {"name": "Boule de feu", "damage": 40.0, "speed": 24.0, "crush": 1.5},
	"lord_slash": {"name": "Lame du seigneur", "damage": 22.0, "speed": 0.0, "crush": 1.0},
	"lord_finisher": {"name": "Coup de grâce du seigneur", "damage": 30.0, "speed": 0.0, "crush": 1.6},
	"lord_leap": {"name": "Bond du seigneur", "damage": 38.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"lord_charge": {"name": "Charge du seigneur", "damage": 34.0, "speed": 0.0, "crush": 2.0},
	"lord_quake": {"name": "Fracas du seigneur", "damage": 36.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"troll_slam": {"name": "Écrasement du troll", "damage": 30.0, "speed": 0.0, "crush": 2.5, "unblockable": true},
	"troll_sweep": {"name": "Revers du troll", "damage": 20.0, "speed": 0.0, "crush": 1.6},
	"troll_stomp": {"name": "Piétinement du troll", "damage": 24.0, "speed": 0.0, "crush": 1.8, "unblockable": true},
	"troll_charge": {"name": "Charge du troll", "damage": 32.0, "speed": 0.0, "crush": 2.2},
	"troll_roots": {"name": "Racines du troll", "damage": 28.0, "speed": 0.0, "crush": 1.6, "unblockable": true},
	"troll_spores": {"name": "Spores du troll", "damage": 22.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"wreck_anchor": {"name": "Ancre du troll", "damage": 32.0, "speed": 0.0, "crush": 2.2},
	"wreck_tide": {"name": "Marée des épaves", "damage": 40.0, "speed": 0.0, "crush": 1.5, "unblockable": true},
	"bell_toll": {"name": "Glas du troll", "damage": 28.0, "speed": 0.0, "crush": 1.8, "unblockable": true},
	"bell_wax": {"name": "Cire brûlante", "damage": 26.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"comet": {"name": "Comète du sorcier", "damage": 44.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"hail": {"name": "Grêle du sorcier", "damage": 24.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 2.0},
	"cursed_blade": {"name": "Lames maudites", "damage": 30.0, "speed": 0.0, "crush": 1.2},
	"dragon_wings": {"name": "Rafale d'ailes", "damage": 30.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"troll_rock": {"name": "Rocher du troll", "damage": 24.0, "speed": 0.0, "crush": 1.5, "unblockable": true},
	"ember": {"name": "Pluie de braises", "damage": 30.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"nova": {"name": "Onde du sorcier", "damage": 42.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"arcane": {"name": "Trait du sorcier", "damage": 28.0, "speed": 0.0, "crush": 1.0},
	"charge": {"name": "Charge du chevalier", "damage": 45.0, "speed": 0.0, "crush": 2.2},
	"whirl": {"name": "Tourbillon du chevalier", "damage": 32.0, "speed": 0.0, "crush": 1.5},
	"cleave": {"name": "Taille du chevalier", "damage": 36.0, "speed": 0.0, "crush": 1.4},
	"javelin": {"name": "Javelot du chevalier", "damage": 30.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"frost_breath": {"name": "Souffle de brume glacée", "damage": 34.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 4.0},
	"frost_shard": {"name": "Pluie de givre", "damage": 22.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 2.5},
	"dragon_bite": {"name": "Morsure du dragon", "damage": 38.0, "speed": 0.0, "crush": 2.0},
	"dragon_tail": {"name": "Queue du dragon", "damage": 28.0, "speed": 0.0, "crush": 2.2},
	"dragon_slam": {"name": "Atterrissage du dragon", "damage": 40.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"meteor": {"name": "Météorite", "damage": 1000.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"magma_fist": {"name": "Poing de l'idole", "damage": 34.0, "speed": 0.0, "crush": 2.2, "unblockable": true},
	"magma_sweep": {"name": "Revers de l'idole", "damage": 26.0, "speed": 0.0, "crush": 2.0},
	"magma_charge": {"name": "Charge de l'idole", "damage": 34.0, "speed": 0.0, "crush": 2.4},
	"magma_quake": {"name": "Séisme de l'idole", "damage": 28.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"magma_rock": {"name": "Roche en fusion", "damage": 30.0, "speed": 0.0, "crush": 1.5, "unblockable": true},
	"magma_fire": {"name": "Lave de l'idole", "damage": 26.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"dragon_pounce": {"name": "Bond du dragon", "damage": 36.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	# --- Attaques propres à une seule version d'un boss -----------------------
	# Un saignement (wounds.gd) : ce n'est pas un coup, rien ne le pare. « melee » : la plaie d'une
	# arme de main, comptée comme elle (stats.gd).
	"bleeding": {"name": "Saignement", "damage": 0.0, "speed": 0.0, "crush": 0.0, "unblockable": true, "melee": true},
	# Porteur de menhirs.
	"menhir": {"name": "Menhir du sorcier", "damage": 40.0, "speed": 0.0, "crush": 2.4, "unblockable": true},
	"standing_stones": {"name": "Pierres levées", "damage": 26.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"rune_well": {"name": "Puits de runes", "damage": 25.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"runes": {"name": "Marée des runes", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Sorcier-corbeau.
	"ravens": {"name": "Nuée de corbeaux", "damage": 26.0, "speed": 0.0, "crush": 1.0},
	"raven_dive": {"name": "Vol du corbeau", "damage": 30.0, "speed": 0.0, "crush": 1.8},
	"feathers": {"name": "Plumes tranchantes", "damage": 26.0, "speed": 0.0, "crush": 0.9},
	"life_drain": {"name": "Vole-vie", "damage": 26.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "leech": 16.0},
	"wisps": {"name": "Feux follets", "damage": 22.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"eclipse": {"name": "Éclipse", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Le Gisant.
	"tombstone": {"name": "Pierre tombale", "damage": 44.0, "speed": 0.0, "crush": 2.4, "unblockable": true},
	"glass": {"name": "Éclats de vitrail", "damage": 28.0, "speed": 0.0, "crush": 1.1},
	"glass_ray": {"name": "Rais du vitrail", "damage": 26.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"tombs": {"name": "Rangées de tombes", "damage": 30.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"stained_light": {"name": "Lumière du vitrail", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Chevalier aux ronces.
	"brambles": {"name": "Ronces", "damage": 22.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 2.0},
	"thorn_whip": {"name": "Fouet de ronces", "damage": 24.0, "speed": 0.0, "crush": 1.2, "bleed": 6.0},
	"ember_rose": {"name": "Rose de braise", "damage": 30.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Armure aux neuf épées.
	"nine_blades": {"name": "Les neuf lames", "damage": 30.0, "speed": 0.0, "crush": 1.2},
	"betrayal": {"name": "Trahison", "damage": 40.0, "speed": 0.0, "crush": 1.6},
	"cold_fire": {"name": "Feu froid", "damage": 24.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 2.0},
	# Idole d'obsidienne.
	"obsidian": {"name": "Lames d'obsidienne", "damage": 32.0, "speed": 0.0, "crush": 1.4},
	"lava_tears": {"name": "Larmes de lave", "damage": 24.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"lava_tide": {"name": "Marée de lave", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Vieux Roi des glaces.
	"harpoons": {"name": "Harpons du vieux roi", "damage": 36.0, "speed": 0.0, "crush": 1.6, "unblockable": true},
	"ice_ridge": {"name": "Crêtes de glace", "damage": 30.0, "speed": 0.0, "crush": 1.2, "unblockable": true, "chill": 2.5},
	"frozen_ground": {"name": "Sol gelé", "damage": 20.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 3.0},
	"old_roar": {"name": "Rugissement du vieux roi", "damage": 44.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Dragon des aurores.
	"aurora": {"name": "Rideau d'aurore", "damage": 32.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"stars": {"name": "Constellation", "damage": 30.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	"polar_night": {"name": "Nuit polaire", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
	# Dormeur sous la colline.
	"landslide": {"name": "Éboulis", "damage": 32.0, "speed": 0.0, "crush": 1.8, "unblockable": true},
	"falling_pine": {"name": "Pin abattu", "damage": 36.0, "speed": 0.0, "crush": 2.0, "unblockable": true},
	"rune_stone": {"name": "Pierre gravée", "damage": 28.0, "speed": 0.0, "crush": 1.4, "unblockable": true},
	"roots": {"name": "Racines", "damage": 22.0, "speed": 0.0, "crush": 1.0, "unblockable": true, "chill": 2.5},
	"burial": {"name": "Ensevelissement", "damage": 46.0, "speed": 0.0, "crush": 1.0, "unblockable": true},
}
## Le saut de tous (le « bond du renard ») : « height » (m) sous le rempart du château (11 m) ;
## en mouvement, il porte à « speed » (m/s) pendant toute sa durée. Sans le souffle pour le
## payer (« cost »), un joueur ne fait qu'un petit saut (player.gd). Un humain qui avait ce souffle il y a moins de
## « late » secondes saute quand même, une fois : son écran ne savait pas encore qu'il venait de le dépenser.
const JUMP := {"height": 2.5, "speed": 9.0, "cost": 15.0, "gravity": 18.0, "lag": 0.4,
		"again": 0.5, "slack": 10.0, "late": 0.8}

## L'eau freine qui y marche, roule ou chevauche : rien jusqu'à « from » (m d'eau au-dessus des
## pieds), puis de plus en plus jusqu'à « pace » (facteur de vitesse) à « full » et au-delà.
## La nage a ses propres vitesses (player.gd).
const WADE := {"from": 0.15, "full": 1.25, "pace": 0.5}

const CHILL_PACE := 0.55 ## gelé (« chill » d'une arme ou d'une attaque) : facteur de vitesse

## Clés : -1 près d'un départ, 1 à 3 niveau du village, 4 salle du trône.
## « supplies » : poids de chaque objet de soin quand le tirage donne un soin.
## « count » : objets posés au sol ; les coffres en ajoutent (chests.gd).
const LOOT := {
	-1: {"count": 1, "weapons": ["dagger", "axe"], "armor": [], "shield": [], "boots": [], "supplies": {}},
	1: {"count": 5, "weapons": ["dagger", "axe", "spear", "bow"], "armor": [1], "shield": [1], "boots": [1],
			"supplies": {"food": 0.6, "bandage": 0.4}},
	2: {"count": 7, "weapons": ["axe", "sword", "mace", "spear", "halberd", "bow", "spyglass"], "armor": [1, 2], "shield": [1], "boots": [1, 2],
			"supplies": {"food": 0.35, "bandage": 0.55, "potion": 0.1}},
	3: {"count": 10, "weapons": ["sword", "mace", "warhammer", "halberd", "spear", "bow", "crossbow", "spyglass"], "armor": [2, 3], "shield": [1, 2], "boots": [2, 3],
			"supplies": {"food": 0.1, "bandage": 0.6, "potion": 0.3}},
	4: {"count": 16, "weapons": ["sword", "crossbow"], "armor": [3], "shield": [2], "boots": [3],
			"supplies": {"bandage": 0.5, "potion": 0.5}},
}
const LOOT_CHANCES := {"weapon": 0.33, "armor": 0.16, "shield": 0.11, "boots": 0.09, "supply": 0.20,
		"arrows": 0.11}

## [fin en secondes, rayon au début, rayon à la fin, dégâts par seconde]
const MIST: Array[Array] = [
	[180.0, 1000.0, 1000.0, 1.0], [360.0, 1000.0, 800.0, 1.0],
	[480.0, 800.0, 800.0, 2.0], [660.0, 800.0, 550.0, 2.0],
	[780.0, 550.0, 550.0, 3.0], [960.0, 550.0, 320.0, 4.0],
	[1050.0, 320.0, 320.0, 5.0], [1200.0, 320.0, 150.0, 6.0],
]
## Même format, compté depuis l'ouverture ; le premier rayon est le rayon courant. La
## première phase s'allonge, et les suivantes attendent d'autant, pour que le bord de la
## brume n'y dépasse jamais FINALE_SPEED m/s, nettement sous la marche (WALK_SPEED).
const FINALE_SPEED := 3.0
const FINALE: Array[Array] = [
	[180.0, -1.0, 60.0, 8.0], [240.0, 60.0, 60.0, 10.0], [360.0, 60.0, 0.0, 12.0],
]


# --- Modes de jeu (docs/duo.md) ----------------------------------------------

## Un mode : « name » au choix sur l'écran de départ, « short » dans la salle d'attente,
## « team_size » êtres par équipe, « left » le compteur affiché en partie, « team » le nom
## d'une équipe. « compact » : rangé sur une même ligne au menu. « uniform » : toute
## l'équipe porte la tenue de son premier membre. L'ordre des entrées (les compacts en
## dernier) donne les touches 1, 2…
const MODES := {
	"solo": {"name": "Solo", "short": "Solo", "team_size": 1, "left": "Survivants", "team": "combattant",
			"finder": true},
	"duo": {"name": "Duo avec un allié", "short": "Duo", "team_size": 2, "left": "Duos restants",
			"team": "duo", "finder": true},
	"trio": {"name": "Équipes de 3", "short": "Par 3", "team_size": 3, "left": "Équipes restantes",
			"team": "trio", "compact": true, "uniform": true, "finder": true},
	"quad": {"name": "Équipes de 4", "short": "Par 4", "team_size": 4, "left": "Équipes restantes",
			"team": "quatuor", "compact": true, "uniform": true, "finder": true},
	"six": {"name": "Équipes de 6", "short": "Par 6", "team_size": 6, "left": "Équipes restantes",
			"team": "sextuor", "compact": true, "uniform": true, "finder": true},
	"eight": {"name": "Équipes de 8", "short": "Par 8", "team_size": 8, "left": "Équipes restantes",
			"team": "octuor", "compact": true, "uniform": true, "finder": true},
}
## « finder » : proposé par la recherche de parties en ligne.
const DEFAULT_MODE := "solo"
const ALLY_COLOR := Color(1.0, 0.36, 0.74) ## rose vif, lisible sur l'herbe, le sable et le ciel


## Ce qui a porté un coup : une arme, ou l'attaque d'un boss.
static func cause(key: String) -> Dictionary:
	return WEAPONS[key] if WEAPONS.has(key) else ATTACKS.get(key, {})


## Part des dégâts qui traverse l'armure de ce niveau, pour ce qui a porté le coup.
static func through_armor(armor: int, key: String) -> float:
	return lerpf(ARMOR_FACTOR[armor], 1.0, float(cause(key).get("pierce", 0.0)))


## Équipe d'un combattant : les numéros se suivent (1 et 2 ensemble en duo).
static func team_of(id: int, team_size: int) -> int:
	@warning_ignore("integer_division")
	return (id - 1) / team_size


## Objet assez près pour être ramassé.
static func in_reach(pos: Vector3, item_pos: Vector3) -> bool:
	return Vector2(item_pos.x - pos.x, item_pos.z - pos.z).length() <= PICKUP_RANGE \
			and absf(item_pos.y - pos.y) < MELEE_HEIGHT


## Viser un objet le désigne : « angle » (degrés) autour de la visée, vu jusqu'à « show » m, visé
## à « up » m au-dessus de sa place.
const AIM_PICK := {"angle": 9.0, "show": 8.0, "up": 0.6}
## Deux objets posés ne se couvrent pas : écart voulu (m) et nombre d'anneaux essayés autour.
## « over » : hauteur du trait qui vérifie qu'aucun mur ne sépare les deux places ; « step » : écart de
## niveau du sol toléré ; « level » : au-delà, un objet est à un autre étage.
const LOOT_SPREAD := {"gap": 0.7, "rings": 3, "around": 8, "over": 0.4, "step": 0.3, "level": 1.0}


## L'objet que vise l'œil (« eye », « forward »), à portée de vue du combattant ({} s'il n'y en a pas).
static func aimed_item(items: Array, eye: Vector3, forward: Vector3, pos: Vector3) -> Dictionary:
	var found := {}
	var best := deg_to_rad(AIM_PICK.angle)
	for item: Dictionary in items:
		if Vector2(item.pos.x - pos.x, item.pos.z - pos.z).length() > float(AIM_PICK.show) \
				or absf(item.pos.y - pos.y) >= MELEE_HEIGHT:
			continue
		var off := forward.angle_to(item.pos + Vector3.UP * float(AIM_PICK.up) - eye)
		if off < best:
			best = off
			found = item
	return found


## L'objet visé que la touche prendra : à portée et utile, sinon {} (la touche prend alors le plus
## proche). Sert à la touche comme à l'étiquette, pour qu'elles disent la même chose.
static func aimed_pickup(items: Array, eye: Vector3, forward: Vector3, pos: Vector3, me: Dictionary) -> Dictionary:
	var item := aimed_item(items, eye, forward, pos)
	if item.is_empty() or not in_reach(pos, item.pos) or not wants(item, me.armor, me.get("supplies", {}),
			me.arrows, me.get("shield", 0), me.get("boots", 0)):
		return {}
	return item


## Bouclier qui sert avec cette arme : aucun avec une arme à deux mains.
static func usable_shield(weapon: String, shield: int) -> int:
	return shield if WEAPONS[weapon].hands == 1 else 0


## L'arc et l'arbalète ne gardent pas. Le bouclier ne change rien à la réponse,
## toutes les autres armes pouvant garder seules.
static func can_guard(weapon: String, _shield: int) -> bool:
	return WEAPONS[weapon].speed == 0.0 and not is_weaponless(weapon)


static func is_instrument(weapon: String) -> bool:
	return WEAPONS.get(weapon, {}).get("instrument", false)


## Tenu en main sans être une arme : instrument ou outil.
static func is_weaponless(weapon: String) -> bool:
	return _weaponless.has(weapon)


## Demandé plusieurs fois par combattant et par tic : trié une fois, puis seulement lu.
static var _weaponless := _sort_weaponless()


static func _sort_weaponless() -> Dictionary:
	var found := {}
	for weapon: String in WEAPONS:
		if is_instrument(weapon) or WEAPONS[weapon].get("tool", false):
			found[weapon] = true
	return found


## Ce qu'on voit à travers l'objet tenu ; vide si ce n'est pas une lunette.
static func scope(weapon: String) -> Dictionary:
	return WEAPONS.get(weapon, {}).get("scope", {})


## Une musique jouée s'entend jusque-là (m), dehors ; les bots, eux, la remarquent d'un peu
## moins loin et vont voir.
const MUSIC_RANGE := 85.0
const MUSIC_BOT_HEARING := 60.0


## La plus lente des vitesses qui s'appliquent (serveur, bots et joueur).
static func move_speed(run: bool, healing: bool, guarding: bool, swinging: bool,
		staggered: bool, aiming := false, drawing := false, crouched := false,
		hp := MAX_HP, boots := 0) -> float:
	var walk := walk_speed(boots)
	var speed := RUN_SPEED * boot_pace(boots) if run else walk
	if healing or swinging:
		speed = minf(speed, walk)
	if guarding:
		speed = minf(speed, GUARD_SPEED)
	if drawing:
		speed = minf(speed, DRAW_SPEED)
	if crouched:
		speed = minf(speed, CROUCH_SPEED)
	if aiming:
		speed = minf(speed, AIM_SPEED)
	if staggered:
		speed = minf(speed, STAGGER_SPEED)
	return speed * hurt_pace(hp)


static func boot_pace(boots: int) -> float:
	return BOOT_PACE[clampi(boots, 0, BOOT_PACE.size() - 1)]


## Marche à pied avec ces bottes, sans autre ralenti.
static func walk_speed(boots: int) -> float:
	return WALK_SPEED * boot_pace(boots)


## Part de la vitesse gardée par un blessé.
static func hurt_pace(hp: float) -> float:
	return lerpf(HURT_SLOWEST, 1.0, clampf(hp / HURT_BELOW, 0.0, 1.0))


## Reculer est plus lent qu'avancer : facteur de vitesse d'une marche vers « move »
## quand on regarde vers « look ». 1 devant (45 degrés), SIDE_FACTOR de côté,
## BACK_FACTOR en arrière (dès 135 degrés).
static func pace_factor(move: Vector3, look: Vector3) -> float:
	var a := Vector2(move.x, move.z)
	var b := Vector2(look.x, look.z)
	if a.length_squared() < 0.000001 or b.length_squared() < 0.000001:
		return 1.0
	var dot := a.normalized().dot(b.normalized())
	if dot >= 0.0:
		return lerpf(SIDE_FACTOR, 1.0, minf(dot / PACE_CONE, 1.0))
	return lerpf(SIDE_FACTOR, BACK_FACTOR, minf(-dot / PACE_CONE, 1.0))


## Puissance (0 à 1) d'un arc bandé depuis « draw » secondes.
## Puissance d'une charge tenue depuis « held » secondes, de 0 à 1.
static func charge_power(held: float) -> float:
	return clampf((held - CHARGE.grace) / (CHARGE.full - CHARGE.grace), 0.0, 1.0)


## Seule la mêlée se charge.
static func can_charge(weapon: String) -> bool:
	return WEAPONS.has(weapon) and WEAPONS[weapon].speed == 0.0 and not is_weaponless(weapon)


static func draw_power(draw: float) -> float:
	return clampf((draw - DRAW_MIN) / (DRAW_FULL - DRAW_MIN), 0.0, 1.0)


## Corde tirée à l'écran (0 à 1) : elle recule dès le clic, avant que la puissance ne monte.
static func draw_shown(draw: float) -> float:
	return clampf(draw / DRAW_FULL, 0.0, 1.0)


## Cette arme se bande-t-elle avant de tirer ?
static func can_draw(weapon: String) -> bool:
	return WEAPONS.get(weapon, {}).has("draw")


## {damage, speed, range} d'un tir ; « power » ne compte que pour une arme à bander.
static func shot(weapon: String, power := 1.0) -> Dictionary:
	var full: Dictionary = WEAPONS[weapon]
	var out := {}
	var weak: Dictionary = full.get("draw", {})
	for key: String in ["damage", "speed", "range"]:
		out[key] = lerpf(weak[key], full[key], power) if weak.has(key) else full[key]
	return out


static func zero_angle(speed: float) -> float:
	return minf(0.5 * asin(minf(ARROW_GRAVITY * ARROW_ZERO / (speed * speed), 1.0)),
			deg_to_rad(ARROW_ZERO_MAX))


## Direction de départ d'une flèche pour une ligne de visée.
static func zeroed(aim: Vector3, speed: float) -> Vector3:
	var side := aim.cross(Vector3.UP)
	if side.length_squared() < 0.000001:
		return aim
	var level := Vector2(aim.x, aim.z).length()
	return aim.rotated(side.normalized(), zero_angle(speed) * level).normalized()


## L'inverse, à très peu près : la ligne de visée pour une direction de départ voulue.
static func unzeroed(dir: Vector3, speed: float) -> Vector3:
	var side := dir.cross(Vector3.UP)
	if side.length_squared() < 0.000001:
		return dir
	var level := Vector2(dir.x, dir.z).length()
	return dir.rotated(side.normalized(), -zero_angle(speed) * level).normalized()


## Position d'une flèche « t » secondes après son départ.
static func arrow_point(from: Vector3, dir: Vector3, speed: float, t: float) -> Vector3:
	return from + dir * speed * t + Vector3.DOWN * (0.5 * ARROW_GRAVITY * t * t)


## Hauteur de départ (radians) qui atteint un point à « dist » mètres et « up » mètres
## plus haut ; 45 degrés s'il est hors de portée.
static func launch_pitch(dist: float, up: float, speed: float) -> float:
	if dist < 0.01:
		return PI * 0.5 * signf(up)
	var v := speed * speed
	var g := ARROW_GRAVITY
	var disc := v * v - g * (g * dist * dist + 2.0 * up * v)
	if disc < 0.0:
		return PI * 0.25
	return atan((v - sqrt(disc)) / (g * dist))


## Valeur d'une arme pour les bots ; 0 sans arme.
static func weapon_value(weapon: String) -> float:
	return WEAPONS.get(weapon, {}).get("value", 0.0)


## Le clic droit vise (au lieu de garder) avec une arme de tir.
static func can_aim(weapon: String) -> bool:
	return WEAPONS[weapon].speed > 0.0


## « drop » : de combien la tête de la cible est descendue (accroupie).
static func is_head(height: float, drop := 0.0) -> bool:
	return height + drop >= HEAD_LOW and height + drop <= HEAD_HIGH


## Nombre d'objets dans le sac (sorte -> quantité).
static func bag_count(supplies: Dictionary) -> int:
	var total := 0
	for count: int in supplies.values():
		total += count
	return total


## Combien d'objets de cette sorte le sac peut encore prendre.
static func bag_room(supplies: Dictionary, kind: String) -> int:
	return maxi(mini(int(CONSUMABLES[kind].stack) - int(supplies.get(kind, 0)),
			BAG_SIZE - bag_count(supplies)), 0)


## Un bot ne prend pas en passant un soin à moins de ça d'un coéquipier humain.
const GATHER_LEAVE := 6.0


## Le soin moins bon qu'on lâche pour faire place à « kind » quand le sac est plein : celui
## qui rend le moins de PV ; "" s'il n'y en a pas de moins bon (ou si « kind » est au maximum).
static func swap_out(supplies: Dictionary, kind: String) -> String:
	if bag_count(supplies) < BAG_SIZE or int(supplies.get(kind, 0)) >= int(CONSUMABLES[kind].stack):
		return ""
	var found := ""
	var worst: float = CONSUMABLES[kind].heal
	for other: String in CONSUMABLES:
		if int(supplies.get(other, 0)) > 0 and float(CONSUMABLES[other].heal) < worst:
			found = other
			worst = CONSUMABLES[other].heal
	return found


## Soin choisi sans préciser (touche H, bots) : le plus petit qui comble les PV
## manquants, à défaut le plus fort ; "" si le sac est vide.
static func best_supply(supplies: Dictionary, missing: float) -> String:
	var found := ""
	var best := 0.0
	for kind: String in CONSUMABLES:
		if int(supplies.get(kind, 0)) <= 0:
			continue
		var heal: float = CONSUMABLES[kind].heal
		if found == "" or (heal >= missing and (best < missing or heal < best)) \
				or (best < missing and heal > best):
			found = kind
			best = heal
	return found


## Objet utile à qui porte cette armure, ce sac, ces flèches et ce bouclier.
static func wants(item: Dictionary, armor: int, supplies: Dictionary, arrows: int,
		shield := 0, boots := 0) -> bool:
	if CONSUMABLES.has(item.kind):
		return bag_room(supplies, item.kind) > 0 or swap_out(supplies, item.kind) != ""
	match item.kind:
		"armor":
			return item.amount > armor
		"shield":
			return item.amount > shield
		"boots":
			return item.amount > boots
		"arrows":
			return arrows < MAX_ARROWS
		"wings": # ramassées en passant seulement (match_sim.gd)
			return false
	return true


## L'objet que prend la touche E : le plus proche des objets utiles à portée ({} s'il
## n'y en a pas). Sert au serveur comme à l'affichage.
static func nearest_pickup(pos: Vector3, items: Array, armor: int, supplies: Dictionary,
		arrows: int, shield := 0, boots := 0) -> Dictionary:
	var found := {}
	var best := INF
	for item: Dictionary in items:
		var dist: float = pos.distance_squared_to(item.pos)
		if dist < best and in_reach(pos, item.pos) and wants(item, armor, supplies, arrows, shield, boots):
			best = dist
			found = item
	return found


## Survivants qui font ouvrir le château, en proportion du nombre de joueurs au départ
## (10 sur 50) : une petite partie ne commence pas portes ouvertes. 0 : seul le temps compte.
static func gate_survivors(settings := {}) -> int:
	return mini(GATE_SURVIVORS, int(int(settings.get("players", MAX_PLAYERS_GATE)) * GATE_SURVIVORS / MAX_PLAYERS_GATE))


## État de la brume. gate_time : instant de l'ouverture, ou -1 si les portes sont fermées.
## Rend {radius, next_radius, left, shrinking, damage} ; left = secondes avant la phase suivante.
## Instant où le château s'ouvre, faute de survivants peu nombreux avant.
static func gate_after(settings := {}) -> float:
	return mist_time(GATE_TIME, settings)


## Un instant de la table MIST, avec le délai et la durée choisis pour la partie.
static func mist_time(base: float, settings: Dictionary) -> float:
	var first: float = MIST[0][0]
	return MatchSettings.value(settings, "mist_delay") \
			+ (base - first) * MatchSettings.factor(settings, "mist_pace")


static func mist_at(time: float, gate_time: float, settings := {}) -> Dictionary:
	var hurt := MatchSettings.factor(settings, "mist_damage")
	var size := MatchSettings.factor(settings, "map_size")
	var table := MIST
	var t := time
	var first := 0.0
	if gate_time >= 0.0:
		table = FINALE
		t = time - gate_time
		first = mist_at(gate_time, -1.0, settings).radius
	var stretch := 0.0
	if gate_time >= 0.0:
		stretch = maxf((first - float(FINALE[0][2])) / FINALE_SPEED - float(FINALE[0][0]), 0.0)
	var start := 0.0
	# Avant les portes, rayons à la taille de la carte ; ensuite, ils entourent le donjon.
	var scale := size if gate_time < 0.0 else 1.0
	for phase in table:
		var from: float = phase[1] * scale if phase[1] >= 0.0 else first
		var to: float = phase[2] * scale
		var end: float = mist_time(phase[0], settings) if gate_time < 0.0 else phase[0] + stretch
		if t < end:
			return {"radius": lerpf(from, to, (t - start) / (end - start)),
					"next_radius": to, "left": end - t,
					"shrinking": from != to, "damage": phase[3] * hurt}
		start = end
	var last: Array = table[-1]
	return {"radius": last[2] * scale, "next_radius": last[2] * scale, "left": 0.0,
			"shrinking": false, "damage": last[3] * hurt}


static func wade_pace(depth: float) -> float:
	return lerpf(1.0, float(WADE.pace),
			clampf((depth - float(WADE.from)) / (float(WADE.full) - float(WADE.from)), 0.0, 1.0))


static func jump_up() -> float:
	return sqrt(2.0 * float(JUMP.gravity) * float(JUMP.height))


## Durée d'un saut à plat.
static func jump_seconds() -> float:
	return 2.0 * jump_up() / float(JUMP.gravity)
