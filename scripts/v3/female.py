# Her body's proportions. Her parts are our own models too: the same solids as his, carried to a woman's build by one smooth
# map, so that bones, muscles, vessels and organs keep fitting each other. The map is set by the table of proportions here
# (typical young adult woman, about 160 cm, against his 171 cm): height by region, breadth and depth of the trunk, and how thick the limbs are.
import numpy
from scipy.interpolate import PchipInterpolator, RBFInterpolator

# his height above the floor -> hers. The pelvis and thigh keep more of their height than the chest and the shin.
HEIGHTS = PchipInterpolator([0, 8, 25, 43.5, 65, 86, 101, 112, 125, 141, 151, 158, 174.4], [0, 7.2, 23.2, 40.6, 61.1, 81.0, 95.0, 105.6, 118.2, 133.5, 142.1, 148.1, 163.0])
# at each of his heights: how broad and how deep her trunk is beside his, about the line that runs down its middle
TRUNK = [  # height, half-breadth and half-depth of the ring the map is held at, middle (z), breadth, depth
    (76, 11, 8, 0, 1.00, 0.95), (84, 14, 9, 0, 1.03, 0.97), (91, 14, 9, -1, 1.03, 0.96), (98, 14, 9, 0, 1.01, 0.95), (106, 13, 9, 0, 0.90, 0.88), (114, 13, 10, 0, 0.86, 0.87),
    (122, 14, 10, 0, 0.87, 0.88), (130, 14, 10, 0, 0.88, 0.88), (138, 13, 8, -1, 0.87, 0.87), (145, 6, 6, -1, 0.77, 0.84), (151, 6, 7, 0, 0.81, 0.90), (157, 7, 9, 0, 0.93, 0.945), (164, 7, 9, 0, 0.945, 0.945), (171, 4, 5, 0, 0.945, 0.945)]
# the limbs: points down the middle of his (left side), where each goes in x, and how thick hers is beside his
ARM = [((16.2, 138.0, -3.0), 13.6, 0.80), ((18.8, 126, -2.9), 16.4, 0.77), ((22.6, 110.2, -2.8), 20.1, 0.80), ((24.6, 98, -0.8), 22.0, 0.78), ((26.0, 86, 1.5), 23.4, 0.84), ((27.2, 78, 3.2), 24.6, 0.89), ((28.3, 70.5, 8.0), 25.7, 0.89)]
LEG = [((11.8, 80, -1.4), 11.9, 0.90), ((10.4, 65, -1.0), 10.2, 0.84), ((7.6, 45, -2.6), 7.3, 0.89), ((8.6, 32, -3.5), 8.1, 0.87), ((7.6, 9, -3.8), 7.1, 0.91), ((9.5, 3.2, 4.5), 8.8, 0.91), ((9.0, 2.0, 12.5), 8.3, 0.91)]
ARM_HEIGHT = PchipInterpolator([60, 70.5, 78, 86, 98, 110.2, 126, 138, 145], [57.3, 66.7, 73.4, 80.6, 91.7, 103.2, 118.6, 130.6, 137.3])   # an arm shorter than the trunk beside it asks for its own


def _pairs():
    his, hers = [], []
    def put(a, b): his.append(a); hers.append(b)
    for y, half, deep, z0, broad, thick in TRUNK:
        for angle in numpy.radians(numpy.arange(0, 360, 45)):
            x, z = half * numpy.sin(angle), z0 + deep * numpy.cos(angle); put((x, y, z), (x * broad, HEIGHTS(y), z0 + (z - z0) * thick))
        put((0, y, z0), (0, HEIGHTS(y), z0))
    # under the pubic arch, which is wider in her
    for x, y, z, to in ((4.2, 80.5, -0.5, 5.1), (5.6, 79.8, -4.5, 6.6), (1.6, 83.3, 3.2, 1.8)): put((x, y, z), (to, HEIGHTS(y), z * 0.96)); put((-x, y, z), (-to, HEIGHTS(y), z * 0.96))
    for limb, height in ((ARM, ARM_HEIGHT), (LEG, HEIGHTS)):
        middles = numpy.array([m for m, _, _ in limb], float); goals = numpy.array([(x, height(m[1]), m[2] * 0.95) for m, x, _ in limb]); way, way2 = numpy.gradient(middles, axis=0), numpy.gradient(goals, axis=0)
        for m, g, w, w2, (_, _, thin) in zip(middles, goals, way, way2, limb):
            put(m, g); put(m * [-1, 1, 1], g * [-1, 1, 1])
            for off in ((5, 0, 0), (-5, 0, 0), (0, 0, 5), (0, 0, -5)):
                w_, w2_ = w / numpy.linalg.norm(w), w2 / numpy.linalg.norm(w2); a = numpy.array(off, float); a -= (a @ w_) * w_; b = numpy.array(off, float); b -= (b @ w2_) * w2_
                p, q = m + a, g + b * thin; put(p, q); put(p * [-1, 1, 1], q * [-1, 1, 1])
    for x in (-10, 0, 10):
        for z in (-12, 14): put((x, 0, z), (x * 0.92, 0, z * 0.91))
    return numpy.array(his), numpy.array(hers)

_map = None
def carry(points):
    """his place -> hers"""
    global _map
    if _map is None: his, hers = _pairs(); _map = RBFInterpolator(his, hers - his, kernel='thin_plate_spline', smoothing=0.02)
    points = numpy.asarray(points, float); return points + _map(points)


if __name__ == '__main__':   # how far the map bends: it must never fold
    for at in [(8.35, 86, -.75), (7.45, 43.6, -2.7), (16.2, 138, -3), (0, 170.5, -2), (0, 100, -6), (28.3, 70.5, 8)]: print(at, carry([at])[0].round(2))
    grid = numpy.stack(numpy.meshgrid(numpy.arange(-34, 35, 2), numpy.arange(0, 172, 2), numpy.arange(-10, 12, 2), indexing='ij'), -1).reshape(-1, 3).astype(float); e = 0.05
    turn = numpy.stack([(carry(grid + e * numpy.eye(3)[c]) - carry(grid - e * numpy.eye(3)[c])) / (2 * e) for c in range(3)], 2); size = numpy.linalg.det(turn); print('volume beside his: least', size.min().round(2), 'most', size.max().round(2))
