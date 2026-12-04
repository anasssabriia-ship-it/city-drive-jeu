import { WorldCollider } from './collision.js';

// One reusable worker, one job at a time: tile/landmark streaming cannot start
// several large BVH builds simultaneously or queue multiple geometry copies.
export class CollisionBuilder {
  constructor({ workerFactory = typeof Worker === 'undefined' ? null
    : () => new Worker(new URL('./collisionWorker.js', import.meta.url), { type: 'module' }),
    minTriangles = 5000, timeoutMs = 15000, warn = (message) => console.warn(message) } = {}) {
    this.workerFactory = workerFactory;
    this.minTriangles = minTriangles;
    this.timeoutMs = timeoutMs;
    this.warn = warn;
    this.queue = Promise.resolve();
    this.disabled = !workerFactory;
    this.nextId = 0;
    this.stats = { workerBuilds: 0, synchronousBuilds: 0, failures: 0,
      mainThreadMs: 0, maxMainThreadMs: 0, workerBuildMs: 0, lastError: null };
  }

  build(geometry) {
    const task = this.queue.then(() => this.buildOne(geometry));
    // Do not retain the last collider after its sector has been unloaded.
    this.queue = task.then(() => undefined, () => undefined);
    return task;
  }

  mainTime(start) {
    const ms = performance.now() - start;
    this.stats.mainThreadMs += ms;
    this.stats.maxMainThreadMs = Math.max(this.stats.maxMainThreadMs, ms);
  }

  synchronous(geometry) {
    const start = performance.now();
    try {
      const collider = new WorldCollider(geometry);
      this.stats.synchronousBuilds++;
      return collider;
    } finally { this.mainTime(start); }
  }

  async buildOne(geometry) {
    const position = geometry.attributes.position;
    const count = geometry.index?.count ?? position.count;
    // The game supplies simple, owned triangle soups. Preserve the existing
    // constructor for other geometry layouts and for very small colliders.
    if (this.disabled || count / 3 < this.minTriangles || position.itemSize !== 3
      || position.isInterleavedBufferAttribute || !(position.array instanceof Float32Array)
      || geometry.groups.length || geometry.drawRange.start !== 0 || geometry.drawRange.count !== Infinity) {
      return this.synchronous(geometry);
    }
    try {
      if (!this.worker) this.worker = this.workerFactory();
      const result = await this.dispatch(position.array, geometry.index?.array ?? null);
      const start = performance.now();
      let collider;
      try { collider = WorldCollider.fromSerialized(geometry, result.serialized); }
      finally { this.mainTime(start); }
      this.stats.workerBuilds++;
      this.stats.workerBuildMs += result.buildMs;
      return collider;
    } catch (error) {
      // Keep the input arrays on the main thread. A failed/unsupported worker
      // can fall back immediately without a reload or missing collision mesh.
      this.disabled = true;
      this.worker?.terminate();
      this.worker = null;
      this.stats.failures++;
      this.stats.lastError = error.message ?? String(error);
      this.warn(`Collision worker unavailable; using synchronous collisions: ${this.stats.lastError}`);
      return this.synchronous(geometry);
    }
  }

  dispatch(position, index) {
    const id = ++this.nextId;
    return new Promise((resolve, reject) => {
      const worker = this.worker;
      const finish = (error, result) => {
        clearTimeout(timer);
        worker.onmessage = worker.onerror = worker.onmessageerror = null;
        this.cancel = null;
        if (error) reject(error); else resolve(result);
      };
      const timer = setTimeout(() => finish(new Error('Collision worker timed out')), this.timeoutMs);
      this.cancel = () => finish(new Error('Collision worker disposed'));
      worker.onmessage = ({ data }) => {
        if (data.id !== id) return;
        finish(data.error ? new Error(data.error) : null, data);
      };
      worker.onerror = (event) => {
        event.preventDefault?.();
        finish(new Error(event.message || 'Collision worker failed'));
      };
      worker.onmessageerror = () => finish(new Error('Collision worker returned unreadable data'));
      const start = performance.now();
      try {
        // Structured clone deliberately retains the originals for recovery.
        // Only the worker's completed BVH buffers are transferred back.
        worker.postMessage({ id, position, index });
      } catch (error) { finish(error); }
      finally { this.mainTime(start); }
    });
  }

  dispose() {
    this.disabled = true;
    this.cancel?.();
    this.worker?.terminate();
    this.worker = null;
  }
}

export const collisionBuilder = new CollisionBuilder();
