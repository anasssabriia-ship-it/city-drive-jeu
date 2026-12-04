(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const shots = [];
  const views = [[[20, 950, -230], [20, 0, -240]], [[280, 260, 120], [280, 0, 40]], [[346.3, 1.8, -132.2], [352.4, 2.2, -119.6]], [[185.6, 1.8, -54.9], [191.8, 2.2, -42.3]], [[264.9, 1.8, -90.2], [271.2, 2.2, -77.7]], [[173.3, 1.8, 236.1], [167.1, 2.2, 223.6]], [[277.9, 3, -64.3], [271.2, 1.5, -77.7]], [[0, 45, -115], [0, 0, -165]], [[-262, 120, 40], [-262, 0, -30]]];
  const fogFar = game.scene.fog?.far;
  if (game.scene.fog) game.scene.fog.far = 1e5;
  for (const [p, t] of views) {
    const cam = cam0.clone(); cam.fov = 55; cam.up.set(0, 1, 0); cam.far = 6000; cam.near = 1;
    cam.position.set(...p);
    if (Math.abs(p[0]-t[0]) + Math.abs(p[2]-t[2]) < 30 && p[1] > 100) cam.up.set(0, 0, -1);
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
