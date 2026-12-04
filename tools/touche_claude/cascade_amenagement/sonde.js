// What is seen from above at points across the beach (first visible hits of a downward ray)
(async () => {
  const THREE = await import('three');
  const p0 = game.player.position; p0.set(-2295, p0.y, -100);
  await game.city.loadAround(p0);
  for (let k = 0; k < 60; k++) await new Promise((r) => requestAnimationFrame(r));
  game.scene.updateMatrixWorld(true);
  const rc = new THREE.Raycaster(); rc.firstHitOnly = false;
  const visible = (o) => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
  const out = [];
  const o0 = [-2307, -105.6], n = [-0.745, -0.667];
  for (const d of [2, 8, 14, 20, 26, 32, 40]) {
    const x = o0[0] + n[0] * d, z = o0[1] + n[1] * d;
    rc.set(new THREE.Vector3(x, 50, z), new THREE.Vector3(0, -1, 0));
    const all = [];
    game.scene.traverse((o) => { if (o.isMesh && !o.isInstancedMesh && visible(o)) { try { all.push(...rc.intersectObject(o, false)); } catch (e) { /* (skinned, or no geometry) */ } } });
    all.sort((a, b) => a.distance - b.distance);
    const hits = all.slice(0, 4).map((h) => {
      const chain = []; for (let q = h.object; q && chain.length < 4; q = q.parent) chain.push(q.name || q.type);
      const m = [].concat(h.object.material)[h.face?.materialIndex ?? 0] ?? [].concat(h.object.material)[0];
      return [chain.join('<'), m?.name, +h.point.y.toFixed(2)];
    });
    out.push({ d, x: +x.toFixed(1), z: +z.toFixed(1), hits });
  }
  return out;
})()
