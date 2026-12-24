# The organs of the abdomen: the gut from gullet to rectum, liver, bile ducts, pancreas, kidneys and ureters, and the hormone
# glands wherever they lie. The bladder and the urethra are in pelvis.py, since they differ between the sexes.
# The coils of the small bowel are laid by a rule (coil, below): python scripts/v3/abdomen.py <file> works out such a coil afresh, and <file> clear moves the loops of the one in use off the iliac vessels; the one in use is kept as abdomen_coil.txt,
# in which one long straight loop across the front was afterwards bent into waves.
import os, sys
import numpy
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import label
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from shapes import *
import chest

COIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'abdomen_coil.txt')


# ---- a few solids of our own
def pillow(centre, radii, power=2.6, axes=None):
    """an ellipsoid with squarer shoulders"""
    c, r = vec(centre), vec(radii); m = numpy.eye(3) if axes is None else numpy.array([unit(a) for a in axes])
    def f(p):
        q = numpy.abs((p - c) @ m.T) / r + 1e-6; k = (q ** power).sum(1) ** (1 / power)
        return (k - 1) / numpy.linalg.norm(q ** (power - 1) * (k ** (1 - power))[:, None] / r, axis=1)
    reach = numpy.sqrt(((m * r[:, None]) ** 2).sum(0)) * 1.15 if axes is not None else r; return Shape(f, c - reach, c + reach)
def floor(across, deep, heights):
    """all that lies above a bent floor: its height typed in for some places across (x) and deep (z), smooth between"""
    table = RectBivariateSpline(deep, across, numpy.asarray(heights, float), kx=3, ky=3, s=0.0); x0, x1, z0, z1 = across[0], across[-1], deep[0], deep[-1]
    def f(p):
        x, z = numpy.clip(p[:, 0], x0, x1), numpy.clip(p[:, 2], z0, z1); steep = numpy.sqrt(1 + table.ev(z, x, dx=1) ** 2 + table.ev(z, x, dy=1) ** 2)
        return (table.ev(z, x) - p[:, 1]) / steep
    return Shape(f, [-FAR] * 3, [FAR] * 3)
def whole(shape, grain=0.12):
    """only the largest piece of a shape: crumbs left over by cutting are dropped"""
    state = {}
    def pieces():
        lo = shape.lo - 2 * grain; n = numpy.ceil((shape.hi - lo) / grain).astype(int) + 3; axes = [numpy.arange(k) * grain + lo[c] for c, k in enumerate(n)]
        grid = numpy.stack(numpy.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3); inside = numpy.concatenate([shape.f(part) for part in numpy.array_split(grid, max(1, len(grid) // 100000))]) < 0.3 * grain
        names, count = label(inside.reshape(n)); sizes = numpy.bincount(names.ravel()); sizes[0] = 0; big = grid[(names == sizes.argmax()).ravel()]; small = grid[((names > 0) & (names != sizes.argmax())).ravel()]
        return count, cKDTree(big), cKDTree(small) if len(small) else None
    def f(p):
        if 'at' not in state: state['at'] = pieces()
        d = shape.f(p); _, big, small = state['at']
        if small is None: return d
        near = d < 2 * grain
        if near.any(): q = p[near]; stray = small.query(q, distance_upper_bound=4 * grain)[0] < big.query(q)[0]; e = d[near]; e[stray] = numpy.abs(e[stray]) + 0.5 * grain; d = d.copy(); d[near] = e
        return d
    return Shape(f, shape.lo, shape.hi, shape.tone)


class Pipe:
    """A length of bowel: one line with its own frame, from which pieces are cut that join flush. The frame starts at `side` and turns with
    the line without twisting; roll adds degrees at some places (share of the length, degrees)."""
    def __init__(self, points, radius, at=None, side=(0, 0, 1), roll=None, step=0.15):
        own = stations(points) if at is None else at; self.line, s, self.way = curve(points, count=int(numpy.linalg.norm(numpy.diff(curve(points, count=1500)[0], axis=0), axis=1).sum() / step)); n = len(self.line)
        self.cm = numpy.concatenate([[0], numpy.cumsum(numpy.linalg.norm(numpy.diff(self.line, axis=0), axis=1))]); self.long = self.cm[-1]; self.radius = spread(radius, own if numpy.size(radius) == len(own) else None, s); self.own = own * self.long
        u = numpy.empty((n, 3)); u[0] = side
        for i in range(n): v = u[max(i - 1, 0)] if i else u[0]; v = v - (v @ self.way[i]) * self.way[i]; u[i] = v / numpy.linalg.norm(v)
        if roll is not None: turn = numpy.radians(numpy.interp(s, *zip(*roll)))[:, None]; u = u * numpy.cos(turn) + numpy.cross(self.way, u) * numpy.sin(turn)
        self.u, self.v = u, numpy.cross(self.way, u)
    def place(self, p, tree, first):
        """how far along (cm), how far out, the angle round the line from the frame's front, and how far past an end"""
        i = tree.query(p)[1] + first; d = p - self.line[i]; t = (d * self.way[i]).sum(1); d = d - t[:, None] * self.way[i]
        past = numpy.where(i == 0, numpy.minimum(t, 0), numpy.where(i == len(self.line) - 1, numpy.maximum(t, 0), 0)); return self.cm[i] + t, numpy.linalg.norm(d, axis=1), numpy.arctan2((d * self.v[i]).sum(1), (d * self.u[i]).sum(1)), past, numpy.interp(self.cm[i] + t, self.cm, self.radius)
    def pressed(self, p, cm, d, soft=0.5):
        """where two loops of the same bowel press together each gives way to the other: a flat face halfway between them"""
        if not hasattr(self, 'loops'): self.loops = cKDTree(self.line[::3])
        near = d < 0.7; q = p[near]
        if not len(q): return d
        reach, i = self.loops.query(q, k=30, distance_upper_bound=3.2); i = numpy.minimum(i * 3, len(self.line) - 1); other = numpy.where(numpy.isfinite(reach) & (numpy.abs(self.cm[i] - cm[near][:, None]) > 3.5), reach - self.radius[i], 9.0).min(1)
        face = (d[near] - other) / 2 + 0.03; d = d.copy(); d[near] = numpy.where(other < 5, numpy.maximum(d[near], face) + numpy.maximum(soft - numpy.abs(d[near] - face), 0) ** 2 / (4 * soft), d[near]); return d
    def piece(self, start, end, form=None, side=None, press=False):
        """the bowel from start to end (cm). form(cm, angle, radius) -> its radius there. side: instead, a field from (cm, out, angle, radius)"""
        a, b = numpy.searchsorted(self.cm, [start - 1.5, end + 1.5]); part = self.line[a:b]; tree = cKDTree(part)
        def f(p):
            cm, out, angle, past, r = self.place(p, tree, a)
            if side: return numpy.maximum.reduce([side(cm, out, angle, r), start - cm, cm - end])
            d = numpy.hypot(out, past) - (form(cm, angle, r) if form else r)
            if press: d = self.pressed(p, cm, d)
            if start > 0: d = numpy.maximum(d, start - cm)
            if end < self.long: d = numpy.maximum(d, cm - end)
            return d
        within = self.line[(self.cm >= start) & (self.cm <= end)]; big = self.radius[a:b].max() * 1.12 + 0.2; return Shape(f, within.min(0) - big, within.max(0) + big)


# ---- room kept for the great vessels, which are modelled later
CAVA_LINE = [(-1.15, 103, 1.9), (-1.15, 110, 2.0), (-1.2, 115, 1.75), (-1.35, 119, 1.55), (-1.4, 122.5, 1.6), (-1.35, 126.5, 1.9)]; AORTA_LINE = [(0.75, 102.8, 3.1), (0.8, 107, 2.7), (0.85, 112, 1.9), (0.9, 117, 0.75), (0.8, 121, -0.8)]
CAVA = tube(CAVA_LINE, [0.95, 1.0, 1.05, 1.15, 1.2, 1.2])
AORTA = tube(AORTA_LINE, [0.95, 0.98, 1.0, 1.0, 1.05])
PORTAL = tube([(-1.0, 113.2, 3.1), (-1.4, 115.2, 3.4), (-1.6, 117.2, 3.6)], 0.62)

# ---- the lines of the gut, in order
STOMACH, STOMACH_RADIUS = [(4.95, 119.5, 1.45), (5.7, 118.2, 2.4), (6.35, 116.7, 3.6), (6.3, 115.1, 4.9), (5.3, 113.8, 5.95), (3.8, 113.1, 6.4), (2.0, 112.95, 6.4), (0.2, 113.15, 5.95), (-1.3, 113.65, 5.15), (-2.7, 114.05, 4.0), (-3.6, 114.3, 3.2)], [3.4, 3.5, 3.4, 3.1, 2.75, 2.4, 2.05, 1.72, 1.4, 1.12, 1.1]      # from the fundus to just past the pylorus
DUODENUM = [(-2.75, 114.07, 3.95), (-3.9, 114.15, 3.15), (-5.2, 113.5, 2.55), (-5.7, 111.8, 2.4), (-5.75, 109.0, 2.35), (-5.35, 106.8, 2.4), (-4.0, 105.65, 2.9), (-2.0, 105.45, 4.0), (0.2, 105.55, 4.75), (1.8, 106.3, 4.5), (2.6, 107.5, 3.7), (3.2, 108.1, 3.5), (4.0, 107.9, 3.6)]
COLON = [(-7.6, 95.8, 3.75), (-7.85, 97.3, 3.3), (-8.55, 99.9, 2.2), (-8.4, 103.3, 2.0), (-8.7, 106.2, 1.95), (-8.75, 107.9, 3.0), (-8.0, 108.4, 4.7), (-6.2, 108.3, 6.2), (-3.4, 107.95, 6.8), (0, 107.75, 7.2), (3.4, 108.1, 7.15), (6.0, 108.2, 6.6), (8.4, 109.1, 5.1), (9.8, 110.9, 2.75), (9.85, 109.3, 0.5), (9.15, 106.0, 1.05), (8.85, 102, 1.15), (8.8, 98.1, 2.4), (8.35, 96.0, 3.6), (7.6, 94.7, 4.05), (6.55, 93.65, 4.1), (4.95, 93.4, 4.1), (3.3, 93.7, 3.1), (1.9, 93.6, 0.8), (1.05, 92.0, -1.4), (0.6, 90.0, -3.7), (0.35, 88.6, -5.15)]
COLON_RADIUS = [1.9, 2.1, 2.1, 1.95, 2.0, 1.9, 1.8, 1.8, 1.8, 1.8, 1.8, 1.75, 1.7, 1.65, 1.6, 1.6, 1.6, 1.6, 1.5, 1.42, 1.4, 1.42, 1.45, 1.45, 1.4, 1.4, 1.4]
APPENDIX = [(-6.5, 95.6, 2.7), (-5.8, 94.3, 2.85), (-4.8, 93.2, 3.05), (-3.6, 92.8, 3.1), (-2.5, 93.4, 3.1), (-2.0, 94.4, 3.2)]
VALVE = (-6.5, 96.6, 2.75)      # where the ileum opens into the caecum
KIDNEY_SIDE = unit((0.87, 0, -0.5))    # from the hilum outward and back
KIDNEY_MIDDLE = vec(6.75, 111.0, -1.75)
KIDNEY_SHIFT = (0.05, -1.35, 0.25)      # the right one, mirrored, lies this much lower

LEFT_URETER = [(4.5, 107.7, 0.65), (3.85, 105.8, 1.4), (3.75, 103, 1.6), (3.8, 99.5, 1.85), (3.65, 97.2, 1.75), (3.15, 94.6, 0.15), (3.7, 91.6, -1.6), (4.8, 89, -3.2), (3.6, 87.2, -3.7), (2.3, 85.6, -3.2)]
RIGHT_URETER = [(4.3, 106.4, 1.05), (3.85, 104.9, 1.5), (3.75, 102, 1.7), (3.8, 99, 1.85), (3.65, 97.0, 1.75), (3.15, 94.6, 0.15), (3.7, 91.6, -1.6), (4.8, 89, -3.2), (3.6, 87.2, -3.7), (2.3, 85.6, -3.2)]      # laid out on the left, and mirrored

CRURA = join(sweep([(1.65, 111.5, -1.2), (1.65, 116, -1.5), (1.6, 121.5, -2.2)], 1.85, 2.6), sweep([(-1.65, 111.5, -1.3), (-1.65, 116, -2.0), (-1.7, 121.5, -3.2)], 1.9, 2.2), k=0.1)      # the two pillars of the diaphragm, beside the spine: nothing here may run into them
def stomach():
    """one bent bag from the dome of the fundus to the pylorus, with the gullet's end let in at the side"""
    cardia = tube([(1.35, 121.0, 0.35), (1.95, 119.9, 1.05), (3.7, 118.7, 2.2)], [0.72, 0.95, 1.35])      # the way in
    return tube(STOMACH, STOMACH_RADIUS).keep(half((-2.7, 114.05, 4.0), (-0.75, 0.2, -0.65)), k=0.1).join(cardia.keep(half((1.35, 121.0, 0.35), (-0.45, 0.8, -0.5)), k=0.1), k=1.4).cut(CRURA, k=0.7)
def pancreas():
    axis = [(7.9, 115.1, -0.35), (6.0, 114.45, 0.25), (4.1, 113.75, 1.6), (2.0, 113.05, 2.95), (0.2, 112.35, 4.0), (-1.0, 111.5, 4.3), (-2.2, 110.7, 4.0)]
    body = sweep(axis, [0.75, 0.95, 1.05, 1.1, 0.95, 1.05, 1.4], [0.5, 0.55, 0.72, 0.8, 0.62, 0.72, 0.9], side=(0, 1, 0), power=2.3, cap=0.8)
    head = pillow((-2.7, 110.0, 3.85), (1.95, 2.5, 1.12), 2.4); hook = sweep([(-2.2, 108.6, 3.7), (-0.9, 108.1, 3.75), (0.05, 108.6, 3.95)], [0.95, 0.75, 0.4], [0.7, 0.5, 0.32], side=(0, 1, 0))
    return body.join(head, hook, k=0.9).rough(0.05, 0.95, 21).rough(0.022, 0.5, 22)
def gallbladder(): return sweep([(-5.25, 112.55, 7.2), (-4.85, 113.4, 6.55), (-4.2, 114.5, 5.55), (-3.55, 115.35, 4.65), (-3.25, 115.75, 4.15)], [1.05, 1.2, 1.0, 0.55, 0.28], [1.0, 1.1, 0.9, 0.5, 0.26], cap=0.85)

def kidney():
    """one bean: a squarish ellipsoid whose two poles are bent toward the hilum"""
    long = unit((-1.2, 6.4, -0.8)); out = unit(KIDNEY_SIDE - (KIDNEY_SIDE @ long) * long); front = numpy.cross(out, long); half_wide, half_long, half_deep, bent, n = 2.55, 5.25, 1.65, 0.034, 2.25; middle = KIDNEY_MIDDLE + 0.25 * out
    def f(p):
        q = p - middle; v = q @ long; u, v, w = (q @ out + bent * v ** 2) / half_wide, v / half_long, (q @ front) / half_deep; g = numpy.maximum((numpy.abs(u) ** n + numpy.abs(v) ** n + numpy.abs(w) ** n) ** (1 / n), 1e-3)
        du, dv, dw = [numpy.sign(c) * (numpy.abs(c) / g) ** (n - 1) for c in (u, v, w)]; du = du / half_wide; return (g - 1) / numpy.sqrt(du ** 2 + (dv / half_long + 2 * bent * v * half_long * du) ** 2 + (dw / half_deep) ** 2)
    bean = Shape(f, middle - vec(5, 6, 4), middle + vec(4.5, 6, 4))
    axes = [KIDNEY_SIDE, (0, 1, 0), numpy.cross(KIDNEY_SIDE, (0, 1, 0))]
    dent = ellipsoid(KIDNEY_MIDDLE - 3.3 * KIDNEY_SIDE, (1.3, 2.3, 1.7), axes=axes); sinus = ellipsoid(KIDNEY_MIDDLE - 1.75 * KIDNEY_SIDE, (1.75, 1.85, 0.62), axes=axes)
    return bean.cut(dent, k=1.2).cut(sinus, k=0.3)
def ureter(line, drop=(0, 0, 0)):
    """the renal pelvis with its three calyces, and the ureter down to the bladder"""
    m, s = KIDNEY_MIDDLE + vec(drop), KIDNEY_SIDE; gate = m - 1.9 * s
    calyces = [cone(gate, m + vec(0, dy, 0) - out * s, 0.3, 0.22).join(cone(m + vec(0, dy, 0) - out * s, m + vec(0, dy * 1.18, 0) - (out - 0.35) * s, 0.22, 0.4), k=0.15) for dy, out in ((1.15, 0.85), (0.0, 0.6), (-1.15, 0.85))]
    funnel = sweep([gate + 0.35 * s, m - 2.6 * s + vec(0, -0.3, 0), m - 2.9 * s + vec(0, -1.0, 0.55), m - 2.95 * s + vec(0, -2.0, 0.85)], [0.42, 0.62, 0.45, 0.2], [0.3, 0.38, 0.32, 0.2], side=(0, 1, 0))
    return funnel.join(*calyces, k=0.25).join(tube([m - 2.95 * s + vec(0, -1.85, 0.8), *line], [0.2, 0.19, 0.2] + [0.18] * (len(line) - 2)), k=0.12)

def liver():
    """the whole liver, before its neighbours press into it"""
    right = pillow((-3.7, 117.3, 2.2), (7.6, 8.4, 7.4), 2.7); left = pillow((3.6, 119.8, 4.9), (5.6, 5.0, 4.9), 2.4)
    under = floor([-12, -10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10], [-6, -2, 1, 4, 7, 10], [
        [116.0, 116.3, 117.2, 118.2, 118.8, 119.6, 120.6, 121.4, 122.0, 122.3, 122.6, 123.0],
        [111.5, 112.2, 114.2, 116.4, 117.8, 118.4, 119.4, 120.6, 121.4, 121.8, 122.2, 122.6],
        [109.9, 110.6, 112.5, 115.2, 117.0, 117.7, 118.3, 119.4, 120.4, 121.0, 121.6, 122.2],
        [109.2, 110.0, 111.8, 114.2, 115.9, 116.7, 117.0, 118.0, 119.2, 120.1, 120.9, 121.7],
        [108.9, 109.8, 111.4, 113.1, 114.3, 115.0, 115.5, 116.4, 117.7, 119.0, 120.5, 122.0],
        [108.8, 109.7, 111.0, 112.4, 113.4, 114.3, 115.2, 115.6, 116.5, 117.9, 119.7, 121.4]])
    dip = ellipsoid((1.2, 127.6, 4.5), (4.2, 2.6, 4.5))                                                                 # where the heart rests on it
    taper = half((2.0, 123.7, 4.0), (0.17, 1, 0))                                                                      # the left lobe thins out toward its tip
    return right.join(left.keep(taper, k=2.4), k=2.2).cut(dip, k=1.2).cut(SPINE_BAY, BACK_BAY, k=2.0).keep(under, k=0.9).keep(half((0, 120, 9.05), (0, 0.35, 1)), k=0.8).cut(CRURA, k=0.5).cut(ROUND_LIGAMENT, k=0.6)
SPINE_BAY = pillow((2.9, 119.0, -3.4), (5.2, 10.0, 5.2), 2.6)    # the hollow of the liver's back for the spine, crura and gullet
BACK_BAY = pillow((-0.5, 120.5, -0.9), (2.35, 11.0, 3.1), 2.3)     # and the groove behind the vena cava
ROUND_LIGAMENT = sweep([(0.35, 114.2, 10.3), (0.35, 115.6, 9.6), (0.35, 117.2, 7.6)], [0.6, 0.45, 0.25])      # the notch between the lobes in the lower edge
def caudate(): return join(sweep([(-0.1, 123.0, 2.75), (0.15, 120.6, 2.95), (0.0, 118.5, 3.0)], [1.25, 1.5, 1.35], [0.9, 0.95, 1.0], power=2.4), ellipsoid((0.45, 117.4, 3.1), (0.75, 1.0, 0.8)), cone((-0.6, 117.6, 3.4), (-2.6, 117.6, 3.3), 0.65, 0.4), k=0.6)   # with its papillary and caudate processes

BILE = {   # each branch: its stem, then its twigs; every line starts where it joins the one before
    'Anterior superior tributary of right hepatic biliary tree': [[(-2.95, 117.8, 4.3), (-4.0, 118.6, 4.4), (-5.4, 120.2, 4.3), (-6.6, 122.2, 4.0)], [(-5.4, 120.2, 4.3), (-6.9, 120.7, 5.0), (-8.0, 121.4, 5.2)], [(-4.6, 119.2, 4.35), (-5.0, 120.9, 5.0), (-5.0, 122.4, 5.6)]],
    'Anterior inferior tributary of right hepatic biliary tree': [[(-3.7, 118.35, 4.4), (-5.4, 117.8, 5.4), (-6.9, 116.7, 6.4), (-8.0, 115.2, 6.9)], [(-6.2, 117.3, 5.9), (-6.6, 118.4, 6.9), (-7.3, 119.3, 7.5)], [(-6.2, 117.3, 5.9), (-7.6, 117.3, 5.7), (-8.9, 116.9, 5.4)]],
    'Posterior superior tributary of right hepatic biliary tree': [[(-2.95, 117.8, 4.2), (-3.4, 117.7, 3.7), (-4.8, 118.0, 2.6), (-6.2, 118.9, 0.6), (-7.2, 120.2, -1.6), (-7.7, 121.0, -3.4)], [(-6.2, 118.9, 0.6), (-8.0, 119.2, 0.2), (-9.4, 119.8, -0.4)], [(-6.9, 119.8, -0.9), (-6.0, 120.9, -2.4), (-5.4, 121.5, -3.4)]],
    'Posterior inferior tributary of right hepatic biliary tree': [[(-4.5, 117.9, 2.85), (-6.3, 117.0, 2.4), (-8.0, 115.6, 2.3), (-9.5, 113.6, 2.7)], [(-7.4, 116.2, 2.35), (-8.9, 116.6, 1.0), (-10.0, 116.6, -0.4)], [(-8.0, 115.6, 2.3), (-8.9, 114.6, 1.2), (-9.8, 113.8, 0.4)]],
    'Right hepatic duct': [[(-2.35, 117.0, 4.3), (-2.6, 117.5, 4.32), (-2.95, 117.8, 4.27)]],
    'Left hepatic duct': [[(-2.35, 117.0, 4.3), (-2.0, 117.9, 4.9), (-0.9, 118.8, 5.5), (0.7, 119.5, 5.9)]],
    'Medial inferior tributary of left hepatic biliary tree': [[(-0.4, 119.05, 5.65), (-0.9, 118.4, 7.0), (-1.4, 117.3, 8.2), (-1.8, 116.3, 8.9)], [(-0.9, 118.4, 7.0), (-2.1, 118.0, 7.8), (-3.0, 117.3, 8.2)]],
    'Medial superior tributary of left hepatic biliary tree': [[(-0.9, 118.8, 5.5), (-1.4, 120.1, 6.0), (-1.9, 121.5, 6.6), (-2.2, 122.8, 7.0)], [(-1.4, 120.1, 6.0), (-0.9, 121.2, 7.0), (-0.4, 122.0, 7.9)]],
    'Lateral superior tributary of left hepatic biliary tree': [[(0.7, 119.5, 5.9), (2.0, 120.9, 5.9), (3.7, 122.1, 5.9), (5.5, 122.8, 5.9)], [(2.8, 121.5, 5.9), (3.8, 122.2, 7.2), (4.8, 122.5, 8.3)]],
    'Lateral inferior tributary of left hepatic biliary tree': [[(0.7, 119.5, 5.9), (1.9, 119.7, 7.2), (3.2, 119.8, 8.1), (4.6, 120.2, 8.6)], [(1.9, 119.7, 7.2), (2.1, 118.6, 8.2), (2.4, 117.9, 8.7)]],
    'Caudate lobe tributary of left hepatic biliary tree': [[(-1.6, 118.25, 5.15), (-1.0, 118.8, 4.3), (-0.7, 119.8, 3.7), (-0.6, 121.2, 3.5)], [(-0.85, 119.3, 3.95), (-0.1, 118.5, 3.7)]]}
def branches(lines, thick):
    return join(*[tube(line, [thick * (1 if k == 0 else 0.72), thick * (0.6 if k == 0 else 0.45)]) for k, line in enumerate(lines)], k=0.08)


# ---- the colon: three bands along it, and the pouches between them
BANDS = {'Taenia libera': 0.0, 'Taenia mesocolica': 126.0, 'Taenia omentalis': -126.0}     # degrees round from the front, on the ascending colon
def off(angle, degrees): return numpy.abs((angle - numpy.radians(degrees) + numpy.pi) % (2 * numpy.pi) - numpy.pi)
def pouches(cm, angle, radius):
    """the radius of the colon's wall: drawn in along each band, and folded in between the bands by creases that take turns"""
    band = sum(numpy.exp(-(off(angle, a) * radius / 0.5) ** 2) for a in BANDS.values()); sector = numpy.digitize((numpy.degrees(angle)) % 360, [0.01, 126, 234]); turn = (cm + 0.35 * numpy.sin(cm / 2.9)) / 2.75 + sector * 0.36
    crease = numpy.exp(-((turn % 1 - 0.5) / 0.15) ** 2); calm = numpy.clip(cm / 2.2, 0, 1); return radius * (1.03 - (0.2 * crease * (1 - numpy.clip(band, 0, 1)) + 0.09 * numpy.clip(band, 0, 1)) * calm)
def band(name):
    def side(cm, out, angle, radius):
        q = numpy.stack([off(angle, BANDS[name]) * out - 0.27, numpy.abs(out - (radius * 0.93 + 0.13)) - 0.05], 1); return numpy.linalg.norm(numpy.maximum(q, 0), axis=1) + numpy.minimum(q.max(1), 0) - 0.045
    return side
def colon():
    share = stations(COLON); at = lambda k: float(share[k]); return Pipe(COLON, COLON_RADIUS, side=(0, 0, 1), roll=[(0, 0), (at(4), 0), (at(8), 90), (at(11), 90), (at(15), 0), (1, 0)])


# ---- the small bowel: one line, more than four metres long, folded into the room it has
ROOMS = [(5.2, 105, 5.5), (5.6, 100.5, 5.5), (-2.5, 103.2, 6), (-1.0, 98.5, 6), (2.5, 94.5, 5), (-3, 91.8, 4.5)]      # the middle of the place where each sixth of it lies
START = [(4.0, 107.9, 3.6), (4.42, 107.62, 3.7)]; FINISH = [(-6.05, 96.4, 2.92), VALVE]
BOWEL_RADIUS = [1.34, 1.27, 1.19, 1.12, 1.05]      # wide in the jejunum, narrow in the ileum
def bowel_radius(share): return numpy.interp(share, numpy.linspace(0, 1, 5), BOWEL_RADIUS)
ACROSS, UP = [0, 1.5, 3, 4.5, 6, 7.5, 9, 10.5], [88, 92, 96, 100, 104, 108]      # the walls of the room: z for some distances from the middle and some heights
BACK_WALL = RectBivariateSpline(UP, ACROSS, [[0.3, 0.3, 0.5, 2.6, 4.2, 4.2, 4.7, 4.7], [0.8, 0.8, 1.2, 2.5, 2.9, 3.2, 4.2, 4.2], [2.4, 2.4, 2.4, 2.4, 1.9, 1.2, 1.0, 1.0], [3.9, 3.8, 2.9, 2.2, 0.9, 0.2, 0.2, 0.2], [4.5, 4.4, 3.2, 2.1, 0.6, 0.3, 0.3, 0.3], [4.6, 4.5, 3.6, 2.0, 0.7, 0.4, 0.4, 0.4]], kx=2, ky=2)
FRONT_WALL = RectBivariateSpline(UP, ACROSS, [[5.75, 5.6, 5.45, 4.5, 3.4, 2.8, 2.2, 1.6], [7.0, 6.75, 6.6, 5.95, 5.0, 4.5, 4.0, 3.4], [7.9, 7.7, 7.65, 7.45, 6.65, 5.85, 5.0, 4.3], [8.45, 8.3, 8.25, 8.05, 7.6, 6.3, 5.1, 3.7], [8.95, 8.65, 8.65, 8.45, 8.1, 6.55, 5.0, 2.9], [9.5, 9.25, 9.2, 9.1, 8.8, 7.4, 6.4, 5.0]], kx=2, ky=2)
def back_wall(x, y): return BACK_WALL.ev(y, numpy.abs(x))        # spine, great vessels, psoas and iliacus behind, with the mesentery on them
def front_wall(x, y): return FRONT_WALL.ev(y, numpy.abs(x))      # the muscles of the belly
LOIN, LOIN_RADIUS = [(3.35, 106, -0.35), (4.25, 100.5, -0.25), (5.05, 95.5, 0.1), (5.55, 91.5, 1.7), (5.95, 88, 3.05)], [1.45, 1.75, 1.8, 1.42, 1.1]      # the psoas, on the left; mirrored for the right
def loins(): return [tube_points([(s * x, y, z) for x, y, z in LOIN], LOIN_RADIUS) for s in (1, -1)]
ILIAC_LINES = [([(3.0, 98.2, 1.2), (3.04, 95.4, 0.85), (3.28, 93.85, 1.1), (3.54, 92.7, 1.6), (3.87, 91.4, 2.45), (4.33, 90.25, 3.4), (4.76, 88.9, 4.1), (4.94, 87.5, 4.5)], 0.46), ([(2.87, 97.5, 0.5), (2.5, 96.4, 0.1), (2.8, 94.9, -0.2), (3.2, 93.4, -0.05), (3.45, 92.0, 0.5), (3.58, 90.8, 1.4), (3.75, 89.7, 2.5), (3.94, 88.5, 3.5), (3.93, 87.3, 4.3)], 0.5)]      # the external iliac artery and vein of the left, down to the groin
def iliacs(): return [tube_points([(s * x, y, z) for x, y, z in points], wide) for s in (1, -1) for points, wide in ILIAC_LINES]
def half_width(y): return numpy.interp(y, [88, 92, 96, 100, 108], [5.2, 6.9, 8.8, 9.4, 9.2])      # the frame of the colon, which the loops half cover
FLOOR, CEILING = 88.35, 109.0                                   # the bladder below, the stomach and pancreas above
HER_ORGANS = [((0, 86.6, -3.0), 1.1), ((0, 87.6, -1.5), 1.3), ((0, 88.6, -0.2), 2.0), *[((1.6 * s, 88.8, 0.2), 1.3) for s in (1, -1)], *[((4.6 * s, 88.3, -1.0), 1.5) for s in (1, -1)], *[((4.6 * s, 90.2, -0.3), 0.9) for s in (1, -1)]]      # balls where the womb and the ovaries lie: one coil serves both sexes
HER_WOMB = join(ellipsoid((0, 88.75, 0.2), (2.6, 1.9, 2.0)), *[tube([(s * x, y, z) for x, y, z in line], r) for s in (1, -1) for line, r in (([(2.0, 89.1, 0.5), (3.65, 89.5, 0.85), (4.4, 89.65, 0.85), (5.0, 89.9, 0.6)], [0.4, 0.42, 0.47, 0.5]), ([(2.25, 88.75, 1.0), (3.4, 88.2, 1.9), (4.35, 87.95, 3.0), (4.75, 87.95, 4.3)], 0.25))], k=0.2)      # the top of the womb with its tubes and round ligaments: the loops lie on it
def round_the_bowel():
    """what the loops lie against, as balls: their middles and half-widths"""
    still = [tube_points(COLON, COLON_RADIUS), tube_points(DUODENUM[:-2], 1.15), tube_points(APPENDIX, 0.42), tube_points(STOMACH, STOMACH_RADIUS), *loins(), *iliacs()]
    return numpy.vstack([p for p, _ in still] + [numpy.array([p for p, _ in HER_ORGANS], float)]), numpy.concatenate([r for _, r in still] + [[r for _, r in HER_ORGANS]])
def coil(longest=400, seed=131, turns=7000, tight=0.84, pull=0.06):
    random = numpy.random.default_rng(seed)
    others, thick = round_the_bowel(); rest = cKDTree(others)
    def free(p, r): dist, near = rest.query(p, k=8); return ((dist - thick[near]).min(1) > r) & (p[:, 2] - back_wall(p[:, 0], p[:, 1]) > r) & (front_wall(p[:, 0], p[:, 1]) - p[:, 2] > r) & (half_width(p[:, 1]) - numpy.abs(p[:, 0]) > r) & (p[:, 1] - FLOOR > r) & (p[:, 1] < 107.6)
    grid = numpy.stack(numpy.meshgrid(numpy.arange(-9.5, 9.6, 0.45), numpy.arange(88, 108, 0.45), numpy.arange(0, 9.6, 0.45), indexing='ij'), -1).reshape(-1, 3); room, clear = grid[free(grid, 0.05)], grid[free(grid, 1.0)]
    # places spread evenly through the room, shared out among its six parts, and one path through them all, short and without sharp turns
    n = int(longest / 2.35); places = clear[random.choice(len(clear), n, replace=False)]
    for _ in range(25): near = cKDTree(places).query(clear)[1]; many = numpy.maximum(numpy.bincount(near, minlength=n), 1); places = numpy.stack([numpy.bincount(near, clear[:, c], n) / many for c in range(3)], 1)
    slots = numpy.concatenate([[k] * len(part) for k, part in enumerate(numpy.array_split(numpy.arange(n), 6))]); part = slots[linear_sum_assignment((((places[:, None] - numpy.array(ROOMS)[slots][None]) * [1, 1.2, 0.5]) ** 2).sum(2))[1]]
    stops = numpy.vstack([START[1], places, FINISH[0]]); path = [0, *(numpy.argsort(part, kind='stable') + 1).tolist(), n + 1]; part = [-1, *part[numpy.argsort(part, kind='stable')].tolist(), 9]
    def bend(a, b, c): u, v = stops[b] - stops[a], stops[c] - stops[b]; lu, lv = (u @ u) ** 0.5, (v @ v) ** 0.5; return lu * (1 + 0.12 * max(lu - 2.6, 0)) + 0.9 * (1 - u @ v / (lu * lv + 1e-9)) ** 1.5
    def cost(path, i, j): return sum(bend(path[k - 1], path[k], path[k + 1]) for k in range(max(1, i - 1), min(len(path) - 1, j + 2)))
    for t in range(45000):
        i, j = sorted(random.integers(1, n + 1, 2))
        if i == j or part[i] != part[j]: continue
        trial = path.copy()
        if random.random() < 0.5: trial[i:j + 1] = trial[i:j + 1][::-1]
        else: trial.insert(j, trial.pop(i))
        worse = cost(trial, i, j) - cost(path, i, j)
        if worse < 0 or random.random() < numpy.exp(-worse / (1.5 * (1 - t / 45000) ** 2 + 1e-3)): path = trial
    line = curve([START[0], *stops[path], FINISH[1]], count=int(longest / 0.5))[0]; return settle(line, turns, tight, pull, room[random.choice(len(room), 3500, replace=False)], random)
def settle(line, turns, tight=0.84, pull=0.0, sample=None, random=None, loose=1.0):
    """the line let settle: it keeps its length, holds its loops apart and clear of what lies round them, and bends no tighter than a bowel can. sample: places in the room, into whose gaps it is drawn by pull. loose: how freely each point of it may move, 0 to 1"""
    others, thick = round_the_bowel(); rest = cKDTree(others); n = len(line); step = numpy.linalg.norm(numpy.diff(line, axis=0), axis=1).mean(); r = bowel_radius(numpy.linspace(0, 1, n)); row = numpy.arange(n)
    for turn in range(turns):
        before = line; apart = tight * min(1, 0.7 + 0.5 * turn / turns); push = numpy.zeros_like(line)
        i, j = cKDTree(line).query_pairs(2.8 * apart, output_type='ndarray').T; far = (j - i) * step > 3.6; i, j = i[far], j[far]; d = line[i] - line[j]; g = numpy.linalg.norm(d, axis=1); short = (r[i] + r[j]) * apart - g; hit = short > 0; i, j = i[hit], j[hit]; by = (0.45 * short[hit] / numpy.maximum(g[hit], 1e-3))[:, None] * d[hit]
        for c in range(3): push[:, c] = numpy.bincount(i, by[:, c], n) - numpy.bincount(j, by[:, c], n)
        push /= numpy.maximum(numpy.bincount(i, minlength=n) + numpy.bincount(j, minlength=n), 1)[:, None] ** 0.6
        for k in (2, 3, 4, 5): chord = line[2 * k:] - line[:-2 * k]; g = numpy.linalg.norm(chord, axis=1); round_ = 1.18 * r[k:-k]; by = (0.25 * numpy.maximum(2 * round_ * numpy.sin(numpy.minimum(k * step / round_, numpy.pi / 2)) - g, 0) / numpy.maximum(g, 1e-3))[:, None] * chord; push[2 * k:] += by; push[:-2 * k] -= by
        dist, near = rest.query(line, k=6); lack = thick[near] + r[:, None] * 0.93 - dist; worst = lack.argmax(1); over = lack[row, worst]; push += numpy.where(over > 0, 1.0 * over / numpy.maximum(dist[row, worst], 1e-3), 0)[:, None] * (line - others[near[row, worst]])
        push[:, 2] += 0.5 * (numpy.maximum(back_wall(line[:, 0], line[:, 1]) + 0.9 * r - line[:, 2], 0) - numpy.maximum(line[:, 2] - front_wall(line[:, 0], line[:, 1]) + r, 0)); push[:, 1] += 0.5 * numpy.maximum(FLOOR + r - line[:, 1], 0) - 0.5 * numpy.maximum(line[:, 1] + r - CEILING, 0); push[:, 0] -= 0.5 * numpy.sign(line[:, 0]) * numpy.maximum(numpy.abs(line[:, 0]) + 0.95 * r - half_width(line[:, 1]), 0)
        if sample is not None and turn < 0.8 * turns:
            if turn % 8 == 0:
                dist, near = cKDTree(line).query(sample); gap = dist - r[near]; empty = gap > 0.25; near = near[empty]; by = numpy.minimum(gap[empty], 1.5)[:, None] * (sample[empty] - line[near]) / dist[empty][:, None]; draw = numpy.stack([numpy.bincount(near, by[:, c], n) for c in range(3)], 1) / numpy.maximum(numpy.bincount(near, minlength=n), 1)[:, None]
                for _ in range(3): draw[1:-1] = (draw[:-2] + 2 * draw[1:-1] + draw[2:]) / 4
            push += pull * draw
        if random and turn < 0.3 * turns: push += random.normal(0, 0.03, line.shape)
        line = line + numpy.clip(push, -0.12, 0.12)
        for _ in range(4): seg = numpy.diff(line, axis=0); g = numpy.linalg.norm(seg, axis=1); by = (0.35 * (g - step) / numpy.maximum(g, 1e-3))[:, None] * seg; line[:-1] += by; line[1:] -= by; line[0], line[1], line[-1], line[-2] = *START, FINISH[1], FINISH[0]
        line[2:-2] += 0.15 * (0.5 * (line[1:-3] + line[3:-1]) - line[2:-2]); line = before + loose * (line - before)
    return line
def clear_of_iliacs(line, turns=300, reach=14):
    """the line with only the loops that run into the iliac vessels moved off them: those points and their neighbours, up to reach away along it"""
    middles, wide = (numpy.concatenate(part) for part in zip(*iliacs())); near, i = cKDTree(middles).query(line); hit = numpy.flatnonzero(near < wide[i] + bowel_radius(numpy.linspace(0, 1, len(line))))
    away = numpy.abs(numpy.arange(len(line))[:, None] - hit).min(1); return settle(line, turns, loose=numpy.clip(1.5 * (1 - away / reach), 0, 1)[:, None])
def tube_points(points, radius): line, s, _ = curve(points, step=0.4); return line, spread(radius, stations(points) if numpy.size(radius) == len(points) else None, s)


GUT = 'digestive'
def add(body):
    def organ(name, shape, group=GUT, voxel=0.1, **more): return body.add(name, shape, 'organs', group, voxel=voxel, **{'paired': False, **more})

    # ---- the gut
    large = colon(); cut = lambda k: large.own[k]; tummy = stomach().keep(chest.below_diaphragm(0.4), k=0.8); bend = Pipe(DUODENUM, [1.05, 1.15, 1.15, 1.15, 1.15, 1.15, 1.15, 1.08, 1.0, 1.05, 1.08, 1.08, 1.08])
    gullet = sweep([(0, 145.82, -0.12), (0.15, 145.2, -0.22), (0.35, 142.5, -1.0), (0.45, 139, -1.95), (0.3, 135.5, -2.6), (0.2, 131, -2.75), (0.35, 127, -2.05), (0.8, 123.8, -0.85), (1.3, 121.6, 0.1), (1.5, 120.7, 0.55)], [0.72, 0.74, 0.72, 0.72, 0.75, 0.78, 0.78, 0.75, 0.72, 0.75], [0.3, 0.4, 0.45, 0.48, 0.5, 0.52, 0.55, 0.6, 0.66, 0.7], cap=0.2)
    organ('Oesophagus', whole(gullet.cut(tummy.grow(0.02), chest.TRACHEA_OUTER.grow(0.08), *[body.parts[n]['shape'].grow(0.05) for n in body.present(('Cricoid cartilage', 'Sixth cervical vertebra'))])), voxel=0.07); organ('Stomach', tummy, voxel=0.12)
    first = bend.piece(0, bend.long, lambda cm, angle, r: r * (1 + 0.025 * numpy.sin(cm * 2.6 + angle))); organ('Duodenum', first.cut(tummy.grow(0.02)))
    for name, a, b in (('Caecum', 0, cut(1) + 0.3), ('Ascending colon', cut(1) + 0.3, cut(5)), ('Transverse colon', cut(5), cut(13)), ('Descending colon', cut(13), cut(18)), ('Sigmoid colon', cut(18), cut(26) - 0.6)): organ(name, large.piece(a + 0.01, b - 0.01, pouches) if a else large.piece(0, b - 0.01, pouches), voxel=0.12)
    for name in BANDS: organ(name, large.piece(1.2, cut(25), side=band(name)), voxel=0.06)
    rectum = sweep([large.line[numpy.searchsorted(large.cm, cut(26) - 1.3)], (0.45, 87.7, -5.65), (-0.35, 86.2, -5.85), (0.2, 84.6, -5.45), (0, 83.0, -5.0), (0, 81.9, -5.25), (0, 80.5, -6.1)], [1.45, 1.6, 1.8, 1.75, 1.3, 0.95, 0.9], [1.4, 1.3, 1.25, 1.25, 1.05, 0.9, 0.85], cap=0.12)
    seam = numpy.searchsorted(large.cm, cut(26) - 0.6); organ('Rectum', rectum.keep(half(large.line[seam] - 0.25 * large.way[seam], -large.way[seam])).cut(large.piece(cut(24), cut(26) - 0.6, pouches).grow(0.01)), voxel=0.1)
    pouch = large.piece(0, cut(2), pouches); appendix = tube(APPENDIX, [0.42, 0.36, 0.34, 0.36, 0.36, 0.3]); organ('Appendix', appendix.cut(pouch.grow(0.01)), voxel=0.06)
    line = numpy.loadtxt(COIL); small = Pipe(line, BOWEL_RADIUS, at=numpy.linspace(0, 1, 5)); L = small.long; bowel = [small.piece(0, L)]; wave = lambda cm, angle, r: r * (1 + 0.012 * numpy.sin(cm * 2.4 + angle) + 0.012 * numpy.sin(cm * 1.1)); belly = Shape(lambda p: p[:, 2] - front_wall(p[:, 0], p[:, 1]), [-FAR] * 3, [FAR] * 3)
    # ---- kidneys, their caps and ureters
    left = kidney().cut(CRURA.grow(0.05), k=0.4); right = left.mirror().move(KIDNEY_SHIFT); 
    # the adrenals: the right a low pyramid on the top of its kidney, the left a half-moon along the inner upper edge; both hollowed by the kidney, with a groove down the front
    pyramid = sweep([(-5.35, 113.8, -1.95), (-5.1, 114.7, -1.8), (-4.75, 115.6, -1.65), (-4.5, 116.3, -1.6)], [1.55, 1.45, 1.05, 0.5], [0.95, 0.85, 0.65, 0.42], side=(1, 0.2, -0.35), power=2.2, cap=0.8)
    crescent = sweep([(4.25, 113.2, -0.35), (4.05, 114.3, -0.45), (4.05, 115.6, -0.95), (4.4, 116.7, -1.6), (5.0, 117.35, -2.15), (6.1, 117.2, -2.4)], [0.4, 0.62, 0.72, 0.72, 0.62, 0.36], [0.45, 0.95, 1.15, 1.1, 0.85, 0.4], side=(0.45, 0.1, 0.88), power=2.2, cap=0.8)
    hat = pyramid.cut(right.grow(0.05), CRURA.grow(0.05), k=0.35).cut(tube([(-5.65, 114.3, -0.9), (-5.25, 114.7, -0.85), (-4.7, 115.5, -0.95)], [0.1, 0.16, 0.08]), k=0.25).rough(0.025, 0.75, 32).rough(0.02, 0.42, 33)
    moon = crescent.cut(left.grow(0.05), tummy.grow(0.05), CRURA.grow(0.05), k=0.35).cut(tube([(4.05, 113.8, 0.2), (3.95, 115.1, 0.0), (4.2, 116.4, -0.7), (5.0, 117.0, -1.35)], [0.08, 0.16, 0.16, 0.08]), k=0.25).rough(0.025, 0.75, 31).rough(0.02, 0.42, 34)
    organ('Left adrenal gland', moon, 'endocrine', 0.06); organ('Right adrenal gland', hat.cut(CAVA.grow(0.05)), 'endocrine', 0.06)
    organ('Left ureter', ureter(LEFT_URETER), 'urinary', 0.05)
    twin = ureter(RIGHT_URETER, (-KIDNEY_SHIFT[0], *KIDNEY_SHIFT[1:])).mirror(); organ('Right ureter', twin, 'urinary', 0.05)
    organ('Left kidney', left.cut(body.parts['Left ureter']['shape'].grow(0.03)), 'urinary'); organ('Right kidney', right.cut(twin.grow(0.03)), 'urinary')

    # ---- liver, gallbladder, ducts, pancreas
    bag, gland, lobe = gallbladder(), pancreas(), caudate().keep(chest.below_diaphragm(0.42), k=0.3).cut(CAVA.grow(0.06), PORTAL.grow(0.05), CRURA.grow(0.05), k=0.15)
    gland = gland.cut(first.grow(0.05), left.grow(0.05), right.grow(0.05), tummy.grow(0.05), CAVA.grow(0.05), AORTA.grow(0.05), k=0.15); organ('Pancreas', whole(gland), voxel=0.08); organ('Gallbladder', bag.cut(tummy.grow(0.04), first.grow(0.04)), voxel=0.08)
    bed = liver().keep(chest.below_diaphragm(0.42), k=1.0).cut(CAVA.grow(0.08), bag.grow(0.05), tummy.grow(0.06), gullet.grow(0.2), first.grow(0.06), right.grow(0.08), hat.grow(0.05), pouch.grow(0.1), large.piece(cut(2), cut(9), pouches).grow(0.08), PORTAL.grow(0.05), k=0.35).cut(cone((-2.35, 117.05, 4.3), (-2.4, 116.2, 3.75), 0.28, 0.28), cone((-3.35, 116.1, 3.6), (-2.75, 115.6, 3.2), 0.24, 0.24))
    organ('Caudate lobe of liver', whole(lobe), voxel=0.1); bed = bed.cut(caudate().grow(0.08), k=0.1)
    behind = lambda point, normal: half(point, normal)
    middle = behind((-1.35, 120, 1.0), (-7.0, 0.6, -2.6)); fissure = behind((0.35, 120, 5), (-1, 0.1, 0.12)); wing = behind((-1.8, 120, 0.6), (-4.4, -1.6, -8.3)); level = behind((-6, 117.9, 3), (0.05, -1, 0.1)); slant = behind((4, 120.2, 6), (-0.42, -1, 0.12))
    # half(point, normal) keeps the side the normal points away from; other() keeps the far side
    other = lambda h: Shape(lambda p: -h.f(p), h.lo, h.hi); there = [other(fissure), other(middle)]
    parts = {'II': [fissure, slant], 'III': [fissure, other(slant)], 'IV': [other(fissure), middle], 'VIII': [*there, wing, level], 'V': [*there, wing, other(level)], 'VII': [*there, other(wing), level], 'VI': [*there, other(wing), other(level)]}
    for name, sides in parts.items():
        piece = bed
        for h in sides: piece = piece.keep(h.grow(-0.03), k=0.12)
        organ(f'Hepatovenous segment {name}', whole(piece), voxel=0.1)
    within = chest.below_diaphragm(0.75)     # the finest twigs end under the surface
    for name, lines in BILE.items(): organ(name, whole(branches(lines, 0.17 if name.endswith('hepatic duct') else 0.13).keep(within), 0.05), voxel=0.04)
    organ('Common hepatic duct', tube([(-2.35, 117.05, 4.3), (-2.4, 116.2, 3.75), (-2.5, 115.3, 3.0)], [0.22, 0.24, 0.25]), voxel=0.04)
    organ('Cystic duct', tube([(-3.25, 115.8, 4.05), (-3.35, 116.1, 3.6), (-3.0, 115.95, 3.35), (-2.75, 115.6, 3.2), (-2.55, 115.3, 3.0)], [0.17, 0.14, 0.17, 0.14, 0.16]), voxel=0.04)
    organ('Common bile duct', tube([(-2.52, 115.25, 2.95), (-2.95, 114.0, 1.85), (-3.45, 112.4, 1.55), (-3.95, 110.8, 1.6), (-4.75, 109.6, 1.95)], [0.27, 0.27, 0.26, 0.24, 0.18]), voxel=0.05)
    organ('Pancreatic duct', branches([[(-4.75, 109.45, 2.15), (-3.7, 109.9, 2.7), (-2.4, 110.8, 3.35), (-1.0, 111.6, 3.95), (0.2, 112.35, 3.95), (2.0, 113.05, 2.9), (4.1, 113.75, 1.6), (6.0, 114.45, 0.25), (7.3, 114.9, -0.15)], *[[a, b] for a, b in (((4.1, 113.75, 1.6), (4.0, 114.35, 1.5)), ((2.0, 113.05, 2.9), (1.8, 112.4, 2.95)), ((5.4, 114.2, 0.62), (5.6, 113.75, 0.6)), ((-2.4, 110.8, 3.35), (-2.2, 109.4, 3.1)))]], 0.15), voxel=0.04)
    organ('Pancreatic duct, accessory', tube([(-1.7, 111.2, 3.7), (-2.8, 111.5, 3.6), (-3.8, 111.6, 3.2), (-4.7, 111.5, 2.75)], [0.1, 0.11, 0.1, 0.09]), voxel=0.035)

    # ---- the folds that sling the bowel
    behind = [*loins(), tube_points(AORTA_LINE, 1.0), tube_points(CAVA_LINE, 1.0), *[tube_points([p * [s, 1, 1] for p in map(vec, points)], 0.3) for s, points in ((1, LEFT_URETER), (-1, RIGHT_URETER))]]
    def behind_the_bowel(place, depth):   # the sheet gives way where a loop lies against it, but stays in front of the great vessels and the ureters
        def face(points, wide, side): out = numpy.hypot(*(points[:, :2] - place).T); near = out < 0.93 * wide; return points[near, 2] + side * numpy.sqrt(wide[near] ** 2 - out[near] ** 2)
        loops = face(line, bowel_radius(numpy.linspace(0, 1, len(line))) + 0.2, -1).min(initial=99); return max(min(depth, loops), *[face(points, wide + 0.2, 1).max(initial=-99) for points, wide in behind])
    RIM = [(6.6, 107.0), (7.0, 104.0), (6.9, 100.5), (6.6, 97.2), (5.6, 94.3), (3.6, 92.2), (0.8, 90.6), (-2.0, 90.6), (-4.0, 92.2), (-5.0, 94.4)]; rows = []
    for k, (x, y) in enumerate(numpy.concatenate([curve([(*p, 0) for p in RIM], count=37)[0][:, :2]])):
        t = k / 36; a, b = numpy.array([3.0, 107.2]) * (1 - t) + numpy.array([-5.2, 96.9]) * t, numpy.array([x, y]); ruffle = numpy.sin(k * 1.5)
        rows.append([(*q, behind_the_bowel(q, back_wall(q[0], q[1]) - 0.16 - 0.15 * s ** 2 * (1 + ruffle))) for s, q in ((s, a + (b - a) * (s + 0.05 * s * ruffle)) for s in numpy.linspace(0, 1, 11))])
    organ('Mesentery of small intestine', whole(sheet(rows, 0.24, along=110, across=200).cut(AORTA.grow(0.05), CAVA.grow(0.05), first.grow(0.04), large.piece(cut(11), cut(24), pouches).grow(0.05), pouch.grow(0.05), appendix.grow(0.03), left.grow(0.05), right.grow(0.05))), voxel=0.08)
    round_it = [s.grow(0.03) for s in (HER_WOMB, left, right, *[body.parts[f'{n} ureter']['shape'] for n in ('Left', 'Right')], *[body.parts[f'Taenia {n}']['shape'] for n in ('libera', 'mesocolica', 'omentalis')], large.piece(0, large.long, pouches), first, appendix, tummy, *[tube([(s * x, y, z) for x, y, z in points], wide) for s in (1, -1) for points, wide in ((LOIN, LOIN_RADIUS), *ILIAC_LINES)], body.parts['Mesentery of small intestine']['shape'])]      # it is pressed flat against what lies round it
    ends = [0, *(L - 3.2) * numpy.arange(1, 6) / 6, L - 3.2, L]
    for k, name in enumerate(['Proximal part of jejunum', 'Middle part of jejunum', 'Distal part of jejunum', 'Proximal part of ileum', 'Middle part of ileum', 'Distal part of ileum', 'Ileocaecal junction']): organ(name, small.piece(ends[k] + (0.01 if k else 0), ends[k + 1] - (0.01 if k < 6 else 0), wave, press=True).cut(*round_it, k=0.2).keep(belly, k=0.8), voxel=0.12)
    across = large.piece(cut(5), cut(14), pouches); shelf = [[(-4.6, 110.6, 5.1), (-4.7, 110.2, 5.3), (-5.0, 109.9, 5.4)], [(-2.7, 110.7, 5.15), (-2.9, 110.2, 5.4), (-3.3, 109.6, 5.9)], [(0.1, 111.0, 4.5), (0.0, 110.2, 5.1), (0, 109.3, 6.1)], [(2.4, 111.75, 3.8), (2.9, 110.4, 4.4), (3.4, 109.6, 5.8)], [(4.8, 112.65, 2.1), (5.4, 111.0, 3.0), (6.2, 109.8, 4.9)], [(6.0, 113.0, 1.0), (7.0, 111.3, 1.5), (8.1, 110.2, 2.9)]]
    organ('Mesocolon', whole(sheet(shelf, 0.24, along=60, across=170).cut(across.grow(0.03), tummy.grow(0.05), gland.grow(0.03), first.grow(0.04))), voxel=0.08)
    hem = curve(APPENDIX, count=6)[0]; fold = sheet([[p, p * (1 - s) + vec(q) * s, q] for p, q, s in zip(hem, [(-6.4, 95.6, 2.1), (-6.0, 95.4, 2.1), (-5.5, 95.0, 2.2), (-5.0, 94.6, 2.1), (-4.0, 94.0, 2.5), (-2.6, 94.2, 3.0)], [0.5] * 6)], 0.16, along=50, across=110)
    organ('Mesoappendix', whole(fold.cut(appendix.grow(0.02), pouch.grow(0.03), *bowel), 0.08), voxel=0.05)
    glands(body, organ)


def glands(body, organ):
    """the hormone glands of the neck and the head"""
    windpipe = join(tube([(0, 142.5, 0.0), (0, 146.2, 0.8)], 1.24), ellipsoid((0, 146.9, 1.05), (1.32, 1.1, 1.15)))
    lobe = sweep([(1.78, 144.95, 0.55), (2.08, 146.0, 0.75), (2.34, 147.3, 0.6), (2.36, 148.6, 0.3)], [0.48, 0.58, 0.42, 0.2], [0.78, 1.02, 0.82, 0.36], side=(1, 0, 0.35)); bridge = sweep([(1.7, 145.5, 1.1), (0.85, 145.35, 1.95), (0, 145.3, 2.2), (-0.85, 145.35, 1.95), (-1.7, 145.5, 1.1)], [0.6, 0.52, 0.5, 0.52, 0.6], [0.4, 0.3, 0.26, 0.3, 0.4], side=(0, 1, 0))
    rooms = {'Trachea': 0.03, 'Cricoid cartilage': 0.2, 'Thyroid cartilage': 0.2}; throat = [body.parts[n]['shape'].grow(rooms[n]) for n in body.present(rooms)] + [sweep([(0, 145.7, 0.75), (0, 146.5, 0.8), (0, 147.2, 0.8), (0, 149.0, 0.8)], [1.5, 1.96, 2.18, 2.3], 1.35, power=2.4)]      # room for the muscles on the voice box, and the throat's own ring of muscle
    organ('Thyroid gland', whole(lobe.join(lobe.mirror(), bridge, k=0.4).join(cone((0.2, 145.6, 2.32), (0.25, 146.9, 2.8), 0.24, 0.13), k=0.25).rough(0.035, 0.6, 41).cut(windpipe.grow(0.03), *throat, k=0.1), 0.06), 'endocrine', 0.05)
    for name, place in (('Left superior parathyroid gland', (2.22, 147.95, -0.16)), ('Left inferior parathyroid gland', (1.85, 146.0, -0.3))): organ(name, ellipsoid(place, (0.17, 0.28, 0.12), axes=[(1, 0, 0.3), (0.1, 1, 0), (0, 0, 1)]).cut(lobe.grow(0.02)), 'endocrine', 0.02, paired=True)
    rear = join(ellipsoid((0, 159.98, 1.38), (0.42, 0.36, 0.27)), cone((0, 160.15, 1.42), (0, 160.8, 1.62), 0.13, 0.09), k=0.15); front = join(ellipsoid((0, 159.95, 1.78), (0.62, 0.4, 0.36)), sweep([(0, 160.2, 1.62), (0, 160.55, 1.7)], [0.22, 0.17], 0.15), k=0.15)
    organ('Posterior lobe of pituitary gland', rear, 'endocrine', 0.025); organ('Anterior lobe of pituitary gland', front.cut(rear.grow(0.02)), 'endocrine', 0.025)
    organ('Pineal body', sweep([(0, 161.82, -1.85), (0, 161.62, -2.25), (0, 161.38, -2.72)], [0.2, 0.31, 0.12], [0.16, 0.25, 0.1]).rough(0.015, 0.2, 43), 'endocrine', 0.025)


if __name__ == '__main__':
    numpy.savetxt(sys.argv[1], clear_of_iliacs(numpy.loadtxt(COIL)) if 'clear' in sys.argv[2:] else coil(), fmt='%.2f')
