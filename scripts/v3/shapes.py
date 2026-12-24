# The modelling toolkit: solids written as distance fields. Every shape in version 3 is made with these few functions
# from numbers typed in by us; nothing here reads a mesh.
#
# A Shape is a function from points (N, 3) to a signed distance in cm (negative inside), with the box it lies in.
# Units are centimetres: +x the body's left, +y up, +z the front.
import numpy
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

FAR = 1e3


def vec(*v): return numpy.asarray(v[0] if len(v) == 1 else v, dtype=numpy.float64)
def unit(v): v = vec(v); return v / (numpy.linalg.norm(v) or 1)


class Shape:
    """f: points -> signed distance; lo, hi: the box it lies in; tone: points -> True where it is tendon (on a muscle) or cartilage (on a bone)."""

    def __init__(self, f, lo, hi, tone=None):
        self.f, self.lo, self.hi, self.tone = f, vec(lo), vec(hi), tone

    def __call__(self, p): return self.f(p)

    # joining and cutting; k is the width in cm over which the two run into each other (0: a sharp edge)
    def join(self, *others, k=0.0):
        shape = self
        for other in others: shape = _join(shape, other, k)
        return shape
    def cut(self, *others, k=0.0):
        shape = self
        for other in others: shape = _cut(shape, other, k)
        return shape
    def keep(self, other, k=0.0):
        a, b = self, other
        return Shape(lambda p: _smooth_max(a.f(p), b.f(p), k), numpy.maximum(a.lo, b.lo), numpy.minimum(a.hi, b.hi), a.tone)
    __or__ = lambda self, other: self.join(other)
    __sub__ = lambda self, other: self.cut(other)
    __and__ = lambda self, other: self.keep(other)

    def grow(self, by): return Shape(lambda p: self.f(p) - by, self.lo - by, self.hi + by, self.tone)
    def shell(self, thickness):
        """a wall of this thickness, lying inside the surface"""
        return Shape(lambda p: (lambda d: numpy.maximum(d, -d - thickness))(self.f(p)), self.lo, self.hi, self.tone)
    def toned(self, tone): return Shape(self.f, self.lo, self.hi, tone if callable(tone) else (lambda p: numpy.full(len(p), bool(tone))))

    def move(self, by):
        by = vec(by); return Shape(lambda p: self.f(p - by), self.lo + by, self.hi + by, self.tone and (lambda p: self.tone(p - by)))
    def turn(self, axis, degrees, about=(0, 0, 0)):
        m, c = rotation(axis, degrees), vec(about); back = lambda p: (p - c) @ m + c   # the inverse turn, for row vectors
        corners = _corners(self.lo, self.hi) - c; turned = corners @ m.T + c
        return Shape(lambda p: self.f(back(p)), turned.min(0), turned.max(0), self.tone and (lambda p: self.tone(back(p))))
    def scale(self, by, about=(0, 0, 0)):
        by, c = numpy.broadcast_to(vec(by), 3), vec(about); small = by.min()
        return Shape(lambda p: self.f((p - c) / by + c) * small, (self.lo - c) * by + c, (self.hi - c) * by + c, self.tone and (lambda p: self.tone((p - c) / by + c)))
    def mirror(self):
        flip = numpy.array([-1.0, 1, 1])
        return Shape(lambda p: self.f(p * flip), vec(-self.hi[0], *self.lo[1:]), vec(-self.lo[0], *self.hi[1:]), self.tone and (lambda p: self.tone(p * flip)))
    def warp(self, back, margin=1.0):
        """bend the shape: back(points) says where in the unbent shape each point of the bent one comes from"""
        return Shape(lambda p: self.f(back(p)), self.lo - margin, self.hi + margin, self.tone and (lambda p: self.tone(back(p))))
    def rough(self, amount, size, seed=0):
        """a surface that is not perfectly smooth: bumps of this height and size, for bone and glands"""
        return Shape(lambda p: self.f(p) + amount * noise(p / size, seed), self.lo - amount, self.hi + amount, self.tone)


def _corners(lo, hi): return numpy.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
def rotation(axis, degrees):
    a, t = unit(axis), numpy.radians(degrees); x = numpy.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return numpy.eye(3) + numpy.sin(t) * x + (1 - numpy.cos(t)) * (x @ x)
def _smooth_min(a, b, k):
    if k <= 0: return numpy.minimum(a, b)
    h = numpy.maximum(k - numpy.abs(a - b), 0) / k; return numpy.minimum(a, b) - h * h * k / 4
def _smooth_max(a, b, k): return -_smooth_min(-a, -b, k)
def outside(p, lo, hi): return numpy.linalg.norm(numpy.maximum(numpy.maximum(lo - p, p - hi), 0), axis=1)

def _near(shape, p, reach):
    """the shape's distance where it matters; farther than reach outside its box, the distance to the box (no need to ask it).
    Outside the box the answer is never less than the way to the box: the fields of flat shapes read too near from afar, which showed as seams"""
    away = outside(p, shape.lo, shape.hi); close = away <= reach
    d = away.copy()
    if close.any(): own = shape.f(p if close.all() else p[close]); d[close] = numpy.where(away[close] > 0, numpy.maximum(own, away[close]), own)
    return d
def _join(a, b, k):
    reach = k + 3.2   # true distances this far out: a wider blend around this one (a mirrored pair joined to a head, k up to 3) needs them, or seams show at the boxes
    f = lambda p: _smooth_min(_near(a, p, reach), _near(b, p, reach), k)
    tone = None
    if a.tone or b.tone:
        no = lambda p: numpy.zeros(len(p), bool)
        def tone(p): return numpy.where(_near(a, p, reach) <= _near(b, p, reach), (a.tone or no)(p), (b.tone or no)(p))
    return Shape(f, numpy.minimum(a.lo, b.lo) - k / 4, numpy.maximum(a.hi, b.hi) + k / 4, tone)
def _cut(a, b, k): return Shape(lambda p: _smooth_max(a.f(p), -_near(b, p, k + 0.6), k), a.lo, a.hi, a.tone)
def join(*shapes, k=0.0): shapes = [s for s in (shapes[0] if len(shapes) == 1 and isinstance(shapes[0], (list, tuple)) else shapes)]; return shapes[0].join(*shapes[1:], k=k)


# ---- noise: smooth bumps from a few crossed waves
def noise(p, seed=0):
    r = numpy.random.default_rng(seed); out = numpy.zeros(len(p))
    for _ in range(7): w = r.normal(size=3); w *= r.uniform(0.7, 1.6) * 2 * numpy.pi / numpy.linalg.norm(w); out += numpy.sin(p @ w + r.uniform(0, 7))
    return out / 4.0


# ---- simple solids
def frame(along, side=(1, 0, 0)):
    """three axes as rows: side (made square to along), the third, along"""
    t = unit(along); s = vec(side) - numpy.dot(side, t) * t
    if numpy.linalg.norm(s) < 1e-6: s = numpy.cross(t, [0.3, 0.5, 0.8])
    s = unit(s); return numpy.array([s, numpy.cross(t, s), t])

def _ellipsoid_distance(q, r):
    k0 = numpy.linalg.norm(q / r, axis=1); k1 = numpy.linalg.norm(q / (r * r), axis=1)
    return numpy.maximum(numpy.where(k1 > 1e-9, k0 * (k0 - 1) / numpy.maximum(k1, 1e-9), -numpy.min(r)), -numpy.min(r))   # never deeper than the smallest radius
def ellipsoid(centre, radii, axes=None):
    """axes: rows, the directions of the three radii (default x, y, z)"""
    c, r = vec(centre), vec(radii); m = numpy.eye(3) if axes is None else numpy.array([unit(a) for a in axes])
    reach = numpy.sqrt(((m * r[:, None]) ** 2).sum(0)); return Shape(lambda p: _ellipsoid_distance((p - c) @ m.T, r), c - reach, c + reach)
def ball(centre, radius): c = vec(centre); return Shape(lambda p: numpy.linalg.norm(p - c, axis=1) - radius, c - radius, c + radius)
def box(centre, half, axes=None, round=0.0):
    c, h = vec(centre), vec(half) - round; m = numpy.eye(3) if axes is None else numpy.array([unit(a) for a in axes])
    def f(p): q = numpy.abs((p - c) @ m.T) - h; return numpy.linalg.norm(numpy.maximum(q, 0), axis=1) + numpy.minimum(q.max(1), 0) - round
    reach = numpy.abs(m * (h + round)[:, None]).sum(0); return Shape(f, c - reach, c + reach)
def cone(a, b, ra, rb):
    """a rod with round ends, ra thick at a and rb at b"""
    a, b = vec(a), vec(b); ab = b - a; n = ab @ ab
    def f(p): t = numpy.clip((p - a) @ ab / n, 0, 1); return numpy.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + t * (rb - ra))
    return Shape(f, numpy.minimum(a - ra, b - rb), numpy.maximum(a + ra, b + rb))
def disc(centre, normal, radius, half, round=0.1):
    """a round slab: a cylinder with rounded rims"""
    c, n = vec(centre), unit(normal)
    def f(p):
        h = (p - c) @ n; r = numpy.linalg.norm(p - c - h[:, None] * n, axis=1); q = numpy.stack([r - radius + round, numpy.abs(h) - half + round], 1)
        return numpy.linalg.norm(numpy.maximum(q, 0), axis=1) + numpy.minimum(q.max(1), 0) - round
    reach = radius * numpy.sqrt(numpy.maximum(1 - n * n, 0)) + half * numpy.abs(n); return Shape(f, c - reach, c + reach)
def ring(centre, normal, radius, thick):
    """a torus"""
    c, n = vec(centre), unit(normal)
    def f(p): h = (p - c) @ n; r = numpy.linalg.norm(p - c - h[:, None] * n, axis=1); return numpy.hypot(r - radius, h) - thick
    return Shape(f, c - radius - thick, c + radius + thick)
def half(point, normal):
    """everything behind a plane (on the side the normal points away from): for cutting"""
    c, n = vec(point), unit(normal); return Shape(lambda p: (p - c) @ n, [-FAR] * 3, [FAR] * 3)


# ---- curves
def curve(points, count=None, step=0.12):
    """a smooth line through the points: (samples, how far along each is 0..1, its direction)"""
    pts = numpy.asarray(points, float)
    if len(pts) == 1: pts = numpy.vstack([pts, pts + 1e-3])
    gaps = numpy.maximum(numpy.linalg.norm(numpy.diff(pts, axis=0), axis=1), 1e-6) ** 0.5   # centripetal: no loops between uneven points
    u = numpy.concatenate([[0], numpy.cumsum(gaps)]); spline = CubicSpline(u, pts, bc_type='natural') if len(pts) > 2 else None
    at = lambda v: spline(v) if spline else pts[0] + (pts[1] - pts[0]) * (v / u[-1])[:, None]
    fine = at(numpy.linspace(0, u[-1], max(200, 40 * len(pts)))); along = numpy.concatenate([[0], numpy.cumsum(numpy.linalg.norm(numpy.diff(fine, axis=0), axis=1))])
    n = count or int(max(24, min(1500, along[-1] / step))); s = numpy.linspace(0, along[-1], n)
    line = numpy.stack([numpy.interp(s, along, fine[:, c]) for c in range(3)], 1); way = numpy.gradient(line, axis=0)
    return line, s / along[-1], way / numpy.maximum(numpy.linalg.norm(way, axis=1, keepdims=True), 1e-9)
def stations(points):
    """how far along the curve (0..1) each of its given points lies"""
    line, s, _ = curve(points, count=800); return s[numpy.maximum.accumulate(cKDTree(line).query(numpy.asarray(points, float))[1])]
def spread(values, at, s):
    """values given at some places along, smoothly in between (no overshoot)"""
    values = numpy.atleast_1d(numpy.asarray(values, float))
    if len(values) == 1: return numpy.full(len(s), values[0])
    at = numpy.linspace(0, 1, len(values)) if at is None else numpy.asarray(at, float)
    keep = numpy.concatenate([[True], numpy.diff(at) > 1e-6]); return PchipInterpolator(at[keep], values[keep], extrapolate=True)(numpy.clip(s, at[0], at[-1])) if keep.sum() > 1 else numpy.full(len(s), values[0])

def sweep(points, wide, deep=None, side=(1, 0, 0), at=None, power=2.0, three=0.0, phase=0.0, roll=0.0, fibres=None, tendon=None, cap=0.6, step=0.12):
    """A solid drawn along a curve through points.
    wide, deep: half-widths of the cross-section, across `side` and square to it: one number, or one a point (or a place in `at`, 0..1)
    power: 2 an ellipse, above it squarer; three: 0..0.3, how three-sided it is (a tibia), with a corner at `phase` degrees from side
    roll: degrees the section turns along the way (one number a place, like wide)
    fibres: (count, depth): grooves along a muscle; tendon: (a, b): the shares of its length at the start and the end that are tendon
    cap: how far the round ends stand out, as a share of the end's half-width"""
    line, s, way = curve(points, step=step); own = stations(points) if at is None else at
    def values(v): v = numpy.atleast_1d(v); return spread(v, own if len(v) == len(own) else None, s)
    a = values(wide); b = a if deep is None else values(deep); n, th, ph, ro = values(power), values(three), numpy.radians(phase), numpy.radians(values(roll))
    side = numpy.asarray(side, float); sides = numpy.broadcast_to(side, line.shape) if side.ndim == 1 else numpy.stack([spread(side[:, c], own if len(side) == len(own) else None, s) for c in range(3)], 1)
    u = sides - (sides * way).sum(1, keepdims=True) * way; short = numpy.linalg.norm(u, axis=1) < 1e-3
    if short.any(): u[short] = numpy.cross(way[short], [0.31, 0.52, 0.8])
    u /= numpy.linalg.norm(u, axis=1, keepdims=True); v = numpy.cross(way, u)
    u, v = u * numpy.cos(ro)[:, None] + v * numpy.sin(ro)[:, None], v * numpy.cos(ro)[:, None] - u * numpy.sin(ro)[:, None]
    tree = cKDTree(line); gap = numpy.linalg.norm(line[1] - line[0]); last = len(line) - 1
    def place(p):
        i = tree.query(p)[1]; d = p - line[i]; t = (d * way[i]).sum(1); within = numpy.clip(t, -gap / 2, gap / 2)
        within = numpy.where(i == 0, numpy.clip(t, 0, gap), numpy.where(i == last, numpy.clip(t, -gap, 0), within)); over = numpy.where((i == 0) | (i == last), t - within, 0)
        j = numpy.clip(i + numpy.sign(within).astype(int), 0, last); w = numpy.abs(within) / gap
        mix = lambda q: q[i] * (1 - w) + q[j] * w
        return i, d, over, mix, s[i] + within / gap / last
    def f(p):
        i, d, over, mix, along = place(p); x, y, ra, rb, e = (d * u[i]).sum(1), (d * v[i]).sum(1), mix(a), mix(b), mix(n)
        if th.any() or fibres:
            angle = numpy.arctan2(y / rb, x / ra); swell = 1 + mix(th) * numpy.cos(3 * (angle - ph))
            if fibres: swell = swell - fibres[1] / numpy.minimum(ra, rb).clip(0.05) * (0.5 + 0.5 * numpy.cos(fibres[0] * angle + 5 * along)) * numpy.clip(numpy.minimum(along, 1 - along) * 12, 0, 1)
            ra, rb = ra * swell, rb * swell
        z = over / numpy.maximum(cap * numpy.minimum(ra, rb), 0.02)
        round2 = numpy.all(e == 2) if len(e) else True
        k0 = numpy.sqrt((x / ra) ** 2 + (y / rb) ** 2 + z * z) if round2 else ((numpy.abs(x / ra) ** e + numpy.abs(y / rb) ** e) ** (2 / e) + z * z) ** 0.5
        k1 = numpy.sqrt((x / ra ** 2) ** 2 + (y / rb ** 2) ** 2 + (z / numpy.maximum(cap * numpy.minimum(ra, rb), 0.02)) ** 2)
        return numpy.maximum(numpy.where(k1 > 1e-6, k0 * (k0 - 1) / numpy.maximum(k1, 1e-6), -numpy.minimum(ra, rb)), -numpy.minimum(ra, rb))   # never deeper than the thinner half-width, or mesh() takes a flat band for solid and skips it
    tone = None
    if tendon:
        def tone(p): along = place(p)[4]; return (along < tendon[0]) | (along > 1 - tendon[1])
    big = (numpy.maximum(a, b) * (1 + 1.2 * numpy.abs(th)) * 1.2 + 0.02)[:, None]; return Shape(f, (line - big).min(0), (line + big).max(0), tone)
def tube(points, radius, at=None, step=0.12): return sweep(points, radius, at=at, step=step, cap=1.0)

def sheet(rows, thick, tendon=None, fibres=None, along=None, across=None, edge=None):
    """A flat solid: a skin of muscle, a membrane, a leaf. rows: lines of points side by side (each from origin to insertion, all with as many points);
    the surface runs smoothly through them all. thick: full thickness, one number, a list along the rows, or a grid (rows x along)
    fibres: (how many grooves across, depth); tendon: (a, b): shares of the length at the start and end that are tendon (each may be a list, one a row)"""
    grid = numpy.asarray(rows, float); R, C = grid.shape[:2]
    lengths = numpy.linalg.norm(numpy.diff(grid, axis=1), axis=2).sum(1).max(), numpy.linalg.norm(numpy.diff(grid, axis=0), axis=2).sum(0).max()
    t = numpy.asarray(thick, float); full = numpy.broadcast_to(t if t.ndim != 1 else t[None, :], (R if t.ndim == 2 else 1, t.shape[-1] if t.ndim else 1)); step = max(0.07, min(0.25, full.max() * 0.6))
    n, m = along or int(numpy.clip(lengths[0] / step, 24, 260)), across or int(numpy.clip(lengths[1] / step, 16, 260))
    line = lambda g, count: numpy.stack([curve(r, count=count)[0] for r in g])
    fine = line(grid, n); fine = line(fine.transpose(1, 0, 2), m).transpose(1, 0, 2) if R > 1 else numpy.repeat(fine, m, 0)
    su, sv = numpy.linspace(0, 1, n), numpy.linspace(0, 1, m)
    th = numpy.stack([spread(row, None, su) for row in full]); th = numpy.stack([spread(th[:, c], None, sv) for c in range(n)], 1) if len(th) > 1 else numpy.repeat(th, m, 0)
    du, dv = numpy.gradient(fine, axis=1), numpy.gradient(fine, axis=0); normal = numpy.cross(du, dv); normal /= numpy.maximum(numpy.linalg.norm(normal, axis=2, keepdims=True), 1e-9)
    rim = numpy.minimum(numpy.minimum(sv, 1 - sv)[:, None] * lengths[1], numpy.minimum(su, 1 - su)[None, :] * lengths[0]); taper = edge if edge is not None else full.max()   # thinner toward its rim
    th = th * numpy.sqrt(numpy.clip(0.12 + rim / max(taper, 1e-3), 0, 1))
    pts, nor, thin = fine.reshape(-1, 3), normal.reshape(-1, 3), th.reshape(-1) / 2; U, V = numpy.tile(su, m), numpy.repeat(sv, n); tree = cKDTree(pts)
    def f(p):
        far, i = tree.query(p); d = p - pts[i]; h = numpy.abs((d * nor[i]).sum(1)); aside = numpy.sqrt(numpy.maximum(far * far - h * h, 0)); w = thin[i]
        if fibres: w = w - fibres[1] * (0.5 + 0.5 * numpy.cos(V[i] * fibres[0] * 2 * numpy.pi))
        return numpy.hypot(h, numpy.maximum(aside - step * 0.75, 0)) - w
    tone = None
    if tendon:
        ends = [numpy.interp(V, numpy.linspace(0, 1, numpy.size(e)), numpy.atleast_1d(e)) if numpy.size(e) > 1 else numpy.full(len(V), float(numpy.max(e))) for e in tendon]; mark = (U < ends[0]) | (U > 1 - ends[1])
        def tone(p): return mark[tree.query(p)[1]]
    big = th.max() / 2 + step; return Shape(f, pts.min(0) - big, pts.max(0) + big, tone)

def plate(outline, half_thick, origin=(0, 0, 0), right=(1, 0, 0), up=(0, 1, 0), round=None, smooth=True, bulge=None):
    """A slab cut to an outline drawn on a plane: outline: [(x, y)...] in cm along right and up from origin.
    bulge(x, y) -> how far the slab's middle stands off the plane there; half_thick: a number or a function of (x, y)"""
    o, r = vec(origin), unit(right); u = vec(up); u = unit(u - (u @ r) * r); n = numpy.cross(r, u); pts = numpy.asarray(outline, float)
    if smooth:
        closed = numpy.vstack([pts, pts[:1]]); gaps = numpy.maximum(numpy.linalg.norm(numpy.diff(closed, axis=0), axis=1), 1e-6) ** 0.5; t = numpy.concatenate([[0], numpy.cumsum(gaps)])
        pts = CubicSpline(t, closed, bc_type='periodic')(numpy.linspace(0, t[-1], 14 * len(pts) + 1)[:-1])
    a, b = pts, numpy.roll(pts, -1, 0); ab = b - a; size = (ab * ab).sum(1).clip(1e-12)
    def flat(q):
        out = numpy.empty(len(q))
        for start in range(0, len(q), 20000):
            w = q[start:start + 20000, None, :] - a[None]; along = numpy.clip((w * ab[None]).sum(2) / size, 0, 1); off = w - along[..., None] * ab[None]
            d = numpy.sqrt((off * off).sum(2).min(1)); y = q[start:start + 20000, 1][:, None]; x = q[start:start + 20000, 0][:, None]
            crosses = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0] - a[None, :, 0]) * (y - a[None, :, 1]) / numpy.where(ab[:, 1] == 0, 1e-12, ab[:, 1])[None] + a[None, :, 0])
            out[start:start + 20000] = numpy.where(crosses.sum(1) % 2 == 1, -d, d)
        return out
    thickness = half_thick if callable(half_thick) else (lambda x, y: numpy.full(len(x), float(half_thick)))
    def f(p):
        d = p - o; x, y, z = d @ r, d @ u, d @ n; h = thickness(x, y); z = z - (bulge(x, y) if bulge else 0); e = numpy.minimum(h * 0.95, h if round is None else round)
        q = numpy.stack([flat(numpy.stack([x, y], 1)) + e, numpy.abs(z) - h + e], 1); return numpy.linalg.norm(numpy.maximum(q, 0), axis=1) + numpy.minimum(q.max(1), 0) - e
    probe = numpy.vstack([pts, pts * 0.5 + pts.mean(0) * 0.5, pts.mean(0)[None]]); lift = bulge(probe[:, 0], probe[:, 1]) if bulge else numpy.zeros(len(probe)); h = float(thickness(probe[:, 0], probe[:, 1]).max()) + 0.3
    all3 = o + probe[:, :1] * r + probe[:, 1:2] * u; ends = numpy.vstack([all3 + (lift + h)[:, None] * n, all3 + (lift - h)[:, None] * n]); return Shape(f, ends.min(0) - 0.1, ends.max(0) + 0.1)


# ---- soft parts beside hard ones
def fit(shape, obstacles, gap=0.03, k=0.0):
    """the shape with whatever would run into the obstacles taken away"""
    near = [o for o in obstacles if (o.lo - gap <= shape.hi).all() and (o.hi + gap >= shape.lo).all()]
    return shape.cut(*[o.grow(gap) for o in near], k=k) if near else shape
def slope(shape, p, h=0.02):
    e = numpy.eye(3) * h; g = numpy.stack([shape.f(p + e[c]) - shape.f(p - e[c]) for c in range(3)], 1); return g / numpy.maximum(numpy.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def route(points, radius, obstacles, gap=0.05, rounds=12, fixed=()):
    """a vessel's or nerve's line, moved just clear of what it would run through; returns the denser line. fixed: ends to leave, 0 and/or -1"""
    line = curve(points, count=max(12, 4 * len(points)))[0]; r = float(numpy.max(radius)) + gap; hold = numpy.zeros(len(line), bool)
    for end in fixed: hold[end] = True
    near = [o for o in obstacles if (o.lo - r <= line.max(0)).all() and (o.hi + r >= line.min(0)).all()]
    for _ in range(rounds):
        moved = False
        for o in near:
            d = _near(o, line, r + 0.6); bad = (d < r) & ~hold
            if bad.any(): line[bad] += slope(o, line[bad]) * numpy.minimum(r - d[bad], 0.5)[:, None]; moved = True
        if not moved: break
        middle = line.copy(); middle[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:]); line = middle
    return line


# ---- from a field to a mesh
def mesh(shape, voxel, limit=60_000_000):
    """(points, triangles) of the surface, by marching cubes, asking the field only near the surface. A grid of more points than limit is worked in tiles"""
    from skimage.measure import marching_cubes
    lo, hi = shape.lo - 2.5 * voxel, shape.hi + 2.5 * voxel; block = 6; n = numpy.maximum(numpy.ceil((hi - lo) / voxel / block).astype(int), 1)
    if numpy.prod((n * block + 1).astype(float)) > limit: return _tiled(shape, voxel, lo, n, block)
    size = n * block + 1; middles = (numpy.stack(numpy.meshgrid(*[numpy.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) + 0.5) * block * voxel + lo
    d = numpy.concatenate([shape.f(part) for part in numpy.array_split(middles, max(1, len(middles) // 200000))]); reach = block * voxel * 0.8661
    field = numpy.repeat(numpy.repeat(numpy.repeat(numpy.where(d > 0, 1.0, -1.0).reshape(n), block, 0), block, 1), block, 2).astype(numpy.float32) * reach
    field = numpy.pad(field, ((0, 1),) * 3, mode='edge'); live = numpy.argwhere((numpy.abs(d) < reach * 1.9).reshape(n)); step = numpy.stack(numpy.meshgrid(*[numpy.arange(block + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
    for part in numpy.array_split(live, max(1, len(live) // 600)):
        if not len(part): continue
        at = (part[:, None, :] * block + step[None]).reshape(-1, 3); field[at[:, 0], at[:, 1], at[:, 2]] = shape.f(at * voxel + lo)
    if field.min() >= 0: raise ValueError('nothing of the shape is left')
    points, faces, _, _ = marching_cubes(field, 0.0); return points * voxel + lo, faces.astype(numpy.int64)   # wound so that the outside is out: a solid has a positive volume
def _tiled(shape, voxel, lo, n, block, tile=16):
    """mesh() for a large grid: the same grid, cut into tiles of 16 blocks a side, each meshed by itself where the surface passes and welded to its neighbours on the grid points they share"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from skimage.measure import marching_cubes
    ask = lambda p: numpy.concatenate([shape.f(part) for part in numpy.array_split(p, max(1, len(p) // 200000))])
    grid = lambda k: numpy.stack(numpy.meshgrid(*[numpy.arange(i) for i in numpy.broadcast_to(k, 3)], indexing='ij'), -1).reshape(-1, 3)
    # how far each block's middle is from the surface: asked first for groups of 16 blocks a side, then of 4, then for the blocks themselves, each only where the coarser answer is close
    d = numpy.zeros(n, numpy.float32); asked = numpy.ones((n + tile - 1) // tile, bool)
    for side, finer in ((tile, 4), (4, 1), (1, 0)):
        at = numpy.argwhere(asked)
        if not len(at): raise ValueError('nothing of the shape is left')
        near = ask((at + 0.5) * side * block * voxel + lo); close = numpy.abs(near) < side * block * voxel * 0.8661 * 1.9
        if side == 1: d[tuple(at.T)] = near; live = numpy.zeros(n, bool); live[tuple(at[close].T)] = True; continue
        for place, value in zip(at * side, near): d[tuple(slice(a, a + side) for a in place)] = value
        asked = numpy.zeros((n + finer - 1) // finer, bool); cells = (at[close][:, None] * (side // finer) + grid(side // finer)[None]).reshape(-1, 3); asked[tuple(cells[(cells < asked.shape).all(1)].T)] = True
    reach = block * voxel * 0.8661; step = grid(block + 1); points, faces, rim, count = [], [], [], 0
    around = numpy.argwhere(live); tiles = numpy.unique(numpy.concatenate([numpy.unique((around + s) // tile, axis=0) for s in 2 * grid(2) - 1]), axis=0)        # with the tiles that a block only touches
    for t in tiles[((tiles >= 0) & (tiles * tile < n)).all(1)]:
        first, last = t * tile, numpy.minimum((t + 1) * tile, n); size = (last - first) * block + 1
        signs = d[tuple(numpy.ix_(*[numpy.minimum(numpy.arange(a, b + 1), k - 1) for a, b, k in zip(first, last, n)]))]; field = numpy.where(signs > 0, reach, -reach).astype(numpy.float32)
        for axis in range(3): field = numpy.repeat(field, block, axis)
        field = field[:size[0], :size[1], :size[2]].copy(); low = numpy.maximum(first - 1, 0); part = numpy.argwhere(live[tuple(slice(a, b + 1) for a, b in zip(low, last))]) + low
        for some in numpy.array_split(part, max(1, len(part) // 600)):
            at = (some[:, None] * block + step[None]).reshape(-1, 3); at = at[((at >= first * block) & (at <= last * block)).all(1)]
            if len(at): field[tuple((at - first * block).T)] = shape.f(at * voxel + lo)
        if field.min() >= 0 or field.max() <= 0: continue
        p, f, _, _ = marching_cubes(field, 0.0); points.append(p.astype(float) + first * block); faces.append(f.astype(numpy.int64) + count); rim.append(numpy.flatnonzero(((p < 1e-3) | (p > size - 1 - 1e-3)).any(1)) + count); count += len(p)
    if not points: raise ValueError('nothing of the shape is left')
    points, faces, rim = numpy.vstack(points), numpy.vstack(faces), numpy.concatenate(rim)
    pairs = rim[cKDTree(points[rim]).query_pairs(1e-3, output_type='ndarray')].reshape(-1, 2); total, label = connected_components(coo_matrix((numpy.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(count, count)), directed=False)
    kept = numpy.unique(label, return_index=True)[1]; faces = label[faces].astype(numpy.int64); faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])]
    return points[kept] * voxel + lo, faces
def whole(points, faces, least=0.01):
    """without the specks a cut leaves behind: pieces with under this share of the largest one's triangles"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    label = connected_components(coo_matrix((numpy.ones(2 * len(faces)), (numpy.r_[faces[:, 0], faces[:, 1]], numpy.r_[faces[:, 1], faces[:, 2]])), shape=(len(points),) * 2), directed=False)[1]
    size = numpy.bincount(label[faces[:, 0]], minlength=label.max() + 1); keep = size[label] >= least * size.max()
    if keep.all(): return points, faces
    return points[keep], (numpy.cumsum(keep) - 1)[faces[keep[faces[:, 0]]]]
def smooth(points, faces, rounds=2):
    """take the steps of the grid out without shrinking (Taubin)"""
    from scipy.sparse import coo_matrix, diags
    e = numpy.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]); e = numpy.vstack([e, e[:, ::-1]]); n = len(points)
    w = coo_matrix((numpy.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); w.data[:] = 1; w = diags(1 / numpy.maximum(numpy.asarray(w.sum(1)).ravel(), 1)) @ w
    for _ in range(rounds):
        for by in (0.5, -0.53): points = points + by * (w @ points - points)
    return points
