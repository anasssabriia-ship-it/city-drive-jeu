// Views of the Cascade's surroundings after the user's marks of 2026-10-31: the same overhead as
// comparaisons/cascade_aerien_20261031/aerien_0.png, then closer views of each part
(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const C = [-2295, 0, -124];
  const p0 = game.player.position; p0.set(C[0], p0.y, C[2] + 20);
  await game.city.loadAround(p0);
  for (let k = 0; k < 60; k++) await new Promise((r) => requestAnimationFrame(r));
  const views = [
    [[C[0], 420, C[2]], C],                                   // overhead (as aerien_0)
    [[-2200, 45, -40], [-2240, 0, -95]],                     // the walled lot from the east crossroads
    [[-2275, 3.5, -150], [-2300, 1.0, -128]],                // the white building from the beach (NE)
    [[-2340, 30, -170], [-2300, 0, -125]],                   // building and sand from the sea
    [[-2300, 40, 40], [-2390, 0, 45]],                       // the palms
    [[-2196, 1.8, -84], [-2232, 2.2, -95]],                  // the vegetal wall, from the road (east)
    [[-2276, 2.2, -108], [-2293, 2.0, -126]],                // the Cascade's entrance, the building behind
  ];
  const shots = [];
  for (const [p, t] of views) {
    const cam = cam0.clone(); cam.fov = 55; cam.far = 6000; cam.near = 0.3; cam.up.set(0, 1, 0);
    cam.position.set(...p);
    if (Math.abs(p[0] - t[0]) + Math.abs(p[2] - t[2]) < 30) cam.up.set(0, 0, -1);
    cam.lookAt(...t); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    for (let k = 0; k < 4; k++) await new Promise((r) => requestAnimationFrame(r));
    if (game.scene.fog) { game.scene.fog.near = 1e5; game.scene.fog.far = 2e5; }
    game.landmarkVisibility?.reset();
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/png'));
  }
  return { shots, heights: [] };
})()
