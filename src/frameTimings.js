// Rolling measurements of actual frame intervals, including work performed
// between animation callbacks (streaming, GC, GPU waits). No per-frame arrays.
export class FrameTimings {
  constructor(capacity = 600) {
    this.intervals = new Float64Array(capacity);
    this.work = new Float64Array(capacity);
    this.reset();
  }

  reset() {
    this.count = 0;
    this.next = 0;
    this.lastStart = null;
    this.lastWork = 0;
  }

  // Break the interval across pause/menu/hidden-tab frames.
  suspend() { this.lastStart = null; }

  record(start, end) {
    if (this.lastStart !== null) {
      this.intervals[this.next] = Math.max(0, start - this.lastStart);
      this.work[this.next] = this.lastWork;
      this.next = (this.next + 1) % this.intervals.length;
      this.count = Math.min(this.count + 1, this.intervals.length);
    }
    this.lastStart = start;
    this.lastWork = Math.max(0, end - start);
  }

  report() {
    if (!this.count) return { frames: 0 };
    // Sort only when explicitly requested from the console.
    const values = Array.from(this.intervals.subarray(0, this.count)).sort((a, b) => a - b);
    const sum = values.reduce((a, b) => a + b, 0);
    const percentile = (p) => values[Math.ceil(this.count * p) - 1];
    let work = 0;
    for (let i = 0; i < this.count; i++) work += this.work[i];
    return {
      frames: this.count, seconds: sum / 1000, fps: sum ? this.count * 1000 / sum : 0,
      frameMs: { median: percentile(.5), p95: percentile(.95), p99: percentile(.99), worst: values.at(-1) },
      callbackMeanMs: work / this.count,
      framesOver50ms: values.filter((v) => v > 50).length,
    };
  }
}
