import { cpuModuleURL, cpuModule } from './cpu-modules.mjs';

// Real city loader, preparation and source ownership. Only browser-initialized
// street furniture is replaced; these fixtures request no furniture.
const cityURL = await cpuModuleURL('src/city.js', { imports: { './props.js': `
  const unused = () => { throw new Error('Furniture is outside this fixture'); };
  export { unused as buildStreetProps, unused as buildRoofProps, unused as buildFacadeProps,
    unused as buildFacadeBands, unused as buildCurbDetails };
  export const PLACED_TREE = /tree/, PLACED_PROP = /prop/;
` } });
export const cityModule = await import(cityURL);
export const { TiledCity } = await cpuModule('src/tiles.js', { citySource: `
  export { loadLandmarks, prepareCityPart, mergeSoups, prepStats, releaseFile,
    getLandmarkSources, getLoadedFileScene, textureQuality } from ${JSON.stringify(cityURL)};
` });
