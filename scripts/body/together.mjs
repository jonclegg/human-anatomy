// The heavy sums of a thin-plate spline of thousands of points, shared out over the machine's processors.
import { Worker, isMainThread, workerData } from 'node:worker_threads';
import { availableParallelism } from 'node:os';

const THREADS = Math.min(16, availableParallelism());
const shared = values => { const out = new Float64Array(new SharedArrayBuffer(8 * values.length)); out.set(values); return out; };
/* runs a task on every thread and waits for all of them: signal[0] counts the threads done, signal[1] the failures */
function run(task, data) {
  const signal = new Int32Array(new SharedArrayBuffer(16));
  const workers = Array.from({ length: THREADS }, (_, thread) => new Worker(new URL(import.meta.url), { workerData: { task, thread, threads: THREADS, signal, ...data } }));
  while (Atomics.load(signal, 0) < THREADS) if (Atomics.wait(signal, 0, Atomics.load(signal, 0), 300_000) === 'timed-out') throw new Error(`${task}: no thread finished within five minutes`);
  for (const worker of workers) worker.unref();
  if (signal[1]) throw new Error(`${task}: singular system`);
}

/* solve() of fit.mjs for a big system: Gaussian elimination with partial pivoting, each thread holding every THREADSth row */
export function solveTogether(A, b, n, columns) {
  const matrix = shared(A), right = shared(b), rows = new Int32Array(new SharedArrayBuffer(4 * n)); rows.forEach((_, k) => { rows[k] = k; });
  run('eliminate', { matrix, right, n, columns, rows, gate: new Int32Array(new SharedArrayBuffer(8)) });
  for (let row = n - 1; row >= 0; row--) for (let c = 0; c < columns; c++) {
    const at = rows[row] * n; let sum = right[rows[row] * columns + c];
    for (let k = row + 1; k < n; k++) sum -= matrix[at + k] * b[k * columns + c];
    b[row * columns + c] = sum / matrix[at + row];
  }
  return b;
}
/* the spline at each of many points (x, y, z after one another) */
export function splineAt(points, source, weights) {
  const places = shared(points), out = new Float64Array(new SharedArrayBuffer(8 * points.length));
  run('evaluate', { places, out, source: shared(source), weights: shared(weights) });
  return out;
}

const TASKS = {
  eliminate({ matrix, right, n, columns, rows, gate, thread, threads, signal }) {
    const meet = () => { const turn = Atomics.load(gate, 1); if (Atomics.add(gate, 0, 1) === threads - 1) { Atomics.store(gate, 0, 0); Atomics.add(gate, 1, 1); Atomics.notify(gate, 1); } else { for (let k = 0; k < 4000; k++) if (Atomics.load(gate, 1) !== turn) return; while (Atomics.load(gate, 1) === turn) Atomics.wait(gate, 1, turn); } };
    for (let column = 0; column < n; column++) {
      if (thread === 0) {
        let pivot = column;
        for (let row = column + 1; row < n; row++) if (Math.abs(matrix[rows[row] * n + column]) > Math.abs(matrix[rows[pivot] * n + column])) pivot = row;
        if (Math.abs(matrix[rows[pivot] * n + column]) < 1e-12) signal[1] = 1;
        const held = rows[column]; rows[column] = rows[pivot]; rows[pivot] = held;
      }
      meet();
      if (signal[1]) return;
      const top = rows[column] * n, diagonal = matrix[top + column];
      for (let row = column + 1; row < n; row++) {
        const own = rows[row];
        if (own % threads !== thread) continue;
        const at = own * n, factor = matrix[at + column] / diagonal;
        if (factor === 0) continue;
        for (let k = column; k < n; k++) matrix[at + k] -= factor * matrix[top + k];
        for (let c = 0; c < columns; c++) right[own * columns + c] -= factor * right[rows[column] * columns + c];
      }
      meet();
    }
  },
  evaluate({ places, out, source, weights, thread, threads }) {
    const n = source.length / 3, count = places.length / 3;
    for (let v = thread; v < count; v += threads) {
      const x = places[3 * v], y = places[3 * v + 1], z = places[3 * v + 2];
      let a = 0, b = 0, c = 0;
      for (let k = 0; k < 3 * n; k += 3) { const p = x - source[k], q = y - source[k + 1], s = z - source[k + 2], r = -Math.sqrt(p * p + q * q + s * s); a += weights[k] * r; b += weights[k + 1] * r; c += weights[k + 2] * r; }
      const end = 3 * n;
      out[3 * v] = a + weights[end] + weights[end + 3] * x + weights[end + 6] * y + weights[end + 9] * z;
      out[3 * v + 1] = b + weights[end + 1] + weights[end + 4] * x + weights[end + 7] * y + weights[end + 10] * z;
      out[3 * v + 2] = c + weights[end + 2] + weights[end + 5] * x + weights[end + 8] * y + weights[end + 11] * z;
    }
  },
};
if (!isMainThread && workerData?.task) { TASKS[workerData.task](workerData); Atomics.add(workerData.signal, 0, 1); Atomics.notify(workerData.signal, 0); }
