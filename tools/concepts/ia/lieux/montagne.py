"""La montagne du dragon (lieu 47), dans le repère du lieu : le plateau au milieu (0, 0), la placette vers +z.
Le sentier se lit comme dans dragon_plan.gd : s, les mètres descendus depuis le plateau ; across, l'écart au
milieu du sentier (positif : côté vide)."""
import numpy as np

from chantier import Place, unit

PLATEAU, RAMP_HALF, ROCK_RING = 24.0, 7.0, 15.0                                          # dragon_catalog.gd
GATE_BACK, GATE_DEPTH, COURT = 1.0, 7.0, 14.0                                            # dragon_plan.gd
CLIFF = 2.2


class Mountain(Place):
    def __init__(self, survey, name):
        super().__init__(survey, name)
        t = self.t
        self.top = float(t['y'])
        self.depth, self.turns = np.array(t['dragon_depth'], float), np.array(t['dragon_turns'], float)
        self.foot, self.hand, self.turn0 = float(t['dragon_foot']), float(t['dragon_hand']), float(t['dragon_turn0'])
        self.court = self.local(t['dragon_court'])
        self.court_y = float(t['dragon_court_y'])
        self.gate, self.stele = self.local(t['dragon_gate']), self.local(t['dragon_stele'])
        self.statues = [self.local(p) for p in t['dragon_statues']]
        self.rocks = [self.local(p) for p in t['dragon_rocks']]
        self.ice = [(self.local(p['pos']), float(p['radius'])) for p in t['dragon_ice']]

    def local(self, p):
        """Du repère de l'île à celui du lieu."""
        a = self.t['turn']
        dx, dz = float(p[0]) - self.t['at'][0], float(p[1]) - self.t['at'][1]
        return np.array((dx * np.cos(a) - dz * np.sin(a), dx * np.sin(a) + dz * np.cos(a)))

    def _read(self, table, s):
        return np.interp(np.clip(s, 0, self.foot), np.arange(len(table)), table)

    def _angle(self, s):
        return self.turn0 + self.hand * self._read(self.turns, s)

    def radius(self, s):
        """Rayon du milieu du sentier (dragon_plan._radius)."""
        return PLATEAU + RAMP_HALF + self._read(self.depth, s) / CLIFF

    def down(self, s):
        """Vers le bas du sentier, à plat, dans le repère du lieu."""
        a = self._angle(s) + self.hand * np.pi / 2
        t = self.t['turn']
        dx, dz = np.cos(a), np.sin(a)
        return np.stack([dx * np.cos(t) - dz * np.sin(t), dx * np.sin(t) + dz * np.cos(t)], -1)

    def out(self, s):
        a = self._angle(s)
        t = self.t['turn']
        dx, dz = np.cos(a), np.sin(a)
        return np.stack([dx * np.cos(t) - dz * np.sin(t), dx * np.sin(t) + dz * np.cos(t)], -1)

    def path(self, s, across=0.0):
        """(x, z) du sentier ; au-delà du pied, tout droit."""
        s = np.asarray(s, float)
        on = np.clip(s, 0, self.foot)
        return self.out(on) * np.asarray(self.radius(on) + across)[..., None] + self.down(on) * np.asarray(s - on)[..., None]

    def first(self, x, z):
        """Le sol relevé, avant toute retouche."""
        now, self.h = self.h, self.h0
        out = self.ground(x, z)
        self.h = now
        return out

    def widen(self, more=6.2):
        """Recule d'une case les pentes au bord du sentier et de la placette : le relief du jeu, un point tous les 4 m,
        les fait commencer trop tôt ; les blocs de roche prennent leur place."""
        s, a = self.locate(self.x, self.z)
        near = (s >= 0) & (np.abs(a) > RAMP_HALF - 0.5) & (np.abs(a) < RAMP_HALF + more) & (np.hypot(self.x, self.z) > PLATEAU + 2.2)
        self.h[near] = np.where(a[near] < 0, np.minimum(self.h[near], self.path_y(s[near])), self.path_y(s[near]))
        d = np.hypot(self.x - self.court[0], self.z - self.court[1])
        wide = (d > COURT - 1) & (d < COURT + more) & ~near & (self.h > self.court_y)
        self.h[wide | near & (a < 0) & (d < COURT + more)] = self.court_y

    def dig(self, depth=0.8):
        """Baisse le terrain sous le sentier : marches, dalles ou neige y reposent à la hauteur exacte de path_y."""
        s, a = self.locate(self.x, self.z)
        near = (s >= 0) & (np.abs(a) < RAMP_HALF + 6.2) & (np.hypot(self.x, self.z) > PLATEAU + 2.2)
        self.h[near] = np.minimum(self.h[near], self.path_y(s[near]) - depth)

    def pave(self, depth=0.5):
        """Baisse le terrain sous la placette, qu'un dallage recouvre ; l'herbe et les lueurs suivent (yard, floors)."""
        d = np.hypot(self.x - self.court[0], self.z - self.court[1])
        s, a = self.locate(self.x, self.z)
        self.h[d < COURT + 1.5] = np.minimum(self.h, self.court_y - depth)[d < COURT + 1.5]
        self.yard(*self.court, COURT + 2.0)
        x, z = self.court
        self.floors.append([x - COURT, x + COURT, z - COURT, z + COURT, self.court_y + 0.10])

    def floor(self, x, z):
        """Hauteur où l'on marche : le dallage de la placette, ou le sol."""
        flat = np.hypot(np.asarray(x) - self.court[0], np.asarray(z) - self.court[1]) < COURT + 0.8
        return np.where(flat, np.maximum(self.court_y + 0.04, self.ground(x, z)), self.ground(x, z))

    def locate(self, x, z):
        """(s, across) des points ; s = -1 hors de l'angle que parcourt le sentier."""
        wx, wz = self._world(x, z)
        dx, dz = wx - self.t['at'][0], wz - self.t['at'][1]
        phi = np.mod(self.hand * (np.arctan2(dz, dx) - self.turn0), 2 * np.pi)
        phi = np.where(phi > 2 * np.pi - 0.18, 0.0, phi)
        s = np.interp(phi, self.turns, np.arange(len(self.turns)))
        off = phi > self.turns[int(self.foot)]
        return np.where(off, -1.0, s), np.where(off, 0.0, np.hypot(dx, dz) - self.radius(s))

    def path_y(self, s):
        """Hauteur voulue du sentier (le terrain réel, sur sa grille de 4 m, s'en écarte un peu)."""
        return self.top - self._read(self.depth, s)

    def spot(self, s, across=0.0, lift=0.0):
        x, z = self.path(s, across)
        return np.array((x, float(self.ground(x, z)) + lift, z))

    def host(self, kind, ahead=4.8, aside=7.2, near=12.0, fov=56):
        """Un des dragons du jeu dressé à côté de son nid, et ses deux photos : « dragon » le jour, « dragon2 » la nuit."""
        look, side = unit(np.array((-0.70, -0.71))), unit(np.array((0.71, -0.70)))              # vers le fond ; vers la droite
        at = lambda forth, right, up: (*(look * forth + side * right)[:1], self.top + up, (look * forth + side * right)[1])
        way = -look * 0.88 - side * 0.40                                                        # il fait face, un peu tourné vers l'œuf
        self.guest(kind, *at(ahead, aside, 0.15), np.degrees(np.arctan2(*way)), 'coil', lift=0.46, fold=0.16, tuck=-0.05, sweep=-0.05,
                   pitch=0.12, neck=[0.52, 0.08, -0.62], head=-0.38, jaw=0.95, sway=0.5)
        for name, sky in (('dragon', dict(hour=9.4, cloud=0.25)), ('dragon2', dict(hour=22.5, night=1.0))):
            self.view(name, at(-near, 3.0, 1.6), at(0, 5.0, 4.0), fov, guest=len(self.plan['guests']), **sky)
