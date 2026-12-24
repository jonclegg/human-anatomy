# Meshes one big shape with many processors, and with a different size of detail in different places: the pieces are cut
# apart by level planes and sewn together along them, so that the skin stays one closed surface.
import numpy
from multiprocessing import get_context
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import shapes

_asked = None
def _ask(points): return _asked.f(points).astype(numpy.float32)

def mesh(shape, voxel, lo=None, hi=None, workers=8, limit=1_500_000_000):
    """shapes.mesh, asking the field in many processes at once; the surface is left open where it runs out of the box lo, hi"""
    global _asked
    from skimage.measure import marching_cubes
    lo = shape.lo - 2.5 * voxel if lo is None else shapes.vec(lo); hi = shape.hi + 2.5 * voxel if hi is None else shapes.vec(hi); block = 6; n = numpy.maximum(numpy.ceil((hi - lo) / voxel / block).astype(int), 1); size = n * block + 1
    if numpy.prod(size.astype(float)) > limit: raise ValueError(f'{size} places are too many')
    middles = (numpy.stack(numpy.meshgrid(*[numpy.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) + 0.5) * block * voxel + lo; reach = block * voxel * 0.8661; _asked = shape
    with get_context('fork').Pool(workers) as pool:
        d = numpy.concatenate(pool.map(_ask, numpy.array_split(middles, max(1, len(middles) // 20000)), chunksize=1))
        field = numpy.repeat(numpy.repeat(numpy.repeat(numpy.where(d > 0, 1.0, -1.0).astype(numpy.float32).reshape(n), block, 0), block, 1), block, 2) * numpy.float32(reach)
        field = numpy.pad(field, ((0, 1),) * 3, mode='edge'); live = numpy.argwhere((numpy.abs(d) < reach * 2.2).reshape(n)); step = numpy.stack(numpy.meshgrid(*[numpy.arange(block + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
        parts = [(part[:, None, :] * block + step[None]).reshape(-1, 3) for part in numpy.array_split(live, max(1, len(live) // 120)) if len(part)]
        for at, values in zip(parts, pool.imap(_ask, (at * voxel + lo for at in parts))): field[at[:, 0], at[:, 1], at[:, 2]] = values
    points, faces, _, _ = marching_cubes(field, 0.0); return points * voxel + lo, faces.astype(numpy.int64)

def largest(points, faces):
    """the one biggest piece of a mesh"""
    e = numpy.vstack([faces[:, :2], faces[:, 1:]]); label = connected_components(coo_matrix((numpy.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(points),) * 2), directed=False)[1]
    keep = label == numpy.bincount(label[faces].ravel()).argmax(); faces = faces[keep[faces[:, 0]]]; return points[keep], (numpy.cumsum(keep) - 1)[faces]

def kept(points, faces, inside):
    """the triangles whose corners all lie where inside(points) says"""
    ok = inside(points); faces = faces[ok[faces].all(1)]; used = numpy.zeros(len(points), bool); used[faces] = True; return points[used], (numpy.cumsum(used) - 1)[faces]

def rims(faces):
    """the open edges of a mesh as closed loops of corners, in the triangles' own direction"""
    e = numpy.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]); top = faces.max() + 1; key = e[:, 0] * top + e[:, 1]; open_ = e[~numpy.isin(key, e[:, 1] * top + e[:, 0])]
    follow = {}; [follow.setdefault(a, []).append(b) for a, b in open_.tolist()]; loops = []
    while follow:
        start = next(iter(follow)); at, loop = start, [start]
        while True:
            onward = follow[at]; to = onward.pop()
            if not onward: del follow[at]
            if to == start: break
            loop.append(to); at = to
        loops.append(numpy.array(loop))
    return loops

def clean_rim(points, faces, least=30):
    """trim corners that hang on by one point, so that each open edge is one simple loop"""
    for _ in range(20):
        e = numpy.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]); top = faces.max() + 1; key = e[:, 0] * top + e[:, 1]; open_ = e[~numpy.isin(key, e[:, 1] * top + e[:, 0])]
        count = numpy.bincount(open_[:, 0], minlength=top); bad = count > 1
        if not bad.any(): break
        faces = faces[~bad[faces].any(1)]
    return largest(points, faces)

def sew(points, faces, first, second):
    """a band of triangles between two loops that run beside each other"""
    a, b = first, second[::-1]; b = numpy.roll(b, -numpy.linalg.norm(points[b] - points[a[0]], axis=1).argmin()); i = j = 0; band = []; A, B = numpy.append(a, a[0]), numpy.append(b, b[0])
    # how far round the ring each corner is, taken at the nearest place of the other: whichever is behind steps on
    middle = points[a].mean(0); turn = lambda loop: numpy.unwrap(numpy.arctan2(points[loop][:, 2] - middle[2], points[loop][:, 0] - middle[0])); u, v = turn(A), turn(B); v += 2 * numpy.pi * numpy.round((u[0] - v[0]) / 2 / numpy.pi); way = numpy.sign(u[-1] - u[0])
    if numpy.sign(v[-1] - v[0]) != way: raise ValueError('the two edges do not run the same way round')
    while i < len(a) or j < len(b):
        if j == len(b) or (i < len(a) and (u[i + 1] - v[j + 1]) * way <= 0): band.append((A[i + 1], A[i], B[j])); i += 1
        else: band.append((B[j], B[j + 1], A[i])); j += 1
    return numpy.vstack([faces, numpy.array(band)])

def patchwork(shape, coarse, patches, workers=8):
    """the whole shape at the coarse size, but each patch (lo, hi, voxel, height of the plane it is cut at, +1 above it or -1 below) at its own"""
    points, faces = largest(*mesh(shape, coarse, workers=workers)); gap = 0.35 * coarse; own = []
    for lo, hi, voxel, height, way in patches:
        inside = lambda p, more: ((p >= numpy.array(lo)) & (p <= numpy.array(hi)))[:, [0, 2]].all(1) & ((p[:, 1] - height) * way > more)
        points, faces = clean_rim(*kept(points, faces, lambda p: ~inside(p, -gap)))
        box_lo, box_hi = numpy.array(lo, float), numpy.array(hi, float); box_lo[1], box_hi[1] = (height - 3 * voxel, hi[1]) if way > 0 else (lo[1], height + 3 * voxel)
        own.append(clean_rim(*kept(*largest(*mesh(shape, voxel, box_lo, box_hi, workers=workers)), lambda p: inside(p, 0.0))))
    for more_points, more_faces in own:
        before = len(points); points = numpy.vstack([points, more_points]); faces = numpy.vstack([faces, more_faces + before]); loops = rims(more_faces)
        if len(loops) != 1: raise ValueError(f'a patch has {len(loops)} open edges')
        mine = loops[0] + before; near = cKDTree(points[mine]); others = [l for l in rims(faces) if l.max() < before]; other = min(others, key=lambda l: near.query(points[l])[0].mean()); faces = sew(points, faces, mine, other)
    left = rims(faces)
    if left: raise ValueError(f'the sewn skin is still open near {[points[l].mean(0).round(1).tolist() for l in left]}')
    return points, faces
