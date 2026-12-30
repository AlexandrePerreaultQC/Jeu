"""Les chaumières du jeu (planche 101), dans leurs deux styles, sur n'importe quel plan."""
from plan_de_maison import *  # noqa: F401,F403


def chaumiere_des_brumes(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    F, N_ = np.asarray(FUME), np.asarray(FUME) * 1.12
    bord = ('chene', F * 0.7)
    vol = dict(tint=F * 0.86, sorte='planches', ferrure=(FER, 'lance'), ouvert=160)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('chene', F * 0.92), ('chene', F), 0.22, ouverte=angle, ferrure=(FER, 'crosses'), profond=t, mur_=bord, linteau=0.20, droite=droite, gonds=t + 0.05)
        for sg in (-1, 1):
            q = s + sg * (w / 2 + 0.11)
            frise(b, 1, 'tresse', m.at(q, h - 0.08, 0.052), m.at(q, 0.16, 0.052), m.n, 0.16, GRAVE[1])
        frise(b, 1, 'runes', m.at(s - 1.0, h + 0.121, 0.072), m.at(s + 1.0, h + 0.121, 0.072), m.n, 0.17, GRAVE[1])

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('chene', F), t, mur_=bord, volets=vol, linteau=0.10, vb=Bag()))
    for m in pignons(mai):                                                                                        # au grenier, un petit jour vitré
        fenetre(b, m, m.long / 2, H + 0.55, 0.44, 0.62, rng, ('chene', F), mur_=bord, meneaux=(1, 1), linteau=0.08)
    for m in mai.murs:
        moellons(b, m.decale(0.05), PIED, 0.72, rng, (0.50, 0.27), (0.70, 0.73, 0.78), profond=(0.03, 0.10), mousse=0.42)
        ajoute(b, crepir(Bag(), m, (0.10, 0.10, 0.10), 'crepi', 0.70, float(m.top(m.long / 2)), rng, 0.0, 3.0, 0.0, -0.045), PRES)      # le noir derrière les planches
        bardage(b, m, mai.dessus(m), 'chene', N_, 0.24, 0.05, 0.008, rng, lambda s: 0.70, spread=0.13)
        couchee(b, m, 0.80, 0.20, 0.22, rng, F, 0.09, marge=0.23)
        couchee(b, m, H - 0.12, 0.22, 0.20, rng, F, 0.08, depasse=0.10)
        if m.pignon:
            frise(b, 1, 'corbeaux', m.at(0.25, H - 0.12, 0.082), m.at(m.long - 0.25, H - 0.12, 0.082), m.n, 0.17, GRAVE[1])
            y = 0.55 * m.pignon * m.long / 2
            piece(b, m, (y / m.pignon - 0.02, H + y), (m.long - y / m.pignon + 0.02, H + y), 0.18, 0.18, F, rng, 0.07, c=0.02)
            bois_de_cerf(b, m.at(m.long / 2, H + y + 0.02, 0.07), 0.62, math.degrees(math.atan2(m.n[0], m.n[2])))
    for p, n1, n2 in mai.angles():                                                                                # les poteaux d'angle, ronds, ferrés, sur leurs pierres
        chaine_d_angle(b, p, n1, n2, PIED, 0.72, rng, 0.30, (0.21, 0.50), 'roc', (0.70, 0.73, 0.78), 0.10, 0.035, 0.08)
        tournage(b, 'chene', [(0.21, 0.70), (0.215, 0.9), (0.19, 1.8), (0.185, H + 0.02)], p, Y, 10, tints(rng, F * 0.95, 0.05), rng)
        for y in (0.98, 2.10):
            tournage(b, 'forge', [(0.208, y), (0.214, y + 0.004), (0.214, y + 0.056), (0.206, y + 0.06)], p, Y, 12, FER)
    # le toit : chaume noirci, mousse, bois croisés sur le faîte, dragons aux pignons
    sous = {}
    for a in mai.ailes:
        c, T = a.c, Bag()
        ch = Chaume(c, rng, 0.60, 0.60, 0.44, 0.16, 0.035, leve_de_porte(mai, a, 1.15, 0.24), 0.05, 5, 0.07)
        sous[a.k] = ch.dessous
        ch.poser(T, CHAUME_GRIS, 0.50, (0.74, 0.84, 0.62), frange=0.21, serre=0.095, coupe=(0.40, 0.38, 0.38), dessous=('chene', F))
        ch.faitage(T, np.asarray(CHAUME_GRIS) * 1.1, 0.52, 0.10, 0.9, 0.05, 'droit', None)
        for x in np.arange(-ch.xm + 0.25, ch.xm - 0.2, 0.62):                                                      # les fourches qui tiennent le faîte
            for sg in (-1, 1):
                d = 0.03 * sg
                p, q = np.array((x + d, float(ch.y(x, -0.20 * sg)) + 0.34, -0.24 * sg)), np.array((x + d, float(ch.y(x, 0.92 * sg, False)) + 0.075, 0.92 * sg))
                if mai.garde(a.k, *a.monde(q[0], q[2]), 0.15) and mai.garde(a.k, *a.monde(p[0], p[2]), 0.15):
                    poutre(T, 'chene', p, q, 0.085, 0.07, unit((0, 1, sg * 0.9)), tints(rng, F * 1.05, 0.07), 0.012, rng, bouts=1)
        y = float(ch.y(ch.xm, 0)) + 0.02
        for p, u, o, sz in rives(T, c, rng, y, 0.61, 0.60, 0.26, 0.055, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.62, cotes=a.bouts()):
            sculpture(T, 'dragon', 'chene', p - u * 0.10, unit(u + UP * 0.1), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 0.62, F * 1.12, 1000, sz * o[0] < 0)
        mai.poser_toit(b, T, a.k, 0.14)
    souche(b, mai, rng, 'moellon', (0.66, 0.69, 0.74), 'dalle', 0.18, mousse=0.25)
    dedans_de_maison(b, mai, 1, rng, sous)


def chaumiere_du_rivage(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BLEU, BL = (0.30, 0.52, 0.55), np.array((0.95, 0.96, 0.94))
    bord = ('crepi', BL)
    vol = dict(tint=BLEU, mat='blanc', sorte='z', ferrure=None, ouvert=165)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', BLEU), ('bois', DERIVE), 0.17, 0.0, angle, 'z', (FER, 'droit'), t, mur_=bord, linteau=0.14, droite=droite, gonds=t + 0.05)
        z = 0.34                                                                                                   # l'arche d'os de baleine, sous l'avant-toit
        for sg in (-1, 1):
            u = np.linspace(0, 1, 13)
            x = s + sg * ((w / 2 + 0.42) * np.sin(np.pi * (0.34 + 0.66 * u)) ** 0.8 + 0.03)
            x[-1] = s + sg * 0.05
            pts = m.at(x, PIED * 0.4 + 2.70 * np.sin(u * np.pi / 2) ** 1.05, z + 0.05 * np.sin(u * 3))
            tube(b, 'os', pts, np.interp(u, (0, 0.12, 0.5, 0.9, 1), (0.135, 0.105, 0.088, 0.066, 0.050)), 9, 0, 0.72, m.n, tints(rng, IVOIRE, 0.03), rng)
        ligature(b, m.at(s, PIED * 0.4 + 2.70, z + 0.012), m.d, 0.068, 0.22, 0.014)

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('blanc', (0.92, 0.94, 0.92)), t, 0.09, volets=vol, mur_=bord, vb=Bag()))
    for m in pignons(mai):
        hublot(b, b, m, m.long / 2, H + 0.95, 0.27, rng, ('blanc', (0.92, 0.94, 0.92)))
    for m in mai.murs:
        moellons(b, m, 0.30, 9 if m.pignon else H + mai.cache, rng, (0.52, 0.30), BL, 'taille', (0.015, 0.055), 0.07, 0.03, joint=(0.93, 0.94, 0.92), chaux=0.62)
        moellons(b, m.decale(0.06), PIED, 0.34, rng, (0.60, 0.34), (0.70, 0.73, 0.76), profond=(0.03, 0.10), mousse=0.2)
    for p, n1, n2 in mai.angles():                                                                                # les angles, à la chaux aussi
        chaine_d_angle(b, p, n1, n2, 0.34, H, rng, 0.34, (0.21, 0.52), 'taille', BL, 0.05, 0.055, 0.03)
        chaine_d_angle(b, p, n1, n2, PIED, 0.34, rng, 0.40, (0.21, 0.56), 'roc', (0.70, 0.73, 0.76), 0.11, 0.05, 0.08)
    sous = {}
    for a in mai.ailes:
        c, T = a.c, Bag()
        ch = Chaume(c, rng, 0.60, 0.60, 0.44, 0.24, 0.030, leve_de_porte(mai, a, 1.05, 0.22), 0.05, 0, bout=0.75)
        sous[a.k] = ch.dessous
        ch.poser(T, CHAUME_SEL, 0.26, (0.76, 0.82, 0.72), frange=0.13, serre=0.08, tache=0.12, dessous=('bois', DERIVE), brins=0.8)
        filet_du_toit(T, ch, mai, a, rng)
        mai.poser_toit(b, T, a.k, 0.14)
    x0, _, z0, x1, y1, z1 = mai.p['chimney'][0]
    souche(b, mai, rng, 'chaux', (0.93, 0.94, 0.92), 'plat', 0.12)
    tournage(b, 'tuile', [(0.15, 0), (0.15, 0.05), (0.12, 0.08), (0.11, 0.36), (0.14, 0.40), (0.14, 0.45), (0.10, 0.45), (0.10, 0.2)], ((x0 + x1) / 2, y1 - 0.02, (z0 + z1) / 2), Y, 12, (0.66, 0.40, 0.31), rng)
    filets_et_avirons(b, *plus_grand_vide(mai), rng)
    dedans_de_maison(b, mai, 3, rng, sous)


def filet_du_toit(T, ch, mai, a, rng):
    """Le filet de cordes qui tient le chaume, et les pierres qui le tendent."""
    ze = ch.zm + 0.02
    for x in np.linspace(-ch.xm + 0.32, ch.xm - 0.32, max(4, int(round(2 * ch.xm / 0.85)))):
        z = np.linspace(-ze, ze, 33)
        pts = np.stack([np.full(33, x) + 0.03 * np.sin(z * 2 + x), ch.y(np.full(33, x), np.clip(z, -ch.zm, ch.zm), False) + 0.022, z], 1)
        cord(T, pts, 0.020, 5, 0.92)
        for sg, q in ((-1, pts[0]), (1, pts[-1])):
            X_, Z_ = a.monde(q[0], q[2])
            if not mai.garde(a.k, X_, Z_, 0.05) or mai.devant_une_baie(X_, Z_, 0.45):
                continue
            o = q + (0, -rng.uniform(0.20, 0.30), 0.03 * sg)
            cord(T, [q, q + (0, -0.08, 0.04 * sg), o], 0.018, 5, 0.92)
            o = o - UP * 0.08
            boulder(T, o, (0.17, 0.20, 0.15), int(rng.integers(99)), 2, 'roc', tints(rng, (0.74, 0.77, 0.80), 0.10), rough=0.06)
            for k in range(2):
                w = np.linspace(0, 2 * np.pi, 11)
                d = np.array((math.cos(k * 1.57), 0, math.sin(k * 1.57)))
                cord(T, o + np.outer(np.cos(w), UP) * 0.110 + np.outer(np.sin(w), d) * 0.095, 0.010, 4, 0.9)
    for z in np.arange(0.55, ch.zm - 0.3, 0.80):
        for sg in (-1, 1):
            x = np.linspace(-ch.xm + 0.02, ch.xm - 0.02, max(12, int(ch.xm * 6)))
            zz = np.full(len(x), z * sg) + 0.04 * np.sin(x * 1.7 + z)
            cord(T, np.stack([x, ch.y(x, zz, False) + 0.030, zz], 1), 0.017, 5, 0.88)


def filets_et_avirons(b, m, a, z, rng):
    """Sur un pan de mur nu, de a à z : un filet qui sèche, ses flotteurs de verre, et deux avirons s'il reste de la place."""
    long = min(z - a, 4.6)
    a = (a + z - long) / 2
    avirons = long > 2.6
    fin = a + long - (1.0 if avirons else 0.0)
    k = max(3, int(round((fin - a) / 0.25)))
    s = np.linspace(a, fin, k)
    n = max(1, int(round((fin - a) / 1.0)))
    P = np.stack([m.at(s, np.full(k, 2.42 - 0.22 * i) - 0.16 * np.sin((s - a) / (fin - a) * np.pi * n) ** 2 * (1 - i / 9), np.full(k, 0.10 + 0.012 * i)) for i in range(7)], 1)
    filet_jete(b, P, (0.50, 0.60, 0.56), 0.85, (), rng)
    for q in np.linspace(a, fin, n + 1):
        poutre(b, 'bois', m.at(q, 2.45, 0.0), m.at(q, 2.50, 0.15), 0.04, 0.04, UP, DERIVE, 0.006, rng)
    for q, y, ton in zip(a + (fin - a) * np.array((0.17, 0.50, 0.82)), (1.24, 0.96, 1.20), ((0.44, 0.66, 0.60), (0.40, 0.60, 0.66), (0.56, 0.70, 0.56))):
        w = np.linspace(0, 2 * np.pi, 14)
        boule(b, 'verre', m.at(q, y, 0.22), 0.12, ton, 14, 9)
        tour_de_corde(b, m.at(q + 0.124 * np.sin(w), y + 0.124 * np.cos(w), np.full(14, 0.22)), 0.008)
    if avirons:
        for q, r in ((fin + 0.42, 0.10), (fin + 0.74, -0.06)):
            aviron(b, m.at(q, 0.05, 0.40), m.at(q + r, 2.40, 0.12), rng)
    return b
