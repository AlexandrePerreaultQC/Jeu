"""Rend les trois propositions de chaque PNJ humain.
python render_people.py <dossier> [--lot=1] [--only=farmer,lord] [--samples=20]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import forge, people, roster

out = os.path.abspath(sys.argv[1])
opts = dict(a[2:].split('=') for a in sys.argv[2:])
lots = {'1': roster.LOT1, '2': roster.LOT2}
only = opts.get('only', '').split(',') if opts.get('only') else None
for kind, _, variants in lots[opts.get('lot', '1')]:
    if only and kind not in only:
        continue
    for i, (_, fiche) in enumerate(variants):
        forge.reset()
        forge.studio()
        objs = forge.made(people.build, fiche)
        forge.move(objs, (0, 0, 0), 0.32)
        forge.render(f'{out}/{kind}_{i + 1}.png', (0, -7.4, 1.75), (0, 0, 1.12), (420, 600), 100, int(opts.get('samples', 20)))
    print('FAIT', kind, flush=True)
