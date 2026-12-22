// Packs a body built by prepare.py into the files the page loads: one GLB a layer and parts.json.
// Usage: node scripts/v2/pack.mjs <build folder>/male site/v2/data/male/
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { LAYERS, regionOf } from '../body/systems.mjs';
import { bounds, volume, normals, writeLayer } from '../body/mesh.mjs';
import { round } from '../body/assemble.mjs';

const [store, folder] = process.argv.slice(2), out = new URL(folder.endsWith('/') ? folder : `${folder}/`, pathToFileURL(`${process.cwd()}/`));
await MeshoptSimplifier.ready; MeshoptSimplifier.useExperimentalFeatures = true;   // simplifying by a second quantity (the tendon marks) is one
const index = JSON.parse(readFileSync(`${store}.json`, 'utf8')), data = readFileSync(`${store}.bin`);
const take = (Kind, start, count) => new Kind(data.buffer.slice(data.byteOffset + start, data.byteOffset + start + 4 * count));

/* how far the drawn surface may lie from the full one, cm: at most this, and no more than a share of the structure's own size, so that a small part keeps its shape */
const ERROR = { skeleton: 0.012, muscles: 0.03, organs: 0.014, vessels: 0.012, nerves: 0.014, skin: 0.012 }, SHARE = 0.0025;

/* fewer triangles, keeping the line between muscle and tendon; then the vertices on that line doubled, one of each colour, with one normal */
function simplified(entry) {
  const positions = take(Float32Array, entry.offset, 3 * entry.vertices), indices = take(Uint32Array, entry.offset + 12 * entry.vertices, 3 * entry.triangles), marks = take(Uint32Array, entry.offset + 12 * (entry.vertices + entry.triangles), entry.triangles);
  const pale = new Float32Array(entry.vertices), around = new Float32Array(entry.vertices);
  for (let t = 0; t < marks.length; t++) for (let c = 0; c < 3; c++) { pale[indices[3 * t + c]] += marks[t]; around[indices[3 * t + c]]++; }
  for (let v = 0; v < pale.length; v++) pale[v] /= around[v] || 1;
  const size = Math.hypot(...entry.max.map((value, c) => value - entry.min[c])), error = Math.min(ERROR[entry.layer], SHARE * size + 0.0005);
  const [kept] = MeshoptSimplifier.simplifyWithAttributes(indices, positions, 3, pale, 1, [0.12], null, Math.min(36, indices.length), error, ['ErrorAbsolute']);
  const triangles = kept.length ? kept : indices, normal = normals({ positions, indices: triangles });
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

const height = round(Math.max(...index.filter(entry => entry.layer === 'skin').map(entry => entry.max[1])));
const parts = [], pieces = Object.fromEntries(LAYERS.map(layer => [layer, []]));
for (const entry of index) {
  const mesh = simplified(entry), { min, max } = bounds(mesh.positions), centre = min.map((value, axis) => (value + max[axis]) / 2), { name, layer } = entry;
  pieces[layer].push({ ...mesh, part: parts.length });
  parts.push({ name, layer, group: entry.group || regionOf(name, centre, height), side: /\bleft\b/i.test(name) ? 'left' : /\bright\b/i.test(name) ? 'right' : null, source: entry.source, centre: centre.map(round), min: min.map(round), max: max.map(round), volume: round(volume(mesh)) });
}
if (parts.length >= 8192) throw new Error(`${parts.length} structures: the page's part numbers have room for 8191`);
mkdirSync(out, { recursive: true });
const files = {};
await Promise.all(LAYERS.map(async layer => {
  const { glb, triangles } = await writeLayer(pieces[layer]);
  writeFileSync(new URL(`${layer}.glb`, out), glb); files[layer] = { triangles, bytes: glb.byteLength };
  console.log(`${layer}: ${pieces[layer].length} structures, ${triangles} triangles, ${(glb.byteLength / 1024).toFixed(0)} KB`);
}));
writeFileSync(new URL('parts.json', out), JSON.stringify({ sex: 'male', height, files: Object.fromEntries(LAYERS.map(layer => [layer, files[layer]])), parts }));
console.log(`${parts.length} structures, ${height} cm tall`);
