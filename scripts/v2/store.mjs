// The build's own mesh format, for the scripts in JavaScript (store.py has the same for Python).
import { readFileSync, writeFileSync } from 'node:fs';
import { bounds } from '../body/mesh.mjs';

/* structures: [{ fields, positions, indices, tones (per point, or none) }] */
export function writeStore(stem, structures) {
  const chunks = [], index = [];
  let offset = 0;
  for (const { fields, positions, indices, tones } of structures) {
    const triangles = indices.length / 3, vertices = positions.length / 3, marks = Uint32Array.from({ length: triangles }, (_, t) => (tones ? tones[indices[3 * t]] : 0));
    for (const values of [positions, indices, marks]) chunks.push(Buffer.from(values.buffer, values.byteOffset, values.byteLength));
    index.push({ ...fields, offset, vertices, triangles, ...bounds(positions) });
    offset += 12 * vertices + 16 * triangles;
  }
  writeFileSync(`${stem}.bin`, Buffer.concat(chunks)); writeFileSync(`${stem}.json`, JSON.stringify(index));
}
/* each structure's points, in the order written */
export function readPoints(stem) {
  const data = readFileSync(`${stem}.bin`);
  return JSON.parse(readFileSync(`${stem}.json`, 'utf8')).map(entry => new Float32Array(data.buffer.slice(data.byteOffset + entry.offset, data.byteOffset + entry.offset + 12 * entry.vertices)));
}
