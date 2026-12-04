// Bridge Node's worker_threads events to the actual browser worker entry.
import { parentPort } from 'node:worker_threads';
globalThis.postMessage = (data, transfer) => parentPort.postMessage(data, transfer);
await import('../../src/collisionWorker.js');
parentPort.on('message', (data) => globalThis.onmessage({ data }));
