import { insidePolygon } from './retexture.js';

// Broad phase for a fixed collection of world-space XZ polygons. Rebuild when
// editing zones. Exact even/odd edge tests remain insidePolygon's responsibility.
// Large polygons stay in one overflow list instead of filling thousands of cells.
export class PolygonIndex {
  constructor(polygons = [], cellSize = 64, maxCells = 256) {
    polygons ??= [];
    this.cellSize = cellSize;
    this.cells = new Map();
    this.large = [];
    this.stats = { polygons: polygons.length, references: 0, large: 0 };
    for (const polygon of polygons) {
      if (polygon.length < 3) continue;
      let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity;
      for (const [x,z] of polygon) {
        minX=Math.min(minX,x);maxX=Math.max(maxX,x);
        minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z);
      }
      const entry={polygon,minX,maxX,minZ,maxZ};
      const x0=Math.floor(minX/cellSize),x1=Math.floor(maxX/cellSize);
      const z0=Math.floor(minZ/cellSize),z1=Math.floor(maxZ/cellSize);
      if (!Number.isFinite((x1-x0+1)*(z1-z0+1)) || (x1-x0+1)*(z1-z0+1)>maxCells) {
        this.large.push(entry);this.stats.large++;continue;
      }
      for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++) {
        const key=`${x},${z}`;
        if(!this.cells.has(key))this.cells.set(key,[]);
        this.cells.get(key).push(entry);this.stats.references++;
      }
    }
  }

  contains(x,z) {
    const list=this.cells.get(`${Math.floor(x/this.cellSize)},${Math.floor(z/this.cellSize)}`);
    return inEntries(list,x,z)||inEntries(this.large,x,z);
  }
}

function inEntries(entries,x,z) {
  if(entries)for(const e of entries)if(x>=e.minX&&x<=e.maxX&&z>=e.minZ&&z<=e.maxZ&&insidePolygon(e.polygon,x,z))return true;
  return false;
}
