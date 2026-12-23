# Pictures for looking a build over, beside a reference body where there is one.
# python scripts/v3/look.py <build folder> <picture.png> [--sex male] [--include regex] [--exclude regex] [--layers a,b] [--box x0,y0,z0,x1,y1,z1]
#   [--from front,left,back,top,...] [--reference <folder>] [--ghost regex] [--tall 900]
# One row a body (ours above, the reference below), one column a direction.
import argparse, json, os, re, sys
import numpy, vtk
vtk.vtkObject.GlobalWarningDisplayOff()
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
from store import Store

WAYS = {'front': (0, 0, 1), 'back': (0, 0, -1), 'left': (1, 0, 0), 'right': (-1, 0, 0), 'top': (0, 1, 0), 'below': (0, -1, 0), 'half': (.7, .1, .7), 'halfright': (-.7, .1, .7), 'halfback': (.7, .1, -.7), 'inner': (-1, 0, 0)}
BASE = {'skeleton': '#e9dfc9', 'muscles': '#b8463f', 'organs': '#d58f7f', 'vessels': '#c2392f', 'nerves': '#d6a21a', 'skin': '#d9a98e'}
PALE = {'muscles': (237, 227, 207), 'skeleton': (170, 205, 215)}


def draw(folder, sex, a, way, box, colours):
    store = Store(f'{folder}/{sex}'); renderer = vtk.vtkRenderer(); renderer.SetBackground(1, 1, 1); low, high = [], []
    for k, e in enumerate(store.index):
        if a.layers and e['layer'] not in a.layers.split(','): continue
        if a.include and not re.search(a.include, e['name'], re.I): continue
        if a.exclude and re.search(a.exclude, e['name'], re.I): continue
        if box is not None and any(e['max'][c] < box[c] or e['min'][c] > box[c + 3] for c in range(3)): continue
        points, faces, marks = store.mesh(e); poly = vtk.vtkPolyData(); p = vtk.vtkPoints(); p.SetData(numpy_to_vtk(points, deep=True)); poly.SetPoints(p)
        cells = vtk.vtkCellArray(); cells.ImportLegacyFormat(numpy_to_vtkIdTypeArray(numpy.hstack([numpy.full((len(faces), 1), 3), faces]).astype(numpy.int64).ravel(), deep=True)); poly.SetPolys(cells)
        normals = vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.SplittingOff(); mapper = vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); mapper.ScalarVisibilityOff()
        base = BASE[e['layer']]; own = numpy.array([int(base[c:c + 2], 16) for c in (1, 3, 5)]); shade = numpy.random.default_rng(sum(map(ord, re.sub('left|right', '', e['name'].lower())))).uniform(-1, 1, 3)
        own = numpy.clip(own + shade * (38 if colours else 10), 0, 255)
        if marks.any(): poly.GetCellData().SetScalars(numpy_to_vtk(numpy.where(marks[:, None] > 0, PALE.get(e['layer'], (240, 230, 210)), own).astype(numpy.uint8), deep=True)); mapper.SetScalarModeToUseCellData(); mapper.ScalarVisibilityOn()
        actor = vtk.vtkActor(); actor.SetMapper(mapper); prop = actor.GetProperty(); prop.SetColor(*(own / 255)); prop.SetAmbient(.22); prop.SetDiffuse(.8); prop.SetSpecular(.12)
        if a.ghost and re.search(a.ghost, e['name'], re.I): prop.SetOpacity(.2)
        renderer.AddActor(actor); low.append(e['min']); high.append(e['max'])
    if not low: return Image.new('RGB', (200, a.tall), 'white')
    b = numpy.array(box if box is not None else [*numpy.min(low, 0), *numpy.max(high, 0)], float); middle, size = (b[:3] + b[3:]) / 2, b[3:] - b[:3]; d = numpy.array(WAYS[way] if way in WAYS else [float(x) for x in way.split(':')], float); d /= numpy.linalg.norm(d)
    upright = abs(d[1]) < .9; across = abs(d[2]) * size[0] + abs(d[0]) * size[2] if upright else size[0]; tall = size[1] if upright else size[2]; width = int(numpy.clip(a.tall * across / max(tall, 1e-3), 160, 1.6 * a.tall)) + 20
    window = vtk.vtkRenderWindow(); window.SetOffScreenRendering(1); window.SetMultiSamples(4); window.SetSize(width, a.tall); window.AddRenderer(renderer); camera = renderer.GetActiveCamera(); camera.ParallelProjectionOn()
    camera.SetFocalPoint(*middle); camera.SetPosition(*(middle + 300 * d)); camera.SetViewUp(*((0, 1, 0) if upright else (0, 0, 1 if d[1] < 0 else -1))); camera.SetParallelScale(max(tall / 2, across / 2 * a.tall / width) * 1.04)
    camera.SetClippingRange(300 + a.cut if a.cut is not None else 1, 900); window.Render(); grab = vtk.vtkWindowToImageFilter(); grab.SetInput(window); grab.ReadFrontBufferOff(); grab.Update()
    image = grab.GetOutput(); w, h, _ = image.GetDimensions(); return Image.fromarray(vtk_to_numpy(image.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3].copy())


if __name__ == '__main__':
    ask = argparse.ArgumentParser(); ask.add_argument('build'); ask.add_argument('picture'); ask.add_argument('--sex', default='male'); ask.add_argument('--reference'); ask.add_argument('--tall', type=int, default=700); ask.add_argument('--cut', type=float); ask.add_argument('--box'); ask.add_argument('--from', dest='ways', default='front,left,back'); ask.add_argument('--colours', action='store_true')
    for name in ('include', 'exclude', 'layers', 'ghost'): ask.add_argument(f'--{name}')
    a = ask.parse_args(); box = [float(x) for x in a.box.split(',')] if a.box else None; rows = []
    for folder in [a.build] + ([a.reference] if a.reference else []): rows.append([draw(folder, a.sex, a, way, box, a.colours) for way in a.ways.split(',')])
    wide = max(sum(i.width for i in row) for row in rows); sheet = Image.new('RGB', (wide, sum(max(i.height for i in row) for row in rows) + 6 * (len(rows) - 1)), (90, 90, 90)); y = 0
    for row in rows:
        x = 0; sheet.paste((255, 255, 255), (0, y, wide, y + a.tall))
        for i in row: sheet.paste(i, (x, y)); x += i.width
        y += a.tall + 6
    sheet.save(a.picture); print(sheet.size)
