"""71. Les bottes de niveau 2 : les crampons, les solerets du guet, les bottes du harponneur.
python e71_bottes_ferrees.py <dossier> [choix] [brouillon]   (pièces : botte, pied ; voir bottes.py)"""
from bottes import *  # noqa: F401,F403


def crampons(e):
    """Cuir noir, attelles d'acier corroyé tout autour du tibia, bout et talon ferrés, un cadre de fer à pointes sous la semelle."""
    b = Botte(-0.125, loose=0.0020, heel=0.010, sole=0.012, bumps=0.5)
    b.etoffe(e, 'cuir_botte')
    b.plaque(e, 'pied', 'bout', 'metal_bout', BOUT(0.116), 0.0034, 340, 0.0009)
    b.plaque(e, 'pied', 'talon', 'metal_bout', TALON(-0.352), 0.0032, 240, 0.0009)
    fourrure(e, 'botte', 'revers', b.anneau(-0.136, 0.0044, 34), 0.0150, tons=NOIRE, way=(0, -1.0, 0), closed=True, rows=(-0.7, 0.0, 0.7, 1.4, 2.1), back=1, teeth=0.0095, long=2.3, seed=3, ton='noire')
    bag = L.Kitbag()
    for q, demi, haut in ((0.0, 0.21, -0.158), (-0.56, 0.18, -0.164), (0.56, 0.18, -0.164), (-1.10, 0.18, -0.172), (1.10, 0.18, -0.172)):
        eclisse(bag, 'metal_attelle', b.tige, q, -0.312, haut, 0.0042, 'metal_rivet', demi, 5, 0.0030, 0.0034)
    e.add('botte', bag, 'attelles', 40)
    bag = L.Kitbag()
    for y in (-0.206, -0.268):
        courroie(bag, 'cuir_sangle', b.tige, y, 0.0066, 0.0092, 24)
        b.boucler(bag, 'metal_rivet', y, 1.62, 0.020, 0.024, 0.0126, 0.0021)
    e.add('botte', bag, 'sangles', 45)
    bag = L.Kitbag()
    b.cercle(bag, 'metal_cadre', 0.0045, 0.0125, 0.0010, 0.0032, 30)
    pts = b.semelle(0.008, 12, 0.0030)
    for p, d in pts:
        pique(bag, 'metal_cadre', p + Y * 0.003, L.unit(-Y + d * 0.42), 0.0050, 0.0185, 4, d, 0.62, 0.45)
    for s in (-1, 1):                                                          # les montants du cadre et leurs anneaux
        for z in (-0.012, -0.092):
            G = np.array([[b.dessus(z + dz, s * q, 0.0024) for dz in (-0.0055, 0.0, 0.0055)] for q in (2.02, 1.72, 1.42)])
            coque(bag, 'metal_cadre', G, thick=0.0026, dedans=(0.0, SOL + 0.02, z))
    e.add('pied', bag, 'cadre', 35)
    bag = L.Kitbag()
    for z0, z1 in ((-0.012, -0.092), (-0.092, -0.012)):                        # deux chaînes croisées sur le cou-de-pied
        K.chain(bag, 'metal_chaine', [b.dessus(z0 + (z1 - z0) * (k + 1.42) / 2.84, k, 0.0042) for k in np.linspace(-1.42, 1.42, 9)], 0.0150, 0.0017, None, 8, 4)
    e.add('pied', bag, 'chaines', 60)

    def attelle(t):
        c, h = plate(t, 5, (30, 29, 28), (92, 89, 84), 'z')
        a = tour(t.P)[0]
        d = np.min([np.abs(np.abs(a - q) * 0.071 - w) for q, w in ((0.0, 0.0112), (-0.56, 0.0092), (0.56, 0.0092), (-1.10, 0.0092), (1.10, 0.0092))], 0)
        return incruster(t, c, h, L.step(0.0009, 0.0005, d), ((104, 100, 93), (184, 178, 165)), 5, worn=0.10)
    e.recipes.update({
        'cuir_botte': cousu('noir', 4, 0.34), 'metal_attelle': attelle, 'metal_bout': fer_noir(6, 0.03, 1.3, 0.52), 'metal_rivet': metal('argent', 7), 'cuir_sangle': cuir_gras(((38, 30, 24), (84, 66, 50)), 8, 0.3),
        'metal_cadre': fer_noir(9, 0.16, 0.8, 0.78), 'metal_chaine': fer_noir(10, 0.10, 0.2, 0.9)})
    e.fine.update({'metal_attelle': 1.15})


def solerets(e):
    """Cuir rouge sombre sous des lames d'acier bordées de laiton : le pied articulé, le tibia sous une plate à la tour, une rosace à la cheville."""
    b = Botte(-0.125, loose=0.0010, heel=0.014, sole=0.012, bumps=0.3, profil=(PROFIL[0], tuple(r + 0.0020 * k for r, k in zip(PROFIL[1], (0, 0, 0, 0.3, 0.7, 1, 1)))))
    b.etoffe(e, 'cuir_botte')
    b.plaque(e, 'pied', 'bout', 'metal_lame', BOUT(0.128, 3.0), 0.0036, 340, 0.0009)
    b.plaque(e, 'pied', 'talon', 'metal_lame', TALON(-0.346), 0.0034, 240, 0.0009)
    bag = L.Kitbag()
    for j in range(5):
        z = -0.034 - 0.0200 * j
        b.lame(bag, 'metal_lame', z, z - 0.0265, 0.0044 - 0.0002 * j, 0.0046, 1.62 - 0.03 * j, 11, 'metal_laiton', 0.0016, 0.0020, pli=0.004)
    e.add('pied', bag, 'lames', 45)
    bag = L.Kitbag()
    haut = lambda a: -0.166 - 0.010 * min((a / 1.05) ** 2, 1)
    A_ = np.linspace(-1.20, 1.20, 11)
    G = np.array([[b.tige(-0.322 + 0.016 * abs(a) / 1.2 + (haut(a) + 0.322 - 0.016 * abs(a) / 1.2) * t, a, 0.0062 - 0.0022 * max(abs(a) - 0.8, 0) / 0.4 + 0.0060 * math.exp(-(a / 0.12) ** 2) + 0.0025 * (t == 0) * (abs(a) < 1.0)) for a in A_] for t in (0.0, 0.08, 0.32, 0.62, 0.90, 1.0)])
    coque(bag, 'metal_greve', G, thick=0.0030, rim='metal_laiton', r=0.0021, dedans=AXE + Y * -0.24)
    e.add('botte', bag, 'greve', 45)
    bag = L.Kitbag()
    for s in (-1, 1):
        n_ = X * s
        disque(bag, 'metal_rosace', b.tige(-0.318, s * 1.62, 0.0058), n_, Y, 0.0160, 0.0060, 0.0030, 16, 'metal_laiton', 0.0019)
        K.dome(bag, 'metal_laiton', b.tige(-0.318, s * 1.62, 0.0128), n_, 0.0042, 0.7, 7, 2)
    for y in (-0.205, -0.270):
        K.strap(bag, 'cuir_courroie', b.f, [b.tige(y, q) for q in np.linspace(1.12, math.tau - 1.12, 13)], 0.0150, 0.0034, 0.0010, 22, smooth=3)
        b.boucler(bag, 'metal_laiton', y, 1.80, 0.021, 0.025, 0.0064, 0.0022)
    e.add('botte', bag, 'courroies', 45)

    def revers(X_, Y_, Z_):
        a = np.arctan2(X_ - F(AXE[0]), -(Z_ - F(AXE[2])))
        return F(-0.150) - F(0.0085) * (np.abs(((a / math.tau * 9) % 1) - 0.5) < 0.27).astype(F) - Y_
    b.plaque(e, 'botte', 'revers', 'cuir_revers', revers, 0.0044, 520, 0.0008)
    d = De.Dessin(0.060, 0.120, step=0.0002)                                   # la tour, sur la grève
    trait = lambda P_, w, v=1.0, f=False: d.stroke(np.asarray(P_, float), w, v, f)
    for k in (-1, 1):
        trait(De.curve([(k * 0.021, 0.046), (k * 0.0235, 0.010), (k * 0.019, -0.030), (0.0, -0.052)], 40), 0.0011)
        trait(De.curve([(k * 0.0185, 0.043), (k * 0.0208, 0.010), (k * 0.0166, -0.028), (0.0, -0.047)], 40), 0.0005)
    trait([(-0.021, 0.046), (0.021, 0.046)], 0.0011)

    def greve(t):
        c, h = plate(t, 15, meule='z')
        a, y = tour(t.P)
        x = a * 0.072
        m = np.maximum(d.read(x, y + 0.238) * (np.abs(a) < 1.0), W.tower(x, y + 0.232, 0.034) * (np.abs(a) < 0.9))
        g = np.abs(np.abs(a) - 0.62)
        c = c * (1 - 0.38 * L.step(0.030, 0.006, g))[:, None]                  # deux cannelures
        return L.mix(c * (1 - 0.5 * np.clip(m * 1.6, 0, 1))[:, None], dorure(t, 'laiton', 16), m), h + 0.0004 * m

    def rosace(t):
        c, h = plate(t, 17)
        p = t.P - np.where(t.P[:, :1] > 0, b.tige(-0.318, 1.62)[None], b.tige(-0.318, -1.62)[None]).astype(F)
        q, r = np.arctan2(p[:, 1], p[:, 2]), np.hypot(p[:, 1], p[:, 2])
        k = np.abs(((q / math.tau * 10) % 1) - 0.5) * 2
        return c * (1 - 0.50 * L.step(0.75, 1.0, k) * (r > 0.005))[:, None], h - 0.0007 * k
    e.recipes.update({
        'cuir_botte': cousu(((40, 17, 15), (88, 38, 31)), 14, 0.22), 'cuir_revers': cuir_gras('basane', 18, 0.4), 'cuir_courroie': cuir_gras(((34, 24, 19), (78, 54, 40)), 19, 0.3), 'metal_lame': lambda t: plate(t, 20, ton=0.84), 'metal_greve': greve,
        'metal_laiton': metal('laiton', 21), 'metal_rosace': rosace})
    e.fine.update({'metal_greve': 1.35, 'metal_rosace': 1.3})


def harponneur(e):
    """Phoque sombre, écailles de bronze sur le cou-de-pied et le tibia, éclisses d'os de baleine liées de cordes, taquets d'os."""
    b = Botte(-0.125, loose=0.0026, heel=0.005, sole=0.010, bumps=0.4)
    b.etoffe(e, 'cuir_phoque', 'cuir_pied')
    b.plaque(e, 'pied', 'bout', 'metal_bout', BOUT(0.122, 3.0), 0.0034, 340, 0.0009)
    fourrure(e, 'botte', 'duvet', b.anneau(-0.133, 0.0034, 34), 0.0115, tons=GIVRE, ton='givre', way=(0, -1.0, 0), closed=True, rows=(-0.6, 0.1, 0.8, 1.5), back=1, teeth=0.0085, long=2.0, seed=5)
    bag = L.Kitbag()
    pied_ = lambda z, q, off: b.dessus(z, q, off)
    for j in range(4):                                                         # les écailles du pied, du bout vers la jambe (plus loin, on est dans la tige)
        z, m = -0.110 + 0.0195 * j, (5, 6)[j % 2]
        for k in range(m):
            q = (k - (m - 1) / 2) * 0.46
            if abs(q) < 1.45:
                ecaille_dure(bag, 'metal_ecaille', pied_, z, q, -0.0255, 0.245, 0.0030, 0.0078, 0.0016, (0, SOL + 0.02, z), 0.0022)
    e.add('pied', bag, 'ecailles', 40)
    bag = L.Kitbag()
    jambe = lambda y, a, off: b.tige(y, a, off)
    for j in range(5):                                                         # et celles du tibia
        y, m = -0.288 + 0.0245 * j, (3, 4)[j % 2]
        for k in range(m):
            a = (k - (m - 1) / 2) * 0.36
            ecaille_dure(bag, 'metal_ecaille', jambe, y, a, -0.0330, 0.195, 0.0030, 0.0086, 0.0018, AXE + Y * y, 0.0024)
    for s in (-1, 1):                                                          # les éclisses d'os, de chaque côté et derrière
        for a in (0.98, 1.44, 1.90, 2.36):
            eclisse(bag, 'os_eclisse', b.tige, s * a, -0.308, -0.166 - 0.004 * (a - 0.98), 0.0036, None, 0.165, 5, 0.0036)
    e.add('botte', bag, 'garde', 40)
    bag = L.Kitbag()
    b.cable(bag, 'corde', -0.182, 0.0034, 2, 0.0100, ref=K.CORD)
    b.cable(bag, 'corde', -0.286, 0.0034, 3, 0.0100, ref=K.CORD)
    p = b.tige(-0.286 - 0.0065, 1.0, 0.0150)
    K.ball(bag, 'corde', p, 0.0066, X, 5, 9)
    for k in (-1, 1):
        K.rope(bag, 'corde', [p, b.tige(-0.306, 1.0 + 0.12 * k, 0.0120), b.tige(-0.326, 1.0 + 0.16 * k, 0.0085)], 0.0024, 5, 5)
    dent(bag, 'os_dent', b.tige(-0.181, 0.62, 0.0130) + Y * 0.002, -Y + X * 0.10, 0.036, 0.0062, 0.004, X)        # une dent pendue au câble du haut
    e.add('botte', bag, 'cordes', 60)
    bag = L.Kitbag()
    for z in (-0.022, -0.031):
        K.rope(bag, 'corde', [b.dessus(z, q, 0.0050 - 0.0030 * (abs(q) > 1.5)) for q in np.linspace(-1.95, 1.95, 11)], 0.0032, 13, 6)
    b.cercle(bag, 'metal_bout', 0.0055, 0.0118, 0.0016, 0.0026, 30)
    for i, (p, d) in enumerate(b.semelle(0.006, 18, 0.0024)):
        if i % 2 == 0:
            pique(bag, 'os_dent', p + Y * 0.001, L.unit(-Y + d * 0.35), 0.0050, 0.0135, 5, d, 0.7, 0.5)
    e.add('pied', bag, 'taquets', 45)
    peau, semelle_ = PHOQUE(24, 0.62), cousu(((32, 27, 23), (70, 58, 47)), 25, 0.35)

    def bas(t):
        (c_, h), (c2, h2) = peau(t), semelle_(t)
        k = L.step(0.0010, -0.0010, t.P[:, 1] - SOL - 0.036)
        return L.mix(c_, c2, k), h * (1 - k) + h2 * k
    e.recipes.update({'cuir_phoque': peau, 'cuir_pied': bas, 'metal_ecaille': metal('bronze', 26, 0.35), 'metal_bout': bronze(27, 0.12, 0.35), 'os_eclisse': os_vieux(28, 1, 0.7, 0.86), 'os_dent': os_vieux(29)})
    e.cord('corde', (74, 60, 40), (150, 128, 92))


CHOIX = {'numero': 71, 'element': 'Les bottes ferrées (niveau 2)', 'choix': {
    1: {'titre': 'Les crampons', 'texte': "Cuir noir, attelles d'acier corroyé, chaînes croisées, cadre à pointes pour la glace.", 'fait': crampons},
    2: {'titre': 'Les solerets du guet', 'texte': "Pied articulé en lames d'acier et de laiton, plate à la tour sur le tibia.", 'fait': solerets},
    3: {'titre': 'Les bottes du harponneur', 'texte': "Phoque sombre, écailles de bronze, éclisses d'os de baleine, taquets d'os.", 'fait': harponneur}}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
