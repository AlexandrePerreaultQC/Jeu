extends RefCounted
## Pouvoirs donnés par les autels de brume (docs/pouvoirs.md). Que des données et les
## petits calculs qui en découlent : ajouter un pouvoir = une entrée de POWERS, puis son
## effet dans powers.gd.
##
## « cost » : endurance payée au départ ; « cooldown » : recharge (s) ; « altars » : nombre
## d'autels sur l'île ; « inland » : où ils se dressent (0 : rivage, 1 : centre). Les
## pouvoirs les plus forts sont près du château.

const Rules := preload("res://src/game/rules.gd")

const POWERS := {
	# Remplace la roulade tant qu'on l'a : deux fois moins d'endurance, et plus court,
	# donc on réattaque plus vite. « safe » : intouchable au début.
	"dash": {"name": "Dash", "hint": "Remplace la roulade : plus vif et deux fois moins fatigant",
			"color": Color(0.45, 0.85, 1.0), "cost": Rules.ROLL_COST * 0.5, "cooldown": 0.0,
			"seconds": 0.2, "speed": 17.0, "safe": 0.15, "altars": 3, "inland": Vector2(0.08, 0.3)},
	# Quelques secondes de course plus rapide qui ne coûte rien.
	"sprint": {"name": "Sprint", "hint": "Course plus rapide et sans fatigue pendant 6 s",
			"color": Color(1.0, 0.85, 0.3), "cost": 0.0, "cooldown": 20.0, "seconds": 6.0,
			"pace": 1.35, "altars": 3, "inland": Vector2(0.08, 0.35)},
	# « height » doit rester sous le rempart du château (11 m).
	"leap": {"name": "Bond du renard", "hint": "Grand bond vers l'avant",
			"color": Color(1.0, 0.5, 0.2), "cost": 15.0, "cooldown": 10.0, "height": 5.0,
			"speed": 9.0, "altars": 3, "inland": Vector2(0.27, 0.55)},
	# « cast » : incantation (on ne frappe, ne garde ni ne roule), « move » : marche au
	# plus pendant ce temps ; « radius » : souffle de l'explosion.
	"fire": {"name": "Boule de feu", "hint": "Incantez puis lancez une boule de feu",
			"color": Color(1.0, 0.3, 0.1), "cost": 35.0, "cooldown": 8.0, "cast": 0.8,
			"move": 2.0, "speed": 24.0, "range": 40.0, "radius": 3.0, "damage": 40.0,
			"edge": 0.4, "altars": 3, "inland": Vector2(0.55, 1.0)},
}

## « channel » : secondes immobile pour recevoir le pouvoir ; « reach » : distance à
## l'autel ; « still » : déplacement qui interrompt ; « rest » : sommeil de l'autel après
## un don ; « gap » : écart minimal entre deux autels.
const ALTAR := {"channel": 3.0, "reach": 3.0, "still": 0.6, "rest": 45.0, "gap": 90.0}

const LAG := 0.4          ## secondes tolérées à la fin d'un effet (latence d'un humain)
const GRAVITY := 18.0     ## celle du joueur (player.gd), pour le bond


static func stats(key: String) -> Dictionary:
	return POWERS.get(key, {})


static func leap_up() -> float:
	return sqrt(2.0 * GRAVITY * float(POWERS.leap.height))


## Durée d'un bond à plat.
static func leap_seconds() -> float:
	return 2.0 * leap_up() / GRAVITY
