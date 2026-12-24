# The bones of the leg and foot, with their joint cartilage. The hip bone is in trunkbones.py.
import numpy
from scipy.interpolate import CubicSpline
from scipy.spatial import ConvexHull
import shapes
from shapes import *
from shapes import _near, _smooth_max

HIP = vec(8.35, 86.0, -0.75)          # centre of the head of the femur
KNEE = vec(7.45, 43.6, -2.7)
ANKLE = vec(7.3, 7.9, -3.6)
FEMUR_SHAFT = [(12.7, 80.6, -1.9), (12.3, 75, -1.2), (11.2, 67, -0.55), (10.0, 59, -0.7), (8.7, 51.5, -1.6), (7.75, 47.5, -2.2)]


def sweep(points, wide, deep=None, side=(1, 0, 0), at=None, step=0.045, **more):
    """the toolkit's sweep along a line drawn finely first, so that a long smooth bone shows no rings"""
    points = numpy.asarray(points, float); u = numpy.concatenate([[0], numpy.cumsum(numpy.linalg.norm(numpy.diff(points, axis=0), axis=1) ** 0.5)])
    if len(points) < 3: return shapes.sweep(points, wide, deep, side, at, step=step, **more)
    fine = CubicSpline(u, points, bc_type='natural')(numpy.unique(numpy.concatenate([numpy.linspace(0, u[-1], 80), u]))); far = numpy.concatenate([[0], numpy.cumsum(numpy.linalg.norm(numpy.diff(fine, axis=0), axis=1))]) / 1.0
    own = numpy.array([far[numpy.linalg.norm(fine - p, axis=1).argmin()] for p in points]) / far[-1]; own = own if at is None else numpy.asarray(at, float)
    if numpy.ndim(side) == 2: side = numpy.stack([numpy.interp(far / far[-1], own, numpy.asarray(side, float)[:, c]) for c in range(3)], 1)
    return shapes.sweep(fine, wide, deep, side, own, step=step, **more)

# ---- joins that leave no line: the shading stays even where one part runs into the next (a cubic blend; the toolkit's own is quadratic)
class Soft(Shape):
    def join(self, *others, k=0.0):
        a = self
        for b in others: a = _soft_join(a, b, 1.4 * k)
        return a
    def cut(self, *others, k=0.0):
        a = self
        for b in others: a = _soft_cut(a, b, 1.4 * k)
        return a
    def rough(self, *more): return soft(Shape.rough(self, *more))
    def keep(self, other, k=0.0): return soft(Shape.keep(self, other, k))
def soft(shape): return Soft(shape.f, shape.lo, shape.hi, shape.tone)
def join(*shapes, k=0.0): return soft(shapes[0]).join(*shapes[1:], k=k)
def _soft_min(a, b, k):
    if k <= 0: return numpy.minimum(a, b)
    h = numpy.maximum(k - numpy.abs(a - b), 0) / k; return numpy.minimum(a, b) - h * h * h * k / 6
def _soft_join(a, b, k): return Soft(lambda p: _soft_min(_near(a, p, k + 0.6), _near(b, p, k + 0.6), k), numpy.minimum(a.lo, b.lo) - k / 6, numpy.maximum(a.hi, b.hi) + k / 6)
def _soft_cut(a, b, k): return Soft(lambda p: -_soft_min(-a.f(p), _near(b, p, k + 0.6), k), a.lo, a.hi, a.tone)

# ---- helpers for bones that touch each other (the arm uses them too)
def hull(corners, round=0.25):
    """the rounded solid drawn tight around some corners: for wedge-shaped small bones"""
    corners = numpy.asarray(corners, float); planes = numpy.unique(ConvexHull(corners).equations.round(6), axis=0); k = round * 0.5
    def f(p):
        d = p @ planes[:, :3].T + planes[:, 3]; top = d.max(1); return top + k * numpy.log(numpy.exp((d - top[:, None]) / k).sum(1))
    lost = numpy.median(f(corners[ConvexHull(corners).simplices].mean(1)))      # the rounding eats this much of the faces: given back
    return Soft(lambda p: f(p) - lost, corners.min(0) - lost, corners.max(0) + lost)
def share(bones, gap=0.1, k=0.12, reach=0.04):
    """bones: {name: shape}, drawn so that neighbours overlap a little. Where two overlap they part half way, so each face follows its neighbour's;
    those faces are marked as cartilage"""
    def one(own, others):
        def f(p):
            d = own.f(p); out = d
            for o in others: out = _smooth_max(out, (d - _near(o, p, 1.0)) / 2 + gap / 2, k)
            return out
        def tone(p):
            d = own.f(p); return numpy.any([_near(o, p, 1.0) - d < gap + reach for o in others], axis=0)
        return Shape(f, own.lo, own.hi, tone if others else None)
    touch = lambda a, b: (a.lo - 0.1 <= b.hi).all() and (a.hi + 0.1 >= b.lo).all()
    return {name: one(own, [o for other, o in bones.items() if other != name and touch(own, o)]) for name, own in bones.items()}
def cartilage(bone, region, thick=0.2, clear=-0.06):
    """a layer on the bone's surface inside the region, thinning toward its rim (its underside is sunk a little into the bone, so that the rim is clean)"""
    def f(p):
        d, r = bone.f(p), region.f(p); t = numpy.clip(-r / 0.35, 0, 1); return numpy.maximum(_smooth_max(d - clear - thick * (0.5 + 0.5 * t * (2 - t)), r, 0.12), clear - d)
    return Shape(f, numpy.maximum(bone.lo - thick, region.lo), numpy.minimum(bone.hi + thick, region.hi))


def femur():
    shaft = soft(sweep(FEMUR_SHAFT, [1.75, 1.45, 1.32, 1.38, 1.95, 2.75], [1.45, 1.35, 1.35, 1.32, 1.5, 1.6], cap=1.0))
    crest = sweep([(12.0, 75.5, -2.5), (11.0, 67, -1.95), (9.9, 59, -2.05), (9.1, 53.5, -2.6)], [0.3, 0.42, 0.4, 0.25], [0.35, 0.5, 0.45, 0.2])   # linea aspera, splitting toward each condyle
    lines = join(cone((9.4, 54.5, -2.45), (10.6, 48.4, -3.2), 0.32, 0.3), cone((9.2, 54.5, -2.45), (5.6, 48.6, -3.3), 0.32, 0.25), cone((11.9, 76, -2.45), (13.0, 80, -3.0), 0.35, 0.5), cone((11.8, 75.5, -2.4), (11.0, 78, -2.9), 0.3, 0.4), k=0.4)
    neck = sweep([HIP, (10.2, 84.3, -0.9), (12.3, 82.2, -1.5)], [1.75, 1.55, 2.3], [1.65, 1.25, 1.55], side=(0.55, 0.8, 0))
    great = join(ellipsoid((13.45, 81.7, -1.9), (1.3, 2.6, 1.95)), ellipsoid((13.0, 84.0, -2.9), (0.95, 1.35, 1.1)), k=1.0).cut(ball((12.1, 83.6, -3.3), 0.75), k=0.6)   # the pit behind its tip
    small = ellipsoid((10.75, 77.9, -2.85), (0.95, 1.25, 0.95), axes=[(1, 0.3, 0), (-0.3, 1, 0), (0, 0, 1)])
    crest2 = sweep([(12.9, 84.2, -3.5), (12.1, 81.2, -3.45), (11.0, 78.6, -3.2)], 0.42)
    line2 = sweep([(12.9, 83.2, -0.1), (11.6, 80.2, 0.0), (10.6, 77.8, -0.9)], [0.35, 0.3, 0.2])
    head = ball(HIP, 2.36).cut(ball(HIP + 2.5 * unit((-0.92, -0.25, -0.2)), 0.55), k=0.35)
    top = join(shaft, neck, great, k=1.3).join(small, k=0.9).join(crest2, line2, crest, lines, k=0.6).join(head, k=0.55)
    # the lower end: two condyles rolled back behind the shaft, a groove for the kneecap in front, a notch behind
    inner = join(ellipsoid((5.4, 45.7, -3.35), (1.62, 2.45, 2.55), axes=[(1, 0, 0.16), (0, 1, 0), (-0.16, 0, 1)]), ellipsoid((5.7, 46.65, -1.75), (1.65, 2.6, 1.85)), k=1.3)
    outer = join(ellipsoid((9.55, 45.85, -3.15), (1.55, 2.4, 2.45), axes=[(1, 0, -0.08), (0, 1, 0), (0.08, 0, 1)]), ellipsoid((9.35, 46.6, -1.25), (1.6, 2.7, 1.75)), k=1.3)
    knobs = join(ellipsoid((3.95, 47.0, -2.9), (0.75, 1.2, 1.1)), ellipsoid((10.95, 47.0, -2.9), (0.55, 1.0, 0.95)), ball((4.45, 48.6, -3.2), 0.5), k=0.8)   # epicondyles, adductor tubercle
    ends = join(inner, outer, k=0.9).join(knobs, k=0.9).join(ellipsoid((7.6, 47.9, -2.3), (2.9, 1.8, 1.65)), k=1.2)
    notch = sweep([(7.5, 42.6, -2.6), (7.5, 44.2, -4.0), (7.5, 46.3, -6.2)], [0.85, 1.0, 1.15], [1.15, 1.35, 1.2])
    groove = sweep([(7.75, 50.0, 1.75), (7.75, 47.0, 1.65), (7.6, 43.9, 0.55), (7.5, 42.0, -1.2)], [1.5, 1.4, 1.1, 0.7], [1.25, 1.3, 1.1, 0.8])
    whole = top.join(ends, k=1.3).cut(notch, k=0.5).cut(groove, k=0.8)
    return whole.toned(lambda p: (numpy.linalg.norm(p - HIP, axis=1) < 2.45) & ((p - HIP) @ unit((0.72, -0.68, -0.1)) < 1.15))   # the head's cartilage


def tibia():
    shaft = soft(sweep([(7.55, 40.6, -2.8), (7.8, 36, -2.3), (7.9, 30, -2.3), (7.9, 24, -2.65), (7.75, 16, -3.25), (7.25, 9.8, -3.6)], [2.9, 1.95, 1.5, 1.3, 1.25, 1.9], [2.1, 1.95, 1.7, 1.5, 1.35, 1.75], three=[0.05, 0.13, 0.16, 0.15, 0.08, 0.02], phase=-82, cap=1.0))
    top = join(ellipsoid((5.7, 41.55, -3.2), (2.05, 1.95, 2.75)), ellipsoid((9.4, 41.6, -3.2), (2.05, 1.85, 2.5)), ellipsoid((7.5, 40.6, -1.9), (2.8, 2.6, 2.0)), k=1.4)
    top = top.keep(half((7.5, 42.8, -2.9), (0, 1, -0.09)), k=0.4)
    top = top.cut(ellipsoid((5.6, 43.55, -3.3), (1.45, 1.0, 2.0)), ellipsoid((9.4, 43.45, -3.2), (1.35, 0.8, 1.7)), k=0.3)   # the two shallow plateaus
    top = top.cut(ellipsoid((7.5, 41.9, -6.3), (0.85, 1.6, 1.2)), k=0.6)                                                     # the notch behind, for the posterior cruciate
    spine = join(cone((7.05, 42.1, -3.0), (7.05, 43.1, -3.05), 0.6, 0.26), cone((8.05, 42.1, -3.1), (7.95, 42.98, -3.2), 0.55, 0.24), k=0.35)
    knob = join(ellipsoid((8.12, 37.2, -0.55), (1.0, 1.8, 0.75)), ellipsoid((8.0, 39.2, -0.55), (0.9, 1.2, 0.65)), k=0.8)      # tuberosity
    edge = sweep([(8.3, 35.5, -0.8), (8.3, 30, -0.95), (8.05, 23, -1.6), (7.5, 15.5, -2.6)], [0.4, 0.38, 0.33, 0.2], cap=2.0)   # the shin's edge
    line = sweep([(9.7, 39.6, -4.1), (8.35, 35.8, -4.15), (7.55, 32.6, -3.85)], [0.35, 0.32, 0.2], cap=1.0)                         # soleal line
    foot = hull([(6.3, 12.2, -4.4), (8.4, 12.2, -4.5), (6.4, 12.2, -2.6), (8.3, 12.2, -2.4), (5.1, 8.9, -5.2), (7.4, 8.2, -5.75), (9.6, 8.6, -5.5), (9.75, 8.6, -2.6), (5.2, 8.9, -2.3), (7.4, 8.4, -1.65), (9.3, 8.8, -1.9), (5.7, 8.2, -4.9), (9.6, 7.6, -5.2), (9.6, 7.6, -2.2), (5.7, 8.2, -2.0)], 0.9)
    foot = foot.join(sweep([(6.4, 11.6, -3.5), (5.5, 9.6, -3.5), (5.15, 8.4, -3.3), (5.05, 7.75, -3.15)], [1.2, 1.2, 0.9, 0.5], [0.7, 0.75, 0.55, 0.38], side=(0, 0, 1), cap=0.6), k=0.7)      # the inner ankle
    fibular = ball((10.0, 9.9, -4.1), 0.85)
    whole = shaft.join(top, k=1.6).join(spine, k=0.4).join(knob, k=0.9).join(edge, line, k=0.95).join(foot, k=1.4).cut(fibular, k=0.5)
    roof = talus().grow(0.11); under = whole.cut(roof, k=0.12)      # its lower end is moulded over the talus
    return under.toned(lambda p: roof.f(p) < 0.06)


def fibula():
    shaft = soft(sweep([(11.55, 39.6, -4.3), (11.35, 36, -4.35), (11.15, 29, -4.45), (10.7, 20, -4.35), (10.1, 12, -4.35), (10.05, 9.0, -4.45)], [0.9, 0.55, 0.62, 0.6, 0.62, 0.85], [0.95, 0.6, 0.72, 0.68, 0.68, 1.0], three=0.13, phase=80, cap=1.0))
    head = join(ellipsoid((11.5, 40.1, -4.3), (1.0, 1.15, 1.15)), cone((11.6, 40.6, -4.7), (11.65, 41.45, -4.95), 0.5, 0.25), k=0.5)
    ankle = ellipsoid((9.95, 7.6, -4.6), (0.78, 2.05, 1.12)).cut(ellipsoid((8.85, 6.7, -5.2), (0.6, 0.7, 0.5)), k=0.3)
    wall = talus().grow(0.11); whole = shaft.join(head, k=0.7).join(ankle, k=0.8).cut(wall, k=0.12)
    return whole.toned(lambda p: wall.f(p) < 0.06)


def patella():
    flat = plate([(-1.55, 0.95), (-0.85, 1.9), (0.0, 2.02), (0.95, 1.85), (1.95, 0.95), (1.8, -0.1), (0.95, -1.35), (0.05, -2.02), (-0.75, -1.35), (-1.65, -0.1)], lambda x, y: 0.78 - 0.05 * (x * x) - 0.05 * y * y, origin=(8.4, 44.45, 1.05), right=(1, 0, 0.0), round=0.5, bulge=lambda x, y: -0.06 * x * x - 0.03 * y * y)
    ridge = sweep([(8.2, 45.8, 0.35), (8.25, 43.6, 0.3)], [0.5, 0.4], 0.35)
    return flat.join(ridge, k=0.7).cut(ellipsoid((9.65, 44.8, -0.75), (1.2, 1.9, 1.0)), ellipsoid((7.0, 44.7, -0.65), (0.95, 1.7, 0.9)), k=0.35)


# ---- the foot. The small bones are drawn overlapping a little; share() parts them, so that their joint faces fit each other.
def calcaneus():
    heel = hull([(5.75, 2.3, -8.9), (7.7, 2.3, -9.0), (6.1, 4.9, -8.9), (7.6, 5.05, -8.9), (6.6, 3.5, -9.35), (5.45, 1.6, -7.7), (8.0, 1.7, -7.7), (6.4, 1.0, -7.8), (7.5, 1.05, -7.6), (5.9, 1.6, -6.9), (6.9, 1.5, -6.7), (6.1, 5.1, -7.6), (7.8, 5.2, -7.6), (5.6, 3.5, -7.8), (8.2, 3.5, -7.8), (6.5, 2.4, -6.0), (8.4, 2.6, -6.0), (6.6, 5.5, -6.3), (8.5, 5.5, -6.3)], 1.0)
    body = hull([(6.2, 3.2, -7.0), (8.4, 3.2, -7.0), (6.4, 5.4, -6.9), (8.3, 5.3, -6.9), (7.0, 2.35, -6.5), (8.1, 2.4, -6.2), (8.3, 2.75, -3.4), (9.5, 3.0, -3.0), (7.7, 5.0, -3.8), (9.6, 4.8, -3.7), (9.7, 3.6, -4.0), (7.2, 4.2, -4.2)], 0.9)
    front = hull([(7.9, 5.4, -2.4), (9.6, 5.9, -2.1), (10.3, 5.2, -1.8), (10.2, 4.1, -1.7), (9.2, 3.1, -1.8), (8.3, 3.4, -2.0), (7.9, 4.4, -2.0), (7.4, 5.0, -4.4), (9.4, 4.9, -4.4), (9.5, 3.2, -4.6), (7.6, 2.9, -4.6)], 0.6)
    saddle = ellipsoid((8.0, 5.15, -5.35), (1.3, 1.2, 1.3), axes=[(1, 0.05, 0.25), (0, 0.85, 0.5), (-0.25, -0.5, 0.85)])     # the joint face for the talus, sloping forward
    shelf = hull([(5.5, 5.55, -4.4), (5.6, 5.5, -3.4), (6.3, 5.55, -2.75), (5.6, 5.0, -4.2), (6.2, 4.95, -2.9), (7.6, 5.7, -2.7), (7.8, 5.7, -4.8), (6.3, 5.5, -4.9), (7.8, 3.9, -3.2), (7.8, 3.9, -4.6), (7.0, 4.6, -4.8)], 0.5)      # sustentaculum tali
    knob = ellipsoid((9.45, 3.95, -4.4), (0.35, 0.35, 0.7), axes=[(1, 0, 0), (0, 1, 0.5), (0, -0.5, 1)])                                                      # peroneal tubercle
    hollow = ellipsoid((5.45, 3.4, -5.0), (1.15, 1.1, 2.4), axes=[(1, 0, 0.3), (0, 1, 0), (-0.3, 0, 1)])          # the inner side, under the shelf
    sinus = sweep([(9.6, 5.6, -3.4), (8.3, 5.75, -3.75), (7.2, 5.95, -4.45)], [0.7, 0.55, 0.35], 0.55)              # the tunnel in front of the joint face
    return heel.join(body, k=0.9).join(front, k=0.8).join(saddle, k=0.7).join(shelf, k=0.85).join(knob, k=0.4).cut(hollow, k=1.0).cut(sinus, k=0.35)
def talus():
    drum = soft(sweep([(5.6, 6.6, -4.1), (9.6, 6.6, -4.2)], 1.92, 1.9, side=(0, 1, 0), cap=0.2))
    dome = drum.keep(hull([(5.75, 5.6, -2.3), (9.4, 5.6, -2.3), (6.05, 9, -2.3), (9.25, 9, -2.3), (6.1, 5.6, -5.9), (9.15, 5.6, -5.9), (6.5, 9, -5.9), (8.9, 9, -5.9)], 0.2), k=0.3).cut(ring((7.6, 6.6, -4.15), (1, 0, 0), 2.65, 0.88), k=0.5)   # a pulley, wider in front
    neck = sweep([(7.5, 6.5, -3.4), (7.15, 6.4, -1.9)], [1.3, 1.3], [1.0, 1.05]); head = ellipsoid((7.02, 6.4, -1.9), (1.62, 1.22, 1.25), axes=[(0.84, 0.54, 0), (-0.54, 0.84, 0), (0, 0, 1)])
    side = hull([(8.3, 7.4, -3.0), (8.3, 7.4, -5.4), (9.4, 7.2, -3.0), (9.35, 7.2, -5.3), (9.6, 5.9, -4.1), (9.45, 4.9, -4.25), (8.2, 5.4, -4.9), (8.2, 5.6, -3.4)], 0.22)      # lateral process
    tail = hull([(6.3, 6.9, -5.0), (8.5, 6.9, -5.0), (6.1, 5.9, -5.0), (8.9, 5.6, -5.0), (6.35, 6.35, -6.2), (6.3, 5.9, -6.1), (7.5, 6.45, -6.65), (7.7, 6.0, -6.65), (8.0, 6.1, -6.1)], 0.25).cut(sweep([(6.95, 7.2, -6.2), (7.0, 5.4, -6.5)], 0.22), k=0.25)   # two tubercles with the groove for the long flexor of the big toe
    under = sweep([(5.4, 5.3, -4.9), (7.2, 5.2, -4.0), (9.3, 5.2, -2.5)], [0.6, 0.55, 0.75])
    return dome.join(neck, k=0.7).join(head, k=0.5).join(side, tail, k=0.6).cut(under, k=0.4)
def navicular():
    boat = soft(sweep([(5.75, 5.55, -0.6), (6.8, 6.2, 0.0), (7.9, 6.6, 0.1), (8.95, 6.3, -0.35)], [0.8, 1.05, 1.0, 0.8], [0.62, 0.75, 0.8, 0.62], side=(-0.35, 1, 0), power=2.5, cap=0.6))
    return boat.join(ellipsoid((5.75, 5.35, -0.55), (0.55, 0.6, 0.65)), k=0.4)
def cuboid():
    solid = hull([(8.2, 5.7, -1.9), (9.9, 6.0, -2.3), (10.6, 4.7, -2.2), (10.0, 3.2, -2.3), (8.4, 3.2, -2.0), (7.9, 4.5, -1.7), (9.6, 5.95, 0.6), (11.25, 4.9, 0.2), (11.15, 3.6, -0.3), (10.0, 2.9, 0.6), (9.0, 3.3, 1.1), (8.8, 4.7, 1.1), (10.9, 4.4, 0.8)], 0.35)
    return solid.join(sweep([(8.7, 3.2, -0.9), (10.6, 3.45, -1.3)], 0.35), k=0.4).cut(sweep([(8.4, 2.6, 0.2), (9.8, 2.75, -0.2), (11.3, 3.4, -0.55)], 0.35), k=0.3)      # the groove for peroneus longus, and the ridge behind it
# the cuneiforms: the inner one is a wedge with its edge up, the other two with their edge down, so that together they arch
def cuneiforms():
    inner = hull([(6.6, 6.7, 0.2), (8.0, 6.9, 0.1), (7.2, 6.4, 3.0), (8.35, 6.4, 3.0), (5.8, 5.6, 0.3), (6.0, 5.2, 3.1), (6.0, 4.2, 0.2), (7.4, 4.2, 0.1), (6.2, 3.5, 2.7), (7.6, 3.5, 2.8), (8.2, 5.2, 0.2), (8.2, 5.0, 3.1), (6.6, 4.0, 3.3)], 0.55)
    middle = hull([(7.6, 7.15, 0.0), (9.15, 7.05, -0.2), (7.9, 6.55, 2.35), (9.4, 6.4, 2.15), (8.0, 4.7, 0.1), (8.5, 4.6, 0.1), (8.3, 4.55, 2.2), (8.8, 4.5, 2.1)], 0.25)
    outer = hull([(8.9, 6.95, -0.6), (10.2, 6.1, -0.7), (9.3, 6.5, 2.0), (10.75, 5.5, 1.9), (8.4, 4.5, -0.3), (9.0, 4.2, -0.4), (8.7, 4.0, 1.9), (9.4, 3.9, 1.8)], 0.25)
    return inner, middle, outer
FORWARD = unit((0.22, 0.0, 1))      # the way the foot points

def ray_bone(base, head, wide, deep, waist, tip, seed, bow=0.25, up=(0, 1, 0)):
    """a metatarsal, metacarpal or toe or finger bone: a square base that tapers, a thin bowed shaft, a round head"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); L = numpy.linalg.norm(h - b); side = numpy.cross(lift, way); at = lambda t, rise=0.0: b + way * t * L + lift * rise
    shaft = sweep([at(0.03), at(0.12, bow * 0.15), at(0.3, bow * 0.7), at(0.6, bow), at(0.88, bow * 0.3)], [wide, wide * 0.92, (waist * 1.7 + wide * 0.3) / 2, waist * 0.95, tip * 0.8], [deep, deep * 0.88, (waist * 1.7 + deep * 0.3) / 2, waist, tip * 0.85], side=side, power=[2.9, 2.6, 2.1, 2, 2], cap=0.3)
    head_ = join(ellipsoid(h - way * tip * 0.75, (tip * 0.95, tip * 1.02, tip * 0.95), axes=[side, lift, way]), *[ellipsoid(h - way * tip * 0.8 - lift * tip * 0.55 + side * s * tip * 0.55, (tip * 0.45, tip * 0.5, tip * 0.75), axes=[side, lift, way]) for s in (-1, 1)], k=tip * 0.4)
    pits = [ball(h - way * tip * 1.15 + side * s * tip * 1.25 + lift * tip * 0.1, tip * 0.5) for s in (-1, 1)]      # where the side ligaments hold
    return soft(shaft).join(head_, k=tip * 0.7).cut(*pits, k=tip * 0.3)
def head_cartilage(shape, head, base, tip):
    """marks the round end of a ray bone as cartilage"""
    h, way = vec(head), unit(vec(head) - vec(base)); own = shape.tone
    def tone(p): m = (p - h) @ way > -0.95 * tip; return m | own(p) if own else m
    return shape.toned(tone)
def phalanx(base, head, wide, tip, seed, up=(0, 1, 0), waist=None):
    """a proximal or middle toe or finger bone: a hollowed base that flares, a waisted shaft rounded above and flat below, a pulley at the end"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); side = numpy.cross(lift, way); L = numpy.linalg.norm(h - b); w = waist or 0.62 * wide; at = lambda t, rise=0.0: b + way * t * L + lift * rise * w
    shaft = sweep([at(0.03), at(0.13), at(0.36, 0.12), at(0.66, 0.14), at(0.9)], [wide * 0.97, wide * 0.95, w * 1.1, w, tip * 0.88], [wide * 0.84, wide * 0.8, w * 0.82, w * 0.7, tip * 0.62], side=side, power=[2.6, 2.5, 2.2, 2.2, 2.2], cap=0.35)
    pulley = join(*[ellipsoid(h - way * tip * 0.6 + side * s * tip * 0.48, (tip * 0.52, tip * 0.74, tip * 0.66), axes=[side, lift, way]) for s in (-1, 1)], k=tip * 0.3)
    whole = soft(shaft).join(pulley, k=tip * 0.45).cut(ball(b - way * wide * 1.15, wide * 1.3), k=0.1)
    return whole.toned(lambda p: ((p - b) @ way < 0.16 * wide) | ((p - h) @ way > -0.75 * tip))
def tip_bone(base, head, wide, seed, up=(0, 1, 0)):
    """a last finger or toe bone: a broad base and a flat spade at the end"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); side = numpy.cross(lift, way); L = numpy.linalg.norm(h - b)
    shaft = sweep([b + way * 0.12 * L, b + way * 0.45 * L, b + way * 0.8 * L], [wide, wide * 0.55, wide * 0.6], [wide * 0.72, wide * 0.42, wide * 0.32], side=side, cap=0.4)
    spade = ellipsoid(h - way * wide * 0.45, (wide * 0.78, wide * 0.3, wide * 0.5), axes=[side, lift, way])
    return shaft.join(spade, k=wide * 0.35).cut(ball(b - way * wide * 0.95, wide * 1.05), k=0.06).toned(lambda p: (p - b) @ way < 0.2 * wide)

ORDER = ['first', 'second', 'third', 'fourth', 'fifth']; TOES = ['big', 'second', 'third', 'fourth', 'little']
# base, head, half-width and half-depth of the base, waist, half-width of the head
METATARSALS = [((7.15, 4.45, 2.35), (7.1, 2.35, 8.25), 0.98, 1.5, 0.66, 0.95), ((8.6, 5.15, 1.75), (9.25, 2.1, 8.4), 0.72, 1.0, 0.4, 0.58), ((9.75, 4.75, 1.55), (10.65, 2.05, 7.95), 0.68, 0.95, 0.38, 0.56), ((10.65, 3.95, 0.75), (11.85, 1.95, 7.1), 0.66, 0.85, 0.38, 0.56), ((11.55, 2.95, 0.0), (13.2, 1.8, 5.85), 0.88, 0.72, 0.4, 0.56)]
# the three joints of each toe from base to tip, with half-widths
TOE_JOINTS = [[(7.2, 2.1, 8.45), (7.95, 1.75, 11.1), (8.15, 1.55, 13.4)], [(9.4, 2.0, 8.6), (10.0, 1.75, 11.05), (10.3, 1.5, 12.5), (10.45, 1.3, 13.7)], [(10.85, 1.95, 8.05), (11.45, 1.65, 10.5), (11.8, 1.45, 11.95), (11.95, 1.25, 13.0)], [(12.1, 1.85, 7.25), (12.8, 1.55, 9.35), (13.1, 1.35, 10.5), (13.3, 1.2, 11.5)], [(13.4, 1.7, 6.0), (14.0, 1.4, 8.05), (14.2, 1.25, 8.7), (14.3, 1.15, 9.6)]]


def knee_faces():
    """where the femur's cartilage lies at the knee: a band round each condyle, the groove for the kneecap between them, not the notch"""
    inner = sweep([(5.55, 47.4, -5.3), (5.4, 45.8, -5.95), (5.35, 44.0, -5.1), (5.45, 43.1, -3.3), (5.85, 43.4, -1.4), (6.6, 44.9, 0.1), (6.9, 46.4, 0.4)], [1.05, 1.3, 1.4, 1.45, 1.5, 1.6, 1.3], 0.9, side=(1, 0, 0), power=2.6, cap=0.5)
    outer = sweep([(9.5, 47.3, -5.1), (9.55, 45.8, -5.7), (9.6, 44.1, -4.9), (9.55, 43.3, -3.1), (9.3, 43.6, -1.1), (8.9, 45.3, 0.35), (8.75, 47.2, 0.7)], [1.0, 1.25, 1.35, 1.4, 1.5, 1.65, 1.35], 0.9, side=(1, 0, 0), power=2.6, cap=0.5)
    groove = ellipsoid((7.75, 46.0, 0.1), (2.7, 1.95, 1.3))
    return inner.join(outer, groove, k=0.5).cut(sweep([(7.5, 42.4, -2.2), (7.5, 44.2, -4.0), (7.5, 46.3, -6.2)], [0.95, 1.15, 1.3], [1.25, 1.5, 1.4]), k=0.3)
def meniscus(centre, radii, width, opening, facing):
    """A C-shaped wedge: the space left between the round condyle and the flat tibia, kept to a ring. opening: half the gap of the C in degrees, facing: the way the gap looks (1: +x)"""
    (x, z), (a, b) = centre, radii
    def f(p):
        dx, dz = p[:, 0] - x, p[:, 2] - z; far = numpy.sqrt((dx / a) ** 2 + (dz / b) ** 2); size = numpy.hypot(dx, dz) / numpy.maximum(far, 1e-6)
        out, into = (far - 1) * size, (1 - width / min(a, b) - far) * size; turn = numpy.abs(numpy.degrees(numpy.arctan2(dz, dx * facing))); ends = numpy.radians(opening - turn) * numpy.maximum(numpy.hypot(dx, dz), 0.3)
        return _smooth_max(_smooth_max(_smooth_max(out, into, 0.1), ends, 0.25), numpy.abs(p[:, 1] - 42.95 - 0.09 * (p[:, 2] + 3)) - 0.5, 0.25)
    return Shape(f, (x - a, 42.1, z - b), (x + a, 43.7, z + b))


def add(body):
    b, c = lambda name, shape, group='foot', **more: body.bone(name, shape, group, **more), lambda name, shape, **more: body.bone(name, shape.toned(True), 'leg', **more)
    f, t, p = femur(), tibia(), patella()
    b('Left femur', f, 'leg'); b('Left tibia', t, 'leg'); b('Left fibula', fit(fibula(), [t], 0.05), 'leg', voxel=0.06); b('Left patella', p, 'leg', voxel=0.05)
    on_femur = cartilage(f, knee_faces(), 0.2); c('Left articular cartilage of femur at knee', on_femur, voxel=0.055)
    on_tibia = cartilage(t, join(ellipsoid((5.6, 42.6, -3.4), (1.75, 2.5, 2.35)), ellipsoid((9.4, 42.6, -3.15), (1.72, 2.5, 2.1))).keep(half((7.5, 42.1, -3), (0, -1, 0))).cut(ellipsoid((7.5, 43.4, -3.1), (0.8, 1.6, 3.4)), k=0.2), 0.18); c('Left articular cartilage of tibia', on_tibia, voxel=0.055)
    c('Left articular cartilage of patella', cartilage(p, ellipsoid((8.4, 44.75, -0.6), (1.95, 1.7, 3.0)).keep(half((8.4, 44.4, 0.8), (0, 0, 1))), 0.18), voxel=0.05)
    for name, shape in (('medial', meniscus((5.75, -3.75), (1.65, 2.15), 0.95, 35, 1)), ('lateral', meniscus((9.35, -3.0), (1.68, 1.9), 0.95, 22, -1))):
        c(f'Left {name} meniscus', shape.cut(f.grow(0.23), t.grow(0.21), k=0.05), voxel=0.045)

    # the foot: neighbours are drawn together, then parted
    names = ['Left calcaneus', 'Left talus', 'Navicular bone of left foot', 'Left cuboid bone', 'Left medial cuneiform bone', 'Left intermediate cuneiform bone', 'Left lateral cuneiform bone']
    foot = dict(zip(names, [calcaneus(), talus(), navicular(), cuboid(), *cuneiforms()]))
    for k, (base, head, wide, deep, waist, tip) in enumerate(METATARSALS):
        shape = ray_bone(base, head, wide, deep, waist, tip, 20 + k)
        if k == 4: shape = shape.join(ellipsoid((12.05, 2.6, -0.5), (0.6, 0.6, 1.0), axes=[(1, 0, 0.25), (0, 1, 0), (-0.25, 0, 1)]), k=0.5)      # its tuberosity
        foot[f'Left {ORDER[k]} metatarsal bone'] = shape
    parted = share(foot); inner = parted['Left talus'].tone; parted['Left talus'] = parted['Left talus'].toned(lambda p: inner(p) | ((p[:, 1] > 7.1) & (p[:, 2] < -2.5) & (p[:, 2] > -5.9)) | (p[:, 2] > -1.35 - 0.5 * (6.6 - p[:, 1]).clip(0)))
    for k, (base, head, wide, deep, waist, tip) in enumerate(METATARSALS): name = f'Left {ORDER[k]} metatarsal bone'; parted[name] = head_cartilage(parted[name], head, base, tip)
    for name, shape in parted.items(): b(name, shape, voxel=0.05)
    for k, joints in enumerate(TOE_JOINTS):
        toe = TOES[k]; w = [0.92, 0.6, 0.58, 0.56, 0.56][k]
        for j in range(len(joints) - 1):
            a, z = vec(joints[j]), vec(joints[j + 1]); way = unit(z - a); a, z = a + 0.06 * way, z - 0.06 * way; last = j == len(joints) - 2; name = 'Distal' if last else ('Proximal', 'Middle')[j]
            shape = tip_bone(a, z, w * (0.95 if k == 0 else 0.72), 40 + 5 * k + j) if last else phalanx(a, z, w * (1, 0.82)[j], w * (0.8, 0.72)[j], 40 + 5 * k + j)
            b(f'{name} phalanx of left {toe} toe', shape, voxel=0.04)
    b('Sesamoid bones of left foot', join(ellipsoid((6.65, 1.3, 7.05), (0.38, 0.3, 0.52)), ellipsoid((7.7, 1.3, 7.15), (0.36, 0.28, 0.5))), voxel=0.04)
