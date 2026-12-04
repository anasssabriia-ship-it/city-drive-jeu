// Aerial views of Anfa Place (Godot models anfaplace.glb, anfa_place_3d_v2.glb x2, around (-2840, 600)) and its surroundings
(async () => {
  const fc = game.followCam, cam0 = fc.camera;
  const C = [-2840, 0, 600];
  const p0 = game.player.position; p0.set(C[0] + 60, p0.y, C[2] + 60);
  await game.city.loadAround(p0);
  for (let k = 0; k < 90; k++) await new Promise((r) => requestAnimationFrame(r));
  const views = [
    [[C[0], 520, C[2]], C],                                    // overhead, north up
    [[C[0] + 200, 280, C[2] + 380], [C[0] - 20, 0, C[2] - 40]], // oblique from the land, the sea behind
    [[C[0] - 300, 150, C[2] - 160], [C[0] + 20, 0, C[2] + 20]], // from the sea
    [[C[0] + 190, 70, C[2] + 30], [C[0] - 10, 5, C[2]]],         // closer, from the east
    [[C[0] - 120, 80, C[2] + 220], [C[0] - 10, 5, C[2] + 10]],   // closer, from the south-west
  ];
  const shots = [];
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
  return { shots, heights: [] };
})()
