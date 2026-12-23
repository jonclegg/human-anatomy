# The clothes: the skin's own shape let out a little and cut off at hems, so they always fit the body under them.
import numpy
from shapes import Shape


def garments(skin, sex):
    k = 1.0 if sex == 'male' else 0.935
    def piece(low, high, out, thick=0.22, sides=None, folds=0.0):
        """low, high: hem lines, functions of (x, z); out: how far it stands off the skin"""
        def f(p):
            x, y, z = p.T; ease = out(x, y, z) + folds * numpy.sin(1.1 * x + 0.35 * y) * numpy.sin(0.5 * y + 0.9 * z); d = skin.f(p) - ease; wall = numpy.maximum(d, -d - thick); edge = numpy.maximum(low(x, z) - y, y - high(x, z))
            if sides is not None: edge = numpy.maximum(edge, numpy.abs(x) - sides(y))
            return numpy.maximum(wall, edge)
        return Shape(f, (-26, 50 * k, -20), (26, 142 * k, 22))
    if sex == 'male':
        return {'shorts': (piece(lambda x, z: 60 + 0 * x, lambda x, z: 101 + 0.05 * z, lambda x, y, z: 0.45 + 0.055 * numpy.clip(92 - y, 0, 34), sides=lambda y: 17.6 + 0 * y, folds=0.12), '#3d5270')}
    leg = lambda x, z: (69 + 0.10 * numpy.abs(x)) * k
    return {'shorts': (piece(leg, lambda x, z: 98 * k + 0.05 * z, lambda x, y, z: 0.35 + 0.03 * numpy.clip(86 * k - y, 0, 20), sides=lambda y: 18.0 + 0 * y, folds=0.05), '#4a5b7a'),
            'top': (piece(lambda x, z: 117 * k + 0 * x, lambda x, z: (134.5 + 0.55 * numpy.clip(numpy.abs(x) - 4.5, 0, 6)) * k, lambda x, y, z: 0.3 + 0 * y, sides=lambda y: 13.4 + 0 * y), '#8a4f63')}
