// Survey round Anfa Place (x -3150..-2550, z 300..950): the map's ground triangles by kind, the
// landmarks there (url, world box), for tools/touche_claude/anfa_place_enterre/build.py
(async () => {
  const p0 = game.player.position; p0.set(-2840, p0.y, 620);
  await game.city.loadAround(p0);
  for (let k = 0; k < 90; k++) await new Promise((r) => requestAnimationFrame(r));
  game.scene.updateMatrixWorld(true);
  const BOX = [-3150, -2550, 300, 950];
  const out = { road: [], side: [], foot: [], ped: [], veg: [], terrain: [], bld: [], other: {} , landmarks: [] };
  const v = game.player.position.clone();
  game.scene.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || !o.geometry?.attributes?.position) return;
    const n = o.name;
    const key = /roads_(?!pedestrian)|underpass/.test(n) ? 'road' : /sidewalks/.test(n) ? 'side' : /footway|paths/.test(n) ? 'foot' : /pedestrian/.test(n) ? 'ped' : /vegetation|landuse/i.test(n) ? 'veg' : /^Terrain/.test(n) ? 'terrain' : /building|rebuilt/.test(n) ? 'bld' : null;
    if (!key) return;
    const p = o.geometry.attributes.position, idx = o.geometry.index;
    const cnt = idx ? idx.count : p.count;
    for (let t = 0; t < cnt; t += 3) {
      const tri = []; let inb = false, ymax = -1e9;
      for (let k = 0; k < 3; k++) {
        v.fromBufferAttribute(p, idx ? idx.getX(t + k) : t + k).applyMatrix4(o.matrixWorld);
        tri.push(+v.x.toFixed(2), +v.z.toFixed(2)); ymax = Math.max(ymax, v.y);
        if (v.x > BOX[0] && v.x < BOX[1] && v.z > BOX[2] && v.z < BOX[3]) inb = true;
      }
      if (key === 'bld' && ymax > 1.5) continue;     // (footprints only)
      if (inb) { out[key].push(...tri, +ymax.toFixed(2)); }
    }
  });
  for (const l of game.city.landmarks ?? []) {
    const b = l.bounds; if (!b || b.max.x < BOX[0] || b.min.x > BOX[1] || b.max.z < BOX[2] || b.min.z > BOX[3]) continue;
    out.landmarks.push({ url: l.def?.url, matrix: l.def?.matrix ? Array.from(l.def.matrix).slice(12, 15) : null, box: [b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z].map((q) => +q.toFixed(1)) });
  }
  return out;
})()
