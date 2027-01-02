extends RefCounted
## Tous les sons du jeu : une entrée par son. Ajouter ou régler un son = modifier une
## entrée ; les recettes (« layers ») sont expliquées dans synth.gd et docs/sons.md.
##
## volume : décibels à l'écoute ; range : portée en mètres ; pitch : hauteur au hasard à
## chaque fois (part) ; variants : nombre de versions fabriquées ; priority : le plus
## grand passe d'abord quand tous les lecteurs sont pris ; limit : autant à la fois, au
## plus ; len : durée (s) ; peak ou rms : niveau dans le fichier.
## Ambiances (LOOPS) : loop, et « level » : nom de la mesure qui en dose le volume
## (ambient_sounds.gd, measure()) ; fade : secondes pour passer de rien à plein, si ce n'est pas AMBIENCE.fade.

const VoiceRules := preload("res://src/dialogue/voice_rules.gd")

const VOICES := 24   ## lecteurs 3D, réutilisés
const UI_VOICES := 6 ## lecteurs sans position (boutons, annonces, ce qui m'arrive)
const FULL_WITHIN := 0.2 ## plein volume (jamais plus) jusqu'à cette part de la portée
const KEEP_BELL := 30.0  ## m au-dessus du sol : d'où sonne la cloche du château
const HUSH := {"seconds": 0.12, "volume": -50.0} ## un son qu'on fait taire s'efface en « seconds », jusqu'à « volume » (dB)

## Ce qu'on entend d'un dragon sans son enregistrement : un grondement.
const DRAGON_THROAT := [
	{"src": "saw", "f": [82.0, 50.0], "vib": [6.0, 0.08], "bp": [[230.0, 3.0], [540.0, 4.0, 0.8], [1250.0, 5.0, 0.4]],
			"a": 0.12, "r": 0.6, "am": [21.0, 0.6]},
	{"lp": 700.0, "a": 0.2, "r": 0.6, "gain": 0.4}]

const SOUNDS := {
	# --- Pas ----------------------------------------------------------------------
	"step_grass": {"volume": -13.0, "range": 26.0, "pitch": 0.1, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.17, "peak": 0.6, "layers": [
				{"hp": 600.0, "lp": [3200.0, 1800.0], "a": 0.015, "d": 24.0},
				{"src": "noise", "times": [4, 7], "every": 0.012, "jitter": 0.04, "len": 0.012,
						"hp": 2000.0, "d": 250.0, "gain": 0.7},
				{"src": "sine", "f": [110.0, 60.0], "len": 0.07, "d": 50.0, "gain": 0.25}]},
	"step_sand": {"volume": -14.0, "range": 24.0, "pitch": 0.1, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.22, "peak": 0.55, "layers": [
				{"hp": 1600.0, "lp": [6500.0, 3000.0], "a": 0.05, "d": 20.0},
				{"times": [14, 20], "every": 0.008, "jitter": 0.04, "len": 0.006, "hp": 3000.0, "d": 400.0,
						"gain": 0.45}]},
	"step_earth": {"volume": -13.0, "range": 26.0, "pitch": 0.1, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.16, "peak": 0.6, "layers": [
				{"lp": [1400.0, 600.0], "a": 0.006, "d": 32.0},
				{"src": "sine", "f": [130.0, 55.0], "d": 34.0, "gain": 0.7},
				{"src": "noise", "times": [3, 5], "every": 0.015, "jitter": 0.04, "len": 0.008,
						"hp": 1200.0, "lp": 3000.0, "d": 300.0, "gain": 0.35}]},
	"step_stone": {"volume": -12.0, "range": 32.0, "pitch": 0.08, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.13, "peak": 0.7, "layers": [
				{"hp": 2200.0, "d": 110.0, "gain": 0.8},
				{"src": "sine", "f": [210.0, 100.0], "d": 45.0, "gain": 0.6},
				{"bp": [[1400.0, 5.0]], "d": 60.0, "gain": 1.2}]},
	"step_wood": {"volume": -12.0, "range": 30.0, "pitch": 0.08, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.19, "peak": 0.7,
			"layers": [
				{"src": "sine", "f": [110.0, 80.0], "d": 30.0, "gain": 0.8},
				{"bp": [[260.0, 5.0], [640.0, 7.0, 0.6], [1180.0, 8.0, 0.3]], "d": 38.0, "gain": 2.4},
				{"lp": 1500.0, "d": 90.0, "gain": 0.8}]},
	"step_water": {"volume": -11.0, "range": 34.0, "pitch": 0.12, "variants": 4, "priority": 0, "limit": 8,
			"len": 0.36, "peak": 0.65,
			"layers": [
				{"hp": 300.0, "lp": [3800.0, 800.0], "a": 0.012, "d": 14.0},
				{"times": [5, 8], "every": 0.03, "jitter": 0.07, "spread": 0.5, "len": 0.035, "bp": [[900.0, 4.0]], "bell": true, "gain": 1.6},
				{"lp": 350.0, "len": 0.12, "a": 0.004, "d": 30.0, "gain": 0.8}]},
	# Une goutte qui tombe dans une caverne, avec ses échos (DRIPS, cave_drips.gd).
	"drip": {"volume": -9.0, "range": 26.0, "pitch": 0.14, "variants": 6, "priority": 0, "limit": 4,
			"len": 1.1, "peak": 0.6, "layers": [
				{"src": "sine", "f": [900.0, 1900.0], "len": 0.045, "a": 0.001, "d": 60.0},
				{"src": "sine", "f": [900.0, 1900.0], "at": 0.19, "len": 0.045, "a": 0.001, "d": 60.0, "gain": 0.35},
				{"src": "sine", "f": [900.0, 1900.0], "at": 0.41, "len": 0.045, "a": 0.001, "d": 60.0, "gain": 0.14}]},
	# --- Gestes et armes ------------------------------------------------------------
	"roll": {"volume": -9.0, "range": 28.0, "pitch": 0.08, "variants": 3, "priority": 1, "limit": 4,
			"len": 0.45, "peak": 0.65, "layers": [
				{"lp": [500.0, 2500.0], "hp": 120.0, "bell": true, "len": 0.34},
				{"src": "sine", "f": [110.0, 55.0], "at": 0.28, "len": 0.15, "d": 28.0, "gain": 0.6},
				{"lp": 900.0, "at": 0.29, "len": 0.14, "d": 35.0, "gain": 0.8}]},
	"swing_light": {"volume": -10.0, "range": 20.0, "pitch": 0.1, "variants": 3, "priority": 1, "limit": 5,
			"len": 0.15, "peak": 0.55,
			"layers": [
				{"hp": 900.0, "lp": [2200.0, 5200.0], "bell": true}]},
	"swing_medium": {"volume": -9.0, "range": 24.0, "pitch": 0.08, "variants": 3, "priority": 1, "limit": 5,
			"len": 0.25, "peak": 0.65,
			"layers": [
				{"hp": 320.0, "lp": [600.0, 3000.0], "bell": true},
				{"bp": [[950.0, 2.0]], "bell": true, "gain": 0.6}]},
	"swing_heavy": {"volume": -7.0, "range": 28.0, "pitch": 0.06, "variants": 3, "priority": 1, "limit": 5,
			"len": 0.4, "peak": 0.75,
			"layers": [
				{"hp": 80.0, "lp": [220.0, 1200.0], "bell": true},
				{"bp": [[290.0, 2.0]], "bell": true, "gain": 0.9}]},
	"swing_thrust": {"volume": -9.0, "range": 24.0, "pitch": 0.08, "variants": 3, "priority": 1, "limit": 5,
			"len": 0.18, "peak": 0.6,
			"layers": [
				{"hp": 700.0, "lp": [3800.0, 1500.0], "a": 0.09, "d": 30.0},
				{"bp": [[520.0, 2.0]], "a": 0.08, "d": 30.0, "gain": 0.5}]},
	"hit_blade": {"volume": -4.0, "range": 34.0, "pitch": 0.08, "variants": 3, "priority": 3, "limit": 5,
			"len": 0.24,
			"layers": [
				{"hp": 2600.0, "len": 0.012, "a": 0.0005, "d": 220.0, "gain": 1.1},
				{"hp": 700.0, "lp": [4500.0, 900.0], "a": 0.002, "d": 40.0, "gain": 0.9},
				{"src": "sine", "f": [170.0, 55.0], "d": 24.0, "drive": 2.0},
				{"bp": [[2850.0, 14.0], [4200.0, 16.0, 0.5]], "len": 0.14, "d": 28.0, "gain": 0.8}]},
	"hit_heavy": {"volume": -3.0, "range": 40.0, "pitch": 0.06, "variants": 3, "priority": 3, "limit": 5,
			"len": 0.34, "peak": 0.85, "layers": [
				{"hp": 2000.0, "len": 0.014, "a": 0.0005, "d": 180.0, "gain": 1.1},
				{"src": "sine", "f": [160.0, 45.0], "d": 13.0},
				{"lp": [2500.0, 500.0], "d": 25.0, "gain": 0.9},
				{"bp": [[900.0, 3.0]], "d": 40.0, "gain": 0.8}]},
	"hit_blunt": {"volume": -6.0, "range": 26.0, "pitch": 0.1, "variants": 3, "priority": 3, "limit": 5,
			"len": 0.17, "layers": [
				{"bp": [[1800.0, 2.0]], "len": 0.02, "a": 0.0005, "d": 140.0, "gain": 1.2},
				{"src": "sine", "f": [150.0, 65.0], "d": 28.0},
				{"lp": 1100.0, "d": 45.0, "gain": 0.8}]},
	"hit_mace": {"volume": -3.0, "range": 40.0, "pitch": 0.06, "variants": 3, "priority": 3, "limit": 5,
			"len": 0.4, "peak": 0.85,
			"layers": [
				{"hp": 1400.0, "len": 0.016, "a": 0.0005, "d": 170.0, "gain": 1.1},
				{"src": "sine", "f": [115.0, 36.0], "d": 11.0, "drive": 2.5},
				{"lp": 600.0, "d": 28.0, "gain": 1.0},
				{"bp": [[430.0, 8.0], [1130.0, 14.0, 0.4]], "d": 20.0, "gain": 1.0}]},
	"hit_arrow": {"volume": -6.0, "range": 34.0, "pitch": 0.08, "variants": 3, "priority": 3, "limit": 5,
			"len": 0.15, "layers": [
				{"src": "sine", "f": [260.0, 85.0], "d": 38.0},
				{"hp": 2500.0, "d": 100.0, "gain": 0.6},
				{"lp": 800.0, "d": 50.0, "gain": 0.6}]},
	"block": {"volume": -5.0, "range": 40.0, "pitch": 0.07, "variants": 3, "priority": 3, "limit": 4,
			"len": 0.25,
			"layers": [
				{"src": "sine", "f": [140.0, 85.0], "d": 26.0, "drive": 2.0},
				{"bp": [[310.0, 8.0], [760.0, 10.0, 0.7], [1680.0, 12.0, 0.35]], "d": 24.0, "gain": 2.6},
				{"hp": 900.0, "lp": 3500.0, "d": 90.0, "gain": 0.7}]},
	"parry": {"volume": -4.0, "range": 45.0, "pitch": 0.04, "variants": 2, "priority": 3, "limit": 4,
			"len": 0.65, "color": 0.03, "peak": 0.7, "layers": [
				{"src": "sine", "f": 1480.0, "d": 7.0},
				{"src": "sine", "f": 2290.0, "d": 8.0, "gain": 0.8},
				{"src": "sine", "f": 3710.0, "d": 11.0, "gain": 0.6},
				{"src": "sine", "f": 5230.0, "d": 15.0, "gain": 0.35},
				{"hp": 3000.0, "d": 120.0, "gain": 0.9}]},
	# Le marteau du forgeron : un tintement mat et bref, à part du choc des lames.
	"anvil": {"volume": -15.0, "range": 30.0, "pitch": 0.03, "variants": 2, "priority": 0, "limit": 2,
			"len": 0.4, "peak": 0.6, "layers": [
				{"src": "sine", "f": 980.0, "d": 14.0},
				{"src": "sine", "f": 2630.0, "d": 22.0, "gain": 0.5},
				{"src": "sine", "f": [160.0, 90.0], "len": 0.05, "d": 60.0, "gain": 0.6},
				{"hp": 2500.0, "len": 0.012, "d": 300.0, "gain": 0.5}]},
	"guard_break": {"volume": -3.0, "range": 45.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 3,
			"len": 0.6, "peak": 0.85,
			"layers": [
				{"lp": [5000.0, 500.0], "d": 12.0, "drive": 2.0},
				{"bp": [[240.0, 6.0], [610.0, 9.0, 0.7], [1450.0, 11.0, 0.4]], "d": 11.0, "gain": 2.0},
				{"src": "sine", "f": [110.0, 38.0], "d": 10.0, "gain": 0.8},
				{"times": [6, 9], "every": 0.035, "jitter": 0.06, "len": 0.025, "hp": 900.0, "lp": 4500.0, "d": 160.0, "gain": 0.6}]},
	"headshot": {"volume": -2.0, "range": 45.0, "pitch": 0.04, "variants": 3, "priority": 3, "limit": 3,
			"len": 0.34, "peak": 0.9, "color": 0.02,
			"layers": [
				{"hp": 2500.0, "len": 0.02, "a": 0.0004, "d": 260.0, "drive": 3.0, "gain": 1.1},
				{"src": "sine", "f": [210.0, 70.0], "len": 0.09, "a": 0.001, "d": 45.0, "drive": 2.5, "gain": 0.9},
				{"bp": [[3200.0, 6.0]], "len": 0.05, "a": 0.0004, "d": 110.0, "gain": 1.6},
				{"src": "sine", "f": 2140.0, "at": 0.006, "a": 0.0008, "d": 17.0, "r": 0.05, "gain": 0.55},
				{"src": "sine", "f": 3385.0, "at": 0.006, "a": 0.0008, "d": 24.0, "r": 0.05, "gain": 0.38},
				{"src": "sine", "f": 5270.0, "at": 0.006, "len": 0.2, "a": 0.0008, "d": 38.0, "gain": 0.2}]},
	"hit_confirm": {"volume": -9.0, "range": 1.0, "pitch": 0.07, "variants": 3, "priority": 3, "limit": 2,
			"len": 0.09, "peak": 0.7,
			"layers": [
				{"bp": [[1150.0, 3.0]], "len": 0.04, "a": 0.0006, "d": 120.0, "gain": 2.0},
				{"src": "sine", "f": [190.0, 90.0], "a": 0.001, "d": 55.0},
				{"hp": 2500.0, "len": 0.008, "a": 0.0004, "d": 350.0, "gain": 0.5}]},
	"bow_draw": {"volume": -16.0, "range": 11.0, "pitch": 0.08, "variants": 2, "priority": 1, "limit": 3,
			"len": 0.75, "peak": 0.5, "layers": [
				{"src": "saw", "f": [55.0, 120.0], "bp": [[950.0, 5.0], [1900.0, 8.0, 0.5]], "a": 0.25,
						"r": 0.2, "am": [23.0, 0.9]},
				{"hp": 2500.0, "a": 0.3, "r": 0.3, "gain": 0.06}]},
	"bow_release": {"volume": -7.0, "range": 34.0, "pitch": 0.06, "variants": 3, "priority": 2, "limit": 5,
			"len": 0.35,
			"layers": [
				{"src": "sine", "f": [125.0, 95.0], "vib": [34.0, 0.07], "d": 15.0, "drive": 1.8},
				{"bp": [[240.0, 9.0], [520.0, 9.0, 0.5]], "d": 20.0, "gain": 2.0},
				{"hp": 1200.0, "lp": [6000.0, 1500.0], "a": 0.004, "d": 24.0, "gain": 0.6}]},
	"crossbow": {"volume": -6.0, "range": 36.0, "pitch": 0.05, "variants": 3, "priority": 2, "limit": 5,
			"len": 0.3,
			"layers": [
				{"hp": 2000.0, "len": 0.018, "a": 0.0005, "d": 220.0},
				{"src": "sine", "f": [130.0, 70.0], "at": 0.025, "len": 0.2, "d": 24.0, "drive": 2.5},
				{"at": 0.025, "len": 0.2, "bp": [[330.0, 7.0], [870.0, 9.0, 0.6], [2100.0, 6.0, 0.3]], "d": 26.0, "gain": 2.2}]},
	"arrow_stick": {"volume": -8.0, "range": 28.0, "pitch": 0.1, "variants": 3, "priority": 1, "limit": 4,
			"len": 0.32, "peak": 0.7,
			"layers": [
				{"src": "sine", "f": [190.0, 90.0], "len": 0.09, "d": 45.0},
				{"len": 0.06, "bp": [[520.0, 7.0], [1350.0, 9.0, 0.5]], "d": 60.0, "gain": 2.4},
				{"hp": 2000.0, "len": 0.02, "a": 0.0005, "d": 180.0, "gain": 0.7},
				{"at": 0.03, "len": 0.28, "bp": [[640.0, 10.0]], "am": [34.0, 1.0], "d": 13.0, "gain": 0.9}]},
	# --- Voix ---------------------------------------------------------------------
	"hurt": {"volume": -9.0, "range": 30.0, "pitch": 0.12, "variants": 4, "priority": 2, "limit": 4,
			"len": 0.24, "color": 0.1,
			"layers": [
				{"src": "saw", "f": [135.0, 88.0], "vib": [27.0, 0.06], "bp": [[560.0, 4.0], [980.0, 5.0, 0.6]], "a": 0.012, "d": 12.0, "gain": 0.8},
				{"bp": [[620.0, 2.0], [1500.0, 2.0, 0.4]], "a": 0.008, "d": 14.0, "gain": 0.9},
				{"lp": 500.0, "len": 0.08, "d": 45.0, "gain": 0.4}]},
	"death": {"volume": -6.0, "range": 45.0, "pitch": 0.1, "variants": 3, "priority": 3, "limit": 4,
			"len": 0.9, "color": 0.08,
			"layers": [
				{"src": "saw", "f": [125.0, 52.0], "vib": [23.0, 0.05], "len": 0.62, "bp": [[450.0, 4.0], [820.0, 5.0, 0.6]], "a": 0.03, "r": 0.3, "gain": 0.8},
				{"len": 0.62, "bp": [[520.0, 2.0], [1300.0, 2.0, 0.35]], "a": 0.05, "d": 4.0, "r": 0.3, "gain": 0.7},
				{"src": "sine", "f": [90.0, 40.0], "at": 0.62, "len": 0.25, "d": 16.0, "gain": 0.5},
				{"lp": 700.0, "at": 0.63, "len": 0.2, "d": 22.0, "gain": 0.55}]},
	"tired": {"volume": -12.0, "range": 8.0, "pitch": 0.08, "variants": 2, "priority": 1, "limit": 1,
			"len": 0.5, "peak": 0.45, "layers": [{"bp": [[850.0, 2.0], [1800.0, 3.0, 0.4]], "bell": true}]},
	# Un boss essoufflé : plus grave et plus fort que la fatigue d'un combattant.
	"boss_pant": {"volume": -6.0, "range": 35.0, "pitch": 0.08, "variants": 2, "priority": 2, "limit": 2,
			"len": 0.6, "peak": 0.6, "layers": [{"bp": [[420.0, 2.0], [900.0, 3.0, 0.4]], "bell": true}]},
	# La voix des habitants : une variante par syllabe (voice_rules.gd, qui en règle tout).
	"talk": {"volume": VoiceRules.VOLUME, "range": VoiceRules.RANGE, "pitch": 0.0,
			"variants": 12, "priority": VoiceRules.PRIORITY,
			"limit": VoiceRules.MAX_VOICES * VoiceRules.OVERLAP, "len": VoiceRules.SYLLABLE_SECONDS,
			"peak": VoiceRules.PEAK, "color": 0.0, "syllables": true},
	# --- Bêtes --------------------------------------------------------------------
	# Un groupe d'oiseaux qui s'envole : battements d'ailes serrés qui s'éloignent.
	"wings": {"volume": -9.0, "range": 55.0, "pitch": 0.12, "variants": 3, "priority": 1, "limit": 3,
			"len": 0.95, "peak": 0.65, "layers": [
				{"times": [9, 13], "every": 0.05, "jitter": 0.03, "len": 0.045, "hp": 350.0, "lp": 2600.0,
						"bell": true},
				{"times": [7, 10], "every": 0.075, "jitter": 0.04, "len": 0.03, "hp": 1400.0, "lp": 5000.0,
						"bell": true, "gain": 0.45},
				{"hp": 500.0, "lp": [2400.0, 900.0], "a": 0.08, "d": 5.0, "gain": 0.2}]},
	"hoof_walk": {"volume": -12.0, "range": 40.0, "pitch": 0.09, "variants": 4, "priority": 1, "limit": 6,
			"len": 0.12, "peak": 0.65,
			"layers": [
				{"times": 1, "every": 0.0, "jitter": 0.012, "len": 0.09, "bp": [[340.0, 5.0], [820.0, 6.0, 0.5]], "d": 60.0, "gain": 2.4},
				{"src": "sine", "f": [100.0, 48.0], "times": 1, "every": 0.0, "jitter": 0.012, "len": 0.09, "d": 42.0, "drive": 1.8},
				{"times": 1, "every": 0.0, "jitter": 0.012, "len": 0.09, "hp": 900.0, "lp": 2800.0, "d": 130.0, "gain": 0.35}]},
	"hoof_trot": {"volume": -10.0, "range": 48.0, "pitch": 0.09, "variants": 3, "priority": 1, "limit": 6,
			"len": 0.24, "peak": 0.7,
			"layers": [
				{"times": 2, "every": 0.11, "jitter": 0.012, "len": 0.09, "bp": [[340.0, 5.0], [820.0, 6.0, 0.5]], "d": 60.0, "gain": 2.4},
				{"src": "sine", "f": [100.0, 48.0], "times": 2, "every": 0.11, "jitter": 0.012, "len": 0.09, "d": 42.0, "drive": 1.8},
				{"times": 2, "every": 0.11, "jitter": 0.012, "len": 0.09, "hp": 900.0, "lp": 2800.0, "d": 130.0, "gain": 0.35}]},
	"hoof_gallop": {"volume": -7.0, "range": 60.0, "pitch": 0.09, "variants": 3, "priority": 2, "limit": 6,
			"len": 0.33, "peak": 0.8,
			"layers": [
				{"times": 3, "every": 0.095, "jitter": 0.012, "len": 0.09, "bp": [[340.0, 5.0], [820.0, 6.0, 0.5]], "d": 50.0, "gain": 2.4},
				{"src": "sine", "f": [100.0, 48.0], "times": 3, "every": 0.095, "jitter": 0.012, "len": 0.09, "d": 42.0, "drive": 1.8},
				{"times": 3, "every": 0.095, "jitter": 0.012, "len": 0.09, "hp": 900.0, "lp": 2800.0, "d": 130.0, "gain": 0.35}]},
	"neigh": {"volume": -8.0, "range": 55.0, "pitch": 0.08, "variants": 2, "priority": 2, "limit": 2,
			"len": 0.9, "peak": 0.7,
			"layers": [
				{"src": "saw", "f": [620.0, 260.0], "vib": [12.0, 0.1], "bp": [[850.0, 3.0], [1900.0, 4.0, 0.5]], "a": 0.04, "r": 0.25, "am": [12.0, 0.6]},
				{"bp": [[1100.0, 2.0]], "a": 0.05, "r": 0.3, "am": [12.0, 0.8], "gain": 0.3},
				{"lp": 1200.0, "at": 0.6, "len": 0.28, "d": 12.0, "gain": 0.3}]},
	"wolf_cry": {"volume": -6.0, "range": 60.0, "pitch": 0.08, "variants": 3, "priority": 3, "limit": 3,
			"len": 0.75, "layers": [
				{"src": "saw", "f": [95.0, 125.0], "len": 0.45, "bp": [[450.0, 3.0], [1100.0, 4.0, 0.6]],
						"a": 0.06, "r": 0.08, "am": [31.0, 0.8]},
				{"src": "saw", "f": [520.0, 270.0], "at": 0.42, "len": 0.24,
						"bp": [[800.0, 3.0], [1700.0, 4.0, 0.6]], "a": 0.012, "d": 9.0, "gain": 1.3},
				{"hp": 800.0, "lp": 3000.0, "at": 0.42, "len": 0.15, "d": 25.0, "gain": 0.3}]},
	"bear_cry": {"volume": -3.0, "range": 75.0, "pitch": 0.06, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.2, "peak": 0.85, "layers": [
				{"src": "saw", "f": [92.0, 58.0], "vib": [5.0, 0.06], "bp": [[310.0, 3.0], [720.0, 4.0, 0.8],
						[1400.0, 5.0, 0.3]], "a": 0.12, "r": 0.35, "am": [24.0, 0.6]},
				{"lp": 900.0, "hp": 100.0, "a": 0.15, "r": 0.4, "am": [24.0, 0.7], "gain": 0.3}]},
	"boar_cry": {"volume": -7.0, "range": 45.0, "pitch": 0.1, "variants": 3, "priority": 2, "limit": 3,
			"len": 0.7,
			"layers": [
				{"src": "saw", "f": [105.0, 72.0], "times": 3, "every": 0.14, "jitter": 0.02, "len": 0.11, "bp": [[380.0, 4.0], [900.0, 5.0, 0.5]], "a": 0.01, "d": 18.0, "am": [41.0, 0.85]},
				{"times": 3, "every": 0.14, "len": 0.1, "bp": [[700.0, 2.0]], "a": 0.01, "d": 25.0, "gain": 0.5},
				{"src": "saw", "f": [380.0, 520.0], "at": 0.43, "len": 0.25, "bp": [[1100.0, 3.0]], "a": 0.04, "r": 0.1, "gain": 0.45, "vib": [23.0, 0.08]}]},
	"deer_cry": {"volume": -9.0, "range": 50.0, "pitch": 0.1, "variants": 3, "priority": 2, "limit": 2,
			"len": 0.45, "peak": 0.65,
			"layers": [
				{"src": "saw", "f": [390.0, 250.0], "vib": [17.0, 0.07], "bp": [[620.0, 4.0], [1500.0, 5.0, 0.5]], "a": 0.02, "d": 6.0, "r": 0.1, "am": [29.0, 0.5]},
				{"bp": [[900.0, 2.0]], "a": 0.02, "d": 10.0, "gain": 0.45}]},
	# --- Objets -------------------------------------------------------------------
	"chest_open": {"volume": -6.0, "range": 30.0, "pitch": 0.05, "variants": 2, "priority": 2, "limit": 3,
			"len": 0.9,
			"layers": [
				{"len": 0.05, "bp": [[1900.0, 9.0], [3100.0, 11.0, 0.5]], "a": 0.0005, "d": 80.0, "gain": 2.0},
				{"src": "saw", "f": [42.0, 78.0], "at": 0.08, "len": 0.5, "bp": [[430.0, 8.0], [1050.0, 10.0, 0.5]], "a": 0.1, "r": 0.1, "am": [11.0, 0.7], "gain": 1.8},
				{"src": "sine", "f": [95.0, 55.0], "at": 0.56, "len": 0.2, "d": 22.0, "drive": 2.0},
				{"at": 0.56, "len": 0.25, "bp": [[240.0, 5.0], [610.0, 7.0, 0.5]], "d": 20.0, "gain": 1.6}]},
	"pickup": {"volume": -9.0, "range": 16.0, "pitch": 0.1, "variants": 3, "priority": 1, "limit": 3,
			"len": 0.18, "peak": 0.55,
			"layers": [
				{"hp": 500.0, "lp": [2600.0, 1100.0], "len": 0.12, "a": 0.012, "d": 26.0},
				{"times": [2, 3], "every": 0.028, "jitter": 0.02, "len": 0.04, "bp": [[2300.0, 12.0], [3700.0, 14.0, 0.5]], "a": 0.0005, "d": 80.0, "gain": 1.0},
				{"src": "sine", "f": [150.0, 90.0], "len": 0.07, "d": 50.0, "gain": 0.5}]},
	"heal": {"volume": -10.0, "range": 14.0, "pitch": 0.08, "variants": 2, "priority": 1, "limit": 1,
			"len": 0.7, "peak": 0.5, "layers": [
				{"times": 3, "every": 0.2, "jitter": 0.05, "len": 0.2, "hp": 900.0, "lp": [2500.0, 5000.0],
						"bell": true}]},
	"land": {"volume": -11.0, "range": 14.0, "pitch": 0.08, "variants": 3, "priority": 1, "limit": 2,
			"len": 0.22, "peak": 0.5, "layers": [
				{"src": "sine", "f": [110.0, 55.0], "d": 22.0, "a": 0.003},
				{"src": "noise", "lp": 900.0, "d": 30.0, "a": 0.004, "gain": 0.6}]},
	"heartbeat": {"volume": -10.0, "range": 1.0, "pitch": 0.0, "variants": 1, "priority": 2, "limit": 1,
			"len": 0.5, "peak": 0.55, "color": 0.0, "layers": [
				{"src": "sine", "f": [75.0, 48.0], "len": 0.2, "d": 20.0, "a": 0.008},
				{"src": "sine", "f": [66.0, 44.0], "at": 0.22, "len": 0.28, "d": 18.0, "a": 0.008, "g": 0.7}]},
	"heal_done": {"volume": -9.0, "range": 14.0, "pitch": 0.05, "variants": 2, "priority": 2, "limit": 1,
			"len": 0.55, "peak": 0.55,
			"layers": [
				{"hp": 350.0, "lp": [1800.0, 3200.0], "len": 0.14, "bell": true, "gain": 0.8},
				{"at": 0.13, "len": 0.06, "bp": [[780.0, 5.0]], "a": 0.001, "d": 60.0, "gain": 2.0},
				{"at": 0.2, "len": 0.34, "bp": [[520.0, 2.0], [1250.0, 2.5, 0.4]], "a": 0.1, "d": 9.0, "r": 0.08}]},
	"trade": {"volume": -8.0, "range": 20.0, "pitch": 0.07, "variants": 3, "priority": 2, "limit": 2,
			"len": 0.5, "peak": 0.6,
			"layers": [
				{"times": [5, 8], "every": 0.045, "jitter": 0.06, "spread": 0.3, "len": 0.09, "bp": [[2900.0, 22.0], [4450.0, 25.0, 0.6], [6100.0, 25.0, 0.3]], "a": 0.0005, "d": 40.0, "gain": 2.0},
				{"hp": 300.0, "lp": 1800.0, "len": 0.25, "a": 0.03, "d": 12.0, "gain": 0.35}]},
	"ping": {"volume": -8.0, "range": 20.0, "pitch": 0.03, "variants": 2, "priority": 2, "limit": 2,
			"len": 0.4, "peak": 0.6,
			"layers": [
				{"len": 0.18, "bp": [[520.0, 18.0], [1270.0, 20.0, 0.4]], "a": 0.0008, "d": 22.0, "gain": 3.0},
				{"at": 0.13, "len": 0.26, "bp": [[660.0, 18.0], [1610.0, 20.0, 0.4]], "a": 0.0008, "d": 16.0, "gain": 3.0}]},
	"alarm": {"volume": -3.0, "range": 75.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 1,
			"len": 0.75, "peak": 0.85, "color": 0.04, "layers": [
				{"src": "saw", "f": [250.0, 330.0], "len": 0.22, "bp": [[750.0, 5.0], [1300.0, 6.0, 0.8],
						[2600.0, 7.0, 0.3]], "a": 0.02, "r": 0.05},
				{"src": "saw", "f": [390.0, 300.0], "at": 0.3, "len": 0.42, "bp": [[620.0, 5.0],
						[1150.0, 6.0, 0.8], [2600.0, 7.0, 0.3]], "a": 0.02, "r": 0.18}]},
	# La grosse cloche du château, à l'ouverture des portes : quatre coups graves. « full » : part de
	# la portée entendue à plein volume ; « open » : les murs ne l'étouffent pas, elle sonne de haut.
	"gates": {"volume": 0.0, "range": 2600.0, "full": 0.09, "open": true, "pitch": 0.0, "variants": 1,
			"priority": 3, "limit": 1, "len": 14.0, "peak": 0.85, "layers": [
				{"src": "sine", "f": 65.0, "times": 4, "every": 2.8, "len": 5.6, "d": 0.5, "gain": 0.7},
				{"src": "sine", "f": 131.0, "times": 4, "every": 2.8, "len": 5.0, "d": 0.8, "gain": 0.6},
				{"src": "sine", "f": 157.0, "times": 4, "every": 2.8, "len": 4.5, "d": 1.0, "gain": 0.7},
				{"src": "sine", "f": 262.0, "times": 4, "every": 2.8, "len": 3.5, "d": 1.3},
				{"hp": 900.0, "times": 4, "every": 2.8, "len": 0.04, "d": 90.0, "gain": 0.5}]},
	# Les vantaux qui grincent, entendus seulement près d'une porte du château.
	"gate_doors": {"volume": -5.0, "range": 70.0, "pitch": 0.0, "variants": 1, "priority": 3, "limit": 1,
			"len": 2.8, "peak": 0.75, "layers": [
				{"src": "saw", "f": [48.0, 78.0], "len": 2.3, "bp": [[320.0, 4.0], [760.0, 6.0, 0.7]],
						"a": 0.3, "r": 0.4, "am": [9.0, 0.75]},
				{"lp": 180.0, "len": 2.5, "a": 0.4, "r": 0.5, "gain": 1.2},
				{"src": "sine", "f": [85.0, 40.0], "at": 2.3, "len": 0.5, "d": 9.0},
				{"lp": 1200.0, "at": 2.3, "len": 0.3, "d": 20.0, "gain": 0.6}]},
	"horn": {"volume": -7.0, "range": 0.0, "pitch": 0.02, "variants": 2, "priority": 3, "limit": 1,
			"len": 1.2, "peak": 0.65, "color": 0.0,
			"layers": [
				{"src": "saw", "f": [146.0, 150.0], "lp": 800.0, "a": 0.12, "r": 0.5, "vib": [5.0, 0.006]},
				{"src": "saw", "f": [219.0, 222.0], "lp": 900.0, "a": 0.16, "r": 0.5, "gain": 0.45},
				{"bp": [[440.0, 2.0]], "a": 0.1, "r": 0.5, "gain": 0.18}]},
	# La cloche du village : deux battements par coup (le serveur la fait sonner).
	"bell": {"volume": -3.0, "range": 260.0, "pitch": 0.01, "variants": 1, "priority": 3, "limit": 3,
			"len": 1.8, "peak": 0.8, "layers": [
				{"src": "sine", "f": [587.0, 584.0], "times": 2, "every": 0.85, "len": 0.9, "d": 3.5},
				{"src": "sine", "f": 1408.0, "times": 2, "every": 0.85, "len": 0.6, "d": 6.0, "gain": 0.5},
				{"src": "sine", "f": 293.0, "times": 2, "every": 0.85, "len": 0.9, "d": 2.8, "gain": 0.7},
				{"hp": 2500.0, "times": 2, "every": 0.85, "len": 0.03, "d": 120.0, "gain": 0.6}]},
	# --- La météorite et le golem de magma : entendus de loin, pas de toute l'île -----
	# Un sifflement grave qui monte pendant la chute.
	"meteor_fall": {"volume": -4.0, "range": 450.0, "pitch": 0.0, "variants": 1, "priority": 3, "limit": 1,
			"len": 6.0, "peak": 0.8, "layers": [
				{"lp": [300.0, 2600.0], "a": 4.5, "r": 0.8, "gain": 0.9},
				{"src": "saw", "f": [52.0, 130.0], "vib": [7.0, 0.04], "lp": 500.0, "a": 4.0, "r": 0.8, "gain": 0.6},
				{"src": "sine", "f": [1500.0, 420.0], "a": 3.5, "r": 1.0, "gain": 0.12}]},
	"meteor_impact": {"volume": 0.0, "range": 550.0, "pitch": 0.0, "variants": 1, "priority": 3, "limit": 1,
			"len": 3.5, "peak": 0.9, "layers": [
				{"src": "sine", "f": [70.0, 24.0], "d": 1.6},
				{"lp": [3000.0, 120.0], "d": 2.2, "gain": 1.1},
				{"hp": 1500.0, "d": 14.0, "gain": 0.5}]},
	"golem_roar": {"volume": 0.0, "range": 360.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.8, "peak": 0.85, "layers": [
				{"src": "saw", "f": [54.0, 36.0], "vib": [5.0, 0.1], "bp": [[170.0, 3.0], [420.0, 4.0, 0.8]],
						"a": 0.2, "r": 0.6, "am": [13.0, 0.7]},
				{"lp": 900.0, "a": 0.1, "r": 0.6, "am": [23.0, 0.8], "gain": 0.6},
				{"src": "sine", "f": [44.0, 26.0], "times": 3, "every": 0.5, "len": 0.45, "d": 8.0, "gain": 1.1}]},
	# --- Mini-boss : on les entend de loin ------------------------------------------
	"troll_roar": {"volume": 0.0, "range": 360.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.6, "peak": 0.85, "layers": [
				{"src": "saw", "f": [70.0, 48.0], "vib": [6.0, 0.08], "bp": [[240.0, 3.0], [600.0, 4.0, 0.8],
						[1100.0, 5.0, 0.4]], "a": 0.15, "r": 0.5, "am": [19.0, 0.6]},
				{"src": "sine", "f": [55.0, 30.0], "times": 3, "every": 0.45, "len": 0.4, "d": 9.0, "gain": 1.1},
				{"lp": 500.0, "a": 0.2, "r": 0.5, "gain": 0.4}]},
	# Le troll des épaves : une corne de brume sur des chaînes. Celui des clochers : le glas.
	"wreck_roar": {"volume": 0.0, "range": 360.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.6, "peak": 0.68, "layers": [
				{"src": "saw", "f": [92.0, 74.0], "vib": [4.0, 0.04], "lp": 650.0, "a": 0.2, "r": 0.5},
				{"src": "saw", "f": [69.0, 55.0], "lp": 500.0, "a": 0.25, "r": 0.5, "gain": 0.8},
				{"hp": 2500.0, "times": 4, "every": 0.3, "len": 0.08, "d": 40.0, "gain": 0.5}]},
	"bell_roar": {"volume": 0.0, "range": 360.0, "pitch": 0.03, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.8, "peak": 0.85, "layers": [
				{"src": "sine", "f": 196.0, "times": 2, "every": 0.7, "len": 1.0, "d": 3.5},
				{"src": "sine", "f": 233.0, "times": 2, "every": 0.7, "len": 0.9, "d": 4.0, "gain": 0.7},
				{"src": "sine", "f": 523.0, "times": 2, "every": 0.7, "len": 0.6, "d": 6.0, "gain": 0.45},
				{"src": "saw", "f": [70.0, 50.0], "lp": 400.0, "a": 0.2, "r": 0.5, "gain": 0.6}]},
	# --- Les dragons (world/dragon_catalog.gd) ----------------------------------------
	# Leurs voix (DRAGON_VOICES), faites par tools/sounds/dragon_tongue.py. Le cri d'arrivée est entendu de toute l'île.
	# Le Vieux Roi des glaces : rauque, usé.
	"frost_cry": {"volume": 0.0, "range": 0.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 6.2, "peak": 0.85, "layers": DRAGON_THROAT},
	"frost_word": {"volume": 0.0, "range": 420.0, "pitch": 0.02, "variants": 2, "priority": 3, "limit": 1,
			"len": 1.8, "peak": 0.85, "layers": DRAGON_THROAT},
	"frost_might": {"volume": 0.0, "range": 600.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 3.4, "peak": 0.85, "layers": DRAGON_THROAT},
	"frost_roar": {"volume": 0.0, "range": 900.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 2.4, "peak": 0.85, "layers": DRAGON_THROAT},
	"frost_hurt": {"volume": -2.0, "range": 260.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 1,
			"len": 0.9, "peak": 0.80, "layers": DRAGON_THROAT},
	"frost_death": {"volume": 0.0, "range": 900.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 4.2, "peak": 0.85, "layers": DRAGON_THROAT},
	# Le Dragon des aurores : il chante à deux voix.
	"aurora_cry": {"volume": 0.0, "range": 0.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 6.0, "peak": 0.85, "layers": DRAGON_THROAT},
	"aurora_word": {"volume": 0.0, "range": 420.0, "pitch": 0.02, "variants": 2, "priority": 3, "limit": 1,
			"len": 1.6, "peak": 0.85, "layers": DRAGON_THROAT},
	"aurora_might": {"volume": 0.0, "range": 600.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 3.2, "peak": 0.85, "layers": DRAGON_THROAT},
	"aurora_roar": {"volume": 0.0, "range": 900.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 2.2, "peak": 0.85, "layers": DRAGON_THROAT},
	"aurora_hurt": {"volume": -2.0, "range": 260.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 1,
			"len": 0.9, "peak": 0.80, "layers": DRAGON_THROAT},
	"aurora_death": {"volume": 0.0, "range": 900.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 4.2, "peak": 0.85, "layers": DRAGON_THROAT},
	# Le Dormeur sous la colline : une voix de roche.
	"hill_cry": {"volume": 0.0, "range": 0.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 6.6, "peak": 0.85, "layers": DRAGON_THROAT},
	"hill_word": {"volume": 0.0, "range": 420.0, "pitch": 0.02, "variants": 2, "priority": 3, "limit": 1,
			"len": 1.9, "peak": 0.85, "layers": DRAGON_THROAT},
	"hill_might": {"volume": 0.0, "range": 600.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 3.2, "peak": 0.85, "layers": DRAGON_THROAT},
	"hill_roar": {"volume": 0.0, "range": 900.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 2.4, "peak": 0.85, "layers": DRAGON_THROAT},
	"hill_hurt": {"volume": -2.0, "range": 260.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 1,
			"len": 0.9, "peak": 0.80, "layers": DRAGON_THROAT},
	"hill_death": {"volume": 0.0, "range": 900.0, "pitch": 0.00, "variants": 1, "priority": 3, "limit": 1,
			"len": 4.4, "peak": 0.85, "layers": DRAGON_THROAT},
	"dragon_wings": {"volume": -5.0, "range": 400.0, "pitch": 0.05, "variants": 2, "priority": 2, "limit": 2,
			"len": 1.1, "peak": 0.75, "layers": [
				{"lp": [700.0, 150.0], "a": 0.15, "d": 6.0, "r": 0.2}]},
	"dragon_breath": {"volume": -1.0, "range": 200.0, "pitch": 0.05, "variants": 1, "priority": 3, "limit": 1,
			"len": 2.2, "peak": 0.8, "layers": [
				{"hp": 600.0, "lp": [5000.0, 2000.0], "a": 0.15, "r": 0.6}]},
	"dragon_bite": {"volume": -2.0, "range": 90.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 0.6, "peak": 0.85, "layers": [
				{"hp": 900.0, "len": 0.05, "d": 80.0},
				{"src": "sine", "f": [120.0, 45.0], "d": 12.0}]},
	"dragon_tail": {"volume": -2.0, "range": 90.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 0.8, "peak": 0.8, "layers": [
				{"lp": [300.0, 1500.0], "bell": true, "len": 0.4},
				{"src": "sine", "f": [90.0, 35.0], "at": 0.3, "len": 0.45, "d": 9.0}]},
	"dragon_stomp": {"volume": 0.0, "range": 260.0, "pitch": 0.05, "variants": 1, "priority": 3, "limit": 2,
			"len": 1.4, "peak": 0.85, "layers": [
				{"src": "sine", "f": [70.0, 28.0], "d": 5.0},
				{"lp": 500.0, "d": 6.0, "gain": 0.8}]},
	# Une statue répond juste : une note de cristal ; faux : la pierre gronde.
	"echo_chime": {"volume": -3.0, "range": 70.0, "pitch": 0.0, "variants": 1, "priority": 3, "limit": 2,
			"len": 1.6, "peak": 0.7, "layers": [
				{"src": "sine", "f": 660.0, "d": 3.0}, {"src": "sine", "f": 1320.0, "d": 4.5, "gain": 0.4},
				{"src": "sine", "f": 1985.0, "d": 6.0, "gain": 0.2}, {"hp": 3000.0, "len": 0.03, "d": 120.0, "gain": 0.4}]},
	# Pouvoirs. L'autel : son appel discret, une note par pierre pendant la prière, le don.
	"altar_hum": {"volume": -9.0, "range": 34.0, "pitch": 0.0, "variants": 1, "priority": 1, "limit": 2,
			"len": 3.4, "peak": 0.5, "layers": [
				{"src": "sine", "f": 196.0, "a": 0.9, "r": 1.7},
				{"src": "sine", "f": 392.0, "a": 1.1, "r": 1.6, "gain": 0.4},
				{"src": "sine", "f": 523.0, "a": 1.4, "r": 1.4, "gain": 0.25}]},
	"prayer": {"volume": -7.0, "range": 40.0, "pitch": 0.0, "variants": 1, "priority": 2, "limit": 6,
			"len": 1.7, "peak": 0.6, "layers": [
				{"src": "sine", "f": 392.0, "a": 0.02, "d": 2.0, "r": 0.8},
				{"src": "sine", "f": 1082.0, "a": 0.01, "d": 5.0, "gain": 0.2}]},
	"power_gain": {"volume": -3.0, "range": 70.0, "pitch": 0.0, "variants": 1, "priority": 3, "limit": 3,
			"len": 3.0, "peak": 0.75, "layers": [
				{"src": "sine", "f": 261.6, "d": 1.2, "r": 1.4},
				{"src": "sine", "f": 523.3, "d": 1.6, "r": 1.4, "gain": 0.5},
				{"src": "sine", "f": 784.0, "at": 0.07, "d": 2.2, "gain": 0.3},
				{"lp": [1700.0, 400.0], "len": 0.7, "d": 5.0, "gain": 0.3}]},
	# Le Dash perce la brume, le Sprint prend le vent. Le Bond est le saut de tous : à peine plus
	# fort qu'un pas de course, il ne trahit pas plus loin.
	"dash": {"volume": -5.0, "range": 34.0, "pitch": 0.06, "variants": 3, "priority": 2, "limit": 4,
			"len": 0.5, "peak": 0.7, "layers": [
				{"hp": 300.0, "lp": [5000.0, 600.0], "a": 0.01, "d": 7.0}]},
	"sprint": {"volume": -6.0, "range": 34.0, "pitch": 0.05, "variants": 2, "priority": 2, "limit": 3,
			"len": 1.6, "peak": 0.65, "layers": [
				{"hp": 120.0, "lp": [1800.0, 500.0], "a": 0.14, "r": 1.1}]},
	"leap": {"volume": -13.0, "range": 24.0, "pitch": 0.1, "variants": 3, "priority": 1, "limit": 4,
			"len": 0.42, "peak": 0.5, "layers": [
				{"hp": 150.0, "lp": [700.0, 2000.0], "a": 0.03, "r": 0.28}]},
	# Boule de feu : l'incantation dure celle de POWERS.fire, puis le lancer et l'explosion.
	"fire_cast": {"volume": -4.0, "range": 55.0, "pitch": 0.03, "variants": 2, "priority": 3, "limit": 3,
			"len": 0.8, "peak": 0.75, "layers": [
				{"lp": [200.0, 2600.0], "hp": 90.0, "a": 0.6, "r": 0.05}]},
	"fire_throw": {"volume": -3.0, "range": 55.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 3,
			"len": 1.0, "peak": 0.8, "layers": [
				{"lp": [2600.0, 300.0], "a": 0.02, "d": 3.0, "r": 0.5}]},
	"fire_boom": {"volume": 0.0, "range": 130.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 3,
			"len": 2.2, "peak": 0.85, "layers": [
				{"src": "sine", "f": [110.0, 32.0], "d": 5.0, "drive": 2.0},
				{"lp": [2500.0, 250.0], "d": 3.0, "r": 0.9, "gain": 1.1}]},
	"echo_wrong": {"volume": -2.0, "range": 70.0, "pitch": 0.04, "variants": 1, "priority": 3, "limit": 1,
			"len": 1.3, "peak": 0.8, "layers": [
				{"src": "saw", "f": [70.0, 44.0], "bp": [[200.0, 3.0], [480.0, 4.0, 0.6]], "a": 0.02, "r": 0.6, "am": [13.0, 0.7]},
				{"lp": 400.0, "a": 0.01, "d": 5.0, "gain": 0.8}]},
	# La glace qui se fend : la porte du sentier, l'œuf.
	"ice_crack": {"volume": -1.0, "range": 260.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 2.4, "peak": 0.8, "layers": [
				{"src": "noise", "times": [9, 14], "every": 0.14, "jitter": 0.5, "len": 0.05, "hp": 2500.0, "d": 70.0},
				{"src": "sine", "times": [5, 8], "every": 0.25, "jitter": 0.5, "f": [2400.0, 900.0], "len": 0.09, "d": 40.0, "gain": 0.35},
				{"lp": [900.0, 200.0], "at": 0.3, "len": 2.0, "a": 0.3, "r": 0.8, "gain": 0.7}]},
	"egg_crack": {"volume": -4.0, "range": 70.0, "pitch": 0.08, "variants": 2, "priority": 3, "limit": 2,
			"len": 0.5, "peak": 0.75, "layers": [
				{"src": "noise", "times": [4, 6], "every": 0.05, "jitter": 0.5, "len": 0.03, "hp": 1800.0, "d": 90.0},
				{"src": "sine", "f": [320.0, 140.0], "len": 0.2, "d": 22.0, "gain": 0.6}]},
	"spell_roar": {"volume": -1.0, "range": 360.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.4, "peak": 0.8, "layers": [
				{"src": "sine", "f": [180.0, 720.0], "vib": [13.0, 0.08], "a": 0.3, "r": 0.5},
				{"src": "tri", "f": [271.0, 1080.0], "a": 0.3, "r": 0.5, "gain": 0.5},
				{"src": "sine", "f": [90.0, 40.0], "at": 0.9, "len": 0.5, "d": 7.0, "gain": 1.2},
				{"bp": [[2400.0, 4.0]], "a": 0.5, "r": 0.5, "gain": 0.7}]},
	"knight_clang": {"volume": -1.0, "range": 360.0, "pitch": 0.05, "variants": 2, "priority": 3, "limit": 2,
			"len": 1.5, "peak": 0.85, "layers": [
				{"src": "saw", "f": [147.0, 110.0], "lp": 900.0, "a": 0.1, "r": 0.5},
				{"src": "sine", "f": 523.0, "times": 3, "every": 0.38, "len": 0.5, "d": 8.0},
				{"src": "sine", "f": 1397.0, "times": 3, "every": 0.38, "len": 0.4, "d": 10.0, "gain": 0.7},
				{"hp": 2000.0, "times": 3, "every": 0.38, "len": 0.05, "d": 80.0, "gain": 0.8}]},
	"hover": {"volume": -22.0, "range": 0.0, "pitch": 0.08, "variants": 2, "priority": 2, "limit": 1,
			"len": 0.04, "peak": 0.35,
			"layers": [
				{"bp": [[1700.0, 3.0]], "a": 0.0008, "d": 160.0}]},
	"click": {"volume": -12.0, "range": 0.0, "pitch": 0.06, "variants": 2, "priority": 3, "limit": 2,
			"len": 0.06, "peak": 0.5,
			"layers": [
				{"bp": [[850.0, 6.0], [2100.0, 8.0, 0.5]], "a": 0.0006, "d": 110.0, "gain": 2.0},
				{"hp": 2500.0, "len": 0.008, "a": 0.0004, "d": 350.0, "gain": 0.4}]},
}

## Ambiances : des boucles, chacune dosée par une mesure de la partie (« level »).
const LOOPS := {
	"wind": {"volume": -14.0, "level": "wind", "loop": true, "len": 8.0, "rate": 11025, "rms": 0.12, "layers": [
			{"lp": 420.0, "hp": 60.0, "am": [0.25, 0.7]},
			{"bp": [[520.0, 2.5]], "am": [0.375, 0.95], "gain": 0.7}]},
	"sea": {"volume": -11.0, "level": "sea", "loop": true, "len": 8.0, "rate": 11025, "rms": 0.13, "layers": [
			{"lp": 650.0, "hp": 70.0, "am": [0.25, 0.75], "gain": 1.4},
			{"times": 2, "every": 4.0, "jitter": 0.5, "len": 3.2, "hp": 600.0, "lp": [3800.0, 900.0],
					"a": 1.1, "d": 1.4, "r": 0.8, "gain": 0.9}]},
	"rain": {"volume": -12.0, "level": "rain", "loop": true, "len": 4.0, "rate": 22050, "rms": 0.12, "layers": [
			{"hp": 1400.0, "lp": 7000.0},
			{"src": "sine", "times": 110, "every": 0.036, "jitter": 0.1, "spread": 0.5, "f": [1900.0, 2900.0],
					"len": 0.014, "d": 300.0, "gain": 0.3}]},
	"birds": {"volume": -18.0, "level": "birds", "loop": true, "len": 8.0, "rate": 22050, "rms": 0.05, "layers": [
			{"src": "sine", "times": 3, "every": 0.11, "at": 0.4, "f": [3100.0, 4300.0], "len": 0.08, "a": 0.02, "d": 20.0},
			{"src": "sine", "times": 4, "every": 0.09, "at": 3.1, "f": [3900.0, 3200.0], "len": 0.06, "a": 0.015, "d": 25.0},
			{"src": "sine", "times": 2, "every": 0.32, "at": 5.0, "f": [2300.0, 2750.0], "vib": [30.0, 0.04],
					"len": 0.22, "a": 0.04, "d": 8.0, "gain": 0.8},
			{"src": "sine", "times": 3, "every": 0.14, "at": 6.6, "f": [4600.0, 3600.0], "len": 0.07, "a": 0.015,
					"d": 25.0, "gain": 0.4},
			{"hp": 100.0, "lp": 500.0, "gain": 0.03}]},
	"crickets": {"volume": -19.0, "level": "crickets", "loop": true, "len": 4.0, "rate": 22050, "rms": 0.06, "layers": [
			{"src": "sine", "times": 8, "every": 0.5, "f": 4600.0, "len": 0.22, "am": [32.0, 1.0], "a": 0.02,
					"r": 0.04},
			{"src": "sine", "times": 6, "every": 0.6667, "at": 0.23, "f": 4150.0, "len": 0.18, "am": [26.0, 1.0],
					"a": 0.02, "r": 0.04, "gain": 0.4}]},
	"fire": {"volume": -13.0, "level": "fire", "loop": true, "len": 8.0, "rate": 22050, "rms": 0.07, "layers": [
			{"lp": 500.0, "hp": 80.0, "am": [0.375, 0.5]},
			{"src": "noise", "times": 60, "every": 0.13, "jitter": 0.1, "spread": 0.5, "len": 0.006, "hp": 1500.0,
					"d": 500.0, "gain": 1.4}]},
	"village": {"volume": -17.0, "level": "village", "loop": true, "len": 8.0, "rate": 11025, "rms": 0.08, "layers": [
			{"src": "saw", "times": 34, "every": 0.23, "jitter": 0.3, "spread": 0.3, "f": [135.0, 115.0],
					"len": 0.18, "bp": [[520.0, 4.0], [1100.0, 5.0, 0.5]], "bell": true},
			{"src": "saw", "times": 22, "every": 0.36, "jitter": 0.4, "spread": 0.25, "f": [215.0, 240.0],
					"len": 0.15, "bp": [[700.0, 4.0], [1600.0, 5.0, 0.4]], "bell": true, "gain": 0.7},
			{"lp": 500.0, "hp": 120.0, "gain": 0.06}]},
	"forge": {"volume": -18.0, "level": "forge", "loop": true, "len": 6.0, "rate": 22050, "rms": 0.05, "layers": [
			{"src": "sine", "times": 4, "every": 0.62, "at": 0.3, "f": 1180.0, "len": 0.45, "d": 11.0},
			{"src": "sine", "times": 4, "every": 0.62, "at": 0.3, "f": 2870.0, "len": 0.3, "d": 15.0, "gain": 0.6},
			{"times": 4, "every": 0.62, "at": 0.3, "len": 0.03, "hp": 1500.0, "d": 120.0, "gain": 0.6},
			{"src": "sine", "times": 3, "every": 0.62, "at": 3.7, "f": 1210.0, "len": 0.45, "d": 11.0, "gain": 0.8},
			{"times": 3, "every": 0.62, "at": 3.7, "len": 0.03, "hp": 1500.0, "d": 120.0, "gain": 0.5},
			{"lp": 260.0, "gain": 0.12, "am": [0.5, 0.6]}]},
	"mist": {"volume": -10.0, "level": "mist", "loop": true, "len": 8.0, "rate": 11025, "rms": 0.12, "layers": [
			{"src": "sine", "f": 62.0, "gain": 0.45},
			{"src": "sine", "f": 65.5, "gain": 0.45},
			{"src": "tri", "f": 93.0, "gain": 0.2, "am": [0.375, 0.9]},
			{"bp": [[310.0, 9.0]], "am": [0.25, 0.85], "gain": 1.6},
			{"bp": [[465.0, 11.0]], "am": [0.5, 0.95], "gain": 1.2}]},
	# Les rafales de la montée du dragon (world/dragon_wind.gd) : leur souffle, et le hurlement qui les annonce.
	"gust": {"volume": -6.0, "level": "gust", "fade": 0.3, "loop": true, "len": 8.0, "rate": 22050, "rms": 0.15,
			"layers": [
				{"hp": 90.0, "lp": 1500.0, "am": [0.375, 0.5]},
				{"bp": [[720.0, 1.6]], "am": [0.625, 0.6], "gain": 0.6}]},
	"howl": {"volume": -12.0, "level": "howl", "fade": 0.3, "loop": true, "len": 8.0, "rate": 22050, "rms": 0.1,
			"layers": [
				{"bp": [[540.0, 14.0]], "am": [0.25, 0.7], "gain": 1.5},
				{"bp": [[810.0, 16.0]], "am": [0.375, 0.9], "gain": 0.7}]},
}

## Gouttes des cavernes (cave_drips.gd). every : secondes entre deux ; around : distance à
## l'auditeur (m) ; gain : force au hasard ; check : dehors, on regarde si souvent (s).
const DRIPS := {"sound": "drip", "every": [0.5, 2.8], "around": [2.0, 14.0], "gain": [0.45, 1.0],
		"tries": 8, "check": 0.5}

## Dosage des ambiances (ambient_sounds.gd).
const AMBIENCE := {
	"fade": 2.5,          ## secondes pour passer de rien à plein
	"shore": 0.14,        ## plus loin dans les terres, on n'entend plus la mer
	"wind_base": 0.3,     ## vent au niveau de la mer
	"wind_height": 130.0, ## altitude qui ajoute un vent plein
	"wind_rain": 0.3,     ## vent ajouté par la pluie
	"birds_shore": 0.25,  ## part des oiseaux qui restent sur la plage
	"birds_from": 0.03,   ## à partir d'ici vers les terres, ils se font plus nombreux...
	"birds_full": 0.16,   ## ... jusqu'à plein ici
	"birds_rain": 2.0,    ## la pluie les fait taire (à 1 / ceci, plus un)
	"crickets_rain": 1.5, ## de même pour les grillons
	"village_near": -10.0,## plein volume à cette distance du bord d'un village (dedans)
	"village_far": 45.0,  ## le murmure porte à cette distance d'un village
	"village_night": 0.35,## la nuit, le village se tait presque
	"forge_tier": 2,      ## niveau de village qui a une forge
	"forge_near": -20.0,  ## comme village_near
	"forge_far": 30.0,
	"mist_near": 60.0,    ## la brume gronde à cette distance de son bord
	"fire_near": 2.0,     ## plein volume à cette distance d'un feu
	"fire_far": 16.0,     ## on ne l'entend plus au-delà
	"fire_night": 0.3,    ## part de nuit à partir de laquelle les feux du soir brûlent
	"indoor": 0.4,        ## dehors, entendu de l'intérieur
	"cave": 0.15,         ## dehors, entendu du fond d'une caverne
}

## Sons d'armes : élan et impact. Une arme absente d'ici prend « default ».
const WEAPON_SOUNDS := {
	"default": {"swing": "swing_medium", "hit": "hit_blade"},
	"fists": {"swing": "swing_light", "hit": "hit_blunt"},
	"dagger": {"swing": "swing_light", "hit": "hit_blade"},
	"sword": {"swing": "swing_medium", "hit": "hit_blade"},
	"lordblade": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"troll_club": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"wreck_club": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"bell_club": {"swing": "swing_heavy", "hit": "hit_mace"},
	"leech_blade": {"swing": "swing_light", "hit": "hit_blade"},
	"frost_blade": {"swing": "swing_light", "hit": "hit_blade"},
	"axe": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"mace": {"swing": "swing_heavy", "hit": "hit_mace"},
	"spear": {"swing": "swing_thrust", "hit": "hit_blade"},
	"warhammer": {"swing": "swing_heavy", "hit": "hit_mace"},
	"halberd": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"cutlass": {"swing": "swing_light", "hit": "hit_blade"},
	"menhir_hammer": {"swing": "swing_heavy", "hit": "hit_mace"},
	"thorn_sword": {"swing": "swing_medium", "hit": "hit_blade"},
	"ninth_blade": {"swing": "swing_light", "hit": "hit_blade"},
	"obsidian_axe": {"swing": "swing_heavy", "hit": "hit_heavy"},
	"aurora_spear": {"swing": "swing_thrust", "hit": "hit_blade"},
	"spyglass": {"swing": "", "hit": ""},
	"bow": {"swing": "", "shot": "bow_release", "hit": "hit_arrow"},
	"crossbow": {"swing": "", "shot": "crossbow", "hit": "hit_arrow"},
	"lute": {"swing": "", "hit": ""}, # il ne frappe pas : son seul son est sa musique
	"fangs": {"swing": "", "hit": "hit_blunt"},
	"claws": {"swing": "", "hit": "hit_heavy"},
	"tusks": {"swing": "", "hit": "hit_blunt"},
}

## Cris des bêtes : « cry » quand elle attaque, est touchée ou meurt ; « flee » quand elle
## détale ; « charge » quand elle se met à courir pour attaquer ; « death » (sinon « cry »)
## quand elle meurt. Une bête absente est muette.
const ANIMAL_SOUNDS := {
	"wolf": {"cry": "wolf_cry", "charge": "wolf_cry"},
	"bear": {"cry": "bear_cry", "charge": "bear_cry"},
	"boar": {"cry": "boar_cry", "charge": "boar_cry"},
	"deer": {"cry": "deer_cry", "flee": "deer_cry"},
	"pony": {"cry": "neigh"},
	"horse": {"cry": "neigh"},
	"courser": {"cry": "neigh"},
	"warhorse": {"cry": "neigh"},
	"troll": {"cry": "bear_cry"},
	"troll_epaves": {"cry": "bear_cry"},
	"troll_clochers": {"cry": "bear_cry"},
	"sorcerer": {"cry": "spell_roar"},
	"sorcerer_raven": {"cry": "spell_roar"},
	"cursed_knight": {"cry": "block"},
	"knight_thorns": {"cry": "block"},
	"knight_swords": {"cry": "block"},
	"mist_dragon": {"cry": "frost_hurt", "death": "frost_death"},
	"aurora_dragon": {"cry": "aurora_hurt", "death": "aurora_death"},
	"hill_dragon": {"cry": "hill_hurt", "death": "hill_death"},
}
## La langue des dragons (docs/sons.md) : pour chacun, moment -> [son, mot écrit à l'écran]. cry : il s'éveille, toute l'île
## l'entend ; word, might : le mot qu'il crie en préparant une attaque (« shout », MOVE_SOUNDS) ; roar : il rugit, pendant
## le combat et en quittant le sol. Sa douleur et sa mort : ANIMAL_SOUNDS.
const DRAGON_VOICES := {
	"mist_dragon": {"cry": ["frost_cry", "Vhoraskan"], "word": ["frost_word", "Ivernor"],
			"might": ["frost_might", "Krandevôr"], "roar": ["frost_roar", ""]},
	"aurora_dragon": {"cry": ["aurora_cry", "Élounaï"], "word": ["aurora_word", "Loumaïné"],
			"might": ["aurora_might", "Nouïvalé"], "roar": ["aurora_roar", ""]},
	"hill_dragon": {"cry": ["hill_cry", "Mougrondan"], "word": ["hill_word", "Gravandour"],
			"might": ["hill_might", "Tombargon"], "roar": ["hill_roar", ""]},
}
## Le boss caché : nouvelle (MatchClient.dragon_news) -> ce que crie le dragon, ou un autre son.
const VOICE_NEWS := {"dragon_cry": "cry", "dragon_roar": "roar"}
const DRAGON_SOUNDS := {"echo": "echo_chime", "echo_wake": "echo_wrong", "dragon_gate": "ice_crack", "egg": "egg_crack"}
## Mini-boss : le fracas entendu de loin à chacune de leurs attaques.
const BOSS_SOUNDS := {"troll": "troll_roar", "troll_epaves": "wreck_roar",
		"troll_clochers": "bell_roar", "sorcerer": "spell_roar", "sorcerer_raven": "spell_roar",
		"cursed_knight": "knight_clang", "knight_thorns": "knight_clang", "knight_swords": "knight_clang",
		"lord": "knight_clang", "magma_golem": "golem_roar"}
## Attaque de boss annoncée (boss_catalog.gd) -> son, « lead » secondes avant qu'elle porte. shout : le mot qu'un dragon crie
## dès l'annonce (DRAGON_VOICES) : qui le connaît sait ce qui vient.
const MOVE_SOUNDS := {
	"dragon_blizzard": {"sound": "dragon_wings", "lead": 0.3},
	"dragon_waves": {"sound": "dragon_wings", "lead": 0.3},
	"dragon_sweepbreath": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"dragon_glaciers": {"sound": "dragon_bite", "lead": 0.2},
	"dragon_crown": {"sound": "dragon_stomp", "lead": 0.05},
	"dragon_encircle": {"sound": "dragon_wings", "lead": 0.3},
	"dragon_lash": {"sound": "dragon_tail", "lead": 0.35},
	"dragon_avalanche": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"dragon_breath": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"dragon_bite": {"sound": "dragon_bite", "lead": 0.2},
	"dragon_tail": {"sound": "dragon_tail", "lead": 0.35},
	"dragon_pounce": {"sound": "dragon_stomp", "lead": 0.05},
	"dragon_slam": {"sound": "dragon_stomp", "lead": 0.05},
	"dragon_claw": {"sound": "dragon_bite", "lead": 0.2},
	"dragon_backclaw": {"sound": "dragon_tail", "lead": 0.35},
	"dragon_wings": {"sound": "dragon_wings", "lead": 0.3},
	"dragon_fork": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"dragon_stomp": {"sound": "dragon_stomp", "lead": 0.05},
	"dragon_rift": {"sound": "dragon_bite", "lead": 0.2},
	"dragon_cage": {"sound": "dragon_stomp", "lead": 0.05},
	"dragon_hail": {"sound": "dragon_stomp", "lead": 0.05},
	# Les propres attaques des boss 22 à 25 : pierre, verre, ailes, lames, glace, aurores.
	"menhir_fall": {"sound": "dragon_stomp", "lead": 0.05},
	"menhir_ring": {"sound": "dragon_stomp", "lead": 0.05},
	"menhir_crush": {"sound": "dragon_stomp", "lead": 0.05},
	"menhir_roll": {"sound": "dragon_stomp", "lead": 0.05},
	"menhir_roll2": {"sound": "dragon_stomp", "lead": 0.05},
	"menhir_rows": {"sound": "dragon_stomp", "lead": 0.05},
	"rune_wells": {"sound": "echo_chime", "lead": 0.1},
	"rune_flood": {"sound": "fire_boom", "lead": 0.05},
	"moss_log": {"sound": "swing_heavy", "lead": 0.15},
	"moss_roots": {"sound": "egg_crack", "lead": 0.1},
	"moss_brambles": {"sound": "egg_crack", "lead": 0.1},
	"moss_spores": {"sound": "echo_wrong", "lead": 0.2},
	"moss_grove": {"sound": "egg_crack", "lead": 0.1},
	"wreck_anchor": {"sound": "swing_heavy", "lead": 0.15},
	"wreck_tide": {"sound": "dragon_breath", "lead": 0.3},
	"wreck_surf": {"sound": "dragon_wings", "lead": 0.3},
	"wreck_whirlpool": {"sound": "dragon_wings", "lead": 0.3},
	"wreck_net": {"sound": "swing_heavy", "lead": 0.15},
	"bell_toll": {"sound": "bell", "lead": 0.1},
	"bell_panes": {"sound": "echo_chime", "lead": 0.1},
	"bell_rose": {"sound": "echo_chime", "lead": 0.1},
	"bell_wax": {"sound": "fire_cast", "lead": 0.1},
	"bell_rays": {"sound": "bell", "lead": 0.1},
	"raven_dive": {"sound": "wings", "lead": 0.4},
	"raven_dive2": {"sound": "wings", "lead": 0.4},
	"raven_storm": {"sound": "wings", "lead": 0.4},
	"raven_feathers": {"sound": "swing_thrust", "lead": 0.1},
	"raven_drain": {"sound": "echo_wrong", "lead": 0.2},
	"raven_wisps": {"sound": "fire_cast", "lead": 0.1},
	"raven_eclipse": {"sound": "fire_boom", "lead": 0.05},
	"tomb_slab": {"sound": "dragon_stomp", "lead": 0.05},
	"tomb_shards": {"sound": "egg_crack", "lead": 0.1},
	"tomb_shards2": {"sound": "egg_crack", "lead": 0.1},
	"tomb_rays": {"sound": "echo_chime", "lead": 0.1},
	"tomb_rows": {"sound": "dragon_stomp", "lead": 0.05},
	"tomb_light": {"sound": "bell", "lead": 0.1},
	"thorn_snare": {"sound": "egg_crack", "lead": 0.1},
	"thorn_hedge": {"sound": "egg_crack", "lead": 0.1},
	"thorn_garden": {"sound": "egg_crack", "lead": 0.1},
	"thorn_whip": {"sound": "dragon_tail", "lead": 0.35},
	"thorn_bloom": {"sound": "dash", "lead": 0.1},
	"thorn_bloom2": {"sound": "dash", "lead": 0.1},
	"nine_fall": {"sound": "knight_clang", "lead": 0.05},
	"nine_fan": {"sound": "swing_thrust", "lead": 0.1},
	"nine_wheel": {"sound": "swing_heavy", "lead": 0.15},
	"nine_vanish": {"sound": "dash", "lead": 0.1},
	"nine_backstab": {"sound": "swing_heavy", "lead": 0.15},
	"nine_grid": {"sound": "knight_clang", "lead": 0.05},
	"nine_fire": {"sound": "fire_cast", "lead": 0.1},
	"glass_rows": {"sound": "ice_crack", "lead": 0.1},
	"glass_mane": {"sound": "egg_crack", "lead": 0.1},
	"glass_mane2": {"sound": "egg_crack", "lead": 0.1},
	"glass_tears": {"sound": "egg_crack", "lead": 0.1},
	"glass_whorl": {"sound": "ice_crack", "lead": 0.1},
	"glass_flood": {"sound": "fire_boom", "lead": 0.05},
	"king_harpoons": {"sound": "ice_crack", "lead": 0.1},
	"king_ridges": {"sound": "ice_crack", "lead": 0.1},
	"king_frost": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"king_crystals": {"sound": "ice_crack", "lead": 0.1},
	"king_roar": {"sound": "ice_crack", "lead": 0.1, "shout": "might"},
	"aurora_curtains": {"sound": "echo_chime", "lead": 0.1},
	"aurora_stars": {"sound": "echo_chime", "lead": 0.1},
	"aurora_whorl": {"sound": "dragon_wings", "lead": 0.3},
	"aurora_trail": {"sound": "dragon_breath", "lead": 0.3, "shout": "word"},
	"aurora_night": {"sound": "fire_boom", "lead": 0.05, "shout": "might"},
	"hill_rocks": {"sound": "dragon_stomp", "lead": 0.05},
	"hill_pines": {"sound": "dragon_tail", "lead": 0.2},
	"hill_stones": {"sound": "dragon_stomp", "lead": 0.05},
	"hill_crush": {"sound": "dragon_stomp", "lead": 0.05},
	"hill_roots": {"sound": "egg_crack", "lead": 0.1},
	"hill_bury": {"sound": "dragon_stomp", "lead": 0.05, "shout": "might"},
}
## Boss essoufflé (MatchClient.boss_rested) : son halètement, toutes les « every » secondes.
const PANT := {"sound": "boss_pant", "every": 0.77}
## Bête en vol -> son de ses battements d'ailes, un toutes les « every » secondes.
const WINGBEATS := {"mist_dragon": {"sound": "dragon_wings", "every": 1.85},
		"aurora_dragon": {"sound": "dragon_wings", "every": 1.85}, "hill_dragon": {"sound": "dragon_wings", "every": 1.85}}
const ECHO_STEP := 1.26 ## d'une statue à la suivante, la note monte d'une tierce
const FLEE_SPEED := 4.0 ## au-delà, une bête court : elle charge ou elle fuit
const CRY_REST := 4.0   ## secondes avant qu'une même bête ne crie de nouveau en courant

## Pas. La cadence suit celle des jambes à l'écran : (base + par_speed × vitesse) / PI pas
## par seconde. gain et reach (portée) multiplient ceux du son de sol.
const STEPS := {
	"base": 4.0, "per_speed": 1.1, "min_speed": 0.6,
	"crouch": {"gain": 0.12, "reach": 0.12},  ## accroupi : presque muet, à 3 m au plus
	"walk": {"gain": 0.65, "reach": 0.8},
	"run": {"gain": 1.0, "reach": 1.25},
	"run_speed": 5.5,
}
## Sol (surface.gd) -> son du pas. L'allure change la cadence, le volume et la portée.
const STEP_SURFACES := {"grass": "step_grass", "sand": "step_sand", "stone": "step_stone",
		"wood": "step_wood", "water": "step_water", "earth": "step_earth"}
## Gestes et événements : quel son, pour quoi.
const EVENTS := {
	"roll": "roll", "draw": "bow_draw", "block": "block", "parry": "parry",
	"guard_break": "guard_break", "headshot": "headshot", "confirm": "hit_confirm", "stuck": "arrow_stick",
	"hurt": "hurt", "death": "death", "tired": "tired", "pickup": "pickup", "chest": "chest_open",
	"heal": "heal", "heal_done": "heal_done", "trade": "trade", "alarm": "alarm", "gates": "gates", "gate_doors": "gate_doors",
	"click": "click", "hover": "hover", "banner": "horn", "takeoff": "wings", "bell": "bell", "anvil": "anvil",
	"land": "land", "low_health": "heartbeat", "ping": "ping",
	"altar": "altar_hum", "prayer": "prayer", "power_gain": "power_gain", "dash": "dash",
	"leap": "leap", "sprint": "sprint", "fire": "fire_cast", "throw": "fire_throw", "boom": "fire_boom",
}
## Autels de brume. Éveillé, un autel appelle toutes les « every » secondes. Pendant une prière,
## chaque pierre qui s'allume a sa note : « notes », facteurs de hauteur, de la première pierre
## à la dernière (une gamme ouverte, sans tierce : froide sans être triste).
const ALTAR := {"every": 4.2, "notes": [0.667, 0.749, 0.891, 1.0, 1.335]}
## Coup au corps que je donne à plus de « from » mètres : un « toc » pour moi seul.
const CONFIRM := {"from": 6.0}
## Retomber d'un saut ou d'une chute : « air » secondes en l'air au moins.
const LANDING := {"air": 0.3}
## Cœur qui bat quand la vie passe sous « hp » : un battement toutes les « every » secondes.
const LOW_HEALTH := {"hp": 30.0, "every": 1.1}
const MIST_HURT_GAIN := 0.5 ## la brume blesse chaque seconde : en sourdine
## Sabots : du plus lent au plus rapide ; « up_to » : vitesse maximale de l'allure,
## « every » : mètres par foulée.
const GAITS: Array[Dictionary] = [
	{"up_to": 5.5, "sound": "hoof_walk", "every": 1.5},
	{"up_to": 9.0, "sound": "hoof_trot", "every": 2.6},
	{"up_to": 1000.0, "sound": "hoof_gallop", "every": 4.2},
]
const HOOF_MIN_SPEED := 0.6
## Un combattant accroupi : ses autres bruits (arc qu'on bande…) sont aussi étouffés.
const CROUCH_QUIET := {"gain": 0.4, "reach": 0.4}
## Gestes (clés d'EVENTS) qu'un accroupi fait discrètement. Coups, blessures et morts
## s'entendent toujours autant.
const DISCREET: Array[String] = ["pickup", "chest", "heal", "heal_done"]
## Un mur entre la source et moi : volume multiplié par « gain », aigus coupés au-delà de
## « cutoff » Hz (« open_cutoff » : sans mur). source_height : d'où part le son.
const WALL := {"gain": 0.6, "cutoff": 1500.0, "open_cutoff": 5000.0, "source_height": 1.2}
const STALE_SECONDS := 0.5 ## sans instantané nouveau depuis ce temps : plus de pas


static func entry(name: String) -> Dictionary:
	return SOUNDS[name] if SOUNDS.has(name) else LOOPS.get(name, {})


## La recette d'une variante : celle du son, ou la syllabe de ce numéro.
static func recipe(name: String, variant: int) -> Dictionary:
	var found := entry(name)
	if not found.get("syllables", false):
		return found
	var made := found.duplicate()
	made["layers"] = VoiceRules.layers(variant)
	return made


static func weapon_sound(weapon: String, what: String) -> String:
	var found: Dictionary = WEAPON_SOUNDS.get(weapon, WEAPON_SOUNDS["default"])
	return found.get(what, "")
