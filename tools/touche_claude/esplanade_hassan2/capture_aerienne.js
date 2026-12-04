(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const shots = [];
  const views = [
    [[40, 520, 330], [20, 0, -250]],     // oblique from the land, whole zone
    [[20, 950, -230], [20, 0, -240]],    // nearly overhead
    [[60, 260, 120], [40, 0, -300]],     // closer: esplanade, mediatheque
  ];
  const fogFar = game.scene.fog?.far;
  if (game.scene.fog) game.scene.fog.far = 1e5;
  for (const [p, t] of views) {
    const cam = cam0.clone(); cam.fov = 55; cam.far = 6000; cam.near = 1;
    cam.position.set(...p);
    if (Math.abs(p[0]-t[0]) + Math.abs(p[2]-t[2]) < 30) cam.up.set(0, 0, -1);
    cam.lookAt(...t); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    for (let k = 0; k < 4; k++) { await new Promise(r => requestAnimationFrame(r)); }
    if (game.scene.fog) { game.scene.fog.near = 1e5; game.scene.fog.far = 2e5; }
    game.landmarkVisibility?.reset();  // the culling follows the game camera, not this one
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/png'));
  }
  if (game.scene.fog) game.scene.fog.far = fogFar;
  return shots;
})()
