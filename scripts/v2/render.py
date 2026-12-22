# Renders a body unpacked from the page's files (unpack.mjs) for looking over: any structures, from any side, in the page's colours.
# Usage: python render.py <path of its .bin/.json, without the ending> <views.json> <output folder>
# views.json: [{file, include: regex, exclude: regex, layers: [...], ghost: regex, box: [x0,y0,z0,x1,y1,z1], from: [x,y,z], size: [w,h]}]
import json, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

folder, views_path, output = sys.argv[1:4]
index = json.load(open(f'{folder}.json'))
PALE = {'muscles': (237, 227, 207), 'skeleton': (194, 217, 219)}   # tendon on a muscle, cartilage on a bone (the page's TONED)


def draw(view):
    data = numpy.memmap(f'{folder}.bin', dtype=numpy.uint8, mode='r')
    renderer = vtk.vtkRenderer(); renderer.SetBackground(1, 1, 1)
    box, shown = view.get('box'), 0
    for k, entry in enumerate(index):
        if view.get('layers') and entry['layer'] not in view['layers']: continue
        if view.get('include') and not re.search(view['include'], entry['name'], re.I): continue
        if view.get('exclude') and re.search(view['exclude'], entry['name'], re.I): continue
        if box and any(entry['max'][c] < box[c] or entry['min'][c] > box[c + 3] for c in range(3)): continue
        n, t, o = entry['vertices'], entry['triangles'], entry['offset']
        points = numpy.frombuffer(data[o:o + 12 * n].tobytes(), '<f4').reshape(-1, 3)
        faces = numpy.frombuffer(data[o + 12 * n:o + 12 * n + 12 * t].tobytes(), '<u4').reshape(-1, 3)
        marks = numpy.frombuffer(data[o + 12 * n + 12 * t:o + 12 * n + 16 * t].tobytes(), '<u4')
        cells = numpy.hstack([numpy.full((t, 1), 3), faces]).astype(numpy.int64).ravel()
        poly = vtk.vtkPolyData(); p = vtk.vtkPoints(); p.SetData(numpy_to_vtk(points, deep=True)); poly.SetPoints(p)
        ca = vtk.vtkCellArray(); ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True)); poly.SetPolys(ca)
        normals = vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.SplittingOff(); normals.ConsistencyOff()
        mapper = vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); own = view.get('colours', {}).get(entry['name']) or [int(entry['colour'][c:c + 2], 16) / 255 for c in (1, 3, 5)]; mapper.ScalarVisibilityOff()
        if marks.any(): paint = numpy_to_vtk(numpy.where(marks[:, None] > 0, PALE[entry['layer']], numpy.array(own) * 255).astype(numpy.uint8), deep=True); poly.GetCellData().SetScalars(paint); mapper.SetScalarModeToUseCellData(); mapper.ScalarVisibilityOn()
        actor = vtk.vtkActor(); actor.SetMapper(mapper); prop = actor.GetProperty(); prop.SetColor(*own); prop.SetAmbient(.25); prop.SetDiffuse(.8)
        if view.get('ghost') and re.search(view['ghost'], entry['name'], re.I): prop.SetOpacity(.18)
        renderer.AddActor(actor); shown += 1
    width, height = view.get('size', [900, 1500])
    window = vtk.vtkRenderWindow(); window.SetOffScreenRendering(1); window.SetMultiSamples(4); window.SetSize(width, height); window.AddRenderer(renderer)
    camera = renderer.GetActiveCamera(); camera.ParallelProjectionOn()
    bounds = [box[0], box[3], box[1], box[4], box[2], box[5]] if box else renderer.ComputeVisiblePropBounds()
    middle = [(bounds[2 * c] + bounds[2 * c + 1]) / 2 for c in range(3)]; way = view['from']
    camera.SetFocalPoint(*middle); camera.SetPosition(*[middle[c] + 300 * way[c] for c in range(3)]); camera.SetViewUp(0, 1, 0) if abs(way[1]) < .9 else camera.SetViewUp(0, 0, 1 if way[1] < 0 else -1)
    across = max(bounds[1] - bounds[0], bounds[5] - bounds[4]) if abs(way[1]) < .9 else bounds[1] - bounds[0]
    tall = bounds[3] - bounds[2] if abs(way[1]) < .9 else bounds[5] - bounds[4]
    camera.SetParallelScale(max(tall / 2, across / 2 * height / width) * 1.03)
    if view.get('cut'): camera.SetClippingRange(300 + view['cut'], 900)
    else: camera.SetClippingRange(1, 900)
    window.Render()
    grab = vtk.vtkWindowToImageFilter(); grab.SetInput(window); grab.ReadFrontBufferOff(); grab.Update()
    writer = vtk.vtkPNGWriter(); writer.SetFileName(f"{output}/{view['file']}.png"); writer.SetInputConnection(grab.GetOutputPort()); writer.Write()
    return view['file'], shown


if __name__ == '__main__':
    with ProcessPoolExecutor(14) as pool:
        for done in pool.map(draw, json.load(open(views_path))): print(*done)
