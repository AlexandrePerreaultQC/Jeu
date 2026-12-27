"""Essai de visages peints seuls : 1 femme, 2 homme, 3 vieil homme (réglage de visage.chair)."""
from atelier import *
import base as B
import coiffes as Q
import teintes as E
import visage as V

WHO = {
    1: (dict(femme=True, largeur=0.97, longueur=0.97, machoire=0.90, menton=0.92, pommettes=1.10, joues=0.05, nez=0.90, nez_large=0.92, bosse=0.15, arcade=0.6, oeil=1.06, pente=0.10, ouvert=0.45, froncement=0.10, rides=0.05, levres=1.10, bouche=0.94, sourire=-0.10, poches=0.1),
        dict(skin='pale', iris=(128, 142, 152), seed=5, brow=(30, 26, 26), brow_thick=1.05, ruddy=0.55, dirt=0.10, eye_shadow=0.35)),
    2: (dict(largeur=1.02, machoire=1.08, menton=1.10, nez=1.02, nez_large=1.1, arcade=1.15, rides=0.35, froncement=0.35, casse=0.4),
        dict(skin='halee', iris=(96, 110, 90), seed=3, stubble=0.8, brow=(52, 38, 28), brow_thick=1.2, dirt=0.3)),
    3: (dict(largeur=0.95, longueur=1.05, machoire=0.95, joues=-0.7, nez=1.18, bosse=1.2, crochu=0.8, arcade=1.3, rides=0.95, poches=0.9, tombe=0.18, ouvert=0.42),
        dict(skin='claire', iris=(110, 126, 134), seed=8, stubble=0.35, stubble_color=(150, 146, 140), brow=(150, 146, 140), brow_thick=1.3)),
}
if __name__ == '__main__':
    fresh()
    p = Perso('corps')
    traits, paint = WHO[CHOICE]
    v = V.Visage(**traits)
    p.put('tete', v.skin())
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0018 if traits.get('femme') else 0.0011)
    p.bag('tete', eyes, 80)
    if traits.get('femme'):
        import poils as W
        cap, _ = Q.cheveux(v, 'chevelure', 'poil_tete', 0.008, 900, 2, way=lambda x, y, f: (x * 6, 0.1 - 1.2 * L.step(0.03, -0.02, y), x * 0 + 0.8))
        p.put('tete', cap)
        p.paint(poil_tete=E.poil((14, 12, 13), (44, 38, 38), (92, 84, 88), (0, -0.4, 1), seed=2))
        b = L.Kitbag()
        rnd = random.Random(3)
        starts, lengths = [], []
        for ring, (y, f0, n, long) in enumerate(((0.098, 0.01, 9, 0.17), (0.088, 0.02, 15, 0.17), (0.068, 0.02, 19, 0.17), (0.040, 0.0, 17, 0.16), (0.010, -0.03, 13, 0.14))):
            for k in range(n):
                a = (k + 0.5) / n * math.tau
                r = math.sqrt(max(1 - ((y - 0.039) / 0.067) ** 2, 0.02))
                x, f = 0.074 * r * math.sin(a), -0.006 + 0.093 * r * math.cos(a)
                if f > 0.030 and y < 0.060:
                    continue
                starts.append((x, y, f))
                lengths.append(long)
        Q.meches(b, 'poil_meche', v, starts, lengths, 0.034, lambda x, y, f: (x * 9, 0.25, -0.9 + 0.3 * abs(x) * 10), 3, gravity=0.60)
        p.bag('tete', b, 80, False)
        p.tile(poil_meche=W.strands((14, 12, 13), (46, 40, 40), (104, 94, 96), 4, 20, wide=0.05, long=0.18))
    B.peindre_tete(p, v, **paint)
    p.livrer(size=1024, samples=10)
