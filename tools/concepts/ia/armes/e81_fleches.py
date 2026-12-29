"""81. Le fagot de flèches posé au sol : sept flèches du carquois proposé (66), pointes en l'air, liées au milieu en éventail serré.
python e81_fleches.py <dossier> [choix] [brouillon]   (pièce : fagot, environ 0,46 x 0,88 x 0,16 m, son milieu à l'origine)"""
import e66_carquois as Q66
from menuiserie import *  # noqa: F401,F403

LIEN = -0.055                                                              # la hauteur du lien
EVENTAIL = [(k * 0.0265, 0.021 * (1 if k % 2 else -1) * (0.4 if k == 0 else 1), k * 6.0, (-3.5 if k % 2 else 3.5)) for k in (0, -1, 1, -2, 2, -3, 3)]


def fagot(e, faire, long=0.86, gros=1.42):
    """Les flèches d'une famille du 66, dressées ; les recettes gardent leur repère : la première flèche sert de modèle aux autres."""
    faire(e)
    maitres = e.pieces['fleche']
    e.pieces.clear()
    poses = []
    for j, (x, z, penche, incline) in enumerate(EVENTAIL):
        a, b = math.radians(-penche), math.radians(incline)
        debout = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # -z devient le haut
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        tour = math.radians(50 * j)
        Ry = np.array([[math.cos(tour), 0, math.sin(tour)], [0, 1, 0], [-math.sin(tour), 0, math.cos(tour)]])
        M_ = Rz @ Rx @ Ry @ debout @ np.diag([gros, gros, long])
        way = (Rz @ Rx) @ Y
        at = np.array([x, LIEN, z]) - way * (LIEN - 0.012 * (j % 3))
        poses.append((M_, at))
    for j, (M_, at) in enumerate(poses[1:]):
        for i, ob in enumerate(maitres):
            copie = L.twin(ob, 'fleche_%d_%d' % (j + 1, i))
            L.place(copie, at, matrix=M_)
            e.put('fagot', copie)
    M_, at = poses[0]
    for ob in maitres:
        L.place(ob, at, matrix=M_)
        e.put('fagot', ob)
    inv = np.linalg.inv(M_).T.astype(F)

    def chez_elle(recette):
        def peint_(t):
            q = copy.copy(t)
            q.P = ((t.P - at.astype(F)) @ inv).astype(F)
            q.N, q.F = L.unit(t.N @ inv).astype(F), L.unit(t.F @ inv).astype(F)
            return recette(q)
        return peint_
    noms = {ob.material_slots[0].material.name for ob in maitres}
    e.recipes = {m: chez_elle(r) for m, r in e.recipes.items() if m in noms}
    e.swatches = {m: s for m, s in e.swatches.items() if m in noms}
    e.fine = {'bois_fut': 0.8}


def gaine(bag, mat, y0, y1, rx, rz, grow=0.0, sides=22, power=2.5):
    J.section(bag, mat, [(0, y, 0) for y in np.linspace(y0, y1, 4)], np.full(4, rx) + grow, np.full(4, rz) + grow, Z, sides, power=power)


def tour_plat(rx, rz, n=40, power=2.5):
    """Le contour d'une gaine, en (x, z), et son dehors."""
    a = np.linspace(0, math.tau, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    P_ = np.stack([np.sign(c) * np.abs(c) ** (2 / power) * rx, np.sign(s) * np.abs(s) ** (2 / power) * rz], 1)
    T_ = np.roll(P_, -1, 0) - np.roll(P_, 1, 0)
    return P_, L.unit(np.stack([T_[:, 1], -T_[:, 0]], 1))


RX, RZ = 0.104, 0.047


def loup_gris(e):
    fagot(e, Q66.loup_gris)
    bag = L.Kitbag()
    gaine(bag, 'cuir_lien', LIEN - 0.034, LIEN + 0.034, RX, RZ)
    # la queue de la lanière, passée dans la boucle
    zf = -RZ - 0.004
    bande(bag, 'cuir_lien', [(-0.010, LIEN, zf - 0.010), (0.034, LIEN - 0.002, zf - 0.012), (0.058, LIEN - 0.030, zf - 0.016), (0.064, LIEN - 0.090, zf - 0.010), (0.060, LIEN - 0.150, zf - 0.004)], [(0, 0, -1), (0.1, 0, -1), (0.4, 0.2, -1), (0.4, 0, -1), (0.3, 0, -1)], 0.0170, 0.0040, 12)
    e.add('fagot', bag, 'lien', 50)
    bag = L.Kitbag()
    for y in (LIEN - 0.034, LIEN + 0.034):                                  # deux cordelettes au bord
        P_, _ = tour_plat(RX + 0.0010, RZ + 0.0010)
        K.closed_tube(bag, 'corde_grise', np.stack([P_[:, 0], np.full(len(P_), y), P_[:, 1]], 1), 0.0056, 6, Y, ref=K.CORD)
    e.add('fagot', bag, 'cordes', 60)
    bag = L.Kitbag()
    anneau(bag, 'metal_argent', (0.0, LIEN, zf - 0.006), Z, 0.0300, 0.0050, 22, 7)
    L.tube(bag, 'metal_argent', [(-0.042, LIEN + 0.004, zf - 0.010), (0, LIEN + 0.001, zf - 0.016), (0.040, LIEN - 0.004, zf - 0.012)], [0.0036, 0.0040, 0.0010], 6)
    K.ball(bag, 'metal_argent', (-0.043, LIEN + 0.004, zf - 0.010), 0.0070, X, 6, 9)
    for x in (-0.074, -0.054):
        rivet(bag, 'metal_argent', (x, LIEN, zf + 0.001), -Z, 0.0062, 0.65, 8)
    CP.box(bag, 'metal_argent', (0.060, LIEN - 0.158, zf - 0.004), (0.0185, 0.0140, 0.0036), (X, Y, -Z), 0.0014)
    e.add('fagot', bag, 'boucle', 40)
    bag = L.Kitbag()                                                        # deux plumes de corbeau
    for x, z, l, w in ((-0.092, -0.030, 0.150, 0.030), (-0.106, -0.004, 0.120, 0.026)):
        f = np.array([x, LIEN - 0.060, z])
        L.tube(bag, 'corde_grise', [(x + 0.006, LIEN - 0.030, z), f], 0.0024, 5, ref=K.CORD)
        plume(bag, 'plume_noire', f, (-0.20, -1, 0), (-0.5, 0, -1), l, w, 0.0030, 0.012, 7, 5)
    e.add('fagot', bag, 'plumes', 60)
    e.recipes.update({'cuir_lien': cuir_gras(((40, 38, 40), (92, 88, 88)), 41, 0.5, 0.6), 'metal_argent': metal('argent', 13), 'plume_noire': plumage(15)})
    e.cord('corde_grise', (46, 50, 56), (116, 120, 124))


def guilde(e):
    fagot(e, Q66.guilde)
    y0, y1 = LIEN - 0.072, LIEN + 0.060
    bag = L.Kitbag()
    gaine(bag, 'cuir_gaine', y0, y1, RX, RZ, power=3.4)
    e.add('fagot', bag, 'gaine', 50)
    bag = L.Kitbag()
    for y, h in ((y0, 0.0090), (y1 - 0.006, 0.0075)):
        gaine(bag, 'metal_laiton', y - h, y + h, RX, RZ, 0.0040, power=3.4)
    P_, N_ = tour_plat(RX + 0.0030, RZ + 0.0030, 18, 3.4)
    for (x, z), (nx, nz) in zip(P_, N_):                                    # la gueule crénelée
        d = np.array([nx, 0, nz])
        CP.box(bag, 'metal_laiton', (x, y1 + 0.0100, z), (0.0100, 0.0110, 0.0028), (np.cross(Y, d), Y, d), 0.0010)
    zf = -RZ - 0.002
    for s in (-1, 1):                                                       # des clous d'or et une chaînette
        for y in (y0 + 0.022, y1 - 0.026):
            rivet(bag, 'metal_or', (s * 0.076, y, zf + 0.004), -Z, 0.0062, 0.65, 8)
        K.ball(bag, 'metal_or', (s * (RX + 0.006), y1 - 0.006, 0), 0.0100, X, 6, 9)
    e.add('fagot', bag, 'laiton', 36)
    bag = L.Kitbag()
    chaine(bag, 'metal_or', L.spline([(-RX - 0.006, y1 - 0.012, -0.004), (-0.080, LIEN - 0.030, zf - 0.030), (0.0, LIEN - 0.062, zf - 0.024), (0.080, LIEN - 0.030, zf - 0.030), (RX + 0.006, y1 - 0.012, -0.004)], 15), 0.0170, 0.0026, 4, 8)
    e.add('fagot', bag, 'chaine', 60)
    d_ = De.Dessin(0.20, 0.14, -0.10, LIEN - 0.076, 0.0003)
    k = 0.082
    ici = lambda P: np.asarray(P, float) * k + [0, LIEN - 0.040]
    d_.area(ici([(-0.34, 0.0), (-0.235, 0.12), (-0.235, 0.62), (-0.32, 0.72), (-0.32, 0.98), (-0.20, 0.98), (-0.20, 0.87), (-0.075, 0.87), (-0.075, 0.98), (0.075, 0.98), (0.075, 0.87), (0.20, 0.87), (0.20, 0.98), (0.32, 0.98), (0.32, 0.72), (0.235, 0.62), (0.235, 0.12), (0.34, 0.0)]))
    d_.area(ici(np.vstack([[(-0.085, 0.0), (-0.085, 0.16)], De.arc(0, 0.16, 0.085, 180, 0, 12), [(0.085, 0.16), (0.085, 0.0)]])), 0.0)
    for s in (-1, 1):
        d_.stroke(De.spiral(s * 0.052, LIEN + 0.004, 0.0150, 1.8, 0 if s > 0 else math.pi, s), 0.0026)
        d_.stroke(De.spiral(s * 0.052, LIEN - 0.030, 0.0120, 1.6, math.pi if s > 0 else 0, -s), 0.0024)
    base_ = cuir_gras(((56, 14, 14), (116, 34, 30)), 42, 0.4, 0.5)

    def gaine_(t):
        c, h = base_(t)
        m = d_.read(t.P[:, 0], t.P[:, 1]) * (np.abs(t.N[:, 2]) > 0.55)
        return L.mix(c, (214, 168, 84), m * (0.80 + 0.3 * bruit(t, 60, 2, 8)).clip(0, 1)), h - 0.0005 * m
    e.recipes.update({'cuir_gaine': gaine_, 'metal_laiton': metal('laiton', 24), 'metal_or': metal('or', 26)}) if 'metal_laiton' not in e.recipes else e.recipes.update({'cuir_gaine': gaine_, 'metal_or': metal('or', 26)})


def phoque(e):
    fagot(e, Q66.phoque)
    bag = L.Kitbag()
    gaine(bag, 'cuir_phoque_lien', LIEN - 0.050, LIEN + 0.050, RX - 0.002, RZ - 0.002)
    e.add('fagot', bag, 'peau', 50)
    bag = L.Kitbag()
    for j in range(5):                                                      # cinq tours de bitord
        y = LIEN + (j - 2) * 0.0150
        P_, _ = tour_plat(RX + 0.0055, RZ + 0.0055)
        K.closed_tube(bag, 'corde', np.stack([P_[:, 0], y + 0.0040 * np.sin(np.linspace(0, math.tau, len(P_), endpoint=False) + j), P_[:, 1]], 1), 0.0082, 6, Y, ref=K.CORD)
    zf = -RZ - 0.014
    L.tube(bag, 'corde', [(-0.030, LIEN + 0.036, zf), (-0.022, LIEN + 0.010, zf - 0.012), (0.0, LIEN - 0.004, zf - 0.016), (0.022, LIEN - 0.030, zf - 0.010), (0.026, LIEN - 0.090, zf - 0.006), (0.020, LIEN - 0.150, zf)], 0.0066, 7, n=18, ref=K.CORD)
    L.tube(bag, 'corde', [(0.030, LIEN + 0.036, zf), (0.022, LIEN + 0.010, zf - 0.012), (0.0, LIEN - 0.002, zf - 0.022), (-0.024, LIEN - 0.026, zf - 0.012), (-0.034, LIEN - 0.070, zf - 0.008)], 0.0066, 7, n=16, ref=K.CORD)
    e.add('fagot', bag, 'corde', 60)
    bag = L.Kitbag()
    L.tube(bag, 'os_cabillot', [(-0.056, LIEN + 0.010, zf - 0.018), (0.0, LIEN + 0.004, zf - 0.026), (0.058, LIEN - 0.004, zf - 0.018)], [0.0058, 0.0100, 0.0050], 8, n=9)
    e.add('fagot', bag, 'cabillot', 60)
    bag = L.Kitbag()
    boule = np.array([-0.040, LIEN - 0.104, zf - 0.006])
    flotteur(bag, boule, 0.0330, Y, 6, 0.0026, 5)
    e.add('fagot', bag, 'flotteur', 70)
    bag = L.Kitbag()
    n_c = 13
    R_ = np.linspace(-1, 1, n_c)
    foot = np.array([0.020, LIEN - 0.146, zf - 0.002])                         # une coquille au bout de la corde
    G = np.array([[(foot[0] + math.sin(u * 1.05) * 0.052 * q * (1 + 0.05 * math.cos(u * 6 * math.pi) * q), foot[1] - math.cos(u * 1.05) * 0.052 * q, foot[2] - 0.012 * math.sin(math.pi * min(q * 0.85 + 0.10, 1)) * (1 - 0.5 * u * u) - 0.003 * q * math.cos(u * 6 * math.pi)) for u in R_] for q in (0.10, 0.40, 0.70, 0.90, 1.0)])
    bag.grid('coquille', np.concatenate([G, G[:, ::-1] + [0, 0, 0.005]], 1), np.array([0.10, 0.40, 0.70, 0.90, 1.0]), np.concatenate([(R_ + 1) / 2, (R_[::-1] + 1) / 2, [0.0]]), closed=True, caps=True)
    e.add('fagot', bag, 'coquille', 60)

    def peau(t):
        c, h = cuir(t, (84, 80, 76), (142, 136, 124), 43)
        d1, _, _ = L.pmap(lambda p: L.cells(p, 40, 46), t.P)
        taille = np.clip(0.36 + 0.5 * bruit(t, 11, 2, 50), 0.05, 0.6)
        return L.mix(c, (46, 44, 42), L.step(taille, taille - 0.12, d1) * 0.82), h
    e.recipes.update({'cuir_phoque_lien': peau, 'os_cabillot': os_vieux(8, 0, 0.2, 0.86),
                      'coquille': lambda t: (L.mix((176, 104, 86), (230, 206, 184), np.clip(0.5 + 0.5 * np.cos((t.V * 2 - 1) * 6 * math.pi) + 0.25 * np.sin(t.S * 40), 0, 1)), 0 * t.S)})
    e.cord('corde', (88, 72, 48), (182, 156, 116))
    e.swatches['verre_flotteur'] = VERRE_MARIN()


CHOIX = {'numero': 81, 'element': 'Le fagot de flèches', 'image': 1024, 'choix': {
    1: {'titre': 'Le fagot du loup gris', 'texte': "lanière de cuir à boucle d'argent, plumes de corbeau ; flèches du 66.1", 'fait': loup_gris},
    2: {'titre': 'La gaine de la guilde', 'texte': "gaine de cuir rouge à la tour d'or, gueule de laiton crénelée, chaînette ; flèches du 66.2", 'fait': guilde},
    3: {'titre': 'Le fagot du harponneur', 'texte': "peau de phoque, tours de corde, cabillot d'os, flotteur de verre et coquille ; flèches du 66.3", 'fait': phoque}}}

VUES = {'jeu': {'sol': 'arrows'}, 'groupe': [('r0_0', 0.5), ('r0_2', 0.5)], 'rangs': [
    (560, [{'pose': 'debout', 'turn': [6, -20, 0], 'marge': 1.10}, {'pose': 'debout', 'turn': [6, 160, 0], 'marge': 1.10}, {'sol': True, 'piece': 'fagot', 'large': 0.9}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
