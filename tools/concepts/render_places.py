"""python render_places.py <dossier> places|zones [--only=cote] [--samples=20] [--vues=0,1]"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forge, scenery

out = os.path.abspath(sys.argv[1])
opts = dict(a[2:].split('=') for a in sys.argv[3:])
if sys.argv[2] == 'places':
    from places import PLACES as LIST
else:
    from zones import ZONES as LIST
only = opts.get('only', '').split(',') if opts.get('only') else None
for key, _, variants in LIST:
    if only and key not in only:
        continue
    for i, (_, build, views) in enumerate(variants):
        forge.reset()
        scenery._cache.clear()
        build(random.Random(10 + i))
        for j, (cam, target, lens) in enumerate(views):
            if 'vues' in opts and str(j) not in opts['vues'].split(','):
                continue
            scenery.shot(f'{out}/{key}_{i + 1}_{j + 1}.png', cam, target, lens, int(opts.get('samples', 20)))
        print('FAIT', key, i + 1, flush=True)
