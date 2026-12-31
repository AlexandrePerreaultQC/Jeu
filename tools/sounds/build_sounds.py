#!/usr/bin/env python3
"""Fabrique assets/sounds/*.wav à partir d'enregistrements CC0 (opengameart.org, archive.org).

    python3 -I tools/sounds/build_sounds.py --src=DOSSIER [--only=pouvoirs]

DOSSIER : un sous-dossier par source de SOURCES (nom = clé), avec les fichiers
téléchargés depuis la page indiquée et décompressés. Il faut ffmpeg et numpy.
--only : une seule famille de PARTS, avec ses seules sources ; les autres sons ne bougent pas.
La durée de chaque son vient de son entrée « len » dans sound_catalog.gd, son niveau
de levels.json (celui de la synthèse qu'il remplace). Voir docs/credits.md.
"""
import argparse, glob, importlib.util, json, os, re, subprocess, wave
import numpy as np

RATE = 22050
TAU = 2.0 * np.pi
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "sounds")

# clé : (page sur opengameart.org/content/ ou adresse entière, auteur, titre)
SOURCES = {
    "steps": ("fantozzis-footsteps-grasssand-stone", "Fantozzi (découpe : qubodup)", "Fantozzi's Footsteps (Grass/Sand & Stone)"),
    "beach": ("water-splash-and-sand-footsteps", "Peludo", "Water Splash and sand footsteps"),
    "sfx2": ("100-cc0-sfx-2", "rubberduck", "100 CC0 SFX #2"),
    "metalwood": ("100-cc0-metal-and-wood-sfx", "rubberduck", "100 CC0 metal and wood SFX"),
    "gear": ("fantasy-weapons-and-apparel-sfx-library", "Vehicle", "Fantasy Weapons and Apparel SFX Library"),
    "tiny": ("fantasy-sound-effects-tinysized-sfx", "Vehicle", "Fantasy Sound Effects (Tinysized SFX)"),
    "swish": ("swishes-sound-pack", "artisticdude", "Swishes Sound Pack"),
    "battle": ("battle-sound-effects", "Ogrebane, artisticdude", "Battle Sound Effects"),
    "rpg": ("rpg-sound-pack", "artisticdude", "RPG Sound Pack"),
    "thud": ("10-impactshield-blocks", "StarNinjas", "10 Impact/Shield Blocks"),
    "meat": ("ripping-into-meat", "Eldritch Grim", "Ripping Into Meat"),
    "yell": ("male-gruntyelling-sounds", "HaelDB", "Male Grunt/Yelling sounds"),
    "dying": ("grunts-male-death-and-pain", "thebardofblasphemy", "grunts of male death and pain"),
    "dog": ("dog-snarl-grunt-grumble", "qubodup", "Dog Snarl Grunt Grumble"),
    "bear": ("bear-growls", "U.S. Fish & Wildlife Service (dépôt : AntumDeluge)", "Bear Growls"),
    "boar": ("boar-0", "fvcalderan", "Boar"),
    "wings": ("large-wings-flap", "AntumDeluge (d'après dave.des)", "Large Wings Flap"),
    "coins": ("coin-sounds", "syncopika", "coin sounds"),
    "anvil": ("blacksmiths-hammer", "VishwaJai", "Blacksmith's Hammer"),
    "rain": ("rain-loopable", "Ylmir", "Rain (loopable)"),
    "waves": ("beach-ocean-waves", "jasinski (découpe : qubodup)", "Beach Ocean Waves"),
    "park": ("park-ambiences", "Thimras", "Park ambiences"),
    "birds": ("ambient-bird-sounds", "isaiah658", "Ambient Bird Sounds"),
    "crickets": ("crickets-ambient-noise-loopable", "Wolfgang_", "Crickets Ambient Noise - loopable"),
    "tired": ("breathing-tired", "mikeask", "Breathing Tired"),
    "heart": ("heartbeat-single-sound", "Independent.nu (déposé par qubodup)", "Heartbeat (single sound)"),
    "fire": ("fireplace-sound-loop", "PagDev", "Fireplace Sound loop"),
    "flap": ("dragon-flap-0", "VishwaJai", "Dragon Flap"),
    "roar": ("cc0-deep-monster-roar", "trazzz123", "CC0 Deep Monster Roar"),
    "troll": ("big-scary-troll-sounds", "Darsycho", "Big scary troll sounds"),
    "sfx1": ("100-cc0-sfx", "rubberduck", "100 CC0 SFX"),
    "dings": ("bell-dingschimes", "PWL", "Bell dings/chimes"),
    "horn": ("their-coming-generic-horn-sound", "StumpyStrust", "Their Coming (generic horn sound)"),
    "ui": ("51-ui-sound-effects-buttons-switches-and-clicks", "Kenney", "51 UI sound effects"),
    "woosh": ("wind-whoosh-loop", "SketchMan3", "wind whoosh loop"),
    "breath": ("ghost-breath", "qubodup", "Ghost breath"),
    "frost": ("ice-spells", "bart", "Ice spells"),
    "shatter": ("ice-breakingshattering", "IgnasD", "Ice breaking/shattering"),
    "man": ("voice-clip-pack-male-adventurer-rpg", "wolfwoot (Brandon Song)", "Voice Clip Pack - Male Adventurer RPG"),
    "monsters": ("monster-sound-pack-volume-1", "Ogrebane", "Monster Sound Pack, Volume 1"),
    "creature": ("80-cc0-creature-sfx", "rubberduck", "80 CC0 creature SFX"),
    "creature2": ("80-cc0-creture-sfx-2", "rubberduck", "80 CC0 creture SFX #2"),
    "magic": ("80-cc0-rpg-sfx", "rubberduck", "80 CC0 RPG SFX"),
    "bones": ("deep-bone-crackbreak-sfx", "Zane Little Music", "Deep Bone Crack/Break SFX"),
    "drips": ("dripping-water-loop", "qubodup", "Dripping water loop"),
    "fireball": ("fireball-1", "Julien Matthey (dépôt : diligentcircle)", "Fireball"),
    "bowls": ("https://archive.org/details/Designers-Choice-Collection-Bells", "Nicholas A. Judy", "The Designer's Choice UCS Collection - BELLS"),
    "film_air": ("https://archive.org/details/SSE_Library_AIR", "USC Cinema, Sunset Editorial", "SSE Library: AIR"),
    "film_swoosh": ("https://archive.org/details/SSE_Library_SWOOSHES", "USC Cinema, Sunset Editorial", "SSE Library: SWOOSHES"),
    "film_wind": ("https://archive.org/details/SSE_Library_WIND", "USC Cinema, Sunset Editorial", "SSE Library: WIND"),
    "film_fire": ("https://archive.org/details/SSE_Library_FIRE", "USC Cinema, Sunset Editorial", "SSE Library: FIRE"),
    "film_boom": ("https://archive.org/details/SSE_Library_EXPLOSIONS", "USC Cinema, Sunset Editorial", "SSE Library: EXPLOSIONS"),
    "impacts": ("medieval-sound-effects-weapon-impacts", "StillNorthMedia / FreeFirearmsSFX", "Medieval Sound Effects: Weapon Impacts"),
    "gorilla": ("gorilla-sounds", "AntumDeluge", "Gorilla Sounds"),
    "storm": ("storm-arwen-2022", "Tsorthan Grove", "Storm Arwen (2022)"),
    "camel": ("camel-groan", "craigsmith (extrait : AntumDeluge)", "Camel Groan"),
    "trex": ("t-rex-calls", "CaveboyTup", "T-Rex calls"),
}

used = {}  # fichier de sortie -> sources
_cache = {}
_now = set()


def path(key, pattern):
    found = sorted(p for p in glob.glob(os.path.join(SRC, key, "**", pattern), recursive=True)
                   if "__MACOSX" not in p)
    if not found:
        raise SystemExit("introuvable : %s / %s" % (key, pattern))
    return found[0]


def load(key, pattern, rate=RATE):
    f = path(key, pattern)
    _now.add((key, os.path.basename(f)))
    if (f, rate) not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(rate),
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64)
        _cache[f, rate] = x
    return _cache[f, rate]


def events(x, floor=0.08):
    """Les bruits distincts d'un fichier : (début, fin) en échantillons."""
    n = RATE // 100
    e = np.array([np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, n)])
    th = max(e.max() * floor, 0.002)
    out, on, quiet = [], None, 0
    for i, v in enumerate(e):
        if v > th:
            if on is None:
                on = i
            quiet = 0
        elif on is not None:
            quiet += 1
            if quiet > 8:
                out.append((max(on - 1, 0) * n, (i - quiet + 4) * n))
                on = None
    if on is not None:
        out.append((max(on - 1, 0) * n, len(x)))
    return [(a, b) for a, b in out if b - a > n * 6]


def fade(x, a=0.002, r=0.02):
    x = x.copy()
    i, o = min(int(a * RATE), len(x)), min(int(r * RATE), len(x))
    x[:i] *= np.linspace(0, 1, i)
    x[len(x) - o:] *= np.linspace(1, 0, o)
    return x


def S(key, pattern, ev=None, start=None, dur=None, gain=1.0, pitch=1.0, lp=0, hp=0, at=0.0,
      decay=0.0, a=0.001, r=0.04, gate=0.06):
    """Une couche : un extrait, normalisé à 1, coupé à son attaque, réglé, posé à « at ».
    a, r : montée et descente (s) ; dur : durée une fois la hauteur changée."""
    x = load(key, pattern)
    if ev is not None:
        found = events(x)
        a, b = found[ev % len(found)]
        x = x[a:b]
    if start is not None:
        x = x[int(start * RATE):]
    loud = np.flatnonzero(np.abs(x) > gate * np.abs(x).max())
    x = x[max(loud[0] - RATE // 500, 0):]  # pas de blanc avant l'attaque
    if dur:
        x = x[:int(dur * pitch * RATE)]
    if pitch != 1.0:
        x = np.interp(np.arange(0, len(x) - 1, pitch), np.arange(len(x)), x)
    if lp or hp:
        spec = np.fft.rfft(x, len(x) * 2)
        f = np.fft.rfftfreq(len(x) * 2, 1 / RATE)
        if lp:
            spec /= np.sqrt(1 + (f / lp) ** 4)
        if hp:
            spec *= 1 - 1 / np.sqrt(1 + (f / hp) ** 4)
        x = np.fft.irfft(spec)[:len(x)]
    if decay:
        x = x * np.exp(-decay * np.arange(len(x)) / RATE)
    x = x / max(np.abs(x).max(), 1e-9)
    return (int(at * RATE), fade(x, a, r) * gain)


def loud_rms(x):
    k = RATE // 20
    return max(np.sqrt(np.mean(x[i:i + k] ** 2)) for i in range(0, max(1, len(x) - k), k // 2))


def write(name, k, x):
    os.makedirs(OUT, exist_ok=True)
    file = "%s_%d.wav" % (name, k)
    with wave.open(os.path.join(OUT, file), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    used[file] = sorted(_now)
    imported = os.path.join(OUT, file + ".import")
    if not os.path.exists(imported):  # Godot complète le reste ; un .import déjà là est gardé
        with open(imported, "w") as f:
            f.write('[remap]\n\nimporter="wav"\n\n[params]\n\ncompress/mode=2\n')


def mix(name, k, layers):
    """Un son bref : des couches additionnées, à la durée du catalogue."""
    n = int(CATALOG[name]["len"] * RATE)
    out = np.zeros(n)
    for at, x in layers:
        m = min(len(x), n - at)
        if m > 0:
            out[at:at + m] += x[:m]
    out = fade(out, 0.0015, min(0.04, CATALOG[name]["len"] * 0.25))
    peak = CATALOG[name]["peak"]
    out /= np.abs(out).max()
    # Au niveau de la synthèse remplacée, avec une saturation douce si la crête déborde.
    want = min(LEVELS.get(name, 0.15), 0.24)
    lo, hi = 0.05, 8.0
    for _ in range(30):
        g = (lo + hi) / 2
        y = np.tanh(out * g) / np.tanh(max(g, 1.0)) * (peak if g > 1 else peak * g)
        if loud_rms(y) > want or np.sqrt(np.mean(y ** 2)) > 0.22:
            hi = g
        else:
            lo = g
    g = min(lo, 2.5)
    write(name, k, np.tanh(out * g) / np.tanh(max(g, 1.0)) * (peak if g > 1 else peak * g))
    _now.clear()


def loop(name, x, rms):
    """Une ambiance : la fin se fond dans le début."""
    n, f = int(CATALOG[name]["len"] * RATE), int(0.6 * RATE)
    x = np.tile(x, int(np.ceil((n + f) / len(x))))[:n + f]
    spec = np.fft.rfft(x)
    spec *= np.fft.rfftfreq(len(x), 1 / RATE) > 50  # grondement de micro
    x = np.fft.irfft(spec, len(x))
    out = x[:n].copy()
    k = np.linspace(0, 1, f)
    out[:f] = x[:f] * np.sqrt(k) + x[n:] * np.sqrt(1 - k)
    out *= rms / np.sqrt(np.mean(out ** 2))
    out = np.tanh(out / 0.85) * 0.85
    write(name, 0, out)
    _now.clear()


def build():
    wood = lambda i, **kw: S("metalwood", "wood_hit_0%d.ogg" % i, **kw)
    thud = lambda i, **kw: S("thud", "impact.%d.ogg" % i, **kw)
    meat = lambda i, **kw: S("meat", "rippingintomeat_0.mp3", ev=i, **kw)
    clash = lambda i, **kw: S("gear", "sword-knife-clash-%02d.wav" % i, **kw)
    swish = lambda i, **kw: S("swish", "swish-%d.wav" % i, **kw)
    boot = lambda i, **kw: S("gear", "boots-leather-step-0%d.wav" % i, **kw)
    metal = lambda i, **kw: S("metalwood", "metal_hit_0%d.ogg" % i, **kw)
    twig = lambda i, **kw: S("tiny", "wood-twigs-break-0%d.wav" % i, **kw)
    crack = lambda i, **kw: S("metalwood", "wood_cracking_0%d.ogg" % i, **kw)

    bone = lambda i, **kw: S("bones", "Deep Break %d.wav" % i, **kw)
    # Pas
    for k, side in enumerate(["L1", "R1", "L2", "R2"]):
        mix("step_grass", k, [S("steps", "*SandL1.flac".replace("L1", side))])
        mix("step_stone", k, [S("steps", "*Stone%s.flac" % side)])
        mix("step_sand", k, [S("beach", "sand_footsteps_0.mp3", ev=[0, 2, 4, 6][k], dur=0.22, gate=0.3)])
        mix("step_wood", k, [S("sfx2", "sfx100v2_footstep_wood_0%d.ogg" % (k + 1))])
        mix("step_earth", k, [boot(k + 1, lp=2600), S("steps", "*Sand%s.flac" % side, gain=0.35, lp=1500)])
    for k in range(3):
        mix("step_water", k, [S("sfx2", "sfx100v2_footstep_wet_0%d.ogg" % (k + 1))])
    mix("step_water", 3, [S("sfx2", "sfx100v2_footstep_wet_01.ogg", pitch=0.85),
                          S("beach", "splash2_0.wav", gain=0.3, dur=0.3)])
    for k in range(3):
        jump = S("gear", "boots-leather-jump-0%d.wav" % [1, 3, 1][k], pitch=1.0 if k < 2 else 0.85)
        mix("land", k, [jump, thud(k + 5, lp=700, gain=0.8)])
        mix("roll", k, [S("rpg", "cloth-heavy.wav", pitch=1.0 + 0.12 * k, gain=0.7),
                        thud(k + 2, at=0.22, lp=800), boot(k + 1, at=0.28, gain=0.5)])
    # Élans
    for k in range(3):
        mix("swing_light", k, [swish([2, 3, 4][k], pitch=1.15, hp=500)])
        mix("swing_medium", k, [swish([5, 6, 8][k])])
        mix("swing_heavy", k, [swish([7, 9, 7][k], pitch=[0.62, 0.68, 0.72][k])])
        mix("swing_thrust", k, [swish([1, 10, 11][k], pitch=0.85)])
    # Impacts
    for k in range(3):
        mix("hit_blade", k, [meat([0, 4, 7][k], dur=0.2, decay=14), thud(k + 1, gain=0.9, lp=2500, decay=15),
                             clash(k + 3, hp=2500, gain=0.2, dur=0.12, decay=25)])
        mix("hit_heavy", k, [thud(k + 1, pitch=0.72, gain=1.0), meat([1, 8, 12][k], pitch=0.8, gain=0.9),
                             bone(k + 1, gain=0.55, dur=0.2, decay=8)])
        mix("hit_blunt", k, [thud(k + 4, pitch=0.8, lp=2200), meat([2, 4, 7][k], gain=0.45, lp=1500, dur=0.09),
                             bone(k + 4, gain=0.3, pitch=1.2, dur=0.07)])
        mix("hit_arrow", k, [thud(k + 2, pitch=1.3, lp=3000), meat([2, 4, 7][k], gain=0.6, pitch=1.25, dur=0.1)])
        mix("hit_confirm", k, [thud(k + 1, pitch=1.6, hp=250, lp=3500, dur=0.08)])
        mix("arrow_stick", k, [wood(k + 4, pitch=1.15, dur=0.14), thud(k + 6, gain=0.5, lp=1500, dur=0.1),
                               S("battle", "Bow.wav", pitch=1.7, at=0.035, gain=0.18, decay=12)])
    # Arc et arbalète
    for k in range(2):
        mix("bow_draw", k, [S("gear", "quiver-leather-squeeze-%02d.wav" % [3, 7][k], pitch=0.85),
                            S("metalwood", "wood_squeak_0%d.ogg" % (k + 1), pitch=0.8, at=0.15, gain=0.45, lp=2500)])
    for k in range(3):
        mix("bow_release", k, [S("battle", "Bow.wav", pitch=[0.95, 1.02, 1.1][k], decay=6),
                               wood(k + 1, gain=0.3, lp=900, dur=0.1),
                               swish([10, 11, 13][k], at=0.025, hp=1500, gain=0.25)])
        mix("crossbow", k, [S("metalwood", "lock_open_01.ogg", ev=k, hp=600, dur=0.06, gain=0.7),
                            S("battle", "Bow.wav", pitch=[0.75, 0.8, 0.85][k], at=0.025, decay=10),
                            wood(k + 2, at=0.025, pitch=0.75, gain=0.8)])
    # Voix
    for k in range(4):
        mix("hurt", k, [S("yell", "3grunt%d.wav" % [1, 2, 4, 5][k], dur=0.3)])
    for k in range(3):
        mix("death", k, [S("yell", ["1yell3.wav", "1yell5.wav", "1yell8.wav"][k], pitch=0.9, dur=0.65),
                         thud(k + 7, at=0.62, pitch=0.7, lp=600, gain=0.7)])
    for k in range(2):
        mix("alarm", k, [S("yell", ["2yell2.wav", "2yell5.wav"][k], dur=0.75)])
    # Bêtes
    for k, file in enumerate(["dog-snarl.flac", "dog-growl.flac", "dog-grumble.flac"]):
        mix("wolf_cry", k, [S("dog", file, pitch=0.88, dur=0.72)])
        mix("boar_cry", k, [S("boar", "boar_0.ogg", pitch=[1.0, 0.88, 1.12][k]),
                            S("creature", "grunt_02.ogg", pitch=[0.9, 1.0, 1.15][k], gain=0.55, lp=900)])
    for k in range(2):
        mix("bear_cry", k, [S("bear", "bear_0%d.ogg" % (k + 1), dur=1.15)])
    for k in range(3):
        mix("wings", k, [S("wings", "*.ogg", pitch=[1.5, 1.75, 1.35][k])])
    # Sabots : la corne sur un sol dur (pas sur la pierre, grave) et la terre qui répond.
    def clop(i, at):
        side = ["L1", "R1", "L2", "R2"][i % 4]
        return [S("steps", "*Stone%s.flac" % side, pitch=0.72, lp=3200, dur=0.09, at=at, decay=25),
                thud(1 + i % 10, pitch=0.6, lp=350, at=at, gain=0.9, dur=0.1),
                S("steps", "*Sand%s.flac" % side, pitch=0.8, lp=1800, at=at, gain=0.3, dur=0.09)]
    for k in range(4):
        mix("hoof_walk", k, clop(k, 0.0))
    for k in range(3):
        mix("hoof_trot", k, clop(k + 2, 0.0) + clop(k + 5, 0.11))
        mix("hoof_gallop", k, clop(k + 1, 0.0) + clop(k + 4, 0.09) + clop(k + 7, 0.19))
    # Objets
    for k in range(2):
        mix("chest_open", k, [S("metalwood", "lock_open_01.ogg", ev=k, dur=0.1),
                              S("metalwood", "wood_squeak_0%d.ogg" % (k + 1), at=0.12, dur=0.5, gain=0.7),
                              wood(k + 7, at=0.6, pitch=0.7, gain=0.9)])
        mix("heal", k, [S("rpg", "cloth.wav", gain=0.8), S("rpg", "cloth.wav", at=0.3, pitch=0.85 + 0.2 * k)])
        mix("heal_done", k, [S("tiny", "bottle-glass-uncork-01.wav", pitch=1.0 + 0.1 * k, dur=0.2),
                             S("rpg", "cloth.wav", at=0.18, gain=0.6)])
    for k in range(3):
        mix("pickup", k, [S("tiny", "cloth-pouch-shake-0%d.wav" % [1, 2, 1][k], dur=0.17,
                            pitch=1.0 if k < 2 else 1.2)])
        mix("trade", k, [S("coins", "*.ogg", ev=[0, 9, 13][k], dur=0.45),
                         S("tiny", "coins-shake-01.wav", at=0.08, gain=0.6, pitch=1.0 + 0.08 * k)])
    keep_bell()
    mix("gate_doors", 0, [S("metalwood", "wood_squeak_01.ogg", pitch=0.45, lp=2500),
                          S("metalwood", "wood_squeak_02.ogg", at=0.9, pitch=0.5, lp=2500),
                          S("metalwood", "metal_sheet_01.ogg", pitch=0.5, gain=0.3, lp=1500),
                          S("metalwood", "wood_slam_01.ogg", at=2.25, pitch=0.6),
                          thud(7, at=2.25, pitch=0.5, gain=0.8)])
    more(mix)
    powers(mix)
    bosses(mix)
    drips(mix)
    # Ambiances
    loop("wind", load("park", "park_ambience_wind.wav")[60 * RATE:70 * RATE], 0.11)
    # La mer : quatre vagues qui se chevauchent, la dernière revenant sur le début.
    size = int(CATALOG["sea"]["len"] * RATE) + int(0.6 * RATE)
    sea = np.zeros(size)
    for k, i in enumerate((1, 4, 2, 3)):
        wave_ = fade(load("waves", "wave_0%d*" % i), 0.9, 1.2)
        np.add.at(sea, (np.arange(len(wave_)) + k * (size // 4)) % size, wave_)
    loop("sea", sea, 0.12)
    loop("rain", load("rain", "1.ogg")[4 * RATE:], 0.11)
    loop("birds", load("birds", "*.ogg")[RATE:], 0.05)
    loop("crickets", load("crickets", "*.mp3")[RATE:], 0.05)
    anvil = load("anvil", "blacksmithhammer.wav")
    forge = np.random.default_rng(1).standard_normal(int(6.6 * RATE)) * 0.0004
    for i, at in enumerate([0.3, 0.92, 1.54, 2.16, 3.7, 4.32, 4.94]):
        a = int(at * RATE)
        forge[a:a + len(anvil)] += anvil * (1.0 if i % 4 else 0.75)
    loop("forge", forge, 0.05)
    loop("fire", load("fire", "fire.wav")[6 * RATE:15 * RATE], 0.07)
    # Le village : des bribes sans mots, de loin, avec un peu de vaisselle et de bois.
    rng = np.random.default_rng(7)
    size = int(CATALOG["village"]["len"] * RATE) + int(0.6 * RATE)
    murmur = np.zeros(size)
    bits = [syllable(k)[1] for k in range(len(SYLLABLE_SOURCES))]
    for at in np.arange(0.0, size / RATE, 0.05):
        x = bits[rng.integers(len(bits))]
        ratio = rng.uniform(0.75, 1.5)
        x = fade(np.interp(np.arange(0, len(x) - 1, ratio), np.arange(len(x)), x), 0.03, 0.05)
        first = int((at + rng.uniform(0, 0.1)) * RATE)
        np.add.at(murmur, (np.arange(len(x)) + first) % size, x * rng.uniform(0.15, 0.8))
    for name, at, gain in [("dishes_01", 1.3, 0.25), ("wooden_02", 3.4, 0.3), ("dishes_03", 5.9, 0.2)]:
        x = S("sfx1", name + ".ogg", dur=0.6, lp=2500)[1]
        np.add.at(murmur, (np.arange(len(x)) + int(at * RATE)) % size, x * gain)
    spec = np.fft.rfft(murmur)
    spec /= np.sqrt(1 + (np.fft.rfftfreq(size, 1 / RATE) / 1600.0) ** 4)
    loop("village", np.fft.irfft(spec, size), 0.06)
    # La brume : un souffle grave qui tourne, et des soupirs très lents.
    wind_ = S("woosh", "*.ogg", pitch=0.6, lp=900)[1]
    size = int(CATALOG["mist"]["len"] * RATE) + int(0.6 * RATE)
    mist = np.resize(wind_, size) * 0.7
    sigh = fade(S("breath", "*.flac", pitch=0.45, lp=1100)[1], 0.8, 1.0)
    for at in (0.5, 4.6):
        np.add.at(mist, (np.arange(len(sigh)) + int(at * RATE)) % size, sigh * 0.5)
    loop("mist", mist, 0.09)
    climb(mix)


def climb(_mix):
    """Les rafales de la montée du dragon : une vraie tempête, puis ce qu'elle hurle entre les colonnes."""
    storm = load("storm", "*.flac")[50 * RATE:59 * RATE]
    f = np.fft.rfftfreq(len(storm), 1 / RATE)
    spec = np.fft.rfft(storm)
    # Son souffle : sans le grondement du micro, et plus clair, comme quand on est dedans.
    body = spec / np.sqrt(1 + (90.0 / np.maximum(f, 1.0)) ** 6)
    loop("gust", np.fft.irfft(body * (1.0 + 3.0 * np.exp(-(np.log2(np.maximum(f, 1.0) / 750.0) / 0.9) ** 2)), len(storm)), 0.15)
    # Son hurlement : la même tempête dans des résonances, dont la hauteur monte et descend en 8 s.
    storm = load("storm", "*.flac")[50 * RATE:59 * RATE]
    t = np.arange(len(storm)) / RATE * TAU / CATALOG["howl"]["len"]
    glide = 0.22 * np.sin(t) + 0.10 * np.sin(3 * t + 1.0)  # octaves autour de la note
    out = np.zeros(len(storm))
    for note, loud in ((540.0, 1.0), (810.0, 0.4)):
        for step in np.arange(-0.4, 0.41, 0.1):
            hz = note * 2.0 ** step
            band = np.fft.irfft(spec / (1 + (18.0 * (f / hz - hz / np.maximum(f, 1.0))) ** 2), len(storm))
            band /= np.sqrt(np.mean(band ** 2))
            out += band * np.exp(-((glide - step) / 0.07) ** 2) * loud
    loop("howl", out, 0.1)


# Une syllabe par entrée : (source, fichier). Des cris et des grognements : aucun mot.
SYLLABLE_SOURCES = [("man", "hurt0.wav"), ("man", "jump0.wav"), ("creature2", "human_03.ogg"),
                    ("man", "hurt2.wav"), ("creature2", "human_06.ogg"), ("man", "attack3.wav"),
                    ("creature2", "human_05.ogg"), ("man", "hurt5.wav"), ("creature2", "human_02.ogg"),
                    ("man", "attack6.wav"), ("creature2", "human_07.ogg"), ("man", "hurt7.wav")]
# Résonances des voyelles (voice_rules.gd) : elles différencient les syllabes.
VOWELS = {"a": (730, 1090), "e": (500, 1750), "i": (320, 2200), "o": (480, 850), "u": (340, 750)}
ORDER = "aoieauoiaeou"
VOICE_F0 = 165.0


def pitch_of(x):
    """(netteté, hauteur) d'un court extrait, par autocorrélation."""
    x = x - x.mean()
    spec = np.fft.rfft(x, len(x) * 2)
    ac = np.fft.irfft(np.abs(spec) ** 2)[:len(x)]
    lo, hi = RATE // 500, RATE // 75
    lag = lo + int(np.argmax(ac[lo:hi]))
    return ac[lag] / max(ac[0], 1e-9), RATE / lag


def syllable(k):
    """La voyelle la plus nette du fichier, ramenée à la hauteur de base des habitants."""
    key, file = SYLLABLE_SOURCES[k]
    x = load(key, file)
    size = int(0.2 * RATE)
    best = max(range(0, max(1, len(x) - size), RATE // 100),
               key=lambda i: pitch_of(x[i:i + size])[0] * np.sqrt(np.mean(x[i:i + size] ** 2)))
    piece = x[best:best + size * 2]
    ratio = VOICE_F0 / pitch_of(piece[:size])[1]
    while ratio < 0.7:
        ratio *= 2.0
    while ratio > 1.45:
        ratio /= 2.0
    piece = np.interp(np.arange(0, len(piece) - 1, ratio), np.arange(len(piece)), piece)
    piece = piece[:int(0.155 * RATE)]
    spec = np.fft.rfft(piece, len(piece) * 2)
    f = np.fft.rfftfreq(len(piece) * 2, 1 / RATE)
    shape = 0.35 + sum(g / (1 + ((f - hz) / 130.0) ** 2) for hz, g in zip(VOWELS[ORDER[k]], (1.6, 1.0)))
    shape *= (f > 90) / np.sqrt(1 + (f / 3500.0) ** 4)
    piece = np.fft.irfft(spec * shape)[:len(piece)]
    piece /= max(np.abs(piece).max(), 1e-9)
    return (0, fade(piece, 0.022, 0.05))


def more(mix):
    """Voix, gestes, boss, Dragon de brume et interface."""
    thud = lambda i, **kw: S("thud", "impact.%d.ogg" % i, **kw)
    bone = lambda i, **kw: S("bones", "Deep Break %d.wav" % i, **kw)
    ice = lambda n, **kw: S("shatter", "LedasLuzta%s.ogg" % n, **kw)
    ding = lambda i, **kw: S("dings", "bell_ding%d.wav" % i, **kw)
    gong = lambda i, **kw: S("sfx1", "gong_0%d.ogg" % i, **kw)
    troll = lambda i, **kw: S("troll", "troll-roars*.ogg", ev=i, **kw)
    deep = lambda **kw: S("roar", "monster_roar.wav", **kw)
    breath = lambda **kw: S("breath", "ghostbreath.flac", **kw)
    for k in range(len(SYLLABLE_SOURCES)):
        mix("talk", k, [syllable(k)])
    for k in range(2):
        mix("tired", k, [S("tired", "*.wav", start=[0.0, 1.3][k], dur=0.5, r=0.12)])
        mix("click", k, [S("ui", "click%d.wav" % [1, 3][k])])
        mix("hover", k, [S("ui", "rollover%d.wav" % [2, 4][k], dur=0.04, r=0.01)])
        mix("ping", k, [S("magic", "item_wood_0%d.ogg" % (k + 1), dur=0.12),
                        ding(2, at=0.11, pitch=1.0 + 0.1 * k, gain=0.6, decay=9)])
        mix("horn", k, [S("horn", ["theircoming_0.ogg", "theircoming3_0.ogg"][k], pitch=0.62, lp=2200,
                          r=0.3, gate=0.3)])
    mix("heartbeat", 0, [S("heart", "*.flac", dur=0.48, hp=45, lp=400)])

    # La cloche : deux coups de métal grave, longs à s'éteindre.
    def stroke(at):
        return [gong(1, at=at, pitch=0.62, gain=0.9), ding(3, at=at, pitch=0.8, gain=0.7)]
    mix("bell", 0, stroke(0.0) + stroke(0.85))

    # Le chevreuil aboie : un aboiement sec, un peu étouffé.
    for k in range(3):
        mix("deer_cry", k, [S("creature", "barking_0%d.ogg" % (1 + k % 2), pitch=[1.0, 0.92, 1.18][k],
                              dur=0.42, lp=3000, hp=200)])
    for k in range(2):
        mix("spell_roar", k, [breath(pitch=0.7 + 0.1 * k, gain=0.8),
                              S("magic", "spell_fire_0%d.ogg" % [3, 4][k], pitch=0.6, gain=0.6, lp=3000),
                              S("creature2", "roar_0%d.ogg" % (4 + 2 * k), pitch=0.7, at=0.55, gain=0.8)])
        mix("ice_crack", k, [ice("5", pitch=0.6), ice("4", at=0.35 + 0.1 * k, pitch=0.5),
                             bone(2 + k, pitch=0.6, at=0.7, gain=0.6), ice("33", at=1.0, pitch=0.55),
                             S("frost", "coldsnap.wav", pitch=0.55, at=0.2, gain=0.35, lp=3000)])
        mix("egg_crack", k, [ice("2", pitch=0.9 + 0.15 * k), bone(9 + k, gain=0.7, dur=0.3),
                             ice("", at=0.2, gain=0.5, pitch=1.1, dur=0.28)])
    mix("echo_chime", 0, [ding(3, pitch=1.0), ding(3, at=0.01, pitch=2.0, gain=0.3, decay=4)])
    mix("echo_wrong", 0, [gong(2, pitch=0.45), S("magic", "stones_01.ogg", pitch=0.6, gain=0.6),
                          troll(2, pitch=0.6, gain=0.4, dur=1.0, lp=700)])
    for k in range(2):
        mix("dragon_wings", k, [S("flap", "dragonflap.wav", start=0.0, dur=1.05, pitch=[1.5, 1.35][k], hp=90, r=0.2),
                                S("wings", "*.ogg", pitch=[0.55, 0.5][k], gain=0.9, hp=80, lp=2500),
                                S("swish", "swish-%d.wav" % [7, 9][k], pitch=0.45, gain=0.4, at=0.08)])
        mix("dragon_tail", k, [S("swish", "swish-%d.wav" % [7, 9][k], pitch=0.4),
                               thud(7 + k, at=0.3, pitch=0.45), S("magic", "stones_0%d.ogg" % (2 + k), at=0.32, pitch=0.7, gain=0.5)])
    mix("dragon_stomp", 0, [thud(7, pitch=0.35), thud(9, at=0.04, pitch=0.5),
                            S("sfx1", "explosion.ogg", pitch=0.55, lp=700, gain=0.7),
                            S("magic", "stones_04.ogg", at=0.12, pitch=0.6, gain=0.55),
                            ice("4", at=0.2, pitch=0.6, gain=0.35)])
    mix("dragon_breath", 0, [breath(pitch=0.55, gain=1.0), S("woosh", "*.ogg", pitch=1.5, gain=0.7),
                             S("frost", "coldsnap.wav", pitch=0.7, at=0.1, gain=0.45),
                             deep(start=1.0, pitch=0.9, dur=1.8, gain=0.4, lp=600)])


def bosses(mix):
    """Combats de boss : bêtes et chocs d'armes enregistrés, sans tôle ni son étouffé."""
    thud = lambda i, **kw: S("thud", "impact.%d.ogg" % i, **kw)
    wood = lambda i, **kw: S("metalwood", "wood_hit_0%d.ogg" % i, **kw)
    bone = lambda i, **kw: S("bones", "Deep Break %d.wav" % i, **kw)
    meat = lambda i, **kw: S("meat", "rippingintomeat_0.mp3", ev=i, **kw)
    twig = lambda i, **kw: S("tiny", "wood-twigs-break-0%d.wav" % i, **kw)
    troll = lambda i, **kw: S("troll", "troll-roars*.ogg", ev=i, **kw)
    deep = lambda **kw: S("roar", "monster_roar.wav", **kw)
    bear = lambda i, **kw: S("bear", "bear_0%d.ogg" % i, **kw)
    ape = lambda n, **kw: S("gorilla", "gorilla_%s.flac" % n, **kw)
    camel = lambda i, **kw: S("camel", "camel_0%d.flac" % i, **kw)
    # Chocs d'armes réels (haches, masses, lances, sabres) : « haft » = les manches, mats.
    haft = lambda i, **kw: S("impacts", "Axe Spear Haft on Haft.wav", ev=i, **kw)
    mace = lambda i, **kw: S("impacts", "Mace Spear Haft.wav", ev=i, **kw)
    axe = lambda i, **kw: S("impacts", "Mace Axe Blade and Haft.wav", ev=i, **kw)
    blade = lambda i, **kw: S("impacts", "Sabre Norse Sword Blade on Blade.wav", ev=i, **kw)
    for k in range(3):
        mix("block", k, [wood(k + 1, pitch=0.8), thud(k + 3, gain=0.9), haft(k, pitch=0.85, gain=0.7, lp=5000)])
        mix("hit_mace", k, [thud(k + 7, pitch=0.65), bone(k + 7, gain=0.8, dur=0.25, pitch=0.9),
                            meat([1, 8, 12][k], gain=0.4, pitch=0.8, dur=0.15),
                            mace([3, 4, 5][k], gain=0.45, pitch=0.8, lp=4000)])
        # Tête : craquement sec, choc mat, et la lame qui sonne bref juste derrière.
        mix("headshot", k, [twig(1 + k % 2, pitch=1.15, hp=1200, dur=0.07, gain=1.0),
                            thud(k + 1, pitch=1.2, gain=0.95, dur=0.12),
                            meat([0, 4, 7][k], gain=0.55, dur=0.09),
                            blade([0, 1, 3][k], at=0.012, gain=0.55, lp=7000, decay=10)])
    for k in range(2):
        mix("parry", k, [blade([2, 5][k], pitch=0.85, lp=7000), axe([0, 4][k], pitch=0.8, gain=0.8, lp=5000),
                         thud(k + 3, gain=0.5, lp=1500)])
        mix("guard_break", k, [S("metalwood", "wood_breaking_0%d.ogg" % (k + 1)), thud(k + 7, pitch=0.6),
                               axe([1, 3][k], pitch=0.65, gain=0.7, lp=4500)])
        # Le guerrier : un cri d'homme grave, puis deux coups d'arme lourds.
        mix("knight_clang", k, [S("yell", ["1yell3.wav", "1yell8.wav"][k], pitch=0.75, gain=0.7, dur=0.7),
                                axe([0, 3][k], at=0.45, pitch=0.7, lp=4500),
                                thud(k + 7, at=0.45, pitch=0.55, gain=0.9),
                                haft([1, 4][k], at=0.9, pitch=0.6),
                                thud(k + 3, at=0.9, pitch=0.5, gain=0.9),
                                bone(k + 1, at=0.9, pitch=0.6, gain=0.35, dur=0.3)])
        mix("troll_roar", k, [troll(k, pitch=0.85), bear(k + 1, pitch=0.85, gain=0.6),
                              ape("snarl_0%d" % (3 + k), pitch=0.75, gain=0.5)])
        mix("golem_roar", k, [deep(start=[0.0, 2.6][k], pitch=0.8, dur=1.5, r=0.3),
                              S("magic", "stones_0%d.ogg" % (1 + k), pitch=0.55, gain=0.6),
                              S("magic", "stones_0%d.ogg" % (3 + k), at=0.6, pitch=0.5, gain=0.45),
                              thud(7 + k, pitch=0.35, gain=0.7),
                              S("sfx1", "explosion.ogg", pitch=0.45, lp=600, gain=0.4)])
        mix("boss_pant", k, [S("tired", "*.wav", start=[0.0, 1.3][k], dur=0.6, pitch=0.65, r=0.15)])
        mix("dragon_bite", k, [ape("snarl_0%d" % (3 + k), pitch=0.75, gain=0.8, dur=0.45),
                               bone(5 + k, pitch=0.8, at=0.12, gain=1.0, dur=0.3),
                               thud(3 + k, at=0.12, pitch=0.55, gain=0.8)])
    dragons(mix)


LIPS_FILE = """extends RefCounted
## La gueule des dragons pendant leurs cris : son -> [seconde, ouverture de 0 à 1]…, du début à la fin.
## Fabriqué avec leurs voix par tools/sounds/build_sounds.py --only=dragons : ne pas l'écrire à la main.

const LIPS := {
%s}
"""


def dragons(mix):
    """Les voix des trois dragons : dragon_tongue.py."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dragon_tongue.py")
    spec = importlib.util.spec_from_file_location("dragon_tongue", path) # « python3 -I » n'importe pas un fichier voisin
    tongue = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tongue)
    for name, variants in tongue.WORDS.items():
        for k in range(len(variants)):
            mix(name, k, [(0, tongue.cry(load, S, name, k, CATALOG[name]["len"]))])
    # Leur gueule suit le mot : la même mesure pour toutes les variantes d'un cri.
    rows = ["\t\"%s\": %s,\n" % (name, json.dumps(tongue.lips(variants[0]["say"]))) for name, variants in tongue.WORDS.items()]
    with open(os.path.join(ROOT, "src", "audio", "dragon_lips.gd"), "w", encoding="utf-8") as f:
        f.write(LIPS_FILE % "".join(rows))


# Hauteurs des deux métaux de l'autel, et la gamme ouverte où ils sonnent ensemble (Hz).
CHIME_HZ, GONG_HZ, SINGING_HZ = 2229.1, 282.5, 570.0
G3, C4, G4, C5, G5, C6 = 196.0, 261.6, 392.0, 523.3, 784.0, 1046.5


def powers(mix):
    """Pouvoirs : l'autel et sa prière, le don, le Dash, le Sprint, le Bond, la Boule de feu."""
    # Un bol qui chante : la note pure du carillon et le métal plus rauque du gong, accordés.
    chime = lambda hz, **kw: S("bowls", "*Meditation Chime*", pitch=hz / CHIME_HZ, **kw)
    gong = lambda hz, **kw: S("bowls", "*Soft Crash*", pitch=hz / GONG_HZ, hp=0.7 * hz, **kw)
    singing = lambda hz, **kw: S("film_wind", "*Spooky singing*", pitch=hz / SINGING_HZ, **kw)
    puff = lambda start, **kw: S("film_air", "*Steam or fire*", start=start, **kw)
    whoosh = lambda start, **kw: S("film_swoosh", "*Processed swishes*", start=start, **kw)
    gust = lambda start, **kw: S("film_wind", "*sped up*", start=start, **kw)
    cloth = lambda **kw: S("rpg", "cloth.wav", **kw)
    powder = lambda start, **kw: S("film_boom", "*Black powder*", start=start, **kw)
    ball = lambda start, **kw: S("fireball", "fireball.wav", start=start, **kw)
    crackle = lambda start, **kw: S("fire", "fire.wav", start=start, **kw)

    # L'appel : aucun coup, une onde qui enfle et se retire, et le vent qui chante dedans.
    mix("altar_hum", 0, [gong(G3, start=0.3, a=0.9, r=1.7, dur=3.4, gain=0.7),
                         chime(G4, start=0.4, a=1.1, r=1.6, dur=3.4, gain=0.34),
                         chime(C5, start=0.4, a=1.4, r=1.4, dur=3.4, gain=0.2),
                         singing(C5, start=4.5, a=1.0, r=1.6, dur=3.4, gain=0.5, lp=1700)])
    # Une pierre s'allume : le bol effleuré. Sa hauteur monte à chaque pierre (PRAYER).
    mix("prayer", 0, [gong(G4, dur=1.7, a=0.012, r=0.9, decay=2.4, gain=0.55),
                      chime(G4, start=0.3, dur=1.7, a=0.02, r=0.8, decay=1.5, gain=0.7),
                      chime(G5, start=0.3, dur=1.4, a=0.015, r=0.7, decay=3.0, gain=0.22),
                      singing(G4, start=6.6, dur=1.6, a=0.35, r=0.8, gain=0.3, lp=1500)])
    # Le don : le bol frappé pour de bon, ses harmoniques qui s'ouvrent, et la brume qui part.
    mix("power_gain", 0, [gong(C4, dur=3.0, r=1.4, decay=0.6, gain=1.0),
                          chime(C5, start=0.3, a=0.01, dur=2.9, r=1.5, decay=0.9, gain=0.5),
                          chime(G5, start=0.3, at=0.07, a=0.01, dur=2.6, r=1.3, decay=1.5, gain=0.28),
                          chime(C6, start=0.3, at=0.15, a=0.01, dur=2.2, r=1.2, decay=2.2, gain=0.16),
                          puff(17.86, dur=0.7, a=0.02, r=0.55, lp=1700, gain=0.3),
                          singing(C5, start=6.8, at=0.1, dur=2.4, a=0.5, r=1.4, gain=0.3, lp=1900)])
    # Dash : la brume percée d'un coup, puis ce qui se referme derrière.
    for k in range(3):
        mix("dash", k, [puff([2.47, 8.06, 9.11][k], dur=0.34, a=0.004, r=0.28, pitch=[0.8, 0.72, 0.88][k],
                             lp=2600, decay=5, gain=0.7),
                        whoosh([11.14, 13.17, 7.88][k], dur=0.45, r=0.3, pitch=[0.95, 0.85, 1.05][k], gain=0.9),
                        gust([1.4, 2.6, 4.1][k], dur=0.5, a=0.05, r=0.35, lp=700, gain=0.45),
                        cloth(pitch=1.25 + 0.12 * k, dur=0.2, gain=0.25)])
    # Sprint : une rafale qui le prend dans le dos, et deux battements d'ailes légers.
    for k in range(2):
        flap = lambda at, gain: S("wings", "*.ogg", at=at, pitch=[1.9, 2.1][k], gain=gain, hp=250, dur=0.24)
        mix("sprint", k, [gust([1.1, 3.9][k], dur=1.5, a=0.14, r=1.1, gain=0.9, hp=120),
                          whoosh([12.1, 17.2][k], dur=0.6, a=0.03, r=0.35, pitch=0.62, gain=0.6),
                          flap(0.02, 0.4), flap(0.24, 0.28)])
    # Bond : le saut de tout le monde, entendu sans cesse. L'étoffe, l'appui, un souffle, rien de plus.
    for k in range(3):
        mix("leap", k, [S("rpg", "cloth-heavy.wav", pitch=[1.1, 1.0, 1.22][k], dur=0.3, r=0.14, gain=0.8),
                        cloth(at=0.02, pitch=[1.0, 1.15, 0.9][k], dur=0.26, r=0.12, gain=0.45),
                        whoosh([5.51, 7.85, 6.05][k], at=0.02, dur=0.36, a=0.05, r=0.24,
                               pitch=[0.85, 0.9, 0.8][k], lp=2400, gain=0.4)])
    # Boule de feu. L'incantation enfle jusqu'au lancer : tout son poids est à la fin.
    for k in range(2):
        mix("fire_cast", k, [powder([6.24, 9.0][k], dur=0.3, r=0.24, hp=150, gain=0.35),
                             ball(0.0, dur=0.8, pitch=[0.84, 0.92][k], r=0.05, gate=0.03, gain=1.0),
                             crackle([7.0, 10.5][k], dur=0.8, a=0.4, r=0.05, hp=700, gain=0.3)])
        mix("fire_throw", k, [S("film_fire", "*Flare whoosh*", start=0.2, dur=0.85, r=0.5,
                                pitch=[1.0, 0.88][k], gain=0.8),
                              ball(0.62, dur=1.0, r=0.6, pitch=[1.1, 1.0][k], gain=0.7),
                              whoosh([13.1, 11.1][k], dur=0.5, r=0.3, pitch=0.7, gain=0.45)])
    # L'explosion : le coup sec, le ventre grave, le feu qui s'étale et les mottes qui retombent.
    for k in range(2):
        mix("fire_boom", k, [S("sfx1", "explosion.ogg", pitch=[0.8, 0.72][k], lp=3500, gain=0.9),
                             S("film_boom", "*falling debris*", dur=2.2, r=0.9, pitch=[1.0, 0.86][k], gain=0.8),
                             powder([1.18, 9.0][k], dur=0.8, r=0.5, pitch=0.8, gain=0.6),
                             S("film_boom", "*Napalm bomb*", start=0.5, at=0.04, dur=1.4, a=0.05, r=0.9,
                               pitch=1.15, lp=2200, gain=0.45),
                             S("magic", "stones_0%d.ogg" % (3 + k), at=0.5, pitch=0.8, gain=0.12),
                             crackle([12.0, 16.0][k], at=0.35, dur=1.8, a=0.2, r=1.2, hp=900, gain=0.12)])


# Instants (s) des gouttes isolées de l'enregistrement de cave.
DRIP_ONSETS = [1.52, 2.7, 5.56, 9.57, 12.7, 13.56]


def drips(mix):
    """Une goutte par variante, avec ses échos sur la roche."""
    for k, start in enumerate(DRIP_ONSETS):
        x = load("drips", "*.flac")[int((start - 0.02) * RATE):int((start + 0.36) * RATE)]
        x = fade(x, 0.008, 0.2)
        x = x / np.abs(x).max() * np.minimum(1.0, np.exp(-9.0 * (np.arange(len(x)) / RATE - 0.08)))
        echoes = [(0.0, 1.0), (0.17, 0.38), (0.33, 0.2), (0.55, 0.1)]
        mix("drip", k, [(int(at * RATE), x * gain) for at, gain in echoes])


# Les partiels d'une grosse cloche d'église : (rapport à la fondamentale, force, extinction par s).
BELL_PARTIALS = [(0.5, 0.75, 0.22), (1.0, 0.6, 0.42), (1.2, 0.85, 0.55), (1.5, 0.35, 0.85),
                 (2.0, 1.0, 0.95), (2.51, 0.4, 1.4), (3.01, 0.3, 1.9), (4.1, 0.22, 2.8),
                 (5.43, 0.14, 4.0), (6.8, 0.08, 5.5)]


# Les cloches proposées : fondamentale (Hz), coups, secondes entre deux, extinction (1 = BELL_PARTIALS),
# hauteur du choc pris au gong, durée totale (s).
BELLS = {
    "normale": {"f": 262.0, "strokes": 5, "every": 1.7, "damp": 1.3, "hit": 1.0, "len": 11.0},
    "lourde": {"f": 131.0, "strokes": 4, "every": 2.8, "damp": 1.0, "hit": 0.55, "len": 14.0},
    "bourdon": {"f": 82.0, "strokes": 3, "every": 4.0, "damp": 0.7, "hit": 0.38, "len": 15.0},
    "alarme": {"f": 196.0, "strokes": 10, "every": 0.85, "damp": 1.2, "hit": 0.75, "len": 11.5},
}
CASTLE_BELL = "lourde"   # celle que le jeu fait sonner à l'ouverture des portes


def bell(spec, peak):
    """Une cloche : des partiels calculés (libres de tout droit), chacun doublé à un cheveu pour
    le battement, le choc pris à un gong CC0, et un écho de pierre."""
    n = int(spec["len"] * RATE)
    t = np.arange(n) / RATE
    ring = np.zeros(n)
    rng = np.random.default_rng(7)
    for ratio, gain, decay in BELL_PARTIALS:
        for spread in (-0.32, 0.32):
            f = spec["f"] * ratio + spread
            ring += (0.5 * gain * np.sin(TAU * f * t + rng.uniform(0, TAU))
                     * np.exp(-decay * spec["damp"] * t))
    ring *= np.minimum(t / 0.006, 1.0)
    ring /= np.abs(ring).max()
    at, hit = S("sfx1", "gong_01.ogg", pitch=spec["hit"], dur=1.2, decay=3.5, gain=0.35)
    ring[:len(hit)] += hit
    out = np.zeros(n)
    for stroke in range(spec["strokes"]):
        for delay, gain in ((0.0, 1.0), (0.21, 0.24), (0.47, 0.14), (0.83, 0.07)):
            a = int((stroke * spec["every"] + delay) * RATE)
            out[a:] += ring[:n - a] * gain
    out = fade(out, 0.002, 2.0)
    return out / np.abs(out).max() * peak


def keep_bell():
    write("gates", 0, bell(BELLS[CASTLE_BELL], CATALOG["gates"]["peak"]))


def read_catalog():
    text = open(os.path.join(ROOT, "src", "audio", "sound_catalog.gd"), encoding="utf-8").read()
    found = {}
    parts = re.split(r'^\t"(\w+)": \{', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        body = body.split('"layers"')[0]
        size = re.search(r'"len": ([\d.]+)', body)
        peak = re.search(r'"peak": ([\d.]+)', body)
        if size:
            found[name] = {"len": float(size.group(1)), "peak": float(peak.group(1)) if peak else 0.8}
    # La syllabe des habitants est réglée dans voice_rules.gd.
    voice = open(os.path.join(ROOT, "src", "dialogue", "voice_rules.gd"), encoding="utf-8").read()
    found["talk"] = {k: float(re.search(r"const %s := ([\d.]+)" % c, voice).group(1))
                     for k, c in (("len", "SYLLABLE_SECONDS"), ("peak", "PEAK"))}
    return found


# Ce que --only peut refaire seul.
PARTS = {"tout": lambda: build(), "pouvoirs": lambda: powers(mix), "gouttes": lambda: drips(mix),
         "montee": lambda: climb(mix), "dragons": lambda: dragons(mix),
         "chateau": lambda: keep_bell()}

if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--src", required=True)
    args.add_argument("--only", choices=PARTS, default="tout", help="une seule famille de sons")
    args.add_argument("--list", help="écrit ici la liste fichier -> sources (JSON)")
    opts = args.parse_args()
    SRC = opts.src
    CATALOG = read_catalog()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "levels.json")) as f:
        LEVELS = json.load(f)
    PARTS[opts.only]()
    if opts.list:
        with open(opts.list, "w") as f:
            json.dump(used, f, indent=1)
    print(len(used), "fichiers,", sum(os.path.getsize(os.path.join(OUT, f)) for f in used) // 1024, "Ko")
