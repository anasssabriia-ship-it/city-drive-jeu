// Aerial views of the Cascade (assets/corniche_sw.glb, world ~(-2295, -124)) and its surroundings
(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const C = [-2295, 0, -124];
  const p0 = game.player.position; p0.set(C[0], p0.y, C[2] + 20);
  await game.city.loadAround(p0);
  for (let k = 0; k < 60; k++) await new Promise((r) => requestAnimationFrame(r));
  const views = [
    [[C[0], 420, C[2]], C],                              // overhead, wide
    [[C[0] + 40, 230, C[2] + 330], [C[0], 0, C[2] - 40]], // oblique from the land, sea behind
    [[C[0] - 160, 110, C[2] + 120], C],                    // closer, from the south-west
    [[C[0] + 120, 70, C[2] + 60], [C[0] - 5, 0, C[2] - 5]], // close, from the east
  ];
  const shots = [];
  const fogFar = game.scene.fog?.far;
  for (const [p, t] of views) {
    const cam = cam0.clone(); cam.fov = 55; cam.far = 6000; cam.near = 1; cam.up.set(0, 1, 0);
    cam.position.set(...p);
    if (Math.abs(p[0] - t[0]) + Math.abs(p[2] - t[2]) < 30) cam.up.set(0, 0, -1);
    cam.lookAt(...t); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    for (let k = 0; k < 4; k++) await new Promise((r) => requestAnimationFrame(r));
    if (game.scene.fog) { game.scene.fog.near = 1e5; game.scene.fog.far = 2e5; }
    game.landmarkVisibility?.reset();
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/png'));
  }
  if (game.scene.fog) game.scene.fog.far = fogFar;
  return { shots, heights: [] };
})()
