# The brain and the spinal cord. The hemisphere is one field: a smooth outer form with furrows cut straight down into it. The deep furrows
# run where the crests of two neighbouring gyri, drawn by hand below, are equally far; they also divide the cortex into its named parts.
# The shallower ones between them are grown by a rule that keeps every fold about a centimetre wide, as the real ones are.
import functools
import numpy
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapes import *
from shapes import _ellipsoid_distance, _smooth_max, _smooth_min
from skull import CRANIAL_CAVITY

RIBBON = 0.33            # thickness of the grey cortex, cm
MIDLINE = 0.13           # the flat inner face stands this far from the midline, leaving room for the falx


# ---- the outer form of the left hemisphere, before it is folded
def tent_height(x, z): return 161.2 - 0.42 * numpy.abs(x) + 0.25 * numpy.minimum(z + 4.5, 0)      # the tentorium, which the occipital lobe rests on
def _outer_form():
    dome = join(ellipsoid((0, 163.2, -0.85), (6.6, 6.75, 9.07), axes=[(1, 0, 0), (0, 1, 0.03), (0, -0.03, 1)]), ellipsoid((1.6, 164.2, -2.5), (4.85, 4.75, 4.9)), ellipsoid((1.1, 161.8, -7.35), (2.1, 1.95, 2.25)), ellipsoid((1.1, 162.3, 5.65), (2.2, 1.7, 2.25)), k=1.2)      # the egg, its widest part behind, and the two poles
    temple = join(ellipsoid((3.85, 160.6, 0.55), (2.15, 2.2, 2.85)), ellipsoid((4.4, 161.35, -2.6), (2.3, 2.55, 4.5)), ellipsoid((2.5, 160.55, -0.8), (1.4, 1.2, 2.8)), k=1.0)
    def f(p):
        x, y, z = p.T; back = numpy.clip((0.8 - z) / 3.0, 0, 1); back = back * back * (3 - 2 * back)
        orbit = 160.75 + numpy.tanh(x / 3.2) + 0.03 * z; tent = tent_height(x, z) + 0.33                         # what the frontal lobe and the occipital lobe lie on
        top = _smooth_max(dome.f(p), (orbit * (1 - back) + tent * back - y) * 0.93, 0.75)
        low = _smooth_max(temple.f(p), (tent - 1.3 * (z + 1.2 + numpy.sqrt((z + 1.2) ** 2 + 0.08)) - y) * 0.9, 0.6)
        rock = 159.65 - 1.0 * (0.85 * (z - 0.65 + 0.61 * (x - 1.25))) ** 2                             # the petrous ridge, which dents the temporal lobe from below
        return _smooth_max(_smooth_min(top, _smooth_max(low, (rock - y) * 0.7, 0.4), 0.5), MIDLINE - x, 0.7)
    return Shape(f, (0.05, 157.9, -10.1), (7.1, 170.2, 8.4))
FORM = _outer_form()
def form_slope(p, h=0.03):
    d = FORM.f(p); g = numpy.stack([FORM.f(p + h * e) - d for e in numpy.eye(3)], 1); return d, g / numpy.maximum(numpy.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def onto_form(p, rounds=2):
    for _ in range(rounds): d, n = form_slope(p); p = p - d[:, None] * n
    return p

@functools.cache
def _drawn_in(cell=0.2):
    """on a grid: the way from each point to where it lies in the unbent hemisphere. Where the outer form would meet the bone, the folds are drawn in to 0.8 mm from it, less and less down to 1.8 cm deep"""
    lo = FORM.lo - 0.8; n = numpy.ceil((FORM.hi + 0.8 - lo) / cell).astype(int) + 1; at = numpy.stack(numpy.meshgrid(*[numpy.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) * cell + lo
    d, way = form_slope(at); far = numpy.clip(_smooth_max(CRANIAL_CAVITY.f(at) + 0.08, d, 0.2) - d, 0, 0.6) * numpy.clip(1 + d / 1.8, 0, 1); return lo, cell, (far[:, None] * way).reshape(*n, 3)
def in_skull(shape):
    def back(p): lo, cell, way = _drawn_in(); at = ((p - lo) / cell).T; return p + numpy.stack([ndimage.map_coordinates(way[..., c], at, order=1, mode='nearest') for c in range(3)], 1)
    return shape.warp(back, 0.0)


# ---- the crests of the gyri, drawn as seen from the side (z, y), from the midline (z, y), from above and below (x, z), or placed outright (x, y, z)
def _cast(points, axis, start, way):
    """from far off, straight in until the outer form is met"""
    p = numpy.array(points, float); p[:, axis] = start
    for _ in range(60): p[:, axis] += way * numpy.maximum(FORM.f(p), 0) * 0.8
    return [tuple(q) for q in p]
def side(*points): return _cast([(0, y, z) for z, y in points], 0, 8.0, -1)
def inner(*points): return [(MIDLINE + 0.02, y, z) for z, y in points]
def top(*points): return _cast([(x, 0, z) for x, z in points], 1, 171.0, -1)
def under(*points): return _cast([(x, 0, z) for x, z in points], 1, 156.0, 1)

SUPERIOR_FRONTAL, MIDDLE_FRONTAL = 'Left superior frontal gyrus', 'Left middle frontal gyrus'
OPERCULAR, TRIANGULAR, ORBITAL_PART = [f'{part} part of left inferior frontal gyrus' for part in ('Opercular', 'Triangular', 'Orbital')]
PRECENTRAL, POSTCENTRAL, SUBCENTRAL, PARACENTRAL = 'Left precentral gyrus', 'Left postcentral gyrus', 'Left subcentral gyrus', 'Left paracentral lobule'
ORBITAL, RECTUS, FRONTOMARGINAL, FRONTAL_POLE = 'Left orbital gyri', 'Left gyrus rectus', 'Left frontomarginal gyrus', 'Transverse gyrus of left frontal pole'
SUPERIOR_PARIETAL, SUPRAMARGINAL, ANGULAR, PRECUNEUS = 'Left superior parietal lobule', 'Left supramarginal gyrus', 'Left angular gyrus', 'Left precuneus'
SUPERIOR_TEMPORAL, MIDDLE_TEMPORAL, INFERIOR_TEMPORAL, TEMPORAL_POLE = 'Left superior temporal gyrus', 'Left middle temporal gyrus', 'Left inferior temporal gyrus', 'Left temporal pole'
FUSIFORM, PARAHIPPOCAMPAL, LINGUAL, CUNEUS = 'Left fusiform gyrus', 'Left parahippocampal gyrus', 'Left lingual gyrus', 'Left cuneus'
SUPERIOR_OCCIPITAL, MIDDLE_OCCIPITAL, INFERIOR_OCCIPITAL, OCCIPITAL_POLE = 'Left superior occipital gyrus', 'Left middle occipital gyrus', 'Left inferior occipital gyrus', 'Left occipital pole'
CINGULATE = [f'{part} part of left cingulate gyrus' for part in ('Middle anterior', 'Middle posterior', 'Posterodorsal', 'Posteroventral')]

CRESTS = [
    (SUPERIOR_FRONTAL, top((1.95, -0.7), (2.0, 0.8), (1.95, 2.4), (1.85, 4.0), (1.65, 5.4), (1.35, 6.6))),
    (SUPERIOR_FRONTAL, top((0.6, -0.6), (0.65, 1.0), (0.6, 2.6), (0.65, 4.4), (0.55, 6.0)) + [(0.4, 165.7, 7.3)]),
    (SUPERIOR_FRONTAL, inner((-0.4, 167.9), (1.0, 167.8), (2.5, 167.6), (4.0, 166.9), (5.3, 165.7), (6.0, 164.3), (6.3, 163.2))),
    (MIDDLE_FRONTAL, top((3.2, 0.1), (3.3, 1.4), (3.2, 2.8), (3.1, 4.2), (2.75, 5.5), (2.3, 6.6))),
    (MIDDLE_FRONTAL, side((1.6, 167.1), (2.9, 166.8), (4.2, 166.1), (5.2, 165.2), (5.8, 164.2))),
    (MIDDLE_FRONTAL, side((5.0, 164.3), (5.2, 163.6), (5.1, 162.9))),
    (OPERCULAR, side((2.05, 163.3), (2.4, 164.4), (2.1, 165.5), (2.9, 166.0))),
    (TRIANGULAR, side((3.2, 163.1), (3.35, 164.2), (3.7, 165.2), (4.3, 164.6), (4.2, 163.6))),
    (ORBITAL_PART, side((2.9, 162.15), (3.8, 162.3), (4.6, 162.6))),
    (PRECENTRAL, top((1.1, -2.1), (2.4, -1.8), (3.6, -1.0)) + side((0.1, 166.7), (0.7, 165.6), (1.0, 164.5))), (PRECENTRAL, side((0.35, 166.6), (1.0, 166.2))),
    (POSTCENTRAL, top((1.4, -3.7), (2.7, -3.3), (3.9, -2.6)) + side((-1.5, 166.5), (-0.9, 165.5), (-0.5, 164.8))),
    (SUBCENTRAL, side((1.0, 163.35), (-0.2, 163.75), (-1.4, 164.15))),
    (PARACENTRAL, inner((-2.2, 167.2), (-2.1, 168.4)) + top((0.4, -2.3))), (PARACENTRAL, inner((-3.7, 167.0), (-3.9, 168.2)) + top((0.45, -3.9))),
    (ORBITAL, under((1.95, 6.6), (1.9, 5.2), (1.85, 3.6), (2.1, 2.3))), (ORBITAL, under((3.15, 6.0), (3.1, 4.7), (3.2, 3.2))), (ORBITAL, under((1.9, 4.6), (3.1, 4.6))), (ORBITAL, under((4.2, 5.3), (4.25, 4.0))),
    (RECTUS, under((0.65, 7.0), (0.7, 5.4), (0.7, 3.8), (0.7, 2.2))), (RECTUS, inner((6.4, 162.1), (4.8, 161.7), (3.0, 161.6))),
    (FRONTOMARGINAL, [(0.9, 163.0, 8.0), (2.2, 163.0, 7.6), (3.4, 163.3, 6.8), (4.2, 163.7, 5.9)]), (FRONTAL_POLE, [(0.4, 164.2, 8.0), (1.3, 164.2, 7.9), (2.3, 164.3, 7.5)]),
    (SUPERIOR_PARIETAL, top((0.8, -5.5), (1.9, -5.2), (3.1, -4.6))), (SUPERIOR_PARIETAL, top((0.8, -6.7), (1.9, -6.3), (3.0, -5.7))), (SUPERIOR_PARIETAL, top((0.8, -7.8), (1.7, -7.4), (2.5, -6.9))),
    (SUPRAMARGINAL, side((-1.9, 164.7), (-2.4, 165.8), (-3.1, 166.8), (-4.2, 167.0), (-4.9, 166.0), (-5.1, 164.9))), (SUPRAMARGINAL, side((-3.2, 165.0), (-3.7, 165.9))),
    (ANGULAR, side((-5.7, 167.0), (-6.7, 166.3), (-6.9, 165.1), (-6.3, 164.1))), (ANGULAR, side((-7.7, 165.9), (-7.9, 164.7))),
    (SUPERIOR_TEMPORAL, side((2.9, 160.9), (1.6, 161.7), (0.2, 162.25), (-1.2, 162.8), (-2.7, 163.4), (-4.3, 164.1))),
    (MIDDLE_TEMPORAL, side((2.3, 159.75), (1.0, 160.35), (-0.6, 160.95), (-2.2, 161.5), (-3.7, 162.1), (-5.2, 162.8), (-6.2, 163.0))),
    (INFERIOR_TEMPORAL, side((1.3, 158.9), (0.0, 159.35), (-1.6, 159.8), (-3.2, 160.2), (-4.8, 160.7), (-5.9, 161.2))),
    (TEMPORAL_POLE, [(3.1, 160.7, 3.2), (3.2, 159.7, 3.1), (3.2, 158.8, 2.2), (3.1, 158.5, 1.1)]), (TEMPORAL_POLE, [(4.0, 160.1, 3.0), (4.3, 159.3, 2.4)]),
    (FUSIFORM, under((3.9, -0.6), (3.8, -2.0), (3.7, -3.6), (3.6, -5.4))),
    (PARAHIPPOCAMPAL, [(1.6, 160.3, 1.4), (1.9, 159.6, 0.5), (2.2, 159.4, -0.6), (2.1, 159.8, -2.0), (1.7, 160.5, -3.2)]), (PARAHIPPOCAMPAL, [(1.4, 161.0, 0.6), (1.25, 160.7, -0.6), (1.2, 160.9, -1.8)]),
    (LINGUAL, under((2.0, -4.4), (1.9, -5.8), (1.5, -7.2), (0.9, -8.6))), (LINGUAL, inner((-4.4, 161.4), (-5.8, 161.5), (-7.2, 161.3), (-8.5, 160.9))),
    (CUNEUS, inner((-5.7, 162.9), (-7.0, 163.1), (-8.3, 162.7), (-9.2, 162.2))), (CUNEUS, inner((-7.3, 164.4), (-8.4, 163.9), (-9.1, 163.3))),
    (SUPERIOR_OCCIPITAL, [(1.1, 165.6, -8.6), (1.3, 164.4, -9.3), (1.4, 163.2, -9.7)]), (SUPERIOR_OCCIPITAL, [(2.3, 164.7, -8.6), (2.4, 163.6, -9.0)]),
    (MIDDLE_OCCIPITAL, side((-7.1, 163.6), (-7.9, 162.9), (-8.3, 162.2))), (MIDDLE_OCCIPITAL, side((-6.9, 162.2), (-7.4, 161.2), (-8.1, 160.7))),
    (INFERIOR_OCCIPITAL, side((-6.2, 160.3), (-7.0, 160.0), (-7.8, 159.7))), (INFERIOR_OCCIPITAL, under((3.2, -6.7), (2.5, -7.9))),
    (OCCIPITAL_POLE, [(0.5, 161.6, -9.8), (0.9, 160.6, -9.7), (1.3, 159.8, -9.3)]), (OCCIPITAL_POLE, [(1.6, 161.9, -9.7), (2.2, 160.9, -9.3), (2.3, 160.0, -8.9)]),
    (PRECUNEUS, inner((-4.7, 168.2), (-4.9, 166.9), (-5.5, 165.4), (-5.5, 164.2))), (PRECUNEUS, inner((-6.4, 167.6), (-6.6, 166.2), (-6.9, 165.3))),
    (CINGULATE[0], inner((2.9, 161.4), (4.3, 162.3), (4.75, 163.7), (4.2, 165.2), (2.8, 165.95), (1.1, 166.2))),
    (CINGULATE[1], inner((-0.4, 166.25), (-1.7, 166.0))), (CINGULATE[2], inner((-3.1, 165.5), (-4.2, 164.9), (-4.7, 164.2))), (CINGULATE[3], inner((-4.4, 163.1), (-3.9, 162.0))),
]
GYRI = list(dict.fromkeys(name for name, _ in CRESTS))
def _crest_samples():
    lines = [onto_form(curve(line, step=0.1)[0], 3) for _, line in CRESTS]; return numpy.vstack(lines), numpy.concatenate([[GYRI.index(name)] * len(q) for (name, _), q in zip(CRESTS, lines)])
_SAMPLES, _NAME = _crest_samples()


# ---- the Sylvian fissure: a cleft in from the side that opens over the insula, buried at its floor
SYLVIAN = numpy.array([(-5.2, 165.25), (-4.0, 164.65), (-2.0, 163.85), (0.0, 163.05), (1.5, 162.4), (3.0, 161.45), (4.2, 160.7), (6.0, 160.0)])     # (z, y) on the side of the brain
INSULA = ellipsoid((2.75, 163.45, 0.75), (1.62, 1.8, 2.75))
def sylvian_height(p): return numpy.interp(p[:, 2], *SYLVIAN.T) + 0.12 * (p[:, 0] - 6) * (p[:, 2] < 2) + 0.1 * numpy.sin(2.1 * p[:, 2] + 1)
def fissure(p):
    x, y, z = p.T; inmost = 4.1 - 3.2 * numpy.clip((z - 1.2) / 1.2, 0, 1); open_ = 0.05 + 0.1 * numpy.clip((z - 1.5) / 2, 0, 1)
    cleft = numpy.maximum(numpy.maximum(numpy.abs(y - sylvian_height(p)) - open_, inmost - x), -5.2 - z)
    over = numpy.maximum(numpy.abs(INSULA.f(p) - 0.06) - 0.06, 3.0 - x); return numpy.minimum(cleft, over)


# ---- which gyrus a point belongs to
BELOW = [GYRI.index(name) for name in (SUPERIOR_TEMPORAL, MIDDLE_TEMPORAL, INFERIOR_TEMPORAL, TEMPORAL_POLE, FUSIFORM, PARAHIPPOCAMPAL)]      # the gyri under the fissure
_PLACES = numpy.column_stack([_SAMPLES, numpy.where(numpy.isin(_NAME, BELOW), -1.5, 1.5)]); _TREE = cKDTree(_PLACES)                             # a fourth coordinate holds those above and below it apart
def surface_place(p):
    """at each point: the depth under the outer form, the point of the form over it, and where that lies among the crests"""
    d, n = form_slope(p); q = p - d[:, None] * n; d2, n2 = form_slope(q); q = q - d2[:, None] * n2
    wave = lambda size, seed: numpy.stack([noise(q / size, seed + c) for c in range(3)], 1); x, y, z = p.T
    side_of_fissure = numpy.tanh((y - sylvian_height(p)) / 0.12) * numpy.clip(x - 2.5, 0, 1) * numpy.clip((z + 5.4) / 0.6, 0, 1)
    return d, q, numpy.column_stack([q + 0.55 * wave(3.0, 30) + 0.2 * wave(1.3, 40), 1.5 * side_of_fissure])          # no gyrus runs straight
def nearest_gyrus(place): return _NAME[_TREE.query(place)[1]]
def edge_of(g):
    """a field over places: negative within gyrus g, the distance to its border"""
    own, rest = _PLACES[_NAME == g], _PLACES[_NAME != g]; own_tree, rest_tree = cKDTree(own), cKDTree(rest)
    def f(place): (a, i), (b, j) = own_tree.query(place), rest_tree.query(place); return (a * a - b * b) / 2 / numpy.linalg.norm(own[i, :3] - rest[j, :3], axis=1).clip(0.5)
    return f


# ---- the furrows, as lines of points on the outer form
ONE_GROUP = {name: CINGULATE[0] for name in CINGULATE} | {ORBITAL: ORBITAL_PART}                            # divided by a hairline only: no furrow runs between these
_GROUP = numpy.array([GYRI.index(ONE_GROUP.get(name, name)) for name in GYRI])
PLAIN = [GYRI.index(name) for name in (PRECENTRAL, POSTCENTRAL, SUPERIOR_TEMPORAL, *CINGULATE)]               # one unbroken fold each
class Furrow:
    """a cloud of points along lines: how far a point of the form is from them, and what the nearest one carries"""
    def __init__(self, points, carried):
        self.points, self.carried, self.tree = points, carried, cKDTree(points); near = points[self.tree.query(points, k=min(10, len(points)))[1]]; near = near - near.mean(1, keepdims=True)
        self.along = numpy.linalg.eigh(numpy.einsum('nki,nkj->nij', near, near))[1][:, :, 2]
    def settled(self):
        """the points moved onto the line through their neighbours"""
        near = self.points[self.tree.query(self.points, k=8)[1]].mean(1) - self.points; return self.points + near - (near * self.along).sum(1)[:, None] * self.along
    def __call__(self, q):
        i = self.tree.query(q, k=4)[1]; away = q[:, None] - self.points[i]; along = numpy.abs((away * self.along[i]).sum(2))
        far = numpy.sqrt(numpy.maximum((away ** 2).sum(2) - along ** 2, 0) + numpy.maximum(along - 0.07, 0) ** 2); best = far.argmin(1); row = numpy.arange(len(q)); return far[row, best], self.carried[i[row, best]]
def _borders(points, edges):
    """where the group changes along an edge of the mesh, found by halving; carries the two gyri"""
    name = nearest_gyrus(surface_place(points)[2]); a, b = edges[_GROUP[name[edges[:, 0]]] != _GROUP[name[edges[:, 1]]]].T; from_, to, first, second = points[a], points[b], name[a], name[b]
    for _ in range(8): middle = (from_ + to) / 2; m = nearest_gyrus(surface_place(middle)[2]); same = m == first; from_ = numpy.where(same[:, None], middle, from_); to = numpy.where(same[:, None], to, middle); second = numpy.where(same, second, m)
    good = _GROUP[first] != _GROUP[second]; q = onto_form((from_ + to) / 2)[good]; pair = numpy.sort(numpy.column_stack([first, second])[good], 1)
    cleft = (numpy.abs(q[:, 1] - sylvian_height(q)) < 0.2) & (q[:, 0] > 3.2) & (q[:, 2] > -5.2); return Furrow(q[~cleft], pair[~cleft])      # there the fissure itself divides them
def _grown(points, faces, borders):
    """the lesser furrows. Like the stripes of a zebra: each point is drawn to what its near neighbours are, crown or furrow, and away from what those farther off are, until the pattern settles"""
    corners = points[faces]; area = numpy.linalg.norm(numpy.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 6; share = numpy.bincount(faces.ravel(), numpy.repeat(area, 3), minlength=len(points))
    tree = cKDTree(points); pairs = tree.query_pairs(1.15, output_type='ndarray'); r2 = ((points[pairs[:, 0]] - points[pairs[:, 1]]) ** 2).sum(1); near, wide = FOLD_WIDTH / 4.05, 1.6 * FOLD_WIDTH / 4.05
    def spread_(size): w = numpy.exp(-r2 / size ** 2); m = sparse.coo_matrix((numpy.r_[w, w, numpy.ones(len(points))], (numpy.r_[pairs[:, 0], pairs[:, 1], range(len(points))], numpy.r_[pairs[:, 1], pairs[:, 0], range(len(points))])), shape=(len(points),) * 2).tocsr() @ sparse.diags(share); return sparse.diags(1 / numpy.asarray(m.sum(1)).ravel()) @ m
    pull = (spread_(near) - spread_(wide)).tocsr(); furrow = borders(points)[0] < 0.13; plain = numpy.isin(_NAME[cKDTree(_SAMPLES).query(points)[1]], PLAIN) & (cKDTree(_SAMPLES).query(points)[0] < 0.2)
    state = noise(points / 1.1, 91); unrest = 0.3 * noise(points / 1.9, 17)                          # the unrest keeps the folds from falling into straight ranks
    for _ in range(90): state = pull @ state; state = numpy.tanh(1.7 * (state / state.std() + unrest)); state[plain] = 1; state[furrow] = -1
    level = pull @ state; level /= level.std()
    # the floor of each valley of the pattern: a curved patch fitted round every point, and the point moved to its lowest line
    d, n = form_slope(points); across = numpy.cross(n, numpy.where(numpy.abs(n[:, :1]) < 0.7, [[1.0, 0, 0]], [[0, 1.0, 0]])); across /= numpy.linalg.norm(across, axis=1, keepdims=True); up = numpy.cross(n, across)
    i = tree.query(points, k=30)[1]; away = points[i] - points[:, None]; u, v = (away * across[:, None]).sum(2), (away * up[:, None]).sum(2)
    c = numpy.einsum('nij,nj->ni', numpy.linalg.pinv(numpy.stack([numpy.ones_like(u), u, v, u * u / 2, u * v, v * v / 2], 2)), level[i]); bend, way = numpy.linalg.eigh(numpy.stack([c[:, [3, 4]], c[:, [4, 5]]], 1))
    e = way[:, :, 1]; move = -(c[:, 1:3] * e).sum(1) / bend[:, 1].clip(1e-6); q = onto_form(points + move[:, None] * (e[:, :1] * across + e[:, 1:] * up)); keep = (bend[:, 1] > 17) & (numpy.abs(move) < 0.14) & (c[:, 0] < -0.4); q = q[keep]
    for _ in range(2): q = Furrow(q, q).settled()
    q = q[borders(q)[0] > 0.12]; link = cKDTree(q).query_pairs(0.16, output_type='ndarray'); piece = connected_components(sparse.coo_matrix((numpy.ones(len(link)), link.T), shape=(len(q),) * 2), directed=False)[1]
    q = q[numpy.bincount(piece)[piece] > 14]; name = nearest_gyrus(surface_place(q)[2]); return Furrow(q, numpy.column_stack([name, name]))
FOLD_WIDTH = 1.0        # from furrow to furrow, cm
@functools.cache
def furrows():
    points, faces = mesh(FORM, 0.12); edges = numpy.unique(numpy.sort(numpy.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1), axis=0); borders = _borders(points, edges); return borders, _grown(points, faces, borders)


def rounded(a, b, r):
    """both, with the edge where they meet rounded to radius r"""
    u, v = a + r, b + r; return numpy.hypot(numpy.maximum(u, 0), numpy.maximum(v, 0)) + numpy.minimum(numpy.maximum(u, v), 0) - r
def cortex(p):
    """(the folded surface as a field, the depth, the point of the outer form over it, its place): everything the brain's outside needs"""
    d, q, place = surface_place(p); (big, _), (small, _) = [furrow(q) for furrow in furrows()]; vary = 0.12 * noise(q / 2.5, 9)
    full = d + 0.2 * (1 - numpy.clip(numpy.minimum(big, small) / 0.58, 0, 1)) ** 2                                                   # each fold is full in the middle
    surface = rounded(full, -numpy.maximum(small - 0.055, -(d + 0.65 + vary)), 0.24); surface = rounded(surface, -numpy.maximum(big - 0.04, -(d + 1.15 + vary)), 0.26)
    return rounded(surface, -fissure(p), 0.26), d, q, place


# ---- the grooves with names: strips lying in the floor of the groove between two gyri (or two folds of one), within a stretch (low and high z, low and high y)
SULCI = {
    'Left central sulcus': [(PRECENTRAL, POSTCENTRAL)], 'Marginal branch of left cingulate sulcus': [(PARACENTRAL, PRECUNEUS)],
    'Left calcarine sulcus': [(CUNEUS, LINGUAL), (CUNEUS, OCCIPITAL_POLE)], 'Left collateral sulcus': [(PARAHIPPOCAMPAL, FUSIFORM), (LINGUAL, FUSIFORM)],
    'Left posterior transverse collateral sulcus': [(LINGUAL, INFERIOR_OCCIPITAL)], 'Left anterior occipital sulcus': [(MIDDLE_TEMPORAL, MIDDLE_OCCIPITAL), (INFERIOR_TEMPORAL, INFERIOR_OCCIPITAL), (INFERIOR_TEMPORAL, MIDDLE_OCCIPITAL)],
    'Anterior ramus of left lateral sulcus': [(TRIANGULAR, ORBITAL_PART)], 'Ascending ramus of left lateral sulcus': [(OPERCULAR, TRIANGULAR)],
    'Left lunate sulcus': [(OCCIPITAL_POLE, MIDDLE_OCCIPITAL), (OCCIPITAL_POLE, SUPERIOR_OCCIPITAL)], 'Left occipitotemporal sulcus': [(FUSIFORM, INFERIOR_TEMPORAL)],
    'Left inferior temporal sulcus': [(MIDDLE_TEMPORAL, INFERIOR_TEMPORAL)], 'Left superior temporal sulcus': [(SUPERIOR_TEMPORAL, MIDDLE_TEMPORAL), (ANGULAR, MIDDLE_TEMPORAL)],
    'Left orbital sulci': [ORBITAL], 'Left lateral orbital sulcus': [(ORBITAL_PART, MIDDLE_FRONTAL), (ORBITAL, FRONTOMARGINAL)], 'Left olfactory sulcus': [(RECTUS, ORBITAL)],
    'Left inferior frontal sulcus': [(MIDDLE_FRONTAL, OPERCULAR), (MIDDLE_FRONTAL, TRIANGULAR)], 'Left superior frontal sulcus': [(SUPERIOR_FRONTAL, MIDDLE_FRONTAL)], 'Left paracentral sulcus': [MIDDLE_FRONTAL],
    'Left inferior precentral sulcus': [(PRECENTRAL, OPERCULAR), (PRECENTRAL, MIDDLE_FRONTAL)], 'Left superior precentral sulcus': [(PRECENTRAL, SUPERIOR_FRONTAL)],
    'Left postcentral sulcus': [(POSTCENTRAL, SUPERIOR_PARIETAL), (POSTCENTRAL, SUPRAMARGINAL)], 'Left intraparietal sulcus': [(SUPERIOR_PARIETAL, SUPRAMARGINAL), (SUPERIOR_PARIETAL, ANGULAR)],
    'Left parieto-occipital sulcus': [(PRECUNEUS, CUNEUS), (SUPERIOR_PARIETAL, SUPERIOR_OCCIPITAL), (PRECUNEUS, SUPERIOR_OCCIPITAL)], 'Left subparietal sulcus': [(PRECUNEUS, CINGULATE[2]), (PRECUNEUS, CINGULATE[3])],
    'Intermediate sulcus of Jensen, left parietal lobe': [(SUPRAMARGINAL, ANGULAR)], 'Left transverse occipital sulcus': [(SUPERIOR_OCCIPITAL, MIDDLE_OCCIPITAL), (ANGULAR, MIDDLE_OCCIPITAL), (ANGULAR, SUPERIOR_OCCIPITAL)],
}
STRIP = 0.095     # half-width of a strip
def _strips(pairs):
    """[(the furrow's points, its strip's top and bottom)]"""
    out = []
    for furrow, spans, (high, low) in zip(furrows(), (tuple, str), ((0.68, 1.3), (0.3, 0.7))):
        wanted = [sorted(GYRI.index(g) for g in ((pair, pair) if isinstance(pair, str) else pair)) for pair in pairs if isinstance(pair, spans)]; mine = numpy.any([(furrow.carried == w).all(1) for w in wanted], axis=0) if wanted else numpy.zeros(1, bool)
        if mine.any(): out.append((Furrow(furrow.points[mine], furrow.carried[mine]), high, low))
    return out
def _strip_field(strips, d, q): return numpy.minimum.reduce([numpy.maximum(furrow(q)[0] - STRIP, numpy.maximum(d + high, -(d + low))) for furrow, high, low in strips])
def _where(near, p, away, inside):
    """inside(points) where near, away elsewhere: the folds are costly to ask for"""
    out = away.copy()
    if near.any(): out[near] = inside(p[near])
    return out
def one_piece(shape, cell=0.1, least=0.12, bridge=0.01):
    """the shape without its crumbs: pieces smaller than this share of the largest are dropped, a link thinner than twice the bridge counting as none. Found on first use"""
    known = {}
    def crumbs():
        n = numpy.ceil((shape.hi - shape.lo) / cell).astype(int) + 1; at = numpy.stack(numpy.meshgrid(*[numpy.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) * cell + shape.lo
        pieces, count = ndimage.label(numpy.concatenate([shape.f(part) for part in numpy.array_split(at, len(at) // 200000 + 1)]).reshape(n) < -bridge)
        sizes = numpy.bincount(pieces.ravel(), minlength=count + 1); sizes[0] = 0; good = sizes >= least * sizes.max(); good[0] = False; bad = ~good; bad[0] = False
        way = lambda these: ndimage.distance_transform_edt(~these[pieces]) * cell; return (way(good) - way(bad)) / 2 if bad.any() else numpy.full(n, -9.0)      # above 0 nearer to a crumb than to what stays
    def f(p):
        if not known: known[0] = crumbs()
        return numpy.maximum(shape.f(p), ndimage.map_coordinates(known[0], ((p - shape.lo) / cell).T, order=1, mode='nearest'))
    return Shape(f, shape.lo, shape.hi, shape.tone)
def sulcus(name):
    strips = _strips(SULCI[name]); points = numpy.vstack([furrow.points for furrow, _, _ in strips]); tree = cKDTree(points)
    def strip(p): d, q, _ = surface_place(p); return numpy.maximum(_strip_field(strips, d, q), numpy.maximum(0.05 - fissure(p), -MIDDLE.f(p)))
    def f(p):
        d = FORM.f(p); near = (d < 0) & (d > -1.8); near[near] = tree.query(p[near], distance_upper_bound=2.0)[0] < 2.0; return _where(near, p, numpy.maximum(numpy.abs(d + 0.9) - 0.4, 0.3), strip)
    return one_piece(Shape(f, numpy.maximum(points.min(0) - 1.0, FORM.lo), numpy.minimum(points.max(0) + 1.0, FORM.hi)), 0.08, 0.25)
def gyrus(name):
    g = GYRI.index(name); q = _SAMPLES[_NAME == g]; edge = edge_of(g); mine = [_strips(pairs) for pairs in SULCI.values() if any(name in ([pair] if isinstance(pair, str) else pair) for pair in pairs)]
    def leaf(p):
        surface, d, q, place = cortex(p); out = numpy.maximum(numpy.maximum(edge(place) + 0.012, surface), -(surface + RIBBON))
        for strips in mine: out = numpy.maximum(out, 0.015 - _strip_field(strips, d, q))
        return numpy.maximum(out, numpy.maximum(-MIDDLE.f(p), 0.16 - INSULA.f(p)))
    def f(p): d = FORM.f(p); floor = numpy.where(p[:, 0] > 3.6, 2.7, 1.55); return _where((d < 0.3) & (d > -floor), p, numpy.where(d > 0, d, -d - floor + 0.02), lambda q: numpy.maximum(leaf(q), -(FORM.f(q) + numpy.where(q[:, 0] > 3.6, 2.7, 1.55))))
    return Shape(f, numpy.maximum(q.min(0) - 2.0, FORM.lo), numpy.minimum(q.max(0) + 2.0, FORM.hi))
def insula():
    """five gyri fanning up from its front lower corner, under the lips of the fissure"""
    def f(p):
        x, y, z = p.T; around = numpy.arctan2(z - 1.9, y - 161.2); fan = 0.1 * numpy.abs(numpy.sin(around * 3.1 + 0.5)) ** 0.7
        d = INSULA.f(p); return numpy.maximum(_smooth_max(d + 0.1 - fan, 3.2 - x, 0.2), -(d + 0.42))
    return Shape(f, INSULA.lo, INSULA.hi)
# the upper face of the temporal lobe, hidden in the fissure: Heschl's gyri across it, the flat plane behind them
def lower_lip(p): return numpy.maximum(fissure(p) - 0.42, p[:, 1] - sylvian_height(p) + 0.02)
def heschl():
    def f(p): x, y, z = p.T; d = lower_lip(p); return _smooth_max(numpy.maximum(d + 0.09 * numpy.abs(numpy.sin((z + 0.55 * x) * 3.0)), -(d + 5)), numpy.maximum(numpy.maximum(numpy.abs(x - 4.85) - 0.8, numpy.abs(z + 1.15 + 0.35 * (x - 4.8)) - 1.0), 0.1 - INSULA.f(p)), 0.15)
    return Shape(f, (4.0, 161.9, -2.8), (5.8, 164.6, 0.6))
def temporal_plane():
    def f(p): x, y, z = p.T; return _smooth_max(lower_lip(p), numpy.maximum(numpy.maximum(numpy.abs(x - 5.3) - 0.95, numpy.abs(z + 3.7 + 0.35 * (x - 4.8)) - 1.45), numpy.maximum(0.1 - INSULA.f(p), FORM.f(p) + 0.5)), 0.15)
    return Shape(f, (4.2, 162.6, -5.6), (6.4, 165.6, -1.6))
HIDDEN = {'Left transverse temporal gyri': heschl(), 'Left planum temporale': temporal_plane()}


# ---- the middle of the brain
CALLOSUM_LINE = [(0, 161.95, 1.9), (0, 162.05, 2.9), (0, 162.85, 3.72), (0, 164.1, 3.45), (0, 164.95, 2.1), (0, 165.1, 0.2), (0, 164.85, -1.8), (0, 164.1, -3.5), (0, 163.3, -4.2)]
def callosum():
    bow = lambda p: p + numpy.stack([0 * p[:, 0], 0.05 * p[:, 0] ** 2, 0 * p[:, 0]], 1)               # its sides droop over the ventricles
    return sweep(CALLOSUM_LINE, [1.7, 2.1, 2.35, 2.4, 2.1, 1.95, 2.0, 2.3, 2.35], [0.1, 0.16, 0.3, 0.34, 0.27, 0.24, 0.26, 0.35, 0.5], fibres=(2, 0.05), power=3.5, cap=0.5).warp(bow, 0.35)
CALLOSUM = callosum()
_HOLE = [(-4.4, 163.3), (-3.6, 164.3), (-1.9, 165.0), (0.2, 165.3), (2.2, 165.1), (3.6, 164.2), (3.9, 162.9), (3.3, 161.75), (2.4, 161.4), (1.5, 160.6), (1.0, 159.6), (-1.0, 159.0), (-3.0, 159.6), (-3.7, 161.2), (-4.2, 162.3)]
MIDDLE = join(CALLOSUM.grow(0.05), plate(_HOLE, lambda x, y: 1.1 + 0.65 * numpy.clip((y - 160.9) / 0.7, 0, 1), right=(0, 0, 1), round=0.2), k=0.1)      # the space under the corpus callosum, where no cortex lies
def white(deep):
    """what is left inside the cortex: a blade of it runs up into every gyrus"""
    def f(p):
        d = FORM.f(p); hidden = INSULA.grow(0.6).f(p) < 0
        return _where((d < 0.1) & ((d > -1.95) | hidden), p, d + RIBBON, lambda q: numpy.maximum(_smooth_max(cortex(q)[0] + RIBBON + 0.02, FORM.f(q) + 0.5, 0.25), numpy.where(q[:, 0] > 3.0, 0.44 - numpy.abs(INSULA.f(q) + 0.02), -9)))
    return one_piece(fit(Shape(f, FORM.lo, FORM.hi).cut(MIDDLE), deep, 0.03), 0.12)

def caudate():
    line = [(1.25, 162.55, 2.55), (1.4, 163.35, 2.2), (1.65, 164.0, 1.1), (1.85, 164.1, -0.4), (2.25, 163.7, -1.7), (2.75, 162.8, -2.3), (3.05, 161.95, -1.8), (3.05, 161.6, -0.5), (2.8, 161.5, 0.6)]
    return sweep(line, [0.72, 0.82, 0.6, 0.42, 0.32, 0.22, 0.17, 0.14, 0.12], [0.85, 0.95, 0.6, 0.42, 0.32, 0.22, 0.17, 0.14, 0.12], step=0.08)
def putamen(): return ellipsoid((2.95, 162.95, 0.75), (0.62, 1.25, 2.05), axes=[(1, 0.12, 0.13), (-0.12, 1, 0), (-0.13, 0, 1)]).cut(ellipsoid((1.75, 162.7, 0.6), (0.95, 1.5, 1.9)), k=0.3)
def pallidum(): return ellipsoid((2.3, 162.6, 0.6), (0.55, 0.8, 1.4), axes=[(1, 0.3, 0.2), (-0.3, 1, 0), (-0.2, 0, 1)])
def thalamus(): return join(ellipsoid((1.05, 162.6, -0.7), (0.82, 1.05, 1.7), axes=[(1, 0, 0.18), (0, 1, 0), (-0.18, 0, 1)]), ellipsoid((1.5, 162.45, -1.75), (0.78, 0.72, 0.75)), ellipsoid((0.75, 163.05, 0.35), (0.42, 0.45, 0.55)), k=0.5)
def capsule():
    """the sheet of fibres between the thalamus and caudate within and the lens-shaped nucleus without, bent at its knee and fanning out as it climbs"""
    def f(p):
        x, y, z = p.T; knee = z - 0.75; up = y - 162.8; middle = 1.72 + numpy.where(knee > 0, 0.36, 0.42) * (numpy.sqrt(knee ** 2 + 0.09) - 0.3) + 0.13 * up + 0.1 * numpy.maximum(up, 0) ** 2
        rim = _ellipsoid_distance(numpy.stack([0 * x, y - 163.25, z - 0.3 - 0.2 * up], 1), vec(9, 1.65, 2.6)); ribs = 0.02 * numpy.sin(16 * numpy.arctan2(z - 0.4, y - 160.5)); return rounded(numpy.abs(x - middle) * 0.9 - 0.19 + ribs, rim, 0.12)
    return Shape(f, (0.9, 161.4, -2.7), (4.0, 165.1, 3.4))
def lateral_ventricle():
    body = sweep([(0.6, 163.75, 3.55), (0.8, 164.2, 2.4), (0.85, 164.5, 0.8), (1.0, 164.4, -1.0), (1.6, 163.7, -2.8), (2.2, 162.8, -3.85), (2.0, 162.1, -5.0), (1.35, 161.6, -6.75)], [0.35, 0.62, 0.68, 0.72, 0.8, 0.72, 0.4, 0.12], [0.5, 0.75, 0.48, 0.42, 0.5, 0.72, 0.36, 0.12])
    horn = sweep([(2.3, 162.75, -3.6), (3.1, 162.0, -3.0), (3.5, 161.35, -1.6), (3.3, 161.05, -0.2), (2.95, 160.85, 0.9)], [0.6, 0.5, 0.45, 0.42, 0.3], [0.6, 0.4, 0.26, 0.24, 0.2], side=(1, -0.2, 0))
    return body.join(horn, k=0.5)
def hippocampus():
    """the sea horse: a broad knuckled head in front, the body on the floor of the lower horn, the tail turning up under the corpus callosum"""
    body = sweep([(2.3, 160.55, 1.0), (2.7, 160.55, 0.5), (2.95, 160.7, -0.4), (2.95, 161.05, -1.4), (2.55, 161.6, -2.25), (2.0, 162.0, -2.65)], [0.42, 0.58, 0.46, 0.4, 0.34, 0.18], [0.3, 0.4, 0.34, 0.31, 0.28, 0.14])
    toes = join(*[ellipsoid(c, (0.2, 0.3, 0.42)) for c in ((2.3, 160.75, 0.95), (2.65, 160.8, 0.95), (3.0, 160.78, 0.75))], k=0.1); return body.join(toes, k=0.14)
def fornix():
    crus = sweep([(2.75, 161.0, -0.6), (2.72, 161.45, -1.6), (2.3, 162.2, -2.65), (1.3, 163.15, -2.6), (0.55, 163.62, -1.6), (0.24, 163.72, -0.2), (0.22, 163.4, 0.9), (0.27, 162.5, 1.25), (0.3, 161.6, 0.75)], [0.12, 0.14, 0.18, 0.24, 0.24, 0.17, 0.15, 0.14, 0.12], [0.1, 0.1, 0.1, 0.1, 0.1, 0.13, 0.15, 0.14, 0.12], side=(1, 0.3, 0)); return crus
def third_ventricle():
    rim = [(-2.2, 161.85), (-1.7, 162.5), (-0.8, 163.0), (0.3, 163.2), (1.0, 162.95), (1.25, 162.3), (1.6, 161.5), (1.25, 161.35), (0.95, 160.98), (0.65, 161.3), (-0.2, 161.55), (-1.0, 161.55), (-1.6, 161.6)]
    return plate(rim, 0.11, right=(0, 0, 1), round=0.08).cut(ellipsoid((0, 162.4, -0.35), (1, 0.27, 0.33)), k=0.05)       # the hole is where the two thalami touch
def fourth_ventricle():
    """a tent: its floor the back of the pons and medulla, its peak pushed back into the cerebellum, a horn to each side"""
    floor = sweep([(0, 160.05, -1.62), (0, 159.2, -1.95), (0, 158.0, -2.1), (0, 157.2, -2.2), (0, 156.5, -2.45)], [0.1, 0.45, 0.72, 0.4, 0.08], [0.1, 0.16, 0.2, 0.16, 0.08]); peak = sweep([(0, 158.45, -2.0), (0, 158.5, -3.45)], [0.5, 0.12], [0.75, 0.12], cap=0.5)
    horn = sweep([(0.5, 157.95, -2.1), (1.0, 157.85, -2.3), (1.3, 157.7, -2.0)], [0.2, 0.15, 0.09]); return floor.join(peak, horn, horn.mirror(), k=0.2)

# ---- the brainstem: each half with a flat inner face, so that the two meet at the midline
HALF = half((0.006, 0, 0), (-1, 0, 0))
STEM = [(0, 161.6, -0.6), (0, 160.2, -0.75), (0, 159, -1.0), (0, 157.7, -1.45), (0, 156.6, -1.78), (0, 155.4, -2.1), (0, 154.4, -2.3), (0, 153.8, -2.35)]
def midbrain(): return join(ellipsoid((0, 160.95, -0.85), (1.3, 1.6, 0.95)), sweep([(0.5, 160.2, 0.1), (0.55, 161.6, 0.1)], 0.45, 0.4), k=0.4).keep(half((0, 161.72, 0), (0, 1, 0)), k=0.1).keep(half((0, 160.15, 0), (0, -1, 0)), k=0.1)
def foot():
    """the cerebral peduncle: a ribbed column spreading upward into the hemisphere"""
    return sweep([(0.72, 160.2, 0.1), (0.98, 160.9, 0.12), (1.4, 161.7, 0.05)], [0.52, 0.56, 0.68], [0.42, 0.42, 0.5], side=(1, 0, -0.55), fibres=(18, 0.04), cap=0.2).keep(half((0, 161.77, 0), (0, 1, 0)))
def pons():
    belly = ellipsoid((0, 158.95, -0.62), (1.62, 1.36, 1.12)); back = ellipsoid((0, 158.9, -1.3), (1.15, 1.4, 0.75)); arm = sweep([(0.8, 158.95, -0.9), (1.5, 158.8, -1.4), (2.2, 158.6, -2.3)], [0.75, 0.6, 0.45], [0.85, 0.75, 0.55])
    ribs = lambda p: 0.022 * numpy.sin(p[:, 1] * 24 + 2.0 * numpy.abs(p[:, 0])) * (p[:, 2] > -0.9); all3 = belly.join(back, arm, k=0.6).cut(sweep([(0, 160.4, 0.8), (0, 159, 0.78), (0, 157.5, 0.55)], 0.16, 0.3), k=0.2)       # the groove the basilar artery lies in
    return Shape(lambda p: all3.f(p) + ribs(p), all3.lo, all3.hi).keep(half((0, 160.26, 0), (0, 1, 0)), k=0.1)
def medulla():
    trunk = sweep(STEM[3:], [1.12, 1.0, 0.82, 0.74, 0.74], [0.92, 0.86, 0.72, 0.63, 0.63], cap=0.1); tubers = join(*[sweep([(x, 157.2, -2.35), (x * 0.8, 156.2, -2.55), (x * 0.7, 154.8, -2.75)], [0.1, 0.17, 0.1]) for x in (0.22, 0.58)], k=0.05)
    return trunk.join(tubers, k=0.2).cut(sweep([(0, 157.7, -0.45), (0, 156, -1.0), (0, 154.4, -1.72)], 0.05, 0.16), k=0.08).keep(half((0, 154.405, -2.3), (0, -1, -0.1)))
OLIVE = ellipsoid((0.86, 157.05, -1.3), (0.3, 0.68, 0.36), axes=[(1, 0.1, 0), (-0.1, 1, 0.12), (0, -0.12, 1)])
PYRAMID = sweep([(0.4, 157.6, -0.72), (0.34, 156.9, -0.95), (0.22, 156.3, -1.22)], [0.3, 0.27, 0.16], [0.2, 0.2, 0.13])

# ---- the cerebellum: leaves fanned about a line across the brainstem, so that every fissure runs round from the peduncle to the back
def _cerebellum_form():
    top_ = ellipsoid((0, 159.0, -3.7), (3.7, 2.15, 3.3)); tip = [(1, 0, 0), (0, 1, 0.42), (0, -0.42, 1)]
    ball_ = join(ellipsoid((2.1, 158.15, -4.35), (2.35, 1.65, 2.95), tip), ellipsoid((-2.1, 158.15, -4.35), (2.35, 1.65, 2.95), tip), top_, k=1.2)
    notch = join(sweep([(0, 160.0, -8.9), (0, 158.3, -8.0), (0, 156.6, -6.6), (0, 155.8, -4.6)], [0.3, 0.4, 0.55, 0.65], [0.9, 0.9, 0.8, 0.5]), k=0.3)
    hollow = ellipsoid((0, 158.0, -1.1), (1.7, 3.2, 1.85)); rock = half((3.5, 158, -1.8), (0.52, 0, 0.85)); other_rock = half((-3.5, 158, -1.8), (-0.52, 0, 0.85)); return ball_.cut(notch, k=0.6).cut(hollow, k=0.5).keep(rock, k=0.6).keep(other_rock, k=0.6)      # in front the slope of the petrous bone
BELLOWS = _cerebellum_form(); BELLOWS = Shape(lambda p, form=BELLOWS: _smooth_max(form.f(p), (p[:, 1] - tent_height(p[:, 0], p[:, 2]) + 0.1) * 0.9, 0.3), BELLOWS.lo, BELLOWS.hi)      # it lies under the tentorium
AXIS = (158.45, -2.75)      # height and depth of the line the leaves fan from
def fan(p):
    """degrees round from straight up, over the top, to the back (90) and underneath (180), a little wavy; and the distance from the axis"""
    x, y, z = p.T; out = numpy.maximum(numpy.abs(x) - 0.5, 0); up, behind = y - AXIS[0] + 0.06 * out, AXIS[1] + 0.75 * (1 - numpy.exp(-0.7 * out)) + 0.12 * out - z; return numpy.degrees(numpy.arctan2(behind, up)) % 360, numpy.hypot(up, behind)
def lobule(first, last, middle=None, inmost=0.45, low=(-5.0, 155.9, -8.3), high=(5.0, 161.6, -0.6)):
    """the leaves between two angles; middle: True for the vermis (within 0.55 of the midline), False for the left hemisphere outside it"""
    def f(p):
        angle, r = fan(p); x = p[:, 0]; d = BELLOWS.f(p) + (0.12 * (1 - numpy.clip(numpy.abs(x) / 0.6, 0, 1)) if middle else 0); wide = numpy.radians(1) * r.clip(0.6)
        leaf = numpy.abs(numpy.sin(numpy.radians(angle) * 30 + 0.6 * noise(p / 2.5, 5))); d = d + 0.08 * (1 - leaf) ** 1.5 * numpy.clip(r / 2.2 - 0.2, 0, 1)     # the folia, each a fine ridge
        out = rounded(d, numpy.maximum(first - angle, angle - last) * wide + 0.025, 0.16); out = numpy.maximum(out, inmost - r)
        edge = 0.52 + 0.1 * numpy.sin(numpy.radians(angle * 1.6 - 20)); return numpy.maximum(out, numpy.abs(x) - edge if middle else edge + 0.03 - x)
    return Shape(f, low, high)
def wing():
    base = lobule(305, 361, False); more = lobule(-1, 12, False); return base.join(more)
# where one lobule ends and the next begins, degrees round the fan
VERMIS = [('Lingula of cerebellum', 335, 360), ('Central lobule of vermis of cerebellum', 0, 26), ('Culmen of vermis of cerebellum', 26, 58), ('Declive of vermis of cerebellum', 58, 80), ('Folium of vermis of cerebellum', 80, 92),
          ('Tuber of vermis of cerebellum', 92, 110), ('Pyramis of vermis of cerebellum', 110, 133), ('Uvula of vermis of cerebellum', 133, 158), ('Nodule of vermis of cerebellum', 158, 200)]
HEMISPHERE = [('Left wing of central lobule of cerebellum', 335, 372), ('Left anterior quadrangular lobule of cerebellum', 12, 50), ('Left posterior quadrangular lobule of cerebellum', 50, 72), ('Left superior semilunar lobule of cerebellum', 72, 93),
              ('Left inferior semilunar lobule of cerebellum', 93, 121), ('Left gracile lobule of cerebellum', 121, 137), ('Left biventral lobule of cerebellum', 137, 232)]

# ---- the spinal cord, down the canal
CORD_LINE = [(0, 154.4, -2.3), (0, 152.7, -2.36), (0, 151.0, -2.28), (0, 149.5, -2.2), (0, 148.0, -2.3), (0, 146.6, -2.6), (0, 145.4, -3.0), (0, 143.8, -3.55), (0, 141.9, -4.25), (0, 139.9, -5.0), (0, 137.6, -5.8), (0, 135.0, -6.4), (0, 132.2, -6.72), (0, 129.3, -6.75), (0, 126.4, -6.45), (0, 123.5, -5.9), (0, 120.6, -5.3), (0, 117.5, -4.6), (0, 114.3, -3.88), (0, 111.8, -3.35), (0, 109.6, -2.9)]
CORD_WIDE = [0.59, 0.6, 0.63, 0.68, 0.74, 0.74, 0.7, 0.62, 0.54, 0.5, 0.49, 0.48, 0.48, 0.48, 0.48, 0.49, 0.53, 0.6, 0.56, 0.36, 0.1]          # the swellings for the arms (C5 to T1) and the legs (T11 to L1), then the cone, ending at the top of L2
CORD_DEEP = [0.48, 0.46, 0.45, 0.46, 0.47, 0.46, 0.45, 0.43, 0.41, 0.4, 0.4, 0.4, 0.4, 0.4, 0.4, 0.41, 0.43, 0.46, 0.42, 0.3, 0.1]
CANAL_BELOW = [(0, 109.6, -2.9), (0, 108.0, -2.65), (0, 104.8, -2.45), (0, 101.7, -2.65), (0, 98.8, -3.35), (0, 95.6, -4.75), (0, 93.3, -6.3), (0, 91.0, -7.7), (0, 89.2, -8.45), (0, 88.0, -8.95)]
CORD_TOP = half((0, 154.4, -2.3), (0, 1, 0.1))            # the clean cut where the cord meets the medulla
def along_cord(line, *widths):
    """places points beside a line down the middle: (sideways, forward, off the end, how far along 0..1, the given widths there)"""
    points, s, way = curve(line, step=0.1); own = stations(line); tree = cKDTree(points); given = [spread(w, own, s) for w in widths]
    front = numpy.cross((1.0, 0, 0), way); front *= numpy.sign(front[:, 2:3] + 1e-9)
    def place(p): i = tree.query(p)[1]; d = p - points[i]; return d[:, 0], (d * front[i]).sum(1), (d * way[i]).sum(1) * ((i == 0) | (i == len(s) - 1)), s[i], [w[i] for w in given]
    return place, points.min(0) - 1.2, points.max(0) + 1.2
_PLACE, _LOW, _HIGH = along_cord(CORD_LINE, CORD_WIDE, CORD_DEEP)
def _bar(x, y, a, b, ra, rb):
    a, b = numpy.array(a), numpy.array(b); ab = b - a; t = numpy.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1); return numpy.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]) - (ra + t * (rb - ra))
def horn(front):
    def f(p):
        x, y, over, s, (a, b) = _PLACE(p); u, v, size = numpy.abs(x) / a, y / b, numpy.minimum(a, b)
        d = _smooth_min(_bar(u, v, (0.0, 0.03), (0.2, 0.08), 0.13, 0.13), _bar(u, v, (0.25, 0.12), (0.42, 0.36), 0.15, 0.22), 0.15) if front else _smooth_min(_bar(u, v, (0.0, -0.1), (0.22, -0.12), 0.1, 0.1), _bar(u, v, (0.25, -0.14), (0.46, -0.72), 0.12, 0.09), 0.1)
        return numpy.maximum(numpy.maximum(d * size, numpy.abs(over) - 0.4), size * 0 + (s - 0.965) * 47)
    return Shape(f, _LOW, _HIGH).keep(CORD_TOP)
def cord_white():
    def f(p):
        x, y, over, s, (a, b) = _PLACE(p); u, v = x / a, y / b; k0 = numpy.hypot(u, v); d = (k0 - 1) * numpy.minimum(a, b)
        d = _smooth_max(d, -(_bar(x, v, (0, 1.2), (0, 0.42), 0.03, 0.03) * 1.0), 0.05); d = _smooth_max(d, 0.03 - _bar(x, v, (0, -1.2), (0, -1.0), 0.02, 0.0), 0.06)      # the deep front fissure and the shallow back groove
        d = _smooth_max(d, 0.02 - numpy.hypot(numpy.abs(x) - 0.62 * a, (v + 0.82) * b), 0.06); return numpy.maximum(d, numpy.abs(over) - numpy.where(s > 0.5, 0.12, 0.4))
    return Shape(f, _LOW, _HIGH).keep(CORD_TOP)
# the middle of each gap between the vertebrae, on the left (C3 to L1): its side, height and depth, and the half-width there is room for
ROOT_GAPS = [(1.0, 151.95, -2.18, 0.13), (1.05, 150.35, -1.88, 0.13), (1.05, 148.76, -1.9, 0.13), (1.05, 147.25, -2.0, 0.13), (1.05, 145.93, -2.45, 0.13), (1.05, 144.8, -2.92, 0.13), (1.1, 143.08, -3.6, 0.15), (1.1, 141.36, -4.28, 0.13), (1.1, 139.13, -5.18, 0.1), (1.1, 136.7, -6.02, 0.1),
             (1.1, 134.05, -6.47, 0.12), (1.1, 131.15, -6.72, 0.12), (1.1, 128.27, -6.62, 0.12), (1.1, 125.48, -6.18, 0.12), (1.1, 122.55, -5.62, 0.11), (1.1, 119.52, -4.93, 0.13), (1.1, 116.43, -4.19, 0.16), (1.1, 112.94, -3.34, 0.17), (1.15, 109.65, -2.4, 0.15)]
def dura():
    """the sac round the cord, cut open at its lower end, with the sleeve of each spinal nerve"""
    line = CORD_LINE[:-2] + CANAL_BELOW[:2] + [(0, 106.5, -2.5), (0, 105.5, -2.45)]
    wide = [0.74, 0.8, 0.86, 0.88, 0.92, 0.92, 0.88, 0.8, 0.74, 0.7, 0.68, 0.68, 0.68, 0.68, 0.68, 0.7, 0.74, 0.8, 0.84, 0.86, 0.86, 0.86, 0.86]; deep = [0.63, 0.61, 0.6, 0.6, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.64, 0.66, 0.68, 0.68, 0.68, 0.68, 0.68, 0.68]
    place, low, high = along_cord(line, wide, deep); tree = cKDTree([(0, *gap[1:3]) for gap in ROOT_GAPS])
    sleeves = join(*[cone((0.45, y + 0.12, z - 0.15), (x, y, z), 1.1 * room, room) for x, y, z, room in ROOT_GAPS])
    def f(p):
        x, y, over, t, (a, b) = place(p); k0 = numpy.hypot(x / a, y / b); d = (k0 - 1) * numpy.minimum(a, b); near = tree.query(p)[0] < 2.4; sleeve = numpy.full(len(p), 1.0)
        if near.any(): sleeve[near] = sleeves.f(numpy.stack([numpy.abs(p[near, 0]), p[near, 1], p[near, 2]], 1))
        d = _smooth_min(d, sleeve, 0.1); return numpy.maximum(numpy.maximum(d, -d - 0.12), numpy.abs(over) - 0.4)
    return Shape(f, low - (0.8, 0, 0), high + (0.8, 0, 0)).keep(CORD_TOP).keep(half((0, 105.5, -2.45), (0, -1, 0)))
# where each root (L1 to S4) leaves the cord, where it turns out of the canal, and its way from there: through the gap to its ganglion, or down through the sacrum to its front opening
CAUDA = [(112.6, 110.6, [(1.1, 109.95, -2.4), (1.7, 110.15, -2.1)]), (112.2, 107.5, [(0.95, 107.5, -2.39), (1.7, 107.0, -2.1)]), (111.9, 104.35, [(1.0, 104.33, -2.35), (1.8, 103.8, -2.15)]), (111.5, 101.0, [(1.02, 100.95, -2.47), (1.85, 100.4, -2.1)]), (111.2, 98.0, [(1.15, 97.9, -3.13), (2.1, 97.3, -2.5)]),
         (110.9, 94.6, [(1.0, 94.0, -5.45), (1.65, 93.98, -5.42), (2.15, 93.5, -4.7), (2.25, 93.0, -3.9)]), (110.6, 92.6, [(0.65, 91.98, -6.95), (1.4, 91.87, -6.8), (1.8, 91.45, -6.2), (1.85, 91.1, -5.6)]), (110.4, 90.8, [(0.45, 90.12, -8.05), (1.15, 89.95, -7.83), (1.5, 89.65, -7.4), (1.55, 89.4, -6.95)]), (110.2, 89.3, [(0.4, 88.68, -8.8), (0.95, 88.57, -8.65), (1.25, 88.3, -8.2), (1.3, 88.0, -7.75)])]
def cauda():
    """the roots that run on down below the end of the cord, leaving in pairs, and the thread that ties the cord to the tail bone"""
    canal = curve(CORD_LINE[-4:-1] + CANAL_BELOW, count=400)[0]; at = lambda y: canal[numpy.abs(canal[:, 1] - y).argmin()]; strands = [tube([tuple(at(y) - (0, 0, 0.1)) for y in (109.8, 107, 104, 101, 98, 95.5, 93, 91, 89.5, 88.2)], 0.045)]
    for k, (start, leave, out) in enumerate(CAUDA):
        tilt = numpy.radians(8 + 9 * k); off = vec(0.58 * numpy.cos(tilt) + 0.05, 0, -0.42 * numpy.sin(tilt) + 0.1); room = lambda y: numpy.interp(y, [88, 91, 93.3, 95.6, 99], [0.35, 0.45, 0.6, 0.8, 1.0])
        between = [tuple(at(y) + off * room(y)) for y in numpy.linspace(start - 1.0, leave + 0.5, max(2, int((start - leave) / 2.5)))]
        strands.append(tube([tuple(at(start) + (0.2, 0, -0.05))] + between + out, 0.07 if k < 5 else 0.05))
    one = join(*strands[1:]); return strands[0].join(one, one.mirror())

# ---- the folds of dura between the halves of the brain, and under them
def falx():
    rim = [(7.75, 161.4), (7.2, 164.6), (5.6, 167.1), (3.2, 169.0), (0.3, 170.0), (-2.8, 169.9), (-5.6, 168.7), (-8.0, 166.2), (-9.4, 162.9), (-9.45, 160.6), (-8.4, 160.4), (-5.6, 161.3), (-4.9, 162.6), (-4.5, 164.8), (-2.6, 166.2), (0.6, 166.9), (3.2, 166.3), (4.9, 164.9), (5.8, 162.9), (6.7, 161.2)]
    return plate(rim, 0.075, right=(0, 0, 1), round=0.05)
def tentorium():
    rim = [(0.0, -8.6), (2.1, -8.3), (3.9, -7.1), (5.0, -5.4), (5.3, -3.6), (5.0, -2.5), (4.2, -1.65), (3.2, -0.95), (2.2, -0.2), (1.8, -0.3), (2.0, -1.6), (1.6, -2.9), (0.8, -3.9), (0.0, -4.4)]      # the last of these bound the notch the brainstem passes through
    slab = plate(rim + [(-0.6, -5.2), (-0.6, -7.8)], 0.075, right=(1, 0, 0), up=(0, 0, 1), round=0.05, bulge=lambda x, z: -(tent_height(x, z) + 0.06))
    return Shape(slab.f, (0.0, 158.0, -8.9), (6.1, 161.6, 0.7)).keep(HALF)


def add(body):
    def b(name, shape, group='brain', **more): return body.add(name, shape, 'nerves', group, **{'voxel': 0.05, **more})
    tent = tentorium().keep(CRANIAL_CAVITY); b('Falx cerebri', falx().keep(CRANIAL_CAVITY), voxel=0.06); b('Left tentorium cerebelli', tent, voxel=0.06)
    shown = {}
    def deep(name, shape, under=(), gap=0.02, **more): shown[name] = b(name, one_piece(fit(shape, [shown[n] for n in under], gap), 0.05, 0.5) if under else shape, **more)
    # the nuclei, deepest first; each next one gives way to those before it
    deep('Corpus callosum', CALLOSUM, voxel=0.06); deep('Left thalamus', thalamus()); deep('Left caudate nucleus', caudate(), ['Left thalamus'])
    deep('Left globus pallidus', pallidum(), ['Left thalamus', 'Left caudate nucleus']); deep('Left putamen', putamen(), ['Left globus pallidus', 'Left caudate nucleus'], 0.03)
    deep('Left lentiform nucleus', join(putamen(), pallidum(), k=0.5).grow(-0.02), ['Left putamen', 'Left globus pallidus', 'Left caudate nucleus', 'Left thalamus'], 0.0, voxel=0.045)       # the thin white layers between and round its two parts
    deep('Left amygdala', ellipsoid((2.45, 161.05, 1.15), (0.78, 0.58, 0.72)).rough(0.04, 0.8, 4)); deep('Left hippocampus', hippocampus(), ['Left amygdala', 'Left caudate nucleus'], 0.03); deep('Left fornix', fornix(), ['Left hippocampus', 'Left thalamus'])
    nuclei = ['Left thalamus', 'Left caudate nucleus', 'Left putamen', 'Left globus pallidus']; deep('Left internal capsule', capsule(), nuclei + ['Corpus callosum'], 0.03)
    deep('Left lateral ventricle', lateral_ventricle(), ['Corpus callosum', 'Left hippocampus', 'Left fornix', 'Left amygdala'] + nuclei, 0.02)
    b('Left choroid plexus', sweep([(0.35, 163.6, 0.75), (0.6, 163.95, -0.2), (1.1, 163.85, -1.6), (1.9, 163.1, -2.95), (2.9, 162.0, -2.8), (3.3, 161.45, -1.5), (3.1, 161.25, -0.3)], [0.12, 0.2, 0.24, 0.34, 0.26, 0.2, 0.12], [0.08, 0.13, 0.15, 0.24, 0.16, 0.12, 0.08]).rough(0.05, 0.26, 3), voxel=0.045)
    b('Interventricular foramen', join(*[tube([(0, 163.0, 0.55), (0.32 * s, 163.2, 0.7), (0.62 * s, 163.7, 0.72)], [0.12, 0.13, 0.15]) for s in (-1, 1)], k=0.1), voxel=0.04)
    third = b('Third ventricle', third_ventricle(), voxel=0.04); duct = b('Cerebral aqueduct', tube([(0, 161.8, -1.9), (0, 161.2, -1.5), (0, 160.1, -1.6)], [0.09, 0.085, 0.1]), voxel=0.035); fourth = b('Fourth ventricle', fourth_ventricle())
    b('Hippocampal commissure', fit(sheet([[(2.2 * s, 161.95, -2.75), (1.2 * s, 163.0, -2.65), (0.45 * s, 163.5, -1.6), (0.1 * s, 163.65, -0.5)] for s in (-1, 1)], 0.11).warp(lambda p: p - numpy.stack([0 * p[:, 0], 0.12 * (1 - numpy.clip(numpy.abs(p[:, 0]) / 1.5, 0, 1)), 0 * p[:, 0]], 1), 0.2), [shown['Left fornix'], shown['Left fornix'].mirror(), CALLOSUM], 0.01), voxel=0.04)
    b('Septum pellucidum', fit(plate([(-2.7, 164.05), (-1.5, 164.75), (0.5, 164.95), (2.2, 164.7), (3.1, 163.9), (3.1, 162.9), (2.4, 162.3), (1.7, 162.4), (1.45, 163.0), (0.8, 163.6), (-0.4, 163.85), (-1.6, 163.8)], 0.055, right=(0, 0, 1), round=0.04), [CALLOSUM, shown['Left fornix'], shown['Left fornix'].mirror()], 0.0), voxel=0.04)
    b('Septal nuclei', join(*[ellipsoid((0.1 * s, 161.75, 1.75), (0.09, 0.55, 0.32)) for s in (-1, 1)], k=0.05), voxel=0.035)
    b('Anterior commissure', tube([(-2.3, 161.85, 0.9), (-1.2, 162.3, 1.35), (0, 162.45, 1.5), (1.2, 162.3, 1.35), (2.3, 161.85, 0.9)], [0.07, 0.11, 0.12, 0.11, 0.07]), voxel=0.04); b('Posterior commissure', tube([(-0.75, 161.62, -1.35), (0, 161.7, -1.62), (0.75, 161.62, -1.35)], [0.06, 0.1, 0.06]), voxel=0.035)
    b('Habenula', join(*[ellipsoid((0.26 * s, 161.9, -1.85), (0.12, 0.14, 0.2)) for s in (-1, 1)], tube([(-0.26, 161.93, -2.0), (0, 161.96, -2.08), (0.26, 161.93, -2.0)], 0.06), k=0.08), voxel=0.03)
    b('Left stria medullaris thalami', tube([(0.36, 161.9, -1.85), (0.34, 162.7, -1.6), (0.3, 163.2, -0.6), (0.33, 163.15, 0.5), (0.4, 162.4, 1.3)], [0.05, 0.065, 0.065, 0.065, 0.05]), voxel=0.03); b('Left stria terminalis', tube([(2.5, 161.35, 0.9), (2.72, 161.7, -0.8), (2.35, 162.75, -2.25), (1.75, 163.55, -1.5), (1.4, 163.65, -0.2), (1.0, 163.35, 0.9), (0.6, 162.4, 1.5)], [0.05, 0.06, 0.07, 0.07, 0.07, 0.06, 0.05]), voxel=0.03)
    wall = [ellipsoid((0.45 * s, 161.6, 1.15), (0.33, 0.8, 0.78)) for s in (-1, 1)]; bodies = [ball((0.33 * s, 161.27, 0.55), 0.2) for s in (-1, 1)]; stalk = sweep([(0, 161.0, 1.4), (0, 160.7, 1.55), (0, 160.4, 1.6)], [0.4, 0.2, 0.1])
    b('Hypothalamus', fit(join(*wall, stalk, k=0.12).join(ellipsoid((0, 160.98, 1.2), (0.4, 0.14, 0.45)), k=0.15), [third, *bodies, shown['Left fornix'], shown['Left fornix'].mirror()], 0.015)); b('Left mammillary body', bodies[1], voxel=0.03)
    b('Left lateral geniculate body', ellipsoid((1.9, 161.25, -1.35), (0.36, 0.28, 0.5), axes=[(1, 0, 0.3), (0, 1, 0), (-0.3, 0, 1)]), voxel=0.035); b('Left medial geniculate body', ellipsoid((1.4, 161.2, -1.45), (0.26, 0.3, 0.32)), voxel=0.035)

    # the brainstem
    red = b('Left red nucleus', ellipsoid((0.5, 161.0, -0.1), (0.24, 0.6, 0.27)), voxel=0.035); crus = b('Left cerebral peduncle', foot().keep(HALF), voxel=0.045)
    hills = [b('Left superior colliculus', join(ellipsoid((0.42, 161.3, -1.72), (0.36, 0.3, 0.32)), cone((0.6, 161.3, -1.65), (1.5, 161.2, -1.5), 0.17, 0.12), k=0.15).keep(HALF), voxel=0.035), b('Left inferior colliculus', join(ellipsoid((0.38, 160.68, -1.75), (0.31, 0.27, 0.29)), cone((0.5, 160.72, -1.7), (1.25, 161.0, -1.55), 0.15, 0.1), k=0.15).keep(HALF), voxel=0.035)]
    b('Left midbrain', fit(midbrain().keep(HALF), [red, crus, duct, *hills], 0.015)); b('Left interpeduncular fossa', fit(ellipsoid((0.2, 161.1, 0.42), (0.17, 0.5, 0.1)), [crus], 0.01), voxel=0.035)
    olive, pyramid = b('Left olive', OLIVE, voxel=0.04), b('Left pyramid of medulla oblongata', PYRAMID.keep(half((0.03, 0, 0), (-1, 0, 0))), voxel=0.04); b('Left pons', fit(pons().keep(HALF).keep(CRANIAL_CAVITY.grow(-0.05), k=0.2), [fourth, crus, duct], 0.015)); b('Left medulla oblongata', fit(medulla().keep(HALF), [olive, pyramid, fourth, pons()], 0.015))

    # the cerebellum, between the tentorium and the brainstem
    arm = b('Left superior cerebellar peduncle', fit(sweep([(1.05, 158.6, -3.4), (0.8, 159.3, -2.5), (0.42, 160.15, -1.75)], [0.32, 0.27, 0.2], [0.2, 0.18, 0.15]).keep(HALF), [fourth, *hills], 0.01), voxel=0.04)
    stalk = b('Left peduncle of flocculus', fit(tube([(0.3, 158.1, -3.55), (1.1, 158.2, -3.1), (1.8, 158.1, -2.3), (2.2, 157.9, -1.7)], [0.07, 0.09, 0.1, 0.1]), [fourth, arm], 0.01), voxel=0.035)
    tuft = b('Left flocculus of cerebellum', ellipsoid((2.05, 157.85, -1.6), (0.72, 0.3, 0.45), axes=[(1, 0, -0.35), (0, 1, 0), (0.35, 0, 1)]).rough(0.07, 0.3, 8).keep(CRANIAL_CAVITY.grow(-0.04), k=0.1).cut(stalk.grow(0.01)), voxel=0.04)
    tonsil = b('Left tonsil of cerebellum', fit(Shape(lambda p: (lambda e, a: e.f(p) + 0.05 * numpy.abs(numpy.sin((p[:, 0] * 0.5 + p[:, 2]) * 13)))(ellipsoid((1.1, 157.0, -3.3), (0.72, 0.95, 1.05)), 0), (0.3, 155.95, -4.45), (1.95, 158.05, -2.1)), [fourth, stalk, medulla()], 0.03), voxel=0.05)
    around = [tent, arm, stalk, tuft, tonsil, fourth, pons(), medulla(), midbrain(), *hills]; clear = [*around, tent.mirror(), arm.mirror(), stalk.mirror(), tonsil.mirror(), pons().mirror()]
    for name, first, last in VERMIS: b(name, fit(lobule(first, last, True, 0.4, low=(-0.8, 156.0, -7.9), high=(0.8, 161.6, -1.2)), clear, 0.03), voxel=0.05)
    for name, first, last in HEMISPHERE: b(name, one_piece(fit((lobule(first, last, False) if last < 360 else wing()).keep(CRANIAL_CAVITY.grow(-0.05), k=0.1), around, 0.03), 0.06, 0.5), voxel=0.055)

    # the cortex and what fills it
    b('Left insula', insula(), voxel=0.06)
    for name, shape in HIDDEN.items(): b(name, shape, voxel=0.06)
    b('Left circular sulcus of insula', Shape(lambda p: _smooth_max(numpy.abs(INSULA.f(p) - 0.06) - 0.1, numpy.maximum(numpy.abs(p[:, 0] - 3.5) - 0.3, FORM.f(p) + 0.2), 0.06), INSULA.lo - 0.3, INSULA.hi + 0.3), voxel=0.055)
    b('Posterior ramus of left lateral sulcus', in_skull(Shape(lambda p: numpy.maximum(numpy.maximum(numpy.abs(p[:, 1] - sylvian_height(p)) - 0.12, FORM.f(p) + 0.6), numpy.maximum(numpy.maximum(4.3 - p[:, 0], numpy.abs(p[:, 2] + 3.1) - 1.6), 0.15 - INSULA.f(p))), (4.0, 162.4, -5.0), (7.0, 165.8, -1.2))), voxel=0.06)
    tucked = list(HIDDEN.values()) + [tent]
    for name in GYRI: b(name, one_piece(fit(in_skull(gyrus(name)), tucked if name in (SUPERIOR_TEMPORAL, SUPRAMARGINAL, MIDDLE_TEMPORAL, ANGULAR) else [tent], 0.02), 0.07, 0.5, 0.045), voxel=0.06)
    for name in SULCI: b(name, in_skull(sulcus(name)), voxel=0.06)
    b('Left cerebral white matter', in_skull(white([s for n, s in shown.items()])), voxel=0.08)

    # the spinal cord
    b('Anterior horn of spinal cord', horn(True), 'spinal'); b('Posterior horn of spinal cord', horn(False), 'spinal'); thread = b('Central canal of spinal cord', tube(CORD_LINE[:-1], 0.045), 'spinal', voxel=0.035)
    b('White matter of spinal cord', cord_white().cut(horn(True).grow(0.012), horn(False).grow(0.012)), 'spinal', voxel=0.055); b('Spinal dura mater', dura(), 'spinal', voxel=0.055); b('Cauda equina', cauda(), 'spinal', voxel=0.045)
