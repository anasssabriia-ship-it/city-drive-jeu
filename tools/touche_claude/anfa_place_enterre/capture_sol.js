// Eye-level views round Anfa Place (as the user's photos): the entrance side (corniche) and the NE side
(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const VIEWS = globalThis.ANFA_VIEWS ?? [
    [[-2752, 1.7, 640], [-2796, 7, 614]],     // the entrance side, from across the corniche
    [[-2745, 1.7, 470], [-2795, 6, 490]],     // the NE side (blue)
    [[-2730, 1.7, 548], [-2770, 3, 545]],     // from the red circle
    [[-3000, 2.5, 800], [-2930, 1, 700]],     // from the yellow circle toward the mall
    [[-2700, 140, 420], [-2840, 0, 600]],     // overview from the north-east
  ];
  const p0 = game.player.position; p0.set(-2780, p0.y, 640);
  await game.city.loadAround(p0);
  for (let k = 0; k < 90; k++) await new Promise((r) => requestAnimationFrame(r));
  const shots = [];
  for (const [p, t] of VIEWS) {
    const cam = cam0.clone(); cam.fov = 60; cam.far = 6000; cam.near = 0.2; cam.up.set(0, 1, 0);
    cam.position.set(...p); cam.lookAt(...t); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    for (let k = 0; k < 4; k++) await new Promise((r) => requestAnimationFrame(r));
    if (game.scene.fog) { game.scene.fog.near = 1e5; game.scene.fog.far = 2e5; }
    game.landmarkVisibility?.reset();
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/png'));
  }
  return { shots, heights: [] };
})()
