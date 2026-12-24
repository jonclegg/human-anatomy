# The surface of the left hand and the left foot, over our own bones: pads, knuckles, creases, webs, arches and nails.
# The hand is written from above the wrist to the finger tips, the foot from above the ankle to the toes; where they end,
# inside the forearm and the shin, the wrapped skin of skin.py takes over. cm, his heights and sizes.
import numpy
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from shapes import *
from shapes import _smooth_max, _smooth_min
from armbones import FINGER_JOINTS, METACARPALS, BACKS
from legbones import TOE_JOINTS, METATARSALS


def lump(*size, **more):
    """an ellipsoid that is asked for its own distance well outside its box too: a wide blend into it then shows no seam at the box"""
    e = ellipsoid(*size, **more); return Shape(e.f, e.lo - 3, e.hi + 3)
def hump(d, wide): return numpy.exp(-(d / wide) ** 2)
def ramp(v, a, b): t = numpy.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def painted(shape, lift, reach=0.5):
    """the shape raised (+) or sunk (-) by lift(points), asked only near its surface"""
    def f(p):
        d = shape.f(p); near = numpy.abs(d) < reach
        if near.any(): d[near] -= lift(p[near])
        return d
    return Shape(f, shape.lo - 0.1, shape.hi + 0.1)
def drawn_line(points, axes=(0, 1)):
    """how far a point is from a line drawn on a plane (given by two of the three axes)"""
    line = curve([(*q, 0) for q in points], step=0.04)[0][:, :2]; tree = cKDTree(line); return lambda p: tree.query(p[:, list(axes)])[0]
def top_of(shape, start, way):
    """how far from a point inside the shape its surface lies that way"""
    s = numpy.linspace(0, 2.5, 251); d = shape.f(vec(start) + s[:, None] * vec(way)); return float(s[numpy.argmax(d > 0)])

def nailed(digit, end, way, back, half_wide, long):
    """a digit with its nail drawn on the back of the tip: a smooth plate a hair above the flesh, a furrow round it, and skin folded up along its sides and root
    end: the digit's last joint point (the bone's tip); way: along the digit; back: the way its back looks"""
    way = unit(way); back = unit(vec(back) - (vec(back) @ way) * way); side = numpy.cross(back, way); axis = vec(end); beyond = top_of(digit, axis, way) - 0.03; middle = beyond - long / 2
    high = top_of(digit, axis + (beyond - 0.6 * long) * way, back); around = axis + middle * way + high * back; reach = long * 0.75 + half_wide + 0.3
    def lift(p):
        d = p - axis; s, t, h = d @ side, d @ way, d @ back; out = numpy.zeros(len(p)); near = (numpy.linalg.norm(p - around, axis=1) < reach) & (h > -0.1); s, t, h = s[near], t[near], h[near]
        # seen from above: straight sides, a round root and a gently round free edge
        x, y = numpy.abs(s) / half_wide, (t - middle) / (long / 2); e = numpy.where(y < 0, 2.6, 3.4); rim = ((x ** 3.2 + numpy.abs(y) ** e) ** (1 / 3.0) - 1) * half_wide * 0.85; fold = 1 - ramp(y, 0.35, 0.95); up = ramp(h, -0.05, 0.25)
        flat = numpy.where(rim < 0, 0.05 * hump(t - beyond, 0.16) * hump(s, half_wide), 0)                                                       # the free edge stands a little clear
        out[near] = up * (0.02 * (1 - ramp(rim, -0.08, 0.0)) + flat - (0.045 + 0.03 * (1 - fold)) * hump(rim - 0.03, 0.065) + 0.035 * fold * hump(rim - 0.19, 0.11)); return out
    return painted(digit, lift)


# ---- the hand
# each finger's half-breadth and half-depth: at its root, the middle of the first segment, the knuckle, the middle of the second, the last joint, the pad, the tip
FINGERS = [([1.12, 1.02, 1.05, 1.12, 0.86], [1.12, 0.95, 0.9, 0.82, 0.6]), ([1.0, 0.95, 0.99, 0.88, 0.87, 0.85, 0.66], [1.02, 0.95, 0.92, 0.84, 0.77, 0.74, 0.55]), ([1.02, 0.97, 1.01, 0.9, 0.88, 0.86, 0.67], [1.04, 0.97, 0.94, 0.86, 0.78, 0.75, 0.56]),
           ([0.97, 0.92, 0.96, 0.85, 0.83, 0.81, 0.63], [0.99, 0.92, 0.9, 0.81, 0.74, 0.71, 0.53]), ([0.86, 0.8, 0.84, 0.74, 0.73, 0.71, 0.55], [0.88, 0.8, 0.78, 0.71, 0.65, 0.62, 0.47])]
NAILS = [(0.74, 1.5), (0.56, 1.22), (0.58, 1.28), (0.55, 1.22), (0.45, 1.02)]       # half-breadth, length
WEB = [0.36, 0.5, 0.52, 0.52, 0.5]                                                   # how far down the first segment the palm reaches

def finger(n, slim=1.0, firm=1.0):
    """firm: how plain its knuckles and creases are"""
    joints = [vec(j) for j in FINGER_JOINTS[n]]; ways = [unit(b - a) for a, b in zip(joints, joints[1:])]; backs = [unit(BACKS[n] - (BACKS[n] @ w) * w) for w in ways]; wide, deep = (numpy.array(v) * slim for v in FINGERS[n]); soft = 0.13      # the flesh is thicker on the palm's side
    places, sides = [], []
    for j, (a, b, w, k) in enumerate(zip(joints, joints[1:], ways, backs)):
        last = j == len(ways) - 1; meet = backs[max(j - 1, 0)] + k
        for t in ((0.0, 0.5) if not last else (0.0, 0.55, 1.0)): places.append(a + (b - a) * t - soft * (unit(meet) if t == 0 else k) * (0.4 if t == 1 else 1)); sides.append(numpy.cross(w, k))
    body = sweep([places[0] - 0.9 * ways[0], *places], [wide[0], *wide], [deep[0], *deep], side=[sides[0], *sides], power=2.25, cap=0.95, step=0.05)
    pads = [lump(joints[-2] + 0.62 * (joints[-1] - joints[-2]) - 0.3 * deep[-2] * backs[-1], (0.86 * wide[-2], 0.78 * deep[-2], 0.42 * numpy.linalg.norm(joints[-1] - joints[-2]) + 0.25), axes=[sides[-1], backs[-1], ways[-1]])]
    for j in range(len(ways) - 1): a, b = joints[j], joints[j + 1]; at = (0.6 if j == 0 else 0.5); pads.append(lump(a + at * (b - a) - 0.42 * deep[2 * j + 1] * backs[j], (0.8 * wide[2 * j + 1], 0.66 * deep[2 * j + 1], 0.32 * numpy.linalg.norm(b - a)), axes=[sides[2 * j], backs[j], ways[j]]))
    body = body.join(*pads, k=0.25)
    for j in range(1, len(ways)): k = unit(backs[j - 1] + backs[j]); w = unit(ways[j - 1] + ways[j]); size = 1.0 if j == 1 else 0.7; body = body.join(lump(joints[j] + (deep[2 * j] - 0.33) * k, (0.62 * wide[2 * j], 0.24 + 0.1 * size * firm, 0.62 * size), axes=[numpy.cross(w, k), k, w]), k=0.3)      # the knuckle's back
    marks = []
    for j in range(1, len(ways)):
        k = unit(backs[j - 1] + backs[j]); w = unit(ways[j - 1] + ways[j]); s = numpy.cross(w, k); first = j == 1 and n > 0; r = wide[2 * j]
        marks.append((joints[j], w, k, s, [(-0.12, 0.035), (0.12, 0.05)] if first else [(0.0, 0.05)], [(-0.26, 0.025), (-0.02, 0.04), (0.22, 0.03)] if first else [(-0.08, 0.02), (0.08, 0.03)], r))
    def lift(p):
        out = numpy.zeros(len(p))
        for at, w, k, s, palm, back, r in marks:
            d = p - at; along, up, aside = d @ w, d @ k, d @ s; near = numpy.abs(along) < 0.9; q = (numpy.abs(aside) / r).clip(0, 1.3)
            for t, depth in palm: out -= near * depth * hump(along - t, 0.1) * ramp(-up, 0.1, 0.6)
            for t, depth in back: out -= near * firm * depth * hump(along - t * (1 - 0.45 * q * q), 0.075) * ramp(up, 0.2, 0.5) * (1 - ramp(q, 0.5, 0.95))
        return out
    body = painted(body, lift); half_wide, long = NAILS[n]
    return nailed(body, joints[-1], ways[-1], backs[-1], half_wide * slim, long * slim)

HEAD = [vec(head) for _, head, *_ in METACARPALS]; BASE = [vec(base) for base, *_ in METACARPALS]
def palm_height(p):
    """z of the hand's middle layer at a height: before it lies the palm, behind it the back"""
    return numpy.interp(p[:, 1], [74, 77, 80, 83.5, 86, 89], [5.0, 3.9, 3.35, 2.4, 1.8, 1.2])
def hand(sex='male'):
    man = sex == 'male'; slim, firm = (1.0, 1.0) if man else (0.9, 0.4); front = vec(0, 0, 1)
    digits = [finger(n, slim, firm) for n in range(5)]
    wrist = sweep([(24.3, 97.5, -0.5), (25.2, 93.5, 0.3), (25.75, 90.5, 0.95), (26.15, 87.4, 1.6), (26.4, 85.2, 2.1), (26.5, 82.6, 2.55), (26.5, 80.0, 3.25), (26.4, 77.6, 3.85)], numpy.array([1.2, 2.5, 2.9, 3.0, 3.2, 3.35, 3.35, 3.1]) * slim, numpy.array([1.0, 1.9, 2.25, 2.3, 2.2, 2.1, 1.65, 1.3]) * slim, power=2.4, cap=0.6, step=0.06)
    rays = []
    for n in range(1, 5):
        a, b = vec(FINGER_JOINTS[n][0]), vec(FINGER_JOINTS[n][1]); web = a + WEB[n] * (b - a); size = [0, 1.0, 1.0, 0.97, 0.9][n] * slim
        rays.append(sweep([BASE[n] + (0, -0.6, 0.6), (BASE[n] + HEAD[n]) / 2 + (0, 0, 0.3), HEAD[n] + (0, 0, 0.32), web + (0, 0, 0.12)], numpy.array([0.95, 1.05, 1.16, 1.0]) * size, numpy.array([0.6, 1.08, 1.25, 0.86]) * size, power=2.2, cap=0.5, step=0.06))
        rays.append(lump(HEAD[n] + (0, 0.25, -0.62 * slim), (0.62, 0.75, 0.5)))                                        # the knuckle
    pads = [lump(HEAD[n] + (0, -0.35, 1.0), (1.05, 0.95, 0.62)) for n in range(1, 5)]
    palm = join(wrist, *rays, k=1.0).join(*pads, k=0.7)
    thumb_way = unit(HEAD[0] - BASE[0]); thumb_back = unit(BACKS[0] - (BACKS[0] @ thumb_way) * thumb_way); thumb_side = numpy.cross(thumb_back, thumb_way)
    first = sweep([BASE[0] - 0.7 * thumb_way, BASE[0] + 0.3 * thumb_way, (BASE[0] + HEAD[0]) / 2, HEAD[0], vec(FINGER_JOINTS[0][0]) + 0.3 * (vec(FINGER_JOINTS[0][1]) - vec(FINGER_JOINTS[0][0]))], numpy.array([1.0, 1.25, 1.2, 1.2, 1.05]) * slim, numpy.array([1.0, 1.25, 1.2, 1.18, 1.0]) * slim, cap=0.6, step=0.06)
    ball_of_thumb = lump((28.85, 82.75, 4.4), numpy.array([1.65, 3.2, 1.6]) * slim, axes=[numpy.cross(unit((0.62, -0.72, 0.42)), front), unit((0.62, -0.72, 0.42)), numpy.cross(numpy.cross(unit((0.62, -0.72, 0.42)), front), unit((0.62, -0.72, 0.42)))])
    little_side = lump((24.0, 81.9, 3.75), numpy.array([1.3, 3.2, 1.35]) * slim, axes=[(1, -0.12, 0), (0.12, 1, -0.25), (0, 0.25, 1)]); fold = lump((30.0, 80.35, 4.15), (1.35, 1.9, 0.62), axes=[(0.86, 0.5, 0.1), (-0.5, 0.86, -0.1), (0, 0, 1)])      # the skin between thumb and forefinger
    palm = palm.join(first, k=1.0).join(ball_of_thumb, k=0.9).join(little_side, k=0.9).join(fold, k=1.1)
    palm = palm.join(lump((24.1, 88.4, 0.0), (1.0, 1.2, 0.95)), k=1.1)                                                          # the head of the ulna
    creases = [(drawn_line(line), depth) for line, depth in (([(30.2, 79.35), (29.2, 79.45), (28.0, 80.35), (27.35, 81.9), (27.1, 83.6), (27.15, 84.9)], 0.085), ([(30.0, 79.15), (28.3, 79.15), (26.5, 79.75), (24.6, 80.9)], 0.065), ([(22.9, 79.65), (24.4, 78.95), (26.2, 78.45), (27.5, 77.85), (28.2, 76.95)], 0.075),
        ([(23.6, 86.0), (25.2, 85.75), (26.8, 85.8), (28.3, 86.15)], 0.045), ([(23.5, 86.75), (25.2, 86.5), (26.9, 86.55), (28.2, 86.85)], 0.03))]
    tendons = [drawn_line([(26.4, 86.4), (26.3 + 0.25 * (HEAD[n][0] - 26.3), 84.5), tuple(((BASE[n] + HEAD[n]) / 2)[:2]), tuple(HEAD[n][:2])]) for n in range(1, 5)]
    valleys = [drawn_line([tuple(((BASE[n] + BASE[n + 1]) / 2)[:2] + [0, -1.6]), tuple(((HEAD[n] + HEAD[n + 1]) / 2)[:2] + [0, 0.2])]) for n in range(1, 4)]
    def lift(p):
        h = p[:, 2] - palm_height(p); out = numpy.zeros(len(p)); before, behind = h > 0.1, h < -0.1
        for away, depth in creases: out[before] -= depth * hump(away(p[before]), 0.13)
        for away in tendons: out[behind] += 0.065 * firm * hump(away(p[behind]), 0.2) * ramp(p[behind, 1], 76.6, 78.2) * (1 - ramp(p[behind, 1], 82.5, 85.5))
        for away in valleys: out[behind] -= 0.06 * firm * hump(away(p[behind]), 0.35)
        return out
    palm = painted(palm, lift); whole = palm
    for digit in digits: whole = whole.join(digit, k=0.32)
    # the crease where each finger meets the palm
    roots = []
    for n in range(1, 5): a, b = vec(FINGER_JOINTS[n][0]), vec(FINGER_JOINTS[n][1]); w = unit(b - a); k = unit(BACKS[n] - (BACKS[n] @ w) * w); roots.append((a + (WEB[n] + 0.06) * (b - a), w, k, numpy.cross(w, k), FINGERS[n][0][0] * slim))
    def bend(p):
        out = numpy.zeros(len(p))
        for at, w, k, s, r in roots: d = p - at; out -= 0.055 * hump(d @ w, 0.11) * ramp(-(d @ k), 0.1, 0.5) * (1 - ramp(numpy.abs(d @ s), 0.75 * r, 1.05 * r)) * (numpy.linalg.norm(d, axis=1) < 1.8)
        return out
    return painted(whole, bend)


# ---- the foot
FLOOR = 0.03
TOES = [([1.5, 1.32, 1.37, 1.26, 0.92], [1.4, 1.15, 1.12, 0.98, 0.66]), ([1.0, 0.88, 0.9, 0.82, 0.84, 0.88, 0.66], [1.05, 0.92, 0.9, 0.78, 0.7, 0.7, 0.52]), ([0.95, 0.82, 0.84, 0.76, 0.78, 0.82, 0.62], [1.0, 0.88, 0.86, 0.75, 0.68, 0.67, 0.5]),
        ([0.92, 0.79, 0.81, 0.73, 0.75, 0.79, 0.6], [0.95, 0.84, 0.83, 0.73, 0.66, 0.65, 0.49]), ([0.95, 0.8, 0.8, 0.74, 0.75, 0.77, 0.58], [0.92, 0.82, 0.8, 0.72, 0.64, 0.62, 0.47])]
TOE_NAILS = [(0.8, 1.25), (0.42, 0.62), (0.38, 0.56), (0.36, 0.52), (0.33, 0.44)]
def toe(n, slim=1.0):
    joints = [vec(j) for j in TOE_JOINTS[n]]; up = vec(0, 1, 0); wide, deep = (numpy.array(v) * slim for v in TOES[n]); places = []
    for j, (a, b) in enumerate(zip(joints, joints[1:])):
        for t in ((0.0, 0.5) if j < len(joints) - 2 else (0.0, 0.5, 1.0)): places.append(a + (b - a) * t)
    places = numpy.array(places); high = numpy.array([-0.05, -0.2, -0.24, -0.22, -0.28] if n == 0 else [0.05, 0.22, 0.3, 0.12, -0.05, -0.22, -0.3]); places[:, 1] += high                                                       # a small toe rises to its middle joint and bends down to its pad
    way = unit(places[-1] - places[-3]); side = numpy.cross(up, unit(places[-1] - places[0])); body = sweep([places[0] - (0, -0.1, 1.0), *places], [wide[0], *wide], [deep[0], *deep], side=side, power=2.2, cap=0.95, step=0.05)
    last = places[-2]; pad = lump((last[0], FLOOR + 0.66 * deep[-2] + 0.12, last[2] + 0.12), (1.0 * wide[-2], 0.72 * deep[-2] + 0.12, 1.25 if n == 0 else 0.74), axes=[side, up, numpy.cross(side, up)]); body = body.join(pad, k=0.6 if n == 0 else 0.35)
    if n: body = body.join(lump(places[2] + (0, 0.42 * deep[2], 0), (0.6 * wide[2], 0.45 * deep[2], 0.5)), k=0.25)
    folds = [(joints[j] + (0, high[2 * j], 0), unit(joints[min(j + 1, len(joints) - 1)] - joints[j - 1]), wide[2 * j]) for j in range(1, len(joints) - 1)]
    def lift(p):
        out = numpy.zeros(len(p))
        for at, w, r in folds:
            d = p - at; along, q = d @ w, (numpy.abs(d @ side) / r).clip(0, 1.2)
            for t, depth in ((-0.1, 0.025), (0.12, 0.03)): out -= depth * hump(along - t * (1 - 0.4 * q * q), 0.065) * ramp(d[:, 1], 0.2, 0.5) * (1 - ramp(q, 0.5, 0.95))
        return out
    half_wide, long = TOE_NAILS[n]; drop = [0.12, 0.42, 0.42, 0.42, 0.4][n]; along = unit(vec(way[0], 0, way[2])); return nailed(painted(body, lift), places[-1] + (0, 0.05, 0), along * (1, 1, 1) - vec(0, drop, 0), up, half_wide * slim, long * slim)

def foot(sex='male'):
    man = sex == 'male'; slim = 1.0 if man else 0.95; firm = 1.0 if man else 0.6
    shin = sweep([(7.75, 20, -3.4), (7.75, 16.5, -3.5), (7.75, 13, -3.6), (7.75, 9.5, -3.6), (7.9, 6.8, -3.3), (8.1, 4.6, -2.6)], numpy.array([1.2, 2.5, 2.9, 3.0, 3.15, 2.9]) * slim, numpy.array([1.2, 2.2, 2.65, 2.8, 3.0, 3.0]) * slim, cap=0.6, step=0.08)
    cord = sweep([(7.6, 18.5, -5.0), (7.5, 15.5, -6.4), (7.35, 12.5, -7.3), (7.25, 9.2, -7.9), (7.45, 6.0, -8.2), (7.9, 3.8, -7.8)], numpy.array([0.7, 1.1, 1.1, 1.1, 1.4, 1.95]) * slim, [0.6, 0.75, 0.75, 0.75, 0.95, 1.4], cap=0.7, step=0.08)                     # the Achilles tendon
    heel = lump((7.95, 2.65, -7.05), (2.75 * slim, 2.75, 3.1)).join(lump((8.05, 1.35, -6.7), (2.75 * slim, 1.7, 3.0)), k=1.0)
    inner = lump((5.35, 8.8, -3.3), (1.2, 1.6, 1.6)); outer = lump((10.35, 8.0, -4.7), (1.05, 1.8, 1.3), axes=[(1, 0, 0), (0, 1, 0.15), (0, -0.15, 1)]).join(sweep([(9.9, 14.0, -4.4), (10.25, 11.5, -4.7), (10.3, 8.5, -4.8)], [0.5, 0.9, 1.0]), k=0.6)                                                             # the ankle bones: the outer one lower and farther back
    instep = sweep([(7.8, 6.6, -2.2), (8.1, 5.0, 0.4), (8.6, 3.95, 3.0), (9.5, 2.85, 5.8), (10.1, 2.05, 8.0)], numpy.array([2.7, 2.75, 3.1, 3.55, 3.4]) * slim, numpy.array([2.4, 2.35, 2.05, 1.62, 1.15]) * slim, power=2.3, cap=0.5, step=0.08)
    inner_ray = sweep([(6.9, 4.1, -4.6), (6.9, 4.15, 0.8), (6.95, 3.9, 3.0), (6.95, 2.85, 5.7), (7.05, 2.05, 8.2), (7.35, 1.85, 9.6)], numpy.array([1.4, 1.5, 1.5, 1.4, 1.52, 1.38]) * slim, numpy.array([1.6, 1.95, 1.88, 1.65, 1.5, 1.2]) * slim, cap=0.6, step=0.08)
    outer_ray = sweep([(9.3, 2.0, -5.0), (11.0, 1.9, -1.6), (12.0, 1.75, 0.6), (12.85, 1.55, 3.6), (13.15, 1.4, 6.2)], numpy.array([1.7, 1.55, 1.4, 1.3, 1.25]) * slim, numpy.array([1.8, 1.65, 1.5, 1.35, 1.15]) * slim, cap=0.6, step=0.08)
    pads = sweep([(6.75, 1.1, 7.7), (8.6, 1.05, 8.35), (10.6, 1.0, 8.1), (12.3, 0.95, 6.9), (13.0, 0.95, 5.7)], numpy.array([1.5, 1.45, 1.4, 1.4, 1.3]) * slim, [1.12, 1.08, 1.0, 0.95, 0.95], side=(0.35, 0, 1), cap=0.7, step=0.08)                       # the ball of the foot
    webs = sweep([(8.2, 1.5, 9.9), (9.15, 1.5, 10.1), (10.8, 1.5, 9.9), (12.3, 1.42, 9.0), (13.5, 1.35, 7.5)], 0.95, 0.85, side=(0, 0, 1), cap=0.6, step=0.08)               # the skin between the roots of the toes
    behind = sweep([(9.9, 15.0, -5.3), (10.3, 11.5, -5.8), (10.2, 7.6, -6.0), (10.1, 5.2, -5.2)], [0.6, 0.85, 0.85, 0.7]).join(sweep([(5.6, 14.0, -4.9), (5.3, 10.5, -5.3), (5.3, 7.4, -5.5), (5.7, 5.0, -4.6)], [0.6, 0.85, 0.85, 0.7]), k=0.3)      # tendons behind the ankle bones
    front = sweep([(7.8, 17.5, -2.6), (7.95, 13.0, -1.75), (8.3, 9.6, -0.8), (8.7, 7.4, 0.5), (9.2, 5.7, 2.0)], [0.4, 0.95, 1.3, 1.35, 1.0], [0.3, 0.6, 0.85, 0.85, 0.6])                                       # and those in front
    fill = sweep([(7.6, 18.0, -4.6), (7.6, 13.5, -5.4), (7.5, 9.5, -6.2), (7.6, 6.0, -6.4)], [0.8, 1.35, 1.35, 1.5], [0.8, 1.1, 1.25, 1.3])                                              # the fat between the shin and the tendon
    body = shin.join(behind, front, fill, k=1.2).join(cord, k=1.3).join(heel, k=1.8).join(instep, k=1.6).join(inner_ray, k=1.4).join(outer_ray, k=2.2).join(lump((11.0, 3.6, 0.7), (1.5, 1.7, 3.6)), k=1.8).join(lump((10.75, 5.25, 0.6), (1.25, 1.25, 2.4)), k=1.8).join(pads, k=1.3).join(webs, k=0.8).join(inner, k=1.2).join(outer, k=1.0)
    for x, y, z in ((10.5, 7.2, -7.3), (5.2, 7.3, -7.2)): body = body.cut(lump((x + (1.3 if x > 8 else -1.3), y, z), (0.95, 1.9, 0.8)), k=1.2)      # the hollows beside the tendon
    body = body.cut(lump((4.1, -0.75, 0.7), (2.9, 2.1, 4.4), axes=[(1, 0, -0.1), (0, 1, 0), (0.1, 0, 1)]), k=2.0).join(lump((8.9, 1.75, 0.6), (1.7, 1.35, 4.6)), k=1.4)                              # the arch
    knuckles = [lump(vec(head) + (0, 0.65, 0), (0.6, 0.55, 0.8)) for _, head, *_ in METATARSALS[1:]]; body = body.join(*knuckles, k=0.7)
    tendons = [drawn_line([(7.0, -1.5), (6.9, 2.5), (7.0, 6.0), (7.4, 9.4)], (0, 2))] + [drawn_line([(8.2, -0.5), (8.4 + 0.45 * k, 2.6), tuple(vec(METATARSALS[k + 1][1])[[0, 2]]), tuple(vec(TOE_JOINTS[k + 1][0])[[0, 2]] + [0.1, 0.8])], (0, 2)) for k in range(4)]
    valleys = [drawn_line([tuple((vec(METATARSALS[k][0]) + vec(METATARSALS[k + 1][0]))[[0, 2]] / 2 + [0, 1.5]), tuple((vec(METATARSALS[k][1]) + vec(METATARSALS[k + 1][1]))[[0, 2]] / 2 + [0, 0.6])], (0, 2)) for k in range(4)]
    def lift(p):
        up = p[:, 1] > numpy.interp(p[:, 2], [-2, 2, 6, 9], [5.0, 3.6, 2.2, 1.6]); q = p[up]; out = numpy.zeros(len(p)); fade = ramp(q[:, 2], -1.0, 1.0)
        for k, away in enumerate(tendons): out[up] += (0.09 if k == 0 else 0.055) * firm * hump(away(q), 0.2) * fade
        for away in valleys: out[up] -= 0.07 * firm * hump(away(q), 0.38) * fade
        return out
    body = painted(body, lift); toes = toe(1, slim).join(*[toe(n, slim) for n in range(2, 5)], k=0.16)
    return body.join(toe(0, slim), k=0.9).join(toes, k=0.36).keep(half((0, FLOOR, 0), (0, -1, 0)), k=0.35)
