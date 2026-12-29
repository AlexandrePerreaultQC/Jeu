"""La langue des dragons : de vrais cris enregistrés, à qui l'on fait dire des mots inventés pour ce jeu.

Un cri d'homme ralenti donne la voix, une bête le corps. On ôte au cri la couleur de sa bouche (flat) : il ne
reste que le grain de sa gorge. Puis on lui redessine, son par son, les résonances d'une gueule de géant (speak).
Les mots, leur sens et leurs moments : docs/sons.md, « La langue des dragons ».

Pour changer un mot : WORDS (« say » : son:durée[:dB] …). Une voix : THROATS. Un son de la langue : SOUNDS.
"""
import numpy as np

RATE = 22050
N, HOP = 1024, 128  # fenêtre et pas de l'analyse
TREMBLE = 1.4       # dB : une grosse voix n'est jamais égale
TIRES = (0.3, -13)  # sur cette part de la fin, un mot perd tant de dB
JAW = (250.0, 800.0, 0.6) # la première résonance d'une bouche fermée, puis grande ouverte (Hz) ; sous 1, la gueule exagère

# --- Les sons de la langue ------------------------------------------------------------------
# f : résonances d'une bouche d'homme (Hz) ; dB : force ; nasal : creux du nez (Hz), nose : part qui y passe ; roll : part roulée ;
# hiss : souffle [milieu, largeur (Hz), dB] ; burst : l'éclat qui suit une fermeture [milieu, largeur (Hz), s, dB] ;
# puff : le souffle derrière l'éclat (s) ; rasp : part du souffle qui racle.
SOUNDS = {
    "a": {"f": (800, 1230, 2550, 3500)}, "â": {"f": (700, 1020, 2500, 3450)}, "è": {"f": (600, 1780, 2500, 3500)},
    "é": {"f": (430, 2050, 2650, 3500), "dB": -1}, "i": {"f": (300, 2250, 2950, 3600), "dB": -3}, "o": {"f": (600, 900, 2450, 3300)},
    "ô": {"f": (430, 760, 2400, 3300), "dB": -1}, "ou": {"f": (330, 780, 2250, 3200), "dB": -3},
    "an": {"f": (640, 960, 2600, 3500), "nasal": 1500, "nose": 0.45}, "on": {"f": (480, 780, 2500, 3300), "dB": -1, "nasal": 1300, "nose": 0.45},
    "m": {"f": (260, 950, 2150, 3200), "dB": -9, "nasal": 750}, "n": {"f": (280, 1500, 2500, 3400), "dB": -9, "nasal": 1350},
    "l": {"f": (370, 1150, 2700, 3500), "dB": -5}, "r": {"f": (480, 1250, 1950, 3300), "dB": -2, "roll": 0.65},
    "v": {"f": (320, 950, 2250, 3300), "dB": -8, "hiss": (1100, 3800, -20)},
    "b": {"f": (220, 800, 2200, 3200), "dB": -24, "burst": (650, 900, 0.022, -3)},
    "d": {"f": (220, 1700, 2600, 3400), "dB": -24, "burst": (3300, 2500, 0.016, -6)},
    "g": {"f": (220, 1900, 2300, 3300), "dB": -24, "burst": (1500, 900, 0.030, -4)},
    "k": {"f": (400, 1800, 2300, 3300), "dB": -70, "burst": (1700, 1100, 0.034, 1), "puff": 0.06},
    "t": {"f": (400, 1800, 2700, 3400), "dB": -70, "burst": (3800, 3200, 0.020, -2), "puff": 0.05},
    "kh": {"f": (500, 1350, 2400, 3300), "dB": -26, "hiss": (1350, 900, -5), "rasp": 0.5},
    "s": {"f": (320, 1600, 2600, 3500), "dB": -60, "hiss": (5600, 2600, -9)},
    "h": {"f": (650, 1200, 2500, 3400), "dB": -30, "hiss": (1300, 1800, -12)},
    "_": {"f": (500, 1300, 2400, 3400), "dB": -80},
}

# --- Une gorge par dragon -------------------------------------------------------------------
# size : taille de sa gueule (1 : un homme ; plus petit : plus grande) ; roll : r roulés (par s) ; air : souffle dans
# la voix (dB) ; loose : gueule plus ou moins molle ; tilt : éclat (dB par octave) ; cords : ses cordes vocales, des
# enregistrements [source, fichier, de (s), à (s), vitesse, force, grain].
THROATS = {
    # Le Vieux Roi des glaces : rauque, usé, la voix qui casse.
    "frost": {"size": 0.70, "roll": 20.0, "air": -25.0, "loose": 1.0, "tilt": -0.5, "cords": [
        ("yell", "3yell9.wav", 0.40, 1.93, 0.30, 1.0, 3.0), ("yell", "3yell2.wav", 0.28, 1.38, 0.165, 0.35, 2.0),
        ("camel", "camel_02.flac", 0.0, 6.0, 1.0, 0.35, 0.0)]},
    # Le Dragon des aurores : il chante à deux voix, à la quinte.
    "aurora": {"size": 0.84, "roll": 25.0, "air": -20.0, "loose": 1.1, "tilt": -1.0, "cords": [
        ("yell", "3yell2.wav", 0.28, 1.38, 0.40, 1.0, 2.0), ("yell", "3yell2.wav", 0.30, 1.36, 0.60, 0.55, 1.0),
        ("yell", "3yell1.wav", 0.75, 1.80, 0.205, 0.45, 2.0), ("camel", "camel_01.flac", 0.0, 2.9, 1.3, 0.3, 0.0)]},
    # Le Dormeur sous la colline : une voix de roche, si grave qu'on en compte les battements.
    "hill": {"size": 0.63, "roll": 15.0, "air": -28.0, "loose": 1.0, "tilt": 0.5, "cords": [
        ("yell", "yell4.wav", 0.48, 1.45, 0.205, 1.0, 6.0), ("yell", "3yell9.wav", 0.40, 1.93, 0.12, 0.3, 4.0),
        ("camel", "camel_02.flac", 0.0, 7.5, 0.62, 0.45, 0.0)]},
}


def parse(say):
    """« m:.5:-3 ô:.7 » -> [(son, durée, dB)]."""
    found = []
    for part in say.split():
        bits = part.split(":")
        found.append((bits[0], float(bits[1]), float(bits[2]) if len(bits) > 2 else 0.0))
    return found


def lips(say):
    """La gueule au fil du mot : [[seconde, ouverture de 0 à 1]…]. La première résonance d'un son monte quand la mâchoire descend."""
    shut, wide, more = JAW
    found, t = [[0.0, 0.0]], 0.0
    for name, seconds, dB in parse(say):
        opened = min(max((SOUNDS[name]["f"][0] - shut) / (wide - shut), 0.0), 1.0) ** more * 10 ** (min(dB, 0.0) / 40)
        found += [[round(t + part * seconds, 2), round(opened, 2)] for part in ((0.5,) if seconds < 0.2 else (0.25, 0.75))]
        t += seconds
    return found + [[round(t, 2), 0.0]]


# --- Outils ---------------------------------------------------------------------------------
def slow(x, pitch, rate):
    """Joué « pitch » fois plus vite (plus grave sous 1), rendu à RATE, sans repliement."""
    m = int(round(len(x) / pitch * RATE / rate))
    spec, out = np.fft.rfft(x), np.zeros(m // 2 + 1, complex)
    k = min(len(spec), len(out))
    out[:k] = spec[:k]
    return np.fft.irfft(out, m) * (m / len(x))


def stretch(x, n, seg=0.16, seek=0.012):
    """À n échantillons sans changer sa hauteur : des tranches qui se recouvrent, calées l'une sur l'autre."""
    s, w = int(seg * RATE), int(seek * RATE)
    h, win, out = s // 2, np.hanning(s + 1)[:s], np.zeros(n + 2 * s)
    x = np.pad(x, (w, s + w + max(0, 2 * s - len(x))))
    room, last = len(x) - s - 2 * w - h, None
    for k in range(n // h + 1):
        at = int(min(k * h / n, 1.0) * room) + w
        if last is not None:
            near = x[at - w:at + w + s]
            fit = np.correlate(near, x[last + h:last + h + s], "valid")
            at += int(np.argmax(fit / (np.sqrt(np.convolve(near ** 2, np.ones(s), "valid")) + 1e-9))) - w
        out[k * h:k * h + s] += x[at:at + s] * win
        last = at
    return out[h:h + n]


def bend(x, curve, n):
    """Le même cri à n échantillons, dont la hauteur suit curve [(s, facteur)…]."""
    at = np.concatenate([[0.0], np.cumsum(np.interp(np.arange(n) / RATE, *zip(*curve)))[:-1]])
    need = int(at[-1]) + 2
    if need > len(x):
        x = stretch(x, need)
    return np.interp(at, np.arange(len(x)), x)


def grit(x, much):
    """La gorge qui force : des harmoniques de plus, jusque dans l'aigu."""
    if much <= 0.0:
        return x
    x = np.tanh(much * x / np.sqrt(np.mean(x ** 2)))
    x = x + 0.35 * x ** 2
    return x - x.mean()


def frames(x):
    w, x = np.sqrt(np.hanning(N + 1)[:N]), np.pad(x, N)
    return np.fft.rfft(np.stack([x[i:i + N] * w for i in range(0, len(x) - N, HOP)]), axis=1)


def unframe(spec, n):
    w, parts = np.sqrt(np.hanning(N + 1)[:N]), np.fft.irfft(spec, N, axis=1)
    out, norm = np.zeros(HOP * len(spec) + N), np.zeros(HOP * len(spec) + N)
    for i, part in enumerate(parts):
        out[i * HOP:i * HOP + N] += part * w
        norm[i * HOP:i * HOP + N] += w * w
    return (out / np.maximum(norm, 0.3))[N:N + n]


def smooth(x, k, axis=0):
    g = np.hanning(2 * max(int(k), 1) + 3)[1:-1]
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, len(g) // 2, "edge"), g / g.sum(), "valid"), axis, x)


def flat(x, wide=260.0):
    """Le souffle seul : un cri sans la couleur de sa bouche ni ses nuances."""
    spec = frames(x)
    power = np.abs(spec) ** 2
    colour = smooth(smooth(power, wide * N / RATE, 1), 2)
    spec = spec / np.sqrt(colour + 1e-5 * colour.max(1, keepdims=True) + 1e-7 * power.max())
    level = np.sqrt(np.mean(np.abs(spec) ** 2, 1, keepdims=True))
    return spec / np.maximum(level, 1e-3 * level.max())


def unit(x):
    return x / max(np.sqrt(np.mean(x ** 2)), 1e-9)


def band(x, middle, width):
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return unit(np.fft.irfft(np.fft.rfft(x) * np.exp(-((f - middle) / width) ** 2), len(x)))


def low(x, hz):
    f = np.fft.rfftfreq(2 * len(x), 1 / RATE)
    return np.fft.irfft(np.fft.rfft(x, 2 * len(x)) / np.sqrt(1 + (f / hz) ** 4))[:len(x)]


def pole(f, middle, width):
    """Une résonance."""
    c, b = middle[:, None], width[:, None] ** 2 / 4
    return (c * c + b) / np.sqrt(((f - c) ** 2 + b) * ((f + c) ** 2 + b))


# --- La voix --------------------------------------------------------------------------------
def speak(load, throat, word, seed=0):
    """Un mot dans une gorge. word : say, pitch [(s, facteur)…], et au besoin whistle [(s, Hz, force)…], le chant de
    gorge : une harmonique qui siffle au-dessus de la voix."""
    say, size, step = parse(word["say"]), throat["size"], HOP / RATE
    rng = np.random.default_rng(1000 + seed)
    ends = np.cumsum([p[1] for p in say])
    n = int(ends[-1] * RATE)
    voice, body = np.zeros(n), None
    for key, name, a, b, pitch, gain, much in throat["cords"]:
        raw = load(key, name, 44100)[int(a * 44100):int(b * 44100)]
        spec = flat(grit(bend(slow(raw, pitch, 44100), word["pitch"], n), much))
        if body is None:
            body = _mouth(say, ends, throat, word, len(spec), rng)
        voice += unframe(spec * body["shape"] * gain, n) * np.sqrt(N / 2)
    t = np.arange(n) / RATE
    beat = np.cumsum(np.interp(t, body["t"], throat["roll"] * (1 + 0.3 * smooth(rng.standard_normal(len(body["t"])), 0.12 / step)))) / RATE * 2 * np.pi
    voice *= 1 - np.interp(t, body["t"], body["roll"]) * (1 - np.clip(0.8 - 0.8 * np.cos(beat), 0, 1))
    return voice + _noises(say, ends, throat, voice, beat, rng)


def _mouth(say, ends, throat, word, m, rng):
    """La forme de la gueule, tranche par tranche : ce qu'elle laisse passer de chaque fréquence."""
    size, step = throat["size"], HOP / RATE
    t = (np.arange(m) - N // HOP + N / 2 / HOP) * step
    which = np.minimum(np.searchsorted(ends, np.clip(t, 0, ends[-1] - 1e-6), "right"), len(say) - 1)
    track = lambda read, soft: smooth(np.array([read(SOUNDS[say[i][0]], say[i]) for i in which], float), soft / step / 2)
    f = np.fft.rfftfreq(N, 1 / RATE)[None, :]
    nose = track(lambda s, p: s.get("nose", 1.0) if "nasal" in s else 0.0, 0.06)
    shape = np.ones((m, f.shape[1]))
    for q, width in enumerate((95.0, 120.0, 190.0, 260.0)):
        middle = track(lambda s, p: s["f"][q], 0.11) * size * (1 + 0.12 * smooth(rng.standard_normal(m), 0.15 / step))
        shape *= pole(f, middle, np.full(m, width * throat["loose"] * size) + (60 * nose if q == 0 else 0))
    for middle, width in ((4400.0, 420.0), (5600.0, 600.0)):
        shape *= pole(f, np.full(m, middle * size), np.full(m, width))
    dip = track(lambda s, p: s.get("nasal", 900.0), 0.11)[:, None] * size
    shape *= 1 - nose[:, None] * 0.9 * np.exp(-((f - dip) / (260.0 * size)) ** 2)
    shape *= 10 ** (throat["tilt"] / 20 * np.log2(np.maximum(f, 160.0) / 160.0)) * (1 - np.exp(-(f / 55.0) ** 2))
    if "whistle" in word:
        at, hz, much = zip(*word["whistle"])
        shape *= 1 + np.interp(t, at, much)[:, None] * np.exp(-((f - np.exp(np.interp(t, at, np.log(hz)))[:, None]) / 45.0) ** 2)
    shape /= np.sqrt(np.mean(shape ** 2, 1, keepdims=True))
    # Sa force : celle de chaque son, un tremblement naturel, et le souffle qui lui manque à la fin du mot.
    tired = np.clip((t - ends[-1]) / (TIRES[0] * ends[-1]) + 1, 0, 1) ** 1.5 * TIRES[1]
    force = track(lambda s, p: s.get("dB", 0.0) + p[2], 0.07) + TREMBLE * smooth(rng.standard_normal(m), 0.07 / step) * 3 + tired
    shape *= 10 ** (force / 20)[:, None]
    return {"t": t, "shape": shape, "roll": track(lambda s, p: s.get("roll", 0.0), 0.04)}


def _noises(say, ends, throat, voice, beat, rng):
    """Les bruits de bouche : souffles, éclats des consonnes, et l'air qui passe dans la voix."""
    n, scale = len(voice), throat["size"] ** 0.6
    out, white = np.zeros(n), rng.standard_normal(n + RATE)
    for (name, seconds, extra), end in zip(say, ends):
        sound, a, b = SOUNDS[name], int((end - seconds) * RATE), int(end * RATE)
        if "hiss" in sound:
            middle, width, force = sound["hiss"]
            edge = int(0.035 * RATE)
            lo, hi = max(a - edge, 0), min(b + edge, n)
            swell = np.sin(np.minimum(1, np.minimum(np.arange(hi - lo), np.arange(hi - lo)[::-1]) / (2.0 * edge)) * np.pi / 2) ** 2
            swell = swell * (1 - sound.get("rasp", 0.0) * (0.5 + 0.5 * np.cos(beat[lo:hi] * 1.35)))
            out[lo:hi] += band(white[lo:hi], middle * scale, width * scale) * swell * 10 ** ((force + extra) / 20)
        if "burst" in sound:
            middle, width, fall, force = sound["burst"]
            puff = sound.get("puff", 0.0)
            q = np.arange(max(min(int((fall * 5 + puff * 3) * RATE), n - b), 0)) / RATE
            if len(q):
                hit = band(white[b:b + len(q)], middle * scale, width * scale) * np.exp(-q / fall) * np.minimum(q / 0.0015, 1)
                if puff:
                    hit += 0.35 * band(white[a:a + len(q)], 1500 * scale, 1500 * scale) * np.exp(-(q / (puff * 0.6) - 1) ** 2)
                out[b:b + len(q)] += hit * 10 ** ((force + extra) / 20)
    loud = np.sqrt(np.maximum(np.convolve(voice ** 2, np.ones(400) / 400, "same"), 0))
    return out + band(white[:n], 1700 * scale, 1500 * scale) * loud * 10 ** (throat["air"] / 20)


# --- L'air autour ---------------------------------------------------------------------------
def thump(at, hz, gain, seconds=0.7):
    """Le coup sourd d'un mot qui éclate : l'air qu'il pousse."""
    q = np.arange(int(seconds * RATE)) / RATE
    x = np.sin(2 * np.pi * np.cumsum(hz * (0.55 + 0.45 * np.exp(-q * 9))) / RATE) * np.exp(-q * 5.5) * np.minimum(q / 0.012, 1)
    return (int(at * RATE), x * gain)


def slopes(x, n, echoes, tail, fade=0.9, dark=1400.0):
    """Les versants qui répondent : des échos [(s, dB, au-dessus de tant de Hz ils s'éteignent)…], puis ce qui traîne
    entre les parois (tail, dB)."""
    out = np.zeros(n)
    out[:min(len(x), n)] = x[:n]
    for at, dB, hz in echoes:
        k = int(at * RATE)
        part = low(x, hz)[:max(n - k, 0)]
        out[k:k + len(part)] += part * 10 ** (dB / 20)
    q = np.arange(int(fade * 3 * RATE)) / RATE
    room = np.random.default_rng(5).standard_normal(len(q)) * np.exp(-q / fade * 2.3) * np.minimum(q / 0.08, 1)
    m = len(x) + len(q)
    part = np.fft.irfft(np.fft.rfft(low(x, dark), m) * np.fft.rfft(room, m), m)[:n] / np.sqrt(np.sum(room ** 2))
    out[:len(part)] += part * 10 ** (tail / 20)
    return out


# --- Ce qu'ils disent -----------------------------------------------------------------------
# who : la gorge ; say : le mot ; pitch : sa mélodie ; whistle : le chant de gorge ; voice : force de la voix ; beast : ce
# que la bête y ajoute, [source, fichier, réglages de build_sounds.S] ; thumps : ses coups sourds [s, Hz, force] ; air :
# où il résonne (AIRS). Une liste par son : ses variantes.
AIRS = {
    "far": {"echoes": [(0.28, -8, 2600), (0.61, -12, 1900), (1.07, -16, 1400), (1.65, -20, 1000)], "tail": -15, "fade": 1.4},
    "near": {"echoes": [(0.16, -14, 2200), (0.39, -18, 1500)], "tail": -21, "fade": 0.6},
}
APE, DEEP, BEAR, TROLL = ("gorilla", "gorilla_roar.flac"), ("roar", "monster_roar.wav"), ("bear", "bear_02.flac"), ("troll", "troll-roars*.ogg")
REX, CAMEL, STONES = ("trex", "t-rex_calls.mp3"), ("camel", "camel_01.flac"), ("magic", "stones_0%d.ogg")
# Un cri fini : force avec laquelle on resserre ses nuances (0 : pas du tout, 1 : tout au même niveau), et sur combien de secondes.
SQUEEZE = (0.45, 0.04)

WORDS = {
    # Le Vieux Roi des glaces.
    "frost_cry": [{"who": "frost", "say": "m:.50:-5 v:.14 ô:.55 r:.30 a:.50:1 s:.15 k:.09 an:1.15:2 r:.60:-3 h:.40:-8",
                   "pitch": [(0, .70), (.5, .95), (.9, 1.0), (1.5, .90), (2.0, .92), (2.25, 1.12), (2.9, 1.02), (3.6, .78), (4.4, .58)],
                   "whistle": [(0, 800, 0), (.08, 800, 4), (.46, 1500, 4), (.70, 800, 0)], "air": "far",
                   "beast": [(*APE, {"at": 2.22, "pitch": .50, "gain": .15}), (*DEEP, {"at": 2.18, "pitch": .9, "gain": .175, "r": .8}),
                             (*BEAR, {"at": 2.5, "pitch": .6, "gain": .11})],
                   "thumps": [(.64, 62, .25), (2.24, 74, .8)]}],
    "frost_word": [{"who": "frost", "say": "i:.16 v:.07 è:.20 r:.14 n:.09 ô:.46:2 r:.28:-2 h:.12:-8", "pitch": [(0, .95), (.5, .98), (.7, 1.18), (1.1, 1.0), (1.5, .74)], "air": "near",
                    "beast": [(*APE, {"at": .60, "pitch": .62, "gain": .1})], "thumps": [(.66, 74, .5)]},
                   {"who": "frost", "say": "i:.15 v:.07 è:.22 r:.15 n:.08 ô:.44:2 r:.30:-2 h:.12:-8", "pitch": [(0, 1.02), (.5, .94), (.7, 1.10), (1.1, .96), (1.5, .70)], "air": "near",
                    "beast": [(*BEAR, {"at": .62, "pitch": .7, "gain": .1})], "thumps": [(.67, 70, .5)]}],
    "frost_might": [{"who": "frost", "say": "k:.09 r:.18 an:.58:1 d:.08 è:.36 v:.11 ô:1.05:2 r:.45:-2 h:.20:-8",
                     "pitch": [(0, .85), (.5, .98), (1.2, .92), (1.42, 1.15), (2.0, 1.04), (2.5, .82), (3.1, .60)], "air": "near",
                     "beast": [(*DEEP, {"at": 1.36, "pitch": 1.0, "dur": 1.6, "gain": .175, "r": .6}), (*APE, {"at": 1.40, "pitch": .55, "gain": .15})],
                     "thumps": [(.10, 66, .3), (1.41, 74, .8)]}],
    "frost_roar": [{"who": "frost", "say": "h:.08 r:.16 a:.35 â:.80:1 h:.35:-5", "pitch": [(0, .85), (.3, 1.15), (.9, 1.02), (1.8, .66)], "voice": .8, "air": "near",
                    "beast": [(*APE, {"at": .10, "pitch": .60, "gain": .5}), (*DEEP, {"at": .05, "pitch": 1.0, "dur": 1.6, "gain": .5, "r": .4})], "thumps": [(.2, 70, .4)]},
                   {"who": "frost", "say": "g:.06 r:.22 è:.25 â:.85:1 r:.35:-4", "pitch": [(0, .80), (.35, 1.08), (1.0, .96), (1.8, .62)], "voice": .8, "air": "near",
                    "beast": [(*BEAR, {"at": .08, "pitch": .62, "gain": .45}), (*TROLL, {"ev": 4, "at": .1, "pitch": .8, "gain": .5})], "thumps": [(.24, 66, .4)]}],
    "frost_hurt": [{"who": "frost", "say": "k:.06 a:.24:1 â:.22 h:.20:-6", "pitch": [(0, 1.3), (.2, 1.45), (.7, .85)], "beast": [(*APE, {"at": .05, "pitch": .8, "gain": .4})]},
                   {"who": "frost", "say": "kh:.09 è:.30:1 h:.25:-6", "pitch": [(0, 1.35), (.2, 1.4), (.7, .80)], "beast": [(*BEAR, {"at": .05, "pitch": .85, "gain": .4})]}],
    "frost_death": [{"who": "frost", "say": "v:.12 ô:1.0:1 r:.90:-2 ô:.50:-7 h:.80:-10", "pitch": [(0, 1.05), (.5, 1.0), (1.4, .72), (2.4, .45), (3.4, .35)], "air": "near",
                     "beast": [(*DEEP, {"at": .1, "pitch": .8, "dur": 2.3, "gain": .4, "r": .8}), ("thud", "impact.7.ogg", {"at": 2.5, "pitch": .35, "gain": .5}),
                               ("magic", "stones_03.ogg", {"at": 2.55, "pitch": .5, "gain": .3})], "thumps": [(2.5, 58, .9)]}],
    # Le Dragon des aurores.
    "aurora_cry": [{"who": "aurora", "say": "n:.35:-6 é:.60 l:.12 ou:.50 n:.16 a:.70:2 i:1.25:2 h:.15:-8",
                    "pitch": [(0, .80), (.4, 1.0), (.95, 1.0), (1.1, .89), (1.6, .89), (1.8, 1.19), (2.4, 1.19), (2.7, 1.33), (3.5, 1.33), (3.85, 1.1)],
                    "whistle": [(0, 1000, 0), (.08, 1000, 4), (.34, 1700, 4), (.5, 1700, 0), (2.2, 1700, 0), (2.7, 2350, 4), (3.4, 1500, 4), (3.7, 1500, 0)], "air": "far",
                    "beast": [(*CAMEL, {"at": 1.72, "pitch": 1.1, "gain": .08, "r": .8}), (*TROLL, {"ev": 0, "at": 1.76, "pitch": 1.1, "gain": .1})], "thumps": [(1.74, 82, .5)]}],
    "aurora_word": [{"who": "aurora", "say": "l:.09 ou:.20 m:.11 a:.24:1 i:.14 n:.09 é:.42:2 h:.12:-8", "pitch": [(0, .89), (.35, .89), (.5, 1.0), (.8, 1.0), (.95, 1.33), (1.4, 1.19)], "air": "near",
                     "whistle": [(0, 1700, 0), (.85, 1700, 0), (.95, 1700, 4), (1.25, 2350, 4)], "beast": [(*TROLL, {"ev": 1, "at": .85, "pitch": 1.2, "gain": .09})], "thumps": [(.87, 82, .35)]},
                    {"who": "aurora", "say": "l:.09 ou:.21 m:.11 a:.23:1 i:.15 n:.09 é:.40:2 h:.12:-8", "pitch": [(0, 1.0), (.35, 1.0), (.5, .89), (.8, .89), (.95, 1.19), (1.4, 1.0)], "air": "near",
                     "whistle": [(0, 2000, 0), (.85, 2000, 0), (.95, 2000, 4), (1.25, 1600, 4)], "beast": [(*CAMEL, {"at": .85, "pitch": 1.3, "dur": .6, "gain": .09})], "thumps": [(.88, 82, .35)]}],
    "aurora_might": [{"who": "aurora", "say": "n:.14 ou:.36 i:.30 v:.12 a:.62:1 l:.14 é:1.05:2 h:.25:-8", "pitch": [(0, 1.19), (.5, 1.19), (.7, 1.0), (.95, 1.0), (1.1, 1.33), (1.5, 1.33), (1.75, .89), (2.6, .84), (3.0, .70)], "air": "near",
                      "whistle": [(0, 1300, 0), (.5, 1300, 0), (.65, 2300, 4), (.9, 1700, 2), (1.6, 1700, 0), (1.8, 1700, 4), (2.7, 1100, 4)],
                      "beast": [(*TROLL, {"ev": 4, "at": 1.66, "pitch": .9, "gain": .14})], "thumps": [(1.68, 72, .8)]}],
    "aurora_roar": [{"who": "aurora", "say": "h:.06 è:.28 a:.85:1 i:.25 h:.25:-6", "pitch": [(0, .95), (.35, 1.25), (.9, 1.19), (1.6, .80)], "voice": .85, "air": "near",
                     "beast": [(*CAMEL, {"at": .05, "pitch": 1.0, "dur": 1.5, "gain": .35, "r": .5}), (*TROLL, {"ev": 0, "at": .05, "pitch": 1.0, "gain": .4})], "thumps": [(.15, 78, .3)]},
                    {"who": "aurora", "say": "l:.10 è:.35 o:.35 a:.75:1 h:.25:-6", "pitch": [(0, 1.0), (.4, 1.33), (.8, 1.19), (1.6, .84)], "voice": .85, "air": "near",
                     "beast": [(*APE, {"at": .1, "pitch": .85, "gain": .4}), (*TROLL, {"ev": 3, "at": .1, "pitch": 1.0, "gain": .4})], "thumps": [(.18, 78, .3)]}],
    "aurora_hurt": [{"who": "aurora", "say": "h:.04 é:.36:1 h:.20:-6", "pitch": [(0, 1.4), (.2, 1.6), (.6, 1.0)], "beast": [(*TROLL, {"ev": 5, "at": .03, "pitch": 1.2, "gain": .35})]},
                    {"who": "aurora", "say": "h:.05 a:.20:1 i:.25 h:.20:-6", "pitch": [(0, 1.3), (.2, 1.7), (.6, 1.1)], "beast": [(*APE, {"at": .03, "pitch": 1.0, "gain": .3})]}],
    "aurora_death": [{"who": "aurora", "say": "é:.55:1 ou:1.20 n:1.10:-3 h:.50:-10", "pitch": [(0, 1.33), (.5, 1.19), (1.2, .89), (2.2, .67), (3.3, .45)], "air": "near",
                      "whistle": [(0, 2300, 0), (.6, 2300, 3), (1.8, 1100, 4), (2.6, 700, 3), (2.9, 700, 0)],
                      "beast": [(*CAMEL, {"at": .1, "pitch": .8, "dur": 2.4, "gain": .25, "r": .9}), ("thud", "impact.7.ogg", {"at": 2.5, "pitch": .4, "gain": .5}),
                                ("magic", "stones_03.ogg", {"at": 2.55, "pitch": .6, "gain": .25})], "thumps": [(2.5, 62, .8)]}],
    # Le Dormeur sous la colline.
    "hill_cry": [{"who": "hill", "say": "m:.60:-2 ou:.50 g:.11 r:.30 on:.75:1 d:.10 an:1.35:2 m:.45:-4",
                  "pitch": [(0, .75), (.6, 1.0), (1.3, 1.0), (2.1, .92), (2.4, 1.12), (3.1, 1.0), (4.2, .62)], "air": "far",
                  "beast": [("magic", "stones_01.ogg", {"at": 1.15, "pitch": .45, "gain": .15, "lp": 3500}), ("magic", "stones_04.ogg", {"at": 2.32, "pitch": .4, "gain": .2, "lp": 3500}),
                            (*DEEP, {"at": 2.3, "pitch": .7, "gain": .2, "r": 1.0})],
                  "thumps": [(1.21, 56, .5), (2.36, 62, 1.0)]}],
    "hill_word": [{"who": "hill", "say": "g:.08 r:.16 a:.28:1 v:.08 an:.26 d:.08 ou:.42:2 r:.24:-2", "pitch": [(0, 1.0), (.5, 1.02), (.9, .96), (1.0, 1.15), (1.6, .75)], "air": "near",
                   "beast": [("magic", "stones_02.ogg", {"at": .08, "pitch": .5, "gain": .15, "lp": 3500})], "thumps": [(.08, 58, .5), (.95, 62, .7)]},
                  {"who": "hill", "say": "g:.08 r:.17 a:.26:1 v:.08 an:.28 d:.08 ou:.40:2 r:.25:-2", "pitch": [(0, 1.06), (.5, .96), (.9, .92), (1.0, 1.10), (1.6, .70)], "air": "near",
                   "beast": [("magic", "stones_03.ogg", {"at": .08, "pitch": .5, "gain": .15, "lp": 3500})], "thumps": [(.08, 56, .5), (.96, 60, .7)]}],
    "hill_might": [{"who": "hill", "say": "t:.08 on:.60:1 b:.10 a:.42:1 r:.28 g:.10 on:1.15:2 h:.25:-6", "pitch": [(0, 1.0), (.6, .92), (1.4, .95), (1.65, 1.14), (2.2, 1.0), (3.0, .60)], "air": "near",
                    "beast": [(*DEEP, {"at": 1.55, "pitch": .7, "dur": 1.5, "gain": .2, "r": .6}), ("magic", "stones_04.ogg", {"at": 1.57, "pitch": .42, "gain": .2, "lp": 3500})],
                    "thumps": [(.09, 58, .5), (.79, 58, .4), (1.6, 62, 1.0)]}],
    "hill_roar": [{"who": "hill", "say": "g:.07 r:.28 ou:.30 â:.90:1 h:.30:-6", "pitch": [(0, .85), (.5, 1.08), (1.1, 1.0), (1.9, .62)], "voice": .8, "air": "near",
                   "beast": [(*DEEP, {"at": .05, "pitch": .7, "dur": 1.7, "gain": .6, "r": .5}), ("magic", "stones_01.ogg", {"at": .1, "pitch": .5, "gain": .25, "lp": 2500})], "thumps": [(.1, 58, .5)]},
                  {"who": "hill", "say": "m:.18 b:.08 r:.20 ô:.90:1 r:.40:-3", "pitch": [(0, .85), (.5, 1.05), (1.1, .95), (1.9, .60)], "voice": .8, "air": "near",
                   "beast": [(*REX, {"start": 5.6, "at": .1, "pitch": .8, "dur": 1.7, "gain": .5, "r": .5}), (*TROLL, {"ev": 4, "at": .1, "pitch": .6, "gain": .4})], "thumps": [(.26, 58, .5)]}],
    "hill_hurt": [{"who": "hill", "say": "g:.07 ô:.45:1 h:.20:-6", "pitch": [(0, 1.35), (.2, 1.5), (.7, .9)], "beast": [(*APE, {"at": .06, "pitch": .55, "gain": .4})]},
                  {"who": "hill", "say": "m:.12 è:.35:1 h:.25:-6", "pitch": [(0, 1.3), (.25, 1.45), (.7, .85)], "beast": [("magic", "stones_02.ogg", {"at": .1, "pitch": .7, "gain": .3, "lp": 3000})]}],
    "hill_death": [{"who": "hill", "say": "m:.30 ô:1.10:1 r:.80:-2 ou:.70:-6 m:.80:-8", "pitch": [(0, 1.05), (.6, 1.0), (1.5, .75), (2.6, .50), (3.7, .36)], "air": "near",
                    "beast": [(*DEEP, {"at": .1, "pitch": .6, "dur": 2.4, "gain": .45, "r": .9}), ("thud", "impact.7.ogg", {"at": 2.5, "pitch": .3, "gain": .5}),
                              ("magic", "stones_04.ogg", {"at": 2.5, "pitch": .42, "gain": .5, "lp": 3000})], "thumps": [(2.5, 52, 1.0)]}],
}


def squeeze(x):
    """Resserre les nuances (SQUEEZE) : tout s'entend, sans salir le mot comme le ferait une saturation."""
    power, seconds = SQUEEZE
    n = int(seconds * RATE)
    loud = x * x
    for _ in range(2):
        total = np.cumsum(np.concatenate([np.full(n // 2 + 1, loud[0]), loud, np.full(n - n // 2, loud[-1])]))
        loud = (total[n:] - total[:-n])[:len(x)] / n
    loud = np.sqrt(np.maximum(loud, 0.0)) + 1e-4
    out = x * (loud / loud.max()) ** -power
    out /= np.sort(np.abs(out))[int(len(out) * 0.999)]
    return np.tanh(0.5 * out) / np.tanh(0.5)


def cry(load, S, name, k, seconds):
    """Un cri fini, à « seconds » : la voix, la bête, les coups sourds, et l'air autour."""
    word = WORDS[name][k]
    n = int(seconds * RATE)
    voice = speak(load, THROATS[word["who"]], word, seed=10 * k + len(name))
    voice = voice / np.sort(np.abs(voice))[int(len(voice) * 0.995)] * word.get("voice", 1.0)
    out = np.zeros(max(n, len(voice)))
    out[:len(voice)] = voice
    layers = [S(key, pattern, **how) for key, pattern, how in word.get("beast", [])]
    layers += [thump(*hit) for hit in word.get("thumps", [])]
    for at, x in layers:
        out[at:at + len(x)] += x[:max(len(out) - at, 0)]
    out = squeeze(out)
    return slopes(out, n, **AIRS[word["air"]]) if "air" in word else out[:n]
