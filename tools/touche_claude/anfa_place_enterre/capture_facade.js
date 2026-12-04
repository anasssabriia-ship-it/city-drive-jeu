// Control views of the green line's garden frontage (build.py FRONT): street level and from above
globalThis.ANFA_VIEWS = [
  [[-2770, 1.7, 690], [-2815, 0.5, 650]],     // across the corniche, the frontage by the mall
  [[-2830, 1.7, 735], [-2795, 0.5, 640]],     // on the sidewalk, north along it (the reference's view)
  [[-2900, 1.7, 775], [-2850, 0.0, 730]],     // from the roundabout's side toward the mall
  [[-2990, 1.7, 800], [-2930, 0.0, 762]],     // the west part, toward the roundabout
  [[-2783, 1.9, 646], [-2815, -3, 612]],      // the entrance and the stairs' head
  [[-2785, 6, 600], [-2803, -8, 640]],        // the stairs from above
  [[-2880, 25, 660], [-2830, -6, 700]],       // from inside the pit, the garden's back
  [[-2690, 150, 830], [-2860, -2, 690]],      // aerial
];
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
