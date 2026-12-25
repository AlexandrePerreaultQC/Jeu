extends RefCounted
## Noms des joueurs : tout ce qui vient du réseau passe par clean().

const NetRules := preload("res://src/net/net_rules.gd")
const Language := preload("res://src/text/language.gd")


## Le nom donné d'office (« Joueur », « Joueur 2 ») se lit dans la langue de chacun ;
## un nom choisi reste tel quel. Seulement pour l'affichage.
static func shown(name: String) -> String:
	if name != NetRules.NAME_DEFAULT and not (name.begins_with(NetRules.NAME_DEFAULT + " ")
			and name.get_slice(" ", 1).is_valid_int()):
		return name
	return Language.t(NetRules.NAME_DEFAULT) + name.substr(NetRules.NAME_DEFAULT.length())


## Lettres latines (accents compris), chiffres et - _ ' . ; le reste disparaît (caractères
## de contrôle, sens d'écriture, symboles). « taken » : noms déjà pris.
static func clean(raw: Variant, taken: Array = []) -> String:
	var name := ""
	if typeof(raw) == TYPE_STRING:
		for c: String in (raw as String).left(NetRules.NAME_MAX * 4):
			var code := c.unicode_at(0)
			if c == " " or c in "-_'." or (c >= "0" and c <= "9") or (c >= "a" and c <= "z") \
					or (c >= "A" and c <= "Z") or (code >= 0xC0 and code <= 0x17F
					and code != 0xD7 and code != 0xF7):
				name += c
	while name.contains("  "):
		name = name.replace("  ", " ")
	name = name.strip_edges().left(NetRules.NAME_MAX).strip_edges()
	for reserved in NetRules.NAME_RESERVED:
		if name.to_lower().begins_with(reserved):
			name = ""
	if name == "":
		name = NetRules.NAME_DEFAULT
	var out := name
	var lower := taken.map(func(t: String) -> String: return t.to_lower())
	var k := 2
	while out.to_lower() in lower:
		out = "%s %d" % [name.left(NetRules.NAME_MAX - 3).strip_edges(), k]
		k += 1
	return out
