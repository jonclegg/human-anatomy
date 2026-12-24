# The muscles of the trunk: chest, back, belly wall, breathing muscles, the floor of the pelvis, the muscles of the hip that lie on the pelvis, and the bursae among them.
# The sheets that wrap the trunk (intercostals, obliques, serratus anterior...) are drawn on one unrolled surface, WALL: the outer face of the ribs, carried on
# down the belly as the face between the outer and the inner oblique. A place on it is an angle round the trunk (0 in front, 90 the left side, 180 behind),
# a height, and a depth (above 0 outward), so that layers keep their order and lie on each other.
# Exported for later modules: WALL (radius at angle and height), wall_point, INGUINAL (the ligament's line), PSOAS, ARCH (tendinous arch of the levator ani), LATISSIMUS_END.
import functools
import numpy
from matplotlib.path import Path
from scipy.interpolate import CubicSpline, PchipInterpolator, RBFInterpolator, RectBivariateSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from shapes import *
import chest, heart
from trunkbones import CARTILAGES, CREST, DISCS, HIPBONE, RIBS, STERNUM, VERTEBRAE, ORDER
from armbones import SCAPULA

BONE = {n: f'Left {ORDER[n - 1].lower()} rib' for n in range(1, 13)}

# ---- the unrolled wall
MIDDLE = PchipInterpolator([80, 95, 110, 125, 135, 146], [-1.0, -0.5, 0.8, 0.8, -0.2, -2.2])      # z of the line the angles are measured round
def angle_of(x, y, z): return numpy.degrees(numpy.arctan2(x, numpy.asarray(z, float) - MIDDLE(y)))
# the belly below the ribs, and the small of the back: height: (x, z) round from the front to the back
BELLY = {120: [(0, 10.6), (2.5, 10.8)], 116: [(0, 10.45), (3.5, 10.6)], 112: [(0, 10.2), (3.5, 10.2), (7, 9.5)], 108: [(0, 9.7), (3.5, 9.65), (7, 9.0), (9.5, 7.6), (11.4, 5.4), (8.8, -5.9), (6.5, -7.9), (3, -8.3), (0, -7.6)],
         104: [(0, 9.1), (3.5, 9.05), (7, 8.2), (9.4, 6.6), (10.9, 4.1), (11.5, 1), (11.1, -2), (9.3, -4.6), (7.0, -6.8), (3.5, -7.7), (0, -7.0)], 100: [(0, 8.75), (3.5, 8.65), (7, 7.8), (9.7, 6.4), (11.5, 4.3), (12.1, 2.0), (11.7, -0.3), (8.0, -4.8), (5.8, -7.3), (3, -7.8), (0, -7.1)],
         97.7: [(12.7, 2.3)], 96: [(0, 8.2), (3.5, 8.05), (7, 7.3), (10, 6.1), (12.4, 4.2), (4.6, -8.6), (2.5, -8.3), (0, -7.8)], 92: [(0, 7.3), (3.5, 7.0), (6.5, 6.2), (9.5, 5.1)], 89: [(0, 6.4), (3, 6.2), (6, 5.3)], 86: [(0, 5.55), (2.5, 5.4)], 84.5: [(0, 5.0), (1.5, 5.0)]}
def _wall():
    places = [(x, y, z) for y, row in BELLY.items() for x, z in row]
    push = lambda line, by: places.extend(tuple(p + by * unit((p[0], 0, p[2] - MIDDLE(p[1])))) for p in curve(line, count=36)[0] if p[0] > 3.3 or p[2] > 0)
    for n in range(1, 13): push(RIBS[n], {1: 0.85, 2: 0.62}.get(n, 0.33 if n < 11 else 0.28))
    for n in range(1, 11): push(CARTILAGES[n], 0.36)
    a, f = STERNUM['angle'], STERNUM['foot']; places += [tuple(a + (f - a) * t + vec(x, 0, 0.5 - 0.06 * x)) for t in (0, 0.33, 0.67, 1) for x in (0, 1.4)] + [(0, 138, 6.2), (0, 139.6, 4.9), (1.5, 138, 6.0)]
    places += [(0.01, v.spine[1], v.spine[2]) for v in VERTEBRAE.values() if v.kind == 'T']; q = numpy.array(places); t = angle_of(*q.T); r = numpy.hypot(q[:, 0], q[:, 2] - MIDDLE(q[:, 1]))
    front, back = t < 25, t > 155; t = numpy.r_[t, -t[front], 360 - t[back]]; y = numpy.r_[q[:, 1], q[front, 1], q[back, 1]]; r = numpy.r_[r, r[front], r[back]]
    known = RBFInterpolator(numpy.stack([t * 0.2, y], 1), r, smoothing=1.2, neighbors=90); at, ay = numpy.arange(-24, 205, 2.0), numpy.arange(80, 147.1, 0.5); T, Y = numpy.meshgrid(at, ay, indexing='ij')
    return RectBivariateSpline(at, ay, known(numpy.stack([T.ravel() * 0.2, Y.ravel()], 1)).reshape(T.shape), s=0)
WALL = _wall()
def wall_point(angle, y, depth=0.0):
    """the point at this angle, height and depth of the wall"""
    e = 0.5; r = WALL.ev(angle, y); lean = (WALL.ev(angle, y + e) - WALL.ev(angle, y - e)) / (2 * e); turn = numpy.radians(angle); out = vec(numpy.sin(turn), 0, numpy.cos(turn)); n = unit(out - vec(0, lean, 0)); return vec(0, y, MIDDLE(y)) + r * out + depth * n
def front(x, y):
    """(angle, height) of the place in front at this distance from the midline"""
    t = numpy.linspace(-10, 100, 1200); r = WALL.ev(t, numpy.full(len(t), float(y))) * numpy.sin(numpy.radians(t)); return t[numpy.argmax(r >= x)], y
def on_rib(n, z, below=0.0):
    """(angle, height) of the place on a rib (or its cartilage) this far forward on the side"""
    line = curve(RIBS[n], count=300)[0]; line = line[100:] if n < 11 else line[60:]
    if n < 11: line = numpy.vstack([line, curve(CARTILAGES[n], count=100)[0]])
    p = line[numpy.abs(line[:, 2] - z).argmin()]; return float(angle_of(*p)), p[1] - below
def flow(points, count=12):
    """a smooth line through (angle, height) places"""
    p = numpy.asarray(points, float); t = numpy.r_[0, numpy.cumsum(numpy.linalg.norm(numpy.diff(p, axis=0) * [0.2, 1], axis=1) ** 0.5)]; return [tuple(q) for q in CubicSpline(t, p, bc_type='natural')(numpy.linspace(0, t[-1], count * len(p)))]

@functools.lru_cache(None)
def fringe(seed):
    """the uneven line where a sheet's fibres end, 160 cm of it, one sample each 0.02 cm: tongue after tongue, each of its own width, length and point, on a slow wander"""
    draw = numpy.random.default_rng(1000 + seed); line = []; many = 0
    while many < 8000:
        wide = float(numpy.clip(numpy.exp(draw.normal(-0.9, 0.7)), 0.12, 1.9)); long = float(numpy.clip(numpy.exp(draw.normal(-0.45, 0.7)), 0.08, 2.6)) * (0.6 + 0.5 * min(wide / 0.35, 1.0)); tip = draw.uniform(0.2, 0.8); n = int(wide / 0.02)
        t = (numpy.arange(n) + 0.5) / n; line.append(long * numpy.where(t < tip, t / tip, (1 - t) / (1 - tip)) ** draw.choice([0.45, 0.7, 1.0, 1.7]) + draw.uniform(-0.12, 0.12)); many += n
    line = numpy.concatenate(line)[:8000]; knots = numpy.arange(0, 8001, 160); return line + CubicSpline(knots, draw.normal(0, 0.42, len(knots)))(numpy.arange(8000)) - line.mean()
def ragged(along, size=0.5, seed=0): return size * numpy.interp((numpy.asarray(along) + 80) % 160, numpy.arange(8000) * 0.02, fringe(seed))          # how far the muscle runs on into its tendon, at this place (cm) across the fibres
def bundles(phase, along=0.0):
    """0 on a bundle of fibres, 1 in the groove between two: two unequal waves that drift along the way, so that no two bundles are alike"""
    p = phase + 0.16 * numpy.sin(along * 1.1 + phase * 0.9); return (0.5 + 0.3 * numpy.cos(2 * numpy.pi * p) + 0.2 * numpy.cos(2 * numpy.pi * 1.73 * p + 1.3 + 0.5 * numpy.sin(along * 0.7))) * (0.65 + 0.35 * numpy.sin(1.31 * phase + 0.8 * along))
def muscle_sheet(rows, thick, tendon=None, fibres=None, edge=None, spacing=0.12):
    """A sheet of muscle through rows of points side by side, each from origin to insertion (as shapes.sheet), with a rounded rim, uneven bundles that fade out
    in the tendon, and a jagged line where muscle turns to tendon. thick: a number, a list along the rows, or a grid (rows x along); tendon: shares of the length, a number or one a row"""
    grid = numpy.asarray(rows, float); R, C = grid.shape[:2]; long = numpy.linalg.norm(numpy.diff(grid, axis=1), axis=2).sum(1).max(), numpy.linalg.norm(numpy.diff(grid, axis=0), axis=2).sum(0).max()
    n, m = (int(numpy.clip(v / spacing, 20, 330)) for v in long); line = lambda g, count: numpy.stack([curve(r, count=count)[0] for r in g]); fine = line(line(grid, n).transpose(1, 0, 2), m).transpose(1, 0, 2); u, v = numpy.linspace(0, 1, n), numpy.linspace(0, 1, m)
    t = numpy.asarray(thick, float); full = numpy.broadcast_to(t if t.ndim != 1 else t[None, :], (R, t.shape[-1] if t.ndim else 1)); full = numpy.stack([spread(row, None, u) for row in full]); full = numpy.stack([spread(full[:, c], None, v) for c in range(n)], 1)
    du, dv = numpy.gradient(fine, axis=1), numpy.gradient(fine, axis=0); normal = numpy.cross(du, dv); normal /= numpy.maximum(numpy.linalg.norm(normal, axis=2, keepdims=True), 1e-9); gap_u, gap_v = numpy.linalg.norm(du, axis=2), numpy.linalg.norm(dv, axis=2)
    ahead = du / numpy.maximum(gap_u, 1e-9)[..., None]; beside = numpy.cross(normal, ahead); U, W = numpy.meshgrid(u, v); far = numpy.cumsum(gap_u, 1); aside = numpy.cumsum(gap_v, 0)
    rim = numpy.minimum(numpy.minimum(aside, aside[-1:] - aside + gap_v), numpy.minimum(far, far[:, -1:] - far + gap_u)); reach = edge if edge is not None else 0.6; half_ = numpy.maximum(full / 2 * numpy.sqrt(numpy.clip(0.14 + rim / reach, 0.14, 1)), 0.075)
    mark = numpy.zeros(U.shape, bool)
    if tendon:
        a, b = (numpy.interp(W, numpy.linspace(0, 1, numpy.size(e)), numpy.atleast_1d(e)) if numpy.size(e) > 1 else numpy.full(U.shape, float(numpy.max(e))) for e in tendon); seed = int(abs(grid).sum() * 10) % 997
        wide = lambda share: aside[-1, numpy.clip((share * n).astype(int), 0, n - 1)].mean(); size = lambda share: numpy.minimum(0.5, 0.45 * share.max() * long[0]) / long[0]
        mark = (a > 0) & (U < a - ragged(W * wide(a), size(a), seed)) | (b > 0) & (U > 1 - b + ragged(W * wide(1 - b), size(b), seed + 1))
    if fibres: half_ = half_ - numpy.minimum(fibres[1], 0.3 * half_) * bundles(W * fibres[0], far) * numpy.where(mark, 0.35, 1) * numpy.clip(rim / 0.5, 0, 1)
    pts, nor, fore, side, h_, gu, gv, tone_ = fine.reshape(-1, 3), normal.reshape(-1, 3), ahead.reshape(-1, 3), beside.reshape(-1, 3), half_.ravel(), gap_u.ravel() * 0.6, gap_v.ravel() * 0.6, mark.ravel(); tree = cKDTree(pts)
    def f(p):
        i = tree.query(p)[1]; d = p - pts[i]; a = numpy.maximum(numpy.abs((d * fore[i]).sum(1)) - gu[i], 0); b = numpy.maximum(numpy.abs((d * side[i]).sum(1)) - gv[i], 0); return numpy.sqrt((d * nor[i]).sum(1) ** 2 + a * a + b * b) - h_[i]
    big = half_.max() + 0.12; return Shape(f, pts.min(0) - big, pts.max(0) + big, (lambda p: tone_[tree.query(p)[1]]) if tendon else None)
def gather(shapes_, reach=0.5):
    """many small separate slips as one shape, each asked only near itself"""
    def f(p):
        out = numpy.full(len(p), numpy.inf)
        for s in shapes_:
            away = outside(p, s.lo, s.hi); near = away <= reach; d = away
            if near.any(): own = s.f(p[near]); d = away.copy(); d[near] = numpy.where(away[near] > 0, numpy.maximum(own, away[near]), own)
            out = numpy.minimum(out, d)
        return out
    def tone(p):
        best, out = numpy.full(len(p), numpy.inf), numpy.zeros(len(p), bool)
        for s in shapes_:
            near = numpy.flatnonzero(outside(p, s.lo, s.hi) <= 0.1)
            if len(near) and s.tone: d = s.f(p[near]); own = near[d < best[near]]; out[own] = s.tone(p[own]); best[near] = numpy.minimum(best[near], d)
        return out
    return Shape(f, numpy.min([s.lo for s in shapes_], 0), numpy.max([s.hi for s in shapes_], 0), tone)

def layer(outlines, inner, thick, grain=None, tendon=None, taper=0.6, step=0.09):
    """A sheet lying on the wall. outlines: closed lines of (angle, height); inner: the depth of its inner face, thick: its thickness, each a number or a function (x, y, angle)
    grain: (function (angle in cm, y) whose whole numbers run along the fibres, depth of the grooves); tendon: function (x, y, angle) -> True where it is tendon"""
    every = numpy.vstack([numpy.asarray(o, float) for o in outlines]) * [0.2, 1]; lo, hi = every.min(0) - 0.8, every.max(0) + 0.8; size = numpy.ceil((hi - lo) / step).astype(int) + 1
    A, Y = numpy.meshgrid(lo[0] + step * numpy.arange(size[0]), lo[1] + step * numpy.arange(size[1]), indexing='ij'); at = numpy.stack([A.ravel(), Y.ravel()], 1); edge = numpy.full(len(at), 9.0)
    for o in outlines:
        o = numpy.asarray(o, float) * [0.2, 1]; closed = numpy.vstack([o, o[:1]]); long = numpy.r_[0, numpy.cumsum(numpy.linalg.norm(numpy.diff(closed, axis=0), axis=1))]; s = numpy.linspace(0, long[-1], int(long[-1] / 0.04) + 4)
        dense = numpy.stack([numpy.interp(s, long, closed[:, c]) for c in (0, 1)], 1); d = cKDTree(dense).query(at)[0]; edge = numpy.minimum(edge, numpy.where(Path(closed).contains_points(at), -d, d))
    angle, y = at[:, 0] / 0.2, at[:, 1]; radius = WALL.ev(angle, y); x = radius * numpy.sin(numpy.radians(angle)); ask = lambda v: v(x, y, angle) if callable(v) else numpy.full(len(x), float(v)); e = 0.3
    half_ = numpy.maximum(ask(thick), 0.02) / 2 * numpy.sqrt(numpy.clip(0.3 - 0.7 * edge / taper, 0.1, 1)); depth = ask(inner) + half_
    lean = numpy.sqrt(1 + ((WALL.ev(angle, y + e) - WALL.ev(angle, y - e)) / (2 * e)) ** 2 + ((WALL.ev(angle + 1.5, y) - WALL.ev(angle - 1.5, y)) / (numpy.radians(3) * radius)) ** 2)
    mark = tendon(x, y, angle).astype(float) if tendon else 0 * x; groove = numpy.minimum(grain[1], 0.6 * half_) * bundles(grain[0](at[:, 0], y), 0.5 * y + 0.4 * at[:, 0]) * (1 - 0.6 * mark) * numpy.clip(-edge / 0.4, 0, 1) if grain else 0 * x
    tables = [t.reshape(size).astype(numpy.float32) for t in (edge, depth, half_, radius, lean, groove, mark)]
    def place(p):
        z = p[:, 2] - MIDDLE(numpy.clip(p[:, 1], 80, 146)); return numpy.stack([(numpy.degrees(numpy.arctan2(p[:, 0], z)) * 0.2 - lo[0]) / step, (p[:, 1] - lo[1]) / step]), numpy.hypot(p[:, 0], z)
    def f(p):
        q, r = place(p); read = lambda t: map_coordinates(t, q, order=1, mode='nearest'); rim, m, h, R, s = [read(t) for t in tables[:5]]; off = numpy.maximum(numpy.maximum(-q, q - (size - 1)[:, None]), 0); rim = rim + step * numpy.hypot(*off)
        d = (r - R) / s - m
        if grain: d = numpy.where(d > 0, d + read(tables[5]), d)
        b = numpy.abs(d) - h; c = rim + h * 0.9; b = b + h * 0.9; return numpy.hypot(numpy.maximum(b, 0), numpy.maximum(c, 0)) + numpy.minimum(numpy.maximum(b, c), 0) - h * 0.9
    turn = numpy.radians(angle); own = edge < 0.15; big = 0.3 + (half_[own] + numpy.abs(depth[own])).max(); skin = numpy.stack([x, y, MIDDLE(y) + radius * numpy.cos(turn)], 1)[own]
    tone = (lambda p: map_coordinates(tables[6], place(p)[0], order=0, mode='nearest') > 0.5) if tendon else None
    return Shape(f, skin.min(0) - big, skin.max(0) + big, tone)
def smoothstep(v, a, b): t = numpy.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---- the belly wall: rectus in front, then three layers round the waist
RECTUS_OUT = PchipInterpolator([84.5, 87, 90, 94, 100, 107, 115, 121, 124, 126.5], [2.1, 3.0, 4.2, 5.6, 6.7, 7.3, 7.7, 7.9, 8.2, 8.4])      # x of its outer edge
RECTUS_THICK = PchipInterpolator([84.5, 88, 94, 104, 114, 119, 122.5, 126.5], [0.55, 0.9, 1.15, 1.2, 1.1, 0.9, 0.55, 0.2])
CROSSINGS = lambda x: [118.6 - 0.18 * x + 0.12 * numpy.sin(2 * x), 112.6 - 0.2 * x + 0.15 * numpy.sin(1.7 * x + 1), 106.2 - 0.06 * x + 0.12 * numpy.sin(1.9 * x + 2)]      # the tendinous intersections
def rectus_front(x, y, angle=None):
    """how far the front of the rectus stands off the wall: full in the middle of each belly, dipping at the crossings"""
    out = RECTUS_OUT(numpy.clip(y, 84.5, 126.5)); t = numpy.clip((x - 0.3) / (out - 0.3), 0, 1); dip = sum(numpy.exp(-((y - c) / 0.55) ** 2) for c in CROSSINGS(x)); return RECTUS_THICK(numpy.clip(y, 84.5, 126.5)) * (1 - numpy.abs(2 * t - 1) ** 3.2) ** 0.55 * (1 - 0.28 * dip)
def beside_rectus(x, y): return smoothstep(x - RECTUS_OUT(numpy.clip(y, 84.5, 126.5)), -0.1, 1.0)          # 0 over the rectus, 1 beside it
MARGIN = PchipInterpolator([0, 1.5, 3, 5, 6.5, 8, 9.5, 11, 12.5], [122.5, 122.3, 121.5, 118.5, 116.0, 113.0, 110.3, 107.8, 105.5])      # height of the edge of the ribs at each x in front
INGUINAL = [vec(12.1, 94.5, 5.45), vec(9.9, 91.4, 5.55), vec(7.3, 88.7, 5.45), vec(4.6, 86.7, 5.45), vec(2.15, 85.45, 5.5)]
crest_place = lambda k, up: (float(angle_of(*CREST[k])), CREST[k][1] + up)
def groin(up, stop, count=14):
    """the line along the inguinal ligament from the hip to x = stop, this far above it"""
    line = curve(INGUINAL, count=60)[0]; line = line[line[:, 0] > stop]; return [front(p[0], p[1] + up) for p in line[:: max(1, len(line) // count)]]

# the zigzag on the ribs where serratus anterior and the outer oblique mesh like fingers: the serratus points forward on each rib, the oblique back between
SLIPS = {5: 6.0, 6: 5.3, 7: 4.5, 8: 2.7, 9: 0.3}; NOTCHES = {5: 1.7, 6: 0.9, 7: -0.1, 8: -1.9, 9: -3.4}
def zigzag(shift=0.0):
    """shift: in degrees, to draw the two sides a little apart"""
    out = []
    for n in SLIPS: (a, y), (b, w) = on_rib(n, SLIPS[n]), on_rib(n, NOTCHES[n], 1.75); out += [(a + shift, y - 0.12 * shift), (b + shift, w - 0.12 * shift)]
    return out
def outer_oblique():
    top = [front(0.32, 123.6), front(3.0, 125.0), front(6.2, 126.3), on_rib(5, 8.3)]; ribs = [on_rib(10, -2.6), on_rib(10, -3.6, 1.6), on_rib(11, -4.3), on_rib(11, -4.4, 1.8), on_rib(12, -4.4)]
    crest = [(95, 101.0), crest_place(5, -0.2), crest_place(6, -0.5), crest_place(7, -0.5)]; outline = top + [on_rib(5, 6.6)] + zigzag(-0.35) + ribs + flow([on_rib(12, -4.35, 1.2), (107, 103.6), (95, 101.0)], 5) + crest[1:] + groin(-0.1, 2.2) + [front(1.2, 85.3), front(0.32, 85.0)]
    inner = lambda x, y, a: 0.02 + (1 - beside_rectus(x, y)) * (rectus_front(x, y) + 0.27); thick = lambda x, y, a: 0.24 + 0.36 * smoothstep(x - RECTUS_OUT(numpy.clip(y, 84.5, 126.5)), 0.6, 2.6) * smoothstep(y, 90, 97)
    apron = lambda x, y, a: (a < 95) & (x + ragged(a * 0.124 - y * 0.78, 0.62, 11) < RECTUS_OUT(numpy.clip(y, 84.5, 126.5)) + 1.1 + 5.5 * smoothstep(98 - y, 0, 7))          # its broad flat tendon, over the rectus and down to the groin
    return layer([outline], inner, thick, (lambda u, y: (u * 0.62 - y * 0.78) / 0.62, 0.07), apron)
def inner_oblique():
    top = [front(0.34, 122.4), front(2.2, 121.4), front(4.4, 119.0), front(6.6, 115.6), front(8.2, 112.4), front(10.0, 109.2), front(11.3, 106.9)]; back = [on_rib(10, 1.0, 1.6), on_rib(10, -0.8, 1.7), on_rib(11, -1.5, 1.0), on_rib(11, -2.6, 1.3), on_rib(12, -4.0, 0.7), on_rib(12, -4.9, 1.0), (128, 106.0)]
    outline = top + back + [(131, 102.6), (118, 101.6), (103, 101.3), crest_place(5, 0.3), crest_place(6, 0.2), crest_place(7, 0.1)] + groin(0.45, 6.2, 8) + [front(4.6, 88.2), front(3.0, 87.0), front(2.0, 86.0), front(0.34, 85.7)]
    inner = lambda x, y, a: -0.62 + (1 - beside_rectus(x, y)) * (0.64 + rectus_front(x, y)); thick = lambda x, y, a: 0.22 + 0.36 * smoothstep(x - RECTUS_OUT(numpy.clip(y, 84.5, 126.5)), 0.5, 2.2)
    centre = (float(crest_place(6, 0)[0]) * 0.2 + 4.0, 93.0)          # the fibres fan up and forward from the front of the hip crest
    return layer([outline], inner, thick, (lambda u, y: numpy.arctan2(y - centre[1], centre[0] - u) * 14, 0.06), lambda x, y, a: (a < 95) & (x + ragged(numpy.arctan2(y - centre[1], centre[0] - a * 0.2) * 9, 0.4, 12) < RECTUS_OUT(numpy.clip(y, 84.5, 126.5)) + 0.7) | (a > 122))
def across():
    """transversus abdominis: level fibres, from inside the lower ribs to a broad tendon behind the rectus"""
    top = [front(0.34, 122.0), front(1.6, 122.6), front(3.2, 121.4), front(5.0, 119.0), front(6.8, 116.6), front(8.4, 113.6), front(10.0, 111.0), front(11.4, 109.7)]
    outline = top + [(72, 109.4), (90, 109.4), (108, 109.6), (120, 109.9), (130, 110.0), (133, 106), (131, 101.6), (118, 101.0), (103, 101.0), crest_place(5, 0.0), crest_place(6, -0.1), crest_place(7, -0.1)] + groin(0.9, 7.4, 6) + [front(5.6, 90.0), front(4.0, 88.3), front(2.6, 86.9), front(1.6, 85.8), front(0.34, 85.4)]
    low = lambda x, y, a: numpy.where(a < 80, smoothstep(MARGIN(numpy.clip(x, 0, 12.5)) - y, -0.3, 1.8), 1) * (1 - beside_rectus(x, y)); inner = lambda x, y, a: -1.06 + 0.73 * low(x, y, a); thick = lambda x, y, a: 0.24 + 0.14 * beside_rectus(x, y)
    return layer([outline], inner, thick, (lambda u, y: (y + 0.12 * u) / 0.6, 0.05), lambda x, y, a: (a < 95) & (x + ragged(y, 0.55, 13) < 4.6 + 3.6 * numpy.abs((numpy.clip(y, 88, 120) - 103) / 16) ** 1.5 + 0.9) | (a > 124))
def rectus():
    side = [front(float(RECTUS_OUT(y)), y) for y in (125.3, 123, 120, 115, 110, 105, 100, 95, 91, 88, 86, 84.9)]; outline = [front(0.34, 84.9), front(0.34, 104), front(0.36, 118), front(0.5, 122.3), front(1.5, 123.6), front(2.9, 123.9), front(3.4, 125.0), front(5.4, 125.5), front(6.0, 126.3)] + side
    crossing = lambda x, y, a: numpy.any([(y - c < 0.17 + numpy.maximum(ragged(x, 0.16, 20 + n), -0.12)) & (c - y < 0.17 + numpy.maximum(ragged(x, 0.16, 30 + n), -0.12)) for n, c in enumerate(CROSSINGS(x))], 0); return layer([outline], 0.0, lambda x, y, a: rectus_front(x, y) + 0.02, (lambda u, y: u / 0.42, 0.05), lambda x, y, a: crossing(x, y, a) | (y + ragged(x, 0.6, 14) < 86.6) | (y - ragged(x, 0.6, 15) > 124.4), taper=0.15)
def pyramidal(): return layer([[front(0.34, 85.1), front(0.36, 91.8), front(1.0, 89.2), front(1.9, 87.0), front(2.5, 85.3)]], lambda x, y, a: rectus_front(x, y) - 0.32, 0.36, (lambda u, y: (u + 0.12 * y) / 0.35, 0.04))
def white_line(): return sweep([wall_point(0, y, d) for y, d in ((85.9, 0.05), (88, 0.1), (94, 0.25), (101, 0.25), (110, 0.25), (118, 0.3), (122.8, 0.45))], [0.24, 0.26, 0.24, 0.29, 0.3, 0.3, 0.28], [0.25, 0.34, 0.4, 0.42, 0.42, 0.42, 0.25], power=2.6, cap=0.3).toned(True)


# ---- between the ribs
def rib_edges(n, shares, up):
    line = curve(RIBS[n], count=300)[0]; pick = [line[int(299 * s)] for s in shares]; return [(float(angle_of(*p)), p[1] + up) for p in pick]
def spaces(first, last, start, stop, inner, thick, way, chosen=range(1, 12), cartilage=False):
    """the eleven spaces between the ribs in one layer; start, stop: the shares of each rib's length"""
    outlines = []; up = lambda n: {1: 0.0, 2: 0.0, 11: -0.3, 12: -0.2}.get(n, -0.5); down = lambda n: {2: 0.1, 12: 0.3}.get(n + 1, 0.5)
    for n in chosen:
        shares = numpy.linspace(start if n > 1 else start + 0.08, stop if n < 10 else min(stop, 0.93), 16); above = rib_edges(n, shares, up(n)); below = rib_edges(n + 1, shares if n < 10 else shares * 0.95, down(n))
        if cartilage and n < 9:
            on = lambda k, high: [(float(angle_of(*p)), p[1] + high) for p in curve(CARTILAGES[k], count=100)[0][[12, 35, 60, 80] if k < 8 else [12, 35, 60]]]; above, below = above + on(n, up(n)), below + on(n + 1, down(n))
        outlines.append(above + below[::-1])
    return layer(outlines, inner, thick, (lambda u, y: (u * 0.75 + way * y * 0.66) / 0.42, 0.05), taper=0.15)
def below_breastbone():
    """transversus thoracis: slips that fan up and out from the inner side of the lower breastbone"""
    ends = [(4.3, 134.9), (5.2, 131.9), (6.3, 129.0), (7.4, 126.3), (7.6, 122.8)]; roots = [(1.0, 128.4), (0.95, 127.0), (0.85, 125.6), (0.75, 124.2), (0.6, 122.8)]; outlines = []
    for (x, y), (a, b) in zip(ends, roots): d = unit((x - a, y - b)); n = numpy.array([-d[1], d[0]]); outlines.append([front(a - n[0] * 0.75, b - n[1] * 0.75), front((a + x) / 2 - n[0] * 0.66, (b + y) / 2 - n[1] * 0.66), front(x - n[0] * 0.3, y - n[1] * 0.3), front(x + 0.35 * d[0], y + 0.35 * d[1]), front(x + n[0] * 0.3, y + n[1] * 0.3), front((a + x) / 2 + n[0] * 0.66, (b + y) / 2 + n[1] * 0.66), front(max(0.3, a + n[0] * 0.75), b + n[1] * 0.75)])
    return layer(outlines, lambda x, y, a: -1.0 - 0.12 * smoothstep(3.0 - x, 0, 1.2), 0.23, (lambda u, y: numpy.arctan2(y - 121, u + 0.6) * 9, 0.04), lambda x, y, a: x - ragged(y, 0.35, 16) > 0.0 + numpy.interp(y, [122, 135], [6.9, 3.9]), taper=0.2)

# ---- serratus anterior: from the inner edge of the shoulder blade round the ribs, ending in fingers on ribs 1 to 9
def _over_back():
    """how far off the ribs serratus anterior must run behind, to pass over the upper sawtooth muscle and the outer back column and still lie under the shoulder blade"""
    a = [90, 100, 112, 120, 128, 132, 136, 140, 144, 148, 156]; y = [113, 125, 129, 132, 133.5, 135, 136.5, 138, 140, 142]
    out = [[0.03, 0.03, 0.05, 0.3, 0.62, 0.65, 0.7, 0.85, 0.9, 1.0, 1.1], [0.03, 0.03, 0.03, 0.03, 0.05, 0.14, 0.3, 0.5, 0.75, 1.0, 1.1]] + [[0.03, 0.03, 0.03, 0.03, 0.03, 0.03, 0.03, 0.4, 0.8, 1.0, 1.1], [0.03, 0.03, 0.03, 0.03, 0.03, 0.05, 0.1, 0.4, 0.7, 0.8, 1.0], [0.03, 0.03, 0.03, 0.3, 0.32, 0.28, 0.25, 0.5, 0.85, 0.95, 1.1], [0.03, 0.03, 0.08, 0.35, 0.44, 0.46, 0.55, 0.85, 1.1, 1.2, 1.4],
           [0.03, 0.03, 0.12, 0.35, 0.52, 0.65, 0.85, 1.1, 1.4, 1.6, 1.8], [0.05, 0.08, 0.25, 0.5, 0.75, 0.9, 1.15, 1.45, 1.7, 1.9, 2.0], [0.16, 0.25, 0.5, 0.85, 1.1, 1.35, 1.6, 1.9, 2.1, 2.3, 2.3], [0.03, 0.15, 0.6, 1.1, 1.4, 1.6, 1.8, 2.0, 2.2, 2.3, 2.3]]
    fa, fy = numpy.arange(90, 156.1, 1.0), numpy.arange(113, 142.1, 0.25); return RectBivariateSpline(fa, fy, gaussian_filter(RectBivariateSpline(a, y, numpy.array(out).T, kx=1, ky=1)(fa, fy), (1.5, 2.0)))
OVER_BACK = _over_back()
SERRATUS_THICK = lambda x, y, a: 0.62 + 0.2 * smoothstep(a, 75, 105) * smoothstep(-y, -133, -126) - 0.44 * smoothstep(a, 104, 118) - 0.08 * smoothstep(a, 136, 144)
def within_serratus(p):
    """below 0 from the ribs out to the outer face of serratus anterior: subscapularis stays outside this"""
    a, y = angle_of(*p.T).clip(80, 156), p[:, 1].clip(113, 142); return (numpy.hypot(p[:, 0], p[:, 2] - MIDDLE(y)) - WALL.ev(a, y) - OVER_BACK.ev(a, y) - SERRATUS_THICK(0, y, a)) * 0.95 - 0.03
def serratus():
    free = [on_rib(1, 0.6), on_rib(1, -1.0, 0.9), on_rib(2, 1.9, 0.0), on_rib(2, -0.8, 1.3), on_rib(3, 3.0), on_rib(3, 0.0, 1.6), on_rib(4, 4.3), on_rib(4, 1.0, 1.7)]; blade = [(142, 125.6), (144.5, 127.5), (144.5, 130.5), (143, 133.0), (142, 135.5), (140.5, 137.8), (134, 139.8), (122, 141.0)]
    outline = free + zigzag(0.35)[:-1] + [(118, 116.4), (130, 121.0)] + blade
    return layer([outline], lambda x, y, a: OVER_BACK.ev(a, y), SERRATUS_THICK, (lambda u, y: numpy.arctan2(y - 133.5, 33 - u) * 27, 0.09), taper=1.0)


# ---- the chest
def pectoral_breastbone():
    """the big middle part: from the breastbone and rib cartilages, the lower fibres passing up behind the upper ones"""
    rows = [[(1.35, 138.5, 5.75), (5.0, 137.7, 6.6), (9.6, 136.3, 5.7), (14.0, 134.6, 2.9), (19.0, 131.8, 0.15), (20.2, 131.0, -2.05)],
            [(0.75, 136.0, 8.0), (5.0, 135.4, 7.9), (9.9, 134.4, 6.6), (14.1, 133.4, 3.5), (18.8, 132.7, 0.05), (19.9, 132.4, -1.85)],
            [(0.6, 132.2, 9.5), (5.0, 132.0, 9.3), (10.2, 132.0, 7.5), (14.1, 132.4, 3.8), (18.4, 133.7, 0.0), (19.55, 134.0, -1.6)],
            [(0.6, 127.8, 11.0), (5.0, 127.0, 11.2), (10.2, 127.8, 9.0), (13.9, 130.2, 5.0), (17.9, 134.4, 0.0), (19.3, 135.4, -1.4)],
            [(0.8, 123.6, 11.75), (4.8, 121.9, 11.95), (9.6, 122.9, 10.4), (13.4, 127.5, 6.0), (17.3, 134.4, 0.15), (19.05, 136.6, -1.15)]]
    return muscle_sheet(rows, [[0.6, 1.2, 1.4, 1.3, 0.5, 0.35], [0.8, 1.7, 2.0, 1.8, 0.6, 0.35], [0.8, 1.8, 2.2, 2.0, 0.7, 0.35], [0.8, 1.7, 2.1, 1.9, 0.75, 0.35], [0.6, 1.3, 1.7, 1.6, 0.75, 0.35]], tendon=(0.03, [0.1, 0.12, 0.13, 0.13, 0.12]), fibres=(17, 0.09), edge=1.5)
def pectoral_collarbone():
    rows = [[(2.9, 139.6, 4.9), (7.2, 138.5, 5.4), (12.0, 136.3, 4.7), (18.7, 132.0, 0.8), (20.4, 130.6, -1.85)], [(5.0, 140.0, 3.9), (8.8, 139.0, 4.3), (13.0, 137.0, 3.7), (18.6, 133.3, 0.7), (20.15, 132.2, -1.75)],
            [(7.2, 140.2, 2.3), (10.4, 139.4, 2.8), (14.0, 137.6, 2.6), (18.3, 134.8, 0.65), (19.85, 133.8, -1.5)], [(9.1, 140.5, 0.6), (11.9, 139.8, 1.4), (14.8, 138.5, 1.5), (18.0, 136.2, 0.55), (19.55, 135.3, -1.35)]]
    return muscle_sheet(rows, [[0.5, 1.0, 1.25, 0.65, 0.35], [0.6, 1.2, 1.5, 0.75, 0.35], [0.6, 1.2, 1.5, 0.75, 0.35], [0.4, 0.9, 1.1, 0.6, 0.3]], tendon=(0.03, 0.11), fibres=(9, 0.08), edge=1.0)
def pectoral_belly():
    """the lowest part: from the sheath of the rectus up behind the others, folding into the back of the tendon"""
    rows = [[wall_point(*front(5.6, 118.6), 1.75), wall_point(*front(8.3, 121.0), 1.35), (12.4, 124.5, 6.4), (14.4, 129.3, 3.2), (16.6, 133.6, -0.5), (18.4, 136.5, -1.55)], [wall_point(*front(7.6, 117.6), 1.25), wall_point(*front(10.1, 120.4), 1.2), (13.5, 125.2, 5.4), (15.0, 130.0, 2.5), (16.7, 134.0, -0.7), (18.35, 135.7, -1.65)], [wall_point(*front(9.2, 117.4), 0.95), wall_point(*front(11.4, 120.6), 1.15), (14.3, 125.8, 4.2), (15.3, 130.5, 1.7), (16.9, 133.7, -0.8), (18.4, 134.8, -1.7)]]
    return muscle_sheet(rows, [[0.25, 0.5, 0.75, 0.9, 0.7, 0.3], [0.3, 0.7, 1.1, 1.1, 0.8, 0.3], [0.25, 0.5, 0.8, 0.9, 0.7, 0.3]], tendon=(0.03, 0.1), fibres=(6, 0.07), edge=0.7)
def pectoral_small():
    place = lambda n, z, up: wall_point(on_rib(n, z)[0], on_rib(n, z)[1] + up, 0.3); tip = SCAPULA['coracoid_tip']; ends = [vec(tip) + vec(0.0, 0.05, 0.1), vec(tip) + vec(-0.35, -0.35, 0.35), vec(tip) + vec(-0.75, -0.45, 0.45)]
    over = lambda x, y: wall_point(*front(x, y), 0.55); slips = []
    for n, z, w, (x, y), (x2, y2), end in ((5, 7.9, 0.75, (11.9, 129.6), (12.6, 134.2), 0), (4, 7.4, 0.7, (11.0, 131.4), (12.0, 134.9), 1), (3, 6.2, 0.65, (9.7, 133.4), (11.2, 135.9), 2)): slips.append([[place(n, z - w, 0), over(x + 0.55, y - 0.3), vec(x2 + 0.3, y2, 3.35), ends[end] + vec(0.12, -0.1, 0)], [place(n, z, 0.1), over(x, y), vec(x2, y2 + 0.1, 3.5), ends[end]], [place(n, z + w, 0.2), over(x - 0.55, y + 0.3), vec(x2 - 0.3, y2 + 0.3, 3.55), ends[end] + vec(-0.12, 0.1, 0)]])
    return join(*[muscle_sheet(s, [0.35, 0.65, 0.75, 0.4], tendon=(0.05, 0.16), fibres=(3, 0.06), edge=0.3) for s in slips], k=0.45)
def under_collarbone(): return sweep([(5.2, 139.6, 3.2), (6.0, 139.75, 2.55), (7.0, 139.9, 1.5), (8.4, 140.15, -0.05), (10.0, 140.75, -1.8)], [0.22, 0.45, 0.55, 0.5, 0.2], [0.2, 0.36, 0.42, 0.4, 0.18], fibres=(7, 0.04), tendon=(0.18, 0.05))


# ---- the shoulder blade's muscles that belong to the trunk
def subscapular():
    ahead = vec(-0.57, 0, 0.82); m = [vec(p) for p in SCAPULA['medial_border']]; l = [vec(p) for p in SCAPULA['lateral_border']]; off = lambda p, d, along=0.0: vec(p) + d * ahead + along * vec(0.82, 0, 0.57)
    rows = [[off(m[0], 0.0, 1.0) + vec(0, -1.3, 0), off((10.2, 138.2, -6.7), 0.1), off((12.3, 138.5, -4.9), 0.85), (15.05, 139.2, -1.25), (16.9, 139.0, -0.35)], [off(m[2], -0.1, 0.9), off((9.4, 137.0, -8.3), 0.2), off((12.0, 137.0, -6.2), 1.0), (14.85, 138.1, -1.35), (16.9, 138.3, -0.25)], [off(m[3], 0.1, 1.0), off((9.2, 134.0, -9.7), 0.5), off((11.7, 135.0, -7.2), 1.05), (14.75, 136.9, -1.65), (16.9, 137.6, -0.4)],
            [off(m[4], 0.3, 1.0), off((9.4, 131.0, -10.2), 0.55), off((11.7, 132.6, -8.2), 0.85), (14.65, 135.6, -2.05), (16.9, 136.9, -0.6)], [off(m[6], 0.25, 0.3), off((10.1, 128.6, -10.0), 0.45), off(l[2], 0.6), (14.7, 134.4, -2.8), (16.9, 136.2, -0.9)]]
    return muscle_sheet(rows, [[0.5, 1.2, 1.3, 0.6, 0.4], [0.7, 1.7, 1.8, 0.75, 0.4], [0.7, 1.8, 2.0, 0.9, 0.45], [0.6, 1.5, 1.6, 0.9, 0.4], [0.35, 0.9, 1.0, 0.9, 0.35]], tendon=(0.0, 0.14), fibres=(8, 0.08), edge=0.8).cut(Shape(within_serratus, [-20, 100, -20], [20, 160, 20]))
def trapezius_low():
    """the lowest part of the trapezius, from the spines of T4 to T12 up and out to the inner end of the spine of the shoulder blade"""
    rows = [[(0.12, 138.9, -10.15), (3.5, 138.8, -11.0), (7.5, 138.6, -11.45), (10.8, 139.2, -10.75), (13.5, 140.4, -8.9)], [(0.12, 134.5, -10.25), (3.2, 135.4, -11.15), (6.6, 136.4, -11.65), (9.6, 137.9, -11.15), (12.2, 139.5, -9.75)], [(0.12, 129.0, -10.2), (2.9, 131.0, -11.2), (5.8, 133.4, -11.85), (8.3, 136.0, -11.6), (10.6, 138.4, -10.45)], [(0.12, 122.0, -10.3), (2.6, 125.3, -11.45), (5.0, 129.4, -12.0), (7.1, 133.7, -11.85), (8.9, 137.5, -10.95)], [(0.12, 112.0, -9.1), (2.1, 117.4, -10.7), (4.3, 124.3, -11.75), (6.1, 131.3, -12.0), (7.5, 137.0, -11.0)]]
    return muscle_sheet(rows, [[0.25, 0.5, 0.7, 0.65, 0.3], [0.25, 0.55, 0.8, 0.7, 0.3], [0.25, 0.55, 0.8, 0.7, 0.3], [0.25, 0.5, 0.75, 0.7, 0.3], [0.2, 0.35, 0.55, 0.55, 0.3]], tendon=([0.1, 0.08, 0.05, 0.05, 0.08], [0.2, 0.18, 0.15, 0.13, 0.11]), fibres=(16, 0.07), edge=0.5)
def rhomboid_large():
    m = [vec(p) for p in SCAPULA['medial_border']]; back = vec(-0.12, 0, -0.3)
    rows = [[(0.12, 143.0, -8.6), (2.5, 141.4, -9.6), (4.7, 139.2, -10.2), m[2] + back], [(0.12, 141.0, -9.0), (2.6, 139.2, -10.0), (4.8, 136.9, -10.7), m[3] + back], [(0.12, 138.6, -9.9), (2.8, 136.4, -10.7), (5.0, 133.8, -11.1), m[4] + vec(0, 0.4, 0) + back], [(0.12, 136.0, -10.05), (3.0, 133.0, -10.9), (5.8, 129.7, -11.2), m[5] + vec(0.55, -1.4, 0.25) + back]]
    return muscle_sheet(rows, [[0.25, 0.4, 0.45, 0.25], [0.25, 0.5, 0.55, 0.28], [0.25, 0.5, 0.55, 0.28], [0.2, 0.4, 0.45, 0.25]], tendon=(0.16, 0.05), fibres=(9, 0.06), edge=0.5)
def levator():
    """levator scapulae: four slips from the side processes of C1 to C4, twisting into one strap to the upper corner of the shoulder blade"""
    ends = [(8.25, 140.3, -8.2), (7.95, 139.9, -8.55), (7.6, 139.4, -8.9), (7.25, 138.9, -9.2)]; tops = [(3.75, 153.9, -1.35), (2.75, 151.9, -1.6), (2.75, 150.3, -2.0), (2.75, 148.8, -2.0)]; slips = []
    for k, (a, b) in enumerate(zip(tops, ends)): slips.append(sweep([a, vec(a) * 0.66 + vec(b) * 0.34 + vec(0.35 - 0.1 * k, 0.5, -0.75), vec(a) * 0.3 + vec(b) * 0.7 + vec(0.0, 0.4, -0.35), b], [0.2, 0.46, 0.62, 0.4], [0.2, 0.38, 0.42, 0.24], side=(0.5, 0.3, 0.6), fibres=(5, 0.03), tendon=(0.1, 0.05)))
    return join(*slips, k=0.45)
LATISSIMUS_END = [(17.95, 133.9, -1.95), (18.05, 133.2, -1.9), (18.15, 132.5, -1.85), (18.2, 131.9, -1.85), (18.25, 131.4, -1.85), (18.3, 131.0, -1.9)]
def latissimus():
    """from the spines of T7 down, the back's broad tendon, the hip crest and the lowest ribs, round the ribs and up into the groove of the humerus"""
    rows = [[(0.12, 129.6, -10.15), (4.5, 129.7, -11.2), (9.5, 129.6, -11.95), (13.9, 130.4, -8.7), (16.3, 132.4, -4.6), LATISSIMUS_END[0]], [(0.12, 123.6, -10.05), (4.5, 124.1, -11.05), (9.4, 125.2, -11.2), (13.9, 127.8, -7.9), (16.3, 131.0, -4.4), LATISSIMUS_END[1]],
            [(0.12, 116.6, -9.5), (4.5, 117.5, -10.6), (9.2, 119.6, -10.1), (13.6, 123.8, -7.1), (16.2, 129.4, -4.1), LATISSIMUS_END[2]], [(0.12, 108.4, -8.0), (4.4, 109.9, -9.75), (8.7, 113.3, -9.1), (13.0, 119.4, -6.2), (16.0, 127.6, -3.9), LATISSIMUS_END[3]],
            [(0.12, 100.6, -7.7), (4.1, 102.8, -8.6), (8.0, 107.2, -7.6), (12.4, 115.0, -5.1), (15.6, 125.9, -3.7), LATISSIMUS_END[4]], [(0.9, 94.6, -8.1), (4.6, 98.2, -8.5), (8.3, 102.4, -5.9), (12.2, 111.4, -3.9), (15.2, 124.2, -3.4), LATISSIMUS_END[5]]]
    return muscle_sheet(rows, [[0.25, 0.4, 0.55, 0.8, 1.0, 0.35], [0.25, 0.45, 0.7, 1.0, 1.15, 0.35], [0.25, 0.4, 0.75, 1.1, 1.2, 0.35], [0.25, 0.3, 0.7, 1.1, 1.2, 0.35], [0.25, 0.28, 0.6, 1.0, 1.15, 0.35], [0.25, 0.28, 0.45, 0.8, 0.9, 0.35]], tendon=([0.05, 0.05, 0.09, 0.2, 0.27, 0.24], [0.1, 0.11, 0.12, 0.12, 0.12, 0.12]), fibres=(22, 0.08), edge=0.8)
def saw_upper():
    ends = [on_rib(2, -3.6), on_rib(3, -4.6), on_rib(4, -5.4), on_rib(5, -6.3)]; starts = [(0.12, 145.9, -7.0), (0.12, 144.4, -7.95), (0.12, 142.8, -8.55), (0.12, 141.0, -9.0)]; middles = [(2.6, 144.8, -7.6), (2.8, 143.0, -8.5), (3.1, 141.0, -9.3), (3.3, 139.1, -9.8)]
    base = muscle_sheet([[a, b, vec(b) * 0.45 + wall_point(*e, 0.55) * 0.55 + vec(0, 0, -0.55)] for a, b, e in zip(starts, middles, ends)], [0.22, 0.24, 0.3], edge=0.2, tendon=(0.55, 0.0))
    return join(base, *[muscle_sheet([[vec(b) * 0.6 + wall_point(*e, 0.55) * 0.4 + vec(0, s * 0.75, -0.5), vec(b) * 0.3 + wall_point(*e, 0.5) * 0.7 + vec(0, s * 0.6, -0.35), wall_point(e[0], e[1] + s * 0.4, 0.18)] for s in (1, 0, -1)], [0.3, 0.34, 0.24], edge=0.2, fibres=(3, 0.04), tendon=(0.0, 0.06)) for b, e in zip(middles, ends)], k=0.25)
def saw_lower():
    ends = [on_rib(9, -6.8), on_rib(10, -6.3), on_rib(11, -5.6), on_rib(12, -4.9)]; starts = [(0.12, 115.0, -8.7), (0.12, 111.9, -8.05), (0.12, 108.4, -7.5), (0.12, 105.0, -7.1)]; middles = [(4.6, 118.4, -10.3), (4.6, 115.4, -9.75), (4.7, 112.2, -9.15), (4.9, 109.2, -8.75)]
    base = muscle_sheet([[a, vec(a) * 0.45 + vec(b) * 0.55 + vec(0, 0, -0.35), vec(b) * 0.75 + wall_point(*e, 0.45) * 0.25 + vec(0, 0, -0.7)] for a, b, e in zip(starts, middles, ends)], [0.22, 0.22, 0.32], edge=0.2, tendon=(0.7, 0.0))
    return join(base, *[muscle_sheet([[vec(b) + vec(0, s * 1.2, 0), vec(b) * 0.45 + wall_point(*e, 0.45) * 0.55 + vec(0.2, s * 1.05, -1.25), vec(b) * 0.2 + wall_point(*e, 0.45) * 0.8 + vec(0.2, s * 0.9, -1.0), wall_point(e[0], e[1] + s * 0.75, 0.2)] for s in (1, 0, -1)], [0.3, 0.42, 0.42, 0.28], edge=0.2, fibres=(4, 0.05), tendon=(0.0, 0.08)) for b, e in zip(middles, ends)], k=0.25)


# ---- the long columns beside the spine
def to_rib(n, share, start, wide=0.34, up=-0.35):
    """a slip from a column to the back of a rib"""
    p = curve(RIBS[n], count=200)[0][int(199 * share)] + vec(0, up, -0.38); a = vec(start); return sweep([a, (a + p) / 2 + vec(0, 0, -0.12), p], [wide, wide * 0.8, 0.13], [0.26, 0.2, 0.1], side=(1, 0.3, 0), tendon=(0, 0.3))
def longest():
    belly = sweep([(1.6, 90.6, -9.3), (1.75, 93.0, -8.65), (2.0, 96.0, -7.0), (2.55, 100, -6.45), (2.75, 105, -6.45), (2.95, 111, -7.2), (3.45, 117, -8.5), (4.0, 124, -9.55), (4.45, 131, -9.8), (4.45, 138, -8.75), (4.1, 144.5, -5.9)], [0.45, 0.75, 1.1, 1.4, 1.5, 1.5, 1.5, 1.45, 1.2, 0.8, 0.2], [0.25, 0.42, 0.8, 1.2, 1.3, 1.15, 0.95, 0.85, 0.75, 0.5, 0.15], power=2.3, fibres=(15, 0.07), tendon=(0.16, 0.02))
    slips = [to_rib(n, s, (4.1 + 0.05 * n, v - 4.6, z), 0.36) for n, s, v, z in ((12, 0.3, 112, -7.0), (11, 0.24, 116.4, -8.0), (10, 0.17, 118.8, -8.7), (9, 0.16, 122.2, -9.3), (8, 0.155, 125.6, -9.7), (7, 0.15, 129, -9.9), (6, 0.15, 132.2, -9.8), (5, 0.15, 135.3, -9.2), (4, 0.16, 138.3, -8.4))]
    return belly.join(*slips, k=0.3)
def rib_column_low():
    belly = sweep([(3.9, 94.4, -9.0), (4.5, 97.4, -8.75), (5.3, 101.5, -7.0), (5.9, 106, -6.95), (6.3, 111, -7.8), (6.6, 116, -8.95), (6.9, 120.5, -9.75), (7.2, 126, -9.95)], [0.4, 0.7, 1.25, 1.5, 1.35, 1.1, 0.75, 0.2], [0.22, 0.4, 0.95, 1.15, 0.85, 0.6, 0.45, 0.15], power=2.3, side=(1, 0, -0.25), fibres=(13, 0.07), tendon=(0.14, 0.02))
    return belly.join(*[to_rib(n, s, start, 0.42) for n, s, start in ((12, 0.62, (6.8, 105.0, -6.9)), (11, 0.5, (7.2, 109.0, -7.6)), (10, 0.29, (7.3, 112.6, -8.2)), (9, 0.28, (7.4, 116.0, -8.9)), (8, 0.27, (7.4, 119.2, -9.5)), (7, 0.26, (7.4, 122.6, -9.9)))], k=0.3)
def rib_column_middle():
    belly = sweep([(5.3, 113.6, -8.3), (6.0, 118, -9.35), (6.65, 123.5, -10.05), (6.95, 129.5, -10.15), (6.85, 135, -9.25), (6.3, 139.6, -7.2), (5.6, 143.2, -3.9)], [0.2, 0.55, 0.85, 0.95, 0.8, 0.6, 0.15], [0.14, 0.35, 0.5, 0.55, 0.5, 0.38, 0.12], side=(1, 0, -0.25), fibres=(9, 0.06), tendon=(0.08, 0.04))
    return belly.join(*[to_rib(n, s, start, 0.3) for n, s, start in ((6, 0.24, (7.3, 126.8, -10.0)), (5, 0.24, (7.3, 130.2, -9.8)), (4, 0.24, (7.1, 133.6, -9.2)))], k=0.25)
def rib_column_neck():
    belly = sweep([(7.0, 132.6, -9.9), (6.5, 137.0, -8.7), (5.6, 141.2, -6.6), (4.5, 144.6, -4.6), (3.5, 147.0, -2.9)], [0.2, 0.42, 0.5, 0.42, 0.3], [0.14, 0.3, 0.38, 0.34, 0.26], side=(1, 0, -0.25), fibres=(6, 0.04), tendon=(0.08, 0))
    return belly.join(*[sweep([(4.3 - 0.25 * k, 145.0 + 0.8 * k, -4.2 + 0.7 * k), (3.3, (145.4 + y) / 2 + 0.5, (z - 4.0) / 2), (x, y, z)], [0.28, 0.22, 0.12], tendon=(0, 0.35)) for k, (x, y, z) in enumerate(((2.85, 145.9, -2.45), (2.85, 147.4, -2.1), (2.7, 149.0, -1.9)))], k=0.2)
def spine_column():
    belly = sweep([(0.45, 103.9, -6.7), (0.62, 109, -7.2), (0.66, 114, -8.1), (0.68, 120, -9.1), (0.68, 127, -9.55), (0.66, 133, -9.65), (0.55, 137.5, -9.7)], [0.14, 0.28, 0.32, 0.34, 0.34, 0.3, 0.12], [0.2, 0.42, 0.5, 0.55, 0.55, 0.45, 0.2], fibres=(5, 0.03), tendon=(0.12, 0.08)); return belly


# ---- the short muscles between the vertebrae
V = lambda k: list(VERTEBRAE.values())[k]          # 0 is C3, 5 is T1, 17 is L1
lamina = lambda v, x=0.7, up=-0.15: v.at(x, up * v.half * 2, v.canal_back + {'C': 1.25, 'T': 1.25, 'L': 1.55}[v.kind])
def strands(pairs, thick, bow=0.12, side=(1, 0, 0)): return [sweep([a, (vec(a) + vec(b)) / 2 + vec(0.0, 0, -bow), b], [max(thick * 0.55, 0.13), thick, max(thick * 0.5, 0.13)], [max(thick * 0.45, 0.12), thick * 0.8, max(thick * 0.4, 0.12)], side=side, tendon=(0.12, 0.2)) for a, b in pairs]
def half_spine():
    """semispinalis thoracis: long slips from the side processes of T6 to T12 to spines six vertebrae higher"""
    return join(*strands([(V(k).wing + vec(-0.45, 0.1, -0.45), V(k - 6).spine + vec(0.32, -0.1, 0.25)) for k in range(10, 17)], 0.42, 0.25), k=0.3)
def many_parted(levels, thick, reach=(2, 3)):
    """multifidus: slips from each side process up to the spines two and three vertebrae above"""
    pairs = []
    for k in levels:
        v = V(k) if k < 22 else None; start = v.wing + (vec(-0.5, 0.05, -0.4) if v.kind == 'T' else vec(0, 0, 0)) if v is not None else vec(1.6, 94.6 - 2.0 * (k - 22), -6.9 - 1.15 * (k - 22))
        if v is not None and v.kind == 'L': start = v.above.joint + vec(0.35, -0.1, -0.55)
        for up in reach:
            if k - up >= 0: w = V(k - up); pairs.append((start, w.spine * 0.72 + w.canal * 0.28 + vec(0.3, -0.25, 0)))
    return gather(strands(pairs, thick, 0.1))
def turners():
    """rotatores: the shortest, from each side process to the arch of the next vertebra up and the one above it"""
    pairs = []
    for k in range(1, 22):
        v = V(k); start = v.wing + vec(-0.75, 0.2, -0.3) if v.kind == 'T' else v.above.joint + vec(0.15, -0.35, -0.62) if v.kind == 'L' else v.at(1.45, 0.0, v.canal_back + 0.95)
        pairs.append((start, lamina(V(k - 1)) + vec(0, 0, -0.1)))
        if 6 <= k <= 16: pairs.append((start + vec(0, 0.1, -0.1), lamina(V(k - 2)) + vec(-0.15, 0, -0.2)))
    return gather(strands(pairs, 0.22, 0.04))
def rib_lifters(far):
    """levatores costarum: from the tip of a side process fanning down to the next rib (breves) or the one after (longi)"""
    parts = []
    for k, n in ([(4 + n - 1, n) for n in range(1, 13)] if far == 1 else [(4 + n - 2, n) for n in (4, 5, 9, 10, 11, 12)]):
        back = 0.0 if far == 1 else 0.25; tip = V(k).wing + vec(0.15, -0.3, -0.1 - back); line = curve(RIBS[n], count=200)[0]; a, b = (0.09, 0.15) if far == 1 else (0.14, 0.2)
        if n > 10: a, b = a + 0.06, b + 0.08
        ends = [line[int(199 * (a + (b - a) * t))] + vec(0, 0.3, -0.42) for t in (0, 0.5, 1)]; parts.append(muscle_sheet([[tip + vec(0.12 * (j - 1), 0, 0), (tip + e) / 2 + vec(0.05 * (j - 1), 0, -0.14 - back), e] for j, e in enumerate(ends)], [0.26, 0.3, 0.2], edge=0.15, tendon=(0.12, 0.08)))
    return gather(parts)
def between_lumbar_spines(): return gather([sweep([V(k).spine * 0.8 + V(k).canal * 0.2 + vec(0.32, -0.55, 0), (V(k).spine + V(k + 1).spine) * 0.4 + (V(k).canal + V(k + 1).canal) * 0.1 + vec(0.36, 0, 0), V(k + 1).spine * 0.8 + V(k + 1).canal * 0.2 + vec(0.32, 0.55, 0)], [0.14, 0.2, 0.14], [0.55, 0.72, 0.55]) for k in range(16, 21)])
def between_lumbar_wings(front_):
    parts = []
    for k in range(16 if not front_ else 17, 21):
        a, b = V(k).wing, V(k + 1).wing; off = vec(-0.35, 0, 0.3) if front_ else vec(-0.55, 0, -0.35); parts.append(sweep([a + off + vec(0, -0.3, 0), (a + b) / 2 + off * 1.1 + vec(-0.1, 0, 0), b + off + vec(0, 0.3, 0)], [0.32, 0.45, 0.32], [0.16, 0.2, 0.16]))
    return gather(parts)


# ---- behind the belly
def square_loin():
    rows = [[(2.6, 113.7, -4.4), (3.5, 109.0, -4.0), (4.5, 103.4, -3.9), (4.9, 99.9, -4.1)], [(4.6, 112.4, -5.6), (5.0, 108, -4.7), (5.7, 103.4, -4.4), (6.3, 100.2, -4.7)], [(6.6, 109.8, -5.7), (6.7, 106.5, -5.0), (7.2, 103.2, -4.5), (7.9, 100.9, -4.3)]]
    return muscle_sheet(rows, [[0.4, 0.7, 0.8, 0.4], [0.5, 1.1, 1.3, 0.6], [0.35, 0.7, 0.8, 0.5]], fibres=(6, 0.05), edge=0.8, tendon=(0.05, 0.08))
PSOAS = [(1.95, 114.9, -1.6), (2.55, 111.0, -0.9), (3.35, 106.0, -0.35), (4.25, 100.5, -0.25), (5.05, 95.5, 0.1), (5.55, 91.5, 1.7), (5.95, 88.0, 3.05), (6.7, 84.3, 2.6), (8.1, 80.9, 0.1), (10.1, 78.0, -2.6)]
def loin():
    belly = sweep(PSOAS, [0.3, 0.75, 1.25, 1.7, 1.75, 1.45, 1.2, 1.0, 0.8, 0.4], [0.35, 0.9, 1.5, 1.8, 1.8, 1.4, 1.05, 0.9, 0.7, 0.35], side=(1, 0, 0), fibres=(12, 0.06), tendon=(0.02, 0.13))
    return belly.join(*[sweep([d.at(d.wide * 0.85, 0, 0.2), d.at(d.wide * 0.85 + 0.55, -1.0, 0.3), d.at(d.wide * 0.85 + 1.1, -2.2, 0.35)], [0.3, 0.55, 0.6], [0.4, 0.7, 0.7]) for d in DISCS[17:21]], k=0.5)
def hip_bowl():
    rows = [[(6.6, 97.4, -4.3), (6.6, 93.8, -1.7), (6.8, 90.6, 0.9), (7.6, 87.6, 3.0), (7.9, 83.6, 2.2), (9.4, 79.7, -0.9), (10.4, 77.9, -2.2)], [(8.7, 99.2, -2.4), (8.0, 95.0, -0.2), (7.6, 91.3, 1.9), (8.3, 88.0, 3.6), (8.5, 83.6, 2.6), (9.8, 80.0, -0.6), (10.7, 78.2, -1.95)], [(10.5, 98.7, -0.3), (9.4, 95.3, 1.5), (8.7, 91.6, 3.1), (9.1, 88.0, 3.8), (9.0, 83.8, 2.5), (10.1, 80.2, -0.5), (10.9, 78.4, -1.8)], [(11.5, 96.5, 2.4), (10.5, 94.3, 3.4), (9.8, 91.2, 4.0), (9.9, 88.0, 3.6), (9.6, 84.0, 2.2), (10.4, 80.5, -0.4), (11.1, 78.7, -1.7)]]
    return muscle_sheet(rows, [[0.35, 0.9, 1.3, 1.2, 1.0, 0.7, 0.35], [0.5, 1.4, 2.0, 2.0, 1.6, 0.9, 0.4], [0.5, 1.4, 1.9, 1.9, 1.5, 0.9, 0.4], [0.35, 0.8, 1.2, 1.2, 1.0, 0.7, 0.35]], tendon=(0.0, 0.08), fibres=(9, 0.06), edge=0.8)


# ---- the diaphragm: two domes over the belly, hanging down inside the ribs, with its two legs on the spine
AORTIC_GAP = sweep([(0.85, 108, 2.6), (0.85, 112, 1.95), (0.9, 117, 0.8), (0.8, 121, -0.75), (1.0, 125, -2.9)], 1.22)
def diaphragm():
    thick = 0.3; front_floor = PchipInterpolator([0, 3, 5, 8, 10, 12, 15], [120.1, 119.9, 118.4, 117.9, 116.4, 114.8, 113.5])
    def top(x, z):
        """its upper face: the domes the lungs rest on, filled out in front, below the lungs' lower edge, where the liver reaches the front wall"""
        a, b = chest.DIAPHRAGM_DOME(x, z), front_floor(numpy.abs(x)) - 1.5 * numpy.maximum(3 - z, 0); h = numpy.maximum(2.5 - numpy.abs(a - b), 0); return numpy.maximum(a, b) + h * h / 10
    def under_top(p): e = 0.1; y = top(p[:, 0], p[:, 2]); return (p[:, 1] - y) / numpy.sqrt(1 + ((top(p[:, 0] + e, p[:, 2]) - y) / e) ** 2 + ((top(p[:, 0], p[:, 2] + e) - y) / e) ** 2)
    dome = Shape(under_top, [-14, 95, -12], [14, 128, 13])
    base = RectBivariateSpline(numpy.arange(-24, 205, 2.0), numpy.arange(80, 147.1, 0.5), WALL(numpy.arange(-24, 205, 2.0), numpy.arange(80, 147.1, 0.5)), kx=1, ky=1)
    def inside(p): z = p[:, 2] - MIDDLE(numpy.clip(p[:, 1], 80, 146)); a = numpy.degrees(numpy.arctan2(numpy.abs(p[:, 0]), z)); return (numpy.hypot(p[:, 0], z) - base.ev(a, numpy.clip(p[:, 1], 80, 146))) * 0.95 + 0.9      # just inside the ribs
    room = Shape(inside, [-14, 95, -12], [14, 128, 13]); spine = sweep([(0, 126, -5.2), (0, 121, -4.6), (0, 116, -3.0), (0, 112, -1.7), (0, 107, -0.9), (0, 100, -0.6)], [2.6, 2.8, 3.2, 3.6, 4.4, 5.0], [2.6, 2.7, 2.7, 2.6, 2.6, 2.6], power=2.6)
    solid = dome.keep(room, k=2.0).cut(spine, k=1.5)
    # its lower edge: the breastbone's tip, the edge of the ribs, then ribs 10 to 12, and up over the loin muscles
    low = PchipInterpolator([0, 10, 18, 26, 35, 46, 56, 64, 80, 100, 118, 130, 142, 160, 180], [119.2, 119.1, 118.8, 117.6, 115.9, 113.6, 111.8, 110.4, 109.9, 110.1, 110.3, 111.4, 112.8, 113.6, 113.8]); ragged_low = lambda a: 0.4 * (0.65 + 0.35 * numpy.sin(a * 0.23 + 1)) * numpy.sin(a * 0.5 + 1.3 * numpy.sin(a * 0.13))
    def above_edge(p): a = numpy.degrees(numpy.arctan2(numpy.abs(p[:, 0]), p[:, 2] - MIDDLE(numpy.clip(p[:, 1], 80, 146)))); return (low(a) + ragged_low(a) - p[:, 1]) * 0.8
    wall = solid.shell(thick).keep(Shape(above_edge, [-14, 95, -12], [14, 128, 13]))
    # the legs: the right one longer and wider, splitting round the gullet; a band joins them in front of the aorta
    leg = lambda points, wide, deep, turn: sweep(points, wide, deep, side=(1, 0, turn), fibres=(7, 0.05))
    right = leg([(-0.9, 104.3, 2.05), (-1.15, 108.5, 1.75), (-1.45, 113, 1.05), (-1.65, 117, 0.3), (-1.35, 120, -0.1), (-0.7, 122.4, -0.4)], [0.2, 0.42, 0.6, 0.75, 0.9, 0.8], [0.16, 0.2, 0.26, 0.32, 0.38, 0.3], 0.5); left = leg([(1.5, 107.2, 1.6), (1.85, 111, 1.1), (2.25, 115, 0.45), (2.5, 118.4, -0.1), (2.4, 121.4, -0.8)], [0.2, 0.38, 0.5, 0.65, 0.7], [0.16, 0.2, 0.26, 0.34, 0.3], -0.5)
    arch = sweep([(-1.1, 118.0, 0.1), (-0.45, 119.6, 1.2), (0.6, 120.3, 1.65), (1.7, 119.6, 1.3), (2.45, 118.3, 0.1)], [0.3, 0.45, 0.5, 0.45, 0.3], 0.22, side=(0, 1, 0))
    cava = sweep([(-1.3, 116, 2.0), (-1.35, 119, 1.85), (-1.42, 122, 1.75), (-1.42, 128, 1.75)], [1.05, 1.15, 1.32, 1.32]); gullet = sweep([(1.45, 119.5, 0.75), (1.05, 122.4, -0.3), (0.55, 125.5, -1.6)], 0.95)          # the ways through it for the lower great vein and the gullet
    between_legs = sweep([(0, 119.2, -0.4), (0, 116, 0.2), (0, 112, 1.1), (0, 107, 1.9), (0, 100, 2.0)], [1.7, 1.9, 1.9, 1.9, 1.9], 2.6, power=2.6)
    whole_ = wall.cut(between_legs, k=0.3).join(right, left, arch, k=0.5).cut(cava, AORTIC_GAP, gullet, k=0.1)
    way = curve([(-8.0, 0, -2.4), (-4.6, 0, 0.3), (-0.6, 0, 2.6), (3.6, 0, 0.9), (7.8, 0, -2.4)], count=60)[0][:, [0, 2]]; near_way = cKDTree(way)
    def tendon(p):
        d, k = near_way.query(p[:, [0, 2]]); beyond = numpy.where(p[:, 2] > way[k, 1], 1, -1); return (d < 2.0 - ragged(k * 0.34 + 0.12 * p[:, 0] + beyond * 30, 0.45, 17)) & (numpy.abs(p[:, 1] - top(p[:, 0], p[:, 2])) < 0.8) | (p[:, 1] < 109.3 + 0.2 * numpy.sin(9 * p[:, 0])) & (numpy.abs(p[:, 0]) < 3) & (p[:, 2] > 0)
    return Shape(whole_.f, whole_.lo, whole_.hi, tendon)


# ---- the seat and the deep muscles of the hip
def seat_large():
    rows = [[(5.5, 97.2, -8.2), (8.6, 95.0, -8.3), (11.6, 91.6, -7.1), (13.7, 87.6, -5.0), (14.45, 83.6, -2.7)], [(4.1, 94.9, -9.0), (7.3, 91.8, -9.6), (10.6, 88.2, -8.7), (13.1, 84.2, -6.0), (14.2, 80.3, -2.9)], [(2.7, 91.8, -9.2), (6.0, 88.3, -9.9), (9.4, 84.8, -9.1), (12.2, 81.0, -6.3), (13.7, 77.4, -3.0)], [(1.7, 88.6, -9.5), (4.8, 85.2, -9.7), (8.2, 81.6, -8.8), (11.3, 78.1, -6.1), (13.0, 74.6, -3.0)], [(0.95, 85.4, -8.7), (3.4, 82.2, -8.6), (6.7, 78.8, -7.9), (10.2, 75.3, -5.6), (12.4, 71.6, -2.8)]]
    return muscle_sheet(rows, [[0.4, 1.3, 1.6, 1.2, 0.4], [0.7, 2.3, 2.7, 2.0, 0.5], [0.8, 2.6, 3.1, 2.3, 0.6], [0.7, 2.4, 3.0, 2.2, 0.6], [0.4, 1.5, 2.0, 1.6, 0.5]], tendon=(0.03, [0.2, 0.16, 0.1, 0.06, 0.05]), fibres=(15, 0.12), edge=2.0)
def seat_middle():
    rows = [[(5.8, 96.6, -7.5), (8.0, 93.0, -6.7), (10.9, 88.6, -5.5), (13.7, 84.7, -3.6)], [(7.8, 99.0, -5.9), (10.0, 94.8, -5.2), (12.4, 89.6, -4.2), (14.1, 84.7, -2.9)], [(10.3, 99.9, -3.3), (12.0, 95.2, -3.0), (13.7, 90.0, -2.7), (14.6, 84.7, -2.3)], [(12.3, 98.8, -0.6), (13.4, 94.6, -0.5), (14.2, 89.8, -0.9), (14.8, 84.8, -1.6)], [(13.3, 96.8, 1.9), (13.6, 93.2, 1.6), (14.2, 89.2, 0.7), (14.8, 85.2, -0.9)]]
    return muscle_sheet(rows, [[0.4, 1.3, 1.4, 0.5], [0.5, 1.8, 2.1, 0.6], [0.5, 1.7, 2.0, 0.6], [0.45, 1.4, 1.6, 0.6], [0.35, 0.8, 1.0, 0.5]], tendon=(0.02, [0.2, 0.17, 0.15, 0.17, 0.2]), fibres=(13, 0.09), edge=1.0)
def seat_small():
    rows = [[(7.2, 92.4, -4.6), (9.5, 89.7, -3.9), (12.0, 87.0, -2.9), (14.0, 84.9, -1.6)], [(9.0, 95.4, -3.1), (11.0, 91.8, -2.7), (12.9, 88.2, -2.0), (14.3, 85.2, -1.2)], [(11.4, 96.2, -0.6), (12.4, 92.7, -0.6), (13.5, 88.8, -0.7), (14.5, 85.4, -0.8)], [(12.6, 94.6, 1.7), (12.7, 92.0, 1.6), (13.4, 88.7, 0.8), (14.5, 85.5, -0.4)]]
    return muscle_sheet(rows, [[0.3, 0.8, 1.0, 0.45], [0.4, 1.1, 1.3, 0.5], [0.4, 1.0, 1.2, 0.5], [0.3, 0.7, 0.9, 0.4]], tendon=(0.0, [0.24, 0.2, 0.18, 0.2]), fibres=(10, 0.07), edge=0.8)
def pear():
    rows = [[(2.7, 92.0, -5.6), (5.1, 91.1, -5.9), (8.0, 88.9, -5.2), (10.9, 86.8, -3.9), (13.1, 85.7, -2.3)], [(2.4, 90.3, -6.9), (4.9, 89.6, -6.4), (7.9, 88.0, -5.5), (10.8, 86.4, -4.1), (13.1, 85.6, -2.4)], [(2.2, 88.6, -7.6), (4.6, 88.2, -6.9), (7.7, 87.2, -5.6), (10.6, 86.1, -4.1), (13.0, 85.5, -2.45)]]
    return muscle_sheet(rows, [[0.4, 1.0, 1.1, 0.7, 0.4], [0.5, 1.4, 1.5, 0.9, 0.4], [0.35, 0.9, 1.0, 0.6, 0.35]], tendon=(0.0, 0.22), fibres=(6, 0.06), edge=0.7)
def window_inner():
    """obturator internus: a fan on the inner face of the pelvis that narrows, turns the corner at the lesser notch and crosses to the thigh bone"""
    rows = [[(2.35, 82.7, 1.6), (3.2, 82.3, -0.5), (4.3, 82.8, -3.0), (4.95, 84.5, -5.2)], [(2.3, 83.7, 2.0), (3.45, 83.7, -0.1), (4.35, 84.0, -2.8), (4.95, 84.85, -5.35)], [(2.75, 85.0, 1.9), (4.0, 85.1, 0.0), (4.6, 85.2, -2.6), (4.95, 85.2, -5.35)], [(4.0, 86.8, 1.2), (4.55, 87.1, -0.6), (4.75, 86.6, -2.9), (4.95, 85.55, -5.2)]]
    fan_ = muscle_sheet(rows, [[0.25, 0.5, 0.6, 0.5], [0.3, 0.6, 0.8, 0.6], [0.3, 0.6, 0.8, 0.6], [0.25, 0.45, 0.6, 0.5]], fibres=(8, 0.05), edge=0.6)
    cord = sweep([(4.85, 85.0, -5.1), (5.6, 85.0, -5.55), (7.2, 85.0, -5.3), (9.4, 84.9, -4.55), (11.8, 84.6, -2.9)], [0.55, 0.42, 0.36, 0.32, 0.3], [0.4, 0.3, 0.24, 0.2, 0.2], side=(0, 1, 0)); both_ = fan_.join(cord, k=0.4); return both_.toned(lambda p: (p[:, 0] > 5.6) | (p[:, 2] < -5.25))
def twin(high):
    line = [(4.75, 86.65, -5.3), (6.2, 86.25, -5.6), (8.2, 85.85, -5.05), (10.3, 85.4, -4.1), (12.1, 84.95, -2.8)] if high else [(5.9, 83.5, -6.0), (7.2, 83.9, -5.85), (8.9, 84.1, -5.05), (10.7, 84.2, -4.15), (12.1, 84.1, -3.0)]
    return sweep(line, [0.25, 0.5, 0.58, 0.45, 0.2], [0.2, 0.36, 0.4, 0.32, 0.18], side=(0, 1, 0), fibres=(6, 0.04), tendon=(0.05, 0.15))
def window_outer():
    rows = [[(3.3, 85.0, 2.6), (5.5, 84.9, 1.25), (7.6, 83.5, -1.9), (10.0, 83.6, -3.5), (11.9, 83.9, -3.2)], [(2.6, 83.4, 2.4), (5.15, 83.4, 0.5), (7.4, 82.9, -2.2), (9.9, 83.4, -3.7), (11.9, 83.8, -3.3)], [(3.3, 81.9, 0.3), (5.1, 82.0, -0.9), (7.3, 82.3, -2.6), (9.8, 83.2, -3.8), (11.9, 83.7, -3.35)]]
    return muscle_sheet(rows, [[0.4, 0.8, 0.7, 0.45, 0.3], [0.6, 1.4, 1.1, 0.6, 0.35], [0.4, 0.8, 0.7, 0.45, 0.3]], tendon=(0.0, 0.25), fibres=(6, 0.05), edge=0.6)
def square_thigh():
    rows = [[(6.6, 83.4, -4.6), (8.4, 83.4, -4.7), (10.3, 83.3, -4.5), (12.2, 83.0, -3.85)], [(6.6, 81.6, -4.4), (8.4, 81.5, -4.6), (10.3, 81.4, -4.4), (12.0, 81.2, -3.8)], [(6.4, 79.9, -3.9), (8.2, 79.7, -4.1), (10.1, 79.6, -4.0), (11.6, 79.4, -3.6)]]
    return muscle_sheet(rows, [[0.4, 0.7, 0.7, 0.35], [0.5, 0.95, 0.95, 0.4], [0.35, 0.6, 0.6, 0.35]], tendon=(0.05, 0.06), fibres=(7, 0.05), edge=0.5)


# ---- the floor of the pelvis: a funnel hung from the side walls, open in front for the urethra (and vagina), closing round the back passage
ARCH = [(1.75, 83.9, 2.7), (2.6, 84.2, 1.4), (3.3, 84.8, -0.8), (3.75, 85.7, -3.0), (4.1, 86.45, -4.65)]
def pubis_to_tail():
    rows = [[(0.75, 82.7, 2.9), (1.6, 82.65, 0.2), (2.05, 82.1, -2.0), (1.75, 81.7, -5.0), (0.9, 82.3, -6.95), (0.1, 82.8, -7.2)], [(1.1, 83.2, 2.8), (2.0, 83.0, 0.2), (2.4, 82.75, -2.2), (2.15, 82.6, -5.2), (1.1, 83.2, -7.15), (0.1, 83.5, -7.4)], [(1.6, 83.7, 2.6), (2.3, 83.6, 0.6), (2.9, 83.5, -2.5), (2.65, 83.6, -5.5), (1.4, 84.2, -7.6), (0.35, 84.4, -8.0)]]
    return muscle_sheet(rows, 0.3, edge=0.25, fibres=(7, 0.04), tendon=(0.04, 0.04)).keep(half((0.02, 0, 0), (-1, 0, 0)))
def hip_to_tail():
    rows = [[(2.8, 84.25, 0.7), (3.15, 83.5, -1.8), (3.15, 83.5, -4.4), (2.7, 84.1, -6.4), (0.9, 84.8, -7.85), (0.35, 84.9, -8.0)], [(3.3, 84.75, -0.9), (3.45, 84.3, -2.8), (3.3, 84.3, -5.0), (2.7, 84.9, -6.7), (1.0, 85.3, -7.95), (0.5, 85.3, -8.1)], [(3.7, 85.6, -2.9), (3.7, 85.3, -4.2), (3.5, 85.2, -5.5), (2.7, 85.6, -6.9), (1.4, 85.7, -7.85), (1.0, 85.7, -7.95)], [(3.95, 86.35, -4.45), (3.8, 86.1, -5.2), (3.45, 86.0, -6.0), (2.8, 86.2, -7.0), (1.8, 86.1, -7.75), (1.3, 86.0, -8.0)]]
    return muscle_sheet(rows, [0.22, 0.3, 0.32, 0.32, 0.26, 0.2], edge=0.25, fibres=(8, 0.04), tendon=(0.0, 0.05))
def sling():
    """puborectalis: the thick inner edge of the funnel, a loop from the pubis round behind the back passage that pulls it forward"""
    return sweep([(0.7, 82.6, 2.7), (1.4, 82.3, 0.6), (1.95, 81.6, -1.8), (1.75, 81.0, -4.4), (1.35, 81.1, -6.1), (0.65, 81.3, -6.85), (0.0, 81.4, -7.0)], [0.16, 0.24, 0.3, 0.34, 0.32, 0.3, 0.3], [0.3, 0.42, 0.5, 0.55, 0.55, 0.52, 0.5], side=(1, 0, 0), fibres=(6, 0.03)).keep(half((0.02, 0, 0), (-1, 0, 0)))
def tail_muscle():
    rows = [[(4.3, 87.05, -4.85), (3.15, 87.6, -5.95), (1.9, 88.0, -7.1)], [(4.3, 86.8, -4.85), (2.95, 86.8, -6.15), (1.45, 86.6, -7.35)], [(4.25, 86.55, -4.8), (2.75, 86.0, -6.3), (1.05, 85.3, -7.5)]]
    return muscle_sheet(rows, 0.32, edge=0.25, fibres=(5, 0.04), tendon=(0.08, 0.05))
def anal_ring():
    """the outer ring muscle: three rolls round the end of the back passage, one above the other, drawn out behind toward the tailbone"""
    c = vec(0, 79.9, -5.55); rolls = [ring(c + vec(0, up, back), (0, 1, 0.15), r, t) for up, back, r, t in ((-0.4, 0.0, 0.95, 0.27), (0.2, -0.02, 1.15, 0.33), (0.8, -0.05, 1.2, 0.3))]
    return join(*rolls, sweep([(0, 79.9, -6.5), (0, 80.4, -6.95), (0, 80.8, -7.2)], [0.4, 0.3, 0.2], [0.3, 0.25, 0.15]), k=0.3).keep(half((0.02, 0, 0), (-1, 0, 0)))


# ---- bursae: thin slippery cushions where a tendon slides
BURSAE = {  # name: centre, the way it faces, half-length, half-width, half-thickness, group
    'Left bursa of piriformis': ((12.45, 85.35, -2.2), (-0.35, -0.6, -0.7), 0.5, 0.38, 0.14, 'pelvis'), 'Left coracobrachial bursa': ((14.7, 137.7, -1.0), (0.4, 0.1, 0.9), 0.95, 0.7, 0.16, 'trunk'), 'Left intermuscular gluteal bursae': ((10.6, 76.5, -3.75), (0.2, 0.1, -1), 1.35, 0.5, 0.17, 'pelvis'),
    'Left sciatic bursa of gluteus maximus': ((6.1, 81.2, -6.15), (0.1, -0.2, -1), 1.2, 1.15, 0.2, 'pelvis'), 'Left sciatic bursa of obturator internus': ((5.3, 85.0, -5.05), (-0.5, 0, -0.85), 0.85, 0.6, 0.15, 'pelvis'),
    'Left subtendinous bursa of obturator internus': ((10.8, 84.6, -3.35), (0.4, 0.1, -0.9), 0.6, 0.36, 0.13, 'pelvis'), 'Left subtendinous bursa of trapezius': ((9.6, 138.4, -10.75), (0.1, 0.2, -1), 1.6, 0.75, 0.16, 'trunk')}
def cushion(centre, way, long, wide, thick):
    across_ = unit(numpy.cross(way, (0, 1, 0.01))) if abs(unit(way)[1]) < 0.9 else vec(1, 0, 0); return ellipsoid(centre, (long, wide, thick), axes=[across_, numpy.cross(unit(way), across_), way]).rough(0.02, 0.7, 5)


# ---- hers: the thin muscles round the opening (places from pelvis.py, in his frame)
def round_opening(): return sweep([(0.32, 80.2, -2.2), (1.2, 80.25, -1.2), (1.6, 80.4, 0.1), (1.2, 80.8, 1.35), (0.35, 81.7, 2.6)], [0.2, 0.22, 0.2, 0.16, 0.1], [0.4, 0.62, 0.62, 0.45, 0.2], side=(1, 0, 0), fibres=(5, 0.03), tendon=(0.05, 0.1))
def over_crus(): return sweep([(4.35, 79.45, -2.2), (3.65, 79.75, -0.9), (2.5, 80.2, 0.2), (1.3, 80.85, 1.35), (0.5, 81.5, 2.3)], [0.4, 0.62, 0.62, 0.52, 0.2], [0.3, 0.58, 0.6, 0.5, 0.18], side=(0.5, 0.8, 0), fibres=(6, 0.04), tendon=(0.08, 0.12))


def add(body):
    loose = r'intertransverse|costotransverse|radiate|intra-articular|Ligamenta flava|longitudinal|membrane|frenula'          # thin bands these muscles touch anyway
    drawn = {}          # every muscle as drawn, before it is cut: what lies over it is cut against this, which keeps the asking short
    def m(name, shape, group, gap=0.03, under=(), but=loose, **more):
        drawn[name] = shape; deep = [drawn[n] if n in drawn else body.parts[n]['shape'] for n in under]; return body.add(name, fit(shape, body.near(shape, but=but) + deep, gap), 'muscles', group, **more)
    have = lambda *names: tuple(n for n in names if n in body.parts); chest_, trunk, pelvis = 'chest', 'trunk', 'pelvis'
    # ---- between and inside the ribs. They and the ribs share one layer, so no more than the ribs is cut from them
    thin = dict(voxel=0.08, gap=0.02, but=loose + '|scapula')
    m('Left subclavius', under_collarbone(), chest_, but=loose + '|costoclavicular', voxel=0.06)
    m('Left innermost intercostal muscles', spaces(1, 11, 0.26, 0.72, -0.70, 0.21, 1, range(2, 11)), chest_, **thin); m('Left internal intercostal muscles', spaces(1, 11, 0.24, 1.0, -0.49, 0.19, 1, cartilage=True), chest_, under=('Left subclavius',), **thin); m('Left external intercostal muscles', spaces(1, 11, 0.12, 0.97, -0.18, 0.21, -1), chest_, under=('Left subclavius',), **thin); between = ('Left internal intercostal muscles', 'Left external intercostal muscles')
    m('Left transversus thoracis', below_breastbone(), chest_, voxel=0.07)

    # ---- the short muscles of the back, deepest first
    short = dict(voxel=0.06)
    m('Left rotatores', turners(), trunk, **short); m('Left interspinales lumborum muscles', between_lumbar_spines(), trunk, **short); m('Left ventral parts of lateral intertransversarii lumborum muscles', between_lumbar_wings(True), trunk, **short); m('Left dorsal parts of lateral intertransversarii lumborum muscles', between_lumbar_wings(False), trunk, **short)
    m('Left levatores breves costarum', rib_lifters(1), trunk, **short); m('Left levatores longi costarum', rib_lifters(2), trunk, under=('Left levatores breves costarum',), **short)
    few = ('Left rotatores', 'Left interspinales lumborum muscles', 'Left dorsal parts of lateral intertransversarii lumborum muscles')
    m('Left multifidus lumborum', many_parted((18, 19, 20, 21, 22, 23), 0.5), trunk, under=few, voxel=0.07); m('Left multifidus thoracis', many_parted(range(8, 18), 0.3), trunk, under=few + ('Left multifidus lumborum',), **short)
    deep = few + ('Left multifidus lumborum', 'Left multifidus thoracis'); m('Left semispinalis thoracis', half_spine(), trunk, under=deep, voxel=0.07)
    deep += ('Left semispinalis thoracis', 'Left levatores breves costarum', 'Left levatores longi costarum')
    m('Left quadratus lumborum', square_loin(), trunk, but=(), under=('Left dorsal parts of lateral intertransversarii lumborum muscles', 'Left ventral parts of lateral intertransversarii lumborum muscles'))
    # ---- the three columns
    m('Left spinalis thoracis', spine_column(), trunk, under=deep, voxel=0.065); m('Left longissimus thoracis', longest(), trunk, under=deep + between + ('Left spinalis thoracis', 'Left quadratus lumborum')); columns = ('Left spinalis thoracis', 'Left longissimus thoracis')
    m('Left iliocostalis lumborum', rib_column_low(), chest_, under=deep + between + columns + ('Left quadratus lumborum',)); columns += ('Left iliocostalis lumborum',)
    m('Left iliocostalis thoracis', rib_column_middle(), chest_, under=deep + between + columns, voxel=0.07); columns += ('Left iliocostalis thoracis',); m('Left iliocostalis cervicis', rib_column_neck(), chest_, under=deep + between + columns, voxel=0.06); columns += ('Left iliocostalis cervicis',)
    m('Left serratus posterior superior', saw_upper(), chest_, under=columns + deep + between, voxel=0.07); m('Left serratus posterior inferior', saw_lower(), chest_, under=columns + deep + between, voxel=0.07); saws = ('Left serratus posterior superior', 'Left serratus posterior inferior')

    # ---- behind and round the belly
    m('Left psoas major', loin(), pelvis, under=('Left quadratus lumborum', 'Left ventral parts of lateral intertransversarii lumborum muscles')); m('Left iliacus', hip_bowl(), pelvis, under=('Left psoas major',))
    ribs = dict(gap=0.02); m('Left transversus abdominis', across(), trunk, under=('Left quadratus lumborum',), **ribs); m('Left internal oblique', inner_oblique(), pelvis, **ribs); m('Left rectus abdominis', rectus(), trunk, **ribs); m('Left pyramidalis', pyramidal(), pelvis, voxel=0.07)
    both = lambda *names: [s for n in names for s in (drawn[n], drawn[n].mirror())]
    body.add('Diaphragm', fit(diaphragm(), body.near(ellipsoid((0, 115, 0), (14, 13, 11)), but=r'(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh) rib|costal|sternum|Xiphoid|Manubrium') + both('Left quadratus lumborum', 'Left transversus abdominis')), 'muscles', chest_, voxel=0.11)
    body.add('Left inguinal ligament', fit(sweep(INGUINAL, [0.3, 0.26, 0.26, 0.28, 0.35], [0.2, 0.2, 0.2, 0.2, 0.18], side=(0.3, 0.9, 0)), body.near(ball((7, 90, 5), 7)) + [drawn['Left rectus abdominis'], drawn['Left pyramidalis']]).toned(True), 'muscles', pelvis, voxel=0.06)
    # rectus and pyramidalis share a sheath: the small one lies in front
    body.parts['Left rectus abdominis']['shape'] = body.parts['Left rectus abdominis']['shape'].cut(drawn['Left pyramidalis'].grow(0.02)); body.parts['Right rectus abdominis']['shape'] = body.parts['Left rectus abdominis']['shape'].mirror()
    m('Left external oblique', outer_oblique(), trunk, under=('Left inguinal ligament',), **ribs)
    body.add('Linea alba', fit(white_line(), body.near(ellipsoid((0, 104, 9), (2, 20, 3))) + both('Left rectus abdominis', 'Left pyramidalis', 'Left external oblique', 'Left internal oblique', 'Left transversus abdominis'), 0.02), 'muscles', pelvis, voxel=0.07)

    # ---- the shoulder and the chest
    m('Left serratus anterior', serratus(), chest_, under=columns + saws + between + ('Left external oblique', 'Left subclavius'))
    behind = [body.parts['Left scapula']['shape'].move(step * vec(0.57, 0, -0.82)).keep(half((12.2, 0, 0), (1, 0, 0))) for step in numpy.arange(0.2, 1.3, 0.2)]  # the thin blade, moved back step by step: nothing of subscapularis comes out behind it
    m('Left subscapularis', subscapular().cut(*behind), chest_, gap=0.0, under=columns + saws + ('Left serratus anterior',) + have('Left articular capsule of glenohumeral joint', 'Left inferior glenohumeral ligament', 'Left middle glenohumeral ligament', 'Left superior glenohumeral ligament', 'Left glenoid labrum')); m('Left levator scapulae', levator(), chest_, under=columns + saws + ('Left serratus anterior',), voxel=0.07)
    m('Left rhomboid major', rhomboid_large(), trunk, under=columns + saws + ('Left levator scapulae', 'Left serratus anterior'))
    m('Left latissimus dorsi', latissimus(), trunk, under=columns + saws + between + ('Left serratus anterior', 'Left external oblique', 'Left internal oblique', 'Left transversus abdominis', 'Left quadratus lumborum', 'Left rhomboid major'), voxel=0.095)
    m('Descending part of left trapezius', trapezius_low(), trunk, under=columns + saws + ('Left rhomboid major', 'Left latissimus dorsi'))
    m('Left pectoralis minor', pectoral_small(), chest_, under=between + ('Left serratus anterior', 'Left external oblique')); front_ = between + have('Left external intercostal membrane') + ('Left pectoralis minor', 'Left rectus abdominis', 'Left external oblique', 'Left internal oblique', 'Left serratus anterior', 'Left subclavius')
    m('Sternocostal part of left pectoralis major', pectoral_breastbone(), chest_, under=front_, voxel=0.095); m('Clavicular part of left pectoralis major', pectoral_collarbone(), chest_, under=front_ + ('Sternocostal part of left pectoralis major',)); m('Abdominal part of left pectoralis major', pectoral_belly(), chest_, under=front_ + ('Sternocostal part of left pectoralis major', 'Left latissimus dorsi'))

    # ---- the pelvis: its floor, the muscles that leave it, and the seat
    floor = dict(voxel=0.07); organs = have('Rectum', 'Corpus cavernosum of penis'); m('Left obturator internus', window_inner(), pelvis, but=()); m('Left tendinous arch of levator ani', tube(ARCH, [0.12, 0.17, 0.18, 0.17, 0.12]).toned(True), pelvis, under=('Left obturator internus',), voxel=0.05)
    m('Left coccygeus', tail_muscle(), pelvis, **floor); m('Left iliococcygeus', hip_to_tail(), pelvis, under=('Left obturator internus', 'Left tendinous arch of levator ani', 'Left coccygeus') + organs, **floor); m('Left pubococcygeus', pubis_to_tail(), pelvis, under=('Left obturator internus', 'Left tendinous arch of levator ani', 'Left iliococcygeus', 'Left coccygeus') + organs, **floor)
    m('Left puborectalis', sling(), pelvis, under=('Left pubococcygeus', 'Left iliococcygeus') + organs, **floor); m('Left external anal sphincter', anal_ring(), pelvis, under=('Left puborectalis', 'Left pubococcygeus') + organs, **floor)
    slip = sweep([(0.0, 80.45, -3.3), (1.8, 80.3, -3.3), (4.2, 80.2, -3.5)], [0.3, 0.26, 0.3], [0.2, 0.17, 0.18], side=(0, 1, 0), fibres=(5, 0.03), tendon=(0, 0.1)); ring_ = drawn['Left external anal sphincter']; slip = slip.join(slip.mirror(), k=0.1)
    body.add('Superficial perineal muscle', fit(slip, body.near(slip) + [ring_, ring_.mirror(), drawn['Left puborectalis'], drawn['Left puborectalis'].mirror()] + [body.parts[n]['shape'] for n in organs]), 'muscles', pelvis, voxel=0.05)
    m('Left piriformis', pear(), pelvis, under=('Left coccygeus',)); m('Left gemellus superior', twin(True), pelvis, under=('Left obturator internus', 'Left piriformis'), voxel=0.07); m('Left gemellus inferior', twin(False), pelvis, under=('Left obturator internus',), voxel=0.07)
    m('Left obturator externus', window_outer(), pelvis, but=(), under=have('Left transverse acetabular ligament') + ('Left gemellus inferior', 'Left obturator internus')); m('Left quadratus femoris', square_thigh(), pelvis, under=('Left gemellus inferior', 'Left obturator externus'))
    turners_ = ('Left piriformis', 'Left gemellus superior', 'Left gemellus inferior', 'Left obturator internus', 'Left quadratus femoris'); m('Left gluteus minimus', seat_small(), pelvis, under=turners_); m('Left gluteus medius', seat_middle(), pelvis, under=turners_ + ('Left gluteus minimus',)); m('Left gluteus maximus', seat_large(), pelvis, under=turners_ + ('Left gluteus medius', 'Left coccygeus', 'Left longissimus thoracis', 'Left iliocostalis lumborum', 'Left multifidus lumborum'), voxel=0.11)
    under = {'Left bursa of piriformis': ('Left piriformis', 'Left gemellus superior'), 'Left coracobrachial bursa': ('Left subscapularis',), 'Left subtendinous bursa of obturator internus': ('Left obturator internus',), 'Left sciatic bursa of obturator internus': ('Left obturator internus',), 'Left sciatic bursa of gluteus maximus': ('Left gluteus maximus',), 'Left intermuscular gluteal bursae': ('Left gluteus maximus',), 'Left subtendinous bursa of trapezius': ('Descending part of left trapezius',)}
    for name, (*shape, group) in BURSAE.items(): m(name, cushion(*shape), group, under=under[name], voxel=0.04)

    # ---- hers
    hers = dict(only='female', voxel=0.05); m('Left bulbospongiosus', round_opening(), pelvis, under=have('Left bulb of vestibule', 'Vagina', 'Left crus of clitoris', 'Body of clitoris', 'Left greater vestibular gland'), **hers); m('Left ischiocavernosus', over_crus(), pelvis, under=have('Left crus of clitoris') + ('Left bulbospongiosus',), **hers)
    knot = join(ellipsoid((0, 80.35, -2.75), (0.85, 0.75, 0.55)), ellipsoid((0, 80.9, -3.0), (0.6, 0.7, 0.4)), k=0.4); body.add('Perineal body', fit(knot, [body.parts[n]['shape'] for n in have('Vagina', 'Rectum', 'Left bulbospongiosus', 'Right bulbospongiosus') + ('Superficial perineal muscle',)]), 'muscles', pelvis, only='female', voxel=0.05)
