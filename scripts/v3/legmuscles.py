# The muscles, tendons, retinacula, sheaths and bursae of the thigh, leg and foot (left side; the right is mirrored).
# The buttock and the deep hip muscles are in trunkmuscles.py. The helpers at the top are used by the arm too.
import re
import numpy
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from shapes import *
from shapes import _near, _smooth_max, spread
from legbones import HIP, METATARSALS, TOE_JOINTS
from ligaments import over, layer

# ---- helpers
def belly(rows, ends=(0, 0), grain=(0, 0, 0), ragged=0.6, side=(1, 0, 0), step=0.09, depth=0.03, lift=True, **more):
    """A muscle along a line from origin to insertion. rows: (x, y, z, half-width, half-depth, degrees the width is turned from +x toward the front)
    ends: up to which row, counted from the start and from the end, it is tendon (1.5: half way between the second and the third)
    grain: how far the bundles of fibres lean away from the line, as a direction added to it; ragged: how far the flesh runs into the tendon in tongues"""
    table = numpy.array([(*row, 0.0) if len(row) == 5 else row for row in rows], float); at = stations(table[:, :3]); last = len(table) - 1; place = lambda n: float(numpy.interp(n, range(last + 1), at))
    side = numpy.asarray(side, float); line, share, _ = curve(table[:, :3], count=6 * last + 1); wide, deep, roll = (spread(table[:, c], at, share) for c in (3, 4, 5)); line = off_bones(line, deep) if lift else line; line, wide, deep = landed(line, wide, deep) if lift and ends[1] >= 3 else (line, wide, deep)      # lift: keep the thin parts out of the bones
    if side.ndim == 2: side = numpy.stack([spread(side[:, c], at, share) for c in range(3)], 1)
    shape = sweep(line, wide, deep, side=side, roll=roll, tendon=(place(ends[0]), 1 - place(last - ends[1])), step=step, **more)
    way = unit(table[-1, :3] - table[0, :3]); return bundles(tongues(shape, way, ragged), unit(way + vec(grain)), depth)
BONES = []      # filled by add(): a tendon is lifted off the bones it would run through
def off_bones(line, deep):
    """a muscle's middle line, moved out of the bones where the muscle is thin; a thick belly, and the ends that grow on the bone, are cut against them instead"""
    line = numpy.array(line, float); deep = numpy.array(numpy.broadcast_to(deep, len(line))); near = [b for b in BONES if (b.lo - 0.6 <= line.max(0)).all() and (b.hi + 0.6 >= line.min(0)).all()]; thin = ((0.34 - deep) / 0.1).clip(0, 1); way = numpy.concatenate([[0], numpy.cumsum(numpy.linalg.norm(numpy.diff(line, axis=0), axis=1))]); thin = thin * ((numpy.minimum(way, way[-1] - way) - 0.4) / 0.8).clip(0, 1); at = numpy.flatnonzero(thin > 0)
    if not near or not len(at): return line
    skin = Shape(lambda p: numpy.min([_near(b, p, 1.0) for b in near], 0), line.min(0) - 1, line.max(0) + 1); start = line.copy()
    for turn in range(16):
        push = (deep[at] + 0.05 - skin.f(line[at])).clip(0, 0.25) * thin[at]; low = push > 1e-3
        if not low.any(): break
        line[at[low]] += push[low, None] * slope(skin, line[at[low]], 0.05)
        if turn < 13: shift = line - start; shift[1:-1] = numpy.where(thin[1:-1, None] > 0, 0.5 * shift[1:-1] + 0.25 * (shift[:-2] + shift[2:]), shift[1:-1]); line = start + shift
    return line
def landed(line, wide, deep):
    """the end of a long tendon: it narrows over its last bit and comes down onto the bone it grows on"""
    line, wide, deep = (numpy.array(v, float) for v in (line, wide, deep)); left = numpy.linalg.norm(numpy.diff(line, axis=0), axis=1); left = numpy.concatenate([numpy.cumsum(left[::-1])[::-1], [0]]); end = numpy.flatnonzero(left < 0.55); near = [b for b in BONES if (b.lo - 0.6 <= line[-1]).all() and (b.hi + 0.6 >= line[-1]).all()]
    if near:
        skin = Shape(lambda p: numpy.min([_near(b, p, 1.0) for b in near], 0), line.min(0), line.max(0)); far = skin.f(line[end]); down = (far - 0.02).clip(0, 0.25) * (1 - left[end] / 0.55) ** 0.7; line[end] -= down[:, None] * slope(skin, line[end], 0.05)
    small = 0.4 + 0.6 * numpy.sqrt((left / 0.55).clip(0, 1)); return line, wide * small, deep * (0.5 + 0.5 * small)
def bundles(shape, way, depth=0.03, size=0.5):
    """the fine streaks of a muscle's bundles, running along `way`; its tendon stays smooth"""
    way = unit(way)
    def f(p):
        d = shape.f(p); close = numpy.abs(d) < 0.3
        if close.any(): q = p[close]; flat = q - 0.93 * (q @ way)[:, None] * way; d[close] += depth * noise(flat / size, 11) * (1 - shape.tone(q) if shape.tone else 1)
        return d
    return Shape(f, shape.lo - depth, shape.hi + depth, shape.tone)
def tongues(shape, way, amount=0.6, size=0.45):
    """an uneven border between flesh and tendon"""
    own, way = shape.tone, unit(way)
    def tone(p): flat = p - 0.9 * (p @ way)[:, None] * way; return own(p + (amount * noise(flat / size, 3))[:, None] * way)
    return shape.toned(tone)
BROAD = set()      # muscles whose tendon is broad: it may be cut by a neighbour without coming apart
def pack(shapes_, rank, gap=0.05, k=0.22):
    """Muscles drawn a little too full, laid against each other. Where two of the same rank overlap they part half way, with a furrow between them;
    one of a higher rank lies on those of a lower one and gives way to them."""
    def one(name):
        own, others = shapes_[name], []
        for other, shape in shapes_.items():
            if other != name and rank[other] <= rank[name] and (own.lo - 0.1 <= shape.hi).all() and (own.hi + 0.1 >= shape.lo).all(): others.append((shape, rank[other] == rank[name]))
        def f(p):
            d = own.f(p); out = d
            for shape, equal in others: far = _near(shape, p, 0.8); out = _smooth_max(out, (d - far + gap) / 2 if equal else gap - far, k if equal else 0.1)
            lost = (d < -0.03) & (out > d + 0.03)
            if rank[name] < 6 and name not in BROAD and own.tone and lost.any(): out[lost] = numpy.where(own.tone(p[lost]), d[lost] + 0.03, out[lost])      # a tendon is never cut through
            return out
        return Shape(f, own.lo, own.hi, own.tone)
    return {name: one(name) for name in shapes_}
def drape(rows, under, clear, way, count=30, across=9):
    """rows of points for a sheet, let out along `way` until they lie this far clear of what is under them"""
    grid = numpy.stack([curve(r, count=count)[0] for r in rows]); grid = numpy.stack([curve(c, count=across)[0] for c in grid.transpose(1, 0, 2)], 1); flat = grid.reshape(-1, 3); way = unit(way); lift = numpy.zeros(len(flat))
    for _ in range(25): lift += (clear - numpy.min([_near(s, flat + lift[:, None] * way, 1.5) for s in under], 0)).clip(0, 0.4)
    lift = lift.reshape(grid.shape[:2]); wide = numpy.pad(lift, 1, mode='edge'); lift = numpy.maximum(lift, (wide[:-2, 1:-1] + wide[2:, 1:-1] + wide[1:-1, :-2] + wide[1:-1, 2:]) / 4); return grid + lift[..., None] * way
def earlier(body):
    """the muscles other modules have added so far; answers with those near a shape, which it gives way to"""
    there = {name: part['shape'] for name, part in body.parts.items() if part['layer'] == 'muscles' and not re.search(r'bursa|\bright\b', name, re.I)}
    return lambda shape: tuple(name for name, other in there.items() if (other.lo <= shape.hi).all() and (other.hi >= shape.lo).all())
def sampled(shape, lo, hi, step=0.3, blur=0.0):
    """a smooth shape measured once on a coarse grid and read off between its points: for a skin over very many parts"""
    lo, hi = vec(lo), vec(hi); size = numpy.ceil((hi - lo) / step).astype(int) + 1; kept = []
    def f(p):
        if not kept: at = numpy.stack(numpy.meshgrid(*[numpy.arange(n) for n in size], indexing='ij'), -1).reshape(-1, 3) * step + lo; kept.append(numpy.concatenate([shape.f(part) for part in numpy.array_split(at, 8)]).reshape(size)); kept[0] = gaussian_filter(kept[0], blur / step) if blur else kept[0]
        return map_coordinates(kept[0], ((p - lo) / step).T, order=1, mode='nearest')
    return Shape(f, lo, hi)
def cord(points, wide, deep=None, side=(1, 0, 0), step=0.06, land=False, **more):
    if BONES:
        own = stations(numpy.asarray(points, float)); points, share, _ = curve(points, count=5 * len(points)); even = lambda v: v if v is None or numpy.size(v) == 1 else spread(numpy.asarray(v, float), own if numpy.size(v) == len(own) else None, share)
        wide, deep = even(wide), even(deep); full = lambda v: numpy.broadcast_to(v, len(points)); deep = 0.85 * numpy.asarray(wide) if deep is None else deep; points = off_bones(points, deep)
        if land: points, wide, deep = landed(points, full(wide), full(deep))
    return sweep(points, wide, deep, side=side, step=step, cap=0.8, **more).toned(True)      # a tendon
def sheath(points, wide, deep=None, step=0.07):
    """a tendon's sleeve, closing on the tendon at each end"""
    points = numpy.asarray(points, float); at = numpy.concatenate([[0], numpy.linspace(0.08, 0.92, len(points)), [1]]); wide = numpy.broadcast_to(wide, len(points)); deep = 0.85 * wide if deep is None else numpy.broadcast_to(deep, len(points))
    ends = lambda v: [v[0] * 0.45, *v, v[-1] * 0.45]; return sweep(points, ends(wide), ends(deep), at=at, step=step, cap=0.6).toned(True)
def bursa(low, high, turn=(0, 0, 0), full=1.0):
    """a flat closed sac: where it lies and how it is turned"""
    low, high = vec(low), vec(high); shape = ellipsoid((low + high) / 2, (high - low) / 2 * full).rough(0.02, 0.7, 5)
    for axis, degrees in zip(numpy.eye(3), turn): shape = shape.turn(axis, degrees, (low + high) / 2) if degrees else shape
    return shape.toned(True)
def settle(shape, firm, soft):
    """a sac moved a little to where it has most room between the bones and muscles round it. It gives way to the firm ones; the soft ones give way to it"""
    close = lambda others: [o for o in others if (o.lo <= shape.hi + 0.3).all() and (o.hi >= shape.lo - 0.3).all()]; firm, soft = close(firm), close(soft)
    middle, half_ = (shape.lo + shape.hi) / 2, (shape.hi - shape.lo) / 2; points = middle + half_ * numpy.random.RandomState(3).uniform(-1, 1, (500, 3)); points = points[shape.f(points) < 0]; moved = numpy.zeros(3)
    for turn in range(10):
        push = numpy.zeros(3)
        for other in firm + soft:
            far = _near(other, points + moved, 0.6); inside = far < 0.03
            if inside.any(): push += (slope(other, points[inside] + moved, 0.06) * (0.05 - far[inside])[:, None]).sum(0) / len(points)
        moved += 1.5 * push; moved *= min(1, 0.5 / max(numpy.linalg.norm(moved), 1e-9))
    return fit(shape.move(moved), firm, 0.03).toned(True)
WHOLE = {'Left iliotibial tract', 'Left gracilis', 'Left semitendinosus', 'Left semimembranosus', 'Left sartorius', 'Left calcaneal tendon', 'Left supraspinatus', 'Long head of left triceps brachii', 'Lateral head of left triceps brachii'}      # too thin where a sac lies: the sac gives way
def pocket(made, corners, firm):
    """the sacs in their places, and the muscles hollowed where a sac lies under them"""
    sacs = {name: settle(bursa(low, high), firm + [made[n] for n in made if n in WHOLE], [made[n] for n in made if n not in WHOLE]) for name, (low, high) in corners.items()}
    return sacs, {name: shape if name in WHOLE else fit(shape, sacs.values(), 0.03) for name, shape in made.items()}
def flat(rows, thick, lip=0.035, **more): return sheet(rows, numpy.asarray(thick) - 2 * lip, edge=0.5, **more).grow(lip).toned(True)      # a sheet of tendon with a round edge, not a sharp one
def laid(points, under, clear, k=0.3, count=60):
    """a tendon's line, lifted wherever it would run through what is under it; it bridges the hollows"""
    skin = over(under, k); line = curve(points, count=count)[0]
    for turn in range(40):
        d = skin.f(line); line = line + slope(skin, line, 0.06) * (clear - d).clip(0, 0.2)[:, None]
        if turn < 36: line[1:-1] = 0.6 * line[1:-1] + 0.2 * (line[:-2] + line[2:])
    return line
def strands(lines, wide, deep, out, step=0.05):
    """a sheet made of many flat bundles of fibres. lines: the points of each; wide, deep: half-widths at those points; out: the way the sheet looks"""
    parts = []; out = unit(out)
    for line, w, h in zip(lines, wide, deep):
        own = stations(numpy.asarray(line, float)); points, share, way = curve(line, step=step); up = out - (way @ out)[:, None] * way; up /= numpy.linalg.norm(up, axis=1, keepdims=True); last = numpy.zeros(len(points)); last[[0, -1]] = 1; parts.append((points, way, up, spread(w, own, share), spread(h, own, share), last))
    points, way, up, wide, deep, last = (numpy.concatenate([part[n] for part in parts]) for n in range(6)); across = numpy.cross(way, up); tree = cKDTree(points)
    def f(p):
        near = tree.query(p, 6)[1]; best = numpy.full(len(p), 1e9)
        for i in near.T:
            d = p - points[i]; along = (d * way[i]).sum(1); along = along - numpy.clip(along, -step * 0.55, step * 0.55); x, y, z = (d * across[i]).sum(1) / wide[i], (d * up[i]).sum(1) / deep[i], along / deep[i]
            k0 = numpy.sqrt(x * x + y * y + z * z); k1 = numpy.sqrt((x / wide[i]) ** 2 + (y / deep[i]) ** 2 + (z / deep[i]) ** 2); best = numpy.minimum(best, numpy.maximum(k0 * (k0 - 1) / numpy.maximum(k1, 1e-6), -deep[i]))
        return best
    big = wide.max() + 0.05; return Shape(f, points.min(0) - big, points.max(0) + big).toned(True)
def veil(rows, under, clear=0.09, thick=0.17, k=1.0, count=36, across=36):
    """a thin sheet laid over what is under it"""
    grid = numpy.stack([curve(r, count=count)[0] for r in rows]); skin = sampled(over(under, k), grid.min((0, 1)) - 1, grid.max((0, 1)) + 1, 0.2); grid = numpy.stack([curve(c, count=across)[0] for c in grid.transpose(1, 0, 2)], 1); shape = grid.shape
    even = lambda g: numpy.concatenate([g[:1], 0.5 * g[1:-1] + 0.25 * (g[:-2] + g[2:]), g[-1:]])      # along one way; the ends stay
    for turn in range(40):
        points = grid.reshape(-1, 3); grid = (points + slope(skin, points, 0.25) * ((clear - skin.f(points)) * 0.6).clip(-0.15, 0.25)[:, None]).reshape(shape)
        for _ in range(3 if turn < 38 else 1): grid = even(even(grid).transpose(1, 0, 2)).transpose(1, 0, 2)
    return flat(grid, thick, lip=0.055, along=110, across=110)
def ribbon(points, wide, under, clear=0.11, thick=0.07, k=1.0, count=36):
    """a flat band laid over what is under it: its middle line is let down (or pushed out) to lie just clear, smoothly"""
    skin = over(under, k); line, share, _ = curve(points, count=count); edge = numpy.minimum(share, 1 - share) * numpy.linalg.norm(numpy.diff(line, axis=0), axis=1).sum(); clear = clear * (edge / 0.5).clip(0, 1) - 0.02      # its ends grow on the bone
    for turn in range(40):
        d = skin.f(line); line = line + slope(skin, line, 0.12) * ((clear - d) * (1 if turn > 34 else 0.6)).clip(-0.25, 0.4)[:, None]
        if turn < 37: line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])
    out = slope(skin, line, 0.25); way = numpy.gradient(line, axis=0)
    for _ in range(6): out[1:-1] = 0.5 * out[1:-1] + 0.25 * (out[:-2] + out[2:])
    return sweep(line, numpy.interp(share, numpy.linspace(0, 1, numpy.size(wide)), numpy.atleast_1d(wide)), thick, side=numpy.cross(way, out), power=3, cap=0.4, step=0.06).toned(True)


# ---- the thigh
def thigh(seat=()):
    out = {}
    out['Left rectus femoris'] = belly([(9.95, 91.0, 3.0, 0.45, 0.4), (10.2, 88.8, 3.7, 0.8, 0.5), (10.7, 85, 3.5, 1.6, 1.0), (11.3, 80, 3.1, 2.7, 1.5, -8), (11.6, 75, 3.35, 3.2, 1.7, -8), (11.6, 70, 3.9, 3.15, 1.65, -8), (11.1, 65, 4.4, 2.7, 1.5, -6), (10.4, 60, 4.2, 2.1, 1.25, -5), (9.7, 55, 3.4, 1.5, 0.9), (9.15, 51, 2.45, 1.25, 0.45), (8.7, 48, 1.75, 1.35, 0.26), (8.42, 46.3, 1.72, 1.45, 0.17), (8.4, 45.2, 1.7, 1.25, 0.12)], (1.6, 3.3))
    out['Left vastus intermedius'] = belly([(12.4, 80.4, -0.3, 1.0, 0.5), (12.1, 77.5, 0.5, 1.7, 1.0), (11.6, 73, 1.1, 2.2, 1.6), (11.0, 67, 1.6, 2.5, 2.0), (10.5, 61, 1.8, 2.4, 2.0), (9.9, 55, 1.4, 2.25, 1.8), (9.2, 51, 1.1, 1.8, 1.0), (8.7, 48, 0.95, 1.35, 0.35), (8.45, 45.9, 1.15, 1.2, 0.25)], (0, 2.0))
    outer = belly([(13.6, 83.8, -0.6, 0.5, 0.9), (14.1, 80.5, -0.6, 1.1, 1.9), (14.2, 75, -0.4, 1.6, 2.7), (14.0, 70, 0.0, 1.95, 3.4), (13.6, 65, 0.2, 2.15, 3.9), (13.1, 60, 0.35, 2.2, 3.7), (12.5, 55, 0.5, 1.9, 3.1), (11.7, 51, 0.7, 1.45, 2.2), (10.85, 48, 0.75, 0.9, 1.3), (10.15, 45.6, 1.0, 0.45, 0.65), (9.9, 44.2, 1.0, 0.25, 0.4)], (0.4, 2.3))
    behind = belly([(12.8, 79.5, -2.4, 0.5, 0.5), (12.7, 74, -2.0, 1.4, 1.0), (12.0, 66, -1.9, 1.7, 1.3), (11.2, 59, -1.8, 1.4, 1.1), (10.6, 53, -1.6, 0.6, 0.5)]); slip = cord([(10.7, 47.5, 0.9), (10.55, 45, 0.75), (10.35, 42.8, 0.1), (9.95, 41.6, 0.1), (9.6, 40.5, 0.05)], [0.8, 0.85, 0.8, 0.65, 0.45], [0.12, 0.09, 0.08, 0.07, 0.06], side=(1, 0, -0.9))
    out['Left vastus lateralis'] = outer.join(behind, k=1.2).join(slip, k=0.25)
    inner = belly([(10.6, 78.8, -0.3, 0.5, 0.5), (9.8, 75, 1.2, 1.0, 1.1), (8.8, 70, 2.1, 1.5, 1.8), (7.8, 65, 2.5, 1.85, 2.35), (6.9, 60, 2.1, 2.25, 2.6), (6.1, 55, 1.4, 2.5, 2.65), (5.55, 51.3, 0.9, 2.2, 2.4), (5.6, 48.6, 0.85, 1.75, 1.7), (6.3, 46.5, 1.0, 0.95, 0.85), (6.85, 45.0, 1.05, 0.4, 0.45)], (0, 1.2))
    out['Left vastus medialis'] = inner.join(cord([(6.1, 47.2, 1.3), (6.15, 45, 1.0), (6.3, 43.0, 0.35), (6.5, 41.7, 0.1), (6.75, 40.5, -0.05)], [0.8, 0.85, 0.8, 0.65, 0.45], [0.12, 0.09, 0.08, 0.07, 0.06], side=(1, 0, 0.9)), k=0.25)
    out['Left sartorius'] = belly([(12.0, 94.5, 5.1, 0.35, 0.35), (11.7, 92, 5.4, 0.8, 0.5, -10), (10.8, 87, 5.4, 1.1, 0.65), (9.6, 81.5, 4.9, 1.35, 0.65, 8), (7.8, 75, 4.35, 1.5, 0.6, 14), (6.1, 69.5, 3.7, 1.55, 0.6, 28), (4.6, 64, 2.5, 1.6, 0.62, 40), (3.45, 58.5, 0.8, 1.6, 0.62, 55), (2.8, 53, -0.8, 1.5, 0.6, 70), (2.7, 48, -2.1, 1.25, 0.5, 86), (2.95, 44, -2.7, 0.85, 0.35, 92), (3.9, 40.5, -2.2, 0.75, 0.16, 105), (5.4, 37.8, -1.3, 0.95, 0.13, 130), (6.6, 35.6, -0.75, 1.0, 0.12, 140)], (1.1, 3.3))
    out['Left gracilis'] = belly([(1.25, 83.3, 3.6, 1.0, 0.25, 85), (1.5, 80, 2.2, 1.6, 0.45, 85), (1.95, 75, 1.0, 1.7, 0.65, 82), (1.75, 70, 0.2, 1.75, 0.75, 85), (1.8, 65, -0.7, 1.7, 0.8, 82), (2.15, 60, -1.8, 1.55, 0.82, 75), (2.6, 55, -2.9, 1.35, 0.78, 70), (2.65, 50, -3.9, 0.95, 0.6, 75), (2.7, 46.5, -4.3, 0.45, 0.32, 85), (3.1, 42.5, -4.3, 0.24, 0.2), (4.1, 39.5, -3.4, 0.32, 0.14, 110), (5.4, 37, -2.2, 0.45, 0.12, 125), (6.2, 35.2, -1.65, 0.6, 0.12, 130)], (1.3, 4.4))
    out['Left semitendinosus'] = belly([(5.95, 81.4, -5.0, 0.4, 0.4), (5.7, 79, -5.3, 0.8, 0.7), (5.2, 75, -5.4, 1.5, 1.05), (5.1, 70, -5.9, 1.75, 1.25), (5.15, 65, -6.25, 1.8, 1.25), (5.1, 60, -6.6, 1.65, 1.1), (4.8, 55, -6.75, 1.2, 0.8), (4.2, 50, -6.65, 0.6, 0.5), (3.75, 46, -6.35, 0.28, 0.26), (3.55, 42.5, -5.5, 0.22, 0.24), (4.2, 39.5, -4.4, 0.3, 0.15, 110), (5.3, 36.8, -3.1, 0.42, 0.12, 120), (6.1, 35.3, -2.5, 0.55, 0.12, 125)], (1.5, 5.6))
    out['Left semimembranosus'] = belly([(5.8, 80.2, -4.3, 0.5, 0.35), (5.1, 77, -4.2, 1.1, 0.4), (4.6, 73, -4.0, 1.6, 0.6), (4.2, 68, -4.0, 2.4, 1.3), (4.2, 63, -4.4, 2.75, 1.7), (4.6, 58, -4.9, 2.75, 1.75, -12), (4.9, 54, -5.1, 2.5, 1.65, -18), (4.9, 50, -5.05, 2.1, 1.45, -24), (3.95, 46.5, -5.0, 0.9, 1.0), (3.85, 43.5, -4.9, 0.42, 0.55), (4.2, 41.3, -4.7, 0.5, 0.35), (4.7, 38.9, -4.1, 0.5, 0.15, 120)], (2.2, 2.7))
    out['Long head of left biceps femoris'] = belly([(6.2, 81.7, -4.9, 0.45, 0.4), (6.7, 79, -5.0, 0.9, 0.7), (7.9, 75, -4.7, 1.6, 1.4), (8.7, 70, -5.0, 2.1, 1.95), (9.1, 65, -5.25, 2.35, 2.2), (9.4, 60, -5.45, 2.35, 2.0), (9.85, 55, -5.45, 2.0, 1.6), (10.7, 50.5, -5.45, 1.35, 1.15), (11.55, 46.5, -5.2, 0.65, 0.65), (11.95, 43, -5.0, 0.32, 0.42), (11.95, 40.4, -4.7, 0.3, 0.6)], (1.5, 2.8))
    out['Short head of left biceps femoris'] = belly([(11.1, 70, -2.2, 0.35, 0.3), (10.7, 65, -2.7, 0.8, 0.7), (10.1, 60, -3.0, 1.15, 1.0), (10.1, 55, -3.3, 1.3, 1.2), (10.9, 50, -3.8, 1.05, 1.25), (11.55, 46.5, -4.3, 0.65, 1.0), (12.0, 43.3, -4.55, 0.35, 0.6), (11.95, 41.0, -4.4, 0.25, 0.4)], (0, 1.3))
    # the adductors: fans from the pubis and the seat bone to the back of the femur, their width spreading along the bone
    def fan(rows, ends=(0.6, 0.35)): return belly(rows, ends, (0, 0, 0), side=(0.15, 1, 0), cap=0.3, lift=False).keep(half((11.0, 66, 0), (1, -0.11, 0)))      # it ends at the rough line behind the femur
    out['Left adductor magnus'] = fan([(3.0, 81.8, 0.9, 0.8, 0.45), (5.2, 79.2, -0.6, 1.7, 1.0), (8.0, 76.6, -1.4, 2.6, 1.0), (11.0, 73.8, -2.4, 3.6, 0.25)], (0.1, 0.3)).join(fan([(4.4, 81.0, -1.9, 0.9, 0.7), (5.3, 73.5, -1.0, 2.6, 1.6), (7.5, 66.5, -1.3, 3.8, 1.3), (10.4, 60.5, -2.3, 5.2, 0.25)], (0, 0.3)),
        belly([(4.6, 81.2, -2.4, 0.8, 0.7), (3.7, 78, -1.3, 1.8, 1.6), (3.6, 73, -0.9, 2.35, 1.95), (3.95, 67, -0.9, 2.3, 2.0), (4.4, 61.5, -0.9, 1.9, 1.65), (4.5, 56.5, -1.4, 1.2, 1.15), (4.4, 52, -2.3, 0.5, 0.5), (4.45, 48.4, -3.05, 0.35, 0.25)], (0, 1.5)), k=1.2)
    out['Left adductor longus'] = fan([(1.9, 84.1, 4.8, 0.45, 0.4), (3.0, 80.7, 4.35, 0.95, 0.75), (4.7, 75.5, 3.1, 1.75, 1.1), (6.7, 69.8, 1.35, 2.9, 1.1), (9.9, 63.8, -1.3, 5.0, 0.25)], (1.0, 0.3))
    out['Left adductor brevis'] = fan([(2.6, 83.6, 3.3, 0.7, 0.45), (4.6, 79.6, 2.0, 1.4, 0.95), (7.2, 75.8, 0.5, 2.4, 1.0), (10.7, 72.0, -1.8, 4.6, 0.25)], (0.3, 0.3))
    out['Left adductor minimus'] = fan([(2.4, 82.5, 2.0, 0.6, 0.35), (4.9, 80.2, 0.7, 1.2, 0.65), (7.7, 78.0, -0.7, 1.9, 0.6), (11.0, 76.1, -2.3, 2.5, 0.2)], (0.2, 0.3))
    out['Left pectineus'] = belly([(3.7, 86.6, 4.1, 1.55, 0.35), (5.7, 83.0, 3.9, 1.65, 0.85), (7.9, 79.2, 2.4, 1.9, 0.9), (10.5, 76.0, -0.8, 2.3, 0.22)], (0.4, 0.3), side=[(0.8, 0.45, -0.4), (0.75, 0.6, -0.1), (0.4, 0.8, 0.1), (-0.1, 1, 0.2)], cap=0.3, lift=False)
    out['Left tensor fasciae latae'] = belly([(12.4, 95.8, 4.2, 0.6, 0.35, -40), (13.1, 92.5, 3.9, 1.35, 0.75, -45), (13.9, 88.5, 3.4, 1.6, 0.9, -52), (14.55, 84.5, 2.6, 1.45, 0.75, -60), (15.0, 81.6, 1.5, 0.6, 0.25, -72)], (0.5, 0.3))
    tract = drape([[(12.75, 97.9, 2.7), (14.2, 91, 3.1), (15.4, 83, 2.6), (15.75, 74, 2.6), (15.75, 66, 2.2), (14.8, 58, 1.7), (12.9, 51, 0.9), (11.8, 45, -0.3), (11.2, 42.4, -0.7), (9.8, 40.5, -1.6)], [(12.2, 99.2, 1.0), (14.35, 91, 1.0), (15.75, 83, 0.9), (16.0, 74, 0.9), (16.0, 66, 0.6), (15.3, 58, 0.3), (13.1, 51, 0.0), (12.0, 45, -0.9), (11.4, 42.2, -1.2), (10.0, 40.1, -1.9)],
        [(11.3, 100.0, -0.8), (13.9, 91.3, -1.2), (15.6, 83, -1.0), (15.9, 74, -1.0), (15.8, 66, -1.1), (15.2, 58, -1.1), (13.1, 51, -1.0), (12.1, 45, -1.6), (11.5, 42.0, -1.7), (10.1, 39.9, -2.3)], [(10.2, 100.7, -2.3), (13.1, 91.6, -3.2), (14.7, 83, -3.4), (14.1, 74, -3.9), (13.8, 66, -3.8), (13.6, 58, -3.1), (12.7, 51, -2.2), (12.05, 45, -2.3), (11.5, 41.9, -2.3), (10.2, 39.8, -2.7)]], [out['Left vastus lateralis'], out['Long head of left biceps femoris'], *seat], 0.35, (0.9, 0, -0.1))
    out['Left iliotibial tract'] = flat(tract, 0.27, lip=0.055, along=700, across=110)
    return out
THIGH_RANK = {'Left vastus intermedius': 1, 'Left adductor minimus': 1, 'Left rectus femoris': 3, 'Left semitendinosus': 3, 'Left semimembranosus': 3, 'Long head of left biceps femoris': 3, 'Left gracilis': 3, 'Left sartorius': 4, 'Left tensor fasciae latae': 5, 'Left iliotibial tract': 6}      # the others: 2


# ---- the leg
def calf():
    out = {}
    out['Left tibialis anterior'] = belly([(9.9, 40.6, -1.3, 0.5, 0.35), (10.3, 38.5, -1.1, 1.1, 1.0), (10.4, 35, -1.0, 1.5, 1.55), (10.15, 30, -1.15, 1.75, 1.7), (9.8, 25, -1.6, 1.5, 1.5), (9.35, 20.5, -2.0, 1.05, 1.1), (8.95, 16.5, -2.2, 0.62, 0.7), (8.4, 12.7, -1.95, 0.4, 0.28), (7.7, 9.4, -1.1, 0.45, 0.2), (6.75, 7.2, 0.6, 0.45, 0.18, 15), (6.0, 5.6, 1.9, 0.45, 0.16, 50), (5.75, 4.4, 2.8, 0.45, 0.14, 75)], (0, 5.4))
    out['Left extensor digitorum longus'] = belly([(10.7, 41.4, -2.6, 0.4, 0.4), (11.2, 38.5, -2.7, 0.65, 1.0), (11.35, 34, -2.9, 0.75, 1.15), (11.4, 28, -3.1, 0.75, 1.05), (11.15, 22, -3.35, 0.65, 0.85), (10.5, 17, -3.4, 0.5, 0.6), (9.9, 13, -3.0, 0.5, 0.25), (9.45, 9.2, -1.75, 0.6, 0.18)], (0, 2.3))
    out['Left fibularis longus'] = belly([(11.7, 40.6, -3.5, 0.4, 0.45), (12.2, 38, -4.0, 0.85, 1.1), (12.45, 33.5, -4.5, 1.05, 1.45), (12.35, 28.5, -4.85, 1.05, 1.45), (12.35, 23.5, -5.3, 0.65, 1.0), (12.2, 19, -5.65, 0.35, 0.6), (11.35, 14, -5.95, 0.2, 0.36), (10.45, 9.5, -6.05, 0.24, 0.34), (10.35, 6.6, -6.0, 0.24, 0.3), (10.05, 4.4, -4.9, 0.2, 0.28), (10.35, 3.5, -2.6, 0.2, 0.26)], (0, 5.4))
    out['Left fibularis longus'] = out['Left fibularis longus'].join(cord([(10.35, 3.5, -2.6), (10.95, 3.3, -1.2), (11.0, 2.95, -0.5), (9.8, 2.6, -0.1), (8.6, 2.75, 0.8), (7.7, 3.05, 2.1)], [0.26, 0.26, 0.24, 0.24, 0.24, 0.28], 0.17, side=(0, 1, 0)), k=0.1)
    out['Left fibularis brevis'] = belly([(11.5, 29, -4.8, 0.3, 0.4), (11.6, 25, -4.9, 0.55, 0.9), (11.2, 20.5, -5.2, 0.62, 1.05), (10.9, 16, -5.5, 0.6, 0.95), (10.4, 12, -5.8, 0.4, 0.55), (10.1, 8.8, -5.85, 0.3, 0.22), (10.3, 6.2, -5.4, 0.22, 0.2), (10.2, 4.9, -4.1, 0.16, 0.24), (10.7, 4.2, -2.4, 0.16, 0.26), (11.75, 3.3, -1.0, 0.2, 0.24), (12.0, 3.0, -0.6, 0.25, 0.25)], (0, 5.6))
    out['Left fibularis tertius'] = belly([(10.75, 15.4, -3.9, 0.2, 0.25), (10.5, 13, -3.7, 0.35, 0.4), (10.25, 10.5, -3.1, 0.32, 0.3), (10.25, 8.2, -1.95, 0.25, 0.16), (10.9, 6.3, -0.6, 0.28, 0.12), (11.6, 4.3, 0.7, 0.35, 0.1), (11.9, 3.6, 1.3, 0.35, 0.1)], (0, 3.3))
    out['Left extensor hallucis longus'] = belly([(10.95, 30, -3.7, 0.25, 0.25), (10.6, 26, -3.4, 0.5, 0.5), (10.2, 21, -3.15, 0.7, 0.65), (9.7, 16.5, -2.9, 0.55, 0.55), (9.05, 12.5, -2.4, 0.28, 0.24), (8.35, 9.0, -1.15, 0.27, 0.15), (7.9, 7.65, 0.4, 0.27, 0.13), (7.55, 6.75, 2.6, 0.27, 0.12), (7.2, 5.0, 4.9, 0.27, 0.12), (7.15, 3.5, 7.9, 0.27, 0.12), (7.6, 2.8, 9.9, 0.27, 0.11), (8.0, 2.4, 11.6, 0.35, 0.1)], (0, 7.3))
    # behind: the deep layer
    out['Left tibialis posterior'] = belly([(9.6, 38, -3.9, 0.6, 0.4), (9.5, 34, -4.0, 1.15, 0.9), (9.4, 29, -4.0, 1.3, 1.1), (9.1, 24, -4.05, 1.15, 0.9), (8.5, 19.5, -4.6, 0.85, 0.6), (7.4, 15, -5.1, 0.6, 0.4), (6.2, 11.5, -5.35, 0.35, 0.28), (5.35, 9.0, -5.3, 0.3, 0.22, 60), (5.0, 7.2, -4.4, 0.3, 0.2, 80), (5.1, 6.0, -2.6, 0.3, 0.2, 85), (5.25, 5.3, -0.9, 0.35, 0.22, 85), (5.75, 4.6, 0.7, 0.45, 0.16, 60), (6.6, 3.95, 2.0, 0.4, 0.14, 30)], (0, 7.4))
    out['Left flexor digitorum longus'] = belly([(7.4, 34.8, -4.5, 0.3, 0.3), (7.3, 31.5, -4.3, 0.8, 0.6), (7.3, 26.5, -4.3, 1.15, 0.85), (7.2, 21.5, -4.6, 1.2, 0.95), (6.9, 17, -5.1, 1.0, 0.85), (6.4, 13, -5.75, 0.6, 0.5), (5.75, 9.9, -6.0, 0.3, 0.26), (5.15, 7.5, -5.7, 0.26, 0.24), (5.15, 5.7, -4.6, 0.24, 0.24), (5.9, 4.2, -3.0, 0.26, 0.24), (6.9, 3.2, -1.2, 0.35, 0.22), (8.3, 2.7, 0.6, 0.6, 0.2), (9.0, 2.5, 1.4, 0.75, 0.17)], (0, 7.4))
    out['Left flexor hallucis longus'] = belly([(11.0, 32.4, -5.4, 0.3, 0.25), (10.7, 28.5, -5.4, 0.8, 0.6), (10.1, 24, -5.4, 1.15, 0.95), (9.5, 19.5, -5.45, 1.2, 1.1), (8.9, 15.5, -5.5, 1.1, 1.1), (8.1, 12, -5.95, 0.75, 0.75), (7.4, 9.2, -6.45, 0.36, 0.34), (6.95, 6.8, -6.7, 0.28, 0.24), (6.45, 5.0, -5.7, 0.25, 0.24), (6.35, 4.0, -3.9, 0.25, 0.24), (6.8, 3.3, -1.6, 0.26, 0.24), (7.2, 2.6, 1.2, 0.27, 0.24), (7.2, 1.65, 4.3, 0.27, 0.22), (7.2, 1.05, 7.0, 0.3, 0.2), (7.55, 1.15, 9.3, 0.3, 0.18), (8.05, 1.0, 11.8, 0.35, 0.14)], (0, 9.6))
    toes = [cord([(8.4 + 0.3 * k, 2.65 - 0.05 * k, 0.8), at_base, *under_toe(k, 0.24, 3)], [0.24, 0.24, 0.2, 0.2, 0.2, 0.2, 0.2], [0.15, 0.17, 0.15, 0.14, 0.14, 0.13, 0.12], land=True) for k, at_base in zip((1, 2, 3, 4), ((9.1, 1.7, 5.3), (10.35, 1.6, 5.0), (11.5, 1.5, 4.4), (12.6, 1.4, 3.4)))]
    out['Left flexor digitorum longus'] = out['Left flexor digitorum longus'].join(*toes, k=0.12)
    out['Left popliteus'] = tongues(sheet([[(11.3, 46.2, -3.2), (10.6, 44.0, -5.9), (8.6, 41.8, -6.1), (5.9, 39.0, -4.9)], [(11.2, 45.8, -3.1), (10.4, 43.5, -5.8), (8.7, 40.2, -5.7), (6.0, 36.8, -4.6)], [(11.1, 45.4, -3.0), (10.1, 43.0, -5.6), (8.8, 39.0, -5.2), (6.4, 34.4, -4.4)]], [[0.4, 0.6, 1.1, 0.5], [0.45, 0.8, 1.4, 0.6], [0.4, 0.6, 1.1, 0.5]], tendon=(0.3, 0.03), along=80, across=70), (-0.6, -0.8, 0))
    # soleus: a broad crescent from the head of the fibula and the soleal line, with the deep muscles in its hollow
    outer = belly([(11.6, 40.6, -5.2, 0.5, 0.35), (10.7, 37.8, -5.6, 1.9, 1.05), (9.9, 35.3, -5.75, 2.8, 1.3, 4), (9.7, 32, -5.9, 3.2, 1.7, 6), (9.8, 28, -6.0, 3.2, 1.8, 6), (9.3, 23, -6.25, 2.7, 1.5, 4), (8.4, 18.5, -6.6, 1.75, 0.9), (7.75, 15.8, -6.75, 0.95, 0.4), (7.55, 14, -6.95, 0.5, 0.15)], (0.3, 0.8))
    inner = belly([(7.8, 36.0, -5.0, 0.7, 0.5), (7.0, 33, -5.1, 1.7, 1.6, -20), (6.6, 28.5, -4.95, 1.95, 2.6, -20), (6.7, 24, -5.3, 1.95, 2.35, -20), (7.0, 19.5, -6.2, 1.6, 1.3, -15), (7.4, 16, -6.7, 0.95, 0.42), (7.5, 14.2, -6.95, 0.5, 0.15)], (0, 0.8))
    out['Left soleus'] = outer.join(inner, k=1.4)
    out['Medial head of left gastrocnemius'] = belly([(5.9, 50.0, -3.1, 0.6, 0.35), (6.1, 47.6, -5.0, 1.25, 0.8), (6.3, 44.5, -6.4, 1.8, 1.4), (6.2, 40.5, -7.0, 2.25, 2.3), (6.1, 36, -7.0, 2.45, 3.25), (6.15, 31.5, -7.1, 2.65, 3.3), (6.45, 27.5, -7.45, 2.5, 2.75, -10), (6.85, 24, -8.0, 1.9, 1.4, -20), (7.15, 21.6, -8.25, 1.15, 0.45, -18), (7.35, 20.0, -8.2, 0.55, 0.12, -10)], (1.6, 1.5))
    out['Lateral head of left gastrocnemius'] = belly([(10.5, 48.6, -3.7, 0.55, 0.35), (10.0, 46.8, -5.3, 1.15, 0.75), (9.9, 44, -6.6, 1.75, 1.3), (10.2, 40.5, -7.3, 2.25, 1.9), (10.5, 36, -7.9, 2.7, 2.45, 8), (10.5, 32, -8.15, 2.75, 2.35, 12), (10.2, 28, -8.3, 2.45, 1.9, 14), (9.7, 25, -8.35, 1.8, 1.15, 14), (9.3, 22.9, -8.3, 1.0, 0.42, 12), (8.95, 21.3, -8.2, 0.5, 0.12, 6)], (1.6, 1.5))
    out['Left calcaneal tendon'] = sweep([(8.4, 24.6, -7.95), (8.1, 21, -7.9), (7.75, 17.5, -7.7), (7.35, 13.5, -7.6), (7.05, 9.5, -7.95), (6.95, 6.5, -8.8), (6.85, 4.2, -9.4), (6.8, 2.8, -9.3)], [2.5, 1.95, 1.4, 1.0, 0.78, 0.8, 1.0, 1.05], [0.3, 0.32, 0.34, 0.35, 0.37, 0.34, 0.24, 0.17], roll=[4, 0, 0, 0, 0, 0, 0, 0], power=2.4, step=0.06, cap=0.5).toned(True)
    out['Left plantaris'] = belly([(10.7, 50.6, -3.4, 0.3, 0.3), (10.1, 48.8, -4.4, 0.65, 0.5), (9.2, 46, -5.7, 0.8, 0.55), (8.5, 43, -6.6, 0.5, 0.4), (8.1, 40, -6.9, 0.16, 0.13), (7.8, 35.5, -7.2, 0.16, 0.12), (6.7, 31, -7.6, 0.16, 0.11), (5.5, 26.5, -7.3, 0.16, 0.11, -30), (5.3, 21.5, -6.9, 0.16, 0.11, -30), (5.9, 15, -7.1, 0.15, 0.11), (6.15, 9.5, -7.8, 0.15, 0.11), (6.0, 5.8, -8.75, 0.16, 0.11), (5.95, 3.7, -9.0, 0.2, 0.1)], (0, 8.7), step=0.05)
    return out
CALF_RANK = {'Left extensor hallucis longus': 1, 'Left fibularis brevis': 1, 'Left tibialis posterior': 1, 'Left flexor digitorum longus': 1, 'Left flexor hallucis longus': 1, 'Left popliteus': 1, 'Left calcaneal tendon': 3, 'Medial head of left gastrocnemius': 4, 'Lateral head of left gastrocnemius': 4}      # the others: 2

def under_toe(k, clear, count):
    """points along the sole side of toe k (0: the big one), from the knuckle on: a tendon's way"""
    joints = [vec(j) for j in TOE_JOINTS[k]]; half_deep = [0.8, 0.52, 0.45, 0.42, 0.42][k]; out = [joints[0] + vec(0, -half_deep - clear, -0.4)]
    for a, z in zip(joints[:count], joints[1:count + 1]): out.append(a * 0.45 + z * 0.55 + vec(0, -half_deep * 0.72 - clear * 0.8, 0))
    return out + [joints[min(count, len(joints) - 1)] + vec(0, -half_deep * 0.62 - clear * 0.6, -0.25 if count >= len(joints) - 1 else 0.4)]
def over_toe(k, clear, count, aside=0.0):
    """points along the back of a metatarsal bone and its toe; aside: how far to the outer side"""
    base, head, *_ = METATARSALS[k]; b, h = vec(base), vec(head); thick = [0.85, 0.5, 0.48, 0.46, 0.46][k]; out = [b + (h - b) * t + vec(aside, (thick, thick * 1.05, 1.2 * thick)[n] + clear, 0) for n, t in enumerate((0.4, 0.68, 0.96))]
    joints = [vec(j) for j in TOE_JOINTS[k]]; half_deep = [0.62, 0.42, 0.36, 0.34, 0.34][k]
    for a, z in zip(joints[:count], joints[1:count + 1]): out.append((a + z) / 2 + vec(aside, half_deep + clear, 0)); out.append(z + vec(aside, half_deep * 0.95 + clear, -0.1))
    return out
def beside_toe(k, side, down=0.1): return vec(TOE_JOINTS[k][0]) + vec(side * [0.95, 0.58, 0.55, 0.52, 0.52][k], -down, 0.25)      # where a small foot muscle ends on the base of a toe


# ---- the foot's own muscles
def foot(body):
    bones = [shape for name, shape in body.bones.items() if re.search(r'\bleft\b', name, re.I) and body.parts[name]['group'] == 'foot' and 'phalan' not in name]
    out, group = {}, lambda parts, k=0.0: parts[0].join(*parts[1:], k=k)
    out['Left abductor hallucis'] = belly([(6.4, 1.75, -6.1, 0.35, 0.35), (6.1, 2.4, -4.7, 0.75, 0.5, -45), (6.2, 3.05, -2.4, 1.0, 0.6, -48), (6.05, 3.1, 0.2, 0.9, 0.6, -55), (5.95, 2.95, 2.6, 0.6, 0.5, -60), (5.9, 2.65, 4.6, 0.36, 0.3, -70), (5.95, 2.15, 6.8, 0.3, 0.16, 90), (6.45, 1.8, 8.5, 0.25, 0.15, 90)], (0.3, 2.6), depth=0.02, lift=False)
    brevis = belly([(7.0, 1.5, -6.7, 0.5, 0.22), (7.5, 1.75, -5.0, 0.9, 0.36, -10), (8.2, 1.95, -2.5, 1.25, 0.5, -14), (8.8, 1.95, 0.0, 1.35, 0.5, -16), (9.4, 1.75, 2.0, 1.35, 0.34, -14), (9.9, 1.55, 3.4, 1.35, 0.16, -14)], (0.7, 1.0), depth=0.02)
    out['Left flexor digitorum brevis'] = brevis.join(*[cord([(8.9 + 0.75 * n, 1.8 - 0.14 * n, 2.6), (x, y, z), *under_toe(n + 1, 0.5, 2)], [0.32, 0.24, 0.2, 0.2, 0.18, 0.18], [0.16, 0.12, 0.11, 0.1, 0.1, 0.1], land=True) for n, (x, y, z) in enumerate(((9.05, 1.35, 5.2), (10.3, 1.2, 4.9), (11.5, 1.05, 4.3), (12.6, 1.0, 3.5)))], k=0.15)
    out['Abductor digiti minimi of left foot'] = belly([(7.8, 1.35, -6.7, 0.35, 0.25), (8.9, 1.65, -5.0, 0.8, 0.38), (10.3, 1.95, -2.2, 0.75, 0.48), (11.6, 2.0, 0.4, 0.5, 0.42), (12.7, 1.65, 2.7, 0.34, 0.32), (13.65, 1.45, 4.9, 0.2, 0.2), (14.0, 1.5, 6.1, 0.18, 0.2)], (0.3, 1.8), depth=0.02)
    out['Left flexor accessorius'] = belly([(7.0, 2.25, -6.1, 0.5, 0.2), (7.5, 2.55, -4.3, 1.0, 0.32, -14), (8.4, 2.75, -2.0, 1.15, 0.4, -18), (8.9, 2.65, 0.0, 0.85, 0.32, -14), (9.0, 2.5, 1.4, 0.55, 0.15)], (0.3, 0.5), depth=0.02)
    out['Lumbricals of left foot'] = group([belly([(8.0 + 0.55 * n, 2.75 - 0.12 * n, 0.9 + 0.1 * n, 0.12, 0.12), (x, y, z, 0.27, 0.24), (*(vec(METATARSALS[n + 1][1]) + vec(-0.62, -0.95, -2.0)), 0.17, 0.13), (*(vec(METATARSALS[n + 1][1]) + vec(-0.6, -0.8, -0.9)), 0.15, 0.13), (*beside_toe(n + 1, -1, 0.25), 0.12, 0.12)], (0, 0.8), depth=0.0, lift=False, step=0.05) for n, (x, y, z) in enumerate(((8.15, 2.0, 4.2), (9.7, 1.75, 4.0), (10.9, 1.6, 3.5), (12.0, 1.2, 2.8)))])
    out['Medial head of left flexor hallucis brevis'] = belly([(7.5, 3.45, 0.7, 0.3, 0.25), (6.9, 3.35, 2.6, 0.6, 0.55), (6.55, 3.0, 4.5, 0.6, 0.6), (6.45, 1.95, 6.6, 0.42, 0.4), (6.6, 1.65, 8.6, 0.28, 0.2)], (0.6, 0.9), depth=0.02)
    out['Lateral head of left flexor hallucis brevis'] = belly([(7.9, 3.3, 0.8, 0.3, 0.25), (7.6, 2.95, 2.6, 0.6, 0.5), (7.45, 2.6, 4.5, 0.65, 0.55), (7.65, 1.7, 6.6, 0.42, 0.4), (7.75, 1.55, 8.6, 0.28, 0.2)], (0.6, 0.9), depth=0.02)
    out['Oblique head of left adductor hallucis'] = belly([(10.3, 3.35, 0.4, 0.35, 0.3), (9.5, 3.15, 2.2, 0.75, 0.55), (8.95, 2.75, 4.1, 0.9, 0.6), (8.3, 2.05, 5.8, 0.55, 0.45), (7.95, 1.75, 6.8, 0.3, 0.25), (7.85, 1.75, 8.3, 0.18, 0.2)], (0.5, 1.2), depth=0.02)
    out['Transverse head of left adductor hallucis'] = belly([(12.5, 1.4, 4.9, 0.25, 0.16), (11.1, 1.45, 5.7, 0.5, 0.25), (9.7, 1.55, 6.2, 0.5, 0.27), (8.45, 1.65, 6.6, 0.32, 0.22), (7.9, 1.7, 6.9, 0.2, 0.18)], (0.3, 0.8), side=(0, 0, 1), depth=0.0, lift=False)
    out['Flexor digiti minimi brevis of left foot'] = belly([(11.1, 2.45, -0.3, 0.3, 0.2), (11.8, 1.9, 1.2, 0.5, 0.38), (12.7, 1.3, 3.3, 0.5, 0.36), (13.2, 1.25, 5.0, 0.3, 0.24), (13.6, 1.3, 6.4, 0.2, 0.17)], (0.4, 1.0), depth=0.02)
    out['Opponens digiti minimi of left foot'] = belly([(11.55, 2.25, 0.55, 0.22, 0.17), (12.1, 2.1, 1.6, 0.32, 0.28), (12.75, 1.8, 3.5, 0.24, 0.24)], (0.3, 0.1), depth=0.0, lift=False)
    ray = lambda k, t: vec(METATARSALS[k][0]) + t * (vec(METATARSALS[k][1]) - vec(METATARSALS[k][0]))
    between = lambda k, t, up: tuple((ray(k, t) + ray(k + 1, t)) / 2 + vec(0, up, 0))
    out['Dorsal interossei of left foot'] = group([belly([(*between(k, 0.14, 0.45), 0.3, 0.3), (*between(k, 0.35, 0.25), 0.75, 0.6), (*between(k, 0.62, 0.15), 0.75, 0.5), (*between(k, 0.88, 0.15), 0.35, 0.3), (*beside_toe(*end), 0.12, 0.18)], (0, 1.0), depth=0.0, lift=False) for k, end in enumerate(((1, -1), (1, 1), (2, 1), (3, 1)))])
    out['Plantar interossei of left foot'] = group([belly([(*(ray(k, 0.15) + vec(-0.3, -0.7, 0)), 0.22, 0.25), (*(ray(k, 0.42) + vec(-0.5, -0.5, 0)), 0.34, 0.36), (*(ray(k, 0.8) + vec(-0.68, -0.3, 0)), 0.22, 0.25), (*beside_toe(k, -1, 0.05), 0.12, 0.16)], (0, 0.9), depth=0.0, lift=False) for k in (2, 3, 4)])
    short = belly([(9.6, 5.5, -3.4, 0.35, 0.3), (10.3, 5.8, -2.0, 0.7, 0.5, -60), (10.6, 6.05, -0.2, 0.85, 0.45, -50), (10.6, 6.0, 1.0, 0.65, 0.3, -40), (10.5, 5.8, 2.0, 0.3, 0.1, -40)], (0.4, 1.0), depth=0.02)
    slips = [laid([(10.2 + 0.35 * n, 6.25 - 0.25 * n, 0.4), (9.95 + 0.5 * n, 6.4 - 0.45 * n, 1.5), *over_toe(n + 1, 0.05, 1, 0.42)[:4]], bones, 0.13) for n in range(3)]
    out['Left extensor digitorum brevis'] = short.join(*[cord(line, [0.4, 0.36, 0.22, 0.16, 0.14, 0.13], [0.2, 0.17, 0.12, 0.1, 0.1, 0.1], land=True) for line in slips], k=0.12)
    out['Left extensor hallucis brevis'] = belly([(9.3, 5.7, -3.2, 0.3, 0.25), (9.55, 6.7, -1.6, 0.6, 0.45, -20), (9.1, 7.45, 0.4, 0.7, 0.35, -15), (8.6, 6.95, 2.1, 0.4, 0.22), (8.0, 5.8, 3.7, 0.2, 0.12), (7.5, 4.25, 6.4, 0.2, 0.11), (7.45, 3.45, 8.2, 0.2, 0.1), (7.5, 2.95, 9.2, 0.25, 0.1)], (0.4, 4.2), depth=0.02)
    trunk = cord([(9.35, 9.35, -1.75), (9.45, 8.4, -0.6), (9.55, 8.05, 0.3)], [0.62, 0.68, 0.6], [0.2, 0.17, 0.12])
    long = [laid([(9.2 + 0.2 * n, 8.45, -0.6), (9.1 + 0.42 * n, 7.9 - 0.18 * n - 0.06 * n * n, 0.9), *over_toe(n + 1, 0.26, 3)], bones + [out['Left extensor hallucis brevis'], out['Left extensor digitorum brevis']], 0.16) for n in range(4)]
    out['Left tendon of extensor digitorum longus'] = trunk.join(*[cord(line, [0.22, 0.24, 0.23, 0.23, 0.23, 0.24, 0.22, 0.2, 0.17, 0.2, 0.2], [0.13, 0.12] + [0.11] * 9, land=True) for line in long], k=0.12)
    # the aponeurosis of the sole: bundles of fibres from the heel, fanning out and gathering into a slip for each toe; a few run across
    lines, slip = [], lambda n, u, t: (1 - t) * vec(6.6 + 0.76 * (n + 0.5 + 0.42 * u), 1.75 - 0.19 * (n + 0.5), 2 - 0.3 * n) + t * (vec(METATARSALS[n][1]) * vec(1, 0, 1) + vec(0.3 * u, 0.66 - 0.04 * n + 0.1 * (n == 0), -1.0))
    for n in range(5):
        for u in (-1, -0.5, 0, 0.5, 1): f = (n + 0.5 + 0.42 * u) / 5; lines.append([(6.6 + 0.55 * f, 1.0, -7.2), (6.75 + 1.3 * f, 1.25 - 0.1 * f, -5.0), (6.75 + 2.6 * f, 1.65 - 0.55 * f, -1.5), slip(n, u, 0), slip(n, 0.85 * u, 0.5), slip(n, u, 1)])
    cross = [[slip(n, u, t) + vec(0, 0.03, 0) for n in range(5) for u in (-1, 1)] for t in (0.45, 0.62, 0.8)]
    out['Left plantar aponeurosis'] = strands(lines + cross, [[0.09, 0.1, 0.12, 0.13, 0.11, 0.06]] * 25 + [[0.07] * 10] * 3, [[0.15, 0.13, 0.1, 0.09, 0.075, 0.06]] * 25 + [[0.055] * 10] * 3, (0, -1, 0))
    out['Left superficial transverse metatarsal ligament'] = cord([(6.7, 0.6, 7.3), (8.5, 0.5, 7.85), (10.3, 0.44, 7.4), (12.0, 0.4, 6.5), (13.5, 0.5, 5.4)], [0.4, 0.5, 0.5, 0.5, 0.4], 0.08, side=(0, 0, 1))
    return out
FOOT_RANK = {'Dorsal interossei of left foot': 1, 'Plantar interossei of left foot': 1, 'Opponens digiti minimi of left foot': 1, 'Oblique head of left adductor hallucis': 2, 'Transverse head of left adductor hallucis': 2, 'Medial head of left flexor hallucis brevis': 2, 'Lateral head of left flexor hallucis brevis': 2,
    'Flexor digiti minimi brevis of left foot': 2, 'Left extensor hallucis brevis': 2, 'Left extensor digitorum brevis': 2, 'Left flexor accessorius': 2, 'Lumbricals of left foot': 2, 'Left flexor digitorum brevis': 4, 'Left abductor hallucis': 4, 'Abductor digiti minimi of left foot': 4, 'Left tendon of extensor digitorum longus': 4, 'Left plantar aponeurosis': 6, 'Left superficial transverse metatarsal ligament': 7}

# ---- small parts: retinacula, sheaths, bursae
# the tendons' sleeves: where each runs, and how thick it is
SHEATHS = {'tibialis anterior': ('leg', [(8.55, 14.2, -2.0), (8.3, 12.2, -1.85), (7.7, 9.4, -1.1), (7.0, 7.7, 0.1)], [0.42, 0.52, 0.55, 0.48]), 'extensor hallucis longus': ('foot', [(9.25, 13.5, -2.6), (8.8, 11.2, -2.0), (8.35, 9.0, -1.15), (7.9, 7.65, 0.4), (7.6, 6.9, 2.3)], [0.34, 0.38, 0.4, 0.38, 0.35]),
    'extensor digitorum longus': ('leg', [(10.05, 13.6, -3.1), (9.75, 11.6, -2.6), (9.4, 9.3, -1.75), (9.45, 8.25, -0.55), (9.6, 7.65, 0.5)], [0.6, 0.68, 0.76, 0.82, 0.9], [0.42, 0.36, 0.33, 0.29, 0.25]), 'tibialis posterior': ('foot', [(5.8, 10.3, -5.35), (5.35, 9.0, -5.3), (5.0, 7.2, -4.4), (5.05, 6.2, -3.0)], [0.36, 0.42, 0.42, 0.38]),
    'flexor digitorum longus': ('foot', [(5.85, 10.3, -6.0), (5.5, 8.9, -5.9), (5.15, 7.5, -5.7), (5.15, 5.7, -4.6), (5.9, 4.2, -3.0)], [0.36, 0.4, 0.38, 0.36, 0.34]), 'flexor hallucis longus': ('foot', [(7.45, 9.4, -6.4), (6.95, 6.8, -6.7), (6.45, 5.0, -5.7), (6.35, 4.0, -3.9)], [0.45, 0.4, 0.37, 0.35])}
# the bursae: low and high corner of the space each fills
BURSAE = {'iliopectineal bursa': ('leg', (7.15, 84.8, 2.15), (9.3, 87.7, 2.95)), 'anserine bursa': ('leg', (4.8, 36.5, -3.1), (6.2, 39.3, -1.5)), 'deep infrapatellar bursa': ('leg', (7.6, 39.9, 0.05), (9.3, 41.6, 0.6)), 'inferior subtendinous bursa of biceps femoris': ('leg', (11.8, 40.8, -5.4), (12.4, 42.1, -4.6)),
    'lateral subtendinous bursa of gastrocnemius': ('leg', (9.8, 46.6, -5.2), (11.3, 48.4, -4.0)), 'medial subtendinous bursa of gastrocnemius': ('leg', (5.2, 47.9, -4.5), (6.8, 49.8, -3.6)), 'semimembranosus bursa': ('leg', (3.5, 40.0, -5.3), (4.7, 42.2, -4.0)), 'subcutaneous bursa of lateral malleolus': ('foot', (10.5, 6.0, -5.7), (11.05, 8.2, -3.9)),
    'subcutaneous bursa of medial malleolus': ('foot', (4.45, 7.7, -4.3), (5.1, 10.1, -2.2)), 'subcutaneous bursa of tuberosity of tibia': ('leg', (7.3, 36.5, -0.1), (9.1, 38.8, 0.7)), 'subcutaneous calcaneal bursa': ('foot', (5.9, 2.4, -9.9), (7.9, 5.1, -9.1)), 'subcutaneous infrapatellar bursa': ('leg', (7.4, 39.9, 0.75), (9.6, 42.2, 1.3)),
    'subcutaneous prepatellar bursa': ('leg', (7.5, 43.2, 2.05), (9.3, 45.2, 2.5)), 'subcutaneous trochanteric bursa': ('leg', (15.2, 81.5, -3.3), (16.0, 84.3, -1.4)), 'subfacial prepatellar bursa': ('leg', (7.5, 43.1, 1.85), (9.3, 45.1, 2.15)), 'subtendinous bursa of iliacus': ('leg', (8.9, 77.5, -2.9), (10.1, 79.8, -1.7)),
    'subtendinous bursa of sartorius': ('leg', (5.5, 37.8, -1.7), (6.6, 39.8, -0.7)), 'subtendinous bursa of tibialis anterior': ('foot', (5.75, 4.6, 1.5), (6.5, 6.1, 2.7)), 'subtendinous calcaneal bursa': ('foot', (6.2, 5.0, -8.9), (7.9, 7.4, -7.9)), 'subtendinous prepatellar bursa': ('leg', (7.4, 42.9, 1.6), (9.4, 45.2, 1.95)),
    'superior bursa of biceps femoris': ('leg', (5.4, 79.4, -5.1), (6.9, 81.3, -4.3)), 'suprapatellar bursa': ('leg', (7.0, 49.5, -0.1), (9.9, 56.0, 0.9)), 'trochanteric bursa of gluteus maximus': ('leg', (12.6, 81.5, -4.7), (14.2, 84.6, -3.5)), 'trochanteric bursa of gluteus medius': ('leg', (13.6, 83.6, -3.4), (14.8, 85.7, -2.2)), 'trochanteric bursa of gluteus minimus': ('leg', (13.4, 83.7, -1.5), (14.7, 85.7, -0.1))}
def small_parts(body, made, before, sacs):
    b = body.bones; bone = lambda n: b[f'Left {n}']; tibia, fibula, femur, patella, talus, heel = (bone(n) for n in ('tibia', 'fibula', 'femur', 'patella', 'talus', 'calcaneus')); m = lambda n: made[f'Left {n}']
    sleeves = {name: sheath(*shape) for name, (_, *shape) in SHEATHS.items()}
    for name, (group, *_) in SHEATHS.items(): body.muscle(f'Left tendon sheath of {name}', sleeves[name], group, voxel=0.05)
    def put(name, group, *bands): body.add(f'Left {name}', join(*bands, k=0.1).toned(True), 'muscles', group, voxel=0.045)
    front = [tibia, fibula, sleeves['tibialis anterior'], sleeves['extensor hallucis longus'], sleeves['extensor digitorum longus'], m('fibularis tertius'), m('tibialis anterior'), m('tendon of extensor digitorum longus')]; tops = front + [talus, heel, b['Navicular bone of left foot'], bone('medial cuneiform bone'), bone('cuboid bone'), m('extensor digitorum brevis'), m('extensor hallucis brevis')]
    put('superior extensor retinaculum of ankle', 'leg', ribbon([(6.3, 12.6, -2.4), (7.6, 12.6, -1.4), (9.0, 12.6, -1.6), (10.2, 12.6, -2.9), (10.75, 12.6, -4.2)], 1.4, front))
    # a Y lying on its side: the stem from the heel bone, one arm to the inner ankle, one round the inner side of the foot
    put('inferior extensor retinaculum of ankle', 'foot', ribbon([(10.2, 4.7, -3.0), (10.5, 6.3, -1.9), (9.9, 7.9, -0.8), (8.7, 8.7, -0.5), (7.5, 9.1, -0.8), (6.0, 9.2, -1.6), (5.0, 8.9, -2.8)], [0.6, 0.65, 0.7, 0.7, 0.65, 0.6], tops), ribbon([(9.6, 8.0, -0.5), (8.6, 8.1, 0.5), (7.5, 7.7, 1.2), (6.4, 6.5, 1.3), (5.7, 5.0, 1.0)], [0.55, 0.65, 0.6, 0.55], tops))
    outside = [fibula, heel, talus, m('fibularis longus'), m('fibularis brevis')]
    put('superior fibular retinaculum', 'foot', ribbon([(10.7, 7.2, -4.9), (10.7, 6.7, -6.1), (9.7, 5.8, -7.1), (8.6, 5.0, -7.7)], [0.7, 0.8, 0.75, 0.7], outside))
    put('inferior fibular retinaculum', 'foot', ribbon([(10.4, 5.3, -3.0), (10.6, 4.3, -3.6), (10.1, 3.3, -4.2), (9.1, 2.5, -4.8)], [0.5, 0.6, 0.6, 0.5], outside + [bone('cuboid bone')]))
    put('flexor retinaculum of ankle', 'foot', ribbon([(4.9, 8.2, -3.6), (4.6, 7.4, -5.0), (5.0, 6.0, -6.4), (5.7, 4.4, -7.6)], [0.8, 1.2, 1.4, 1.3], [tibia, talus, heel, sleeves['tibialis posterior'], sleeves['flexor digitorum longus'], sleeves['flexor hallucis longus'], ellipsoid((6.3, 6.6, -5.6), (1.0, 2.6, 1.2))]))
    # one sheet at each side of the kneecap, from the tendon of the great muscle above it down to the shin bone, and back to the side of the knee
    knee = [femur, patella, tibia, bone('articular cartilage of femur at knee'), ellipsoid((8.2, 45.5, -0.2), (2.0, 2.0, 1.0)), ellipsoid((8.3, 42.6, -1.6), (3.6, 2.2, 1.7)), m('vastus medialis'), m('vastus lateralis')]
    inner = veil([[(7.0, 47.2, 1.6), (5.6, 47.2, 1.4), (4.3, 47.0, 0.0), (3.6, 46.7, -1.6)], [(7.0, 45, 1.5), (5.6, 45, 1.0), (4.0, 45.0, -0.7), (3.4, 45.2, -2.6)], [(7.1, 43, 1.3), (6.0, 43, 0.7), (4.6, 43, -0.4), (3.6, 43.3, -2.0)], [(7.4, 41, 0.7), (6.5, 41, 0.4), (5.4, 41, -0.2), (4.5, 41.4, -1.2)], [(7.5, 39.2, 0.4), (6.9, 39.2, 0.2), (6.3, 39.3, -0.1), (5.8, 39.6, -0.4)]], knee)
    outer = veil([[(9.7, 47.2, 1.6), (10.8, 47.1, 1.0), (11.6, 46.8, 0.0), (12.0, 46.5, -1.2)], [(9.8, 45, 1.5), (10.9, 44.9, 0.6), (11.45, 44.9, -0.7), (11.6, 45, -1.6)], [(9.7, 43, 1.3), (10.6, 43, 0.5), (11.25, 43, -0.5), (11.45, 43.1, -1.1)], [(9.4, 41, 0.7), (10.0, 41, 0.4), (10.6, 41.1, -0.1), (11.0, 41.3, -0.7)], [(9.2, 39.3, 0.35), (9.6, 39.3, 0.25), (10.0, 39.5, 0.0), (10.3, 39.8, -0.3)]], knee)
    put('medial patellar retinaculum', 'leg', inner); put('lateral patellar retinaculum', 'leg', fit(outer, [m('iliotibial tract')], 0.02))
    for name, (group, low, high) in BURSAE.items():
        if 'malleolus' in name: middle, size = (vec(low) + vec(high)) / 2, (vec(high) - vec(low)) / 2; body.add(f'Left {name}', layer(over([tibia, fibula]), ellipsoid(middle, size * vec(2.5, 0.9, 0.9)), 0.2, lift=0.03).toned(True), 'muscles', group, voxel=0.045)      # a pad on the bone
        elif 'subcutaneous trochanteric' in name: body.add(f'Left {name}', layer(over([m('iliotibial tract'), ellipsoid((13.9, 82.9, -1.1), (1.4, 6.0, 6.0))]), ellipsoid((vec(low) + vec(high)) / 2, (vec(high) - vec(low)) / 2 * vec(1.6, 0.95, 0.95)), 0.2, lift=0.03).toned(True), 'muscles', group, voxel=0.05)      # a pad on the band
        else: body.add(f'Left {name}', sacs[name], 'muscles', group, voxel=0.045)
    arch = sweep([(7.0, 88.1, 4.95), (6.2, 87.3, 4.6), (5.3, 86.4, 4.0), (5.0, 86.1, 3.7)], [0.5, 0.4, 0.4, 0.5], 0.09, side=(0.5, -0.3, -0.8), power=3, step=0.06).toned(True); body.muscle('Left iliopectineal arch', arch, 'leg', under=before(arch) + ('Left pectineus',), voxel=0.045)
    # the wide fascia: one skin round the whole thigh, from the crest of the hip bone to the knee
    seat = [body.parts[n]['shape'] for n in ('Left gluteus maximus', 'Left gluteus medius', 'Left gluteus minimus', 'Left iliacus', 'Left psoas major', 'Left obturator externus', 'Left quadratus femoris') if n in body.parts]; core = sweep([(6.5, 80, -0.5), (7.5, 70, -0.8), (7.5, 58, -1.2), (7.5, 47, -2.4)], [4.0, 5.0, 4.0, 3.2], [3.0, 3.5, 3.2, 2.4])
    thigh_ = [made[n] for n in made if n in THIGH_NAMES] + seat + [core, femur, bone('hip bone'), patella, inner, outer] if 'Left hip bone' in b else None
    if thigh_:      # it stops in an arch over the kneecap
        room = box((8.6, 71.5, -2.5), (8.7, 28.0, 10.0), round=0.3).cut(ellipsoid((8.4, 43.0, 3.0), (3.0, 5.0, 4.5))).keep(half((6.5, 87.5, 4.5), (-0.62, 0.78, 0.35))).keep(half((6.0, 87.0, 0), (-0.8, 0.6, 0)))
        body.add('Left fascia lata', layer(sampled(over(thigh_, 0.9), room.lo - 0.3, room.hi + 0.3, blur=0.4), room, 0.2, lift=0.1).toned(True), 'muscles', 'leg', voxel=0.095)


BROAD |= {'Medial head of left gastrocnemius', 'Lateral head of left gastrocnemius', 'Left adductor magnus', 'Left vastus medialis', 'Short head of left biceps femoris', 'Left soleus'}
def add(body):
    before = earlier(body); BONES[:] = [shape for name, shape in body.bones.items() if not re.search(r'\bright\b', name, re.I)]; first = thigh([body.parts[n]['shape'] for n in ('Left gluteus maximus', 'Left gluteus medius', 'Left gluteus minimus') if n in body.parts]); THIGH_NAMES.extend(first); made = {**first, **calf(), **foot(body)}
    firm = BONES + [part['shape'] for name, part in body.parts.items() if part['layer'] == 'muscles' and name not in made and not re.search(r'bursa|sheath|\bright\b', name, re.I)]; sacs, made = pocket(made, {name: corners for name, (_, *corners) in BURSAE.items() if not re.search('malleolus|subcutaneous trochanteric', name)}, firm)
    rank = {name: {**THIGH_RANK, **CALF_RANK, **FOOT_RANK}.get(name, 2) for name in made}
    fine = lambda name: 0.05 if name in FOOT_RANK else 0.065 if re.search('hallucis|digitorum|fibularis|tibialis|plantaris|calcaneal|iliotibial|gracilis|vastus|sartorius', name) else 0.085
    for name, shape in pack(made, rank).items(): body.muscle(name, shape, 'foot' if name in FOOT_RANK or 'tertius' in name else 'leg', under=before(shape), voxel=fine(name))
    small_parts(body, made, before, sacs)
THIGH_NAMES = []
