# Meshes the face, hair and toes on their own, for looking over: python scripts/v3/facetest.py <folder>
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import numpy, shapes, skin
from store import write
from multiprocessing import get_context
try: import senses; ear = getattr(senses, 'EAR', None)
except ImportError: ear = None
def make(job): sex, kind = job; f = skin.face(sex, ear and ear.join(ear.mirror())); s = f if kind == 'Skin' else skin.hair(f, sex); p, t = shapes.mesh(s, 0.1); return job, shapes.smooth(p, t, 1), t
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True); jobs = [(s, k) for s in ('male', 'female') for k in ('Skin', 'Hair')]
    with get_context('fork').Pool(4) as pool: made = {j: (p, t) for j, p, t in pool.map(make, jobs)}
    for sex in ('male', 'female'): write(f'{sys.argv[1]}/{sex}', [(dict(name=k, layer='skin', group='skin'), *made[sex, k], numpy.zeros(len(made[sex, k][1]), numpy.uint32)) for k in ('Skin', 'Hair')])
