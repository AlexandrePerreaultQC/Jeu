extends RefCounted
## État d'un combattant sur le serveur. Seul MatchSim le modifie, sauf `intent`.

class Intent extends RefCounted:
	var move_dir := Vector3.ZERO   ## horizontal, longueur <= 1
	var run := false
	var aim := Vector3.FORWARD     ## direction de frappe ou de tir, normalisée
	var attack := false            ## maintenu
	# Gestes uniques : MatchSim les remet à -1 ou false après usage.
	var pickup := -1               ## numéro d'objet, ou Rules.PICK_NEAREST
	var slot := -1                 ## 0 ou 1 : arme à prendre en main
	var heal := false
	# Humains seulement : position proposée par le client.
	var has_claim := false
	var claim := Vector3.ZERO

var id := 0                        ## 1 à 50
var human := false
var alive := true
var awake := false                 ## un humain vivant est à moins de WAKE_RADIUS
var pos := Vector3.ZERO            ## pieds
var speed := 0.0
var heading := 0.0                 ## rotation Y, l'avant est -Z
var hp := 100.0
var armor := 0
var weapons: Array[String] = ["", ""]
var active_slot := 0
var arrows := 0
var bandages := 0
var cooldown := 0.0
var heal_left := 0.0               ## > 0 pendant un soin
var kills := 0
var rank := 0                      ## 0 tant que la partie continue pour lui
var last_hurt_by := 0              ## 0 : personne ou la brume
var last_hurt_time := -1000.0
var intent := Intent.new()


## Arme réellement en main ; « fists » si la case est vide.
func weapon() -> String:
	return weapons[active_slot] if weapons[active_slot] != "" else "fists"
