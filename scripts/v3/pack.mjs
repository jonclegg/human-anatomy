// Packs the bodies built by build.py and skin.py into the files the page loads: one GLB a layer, parts.json and clothing.glb.
// Usage: node scripts/v3/pack.mjs <build folder> site/v3/data/ [male|female]
import { mkdirSync, openSync, readFileSync, readSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { LAYERS, regionOf } from '../body/systems.mjs';
import { bounds, volume, normals, writeLayer } from '../body/mesh.mjs';
import { writeClothing } from '../body/garments.mjs';
import { round } from '../body/assemble.mjs';

const [source, target, only] = process.argv.slice(2);
await MeshoptSimplifier.ready; MeshoptSimplifier.useExperimentalFeatures = true;   // simplifying by a second quantity (the tendon marks) is one

/* how far the drawn surface may lie from the full one, cm: at most this, and no more than a share of the structure's own size, so that a small part keeps its shape */
const ERROR = { skeleton: 0.02, muscles: 0.03, organs: 0.02, vessels: 0.02, nerves: 0.02, skin: 0.026 }, SHARE = 0.0028;

/* a body's structures, each read from the file only when it is worked on: a whole body is over 2 GB */
function open(stem) {
  const index = JSON.parse(readFileSync(`${stem}.json`, 'utf8')), file = openSync(`${stem}.bin`);
  const take = (Kind, start, count) => { const values = new Kind(count); if (readSync(file, values, 0, 4 * count, start) !== 4 * count) throw new Error(`${stem}.bin ends too soon`); return values; };
  return index.map(entry => ({ entry, read: () => ({ entry, positions: take(Float32Array, entry.offset, 3 * entry.vertices), indices: take(Uint32Array, entry.offset + 12 * entry.vertices, 3 * entry.triangles), marks: take(Uint32Array, entry.offset + 12 * (entry.vertices + entry.triangles), entry.triangles) }) }));
}

/* fewer triangles, keeping the line between muscle and tendon and the full surface's shading; then the vertices on that line doubled, one of each colour, with one normal */
function simplified({ entry, positions, indices, marks }, limit) {
  const pale = new Float32Array(entry.vertices), around = new Float32Array(entry.vertices);
  for (let t = 0; t < marks.length; t++) for (let c = 0; c < 3; c++) { pale[indices[3 * t + c]] += marks[t]; around[indices[3 * t + c]]++; }
  for (let v = 0; v < pale.length; v++) pale[v] /= around[v] || 1;
  const size = Math.hypot(...entry.max.map((value, c) => value - entry.min[c])), error = Math.min(limit ?? ERROR[entry.layer], SHARE * size + 0.0005);
  /* the face keeps twice the detail of the rest of the skin: the simplifier is shown a body whose head, from 85 to 90 % of the height up, is twice as large */
  let measured = positions;
  if (entry.name === 'Skin') {
    measured = positions.slice();
    for (let v = 0; v < measured.length; v += 3) { const up = Math.min(1, Math.max(0, (positions[v + 1] / entry.max[1] - 0.85) / 0.05)), scale = 1 + up * up * (3 - 2 * up); for (let c = 0; c < 3; c++) measured[v + c] *= scale; }
  }
  const [kept] = MeshoptSimplifier.simplifyWithAttributes(indices, measured, 3, pale, 1, [0.12], null, Math.min(36, indices.length), error, ['ErrorAbsolute']);
  const triangles = kept.length ? kept : indices, normal = normals({ positions, indices });
  const slot = new Map(), points = [], pointNormals = [], tones = [], drawn = new Uint32Array(triangles.length);
  for (let t = 0; t < triangles.length; t += 3) {
    const tone = pale[triangles[t]] + pale[triangles[t + 1]] + pale[triangles[t + 2]] > 1.5 ? 1 : 0;
    for (let c = 0; c < 3; c++) {
      const v = triangles[t + c], key = 2 * v + tone; let at = slot.get(key);
      if (at === undefined) { slot.set(key, at = tones.length); points.push(positions[3 * v], positions[3 * v + 1], positions[3 * v + 2]); pointNormals.push(normal[3 * v], normal[3 * v + 1], normal[3 * v + 2]); tones.push(tone && (entry.layer === 'skeleton' ? 2 : 1)); }
      drawn[t + c] = at;
    }
  }
  return { positions: Float32Array.from(points), normals: Float32Array.from(pointNormals), tones: Uint8Array.from(tones), indices: drawn };
}

const linear = hex => [1, 3, 5].map(at => (parseInt(hex.slice(at, at + 2), 16) / 255) ** 2.2);
for (const sex of only ? [only] : ['male', 'female']) {
  const out = new URL(`${sex}/`, pathToFileURL(`${process.cwd()}/${target.endsWith('/') ? target : `${target}/`}`)), body = open(`${source}/${sex}`);
  const height = round(Math.max(...body.filter(({ entry }) => entry.name === 'Skin' || entry.name === 'Hair').map(({ entry }) => entry.max[1])));
  const parts = [], pieces = Object.fromEntries(LAYERS.map(layer => [layer, []]));
  for (const structure of body) {
    const mesh = simplified(structure.read()), { min, max } = bounds(mesh.positions), centre = min.map((value, axis) => (value + max[axis]) / 2), { name, layer, group, own } = structure.entry;
    pieces[layer].push({ ...mesh, part: parts.length });
    parts.push({ name, layer, group: group || regionOf(name, centre, height), side: /\bleft\b/i.test(name) ? 'left' : /\bright\b/i.test(name) ? 'right' : null, source: 'Wooten Labs', ...(own ? { own: true } : {}), centre: centre.map(round), min: min.map(round), max: max.map(round), volume: round(volume(mesh)) });
  }
  if (parts.length >= 8192) throw new Error(`${parts.length} structures: the page's part numbers have room for 8191`);
  mkdirSync(out, { recursive: true });
  const files = {};
  await Promise.all(LAYERS.map(async layer => {
    const { glb, triangles } = await writeLayer(pieces[layer]);
    writeFileSync(new URL(`${layer}.glb`, out), glb); files[layer] = { triangles, bytes: glb.byteLength };
    console.log(`${sex} ${layer}: ${pieces[layer].length} structures, ${triangles} triangles, ${(glb.byteLength / 1024).toFixed(0)} KB`);
  }));
  writeFileSync(new URL('parts.json', out), JSON.stringify({ sex, height, files: Object.fromEntries(LAYERS.map(layer => [layer, files[layer]])), parts }));
  const garments = open(`${source}/${sex}-clothing`).map(structure => { const { positions, indices } = simplified(structure.read(), 0.018); return { name: structure.entry.name, positions, indices, colours: Array.from({ length: positions.length / 3 }, () => linear(structure.entry.colour)).flat() }; });
  console.log(`${sex} clothing: ${await writeClothing(garments, new URL('clothing.glb', out))}`);
  console.log(`${sex}: ${parts.length} structures, ${height} cm tall`);
}
