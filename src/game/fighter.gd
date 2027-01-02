extends RefCounted
## État d'un combattant sur le serveur. Seul MatchSim le modifie, sauf `intent`.

const Rules := preload("res://src/game/rules.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Fighter := preload("res://src/game/fighter.gd")

class Intent extends RefCounted:
	var move_dir := Vector3.ZERO   ## horizontal, longueur <= 1
	var run := false
	var hold := false               ## attaque encore tenue : charge un coup de mêlée
	var aim := Vector3.FORWARD     ## direction de frappe ou de tir, normalisée
	var attack := false            ## maintenu
	var block := false             ## maintenu
	var crouch := false           ## maintenu : veut être accroupi
	var lower := false             ## geste unique : abaisser l'arc sans tirer (bots)
	var roll := false              ## geste unique
	var roll_dir := Vector3.ZERO
	var jump := false              ## geste unique : grand saut
	var jump_dir := Vector3.ZERO    ## ZERO : sur place
	var power := false             ## geste unique : utiliser le pouvoir
	var power_dir := Vector3.ZERO
	# Gestes uniques : MatchSim les remet à -1 ou false après usage.
	var pickup := -1               ## numéro d'objet, ou Rules.PICK_NEAREST
	var slot := -1                 ## 0 ou 1 : arme à prendre en main
	var heal := false
	var heal_item := ""            ## sorte de soin voulue, "" : la mieux adaptée
	var trade := -1                ## échange voulu avec le marchand voisin
	var trade_with := 0            ## numéro de ce marchand
	var mount := false             ## monter à cheval ou en descendre
	var drop := -1                 ## 0, 1 : arme à jeter ; 2 et plus : objet du sac
	var open := -1                 ## numéro du coffre à ouvrir
	# Humains seulement : position proposée par le client.
	var glide := false             ## ailes ouvertes, selon le jeu du joueur
	var has_claim := false
	var claim := Vector3.ZERO
	var trail: Array = []          ## [position, visée] reçues avant « claim » depuis le dernier tic

var id := 0                        ## 1 à 50
var human := false
var team := -1                     ## -1 : sans équipe (animaux, habitants)
var alive := true
var awake := false                 ## un humain vivant est à moins de WAKE_RADIUS
var pos := Vector3.ZERO            ## pieds
var speed := 0.0
var heading := 0.0                 ## rotation Y, l'avant est -Z
var hp := 100.0
var armor := 0
var boots := 0                ## niveau des bottes (Rules.BOOT_PACE)
var weapons: Array[String] = ["", ""]
var active_slot := 0
var arrows := 0
var supplies := {}                 ## sac : sorte de Rules.CONSUMABLES -> quantité
var left_behind := {}              ## numéros des soins qu'il a lâchés : pas repris tout seul
var bandages: int:
	get:
		return supplies.get("bandage", 0)
	set(value):
		supplies["bandage"] = value
var cooldown := 0.0
var draw := -1.0                   ## secondes depuis qu'on bande l'arc, -1 sinon
var heal_left := 0.0               ## > 0 pendant un soin
var heal_item := ""                ## objet en cours d'utilisation
var heal_drift := 0.0              ## mètres faits plus vite que la marche pendant le soin
var kills := 0
var souls := 0                     ## jetons d'âmes portés (revive_rules.gd)
var tally := {}                   ## compteurs de la partie (stats.gd)
var rank := 0                      ## 0 tant que la partie continue pour lui
var last_hurt_by := 0              ## 0 : personne ou la brume
var last_hurt_time := -1000.0
var killed_by := 0                 ## qui l'a abattu (0 : la brume, ou encore debout)
var intent := Intent.new()
# Combat (docs/combat.md, § 3).
var shield := 0
var stamina := 100.0
var stamina_wait := 0.0
var winded := false                ## à bout de souffle : on marche (Rules.RUN_REARM)
var running := false               ## court à ce tic : l'endurance descend
var swing := ""                    ## arme du coup en élan, "" sinon
var swing_from := Vector3.INF      ## où il était au début de cet élan
var tempo := {}                    ## coups propres au porteur : windup, cooldown, move (pas)
var windup_left := 0.0
var held := false                  ## l'attaque est tenue sans interruption depuis le départ
var charge := -1.0                 ## secondes de charge (élan suspendu), -1 sinon
var swing_power := 0.0             ## puissance du coup lancé, de 0 à 1
var swing_rush := false            ## coup lancé en pleine course (techniques.gd)
var riposte_until := -1.0          ## après une parade, jusqu'à cet instant
var chain := 0                     ## coups passés d'affilée sur « chain_id »
var chain_id := 0
var chain_until := -1.0
var recover_left := 0.0            ## reprise ou échange
var stagger_left := 0.0
var roll_left := 0.0
var roll_dir := Vector3.ZERO
var roll_wait := 0.0               ## roulade demandée, encore valable
var dashing := false               ## la roulade en cours est un Dash
# Pouvoir des autels de brume (src/powers).
var power := ""                    ## clé de PowerRules.POWERS, "" : aucun
var glide := false               ## ailes de brume (glide_rules.gd), en plus du pouvoir
var power_cd := 0.0
var sprint_left := 0.0
var sprint_grace := 0.0            ## vitesse tolérée encore un peu (latence)
var cast_left := 0.0               ## incantation en cours
var channel := -1.0                ## secondes de prière restantes, -1 sinon
var channel_altar := -1
var channel_from := Vector3.ZERO
var leap_left := 0.0               ## grand saut en cours (Rules.JUMP)
var leap_dir := Vector3.ZERO
var leap_base := 0.0               ## sol sous le saut (bots)
var guard := false                 ## garde réellement levée
var block_age := -1.0              ## depuis l'appui ; -1 bouton relâché
var block_rest := 1.0              ## durée du dernier relâchement
var parry_ready := false
## Garde tombée à bout d'endurance ou brisée : 1 = bouton à relâcher, 2 = nouvel
## appui attendu avec assez d'endurance, 0 = libre.
var guard_lock := 0
var chill_until := 0.0             ## gelé jusqu'à cet instant : ralenti (Rules.CHILL_PACE)
var bleeding := {}                 ## saignement en cours (wounds.gd), {} sinon
var steady_until := 0.0            ## pas de vacillement avant cet instant
var stowed_cooldown := 0.0         ## délai de l'ensemble rangé
var engaged_until := -1.0
var wanted := false                ## vu en plein crime : tous les gardes le cherchent
var wanted_until := INF            ## instant où ils l'oublient, repoussé par tout nouveau crime
# Corps : propre à chaque sorte de créature, le même pour tous les combattants.
var kind := ""                     ## "" : un combattant ; sinon une clé de creature_catalog.gd
var climbs := true  ## peut monter aux escaliers (à pied seulement)
var pace := 1.0                    ## facteur de vitesse
var strength := 1.0                ## facteur des dégâts (créatures seulement)
var girth := 0.0                   ## rayon en plus
var tall := 1.8
var upright := true                ## a une tête à hauteur d'homme
# À cheval (riding.gd).
var mount: Fighter = null          ## sa monture
var rider := 0                     ## pour une monture : numéro du cavalier
var aboard: Fighter = null         ## la charrette dont il est le passager
var mate := 0                      ## pour une charrette : numéro de son passager
var lift := 0.0                    ## hauteur gagnée en selle
var aiming := false                ## humain qui vise (bouton de garde, arme de tir)
# Musique (music.gd).
var tune := -1                     ## air joué (tunes.gd), -1 : silence
var tune_since := 0.0              ## instant où il a commencé
var tune_next := 0                 ## rang du prochain air au répertoire
var attack_was := false            ## bouton d'attaque au pas précédent
var crouched := false              ## réellement accroupi (MatchSim en décide)


## Deux combattants de la même équipe ? La seule règle d'alliance du jeu.
static func allied(a: Fighter, b: Fighter) -> bool:
	return a != b and a.team >= 0 and a.team == b.team


## Arme réellement en main ; « fists » si la case est vide.
func weapon() -> String:
	return weapons[active_slot] if weapons[active_slot] != "" else "fists"


## Hauteur actuelle du corps.
func height() -> float:
	return tall - (Rules.CROUCH_DROP if crouched else 0.0)


## Un geste est en cours : élan, reprise, vacillement, roulade ou incantation.
## En selle, aux rênes ou passager d'une charrette.
func seated() -> bool:
	return mount != null or aboard != null


func busy() -> bool:
	return swing != "" or recover_left > 0.0 or stagger_left > 0.0 or roll_left > 0.0 \
			or cast_left > 0.0


## Intouchable au début de la roulade.
func rolling_safe() -> bool:
	if dashing:
		return roll_left > float(PowerRules.POWERS.dash.seconds) \
				- float(PowerRules.POWERS.dash.safe) + 0.001
	return roll_left > Rules.ROLL_SECONDS - Rules.ROLL_SAFE + 0.001
