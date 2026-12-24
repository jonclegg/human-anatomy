# The clothes: plain sports shorts and a sports top with a form of their own. The cloth is hung round the body, not laid on it:
# each level's outline is drawn tight round trunk or thigh like a string, smoothed from level to level and let out.
import numpy
from scipy import ndimage
from scipy.spatial import ConvexHull
from shapes import Shape, _smooth_max, _smooth_min

STEP = 0.5                                # the grid the cloth is hung on, cm


def ramp(v, a, b): t = numpy.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def between(*places, behind=None):
    """how far out a garment reaches at each height: midway between the body and the arm"""
    y, x = numpy.array(places, float).T; front = lambda at, z: numpy.interp(at, y, x)
    if behind is None: return front
    back = between(*behind); return lambda at, z: numpy.where(z < 0, back(at, z), front(at, z))

def hung(skin, low, high, sides, smooth, fork=None):
    """how far a point is from a string drawn round the body at its height, for heights low to high; below `fork` round each thigh on its own"""
    lo = numpy.array([-24.0, low - 3, -19.0]); n = numpy.ceil((numpy.array([24.0, high + 3, 21.0]) - lo) / STEP).astype(int) + 1; x, y, z = (lo[c] + STEP * numpy.arange(n[c]) for c in range(3)); X, Z = numpy.meshgrid(x, z, indexing='ij'); flat = numpy.column_stack([X.ravel(), Z.ravel()])
    def string(points):
        turn = ConvexHull(points).equations; return (flat @ turn[:, :2].T + turn[:, 2]).max(1).reshape(X.shape)
    around, legs = numpy.zeros((len(y), *X.shape)), numpy.zeros((len(y), *X.shape))
    for k, height in enumerate(y):
        away = skin.f(numpy.column_stack([flat[:, 0], numpy.full(len(flat), height), flat[:, 1]])); near = numpy.abs(away) < 0.8; edge = flat[near] ; edge = edge[numpy.abs(edge[:, 0]) < sides(numpy.full(len(edge), height), edge[:, 1])]; far = away[near & (numpy.abs(flat[:, 0]) < sides(numpy.full(len(flat), height), flat[:, 1]))]
        # the points near the skin, each set on it along the line from the middle of the body or of the thigh
        def set_on(some, distance, middle): way = some - middle; long = numpy.linalg.norm(way, axis=1, keepdims=True).clip(1); return some - way / long * distance[:, None]
        around[k] = string(set_on(edge, far, numpy.array([0.0, edge[:, 1].mean()])))
        if fork is not None and height < fork + 8:
            left = edge[:, 0] > 0.4; one = string(set_on(edge[left], far[left], edge[left].mean(0))); legs[k] = numpy.minimum(one, one[::-1])
    if fork is not None: share = ramp(y, fork - 1, fork + 7)[:, None, None]; around = around * share + legs * (1 - share)
    field = ndimage.gaussian_filter(around, (smooth / STEP, 0.8 / STEP, 0.8 / STEP), mode='nearest').transpose(1, 0, 2); return lambda p: ndimage.map_coordinates(field, ((p - lo) / STEP).T, order=1, mode='nearest')

def shell(outer, skin, edge, lo, hi, thick=0.36, apart=None):
    """cloth of some thickness whose outside is outer(p), never nearer to the skin than 1.5 mm, cut off where edge(p) > 0; apart(p) > 0 keeps the two legs of it from each other"""
    def f(p): d = _smooth_min(outer(p), skin.f(p) - 0.15, 0.5); d = d if apart is None else _smooth_max(d, apart(p), 0.5); return _smooth_max(numpy.maximum(d, -d - thick), edge(p), 0.12)
    return Shape(f, lo, hi)

def shorts(skin, hem, waist, fork, sides, ease, flare, folds, fall=None):
    """ease: room at the waist; flare: more of it for each cm further down; folds: how deep they hang at the hem; fall: (height, how far forward) of a broad front panel that falls straight from
    the belly, with room behind it for his genitals, which the skin leaves out"""
    body = hung(skin, hem, waist, sides, 2.5, fork)
    def cloth(p):
        if fall is None: return body(p)
        far = numpy.interp(p[:, 1], *numpy.array(fall[::-1], float).T); panel = ((numpy.abs(p[:, 0]) / 13.5) ** 2.3 + (p[:, 2].clip(0) / far) ** 2.3) ** (1 / 2.3); return _smooth_min(body(p), (panel - 1) * far - 3 * numpy.minimum(p[:, 2], 0), 2.5)
    def outer(p):
        x, y, z = p.T; down = (waist - y).clip(0); middle = numpy.where(y < fork + 4, 9.0, 0.0) * ramp(fork + 4 - y, 0, 6); turn = numpy.arctan2(numpy.abs(x) - middle, z + 1); loose = ramp(down, 6, waist - hem)
        room = ease + flare * down + folds * loose * (numpy.sin(5 * turn + 0.6) + 0.5 * numpy.sin(9 * turn + 0.05 * y + 2.0))
        room = room + 0.12 * ramp(y, waist - 3.6, waist - 3.3) - 0.07 * numpy.exp(-((y - waist + 3.7) / 0.18) ** 2) + 0.025 * numpy.sin(70 * numpy.arctan2(x, z)) * ramp(y, waist - 3.4, waist - 2.8)      # the waistband, gathered
        return cloth(p) - room - 0.06 * (1 - ramp(y, hem + 1.7, hem + 1.85))                                                                                                     # the turned hem
    edge = lambda p: numpy.maximum(numpy.maximum(hem - p[:, 1], p[:, 1] - waist - 0.05 * p[:, 2]), numpy.abs(p[:, 0]) - sides(p[:, 1], p[:, 2]))
    return shell(outer, skin, edge, (-24, hem - 1, -19), (24, waist + 2, 21), apart=lambda p: 0.12 - numpy.abs(p[:, 0]) - 3 * ramp(p[:, 1], fork - 5, fork - 1))

def top(skin, hem, sides, armhole, neckline):
    """a sports top: drawn straight across the breasts, wide straps, a broad band below. armhole: an oval seen from the side (its inner end, height, front, half-height, half-depth); neckline: lowest point in front, at the back, half its breadth, its depth. Higher up it widens, so that the straps lie on the shoulders and not on the neck"""
    cloth = hung(skin, hem, 124, lambda y, z: numpy.minimum(sides(y, z), 13.2), 1.4)
    def outer(p): share = ramp(p[:, 1], 121, 126); band = 0.07 * (1 - ramp(p[:, 1], hem + 2.6, hem + 2.8)); return (cloth(p) - 0.42) * (1 - share) + (skin.f(p) - 0.32) * share - band
    def edge(p):
        x, y, z = p.T; (inner, height, front, tall, deep) = armhole; side = numpy.maximum(hem - y, numpy.abs(x) - sides(y, z)); out = _smooth_max(side, numpy.minimum((1 - numpy.hypot((y - height) / tall, (z - front) / deep)) * deep, numpy.abs(x) - inner), 1.5)
        (low, behind, half, depth) = neckline; half = half + numpy.interp(y, (126, 131, 134, 136, 139), (0, 1.1, 1.6, 2.3, 7.0)); middle = numpy.where(z > 0, low, behind) + depth; return numpy.maximum(out, half * (1 - numpy.hypot(x / half, numpy.minimum(y - middle, 0) / depth)))
    return shell(outer, skin, edge, (-18, hem - 1, -19), (18, 140, 21))

def garments(skin, sex):
    if sex == 'male': return {'shorts': (shorts(skin, 60, 101, 72, between((60, 20.0), (90, 20.0), (98, 17.6), (102, 16.6)), 0.3, 0.035, 0.22, fall=[(101, 7.0), (97, 8.3), (92, 9.3), (88, 9.9), (84, 10.2), (76, 10.2), (71, 9.7), (66, 8.8), (60, 8.0)]), '#3d5270')}
    return {'shorts': (shorts(skin, 66, 91.6, 74.3, between((64, 19.8), (84, 19.6), (88, 18.2), (90, 17.2), (92, 16.6)), 0.3, 0.02, 0.1), '#4a5b7a'),
            'top': (top(skin, 109.4, between((109, 14.4), (112, 14.0), (116, 14.0), (120, 14.0), (124, 12.6), (127.5, 10.5), (131, 10.0), (142, 10.0), behind=((109, 14.4), (112, 13.7), (116, 12.6), (120, 11.2), (126, 10.2), (132, 10.0), (142, 10.0))), (9.2, 123.0, 0.6, 10.0, 7.4), (121.5, 125.0, 5.0, 6.0)), '#8a4f63')}
