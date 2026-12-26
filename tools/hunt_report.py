#!/usr/bin/env python3
"""Résume les lignes JSON de tools/hunt.gd : python3 tools/hunt_report.py dossier/*.jsonl"""
import collections
import json
import sys

total, games_with, spots = collections.Counter(), collections.Counter(), collections.Counter()
causes, durations, example = collections.Counter(), [], {}
for path in sys.argv[1:]:
    with open(path) as lines:
        for line in lines:
            r = json.loads(line)
            durations.append(r["time"])
            causes.update(d["cause"] for d in r["deaths"])
            for kind, found in r["found"].items():
                total[kind] += found["count"]
                games_with[kind] += 1
                for e in found["examples"]:
                    where = "maison" if "maison" in e.get("near", "") else e.get("near", "")
                    key = (kind, e.get("mode", e.get("kind", "")), e.get("move", ""), where)
                    spots[key] += 1
                    example.setdefault(key, (r["island"], r["mode"], e.get("id"), e.get("t")))
if not durations:
    sys.exit("aucune partie")
print(f"{len(durations)} parties, durée moyenne {sum(durations) / len(durations):.0f} s")
for kind, count in total.most_common():
    print(f"  {kind} : {count} fois, dans {games_with[kind]} parties")
print("Endroits (exemple : île, mode, numéro, seconde) :")
for key, count in spots.most_common(20):
    print(f"  {count:4} {key} {example[key]}")
print("Morts par cause :", ", ".join(f"{k} {v}" for k, v in causes.most_common()))
