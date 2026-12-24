# Measures a build against a reference body's list of names, places and sizes: what is missing, out of place or the wrong size.
# python scripts/v3/compare.py <build folder> <reference folder> [--sex male] [--include regex] [--layers a,b] [--missing] [--worst 40]
import argparse, json, re
import numpy
ask = argparse.ArgumentParser(); ask.add_argument('build'); ask.add_argument('reference'); ask.add_argument('--sex', default='male'); ask.add_argument('--include'); ask.add_argument('--layers'); ask.add_argument('--missing', action='store_true'); ask.add_argument('--worst', type=int, default=40)
a = ask.parse_args(); read = lambda folder: {e['name']: e for e in json.load(open(f'{folder}/{a.sex}.json')) if (not a.include or re.search(a.include, e['name'], re.I)) and (not a.layers or e['layer'] in a.layers.split(','))}
ours, theirs = read(a.build), read(a.reference); missing = [n for n in theirs if n not in ours]; print(f'{len(ours)} built, {len(theirs)} in the reference, {len(missing)} of those not built, {len([n for n in ours if n not in theirs])} only ours')
if a.missing: print('\n'.join(f"  {n} | {theirs[n]['min']} {theirs[n]['max']}" for n in missing if not re.search(r'\bright\b', n, re.I) or re.sub('ight', 'eft', n.replace('Right', 'Left').replace('right', 'left')) not in theirs))
rows = []
for n in ours:
    if n not in theirs or re.search(r'\bright\b', n, re.I): continue
    o, t = ours[n], theirs[n]; lo, hi = numpy.array(o['min']) - t['min'], numpy.array(o['max']) - t['max']; size = numpy.linalg.norm(numpy.array(t['max']) - t['min']); rows.append((numpy.abs([lo, hi]).max(), n, lo, hi, size))
rows.sort(key=lambda r: -r[0] / (r[4] + 3)); print('how far each side of the box is from the reference (cm): low x y z, high x y z')
for far, n, lo, hi, size in rows[:a.worst]: print(f'  {far:5.1f} of {size:5.1f}  {n}: {lo.round(1).tolist()} {hi.round(1).tolist()}')
if rows: print(f'median {numpy.median([r[0] for r in rows]):.2f} cm over {len(rows)} parts')
