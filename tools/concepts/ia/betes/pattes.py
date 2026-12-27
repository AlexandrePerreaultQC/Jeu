"""Pattes à griffes des petits et moyens carnassiers, réglées sur les os de la bête : elles suivent
toutes seules la hanche, le genou et la pose du modèle demandé."""
import numpy as np

import atelier as At
from atelier import L, vol


def canide(b, front, girth=1.0, paw=1.0, claw=1.0, bone=1.0):
    """Haut, bas et pied d'une patte (repère de la bête, côté +x), symétriques en travers.
    girth : épaisseur ; paw : taille du pied ; bone : épaisseur du bas de la patte. Rend aussi les
    racines des griffes : [(pied, sens)]."""
    n = 'avant' if front else 'arriere'
    H, K, S = b.joint(n), b.joint(n + '_bas'), b.joint(n + '_pied')
    u = b.down / 0.54                                                                            # taille par rapport au loup
    x, fwd, g, w = H[0], (0, 0, -1), u * girth, u * bone
    hip = lambda t, dz=0.0: K + (H - K) * t + np.array([0, 0, dz * u])                          # du genou (0) à la hanche (1)
    shin = lambda t, dz=0.0: S + (K - S) * t + np.array([0, 0, dz * u])                         # de la pose (0) au genou (1)
    box = lambda P, r: [(P[:, i].min() - r, P[:, i].max() + r) for i in range(3)]
    k_ = 0.004 * max(u, 0.55)
    if front:
        up = vol(*box(np.array([hip(1.30), hip(-0.12)]), 0.105 * u * max(girth, 1)), k_)
        up.ell(hip(1.09, 0.010), (0.050 * g, 0.120 * u, 0.082 * g), 0.03 * u, (-0.10, 0, 0))
        up.loft([hip(1.21, .014), hip(1.0, .010), hip(.61, .007), hip(.235), hip(0), hip(-.085)], np.array([.044, .048, .037, .0265 * bone, .0275 * bone, .023 * bone]) * g,
                np.array([.052, .058, .043, .030 * bone, .031 * bone, .026 * bone]) * g, np.array([.060, .076, .052, .031 * bone, .030 * bone, .024 * bone]) * g, .02 * u, 30, up=fwd)
        up.ell(hip(.84, .072), (.024 * g, .042 * u, .032 * g), .03 * u)
        for sx in (1, -1):
            up.stroke([hip(.86, .02) + [sx * .040 * g, 0, 0], hip(.50, .012) + [sx * .032 * g, 0, 0], hip(.15, .004) + [sx * .022 * g, 0, 0]], .012 * u, .0035 * u, 0, .6, 16)
        low = vol(*box(np.array([shin(1.30), shin(-.02)]), .075 * u), k_ * .9)
        low.loft([shin(1.10, -.002), shin(1.0), shin(.81, -.003), shin(.46, -.001), shin(.20, -.002), shin(.123, -.002)], np.array([.024, .0285, .0250, .0220, .0230, .0215]) * w,
                 np.array([.025, .031, .027, .0235, .0240, .0225]) * w, np.array([.025, .029, .028, .0245, .0235, .0220]) * w, .015 * u, 30, up=fwd)
        low.ell(shin(.79, .029), (.012 * w, .017 * u, .012 * w), .012 * u)
    else:
        up = vol(*box(np.array([hip(1.28), hip(-.14)]), .125 * u * max(girth, 1)), k_)
        up.ell(hip(1.13, .003), (.056 * g, .140 * u, .122 * g), .03 * u, (-.20, 0, 0))
        up.loft([hip(1.07, -.010), hip(.74, -.064), hip(.426, -.050), hip(.148, -.016), hip(0), hip(-.074, -.012)], np.array([.052, .047, .034, .023 * bone, .023 * bone, .020 * bone]) * g,
                np.array([.085, .068, .040, .025 * bone, .025 * bone, .021 * bone]) * g, np.array([.095, .078, .048, .028 * bone, .027 * bone, .022 * bone]) * g, .025 * u, 34, up=fwd)
        up.ell(hip(.87, -.113), (.036 * g, .070 * u, .044 * g), .035 * u)
        up.path([hip(.555, .018), hip(.296, .032), hip(.08, .034)], np.array([.015, .011, .013]) * w, .016 * u)
        up.path([hip(.52, .002), hip(.296, .014), hip(.10, .018)], np.array([.015, .0140, .0150]) * w, .012 * u)          # peau tendue devant le tendon
        up.ell(hip(.074, .033), (.016 * w, .025 * u, .016 * w), .014 * u)
        for sx in (1, -1):
            up.stroke([hip(.63, -.02) + [sx * .040 * g, 0, 0], hip(.41, -.005) + [sx * .029 * g, 0, 0], hip(.24, .006) + [sx * .023 * g, 0, 0]], .012 * u, .004 * u, 0, .5, 16)
        low = vol(*box(np.array([shin(1.32), shin(-.02)]), .075 * u), k_ * .9)
        low.loft([shin(1.11, -.003), shin(1.0), shin(.78, .005), shin(.445, .004), shin(.193, -.002), shin(.119, -.004)], np.array([.020, .0245, .0215, .0200, .0215, .0205]) * w,
                 np.array([.022, .026, .0235, .0225, .0230, .0215]) * w, np.array([.022, .028, .025, .0235, .0225, .0210]) * w, .015 * u, 30, up=fwd)
        low.ell(shin(1.037, .021), (.016 * w, .025 * u, .017 * w), .016 * u)
    z, k = S[2], (1.0 if front else .92) * .94 * u * paw
    foot = vol((x - .09 * u * max(paw, 1), x + .09 * u * max(paw, 1)), (-.03, .125 * u), (z - .155 * u * max(paw, 1), z + .085 * u), .0028 * max(u, .55))
    lean = (-.008 if front else .012) * u                       # cheville basse : la patte s'incline sans découvrir de moignon
    foot.loft([(x, .050 * u, z + lean), (x, .042 * u, z + lean * .5 - .006 * u), (x, .034 * u, z - .026 * u)], [.0190 * w, .0270 * w, .036 * k], [.0200 * w, .0290 * w, .037 * u], [.0200 * w, .0270 * w, .036 * u], .012 * u, 12, up=fwd)
    foot.ell((x, .028 * u, z - .020 * u), (.036 * k, .028 * u, .052 * k), .015 * u)
    claws = []
    for dx, dz, r in ((.0165, -.086, .0185), (.0405, -.064, .0170)):
        for sx in (1, -1):
            c = np.array([x + sx * dx * k, .026 * k, z + dz * k])
            out = L.unit([sx * dx * 4.0, 0, -1])
            foot.path([c - out * .045 * u + [0, .018 * u, 0], c + [0, .010 * u, 0], c + out * .016 * u + [0, -.003 * u, 0]], [r * .85 * k, r * 1.06 * k, r * .80 * k], .006 * u, 14)
            claws.append((c + out * .026 * k + [0, -.002 * u, 0], out))
    foot.ell((x, .010 * u, z - .012 * u), (.022 * k, .016 * u, .022 * k), .008 * u)
    foot.shape(lambda X, Y, Z: -Y, (x - .2, -.05, z - .3), (x + .2, .03, z + .3), .003 * u, 'keep')
    return up, low, foot, claws


def griffes(b, claws, light=(96, 86, 76), dark=(34, 30, 30), size=1.0):
    """Pose les griffes de canide() sur les pieds. claws : {'avant': [...], 'arriere': [...]}."""
    u = b.down / 0.54
    for n, spots in claws.items():
        bag = L.Kitbag()
        for foot, way in spots:
            At.griffe(bag, 'corne', foot, way + np.array([0, -.10, 0]), (0, 1, 0), .026 * u * size, .0060 * u * size, .7)
        b.bag(n + '_pied', bag, {'corne': At.corne(light, dark)}, weight=.9)
