// What stands in the user's green and blue zones (meshes, instances), and the ground heights there
(async () => {
  const Z = await (await fetch('tools/touche_claude/cascade_amenagement/zones.json')).json();
  const p0 = game.player.position; p0.set(-2295, p0.y, -100);
  await game.city.loadAround(p0);
  for (let k = 0; k < 60; k++) await new Promise((r) => requestAnimationFrame(r));
  const inside = (poly, x, z) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, zi] = poly[i], [xj, zj] = poly[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; };
  const out = {};
  const v = new (game.player.position.constructor)();
  const M = new (game.scene.matrixWorld.constructor)();
  for (const key of ['green', 'blue', 'red', 'yellow_outline']) {
    const poly = Z[key]; const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
    const bx = [Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs)];
    const found = [];
    game.scene.updateMatrixWorld(true);
    game.scene.traverse((o) => {
      if (!o.isMesh || !o.geometry?.attributes?.position) return;
      const pos = o.geometry.attributes.position;
      const chain = []; for (let q = o; q && chain.length < 5; q = q.parent) chain.push(q.name || q.type);
      if (o.isInstancedMesh) {
        let n = 0; const ex = [];
        for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, M); v.setFromMatrixPosition(M).applyMatrix4(o.matrixWorld); if (inside(poly, v.x, v.z)) { n++; if (ex.length < 3) ex.push([+v.x.toFixed(1), +v.y.toFixed(1), +v.z.toFixed(1)]); } }
        if (n) found.push({ chain: chain.join(' < '), instances: n, ex });
        return;
      }
      let n = 0, ymin = 1e9, ymax = -1e9; const step = Math.max(1, Math.floor(pos.count / 20000));
      for (let i = 0; i < pos.count; i += step) { v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); if (v.x < bx[0] || v.x > bx[1] || v.z < bx[2] || v.z > bx[3]) continue; if (inside(poly, v.x, v.z)) { n++; ymin = Math.min(ymin, v.y); ymax = Math.max(ymax, v.y); } }
      if (n) found.push({ chain: chain.join(' < '), verts: n * step, y: [+ymin.toFixed(2), +ymax.toFixed(2)], mat: [].concat(o.material).map((m) => m?.name).join(',') });
    });
    const grid = [];
    for (let x = bx[0]; x <= bx[1]; x += 4) for (let z = bx[2]; z <= bx[3]; z += 4) if (inside(poly, x, z)) grid.push([Math.round(x), Math.round(z), +game.city.collider.groundHeight(x, 300, z, 0).toFixed(2)]);
    out[key] = { found, grid };
  }
  // the dunes' sand NE end, along the beach line
  return out;
})()
