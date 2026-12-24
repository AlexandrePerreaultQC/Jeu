extends RefCounted
## Jouer d'un instrument, côté simulation. Une arme dont la fiche porte « instrument » ne
## frappe pas : le clic gauche lance ou arrête un air. L'état tient en deux champs du
## combattant : tune (numéro dans tunes.gd, -1 : silence) et tune_since.

const Rules := preload("res://src/game/rules.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const Fighter := preload("res://src/game/fighter.gd")


static func start(sim: RefCounted, f: Fighter, tune: int) -> void:
	f.tune = tune
	f.tune_since = sim.time


static func stop(f: Fighter) -> void:
	f.tune = -1


## Un combattant qui compte peut-il (continuer de) jouer ?
static func can_play(sim: RefCounted, f: Fighter) -> bool:
	return f.alive and Rules.is_instrument(f.weapon()) and f.mount == null and f.roll_left <= 0.0 \
			and f.stagger_left <= 0.0 and f.heal_left <= 0.0 and not sim._swims(f)


## À chaque pas d'un combattant : un nouvel appui sur l'attaque lance l'air suivant du
## répertoire de l'instrument, ou arrête la musique. Tout ce qui empêche de jouer l'arrête.
static func step(sim: RefCounted, f: Fighter) -> void:
	var pressed: bool = f.intent.attack and not f.attack_was
	f.attack_was = f.intent.attack
	if f.kind != "": # les habitants sont menés par leur cerveau
		return
	if f.tune >= 0 and not can_play(sim, f):
		stop(f)
	if not pressed or not Rules.is_instrument(f.weapon()) or f.cooldown > 0.001 or f.busy():
		return
	f.cooldown = Rules.WEAPONS[f.weapon()].cooldown
	if f.tune >= 0:
		stop(f)
	elif can_play(sim, f):
		var songs := Tunes.of(Rules.WEAPONS[f.weapon()].plays)
		start(sim, f, songs[f.tune_next % songs.size()])
		f.tune_next += 1
