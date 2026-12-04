// An ownership-transfer cache: take() returns an entry to its active owner;
// put() hands an inactive entry to the cache, including disposal on rejection.
// The byte budget covers accounted inactive resources, not the whole game.
export class MemoryCache {
  constructor(budgetBytes = 256 * 1024 * 1024, warn = (error) => console.warn('memory cache disposal', error)) {
    this.entries = new Map();
    this.warn = warn;
    this.stats = { budgetBytes: 0, retainedBytes: 0, peakRetainedBytes: 0,
      entries: 0, hits: 0, misses: 0, evictions: 0, rejected: 0, invalidations: 0, disposalErrors: 0 };
    this.setBudget(budgetBytes);
  }

  setBudget(bytes) {
    if (!Number.isFinite(bytes) || bytes < 0) throw new RangeError('Cache budget must be finite and nonnegative');
    this.stats.budgetBytes = Math.floor(bytes);
    this.trim(0);
  }

  take(key, version) {
    const entry = this.entries.get(key);
    if (!entry) { this.stats.misses++; return null; }
    if (entry.version !== version) {
      this.stats.misses++; this.stats.invalidations++;
      this.remove(key, true);
      return null;
    }
    this.remove(key, false);
    this.stats.hits++;
    return entry.value;
  }

  put(key, value, bytes, dispose, version) {
    if (!Number.isFinite(bytes) || bytes < 0) throw new RangeError('Cache entry size must be finite and nonnegative');
    if (this.entries.has(key)) this.remove(key, true);
    bytes = Math.ceil(bytes);
    if (!this.stats.budgetBytes || bytes > this.stats.budgetBytes) {
      this.stats.rejected++;
      this.dispose({ value, dispose });
      return false;
    }
    // Publish the incoming owner before disposing victims: shared resources
    // referenced by this entry must already be protected during eviction.
    this.entries.set(key, { value, bytes, dispose, version });
    this.stats.retainedBytes += bytes;
    this.stats.entries = this.entries.size;
    this.trim(0);
    this.stats.peakRetainedBytes = Math.max(this.stats.peakRetainedBytes, this.stats.retainedBytes);
    return true;
  }

  trim(incoming) {
    while (this.entries.size && this.stats.retainedBytes + incoming > this.stats.budgetBytes) {
      this.stats.evictions++;
      this.remove(this.entries.keys().next().value, true);
    }
  }

  remove(key, destroy) {
    const entry = this.entries.get(key);
    if (!entry) return;
    // Remove bookkeeping first: a disposer must not see its own entry as kept.
    this.entries.delete(key);
    this.stats.retainedBytes -= entry.bytes;
    this.stats.entries = this.entries.size;
    if (destroy) this.dispose(entry);
  }

  dispose(entry) {
    try { entry.dispose(entry.value); }
    catch (error) { this.stats.disposalErrors++; this.warn(error); }
  }

  clear() {
    this.stats.invalidations += this.entries.size;
    for (const key of [...this.entries.keys()]) this.remove(key, true);
  }

  *values() { for (const entry of this.entries.values()) yield entry.value; }

  report() {
    return { ...this.stats, scope: 'estimated inactive CPU/GPU resources; active scene and global shared pools excluded' };
  }
}
