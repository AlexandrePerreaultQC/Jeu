extends RefCounted
## Force des boss : plus de vie et de vitesse pour tous, et bien plus encore dans les modes en
## équipe. Que des réglages et les calculs qui en découlent.
##
## La force suit le mode choisi (solo, duo, 3…), pas le nombre de ceux qui sont venus : le
## dernier d'une équipe de quatre affronte un boss taillé pour quatre. En équipe, sa barre de
## vie descend moins vite (chaque coup compte moins), il enchaîne plus vite, frappe un peu
## plus fort et vise plus de monde.

## Pour tous les boss, même en solo.
const HP := 1.35             ## vie
const PACE := 1.12           ## vitesse de marche et de course
const COOLDOWN := 0.85       ## délais entre ses attaques
## Un boss peut avoir ses propres valeurs : « strength_hp », « strength_pace » et
## « strength_cooldown » dans creature_catalog.gd.

## Par place d'équipe en plus de la première.
const PER_HP := 0.6          ## vie effective en plus (à 4 : 2,8 fois)
const PER_HASTE := 0.08      ## délais plus courts
const PER_DAMAGE := 0.08     ## dégâts en plus
const MIN_HASTE := 0.65      ## jamais plus pressé que cela
const CREW_MAX := 6          ## au-delà de cette taille d'équipe, il ne grossit plus


## Les valeurs d'un boss, renforcées (creature.gd) : une copie, le catalogue ne change pas.
static func stats(base: Dictionary) -> Dictionary:
	var out := base.duplicate()
	out.hp = roundf(float(base.hp) * float(base.get("strength_hp", HP)))
	out.pace = float(base.pace) * float(base.get("strength_pace", PACE))
	return out


## À chaque tic : la taille d'équipe du mode de la partie.
static func muster(sim: RefCounted, c: RefCounted) -> void:
	c.boss.crew = sim.team_size


## Pour combien d'adversaires il est taillé.
static func size(c: RefCounted) -> int:
	return clampi(c.boss.get("crew", 1), 1, CREW_MAX)


## Part des dégâts qu'il encaisse.
static func toughness(c: RefCounted) -> float:
	return 1.0 / (1.0 + PER_HP * (size(c) - 1))


## Facteur de ses délais.
static func haste(c: RefCounted) -> float:
	return float(c.stats.get("strength_cooldown", COOLDOWN)) * maxf(1.0 - PER_HASTE * (size(c) - 1), MIN_HASTE)


## Facteur de ses dégâts.
static func fury(c: RefCounted) -> float:
	return 1.0 + PER_DAMAGE * (size(c) - 1)
