// Views of the corniche promenade's sea edge (tools/build_promenade.py) and the ground heights across it
(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const spots = [[-1139.5, -90.7, -98.1], [-559.5, -59.7, -67.1], [-259.5, -194.7, -202.6], [-819.5, -34.7, -41.4]];
  const shots = [], heights = [];
  for (const [x, n, r] of spots) {
    const p = game.player.position; p.set(x, p.y, n + 12);
    await game.city.loadAround(p);
    for (let k = 0; k < 30; k++) await new Promise((res) => requestAnimationFrame(res));
    const col = [];
    for (let z = r - 1; z <= n + 3; z += 0.5) col.push([+z.toFixed(1), +game.city.collider.groundHeight(x, 300, z, 0).toFixed(3)]);
    heights.push({ x, col });
    const cam = cam0.clone(); cam.fov = 55; cam.up.set(0, 1, 0); cam.far = 6000; cam.near = 0.1;
    cam.position.set(x - 10, 3.2, n + 9); cam.lookAt(x + 2, 0, r + 1);
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    for (let k = 0; k < 4; k++) await new Promise((res) => requestAnimationFrame(res));
    game.landmarkVisibility?.reset();
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/png'));
  }
  return { shots, heights };
})()
