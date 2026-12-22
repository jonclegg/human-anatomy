# Moves the soft parts that run through a bone out of it. The atlas draws many arteries, veins, nerves and muscles partly
# inside the bone they pass (the plantaris 1 cm deep in the femur, the internal thoracic arteries inside the sternum).
# A structure is followed in short lengths. A length inside bone goes to the outside, on the side where its neighbours
# already are, so that a vessel is led round the bone as one and never torn between two faces of it.
import re
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy
from scipy import sparse
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

NOT_BONE = re.compile(r'(?<!articular )cartilage|tooth|ligament|membrane|disc|capsule|labrum|meniscus|cord|symphysis|raphe|fat pad|frenula|concha|vomer|zona|ligamenta', re.I)
# what runs in a bone by nature: (structure, the bones it may be in)
IN_BONE = [
    (r'inferior alveolar|mental|mylohyoid', r'mandible|tooth'), (r'vertebral (artery|vein)', r'vertebra|atlas|axis|occipital'),
    (r'spinal|cauda|root of|ganglion|cord|dura|sympathetic|lateral sacral|costotransverse', r'vertebra|sacrum|atlas|axis|occipital|coccyx'),
    (r'.', r'sphenoid|temporal|ethmoid|palatine|lacrimal|^occipital|nasal|^frontal|maxilla'),   # the skull's canals, foramina and sinuses
]
LAYERS = ('muscles', 'vessels', 'nerves', 'organs')
CLEAR = .03   # cm left between a vessel and the bone


def samples(points, triangles, spacing=.12):
    a, b, c = points[triangles].transpose(1, 0, 2); cross = numpy.cross(b - a, c - a); area = numpy.linalg.norm(cross, axis=1) / 2; good = area > 1e-9
    a, b, c, cross, area = a[good], b[good], c[good], cross[good], area[good]; count = max(200, int(area.sum() / spacing ** 2)); chance = numpy.random.default_rng(1)
    pick = chance.choice(len(a), count, p=area / area.sum()); u, v = chance.random((2, count)); over = u + v > 1; u[over], v[over] = 1 - u[over], 1 - v[over]
    return a[pick] + u[:, None] * (b - a)[pick] + v[:, None] * (c - a)[pick], cross[pick] / (2 * area[pick, None])


class Bones:
    """how deep a point is inside a set of bones (negative outside) and the way out"""
    def __init__(self, body, names):
        found = [samples(*body[name][1:3]) for name in names]; self.empty = not found
        if found: self.tree, self.normal = cKDTree(numpy.concatenate([p for p, _ in found])), numpy.concatenate([n for _, n in found])
    def depth(self, at):
        distance, near = self.tree.query(at, k=6, distance_upper_bound=4); far = ~numpy.isfinite(distance); near = numpy.where(far, 0, near)
        away = at[:, None] - self.tree.data[near]; along = numpy.einsum('ijk,ijk->ij', away, self.normal[near]); along[far] = 1
        inside = (along < 0).mean(1) > .6; way = numpy.where(far[..., None], 0, self.normal[near]).sum(1); way /= numpy.maximum(numpy.linalg.norm(way, axis=1), 1e-9)[:, None]
        return numpy.where(inside, 1, -1) * numpy.where(numpy.isfinite(distance[:, 0]), distance[:, 0], 4), way


def lengths(points, triangles, size):
    """the structure in short lengths (its points by cube of space, connected pieces apart), and which touch"""
    rows, columns = triangles[:, [0, 1, 2]].ravel(), triangles[:, [1, 2, 0]].ravel(); link = sparse.coo_matrix((numpy.ones(len(rows)), (rows, columns)), (len(points),) * 2)
    _, piece = connected_components(link, directed=False); cube = numpy.floor(points / size).astype(numpy.int64)
    _, node = numpy.unique(numpy.column_stack([piece, cube]), axis=0, return_inverse=True); node = node.reshape(-1); count = node.max() + 1
    centre = numpy.stack([numpy.bincount(node, points[:, axis], count) for axis in range(3)], 1) / numpy.bincount(node, minlength=count)[:, None]
    a, b = node[rows], node[columns]; apart = a != b; touch = sparse.coo_matrix((numpy.ones(apart.sum()), (a[apart], b[apart])), (count, count)).tocsr(); touch = touch + touch.T; touch.data[:] = 1
    piece_of = numpy.zeros(count, int); piece_of[node] = piece
    return node, centre, touch, piece_of


def press(task):
    name, layer, points, triangles, names = task
    bones = Bones(BODY, names); tube = layer in ('vessels', 'nerves')
    before, _ = bones.depth(points); limit = .12 if tube else .15
    if (before > limit).sum() < 3: return name, None, 0, 0
    node, centre, touch, piece = lengths(points, triangles, .35 if tube else .5); count = len(centre)
    lymph = re.search(r'nodes?$', name, re.I)
    if lymph: node, centre = piece[node], numpy.stack([numpy.bincount(piece[node], points[:, axis]) for axis in range(3)], 1) / numpy.bincount(piece[node])[:, None]; count = len(centre); touch = sparse.csr_matrix((count, count))
    radius = numpy.bincount(node, numpy.linalg.norm(points - centre[node], axis=1), count) / numpy.bincount(node, minlength=count); radius = numpy.minimum(radius, .35 if tube else 9)
    need = (radius * .8 + CLEAR) if tube or lymph else numpy.full(count, -.02)
    if not (tube or lymph):   # a muscle or organ: its surface is laid on the bone, not its middle beyond it
        deepest = numpy.full(count, -9.); numpy.maximum.at(deepest, node, before); start_depth, _ = bones.depth(centre); need = numpy.where(deepest > limit, numpy.clip(deepest - start_depth, 0, 1.2) - .05, -4)
    move = numpy.zeros((count, 3)); depth, _ = bones.depth(centre); wrong = depth > -need
    # lengths inside bone take the way their nearest neighbour outside went
    degree = numpy.asarray(touch.sum(1)).ravel(); done = ~wrong; order = []
    if done.any() and wrong.any() and touch.nnz:
        way = dijkstra(touch, indices=numpy.nonzero(done)[0], min_only=True, unweighted=True); order = [k for k in numpy.argsort(way) if wrong[k]]
    def out(k, at):
        for _ in range(12):
            deep, way = bones.depth(at[None]); short = need[k] + deep[0]
            if short <= 0: break
            at = at + way[0] * (short + .01)
        return at
    for k in order:
        beside = [n for n in touch.indices[touch.indptr[k]:touch.indptr[k + 1]] if done[n]]
        at = centre[k] + (move[beside].mean(0) if beside else 0)
        if beside:   # start from beside the neighbour, not from the middle of the bone
            outside = (centre + move)[beside]; deep, _ = bones.depth(outside); at = .5 * at + .5 * outside[numpy.argmin(deep)]
        at = out(k, at); shift = at - centre[k]; along = centre[k] - centre[beside].mean(0) if beside else numpy.zeros(3); length = numpy.linalg.norm(along)
        if length > 1e-6: shift = shift - along / length * (shift @ along / length) * .8   # sideways, not back along itself
        move[k] = shift; done[k] = True
    smooth = sparse.diags(1 / numpy.maximum(degree, 1)) @ touch if touch.nnz else None
    for _ in range(40):
        if smooth is not None: move = numpy.where((degree > 0)[:, None], .5 * move + .5 * (smooth @ move) * .985, move)
        deep, way = bones.depth(centre + move); short = need + deep; push = short > 0; move[push] += way[push] * short[push, None]
    # each point takes the move of the lengths around it
    tree = cKDTree(centre); near_count = min(6, count); distance, near = tree.query(points, k=near_count); distance, near = distance.reshape(len(points), -1), near.reshape(len(points), -1)
    distance, near = numpy.column_stack([numpy.linalg.norm(points - centre[node], axis=1), distance]), numpy.column_stack([node, near])   # its own first
    same = piece[near] == piece[node][:, None] if not lymph else near == node[:, None]; weight = numpy.exp(-(distance / (.3 if tube else .45)) ** 2) * same + 1e-12 * (near == node[:, None])
    moved = points + (move[near] * weight[..., None]).sum(1) / weight.sum(1)[:, None]
    # a move that folds or stretches the structure is a worse fault than the one it mends: it stays as it was
    size, new = numpy.linalg.norm(numpy.ptp(points, axis=0)), numpy.linalg.norm(numpy.ptp(moved, axis=0))
    if not .88 < new / size < 1.14: return name, None, before.max(), before.max()
    after, _ = bones.depth(moved)
    if (after > limit).sum() >= (before > limit).sum(): return name, None, before.max(), before.max()
    return name, moved, before.max(), after.max()


def press_out(body, notes, layers=LAYERS, also=r'nodes?$'):
    global BODY
    BODY = body; bones = [name for name, item in body.items() if item[0]['layer'] == 'skeleton' and not NOT_BONE.search(name)]
    box = {name: (body[name][1].min(0), body[name][1].max(0)) for name in bones}; tasks = []
    for name, (fields, points, triangles, _) in body.items():
        if not (fields['layer'] in layers or re.search(also, name, re.I)) or fields['group'] in ('brain', 'heart', 'senses'): continue
        allowed = [bones_in for structure, bones_in in IN_BONE if re.search(structure, name, re.I) and (structure != '.' or fields['layer'] != 'muscles')]
        low, high = points.min(0), points.max(0)
        near = [bone for bone in bones if 'cartilage' not in bone and (box[bone][0] < high).all() and (box[bone][1] > low).all() and not any(re.search(pattern, bone, re.I) for pattern in allowed)]
        near += [bone for bone in bones for whole in near if bone.startswith(f'{whole.split(" ")[0]} articular cartilage of {whole.split(" ")[-1]}')]   # a bone is closed only with its cartilage
        if near: tasks.append((name, fields['layer'], points, triangles, near))
    # forked, so the workers see BODY
    with ProcessPoolExecutor(mp_context=get_context('fork')) as pool: found = list(pool.map(press, tasks, chunksize=2))
    helped = [(name, moved, before, after) for name, moved, before, after in found if moved is not None]
    for name, moved, _, _ in helped: fields, _, triangles, marks = body[name]; body[name] = (fields, moved, triangles, marks)
    left = [f'{name} {after:.2f}' for name, moved, before, after in found if after > .3]
    notes.append(f'{len(helped)} soft structures pressed out of bone; {len(left)} still over 3 mm in: {", ".join(left)}')
    return body
