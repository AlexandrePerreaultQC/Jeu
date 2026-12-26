extends RefCounted
## Briques de synthèse : une recette (sound_catalog.gd) devient un AudioStreamWAV.
## Aucun nœud, aucun fichier son, aucun hasard global : la même recette et le même numéro
## de variante donnent toujours les mêmes octets. Peut tourner dans un fil à part.
##
## Couche : {src: "noise" | "sine" | "saw" | "square" | "tri", gain,
##   at (s), len (s), f (Hz, ou [début, fin]), lp / hp (Hz, ou [début, fin]),
##   bp: [[Hz, finesse, gain], ...] (résonances : voix, bois, métal),
##   drive (saturation douce, pour un choc plus dense),
##   a (attaque, s), d (décroissance exponentielle, 1/s), r (relâche, s), bell (cloche),
##   vib: [Hz, part], am: [Hz, profondeur 0 à 1],
##   times (répétitions, ou [min, max]), every (s entre deux), jitter (s au hasard),
##   spread (hauteur au hasard, en part)}.

const RATE := 22050
const LOOP_FADE := 0.4   ## secondes fondues pour raccorder une boucle
const PEAK := 0.8        ## crête par défaut d'un son bref
const TOP := 0.9         ## crête à ne jamais dépasser


## Les échantillons d'une variante, entre -1 et 1.
static func render(entry: Dictionary, name: String, variant: int) -> PackedFloat32Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([name, variant])
	var rate: int = entry.get("rate", RATE)
	var loop: bool = entry.get("loop", false)
	var length := int(float(entry.len) * rate)
	var fade := int(LOOP_FADE * rate) if loop else 0
	var steady := PackedFloat32Array() # fond continu, raccordé en fondu
	steady.resize(length + fade)
	var events := PackedFloat32Array() # répétitions : elles débordent sur le début
	events.resize(length)
	var tuned := 1.0 + rng.randf_range(-1.0, 1.0) * float(entry.get("color", 0.06))
	for layer: Dictionary in entry.layers:
		if not layer.has("times"):
			var from := int(float(layer.get("at", 0.0)) * rate)
			var span := int(float(layer.get("len", entry.len)) * rate)
			var continuous := loop and not layer.has("len")
			if continuous:
				span = length + fade
			_mix(steady, _voice(layer, span, rate, tuned, rng, continuous, entry.len), from, false)
			continue
		var count: int = layer.times if layer.times is int else rng.randi_range(layer.times[0], layer.times[1])
		for k in count:
			var at: float = float(layer.get("at", 0.0)) + float(layer.get("every", 0.0)) * k \
					+ rng.randf() * float(layer.get("jitter", 0.0))
			var pitch := tuned * (1.0 + rng.randf_range(-1.0, 1.0) * float(layer.get("spread", 0.0)))
			var span := int(float(layer.get("len", 0.1)) * rate)
			_mix(events, _voice(layer, span, rate, pitch, rng, false, entry.len), int(at * rate), loop)
	var out := PackedFloat32Array()
	out.resize(length)
	for i in length:
		var v := steady[i]
		if i < fade: # la fin prolongée se fond dans le début : aucun saut au raccord
			var k := float(i) / fade
			v = v * sqrt(k) + steady[length + i] * sqrt(1.0 - k)
		out[i] = v + events[i]
	_level(out, entry)
	return out


static func stream(entry: Dictionary, name: String, variant: int) -> AudioStreamWAV:
	return wav(render(entry, name, variant), entry.get("rate", RATE), entry.get("loop", false))


static func wav(samples: PackedFloat32Array, rate: int, loop: bool) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in samples.size():
		data.encode_s16(i * 2, int(clampf(samples[i], -1.0, 1.0) * 32767.0))
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = rate
	sound.data = data
	if loop:
		sound.loop_mode = AudioStreamWAV.LOOP_FORWARD
		sound.loop_end = samples.size()
	return sound


static func _mix(into: PackedFloat32Array, part: PackedFloat32Array, at: int, wrap: bool) -> void:
	var size := into.size()
	for i in part.size():
		var k := at + i
		if k >= size:
			if not wrap:
				return
			k %= size
		into[k] += part[i]


## [début, fin] d'un réglage donné comme un nombre ou comme une glissade.
static func _ends(value: Variant) -> Vector2:
	if value is Array:
		return Vector2(value[0], value[1])
	return Vector2(value, value)


static func _voice(layer: Dictionary, count: int, rate: int, pitch: float,
		rng: RandomNumberGenerator, continuous: bool, whole: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(count)
	var src: String = layer.get("src", "noise")
	var freq := _ends(layer.get("f", 440.0)) * pitch
	var low := _ends(layer.get("lp", 0.0)) * pitch
	var high := float(layer.get("hp", 0.0)) * pitch
	var high_k := 1.0 - exp(-TAU * high / rate)
	var low_k := 0.0
	var seconds := float(count) / rate
	var attack := float(layer.get("a", 0.003))
	var release := float(layer.get("r", 0.015))
	var decay := float(layer.get("d", 0.0))
	var bell: bool = layer.get("bell", false)
	var vib: Array = layer.get("vib", [0.0, 0.0])
	var am: Array = layer.get("am", [0.0, 0.0])
	var am_rate: float = am[0]
	if continuous and am_rate > 0.0: # un nombre entier de vagues par boucle
		am_rate = maxf(roundf(am_rate * whole), 1.0) / whole
	var am_phase := rng.randf() * TAU
	var phase := rng.randf() if src != "sine" else 0.0
	var drive := float(layer.get("drive", 0.0))
	var smooth := 0.0
	var smooth2 := 0.0
	var base := 0.0
	for i in count:
		var t := float(i) / rate
		var k := float(i) / count
		var v: float
		if src == "noise":
			v = rng.randf() * 2.0 - 1.0
		else:
			var f := lerpf(freq.x, freq.y, k)
			if vib[1] > 0.0:
				f *= 1.0 + float(vib[1]) * sin(TAU * float(vib[0]) * t)
			phase = fposmod(phase + f / rate, 1.0)
			match src:
				"sine":
					v = sin(TAU * phase)
				"saw":
					v = phase * 2.0 - 1.0
				"square":
					v = 1.0 if phase < 0.5 else -1.0
				_:
					v = absf(phase * 4.0 - 2.0) - 1.0
		if low.x > 0.0:
			if i & 63 == 0:
				low_k = 1.0 - exp(-TAU * lerpf(low.x, low.y, k) / rate)
			smooth += low_k * (v - smooth)
			smooth2 += low_k * (smooth - smooth2) # deux pôles : plus sourd
			v = smooth2
		if high > 0.0:
			base += high_k * (v - base)
			v -= base
		if drive > 0.0:
			v = tanh(v * drive) / tanh(drive)
		out[i] = v
	if layer.has("bp"):
		out = _resonate(out, layer.bp, rate, pitch)
	var gain := float(layer.get("gain", 1.0))
	for i in count:
		var t := float(i) / rate
		var env := 1.0
		if bell:
			env = sin(PI * float(i) / count)
			env *= env
		elif not continuous:
			if t < attack:
				env = t / attack
			if decay > 0.0:
				env *= exp(-maxf(t - attack, 0.0) * decay)
			if seconds - t < release:
				env *= maxf(seconds - t, 0.0) / release
		if am[1] > 0.0:
			env *= 1.0 - float(am[1]) * (0.5 + 0.5 * sin(TAU * am_rate * t + am_phase))
		out[i] *= env * gain
	return out


## Résonances en parallèle (passe-bande de gain 1 à la fréquence visée).
static func _resonate(input: PackedFloat32Array, bands: Array, rate: int, pitch: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(input.size())
	for band: Array in bands:
		var w := TAU * minf(float(band[0]) * pitch, rate * 0.45) / rate
		var alpha := sin(w) / (2.0 * float(band[1]))
		var b0 := alpha / (1.0 + alpha)
		var a1 := -2.0 * cos(w) / (1.0 + alpha)
		var a2 := (1.0 - alpha) / (1.0 + alpha)
		var gain := float(band[2]) if band.size() > 2 else 1.0
		var x1 := 0.0
		var x2 := 0.0
		var y1 := 0.0
		var y2 := 0.0
		for i in input.size():
			var x := input[i]
			var y := b0 * (x - x2) - a1 * y1 - a2 * y2
			x2 = x1
			x1 = x
			y2 = y1
			y1 = y
			out[i] += y * gain
	return out


## Met le son au niveau voulu : crête fixée pour un son bref, niveau moyen (« rms »)
## pour une ambiance, sans jamais dépasser TOP.
static func _level(out: PackedFloat32Array, entry: Dictionary) -> void:
	var peak := 0.0
	var square := 0.0
	for v in out:
		peak = maxf(peak, absf(v))
		square += v * v
	if peak <= 0.0:
		return
	var gain: float = float(entry.get("peak", PEAK)) / peak
	if entry.has("rms"):
		gain = minf(float(entry.rms) / sqrt(square / out.size()), TOP / peak)
	for i in out.size():
		out[i] *= gain
