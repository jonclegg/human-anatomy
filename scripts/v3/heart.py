# The heart: four hollow chambers with their walls, the four valves with their cords, the papillary muscles, the vessels on its surface and the great vessels at it.
# Each chamber is first modelled as its cavity; its wall is that cavity grown by the wall's thickness, with the cavity and the ways through the valves taken out.
import numpy
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import cKDTree
from shapes import *

# ---- where things are
APEXWARD = unit((0.55, -0.53, 0.64))                              # the long axis of the left ventricle: left, down and forward
MIDDLE = vec(4.3, 127.35, 2.75)                                   # the middle of the left ventricle
UPWARD = unit(vec(0, 1, 0) - APEXWARD[1] * APEXWARD)              # square to the axis, upward
SEPTAL = numpy.cross(APEXWARD, UPWARD)                            # square to both, toward the right ventricle
def along(t, up=0.0, septal=0.0): return MIDDLE + APEXWARD * t + UPWARD * up + SEPTAL * septal

# the rings of the four valves: middle, the way the blood goes through, radius
MITRAL, MITRAL_WAY, MITRAL_RADIUS = vec(2.8, 128.4, -0.3), unit((0.6, -0.3, 0.72)), 1.6
TRICUSPID, TRICUSPID_WAY, TRICUSPID_RADIUS = vec(-0.85, 127.95, 3.35), unit((0.75, -0.33, 0.55)), 1.75
AORTIC, AORTIC_WAY, AORTIC_RADIUS = vec(1.45, 131.1, 2.3), unit((-0.28, 0.93, 0.2)), 1.1
PULMONARY, PULMONARY_WAY, PULMONARY_RADIUS = vec(2.8, 131.6, 4.85), unit((0.1, 0.9, -0.36)), 1.15

# the great vessels' middle lines, for the vessels that go on from them
ASCENDING_AORTA = [AORTIC, (1.0, 132.7, 2.65), (0.55, 134.5, 2.8), (0.6, 136.1, 2.55)]
AORTA_ARCH = [(0.6, 136.1, 2.55), (0.9, 137.6, 1.8), (1.5, 138.4, 0.4), (2.0, 138.15, -1.35), (2.05, 137.05, -2.8), (2.0, 136.0, -3.45)]   # its last point is where the descending aorta begins
PULMONARY_TRUNK = [PULMONARY, (3.0, 133.2, 4.35), (3.05, 134.25, 3.35), (2.95, 134.7, 2.3)]
RIGHT_PULMONARY_ARTERY = [(1.35, 134.3, 0.2), (-0.4, 134.15, -0.1), (-2.2, 133.75, -0.45), (-3.6, 133.2, -0.85)]
LEFT_PULMONARY_ARTERY = [(3.2, 134.75, 0.2), (4.2, 134.6, -1.1), (5.2, 133.4, -2.7), (6.1, 131.4, -3.3), (7.2, 129.2, -3.5), (8.3, 127.1, -3.4)]
SUPERIOR_VENA_CAVA = [(-1.75, 137.6, 2.05), (-1.8, 136, 1.9), (-1.8, 134.1, 1.75)]
INFERIOR_VENA_CAVA = [(-1.1, 117.1, 1.75), (-1.3, 119.5, 1.8), (-1.45, 122.5, 1.85), (-1.45, 125.0, 1.85)]
LEFT_SUPERIOR_PULMONARY_VEIN = [(4.0, 131.35, -1.0), (5.55, 131.85, -0.8)]           # from the atrium outward
LEFT_INFERIOR_PULMONARY_VEIN = [(3.75, 129.35, -1.9), (5.2, 129.2, -2.3)]
RIGHT_SUPERIOR_PULMONARY_VEIN = [(-1.1, 131.1, -1.1), (-2.7, 131.9, -0.95), (-4.4, 133.1, -0.35)]
RIGHT_INFERIOR_PULMONARY_VEIN = [(-0.85, 129.55, -1.85), (-2.5, 129.35, -2.3)]
# where the three branches of the arch leave it (on its upper side)
BRACHIOCEPHALIC_TRUNK_START, LEFT_COMMON_CAROTID_START, LEFT_SUBCLAVIAN_START = vec(0.95, 138.6, 1.45), vec(1.55, 139.3, 0.3), vec(1.95, 139.2, -0.95)


def beams(shape, amount, size, way, where=None):
    """muscle beams on the inside of a chamber: ridges running along `way`; where(p) 0..1: how strong they are there"""
    way = unit(way)
    def f(p): q = p - 0.8 * (p @ way)[:, None] * way; return shape.f(p) + amount * numpy.abs(noise(q / size, 4)) * (1 if where is None else where(p))
    return Shape(f, shape.lo - 0.05, shape.hi + 0.05)
def before(ring, way, by=0.0): return half(vec(ring) + unit(way) * by, way)            # the side the blood comes from
def beyond(ring, way, by=0.0): return half(vec(ring) + unit(way) * by, -unit(way))     # the side it goes to
def passage(ring, way, radius, back, on): return cone(vec(ring) - unit(way) * back, vec(ring) + unit(way) * on, radius, radius)


# ---- the left ventricle: a thick cone round its cavity. Its base is closed but for the ways through its two valves.
def _left_ventricle():
    chamber = sweep([along(-3.2), along(-1.8), along(0), along(1.5), along(2.8)], [1.95, 2.3, 2.3, 1.9, 1.2], cap=1.0).join(cone(along(-1.6), MITRAL, 1.9, MITRAL_RADIUS - 0.05), k=0.7)
    outlet = sweep([along(-1.4, 1.0, 0.35), along(-2.8, 1.9, 0.5), AORTIC - AORTIC_WAY * 0.2, AORTIC + AORTIC_WAY * 0.5], [1.5, 1.3, AORTIC_RADIUS - 0.05, AORTIC_RADIUS - 0.05])
    def f(p): return chamber.f(p) - spread([0.4, 0.5, 0.9, 0.95, 0.85, 0.75], [-4.2, -3.2, -1.5, 1.5, 3.5, 4.5], (p - MIDDLE) @ APEXWARD)
    outer = Shape(f, chamber.lo - 0.95, chamber.hi + 0.95).keep(beyond(MITRAL, MITRAL_WAY, -0.3), k=0.25).join(outlet.grow(0.4).keep(before(AORTIC, AORTIC_WAY)), k=0.6)
    inside = beams(chamber, 0.13, 0.75, APEXWARD, lambda p: numpy.clip(((p - MIDDLE) @ APEXWARD + 0.6) / 2, 0, 1)).keep(beyond(MITRAL, MITRAL_WAY, 0.05), k=0.3)
    return outer, inside.join(outlet, k=0.6)
LEFT_OUTER, _LEFT_OPEN = _left_ventricle()                                            # the left ventricle's muscle, filled in; its hollow

# ---- the right ventricle: a thin pouch wrapped round the front of the left one, drawn up into the outflow tract
def _right_ventricle():
    body = sweep([TRICUSPID + TRICUSPID_WAY * -0.3, (1.0, 127.25, 4.75), (2.9, 126.35, 5.85), (4.5, 125.7, 6.3), (5.6, 125.35, 6.4)], [1.6, 2.2, 1.9, 1.25, 0.5], [1.6, 2.0, 1.5, 0.9, 0.35], side=(0.25, 0.95, 0.1), cap=0.7)
    body = body.keep(half((2.5, 124.45, 4.5), (0.12, -1, 0.1)), k=1.1)                                                                                           # flat below, where it rests on the diaphragm
    outflow = sweep([(1.8, 127.5, 5.2), (2.35, 129.2, 5.8), (2.75, 130.6, 5.4), PULMONARY, PULMONARY + PULMONARY_WAY * 0.6], [2.0, 1.7, 1.3, PULMONARY_RADIUS, PULMONARY_RADIUS], cap=0.5)
    pouch, floor = body.join(outflow, k=1.0), beyond(TRICUSPID, TRICUSPID_WAY, 0.05)
    outer = pouch.grow(0.36).keep(beyond(TRICUSPID, TRICUSPID_WAY, -0.3), k=0.25).keep(before(PULMONARY, PULMONARY_WAY, 0.3))
    ridged = beams(body, 0.12, 0.7, (0.75, -0.4, 0.5), lambda p: numpy.clip((p[:, 0] + 0.2) / 2, 0, 1)).join(outflow, k=1.0)
    return outer, ridged.keep(floor, k=0.3), pouch.keep(floor, k=0.3)
RIGHT_OUTER, _RIGHT_OPEN, _RIGHT_SMOOTH = _right_ventricle()

# ---- the atria: each a smooth chamber with an ear, lined with muscle beams
def _left_atrium():
    chamber = ellipsoid((1.45, 130.15, -0.8), (2.85, 2.25, 1.75)).join(cone((1.9, 129.6, -0.9), MITRAL + MITRAL_WAY * 0.2, 1.8, MITRAL_RADIUS), k=0.7)
    veins = [cone(vec(points[0]) * 1.25 - vec(points[1]) * 0.25, points[0], 0.62, 0.5) for points in (LEFT_SUPERIOR_PULMONARY_VEIN, LEFT_INFERIOR_PULMONARY_VEIN, RIGHT_SUPERIOR_PULMONARY_VEIN, RIGHT_INFERIOR_PULMONARY_VEIN)]
    ear = sweep([(3.3, 131.2, -0.1), (4.75, 131.95, 0.8), (5.7, 131.95, 2.1), (5.75, 131.7, 3.4), (5.1, 131.4, 4.7)], [0.75, 0.65, 0.95, 0.9, 0.4], [0.7, 0.5, 0.6, 0.5, 0.3], side=(0.2, 1, 0))
    lobes = join(ball((5.9, 132.45, 2.5), 0.45), ball((6.0, 131.0, 2.8), 0.45), ball((5.65, 132.1, 3.8), 0.4), ball((5.8, 130.95, 3.6), 0.35), k=0.2); ear = ear.join(lobes, k=0.35)
    chamber = chamber.join(*veins, k=0.35); return chamber, beams(ear, 0.12, 0.45, (0, 1, 0.3)), chamber.join(ear, k=0.4).grow(0.25)
_LEFT_CHAMBER, _LEFT_EAR, LEFT_ATRIUM_OUTER = _left_atrium()
def _right_atrium():
    chamber = sweep([(-1.8, 135.5, 1.75), (-1.8, 133.8, 1.75), (-1.75, 131.8, 2.15), (-1.75, 129.4, 2.4), (-1.65, 127.2, 2.35), (-1.45, 125.4, 1.9), (-1.45, 123.8, 1.85)], [0.9, 0.95, 1.4, 1.7, 1.55, 1.1, 1.05], [0.9, 0.95, 1.75, 2.3, 2.0, 1.15, 1.05])
    chamber = chamber.join(cone((-1.7, 128.7, 2.3), TRICUSPID + TRICUSPID_WAY * 0.2, 1.75, TRICUSPID_RADIUS), k=0.6)
    ear = sweep([(-1.85, 130.7, 3.4), (-1.3, 131.3, 4.75), (-0.45, 131.75, 5.6), (0.45, 132.1, 6.0)], [1.75, 1.45, 0.95, 0.35], [0.95, 0.75, 0.55, 0.3], side=(0.2, 1, -0.3))
    lobes = join(ball((-1.5, 132.55, 4.5), 0.4), ball((-0.6, 132.6, 5.35), 0.35), ball((-1.55, 130.0, 5.0), 0.4), ball((-0.55, 130.9, 5.75), 0.35), k=0.2); ear = ear.join(lobes, k=0.4)
    comb = lambda p: numpy.clip((p[:, 2] - 1.6) / 1.2, 0, 1) * numpy.clip((133.4 - p[:, 1]) / 0.8, 0, 1) * numpy.clip((p[:, 1] - 126) / 1.0, 0, 1)      # the comb of pectinate muscles: only in front of the terminal crest
    return beams(chamber, 0.13, 0.5, (0.35, -0.2, 0.9), comb), beams(ear, 0.13, 0.5, (0.35, -0.2, 0.9)), chamber.join(ear, k=0.6).grow(0.24)
_RIGHT_CHAMBER, _RIGHT_EAR, RIGHT_ATRIUM_OUTER = _right_atrium()
_RIGHT_ENDS = half((0, 134.35, 0), (0, 1, 0)), half((0, 124.75, 0), (0, -1, 0))                         # where the two venae cavae go on
RIGHT_ATRIUM_OUTER = RIGHT_ATRIUM_OUTER.keep(_RIGHT_ENDS[0]).keep(_RIGHT_ENDS[1])

# ---- the great vessels: tubes with a wall, open at both ends
def hollow(line, radius, wall=0.15, first=None, last=None):
    """(the outside, filled in and cut square at both ends; the way through it). first, last: the way it runs at each end, where it must match its neighbour's"""
    line = [vec(p) for p in line]; first, last = unit(line[1] - line[0] if first is None else first), unit(line[-1] - line[-2] if last is None else last); wide = numpy.atleast_1d(numpy.asarray(radius, float)); wide = numpy.full(len(line), wide[0]) if len(wide) == 1 else wide
    longer = [line[0] - first * 0.8, *line, line[-1] + last * 0.8]; r = numpy.concatenate([wide[:1], wide, wide[-1:]])
    return sweep(longer, r, cap=0.5).keep(half(line[0], -first)).keep(half(line[-1], last)), sweep(longer, r - wall, cap=0.5)
def _aortic_root():
    across = unit(numpy.cross(AORTIC_WAY, (0, 0, 1))); other = numpy.cross(AORTIC_WAY, across); at = lambda turn, out: AORTIC + AORTIC_WAY * 0.75 + out * (across * numpy.cos(turn) + other * numpy.sin(turn))
    return [ellipsoid(at(turn, 0.55), (0.88, 0.88, 0.95), axes=[across, other, AORTIC_WAY]) for turn in AORTIC_TURNS]
def turn_of(way, toward):
    """how far round a ring a direction lies, measured in the ring's own frame"""
    across = unit(numpy.cross(way, (0, 0, 1))); other = numpy.cross(way, across); return numpy.arctan2(vec(toward) @ other, vec(toward) @ across)
AORTIC_TURNS = [turn_of(AORTIC_WAY, (-0.15, 0, 1)) + k * 2 * numpy.pi / 3 for k in range(3)]              # the right coronary sinus in front, the other two behind
PULMONARY_TURNS = [turn_of(PULMONARY_WAY, (0.75, 0, 0.65)) + k * 2 * numpy.pi / 3 for k in range(3)]
_ARCH_BEGINS = (0.13, 0.93, -0.35)
AORTA_OUTER, _AORTA_WAY = hollow(ASCENDING_AORTA, [1.2, 1.3, 1.35, 1.3], last=_ARCH_BEGINS)
AORTA_OUTER = AORTA_OUTER.join(*[s.grow(0.14) for s in _aortic_root()], k=0.25).keep(beyond(AORTIC, AORTIC_WAY)); _AORTA_WAY = _AORTA_WAY.join(*_aortic_root(), k=0.2)
ARCH_OUTER, _ARCH_WAY = hollow(AORTA_ARCH, [1.3, 1.25, 1.2, 1.12, 1.1, 1.1], first=_ARCH_BEGINS)
_TRUNK_ENDS = vec(-0.1, 0.25, -1)
TRUNK_OUTER, _TRUNK_WAY = hollow(PULMONARY_TRUNK, [1.42, 1.3, 1.2, 1.15], last=_TRUNK_ENDS); TRUNK_OUTER = TRUNK_OUTER.keep(beyond(PULMONARY, PULMONARY_WAY, 0.3))

SOLID_VENTRICLES = LEFT_OUTER.join(RIGHT_OUTER, k=1.5)                                 # the outside of both ventricles, with a shallow groove between them
_side = lambda p: LEFT_OUTER.f(p) - numpy.maximum(RIGHT_OUTER.f(p), 0)                 # less than 0 in the left ventricle's muscle and its half of what fills the groove
LEFT_MUSCLE, RIGHT_MUSCLE = (SOLID_VENTRICLES.keep(Shape(f, [-FAR] * 3, [FAR] * 3)) for f in (_side, lambda p: 0.02 - _side(p)))
SOLID_HEART = SOLID_VENTRICLES.join(LEFT_ATRIUM_OUTER, RIGHT_ATRIUM_OUTER, k=0.25)      # the whole heart filled in: for the lungs and the diaphragm to lie against


def lay(points, on, height, between=None, free=0, rounds=10, step=0.12):
    """a line drawn roughly, moved onto a surface to lie this high above it; between: two solids whose groove it is to follow; free: how many of its first points stay where they are"""
    line, share, _ = curve(points, step=step); move = numpy.ones(len(line)) if not free else numpy.clip((share - stations(points)[free - 1]) * 8, 0, 1)
    for _ in range(rounds):
        if between:
            gap = lambda p: between[0].f(p) - between[1].f(p); e = numpy.eye(3) * 0.03; g = numpy.stack([gap(line + e[c]) - gap(line - e[c]) for c in range(3)], 1) / 0.06
            line = line - (move * numpy.clip(gap(line) / numpy.maximum((g * g).sum(1), 0.3), -0.3, 0.3))[:, None] * g
        line = line - (move * numpy.clip(on.f(line) - height, -0.5, 0.5))[:, None] * slope(on, line, 0.05); middle = line.copy(); middle[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:]); line = middle
    return line

# ---- the valves
def _frame(ring, way):
    across = unit(numpy.cross(way, (0, 0, 1))); return vec(ring), across, numpy.cross(way, across), unit(way)
def leaf(rows, thick, step=0.03):
    """a thin skin through rows of points, of one thickness right up to its rounded rim; thick: a list along the rows"""
    grid = numpy.asarray(rows, float); R, C = grid.shape[:2]; n, m = (int(numpy.linalg.norm(numpy.diff(grid, axis=k), axis=2).sum(k).max() / step) + 2 for k in (0, 1)); u, v = numpy.linspace(0, 1, n), numpy.linspace(0, 1, m)
    splines = [RectBivariateSpline(numpy.linspace(0, 1, R), numpy.linspace(0, 1, C), grid[..., c]) for c in range(3)]; get = lambda du, dv: numpy.stack([s(u, v, dx=du, dy=dv) for s in splines], -1).reshape(-1, 3)
    points, normal = get(0, 0), numpy.cross(get(1, 0), get(0, 1)); normal /= numpy.maximum(numpy.linalg.norm(normal, axis=1, keepdims=True), 1e-9); half_thick = numpy.tile(spread(thick, None, v) / 2, n); finder = cKDTree(points)
    def f(p): far, i = finder.query(p); h = numpy.abs(((p - points[i]) * normal[i]).sum(1)); return numpy.hypot(h, numpy.maximum(numpy.sqrt(numpy.maximum(far * far - h * h, 0)) - step * 0.7, 0)) - half_thick[i]
    return Shape(f, points.min(0) - 0.12, points.max(0) + 0.12)
def pocket(ring, way, radius, height, middle):
    """a half-moon cusp, shut: fixed to the artery's wall along a U, its belly hanging back toward the ventricle, its free edge meeting the two others at the middle"""
    c, across, other, up = _frame(ring, way); place = lambda r, turn, h: c + r * (across * numpy.cos(turn) + other * numpy.sin(turn)) + up * h; own = across * numpy.cos(middle) + other * numpy.sin(middle); rows = []
    for u in numpy.linspace(0.015, 0.985, 15):
        side = abs(2 * u - 1); turn = middle + (u - 0.5) * 2 * numpy.pi / 3; edge = middle + (-1 if u < 0.5 else 1) * numpy.pi / 3
        fixed = place(radius, turn, height * side ** 3); free = place(radius * side, edge, height * (0.8 + 0.2 * side)) + own * 0.06
        rows.append([fixed + (free - fixed) * v + (-up * 0.5 + own * 0.14) * height * numpy.sin(numpy.pi * v) * (1 - side * side) for v in numpy.linspace(0, 1, 9)])
    return leaf(rows, [0.11, 0.1, 0.1]).join(ellipsoid(c + up * height * 0.6 + own * 0.1, (0.1, 0.1, 0.1)), k=0.08)      # and the small knot at the middle of its edge

def flap(ring, way, radius, start, end, edge, depth, tips, dome=0.16, cords=9, seed=0, scallops=0.0):
    """a leaflet of a valve between atrium and ventricle, shut: from the ring between two turns (start, end) to its free edge, with cords from the edge and from its underside to the tips of the papillary muscles
    edge(u) -> where the free edge lies in the ring's plane (across, other), as shares of the radius; depth: how far below the ring its middle lies"""
    c, across, other, down = _frame(ring, way); rows = []
    for u in numpy.linspace(0.03, 0.97, 17):
        turn = start + (end - start) * u; side = abs(2 * u - 1); x, y = edge(u); base = c + radius * (across * numpy.cos(turn) + other * numpy.sin(turn)); middling = 1 - side * side
        free = c + radius * (across * x + other * y) + down * (depth * (0.25 + 0.75 * middling) + 0.1 + 0.2 * middling + 0.1 * scallops * numpy.cos(6 * numpy.pi * u)); inward = unit(c - base)
        rows.append([base + (free - base) * v + down * (-dome * radius * numpy.sin(numpy.pi * v ** 0.75) * middling - 0.3 * (1 - v ** 3) * v * 2 * 0.5) + inward * 0.05 * numpy.sin(numpy.pi * v) for v in numpy.linspace(0, 1, 9)])
    skin = leaf(rows, [0.13, 0.11, 0.1]); rows = numpy.asarray(rows); chance = numpy.random.default_rng(seed); lines = []
    for k, u in enumerate(numpy.linspace(0.06, 0.94, cords)):
        row = rows[int(round(u * 16))]; tip = tips[0] if u < 0.5 else tips[1]; tip = vec(tip) + chance.normal(size=3) * 0.05; start_at = row[-1] if k % 3 else row[6]
        middle = (start_at + tip) / 2 + chance.normal(size=3) * 0.03; fork = start_at + 0.3 * (tip - start_at); near = rows[min(16, int(round(u * 16)) + 1)][-1]
        lines.append(tube([start_at, fork, middle, tip], [0.05, 0.05, 0.05, 0.06])); lines.append(cone(near, fork, 0.045, 0.05))       # each cord splits into two before it reaches the leaflet
    return skin.join(*lines, k=0.06)

ANTEROLATERAL_TIP, INFERIOR_TIP = along(-1.15, 0.95, -0.75), along(-1.0, -1.05, 0.55)                       # of the left ventricle's two muscles
RIGHT_ANTERIOR_TIP, RIGHT_INFERIOR_TIP = vec(1.75, 127.1, 5.55), vec(1.25, 126.1, 4.05)
SEPTAL_ROOT = lay([(1.9, 129.0, 4.2), (2.0, 128.8, 4.3)], LEFT_OUTER, 0.0)[0]; RIGHT_SEPTAL_TIP = SEPTAL_ROOT + slope(LEFT_OUTER, SEPTAL_ROOT[None])[0] * 0.6 + vec(-0.45, 0.1, 0)      # it stands on the septum
def mitral_leaflets():
    """the seam between the two is a curve bowed toward the posterior leaflet, from one commissure to the other"""
    front = turn_of(MITRAL_WAY, AORTIC - MITRAL); half_way = numpy.radians(68); a, b = front - half_way, front + half_way; c, across, other, _ = _frame(MITRAL, MITRAL_WAY)
    tips = sorted([ANTEROLATERAL_TIP, INFERIOR_TIP], key=lambda t: numpy.linalg.norm(t - c - MITRAL_RADIUS * (across * numpy.cos(a) + other * numpy.sin(a))))      # the one nearest the first commissure first
    P, Q = (numpy.array([numpy.cos(t), numpy.sin(t)]) for t in (a, b)); back = -numpy.array([numpy.cos(front), numpy.sin(front)])
    def seam(shift): return lambda u: P * 0.95 + (Q - P) * 0.95 * u + back * (0.62 * (1 - (2 * u - 1) ** 2) + shift)
    anterior = flap(MITRAL, MITRAL_WAY, MITRAL_RADIUS + 0.04, a, b, seam(-0.045), 0.35, tips, seed=1, cords=10)
    other_way = seam(0.045); posterior = flap(MITRAL, MITRAL_WAY, MITRAL_RADIUS + 0.04, b, a + 2 * numpy.pi, lambda u: other_way(1 - u), 0.35, tips[::-1], dome=0.1, seed=2, cords=12, scallops=1.0)
    return anterior, posterior
def tricuspid_leaflets():
    """anterior, inferior, septal: three seams from the middle to three commissures"""
    to_front, to_septum = turn_of(TRICUSPID_WAY, (-0.3, 0.6, 1.0)), turn_of(TRICUSPID_WAY, (0.5, 0.9, -1.0)); tips = [RIGHT_ANTERIOR_TIP, RIGHT_SEPTAL_TIP, RIGHT_INFERIOR_TIP]      # the one below each commissure
    sense = numpy.sign(numpy.sin(to_septum - to_front)); corners = [to_front - sense * numpy.radians(78), to_front + sense * numpy.radians(58), to_front + sense * numpy.radians(172)]; out = {}
    for name, k, seed in (('Anterior', 0, 3), ('Septal', 1, 4), ('Inferior', 2, 5)):
        a, b = corners[k], corners[(k + 1) % 3] + (sense * 2 * numpy.pi if k == 2 else 0); m = (a + b) / 2; own = numpy.array([numpy.cos(m), numpy.sin(m)]) * 0.045
        def edge(u, a=a, b=b, own=own): t = a if u < 0.5 else b; return numpy.array([numpy.cos(t), numpy.sin(t)]) * 0.95 * abs(2 * u - 1) + own
        out[name] = flap(TRICUSPID, TRICUSPID_WAY, TRICUSPID_RADIUS + 0.04, a, b, edge, 0.4, [tips[k], tips[(k + 1) % 3]], seed=seed, cords=9)
    return out

def pillar(root, tip, wide, heads=1, lean=(0, 1, 0)):
    """a papillary muscle: a fluted cone standing on the wall, with a tip for the cords"""
    root, tip = vec(root), vec(tip); way = tip - root; lean = vec(lean); out = sweep([root, root + way * 0.35, root + way * 0.72, tip], [wide * 1.35, wide, wide * 0.72, wide * 0.32], fibres=(7, 0.07), cap=0.7)
    for k in range(heads - 1): out = out.join(sweep([root + way * 0.2, root + way * 0.6 + lean * wide * 0.6, tip - way * 0.12 + lean * wide * 0.95], [wide * 0.8, wide * 0.55, wide * 0.25], cap=0.7), k=0.25); lean = -lean
    roots = [cone(root + way * 0.3, root - way * 0.15 + d * wide * 1.9, wide * 0.4, wide * 0.25) for d in (unit(numpy.cross(way, (0.3, 1, 0.2))), -unit(numpy.cross(way, (0.3, 1, 0.2))))]     # beams tying its foot to the wall
    return out.join(*roots, k=0.3)


# ---- the vessels on the heart's surface
def winding(points, amount, seed):
    """the slight snaking of a vessel on a moving organ"""
    line, share, _ = curve(points, count=max(8, 5 * len(points))); chance = numpy.random.default_rng(seed); return line + amount * numpy.sin(share[:, None] * numpy.pi) ** 0.5 * numpy.sin(share[:, None] * chance.uniform(9, 16, 3) + chance.uniform(0, 6, 3))
def vessel(line, radii): return tube(line[::2] if len(line) > 40 else line, radii, at=numpy.linspace(0, 1, len(numpy.atleast_1d(radii))), step=0.08)
def tree(trunk, radii, branches, on, height, seed=0):
    """a vessel laid already (trunk) with branches: (the share of the trunk where each leaves, the points it goes on to, radius, twigs)"""
    out = [vessel(trunk, radii)]; chance = numpy.random.default_rng(seed)
    for k, (share, points, radius, twigs) in enumerate(branches):
        start = trunk[int(share * (len(trunk) - 1))]; line = lay(winding([start, *points], 0.09, seed * 10 + k), on, height); line[0] = start; out.append(vessel(line, [radius, radius * 0.8, max(radius * 0.55, 0.04)]))
        for j in range(twigs):
            i = int(len(line) * (0.35 + 0.45 * (j + 0.5) / twigs)); way = unit(line[min(i + 4, len(line) - 1)] - line[i - 4]); face = slope(on, line[i:i + 1], 0.05)[0]; aside = numpy.cross(face, way) * (1 if (j + k) % 2 else -1); reach = chance.uniform(0.8, 1.3)
            twig = lay([line[i], line[i] + (way * 0.8 + aside * 0.5) * reach * 0.5, line[i] + (way * 0.9 + aside * 0.7) * reach], on, height * 0.8); twig[0] = line[i]; out.append(vessel(twig, [max(radius * 0.62, 0.045), max(radius * 0.42, 0.038)]))
    return join(*out, k=0.05)
def ring_line(ring, way, radius, turns, lift=0.0):
    """points round a valve's ring, by turn in degrees from straight up: more than 0 toward the body's right and the front, less than 0 toward the left and the back"""
    up = unit(vec(0, 1, 0) - way[1] * way); aside = numpy.cross(way, up); return [vec(ring) + radius * (up * numpy.cos(numpy.radians(t)) + aside * numpy.sin(numpy.radians(t))) + way * lift for t in turns]


def add(body):
    organ = lambda name, shape, voxel=0.08, **more: body.add(name, shape, 'organs', 'heart', voxel=voxel, paired=False, **more)
    artery = lambda name, shape, voxel=0.034: body.add(name, shape, 'vessels', 'arteries', voxel=voxel, paired=False)
    vein = lambda name, shape, voxel=0.034: body.add(name, shape, 'vessels', 'veins', voxel=voxel, paired=False)
    ways = [passage(MITRAL, MITRAL_WAY, MITRAL_RADIUS - 0.07, 0.35, 0.6), passage(TRICUSPID, TRICUSPID_WAY, TRICUSPID_RADIUS - 0.07, 0.35, 0.6)]
    arteries = AORTA_OUTER.join(TRUNK_OUTER)

    # the walls
    band = sweep([(2.5, 127.3, 3.95), (2.75, 126.6, 4.9), (3.2, 126.0, 5.9), (3.5, 125.7, 6.9)], [0.45, 0.28, 0.27, 0.45])                           # the moderator band, from the septum to the foot of the anterior papillary muscle
    veins = [cone(vec(p[0]), vec(p[0]) + (vec(p[1]) - vec(p[0])) * 0.5, 0.45, 0.45) for p in (LEFT_SUPERIOR_PULMONARY_VEIN, LEFT_INFERIOR_PULMONARY_VEIN, RIGHT_SUPERIOR_PULMONARY_VEIN, RIGHT_INFERIOR_PULMONARY_VEIN)]
    muscle = [LEFT_OUTER.grow(0.015), RIGHT_OUTER.grow(0.015), arteries.grow(0.03)]
    left = LEFT_MUSCLE.cut(_LEFT_OPEN, ways[0])
    right = RIGHT_MUSCLE.cut(_RIGHT_OPEN, ways[1]).join(band.keep(_RIGHT_SMOOTH.grow(0.1)), k=0.25).cut(LEFT_OUTER.grow(0.02), AORTA_OUTER.grow(0.02))
    way = unit((3.2, 0.3, -3.15)); steps = vec(-1.75, 129.45, 2.4) + numpy.linspace(0, 4, 200)[:, None] * way; pit = steps[numpy.argmax(_RIGHT_CHAMBER.f(steps) > 0)]; flat = numpy.cross((0, 1, 0), way)      # the oval fossa in the wall between the atria, and the rim round it
    fossa = ellipsoid(pit, (0.72, 0.95, 0.17), axes=[flat, (0, 1, 0), way]); rim = sweep([pit - way * 0.02 + unit(flat) * 0.82 * numpy.cos(t) + vec(0, 1.05, 0) * numpy.sin(t) for t in numpy.linspace(-0.6, numpy.pi + 0.6, 9)], [0.05, 0.12, 0.13, 0.13, 0.05])
    left_atrium = LEFT_ATRIUM_OUTER.cut(_LEFT_CHAMBER.join(_LEFT_EAR, k=0.4), ways[0], *veins).cut(*muscle)
    right_atrium = RIGHT_ATRIUM_OUTER.cut(_RIGHT_CHAMBER.join(_RIGHT_EAR, k=0.6), ways[1]).join(rim, k=0.12).cut(fossa, k=0.06).cut(LEFT_ATRIUM_OUTER, *muscle)
    organ('Wall of left ventricle', left, smooth=4); organ('Wall of right ventricle', right, smooth=4); organ('Wall of left atrium', left_atrium, 0.07, smooth=4); organ('Wall of right atrium', right_atrium, 0.07, smooth=4)

    # the papillary muscles, standing on the walls
    inside_left, inside_right = _LEFT_OPEN.grow(0.05), _RIGHT_OPEN.grow(0.05).cut(LEFT_OUTER.grow(-0.05))
    pillars = {
        'Anterolateral head of lateral papillary muscle of left ventricle': pillar(along(1.7, 1.45, -1.2), ANTEROLATERAL_TIP, 0.55, 2, UPWARD - SEPTAL).keep(inside_left),
        'Inferior papillary muscle of left ventricle': pillar(along(1.7, -1.6, 0.85), INFERIOR_TIP, 0.58, 3, SEPTAL + UPWARD * 0.6).keep(inside_left),
        'Anterior papillary muscle of right ventricle': pillar((3.55, 125.6, 7.0), RIGHT_ANTERIOR_TIP, 0.45, 2, (0, 1, 0)).keep(inside_right),
        'Inferior papillary muscle of right ventricle': pillar((2.6, 124.75, 4.8), RIGHT_INFERIOR_TIP, 0.36, 2, (0, 0, 1)).keep(inside_right),
        'Septal papillary muscle of right ventricle': pillar(SEPTAL_ROOT - slope(LEFT_OUTER, SEPTAL_ROOT[None])[0] * 0.1, RIGHT_SEPTAL_TIP, 0.22).keep(inside_right)}
    for name, shape in pillars.items(): organ(name, shape, 0.05)

    # the valves
    anterior, posterior = mitral_leaflets(); organ('Anterior leaflet of mitral valve', anterior, 0.035); organ('Posterior leaflet of mitral valve', posterior, 0.035)
    flaps = tricuspid_leaflets()
    for name, shape in flaps.items(): organ(f'{name} leaflet of tricuspid valve', shape, 0.035)
    for name, turn in zip(('Right coronary', 'Left coronary', 'Non-coronary'), AORTIC_TURNS): organ(f'{name} cusp of aortic valve', pocket(AORTIC, AORTIC_WAY, AORTIC_RADIUS + 0.04, 1.35, turn), 0.035)
    for name, turn in zip(('Anterior', 'Left', 'Right'), PULMONARY_TURNS): organ(f'{name} cusp of pulmonary valve', pocket(PULMONARY, PULMONARY_WAY, PULMONARY_RADIUS + 0.02, 1.35, turn), 0.035)

    # the cavities: casts of the chambers, just clear of the walls and of what stands in them
    left_leaves, right_leaves = beyond(MITRAL, MITRAL_WAY, 0.75), beyond(TRICUSPID, TRICUSPID_WAY, 0.8)
    outlet = cone(along(-1.4, 1.0, 0.35), AORTIC, 1.5, 1.0).join(cone(along(-2.8, 1.9, 0.5), AORTIC, 1.2, 1.0), k=0.3)
    organ('Cavity of left ventricle', _LEFT_OPEN.keep(left_leaves.join(outlet), k=0.2).keep(before(AORTIC, AORTIC_WAY, -0.05)).grow(-0.04).cut(*[s.grow(0.02) for n, s in pillars.items() if 'left' in n]))
    organ('Cavity of right ventricle', _RIGHT_OPEN.keep(right_leaves, k=0.3).keep(before(PULMONARY, PULMONARY_WAY, -0.05)).cut(LEFT_OUTER).grow(-0.04).cut(band.grow(0.02), *[s.grow(0.02) for n, s in pillars.items() if 'right' in n]))
    organ('Cavity of left atrium', _LEFT_CHAMBER.keep(before(MITRAL, MITRAL_WAY, -0.1)).join(_LEFT_EAR, k=0.4).cut(LEFT_OUTER, RIGHT_OUTER, arteries.grow(0.2)).grow(-0.04))
    organ('Cavity of right atrium', _RIGHT_CHAMBER.keep(before(TRICUSPID, TRICUSPID_WAY, -0.1)).join(_RIGHT_EAR, k=0.6).keep(_RIGHT_ENDS[0]).keep(_RIGHT_ENDS[1]).cut(rim, LEFT_ATRIUM_OUTER, LEFT_OUTER, RIGHT_OUTER, arteries.grow(0.2)).grow(-0.04))

    # the great vessels
    artery('Ascending aorta', AORTA_OUTER.cut(_AORTA_WAY), 0.06); artery('Arch of aorta', ARCH_OUTER.cut(_ARCH_WAY), 0.06); artery('Pulmonary trunk', TRUNK_OUTER.cut(_TRUNK_WAY).cut(AORTA_OUTER.grow(0.03)), 0.06)
    left_begins, right_begins = unit(vec(LEFT_PULMONARY_ARTERY[1]) - LEFT_PULMONARY_ARTERY[0]), unit(vec(RIGHT_PULMONARY_ARTERY[1]) - RIGHT_PULMONARY_ARTERY[0]); fork = [], []
    for line, radii in (([PULMONARY_TRUNK[-1], (2.9, 134.8, 1.4), (2.8, 134.75, 0.7)], [1.15, 1.12, 1.08]), ([(2.8, 134.78, 0.9), LEFT_PULMONARY_ARTERY[0] + left_begins * 0.5], [1.05, 1.0]), ([(2.8, 134.7, 0.7), (2.1, 134.5, 0.4), RIGHT_PULMONARY_ARTERY[0] + right_begins * 0.5], [1.05, 1.0, 0.92])):
        for side, less in zip(fork, (0, 0.15)): side.append(sweep(line, numpy.array(radii) - less, cap=0.9))
    ends = [half(PULMONARY_TRUNK[-1], -_TRUNK_ENDS), half(LEFT_PULMONARY_ARTERY[0], left_begins), half(RIGHT_PULMONARY_ARTERY[0], right_begins)]
    artery('Bifurcation of pulmonary trunk', join(*fork[0], k=0.35).cut(join(*fork[1], k=0.25).join(cone(vec(PULMONARY_TRUNK[-1]) - _TRUNK_ENDS, PULMONARY_TRUNK[-1], 1.0, 1.0))).keep(ends[0]).keep(ends[1]).keep(ends[2]), 0.06)
    for name, line, radii in (('Left pulmonary artery', LEFT_PULMONARY_ARTERY, [1.0, 0.98, 0.9, 0.78, 0.62, 0.45]), ('Right pulmonary artery', RIGHT_PULMONARY_ARTERY, [0.92, 0.9, 0.86, 0.8])): outer, way = hollow(line, radii); artery(name, outer.cut(way), 0.06)
    for name, line, radii in (('Superior vena cava', SUPERIOR_VENA_CAVA, [0.95, 0.98, 1.0]), ('Thoracic part of inferior vena cava', INFERIOR_VENA_CAVA, [1.12, 1.15, 1.18, 1.2]),
                              ('Left superior pulmonary vein', LEFT_SUPERIOR_PULMONARY_VEIN, [0.6, 0.52]), ('Left inferior pulmonary vein', LEFT_INFERIOR_PULMONARY_VEIN, [0.6, 0.52]), ('Right superior pulmonary vein', RIGHT_SUPERIOR_PULMONARY_VEIN, [0.6, 0.55, 0.5]), ('Right inferior pulmonary vein', RIGHT_INFERIOR_PULMONARY_VEIN, [0.6, 0.52])):
        outer, way = hollow(line, radii); vein(name, outer.cut(way), 0.06)

    # the coronary arteries, in the grooves between the chambers
    on, low = SOLID_VENTRICLES, 0.1; ventricles, left_groove, right_groove = (LEFT_OUTER, RIGHT_OUTER), (LEFT_ATRIUM_OUTER, LEFT_OUTER), (RIGHT_ATRIUM_OUTER, RIGHT_OUTER)
    right_ring = ring_line(TRICUSPID, TRICUSPID_WAY, 2.15, [25, 60, 95, 130, 160, 185], 0.1)
    right_line = lay([(1.3, 132.1, 3.6), (0.85, 132.15, 4.35), *right_ring[1:], (1.2, 125.4, 1.6), (2.6, 124.4, 3.0), (3.9, 123.9, 4.4), (5.1, 123.9, 5.6)], on, low, free=2)
    artery('Right coronary artery', tree(right_line, [0.2, 0.19, 0.17, 0.15, 0.11, 0.07], [
        (0.09, [(1.6, 131.0, 6.2), (2.6, 130.6, 6.9)], 0.08, 1), (0.2, [(0.6, 129.2, 6.6), (2.0, 128.6, 7.3)], 0.08, 2), (0.42, [(0.2, 125.2, 5.2), (2.0, 124.5, 6.6), (4.0, 124.4, 7.4)], 0.11, 3), (0.55, [(-0.2, 124.8, 3.8), (1.2, 124.0, 4.8)], 0.07, 1)], on, low, 1))
    crux = right_line[int(0.68 * len(right_line))]
    artery('Inferolateral branch of right coronary artery', tree(lay([crux, (2.6, 125.0, 0.9), (4.2, 124.7, 1.1), (5.6, 124.6, 2.2)], on, low), [0.12, 0.1, 0.07], [(0.45, [(4.0, 124.0, 2.6), (5.0, 123.7, 3.6)], 0.06, 1), (0.7, [(6.0, 125.2, 1.6), (7.1, 125.5, 2.6)], 0.06, 1)], on, low, 2))
    split = vec(3.85, 132.0, 2.85); artery('Trunk of left coronary artery', tube([(2.35, 132.1, 1.95), (3.0, 132.35, 2.2), split], [0.24, 0.23, 0.22]))
    front = lay([split, (4.3, 131.3, 3.9), (4.7, 130.0, 5.3), (5.2, 128.4, 6.4), (5.7, 126.8, 6.9), (6.2, 125.3, 6.7), (6.4, 124.4, 5.9)], on, low, between=ventricles, free=1)
    artery('Anterior interventricular branch of left coronary artery', tree(front, [0.19, 0.17, 0.14, 0.1, 0.06], [
        (0.22, [(6.0, 130.1, 4.4), (7.2, 128.6, 4.7), (7.7, 127.0, 5.2)], 0.1, 3), (0.45, [(6.6, 128.0, 5.9), (7.4, 126.5, 5.9)], 0.085, 2), (0.65, [(6.9, 126.3, 6.4), (7.2, 125.3, 5.8)], 0.07, 1), (0.35, [(4.0, 128.9, 7.0), (3.3, 128.3, 7.4)], 0.06, 1), (0.6, [(4.7, 126.6, 7.6), (4.0, 126.0, 7.7)], 0.055, 0)], on, low, 3))
    points = [front[int(s * (len(front) - 1))] for s in (0.28, 0.4, 0.52, 0.64)]
    artery('Septal branches of anterior interventricular branch', join(*[vessel(lay([p, p + vec(-0.5, -0.2, -0.45), p + vec(-1.3, -0.5, -1.1), p + vec(-1.9, -0.9, -1.8)], LEFT_OUTER, -0.4, free=1), [0.08, 0.07, 0.05]) for p in points], tube(front[int(0.27 * len(front)):int(0.65 * len(front))], 0.06), k=0.04))
    side = ring_line(MITRAL, MITRAL_WAY, 2.25, [-20, -45, -75, -105, -135], 0.35)
    around = lay([split, (4.6, 131.2, 2.4), *side[1:]], on, low, free=1)
    artery('Circumflex branch of left coronary artery', tree(around, [0.18, 0.16, 0.13, 0.08], [(0.35, [(6.6, 129.6, 2.6), (7.7, 128.2, 3.4), (8.0, 126.8, 4.4)], 0.1, 2), (0.65, [(6.6, 127.9, 0.5), (7.5, 126.5, 1.8), (7.5, 125.4, 3.2)], 0.09, 2)], on, low, 4))

    # the cardiac veins, beside them, gathering into the coronary sinus at the back
    up_front = lay([(6.7, 124.7, 6.2), (6.2, 126.6, 6.8), (5.65, 128.4, 6.3), (5.2, 130.0, 5.2), (5.1, 130.8, 3.6), *[p + MITRAL_WAY * -0.12 for p in ring_line(MITRAL, MITRAL_WAY, 2.45, [-45, -75, -100], 0.2)]], on, 0.13)
    vein('Great cardiac vein', tree(up_front, [0.07, 0.12, 0.17, 0.2, 0.22], [(0.18, [(7.0, 126.2, 5.9)], 0.07, 1), (0.4, [(6.6, 128.9, 5.0), (7.4, 127.6, 5.0)], 0.07, 1)], on, 0.13, 5))
    end = up_front[-1]; sinus = lay([end, *ring_line(MITRAL, MITRAL_WAY, 2.4, [-125, -150, -175], 0.0), (0.4, 126.6, 0.9), (-0.4, 126.6, 1.2)], SOLID_HEART, 0.12); vein('Coronary sinus', vessel(sinus, [0.24, 0.3, 0.36, 0.38]))
    vein('Middle cardiac vein', tree(lay([sinus[int(0.88 * len(sinus))], (1.7, 125.0, 1.9), (3.0, 124.2, 3.2), (4.3, 123.8, 4.5), (5.5, 124.0, 5.7)], on, 0.12), [0.17, 0.15, 0.11, 0.06], [(0.4, [(3.9, 124.2, 2.5), (5.0, 123.8, 3.4)], 0.07, 1), (0.6, [(3.2, 124.0, 5.0), (4.0, 124.0, 6.2)], 0.06, 1)], on, 0.12, 6))
    organ('Posterior vein of left ventricle', tree(lay([sinus[int(0.55 * len(sinus))], (3.6, 125.3, 0.7), (5.2, 124.6, 1.8), (6.6, 124.6, 3.4)], on, 0.12), [0.15, 0.12, 0.06], [(0.4, [(5.4, 125.2, 0.9), (6.6, 125.3, 1.9)], 0.07, 1)], on, 0.12, 7), 0.05)
    organ('Inferior vein of left ventricle', tree(lay([sinus[int(0.12 * len(sinus))], (6.0, 126.9, -0.1), (7.1, 126.0, 1.6), (7.7, 125.7, 3.4)], on, 0.12), [0.14, 0.11, 0.06], [(0.45, [(7.4, 127.0, 1.5), (8.0, 126.9, 2.8)], 0.07, 1)], on, 0.12, 8), 0.05)
