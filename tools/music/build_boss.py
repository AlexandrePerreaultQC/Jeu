"""Refait les musiques de boss depuis les sources CC0 (docs/credits.md) : découpe, raccord en
fondu enchaîné, -18 LUFS, Ogg Vorbis sans métadonnées.
python3 tools/music/build_boss.py <dossier des sources>"""
import os
import re
import subprocess
import sys

import numpy as np

RATE = 44100
LUFS = -18.0
PEAK = 0.97
JOIN = 1.5  # secondes de fondu entre deux passages

# morceau -> (source, passages (début, fin) en secondes, fondu de boucle ; 0 : la source boucle déjà)
TRACKS = {
    "boss_troll": ("troll_3.wav", [(1.0, 91.0)], 2.5),
    "boss_sorcerer": ("sorcier_2.mp3", [(31.0, 166.0)], 3.0),
    # Le passage très faible de 11 à 23 s est retiré.
    "boss_cursed_knight": ("chevalier_3.wav", [(1.0, 11.0), (23.5, 63.5)], 3.0),
    "boss_magma_golem": ("golem_3.ogg", [(0.0, 110.0)], 3.0),
    "boss_mist_dragon": ("dragon_1.wav", [(1.0, 80.0)], 3.0),
    "boss_lord": ("seigneur_3.wav", [(0.0, None)], 0.0),
}


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2",
                          "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def cross(out, into):
    """Fondu à puissance constante de « out » vers « into » (même longueur)."""
    t = np.linspace(0.0, np.pi / 2, len(out))[:, None]
    return out * np.cos(t) + into * np.sin(t)


def cut(sound, spans, loop):
    def at(seconds):
        return len(sound) if seconds is None else int(seconds * RATE)

    body = sound[at(spans[0][0]):at(spans[0][1])]
    join = int(JOIN * RATE)
    for start, end in spans[1:]:
        part = sound[at(start):at(end)]
        body = np.concatenate([body[:-join], cross(body[-join:], part[:join]), part[join:]])
    if loop:
        # Ce qui suit la fin se fond dans le début : la reprise continue la phrase.
        n = int(loop * RATE)
        end = at(spans[-1][1])
        body = body.copy()
        body[:n] = cross(sound[end:end + n], body[:n])
    return body


def loudness(samples):
    err = subprocess.run(["ffmpeg", "-nostats", "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-i", "-",
                          "-af", "ebur128", "-f", "null", "-"], input=samples.astype(np.float32).tobytes(),
                         check=True, capture_output=True).stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def main(sources):
    target = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "music")
    for name, (source, spans, loop) in TRACKS.items():
        body = cut(decode(os.path.join(sources, source)), spans, loop)
        for _ in range(3):  # le limiteur retire un peu de niveau : on recorrige
            body = body * 10 ** ((LUFS - loudness(body)) / 20)
            over = np.abs(body) > PEAK * 0.8
            knee = PEAK * 0.8
            room = PEAK - knee
            body[over] = np.sign(body[over]) * (knee + room * np.tanh((np.abs(body[over]) - knee) / room))
        path = os.path.join(target, name + ".ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(RATE),
                        "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                        "-c:a", "libvorbis", "-b:a", "80k", path],
                       input=body.astype(np.float32).tobytes(), check=True)
        print("%s : %.1f s, %.1f LUFS" % (name, len(body) / RATE, loudness(decode(path))))


if __name__ == "__main__":
    main(sys.argv[1])
