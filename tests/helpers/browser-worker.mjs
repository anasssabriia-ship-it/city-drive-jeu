import { Worker } from 'node:worker_threads';

// The worker executes the real vendored entry, not a mock BVH implementation.
export class BrowserWorker {
  constructor() {
    this.thread = new Worker(new URL('./collision-worker-thread.mjs', import.meta.url));
    this.thread.on('message', (data) => this.onmessage?.({ data }));
    this.thread.on('messageerror', (error) => this.onmessageerror?.(error));
    this.thread.on('error', (error) => this.onerror?.(error));
  }
  postMessage(data) { this.thread.postMessage(data); }
  terminate() { return this.thread.terminate(); }
}
