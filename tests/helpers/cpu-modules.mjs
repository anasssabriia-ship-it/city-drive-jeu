import { readFile } from 'node:fs/promises';

// Run the real update methods without importing city's browser-only asset
// initializers. Asset loading is deliberately outside these CPU tests.
const cityStub = `export const textureQuality = {}, prepStats = {};
  const unavailable = () => { throw new Error('Asset loading is not part of the CPU harness'); };
  export { unavailable as mergeSoups, unavailable as loadLandmarks,
    unavailable as prepareCityPart, unavailable as releaseFile };`;
const additions = { getLandmarkSources: '() => []', getLoadedFileScene: '() => null', textureQuality: '{ anisotropy: 16 }' };
function cityURL(source) {
  for (const [name, value] of Object.entries(additions)) if (!new RegExp(`\\b${name}\\b`).test(source)) source += `\nexport const ${name} = ${value};`;
  return `data:text/javascript,${encodeURIComponent(source)}`;
}
export async function cpuModuleURL(file, { citySource = null, imports = {} } = {}) {
  const url = new URL(file, new URL('../../', import.meta.url));
  let source = await readFile(url, 'utf8');
  source = source.replace(/from\s+(['"])([^'"]+)\1/g, (match, quote, spec) => {
    const resolved = Object.hasOwn(imports, spec) ? `data:text/javascript,${encodeURIComponent(imports[spec])}`
      : spec === './city.js' ? cityURL(citySource ?? cityStub)
      : spec.startsWith('.') ? new URL(spec, new URL('../../src/', import.meta.url)).href
      : import.meta.resolve(spec);
    return `from ${JSON.stringify(resolved)}`;
  });
  return `data:text/javascript,${encodeURIComponent(source)}`;
}
export async function cpuModule(file, options) { return import(await cpuModuleURL(file, options)); }
