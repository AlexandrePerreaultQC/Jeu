extends RefCounted
## Comparaisons du contrôle : photos, temps d'image, points blancs, parties de bots, verdict.

const Reglages := preload("res://tools/controle/reglages.gd")

const OK := "vert"
const LOOK := "a_regarder"
const FAIL := "rouge"
const SMALL := Vector2i(480, 270)


## Part (%) des points changés, et l'image d'après avec ces points en rouge.
static func photos(before: Image, after: Image) -> Dictionary:
	var a := _small(before)
	var b := _small(after)
	var marked: Image = b.duplicate()
	var changed := 0
	for y in SMALL.y:
		for x in SMALL.x:
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			if maxf(maxf(absf(p.r - q.r), absf(p.g - q.g)), absf(p.b - q.b)) > Reglages.PIXEL_CHANGED:
				changed += 1
				marked.set_pixel(x, y, Color(1, 0, 0))
	return {"share": 100.0 * changed / (SMALL.x * SMALL.y), "marked": marked}


## Part (%) de points presque blancs sous l'horizon (la végétation malade la fait grimper).
static func white(image: Image) -> float:
	var small := _small(image)
	var count := 0
	var total := 0
	for y in range(SMALL.y / 3, SMALL.y * 4 / 5):
		for x in SMALL.x * 3 / 4:
			var c := small.get_pixel(x, y)
			total += 1
			if c.r > 0.85 and c.g > 0.85 and c.b > 0.8:
				count += 1
	return 100.0 * count / total


static func _small(image: Image) -> Image:
	var out: Image = image.duplicate()
	out.convert(Image.FORMAT_RGB8)
	out.resize(SMALL.x, SMALL.y, Image.INTERPOLATE_BILINEAR)
	return out


## Lignes « vue … image médiane … ms » de capture_beauty : lieu -> ms. Windows rend les accents abîmés.
static func times(log_text: String) -> Dictionary:
	var out := {}
	var line := RegEx.create_from_string("vue (\\S+) :.*image m\\S+ ([0-9.]+) ms")
	for found in line.search_all(log_text):
		out[found.get_string(1)] = found.get_string(2).to_float()
	return out


## Temps d'image médian, avant et après (ms).
static func speed(before: float, after: float) -> String:
	if after > Reglages.FRAME_LIMIT and before <= Reglages.FRAME_LIMIT:
		return FAIL
	return FAIL if after > before * Reglages.SLOWER + Reglages.SLOWER_MARGIN else OK


## Sorties de tests/match_batch.gd des deux versions : une ligne par mesure de reglages.gd.
static func batch(before: String, after: String) -> Array:
	var rows: Array = []
	for label: String in Reglages.BATCH_SPEED:
		var rule: Array = Reglages.BATCH_SPEED[label]
		var line := RegEx.create_from_string(rule[0])
		var old := line.search(before)
		var new := line.search(after)
		if old == null or new == null:
			rows.append({"label": label, "status": FAIL, "detail": "temps non mesuré"})
			continue
		var was := old.get_string(1).to_float()
		var is_now := new.get_string(1).to_float()
		rows.append({"label": label, "status": FAIL if is_now > was * rule[1] + rule[2] else OK,
				"detail": "%.2f %s (avant %.2f %s)" % [is_now, rule[3], was, rule[3]]})
	return rows


## Lignes JSON de tools/hunt.gd.
static func hunt(lines: PackedStringArray, expected: int, before := PackedStringArray()) -> Dictionary:
	var counts := {}
	var matches := 0
	for line in lines:
		var parsed: Variant = JSON.parse_string(line) if line.begins_with("{") else null
		if parsed == null:
			continue
		matches += 1
		for kind: String in parsed.found:
			counts[kind] = counts.get(kind, 0) + int(parsed.found[kind].count)
	var other := _other(counts)
	var reasons := PackedStringArray()
	for kind: String in counts:
		if kind in Reglages.HUNT_FATAL:
			reasons.append("%s : %d" % [kind, counts[kind]])
	if matches < expected:
		reasons.append("%d partie(s) jouée(s) sur %d" % [matches, expected])
	elif not before.is_empty():
		var old: int = _other(hunt(before, 0).counts)
		if other > old * Reglages.HUNT_MORE + Reglages.HUNT_MARGIN * matches:
			reasons.append("bien plus d'anomalies qu'avant : %d contre %d" % [other, old])
	return {"status": OK if reasons.is_empty() else FAIL, "counts": counts, "reasons": reasons,
			"matches": matches}


static func _other(counts: Dictionary) -> int:
	var sum := 0
	for kind: String in counts:
		if not kind in Reglages.HUNT_FATAL:
			sum += counts[kind]
	return sum


## Résultats de tools/test.sh : nom -> réussi.
static func suite(log_text: String) -> Dictionary:
	var out := {}
	var line := RegEx.create_from_string("(?m)^(\\S+)\\s+(OK|ÉCHEC)\\s+\\d+s")
	for found in line.search_all(log_text):
		out[found.get_string(1)] = found.get_string(2) == "OK"
	return out


static func verdict(statuses: Array) -> String:
	if FAIL in statuses:
		return FAIL
	return LOOK if LOOK in statuses else OK
