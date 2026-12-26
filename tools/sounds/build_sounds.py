#!/usr/bin/env python3
"""Fabrique assets/sounds/*.wav à partir d'enregistrements CC0 (opengameart.org).

    python3 -I tools/sounds/build_sounds.py --src=DOSSIER

DOSSIER : un sous-dossier par source de SOURCES (nom = clé), avec les fichiers
téléchargés depuis la page indiquée et décompressés. Il faut ffmpeg et numpy.
La durée de chaque son vient de son entrée « len » dans sound_catalog.gd, son niveau
de levels.json (celui de la synthèse qu'il remplace). Voir docs/credits.md.
"""
import argparse, glob, json, os, re, subprocess, wave
import numpy as np

RATE = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "sounds")

# clé : (page sur opengameart.org/content/, auteur, titre)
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
    "chest": ("100-cc0-metal-and-wood-sfx", "rubberduck", "100 CC0 metal and wood SFX"),
    "coins": ("coin-sounds", "syncopika", "coin sounds"),
    "anvil": ("blacksmiths-hammer", "VishwaJai", "Blacksmith's Hammer"),
    "rain": ("rain-loopable", "Ylmir", "Rain (loopable)"),
    "waves": ("beach-ocean-waves", "jasinski (découpe : qubodup)", "Beach Ocean Waves"),
    "park": ("park-ambiences", "Thimras", "Park ambiences"),
    "birds": ("ambient-bird-sounds", "isaiah658", "Ambient Bird Sounds"),
    "crickets": ("crickets-ambient-noise-loopable", "Wolfgang_", "Crickets Ambient Noise - loopable"),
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


def load(key, pattern):
    f = path(key, pattern)
    _now.add((key, os.path.basename(f)))
    if f not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(RATE),
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64)
        _cache[f] = x
    return _cache[f]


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
      decay=0.0, r=0.04, gate=0.06):
    """Une couche : un extrait, normalisé à 1, coupé à son attaque, réglé, posé à « at »."""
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
    return (int(at * RATE), fade(x, 0.001, r) * gain)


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
    with open(os.path.join(OUT, file + ".import"), "w") as f:
        f.write('[remap]\n\nimporter="keep"\n')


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
                             crack(k + 1, gain=0.35, dur=0.18)])
        mix("hit_blunt", k, [thud(k + 4, pitch=0.9), boot(k + 1, gain=0.3, lp=2000)])
        mix("hit_mace", k, [thud(k + 7, pitch=0.65), twig(1 + k % 2, gain=0.6, dur=0.2, pitch=0.8),
                            metal(k + 1, gain=0.25, lp=2500, decay=8)])
        mix("hit_arrow", k, [thud(k + 2, pitch=1.3, lp=3000), meat([2, 4, 7][k], gain=0.6, pitch=1.25, dur=0.1)])
        mix("hit_confirm", k, [thud(k + 1, pitch=1.6, hp=250, lp=3500, dur=0.08)])
        # Tête : craquement sec, choc mat, et l'éclat clair du métal juste derrière.
        mix("headshot", k, [twig(1 + k % 2, pitch=1.15, hp=1200, dur=0.07, gain=1.0),
                            thud(k + 1, pitch=1.2, gain=0.95, dur=0.12),
                            meat([0, 4, 7][k], gain=0.55, dur=0.09),
                            clash([1, 6, 9][k], at=0.012, hp=1800, pitch=1.1, gain=0.6, decay=7),
                            S("tiny", "metal-hammer-hit-0%d.wav" % (1 + k % 2), at=0.018, hp=1500,
                              pitch=[1.25, 1.35, 1.15][k], gain=0.8, decay=9)])
        mix("block", k, [wood(k + 1, pitch=0.8), thud(k + 3, gain=0.8), metal(k + 1, gain=0.2, decay=15)])
        mix("arrow_stick", k, [wood(k + 4, pitch=1.15, dur=0.14), thud(k + 6, gain=0.5, lp=1500, dur=0.1),
                               S("battle", "Bow.wav", pitch=1.7, at=0.035, gain=0.18, decay=12)])
    for k in range(2):
        mix("parry", k, [clash([12, 21][k]), clash([30, 35][k], at=0.008, gain=0.5)])
        mix("guard_break", k, [S("metalwood", "wood_breaking_0%d.ogg" % (k + 1)), thud(k + 7, pitch=0.6),
                               metal(k + 3, gain=0.5, pitch=0.8)])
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
        mix("boar_cry", k, [S("boar", "boar_0.ogg", pitch=[1.0, 0.88, 1.12][k])])
    for k in range(2):
        mix("bear_cry", k, [S("bear", "bear_0%d.ogg" % (k + 1), dur=1.15)])
        mix("troll_roar", k, [S("bear", "bear_0%d.ogg" % (k + 1), pitch=0.68),
                              S("rpg", "ogre%d.wav" % (k + 1), pitch=0.8, gain=0.6)])
        mix("knight_clang", k, [S("metalwood", "metal_slam_01.ogg", pitch=[0.8, 0.7][k]),
                                clash([17, 25][k], at=0.3, pitch=0.7, gain=0.7),
                                S("metalwood", "metal_sheet_0%d.ogg" % (k + 1), at=0.55, gain=0.6)])
    for k in range(3):
        mix("wings", k, [S("wings", "*.ogg", pitch=[1.5, 1.75, 1.35][k])])
    # Sabots : un coup = bois creux + terre, sans métal.
    def clop(i, at):
        return [wood(1 + i % 9, pitch=0.75, lp=2200, dur=0.09, at=at, decay=20),
                thud(1 + i % 10, pitch=0.85, lp=900, at=at, gain=0.8, dur=0.1),
                boot(1 + i % 4, at=at, gain=0.25)]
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
    mix("gates", 0, [S("metalwood", "wood_squeak_01.ogg", pitch=0.45, lp=2500),
                     S("metalwood", "wood_squeak_02.ogg", at=0.9, pitch=0.5, lp=2500),
                     S("metalwood", "metal_sheet_01.ogg", pitch=0.5, gain=0.3, lp=1500),
                     S("metalwood", "wood_slam_01.ogg", at=2.25, pitch=0.6),
                     thud(7, at=2.25, pitch=0.5, gain=0.8)])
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
    return found


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--src", required=True)
    args.add_argument("--list", help="écrit ici la liste fichier -> sources (JSON)")
    opts = args.parse_args()
    SRC = opts.src
    CATALOG = read_catalog()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "levels.json")) as f:
        LEVELS = json.load(f)
    build()
    if opts.list:
        with open(opts.list, "w") as f:
            json.dump(used, f, indent=1)
    print(len(used), "fichiers,", sum(os.path.getsize(os.path.join(OUT, f)) for f in used) // 1024, "Ko")
