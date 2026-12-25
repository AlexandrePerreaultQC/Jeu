#!/usr/bin/env python3
"""La musique de la vidéo d'intro : un air de bataille pour cuivres, chœur, cordes et tambours.

Tout est ici : les notes (PARTITION) et les instruments, calculés à partir de sinus et de bruit.
Aucun échantillon ni morceau existant. Composé pour ce jeu.

    python3 tools/music/compose_intro.py assets/music/intro.ogg

Demande numpy et ffmpeg. Le même hasard à chaque fois : le même fichier.
"""
import subprocess
import sys

import numpy as np

RATE = 44100
BPM = 144.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
RING = 1.6  # secondes de résonance après le dernier coup
PEAK = 0.89  # -1 dB
rng = np.random.default_rng(7)

# --- PARTITION -------------------------------------------------------------------------
# Un accord par mesure : (basse, notes du chœur et des cordes tenues).
CHORDS = {
    "Dm": ("D2", "D4 F4 A4"), "Bb": ("A#1", "D4 F4 A#4"), "F": ("F2", "C4 F4 A4"),
    "C": ("C2", "C4 E4 G4"), "Gm": ("G2", "D4 G4 A#4"), "A": ("A1", "C#4 E4 A4"),
    "D": ("D2", "D4 F#4 A4"),
}
# Parties : (nom, accords). Les mesures se suivent ; la vidéo se coupe sur elles.
PARTS = [
    ("aube", "Dm Dm Bb C"),
    ("marche", "Dm Bb F C"),
    ("bataille", "Dm Bb F C Dm Bb Gm A"),
    ("lumiere", "Bb F Gm A"),
    ("couronne", "Dm Bb F C Bb C"),
]
# Force de chaque partie dans le mélange : le calme fait la bataille.
FORCE = {"aube": 0.5, "marche": 0.7, "bataille": 1.0, "lumiere": 0.62, "couronne": 1.12}
# Mélodies « note:temps », une mesure entre deux barres.
CALL = "D4:3 A3:1 | D4:2 E4:2 | F4:3 D4:1 | E4:2 G4:2"
MARCH = "D4:1.5 A3:0.5 D4:1 E4:1 | F4:2 D4:2 | C4:1.5 F4:0.5 A4:1 G4:1 | G4:1 E4:1 C4:2"
THEME = ("D5:1.5 A4:0.5 D5:1 E5:1 | F5:2 D5:1 A#4:1 | C5:1.5 F5:0.5 A5:1 G5:1 | G5:1 E5:1 C5:2 | "
         "D5:1.5 A4:0.5 D5:1 F5:1 | F5:1 G5:0.5 F5:0.5 D5:2 | A#5:1.5 A5:0.5 G5:1 F5:1 | E5:2 C#5:1 E5:1")
LIGHT = "D5:3 F5:1 | C5:3 A4:1 | A#4:2 D5:1 G5:1 | E5:4"
CROWN = ("D5:1.5 A4:0.5 D5:1 E5:1 | F5:2 D5:1 A#4:1 | C5:1.5 F5:0.5 A5:1 G5:1 | G5:1 E5:1 C5:2 | "
         "D5:1.5 F5:0.5 A#5:1 A5:1 | G5:1 A5:1 C6:2")
# Doubles croches des cordes graves : accents 3+3+3+3+2+2, degrés de l'accord (0 basse, 1, 2, 3 octave).
PULSE = [0, 0, 0, 3, 0, 0, 2, 0, 0, 3, 0, 0, 2, 0, 1, 0]
ACCENTS = {0, 3, 6, 9, 12, 14}
# Tambours, par mesure de 16 : X fort, x doux, . rien.
DRUMS = {
    "aube": ["X...............", "X.........x.x...", "X...............", "X.......x.x.x.xx"],
    "marche": ["X.....x.X.....x.", "X.....x.X...x.x."],
    "bataille": ["X..x..X..x..X.X.", "X..x..X..xx.X.XX"],
    "lumiere": ["X...............", "................", "X...............", "X...x...x.x.xxxx"],
    "couronne": ["X..x..X..x..X.X.", "X.xx..X.xx..XXXX"],
}
CLAPS = {"bataille": "....X.......X...", "couronne": "....X.......X.xx"}  # caisse claire
CRASHES = [0, 4, 8, 12, 20, 22, 24, 26]  # mesures où sonne la cymbale
RISES = [(2, 4), (6, 8), (17.5, 20)]     # montées de bruit, de la mesure à la mesure
SNARE_ROLL = (18.5, 20)                  # roulement avant le retour du thème

SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name, octave=0):
    step = SEMITONES[name[0]] + ("#" in name)
    return 440.0 * 2 ** ((step - 9 + 12 * (int(name[-1]) + octave - 4)) / 12)


def melody(text):
    """[(temps, nom, durée)], en vérifiant que chaque mesure a quatre temps."""
    out, at = [], 0.0
    for bar in text.split("|"):
        start = at
        for item in bar.split():
            name, length = item.split(":")
            out.append((at, name, float(length)))
            at += float(length)
        assert abs(at - start - 4) < 1e-6, bar
    return out


# --- INSTRUMENTS -----------------------------------------------------------------------
def env(count, attack, release, sustain=1.0, decay=0.15):
    t = np.arange(count) / RATE
    out = np.minimum(t / attack, 1.0) ** 1.5
    out *= sustain + (1 - sustain) * np.exp(-t / decay)
    tail = min(int(release * RATE), count)
    out[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail)) ** 2
    return out


def harmonics(freq, count, weight, detune=0.0, vibrato=0.0, phase=None):
    """Une voix : des harmoniques, weight(fréquences) -> force (nombre, ou une courbe dans le temps)."""
    t = np.arange(count) / RATE
    bend = np.zeros(count)
    if vibrato:
        rate = rng.uniform(4.8, 5.8)
        bend = vibrato * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6.28)) * np.minimum(t / 0.5, 1)
    turn = 2 * np.pi * np.cumsum(freq * 2 ** ((detune + bend) / 1200)) / RATE + rng.uniform(0, 6.28)
    out = np.zeros(count)
    for k in range(1, int(min(14000 / freq, 48)) + 1):
        out += weight(k, k * freq) * np.sin(k * turn + (0 if phase is None else phase * k))
    return out


def brass(freq, seconds, power=1.0):
    """Le son s'ouvre à l'attaque : c'est ce qui fait le cuivre."""
    count = int((seconds + 0.12) * RATE)
    t = np.arange(count) / RATE
    bright = (900 + 3600 * power) * (1 - np.exp(-t / 0.045)) * (0.62 + 0.38 * np.exp(-t / 0.22)) + 250
    out = np.zeros((2, count))
    for side, cents in [(0.25, -7), (0.75, 6), (0.5, 0)]:
        voice = harmonics(freq, count, lambda k, f: np.exp(-f / bright) / k ** 0.55, cents + rng.normal(0, 2), 7)
        out += np.outer([np.cos(side * np.pi / 2), np.sin(side * np.pi / 2)], voice)
    return out * env(count, 0.028, 0.12, 0.78, 0.25)


def ensemble(freq, seconds, weight, voices, attack, release, vibrato=14, spread=11):
    count = int((seconds + release) * RATE)
    out = np.zeros((2, count))
    for side in np.linspace(0.08, 0.92, voices):
        voice = harmonics(freq, count, weight, rng.normal(0, spread), vibrato)
        out += np.outer([np.cos(side * np.pi / 2), np.sin(side * np.pi / 2)], voice)
    return out / np.sqrt(voices) * env(count, attack, release)


def bow(k, f):
    return np.exp(-f / 3800) / k


def ah(k, f):
    """Voix ouverte : trois formants."""
    peaks = [(720, 130, 1.0), (1150, 170, 0.55), (2750, 320, 0.22)]
    return (sum(g * np.exp(-((f - c) / w) ** 2 / 2) for c, w, g in peaks) + 0.10 * np.exp(-f / 900)) / k ** 0.25


def spiccato(freq):
    count = int(0.2 * RATE)
    t = np.arange(count) / RATE
    out = np.zeros((2, count))
    for side, cents in [(0.2, -9), (0.45, 4), (0.7, 10)]:
        voice = harmonics(freq, count, lambda k, f: np.exp(-f / 3400) / k ** 0.8 * np.exp(-t * (6 + f / 500)), cents)
        out += np.outer([np.cos(side * np.pi / 2), np.sin(side * np.pi / 2)], voice)
    out += band(rng.normal(0, 1, (2, count)), 1500, 6000) * np.exp(-t / 0.012) * 0.5
    return out * np.minimum(t / 0.004, 1) * np.exp(-t / 0.085)


def band(sound, low, high):
    """Passe-bande doux, dans le domaine des fréquences."""
    f = np.fft.rfftfreq(sound.shape[-1], 1 / RATE)
    gain = 1 / np.sqrt(1 + (low / np.maximum(f, 1e-3)) ** 6) / np.sqrt(1 + (f / high) ** 6)
    return np.fft.irfft(np.fft.rfft(sound) * gain, sound.shape[-1])


def taiko(size=1.0, power=1.0):
    count = int(1.5 * RATE)
    t = np.arange(count) / RATE
    base = 52 / size
    turn = 2 * np.pi * np.cumsum(base * (1 + 1.3 * np.exp(-t / 0.028))) / RATE
    skin = np.sin(turn) * np.exp(-t / (0.34 * size)) + 0.45 * np.sin(1.59 * turn) * np.exp(-t / 0.13)
    skin += 0.25 * np.sin(2.14 * turn) * np.exp(-t / 0.08)
    out = np.tile(np.tanh(1.8 * skin * power), (2, 1))
    slap = band(rng.normal(0, 1, (2, count)), 250, 2600)
    return out + slap * np.exp(-t / 0.022) * 2.2 * power ** 2


def snare(power=1.0):
    count = int(0.45 * RATE)
    t = np.arange(count) / RATE
    wires = band(rng.normal(0, 1, (2, count)), 900, 8500) * np.exp(-t / 0.085) * 1.6
    return power * (wires + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.8)


def crash():
    count = int(3.0 * RATE)
    t = np.arange(count) / RATE
    metal = sum(np.sin(2 * np.pi * f * t + p) for f, p in zip(rng.uniform(2500, 11000, 40), rng.uniform(0, 6.28, 40)))
    out = band(rng.normal(0, 1, (2, count)), 2800, 15000) * 1.3 + 0.06 * metal
    return out * (np.exp(-t / 0.75) * 0.8 + np.exp(-t / 0.07) * 0.6)


def rise(seconds):
    count = int(seconds * RATE)
    up = np.linspace(0, 1, count)
    noise = rng.normal(0, 1, (2, count))
    return (band(noise, 400, 2500) * (1 - up) + band(noise, 2000, 12000) * up) * up ** 2.6


def bell(freq):
    count = int(4.0 * RATE)
    t = np.arange(count) / RATE
    parts = [(0.5, 0.5, 2.0), (1, 1, 1.4), (1.19, 0.6, 1.0), (1.5, 0.4, 0.8), (2, 0.7, 0.7), (2.74, 0.4, 0.4), (4.1, 0.25, 0.2)]
    return np.tile(sum(g * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / d) for r, g, d in parts), (2, 1))


# --- MÉLANGE ---------------------------------------------------------------------------
BARS = sum(len(chords.split()) for _, chords in PARTS)
TOTAL = int((BARS * BAR + RING) * RATE)
dry, wet = np.zeros((2, TOTAL + 5 * RATE)), np.zeros((2, TOTAL + 5 * RATE))


def put(sound, beat, gain, room, loose=0.004):
    """Pose un son à ce temps ; room : part envoyée dans la salle ; loose : humanité, en secondes."""
    at = max(int((beat * BEAT + rng.normal(0, loose)) * RATE), 0)
    sound = sound[:, :dry.shape[1] - at] * gain
    dry[:, at:at + sound.shape[1]] += sound
    wet[:, at:at + sound.shape[1]] += sound * room


def sing(text, bar, octave, gain, power, room=0.5):
    for at, name, length in melody(text):
        accent = 1.12 if at % 4 == 0 else 1.0
        put(brass(hz(name, octave), length * BEAT * 0.94, power), bar * 4 + at, gain * accent, room, 0.007)


def compose():
    start = {}
    bar = 0
    for part, chords in PARTS:
        start[part] = bar
        for k, chord in enumerate(chords.split()):
            root, upper = CHORDS[chord]
            notes = upper.split()
            beat = bar * 4
            full = part in ("bataille", "couronne")
            # Basse : tenue au calme, à la croche dans la bataille.
            if full or part == "marche":
                for eighth in range(8):
                    put(brass(hz(root, 0), 0.5 * BEAT * 0.8, 0.25), beat + eighth / 2, 0.15 if full else 0.10, 0.15)
            put(ensemble(hz(root), BAR, bow, 5, 0.12, 0.25, 6, 6), beat, 0.24 if full else 0.18, 0.3)
            # Chœur et cordes tenues.
            loud = {"aube": 0.06, "marche": 0.07, "bataille": 0.13, "lumiere": 0.19, "couronne": 0.17}[part]
            for name in notes:
                put(ensemble(hz(name), BAR, ah, 7, 0.14, 0.35, 20, 13), beat, loud, 0.8, 0.012)
                put(ensemble(hz(name), BAR, bow, 5, 0.10, 0.3), beat, loud * 0.45, 0.6, 0.012)
            # Doubles croches.
            if part != "aube" and part != "lumiere":
                degrees = [hz(root, 1), hz(notes[1], -1), hz(notes[2], -1), hz(root, 2)]
                for step, degree in enumerate(PULSE):
                    push = 1.0 if step in ACCENTS else 0.55
                    put(spiccato(degrees[degree]), beat + step / 4, 0.34 * push, 0.25, 0.003)
                    if full:
                        put(spiccato(degrees[degree] * 2), beat + step / 4, 0.17 * push, 0.3, 0.004)
            elif part == "lumiere": # harpe et cloche
                for step in range(8):
                    name = notes[[0, 1, 2, 1][step % 4]]
                    put(spiccato(hz(name, 1 + step // 4 % 2)), beat + step / 2, 0.16, 1.0)
                if k % 2 == 0:
                    put(bell(hz(notes[0], 0)), beat, 0.10, 0.8)
            # Percussions.
            rows = DRUMS[part]
            for step, mark in enumerate(rows[k % len(rows)]):
                if mark != ".":
                    power = 1.0 if mark == "X" else 0.55
                    put(taiko(1.0 if mark == "X" else 0.72, power), beat + step / 4, 0.42 * power, 0.35, 0.004)
            for step, mark in enumerate(CLAPS.get(part, "")):
                if mark != ".":
                    put(snare(1.0 if mark == "X" else 0.6), beat + step / 4, 0.30, 0.45)
            bar += 1
    sing(CALL, start["aube"], 0, 0.13, 0.25, 0.9)
    sing(MARCH, start["marche"], 0, 0.17, 0.55)
    for name, text in [("bataille", THEME), ("couronne", CROWN)]:
        sing(text, start[name], 0, 0.17, 1.0)
        sing(text, start[name], -1, 0.19, 0.7)
    for at, name, length in melody(LIGHT):
        put(ensemble(hz(name), length * BEAT, ah, 8, 0.09, 0.3, 22, 12), start["lumiere"] * 4 + at, 0.34, 0.9)
        put(ensemble(hz(name, 1), length * BEAT, bow, 6, 0.09, 0.3, 18), start["lumiere"] * 4 + at, 0.08, 0.8)
    for at, name, length in melody(CROWN): # le chœur porte aussi la fin
        put(ensemble(hz(name), length * BEAT, ah, 7, 0.06, 0.2, 20, 12), start["couronne"] * 4 + at, 0.22, 0.7)
    # Accord final, en majeur.
    end = BARS * 4
    for name in ["D3", "A3", "D4", "F#4", "A4", "D5"]:
        put(brass(hz(name), 2.0, 0.9), end, 0.15, 0.6)
    for name in ["D4", "F#4", "A4", "D5"]:
        put(ensemble(hz(name), 2.0, ah, 7, 0.05, 0.8, 20, 13), end, 0.2, 0.8)
    put(ensemble(hz("D2"), 2.0, bow, 5, 0.03, 0.8, 6, 6), end, 0.3, 0.4)
    for size in (1.0, 1.25):
        put(taiko(size), end, 0.5, 0.6, 0.0)
    for at in CRASHES:
        put(crash(), at * 4, 0.17, 0.4)
    for first, last in RISES:
        put(rise((last - first) * BAR), first * 4, 0.13, 0.4, 0.0)
    first, last = SNARE_ROLL
    steps = int((last - first) * 32)
    for k in range(steps):
        put(snare(), (first + k / 32) * 4, 0.05 + 0.20 * (k / steps) ** 2, 0.4, 0.003)


def room(sound):
    """Une grande salle : du bruit qui s'éteint, les aigus plus vite."""
    count = int(2.6 * RATE)
    t = np.arange(count) / RATE
    noise = rng.normal(0, 1, (2, count))
    echo = band(noise, 180, 2200) * np.exp(-t / 0.42) + band(noise, 2200, 7500) * np.exp(-t / 0.2) * 0.6
    echo *= np.minimum(t / 0.018, 1)
    echo /= np.sqrt((echo ** 2).sum(axis=1, keepdims=True))
    size = sound.shape[1] + count
    return np.fft.irfft(np.fft.rfft(sound, size) * np.fft.rfft(echo, size), size)[:, :sound.shape[1]]


def master(sound):
    sound = band(sound, 30, 16000)
    # La force des parties, avec un passage d'un quart de seconde de l'une à l'autre.
    curve, bar = np.zeros(TOTAL), 0
    for name, chords in PARTS:
        curve[int(bar * BAR * RATE):] = FORCE[name]
        bar += len(chords.split())
    window = int(0.25 * RATE)
    curve = np.convolve(np.pad(curve, window, "edge"), np.ones(window) / window, "same")[window:-window]
    # Crêtes arrondies.
    sound = np.tanh(sound * curve / np.percentile(np.abs(sound * curve), 99.5) * 0.72)
    fade = int(0.9 * RATE)
    sound[:, -fade:] *= np.linspace(1, 0, fade) ** 1.5
    return sound / np.abs(sound).max() * PEAK


if __name__ == "__main__":
    compose()
    sound = master((dry + 0.55 * room(wet))[:, :TOTAL])
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "5",
                    "-map_metadata", "-1", "-bitexact", sys.argv[1]], input=sound.T.astype("<f4").tobytes(), check=True)
    print("%.1f s, %d mesures" % (TOTAL / RATE, BARS))
    bar = 0
    for name, chords in PARTS:
        print("  %-9s à %5.2f s" % (name, bar * BAR))
        bar += len(chords.split())
    print("  %-9s à %5.2f s" % ("fin", bar * BAR))
