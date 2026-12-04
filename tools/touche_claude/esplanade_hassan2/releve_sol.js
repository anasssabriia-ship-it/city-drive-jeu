(async () => { await new Promise(r => setTimeout(r, 15000));
  const out = { road: [], side: [], ped: [], veg: [], bld: [] };
  game.scene.traverse(o => {
    if (!o.isMesh) return;
    const key = /roads_(?!pedestrian)|underpass/.test(o.name) ? 'road' : /sidewalks|footway/.test(o.name) ? 'side' : /pedestrian/.test(o.name) ? 'ped' : /vegetation/.test(o.name) ? 'veg' : /building|rebuilt/.test(o.name) ? 'bld' : null;
    if (!key) return;
    const p = o.geometry.attributes.position, idx = o.geometry.index, v = o.position.clone();
    const n = idx ? idx.count : p.count;
    for (let t = 0; t < n; t += 3) {
      const tri = []; let inb = false;
      for (let k = 0; k < 3; k++) { v.fromBufferAttribute(p, idx ? idx.getX(t + k) : t + k).applyMatrix4(o.matrixWorld);
        tri.push(+v.x.toFixed(1), +v.z.toFixed(1)); if (key === 'bld' && v.y > 1.5) inb = -1e9; if (v.x > -220 && v.x < 440 && v.z > -580 && v.z < 20) inb = true; }
      if (inb > 0) out[key].push(...tri);
    }
  });
  return out;
})()
