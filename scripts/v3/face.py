# The surface of the head: an invented man and an invented woman of about 25 to 30, laid over our own skull and eyeball.
# The large form is a table of how far the skin stands from the head's axis, by height and by angle round it, typed in from
# the skull's size and usual depths of soft tissue. Nose, lids and ears are solids joined to it; lips, creases and hollows
# are raised or sunk on it, drawn as seen from the front. Everything is written for the left half and folded over the midline.
# Units and frame as everywhere: cm, his heights; hers is carried to her size with the rest of the body by female.carry.
import numpy
from scipy import ndimage
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from shapes import *
from shapes import _smooth_min, _smooth_max
from senses import EYE, GLOBE, AURICLE, UP, BACK

AXIS = -1.5                             # z of the upright axis the table is measured from
CENTRE = vec(0, 159.0, -1.0)            # the head is asked by direction from here
ANGLES = [0, 10, 20, 30, 40, 50, 60, 75, 90, 110, 130, 150, 180]        # 0 straight ahead, 90 the side, 180 behind
TABLE = {   # height: distance of the skin from the axis at each angle. In front of the nose's place, the face without a nose
    170.4: [5.2, 5.2, 5.1, 4.9, 4.7, 4.5, 4.3, 4.1, 4.0, 4.0, 4.1, 4.3, 4.4],
    168.0: [8.75, 8.75, 8.6, 8.25, 7.8, 7.35, 7.05, 6.75, 6.65, 6.7, 7.05, 7.35, 7.5],
    166.0: [10.1, 10.05, 9.85, 9.5, 9.0, 8.45, 8.1, 7.8, 7.7, 7.75, 8.1, 8.5, 8.8],
    164.0: [10.6, 10.55, 10.35, 9.95, 9.35, 8.7, 8.25, 8.0, 7.9, 8.05, 8.5, 9.0, 9.35],
    162.4: [10.8, 10.75, 10.6, 10.2, 9.4, 8.55, 8.15, 7.95, 7.85, 8.05, 8.5, 9.0, 9.35],        # the forehead
    161.0: [10.9, 10.85, 10.75, 10.4, 9.65, 8.5, 7.95, 7.75, 7.75, 7.95, 8.4, 8.85, 9.2],       # the brow
    160.0: [10.4, 10.05, 9.8, 9.95, 9.65, 8.6, 7.85, 7.5, 7.5, 7.7, 8.1, 8.55, 8.9],
    159.0: [10.0, 9.6, 9.45, 9.6, 9.4, 8.6, 7.9, 7.42, 7.3, 7.5, 7.9, 8.2, 8.6],               # the eyes; the temple behind them
    157.8: [10.2, 10.0, 9.85, 9.9, 9.7, 9.05, 8.3, 7.5, 7.2, 7.2, 7.35, 7.6, 8.2],                 # the cheekbone
    156.3: [10.6, 10.5, 10.3, 10.1, 9.75, 9.05, 8.1, 7.15, 6.85, 6.7, 6.7, 6.85, 7.6],
    154.8: [11.4, 11.15, 10.6, 10.0, 9.35, 8.5, 7.55, 6.75, 6.42, 6.15, 6.1, 6.3, 7.0],              # the base of the nose
    153.0: [11.65, 11.35, 10.45, 9.6, 8.8, 8.0, 7.2, 6.6, 6.25, 5.55, 5.3, 5.6, 6.5],          # the mouth
    151.3: [10.85, 10.7, 9.95, 9.05, 8.15, 7.25, 6.55, 6.0, 5.45, 4.6, 4.4, 4.8, 5.8],            # under the lower lip
    150.1: [11.0, 10.7, 9.6, 8.4, 7.4, 6.3, 5.4, 4.8, 4.4, 4.1, 3.9, 4.0, 4.6]}                   # the chin
UNDER = [(0, 149.0, 8.4), (1.3, 149.05, 8.0), (0, 149.0, 6.6), (1.7, 149.2, 6.3), (3.2, 149.9, 4.7), (0, 149.4, 4.0), (0, 149.8, 1.0), (2.4, 149.7, 2.0), (0, 150.4, -3.0), (2.5, 150.5, -2.5), (0, 171.25, -1.6)]    # below the jaw, and the crown
# what is different in her face: rows of the table, changed by so much at each angle: a smoother brow, a slimmer jaw, a smaller chin
HERS = {164.0: [.05, .05, .05, .05, 0, 0, 0, 0, 0, 0, 0, 0, 0], 162.4: [-.03, -.04, -.1, -.1, -.08, 0, 0, 0, 0, 0, 0, 0, 0], 161.0: [-.2, -.24, -.3, -.27, -.2, -.08, 0, 0, 0, 0, 0, 0, 0], 160.0: [-.05, 0, .05, .02, -.05, 0, 0, 0, 0, 0, 0, 0, 0],
    157.8: [0, 0, .03, .05, .05, 0, 0, 0, 0, 0, 0, 0, 0], 156.3: [0, 0, .05, .08, .05, 0, -.05, -.1, 0, 0, 0, 0, 0], 154.8: [0, 0, 0, 0, -.02, -.05, -.09, -.13, -.12, -.06, 0, 0, 0],
    153.0: [0, 0, -.03, -.08, -.15, -.24, -.33, -.48, -.51, -.33, -.21, -.12, 0], 151.3: [-.03, -.08, -.23, -.36, -.42, -.45, -.51, -.57, -.45, -.09, 0, 0, 0], 150.1: [-.06, -.21, -.39, -.43, -.42, -.30, -.21, -.12, 0, 0, 0, 0, 0]}
CELL = 0.4                              # degrees between the places where the surface is kept ready


def lump(*size, **more):
    """an ellipsoid that is asked for its own distance well outside its box too: a wide blend into it then shows no seam at the box"""
    e = ellipsoid(*size, **more); return Shape(e.f, e.lo - 3, e.hi + 3)

def form(sex):
    """the head's large form, without nose, lids and ears: a distance that is true near the surface"""
    points = [(0, 0, 0)][:0]
    for height, row in TABLE.items():
        extra = HERS.get(height, [0] * len(row)) if sex == 'female' else [0] * len(row)
        for angle, far, more in zip(numpy.radians(ANGLES), row, extra): points.append(((far + more) * numpy.sin(angle), height, AXIS + (far + more) * numpy.cos(angle)))
    points += UNDER; points = numpy.array(points, float); points = numpy.vstack([points, points[points[:, 0] > 0.05] * [-1, 1, 1]]) - CENTRE
    far = numpy.linalg.norm(points, axis=1); surface = RBFInterpolator(points / far[:, None], far, kernel='thin_plate_spline', smoothing=2e-4)
    around, above = numpy.radians(numpy.arange(-8, 188 + CELL, CELL)), numpy.radians(numpy.arange(-90, 90 + CELL, CELL)); a, e = numpy.meshgrid(around, above, indexing='ij')
    kept = surface(numpy.stack([numpy.cos(e) * numpy.sin(a), numpy.sin(e), numpy.cos(e) * numpy.cos(a)], -1).reshape(-1, 3)).reshape(a.shape); kept = ndimage.gaussian_filter(kept, 2.0, mode='nearest')
    steep = numpy.hypot(numpy.gradient(kept, around, axis=0) / numpy.cos(e).clip(0.05), numpy.gradient(kept, above, axis=1)) / kept; ready = ndimage.spline_filter(kept, 3, mode='nearest')
    def f(p):
        d = p - CENTRE; r = numpy.linalg.norm(d, axis=1).clip(1e-6); at = numpy.stack([numpy.degrees(numpy.arctan2(numpy.abs(d[:, 0]), d[:, 2])) + 8, numpy.degrees(numpy.arcsin((d[:, 1] / r).clip(-1, 1))) + 90]) / CELL
        return ((r - ndimage.map_coordinates(ready, at, order=3, mode='nearest', prefilter=False)) / numpy.sqrt(1 + ndimage.map_coordinates(steep, at, order=1, mode='nearest') ** 2)).clip(-3.0, None)
    return Shape(f, (-8.6, 148.4, -11.5), (8.6, 171.6, 10.9))


# ---- drawing on the face, as seen from the front: x is taken on the left side
def line_of(points): return curve([(x, y, 0) for x, y in points], step=0.03)[0][:, :2]
def beside(points):
    """how far a place is from a drawn line, on the face's own plane"""
    tree = cKDTree(line_of(points)); return lambda x, y: tree.query(numpy.stack([x, y], 1))[0]
def through(points):
    """a height that runs smoothly through given places: y at x"""
    points = numpy.asarray(points, float); spline = CubicSpline(points[:, 0], points[:, 1], bc_type=((1, 0.0), (2, 0.0))); last = points[-1]
    return lambda x: numpy.where(x < last[0], spline(numpy.minimum(x, last[0])), last[1])
def hump(d, wide): return numpy.exp(-(d / wide) ** 2)
def spot(x, y, at, wide, high): return numpy.exp(-((x - at[0]) / wide) ** 2 - ((y - at[1]) / high) ** 2)
def ramp(v, a, b): t = numpy.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

MOUTH = {'male': 2.55, 'female': 2.32}   # half the width of the mouth
def lips(sex):
    """how far the lips stand out: each rolls in at the line between them, is fullest near its middle and ends at a fine raised border"""
    full = 1.14 if sex == 'male' else 1.34; wide = MOUTH[sex]
    line = through([(0, 152.93), (0.5, 152.99), (1.2, 153.0), (wide - 0.5, 152.95), (wide, 152.97)])
    bow = through([(0, 152.93 + 0.62 * full), (0.28, 152.93 + 0.7 * full), (0.55, 152.93 + 0.76 * full), (1.2, 152.98 + 0.58 * full), (wide - 0.65, 152.97 + 0.3 * full), (wide, 152.99)]); low = through([(0, 152.93 - 0.92 * full), (0.7, 152.93 - 0.9 * full), (1.4, 152.95 - 0.7 * full), (wide - 0.5, 152.94 - 0.36 * full), (wide, 152.95)])
    over = PchipInterpolator([0, 0.18, 0.45, 0.75, 0.96, 1.06, 1.25, 1.6, 9], [0, 0.1, 0.19, 0.19, 0.13, 0.11, 0.04, 0, 0]); below = PchipInterpolator([0, 0.16, 0.42, 0.75, 0.96, 1.08, 1.25, 1.6, 9], [0, 0.13, 0.25, 0.21, 0.09, 0.04, -0.01, 0, 0])
    def lift(x, y):
        size = (1 - (x / (wide + 0.15)) ** 2).clip(0, 1) ** 0.75; middle = line(x); up = (y - middle) / (bow(x) - middle).clip(0.1); down = (middle - y) / (middle - low(x)).clip(0.1)
        return numpy.where(y >= middle, over(up.clip(0, 9)), below(down.clip(0, 9))) * size * full ** 0.5 - 0.1 * hump(y - middle, 0.13) * (1 - ramp(x, wide - 0.9, wide - 0.05))
    return lift

def drawn(sex):
    """everything raised (+) or sunk (-) on the face, cm"""
    man = sex == 'male'; mouth, corner = lips(sex), MOUTH[sex]; ex, ey = EYE[:2]
    crease = beside([(ex - 1.3, ey + 0.32), (ex - 0.8, ey + 0.66), (ex, ey + 0.86), (ex + 0.8, ey + 0.76), (ex + 1.5, ey + 0.3)]) if man else beside([(ex - 1.3, ey + 0.34), (ex - 0.8, ey + 0.74), (ex, ey + 0.97), (ex + 0.8, ey + 0.87), (ex + 1.55, ey + 0.36)])
    pouch = beside([(ex - 1.35, ey - 0.45), (ex - 0.7, ey - 0.95), (ex + 0.2, ey - 1.12), (ex + 1.0, ey - 0.9)]); fold = beside([(1.95, 155.7), (2.35, 154.9), (2.85, 153.8), (3.05, 153.0)])
    def lift(x, y):
        out = numpy.zeros(len(x)); near = (y < 156) & (x < 4)
        out[near] += mouth(x[near], y[near]); near = near & (y > 152.3)
        a, b = x[near], y[near]; tall = ramp(b, 153.45, 153.75) * (1 - ramp(b, 154.1, 154.9))                                     # the groove under the nose and its two ridges
        out[near] += tall * (-0.09 * hump(a, 0.24) + 0.045 * hump(a - 0.5, 0.2)); out[near] += -0.04 * hump(fold(a, b), 0.35) * ramp(b, 152.9, 154.2) * (1 - ramp(b, 155.1, 155.9))
        out += -0.045 * spot(x, y, (corner + 0.15, 152.95), 0.42, 0.36) - 0.1 * spot(x, y, (0, 151.45), 1.5, 0.35)                 # the corners, the hollow under the lower lip
        out += (0.07 * (spot(x, y, (0.6, 149.95), 0.8, 0.7) + spot(x, y, (-0.6, 149.95), 0.8, 0.7)) if man else 0.05 * spot(x, y, (0, 150.0), 0.9, 0.7))                          # the chin
        eye = (y > 157) & (y < 161.5) & (x < 6); a, b = x[eye], y[eye]
        out[eye] += -0.12 * hump(crease(a, b), 0.11) * (0.45 + 0.55 * ramp(a, ex - 1.2, ex - 0.5)) + 0.05 * spot(a, b, (ex + 0.3, ey + 1.25), 1.2, 0.28); out[eye] += -0.05 * hump(pouch(a, b), 0.22)
        return out
    return lift


def opening(sex):
    """the outline between the lids, as seen from the front, about the eye's centre"""
    if sex == 'male': return [(-1.42, -0.15), (-1.25, 0.0), (-0.95, 0.2), (-0.5, 0.36), (0.0, 0.41), (0.5, 0.37), (0.95, 0.24), (1.33, 0.0), (0.95, -0.27), (0.45, -0.46), (-0.05, -0.51), (-0.55, -0.43), (-1.0, -0.27), (-1.25, -0.21)]
    return [(-1.46, -0.16), (-1.28, 0.02), (-0.97, 0.26), (-0.5, 0.43), (0.0, 0.47), (0.52, 0.44), (1.0, 0.31), (1.42, 0.06), (1.0, -0.28), (0.47, -0.5), (-0.05, -0.56), (-0.57, -0.47), (-1.02, -0.29), (-1.28, -0.22)]
def nose(sex, head):
    """bridge, tip, wings, the pillar between the nostrils; returns the head with it and the two holes to be cut"""
    man = sex == 'male'; slim = 1.0 if man else 0.9; bare = head
    top = [(160.4, 9.1), (159.6, 9.32), (158.7, 9.95), (157.7, 10.72), (156.8, 11.35), (156.2, 11.62)] if man else [(160.4, 8.98), (159.6, 9.18), (158.7, 9.78), (157.7, 10.52), (156.8, 11.24), (156.2, 11.6)]
    wide = numpy.array([0.62, 0.6, 0.72, 0.8, 0.82, 0.8]) * slim; deep = numpy.array([0.7, 0.8, 0.95, 1.05, 1.0, 0.85]); ridge = sweep([(0, y, z - d) for (y, z), d in zip(top, deep)], wide, deep, power=2.2, cap=0.6)
    side = sweep([(0.8 * slim, 160.0, 7.9), (1.12 * slim, 158.2, 8.15), (1.3 * slim, 156.7, 8.7)], [0.6, 0.85, 0.95], [0.7, 0.95, 0.95]); tip = lump((0, 156.0, 10.8), (1.2 * slim, 0.82, 0.95)); rise = 0.0 if man else 0.1
    wing = lump((1.22 * slim, 155.62 + rise, 9.92), (0.52, 0.66, 1.02), axes=[(1, 0.05, 0.42), (0, 1, 0), (-0.42, 0, 1)]); pillar = sweep([(0, 155.5 + rise, 11.0), (0, 155.08 + rise, 10.5), (0, 154.75, 9.75), (0, 154.35, 9.0)], [0.4, 0.3, 0.34, 0.5], [0.5, 0.42, 0.42, 0.5])
    head = head.join(side, k=2.2).join(ridge, k=1.0).join(tip, k=0.6).join(wing, k=0.4).join(pillar, k=0.6).join(lump((0.82 * slim + 0.04, 155.5 + 0.5 * rise, 10.75), (0.52, 0.56, 0.66)), k=0.35).join(lump((1.02 * slim + 0.04, 156.5, 9.75), (0.52, 0.75, 0.75)), k=0.5)
    hole = sweep([(0.62 * slim, 154.55 + rise, 10.45), (0.66 * slim, 155.2 + rise, 10.3), (0.6 * slim, 155.9, 10.1)], [0.27, 0.25, 0.17], [0.42, 0.38, 0.28], side=(1, 0, 0.4)).cut(bare.grow(0.1), k=0.15); return head, hole      # the nostrils go into the nose only, never into the lip under it


FLARE, TALL = 17.0, 5.75                 # how far the ears stand off the head, in degrees, and how tall they are
def laid_back(ear):
    """the auricle turned back toward the head about its front edge, and made no taller than TALL"""
    turn = numpy.radians(FLARE) - numpy.arctan2(BACK[0], -BACK[2]); size = min(1.0, TALL / (ear.hi - ear.lo)[1]); c, s = numpy.cos(turn), numpy.sin(turn); K = numpy.array([[0, -UP[2], UP[1]], [UP[2], 0, -UP[0]], [-UP[1], UP[0], 0]]); spin = numpy.eye(3) - s * K + (1 - c) * K @ K
    return Shape(lambda p: size * ear.f((p - AURICLE) @ spin / size + AURICLE), ear.lo - 0.8, ear.hi + 0.5)

def face(sex, ear=None):
    man = sex == 'male'; head, hole = nose(sex, form(sex)); lids = lump(EYE, (1.52, 1.52, 1.52)); head = head.join(lids, k=0.55).join(lump(EYE + [1.2, 0.72, 0.55], (0.7, 0.5, 0.72)), k=0.5)
    lift = drawn(sex); plain = head
    def painted(p):
        d = plain.f(p); near = (numpy.abs(d) < 0.9) & (p[:, 2] > 3)
        if near.any(): d[near] -= lift(p[near, 0], p[near, 1])
        return d
    head = Shape(painted, plain.lo, plain.hi).cut(hole, k=0.14)
    # the slit between the lids goes down to just under the white of the eye, which is a part of its own and shows in it; toward the inner corner its floor rises to the small pink mound there, toward the outer corner and along the lids' edges it covers the eyelid muscle
    ball_ = ball(EYE, GLOBE - 0.09).keep(half(EYE + [0, 0, 0.5], (0, 0, 1))); outline = plate(opening(sex), 1.4, origin=EYE + [0, 0, 1.6], round=0.01); floor = lambda p: 0.45 + 0.6 * ramp(EYE[0] - p[:, 0], 0.8, 1.1) + 0.7 * ramp(p[:, 0] - EYE[0], 0.72, 1.0) + 0.95 * ramp(outline.f(p), -0.1, -0.02) - (p[:, 2] - EYE[2])
    slit = Shape(lambda p: _smooth_max(numpy.maximum(outline.f(p), -ball_.f(p)), floor(p), 0.1), EYE + [-1.7, -0.8, 0.2], EYE + [1.6, 0.8, 2.4]); mound = lump(EYE + [-1.12, -0.09, 1.2], (0.2, 0.13, 0.17))
    head = head.cut(slit, k=0.13).join(mound, k=0.12)
    head = head.join(sweep([EYE + v for v in ((-0.95, -0.2, 1.08), (-0.5, -0.46, 1.36), (-0.1, -0.5, 1.4), (0.33, -0.5, 1.4), (0.7, -0.44, 1.28), (1.05, -0.31, 1.06), (1.38, -0.2, 0.8), (1.56, -0.17, 0.64))], numpy.array([0.03, 0.06, 0.075, 0.075, 0.075, 0.08, 0.08, 0.02]) * (1 if man else 1.45), cap=0.5), k=0.12)      # the edge of the lower lid, thick enough to hold its muscle
    if ear is not None: head = head.join(laid_back(ear).grow(0.05), k=0.3)
    whole = head; head = Shape(lambda p: whole.f(numpy.column_stack([numpy.abs(p[:, 0]), p[:, 1:]])), (-9.6, 148.2, -11.5), (9.6, 171.8, 12.4))
    return head.join(neck(sex), k=1.7)

def neck(sex):
    man = sex == 'male'; both = lambda s: s.join(s.mirror())
    pillar = sweep([(0, 157.5, -3.4), (0, 154, -2.7), (0, 150, -2.4), (0, 146, -2.55), (0, 142.5, -2.8)], [4.5, 4.7, 4.55, 4.9, 6.3] if man else [4.2, 4.0, 3.65, 3.9, 5.6], [4.6, 5.75, 6.25, 6.35, 6.3] if man else [4.4, 5.3, 5.7, 5.9, 5.9], cap=0.7)
    strap = both(sweep([(5.7, 157.0, -3.6), (4.8, 153, -2.0), (3.7, 148.4, 0.7), (2.0, 143.4, 2.9), (1.1, 140.6, 3.8)], numpy.array([0.8, 1.0, 1.0, 0.8, 0.5]) * (0.9 if man else 0.55), numpy.array([0.6, 0.7, 0.75, 0.6, 0.4]) * (0.9 if man else 0.55), side=(0.5, 0, 0.8)))      # sternocleidomastoid
    throat = sweep([(0, 149.8, 3.0), (0, 147.6, 2.9), (0, 145, 2.4), (0, 142, 2.4)], [1.6, 1.5, 1.4, 1.3], [0.9, 1.25 if man else 0.95, 0.9, 0.8]); out = pillar.join(strap, k=1.2).join(throat, k=1.0)
    out = out.join(both(lump((3.9 if man else 3.2, 151.4, -1.5), (1.15, 3.0, 1.7) if man else (0.9, 2.7, 1.5)).join(lump((3.5 if man else 2.8, 149.8, 0.4), (1.2, 1.9, 1.6) if man else (0.9, 1.6, 1.4)), k=1.5)), k=1.5)                                                    # behind the jaw
    out = out.join(both(sweep([(2.9, 154, -5.4), (3.9, 150, -6.0), (4.9, 146.5, -6.2), (6.5, 143, -6.3)], numpy.array([0.8, 1.6, 2.1, 2.2]) * (1.0 if man else 0.8), cap=0.7)), k=1.8)         # the upper edge of trapezius
    return out.join(lump((0, 147.7, 3.9), (0.5, 0.75, 0.45)), k=0.8) if man else out


# ---- hair: a cap that thins out to nothing at the hairline, and locks laid over it
HAIRLINE = {'male': [(0, 166.7), (14, 166.9), (28, 167.3), (37, 165.8), (46, 163.6), (54, 162.6), (62, 161.6), (67, 159.4), (70, 157.6), (75, 157.5), (79, 160.3), (84, 161.6), (97, 161.5), (104, 158.6), (112, 156.0), (130, 154.0), (150, 153.0), (180, 152.6)],
            'female': [(0, 166.75), (10, 166.8), (22, 166.75), (32, 166.0), (41, 164.0), (48, 162.7), (55, 162.1), (62, 160.6), (68, 158.6), (72, 157.9), (76, 158.3), (79, 159.6), (84, 160.7), (97, 160.6), (104, 158.6), (112, 156.6), (130, 155.0), (150, 154.2), (180, 153.8)]}     # degrees round the head from the front: height
WHORL = vec(0.8, 169.6, -7.0); TIE = vec(0, 163.2, -11.4)
def above_hairline(sex):
    line = PchipInterpolator(*zip(*HAIRLINE[sex])); return lambda p: p[:, 1] - line(numpy.degrees(numpy.arctan2(numpy.abs(p[:, 0]), p[:, 2] - AXIS)).clip(0, 180))
def lay(head, points, high):
    """points moved up or down until they lie `high` above the skin"""
    for _ in range(6): points = points - slope(head, points, 0.05) * (head.f(points) - high).clip(-0.8, 0.8)[:, None]
    return points
def grow_locks(head, roots, heading, length, high, count=16):
    """lines that start at the roots and run over the head: heading(points, how far along 0..1) gives the way, high(s) the height above the skin; -> (locks, count, 3) and the skin's normals there"""
    at = lay(head, roots, high(0.0)); lines, normals = [], []
    for step in range(count):
        s = step / (count - 1); n = slope(head, at, 0.08); lines.append(at); normals.append(n); way = heading(at, s); way = way - (way * n).sum(1, keepdims=True) * n; way /= numpy.linalg.norm(way, axis=1, keepdims=True).clip(1e-6)
        at = lay(head, at + way * (length / (count - 1))[:, None], high(min(1.0, s + 1 / (count - 1))))
    return numpy.stack(lines, 1), numpy.stack(normals, 1)
def bundle(lines, normals, wide, thick, grooves=0.0):
    """many flat tapering locks as one shape: lines (locks, places, 3), wide and thick: half-sizes, one a place (or locks x places)"""
    count, places = lines.shape[:2]; fine = 4; t = numpy.linspace(0, places - 1, (places - 1) * fine + 1); low = numpy.minimum(t.astype(int), places - 2); share = (t - low)[None, :, None]
    def denser(v): v = numpy.broadcast_to(v, (count, places))[..., None] if numpy.ndim(v) < 3 else v; return (v[:, low] * (1 - share) + v[:, low + 1] * share)
    P, N, W, T = (denser(v) for v in (lines, normals, wide, thick)); way = numpy.gradient(P, axis=1); way /= numpy.linalg.norm(way, axis=2, keepdims=True).clip(1e-9); N = N - (N * way).sum(2, keepdims=True) * way; N /= numpy.linalg.norm(N, axis=2, keepdims=True).clip(1e-9); A = numpy.cross(way, N)
    P, N, A, way, W, T = P.reshape(-1, 3), N.reshape(-1, 3), A.reshape(-1, 3), way.reshape(-1, 3), W.ravel(), T.ravel(); tree = cKDTree(P); step = numpy.linalg.norm(lines[:, 1] - lines[:, 0], axis=1).max() / fine; most = float(max(W.max(), T.max()))
    def f(p):
        far, near = tree.query(p, k=10, distance_upper_bound=most + 0.6); out = numpy.full(len(p), 0.6); some = numpy.isfinite(far[:, 0])
        if some.any():
            q, i, ok = p[some], numpy.where(numpy.isfinite(far[some]), near[some], 0), numpy.isfinite(far[some]); d = q[:, None] - P[i]; along = numpy.abs((d * way[i]).sum(2)) - step * 0.6; x, y = (d * A[i]).sum(2) / W[i], (d * N[i]).sum(2) / T[i]
            r = numpy.sqrt(x * x + y * y + (along.clip(0) / T[i]) ** 2); g = numpy.sqrt((x / W[i]) ** 2 + (y / T[i]) ** 2 + (along.clip(0) / T[i] ** 2) ** 2).clip(1e-6); value = r * (r - 1) / g.clip(1e-3)
            if grooves: value = value + grooves * (0.5 - 0.5 * numpy.cos(9.5 * x)) * (y > 0)
            out[some] = numpy.where(ok, value, 0.6).min(1).clip(None, 0.6)
        return out
    return Shape(f, P.min(0) - most - 0.05, P.max(0) + most + 0.05)
def scalp_roots(head, sex, gap, inside, seed):
    """places about `gap` apart all over the hairy scalp, at least `inside` above the hairline, a little out of order"""
    n = int(4 * numpy.pi * 100 / gap ** 2); k = numpy.arange(n) + 0.5; up = 1 - 2 * k / n; turn = k * numpy.pi * (1 + 5 ** 0.5); d = numpy.stack([numpy.sqrt(1 - up * up) * numpy.cos(turn), up, numpy.sqrt(1 - up * up) * numpy.sin(turn)], 1)
    chance = numpy.random.default_rng(seed); points = lay(head, lay(head, CENTRE + 10.0 * d, 0.0) + chance.normal(size=(n, 3)) * gap * 0.16, 0.0); return points[(above_hairline(sex)(points) > inside) & (points[:, 1] > 152)], chance

def hair(head, sex):
    """short hair falling from the crown (his); hair drawn back to a loose knot (hers)"""
    man = sex == 'male'; edge = above_hairline(sex); goal = WHORL if man else TIE
    def cap(p):
        d = head.f(p); near = numpy.abs(d) < 2.2; out = d.copy(); q = p[near]; e = edge(q) + (0.28 if man else 0.42) * noise(q / 0.8, 5) * ramp(-q[:, 2], -9.5, 4) + 0.16 * noise(q / 0.35, 9); top = ramp(q[:, 1], *((163, 170) if man else (160, 169))); away = q - goal
        turn = numpy.arctan2(away[:, 0], away[:, 2] if man else away[:, 1]); wave = 1.3 * noise(q / 2.6, 7)
        if man: strands = 0.02 * numpy.cos(64 * turn + 2 * wave); thick = (0.1 + 0.62 * top) * ramp(e, -0.2, 4.0) + 0.1 * ramp(e, -0.1, 0.6)                    # cut close at the nape and the sides, longer on top
        else: strands = 0.06 * numpy.cos(38 * turn + 2 * wave) + 0.03 * numpy.cos(91 * turn - 3 * wave) + 0.09 * numpy.cos(13 * turn + wave); thick = (0.3 + 0.22 * top) * ramp(e, -0.1, 3.0) + 0.05 * ramp(e, 0, 0.6)
        out[near] = d[near] - thick - strands * ramp(e, 0.1, 1.6) + 0.05 * (1 - ramp(e, -0.3, 0.1)) + 0.6 * (1 - ramp(e, -1.0, -0.3)); return numpy.maximum(out, -d - 0.25)
    whole = Shape(cap, (-9.6, 151.5, -12.5), (9.6, 173.2, 10.5))
    if man:
        roots, chance = scalp_roots(head, sex, 0.55, 0.15, 11); rim, _ = scalp_roots(head, sex, 0.3, -0.1, 12); roots = numpy.vstack([roots, rim[edge(rim) < 1.1]]); top = ramp(roots[:, 1], 163.5, 169.5); wide = numpy.stack([noise(roots / 2.6, k) for k in (21, 22, 23)], 1); sway = wide * 0.22 + chance.normal(size=(len(roots), 3)) * 0.07       # neighbours lie the same way
        def heading(p, s): out = p - WHORL; out /= numpy.linalg.norm(out, axis=1, keepdims=True).clip(0.3); return out + sway + numpy.outer(ramp(p[:, 2], 1, 8) * ramp(p[:, 1], 164, 168), (0.8, 0, -0.2)) + [0, -0.25, 0]
        length = numpy.minimum((0.85 + 2.5 * top) * chance.uniform(0.8, 1.2, len(roots)), 0.75 + 0.9 * edge(roots).clip(0));      # so no lock hangs far over the brow
        line, normal = grow_locks(head, roots, heading, length, lambda s: 0.1); s = numpy.linspace(0, 1, line.shape[1]); inner = ramp(edge(roots), 0.0, 4.0)
        lift = (0.01 + (0.08 + 0.55 * top) * inner)[:, None] * (0.75 + 0.3 * numpy.sin(numpy.pi * s) - 0.35 * s * s) * chance.uniform(0.92, 1.12, (len(roots), 1)); body = numpy.sin(numpy.pi * (0.1 + 0.9 * s)) ** 0.7
        locks = bundle(line + normal * lift[..., None], normal, (0.1 + 0.1 * top)[:, None] * body + 0.02, (0.035 + 0.035 * top)[:, None] * body + 0.02, 0.018); return whole.join(locks, k=0.06)
    roots, chance = scalp_roots(head, sex, 0.8, 0.5, 4); far = numpy.linalg.norm(roots - TIE, axis=1); roots, far = roots[far > 3.4], far[far > 3.4]; sway = numpy.stack([noise(roots / 3.0, k) for k in (31, 32, 33)], 1) * 0.1
    back = lambda p, s: (TIE - p) / numpy.linalg.norm(TIE - p, axis=1, keepdims=True).clip(0.5)
    line, normal = grow_locks(head, roots, lambda p, s: back(p, s) + sway * (1 - s) + [0, 0.14 * (1 - s), 0], numpy.minimum(far * 1.05 - 1.2, 8.0) * chance.uniform(0.7, 1.0, len(roots)), lambda s: 0.3, count=22); s = numpy.linspace(0, 1, 22); body = numpy.sin(numpy.pi * (0.03 + 0.94 * s)) ** 0.5
    deep = (0.3 + 0.22 * ramp(line[..., 1], 160, 169)) * ramp(above_hairline(sex)(line.reshape(-1, 3)).reshape(line.shape[:2]), -0.1, 3.0) - 0.3
    whole = whole.join(bundle(line + normal * (deep + 0.12)[..., None], normal, (chance.uniform(0.1, 0.24, len(roots))[:, None] * body + 0.03), 0.075 * body + 0.02, 0.03), k=0.07)
    # fine short hairs along the edge, some of them loose
    n = 700; turn = chance.uniform(-1, 1, n) * 118; line_y = PchipInterpolator(*zip(*HAIRLINE[sex]))(numpy.abs(turn)); start = numpy.stack([9 * numpy.sin(numpy.radians(turn)), line_y - 0.3 * chance.uniform(size=n) ** 1.5 + 0.1, AXIS + 9 * numpy.cos(numpy.radians(turn))], 1); start = start[(numpy.abs(turn) < 73) | (numpy.abs(turn) > 101)]; n = len(start)
    start = lay(head, start, 0.0); drift = chance.normal(size=(n, 3)).clip(-1.5, 1.5) * 0.12; fine, up = grow_locks(head, start, lambda p, s: back(p, s) + drift + [0, 0.25 * (1 - s), 0], chance.uniform(0.9, 2.0, n), lambda s: 0.01 + 0.18 * s, count=10); s = numpy.linspace(0, 1, 10)
    whole = whole.join(bundle(fine, up, 0.04 * (1 - 0.6 * s) + 0.022, 0.036 * (1 - 0.6 * s) + 0.022), k=0.03)
    # the knot: loose coils of hair wound round each other, no two alike, with a few ends out
    middle, size = TIE + [0.1, 0.0, -1.8], vec(2.9, 2.6, 2.0); wound, out = [], []; places = numpy.linspace(0, 1, 30)
    for k in range(17):
        spin = 2 * numpy.pi * k / 17 + chance.normal() * 0.25; turn = spin + places * chance.uniform(2.2, 4.0); tilt = 0.15 + places * chance.uniform(1.7, 2.5); n = numpy.stack([numpy.sin(tilt) * numpy.cos(turn), numpy.sin(tilt) * numpy.sin(turn), -numpy.cos(tilt)], 1); wound.append(middle + n * size * (0.93 + 0.13 * chance.uniform() + 0.07 * numpy.sin(5 * places + k))[:, None]); out.append(n)
    knot = lump(middle, size * 0.9).join(bundle(numpy.array(wound), numpy.array(out), chance.uniform(0.28, 0.52, 17)[:, None] * numpy.sin(numpy.pi * numpy.linspace(0.1, 0.92, 30)) + 0.05, 0.26, 0.07), k=0.1)
    ends = [numpy.stack([numpy.interp(places, [0, 0.5, 1], [middle[c] + size[c] * v[c] for v in way]) for c in range(3)], 1) for way in (((0.4, 0.85, -0.2), (0.75, 1.1, -0.1), (1.05, 1.12, 0.1)), ((-0.6, 0.7, -0.3), (-0.95, 0.85, -0.3), (-1.2, 0.7, -0.1)), ((0.3, -0.9, 0.0), (0.45, -1.2, 0.0), (0.4, -1.55, 0.15)))]
    ends = ndimage.gaussian_filter1d(numpy.array(ends), 4, axis=1, mode='nearest'); knot = knot.join(bundle(ends, numpy.broadcast_to(vec(0, 0, -1), ends.shape), 0.09 * (1 - 0.7 * places) + 0.015, 0.06 * (1 - 0.6 * places) + 0.015), k=0.08); return whole.join(knot, k=0.35)

def brows(head, sex):
    """the eyebrows: short hairs, upright beside the nose and lying outward along the arch. Fine: to be meshed on their own"""
    man = sex == 'male'; path = through([(0.6, 161.1), (1.45, 161.12), (2.7, 161.27), (4.0, 161.34), (5.35, 160.75)]) if man else through([(0.6, 161.1), (1.55, 161.15), (2.8, 161.45), (4.05, 161.72), (5.35, 161.05)]); high = PchipInterpolator([1.4, 2.2, 3.6, 5.4], [0.2, 0.23, 0.17, 0.04] if man else [0.17, 0.2, 0.15, 0.04]); chance = numpy.random.default_rng(3); n = 115 if man else 105
    x = 1.5 + 3.75 * chance.uniform(0, 1, n) ** 0.95; y = path(x) + high(x) * chance.uniform(-1, 1, n); roots = numpy.stack([x, y, 8.6 - 0.12 * x * x * 0.8], 1); lean = numpy.radians(numpy.interp(x, [1.4, 2.1, 3.6, 5.3], [72, 38, 12, -32]) + (path(x) - y) * 60 + chance.normal(size=n) * 7); way = numpy.stack([numpy.cos(lean), numpy.sin(lean), -0.25 * numpy.ones(n)], 1)
    line, normal = grow_locks(head, roots, lambda p, s: way - [0, 0.35 * s, 0], numpy.interp(x, [1.4, 2.2, 4, 5.4], [0.5, 0.65, 0.6, 0.42]) * chance.uniform(0.8, 1.15, n), lambda s: 0.02 + 0.05 * numpy.sin(numpy.pi * s), count=8); s = numpy.linspace(0, 1, 8); one = bundle(line, normal, (0.044 if man else 0.042) * (1 - 0.55 * s), 0.045 * (1 - 0.5 * s)); return one.join(one.mirror())
