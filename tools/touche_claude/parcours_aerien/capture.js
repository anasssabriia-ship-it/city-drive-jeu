// Aerial views along the coast: Anfa Place -> the Ain Diab corniche -> the red-roofed residence
// (residence_toits_rouges_3d_v2.glb, (-4505, 1805)); each spot loaded before its shots
(async () => {
  const cam0 = game.followCam.camera;
  const SPOTS = [
    // [target x, z, camera offset dx, height, dz, label]
    [-2840, 600, 160, 170, 230, 'anfa_place'],
    [-3150, 820, 150, 160, 220, 'entre_anfa_et_ain_diab'],
    [-3450, 840, 150, 150, 210, 'ain_diab_debut'],
    [-3700, 830, 150, 150, 210, 'ain_diab_paillotes'],
    [-3950, 860, 160, 150, 210, 'ain_diab_fin'],
    [-4130, 1050, 230, 160, 90, 'hotels_pershing_croisette'],
    [-4140, 1300, 230, 160, 60, 'hotels_calypso_eurolux'],
    [-4250, 1550, 230, 160, 40, 'val_anfa_terrasses'],
    [-4505, 1805, 200, 140, 40, 'residence_toits_rouges'],
    [-3300, 760, 0, 900, 1, 'vue_haut_anfa_ain_diab'],
    [-4050, 1150, 0, 1000, 1, 'vue_haut_ain_diab_toits_rouges'],
    [-3650, 1150, 900, 950, 900, 'vue_ensemble'],
  ];
  const shots = [], names = [];
  for (const [x, z, dx, h, dz, name] of SPOTS) {
    const p = game.player.position; p.set(x, p.y, z);
    await game.city.loadAround(p);
    for (let k = 0; k < 60; k++) await new Promise((r) => requestAnimationFrame(r));
    const cam = cam0.clone(); cam.fov = 55; cam.far = 8000; cam.near = 1; cam.up.set(0, 1, 0);
    cam.position.set(x + dx, h, z + dz);
    if (Math.abs(dx) + Math.abs(dz) < 30) cam.up.set(0, 0, -1);
    cam.lookAt(x, 0, z); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    if (game.scene.fog) { game.scene.fog.near = 1e5; game.scene.fog.far = 2e5; }
    game.landmarkVisibility?.reset();
    game.graphics.render(cam);
    shots.push(game.renderer.domElement.toDataURL('image/jpeg', 0.92)); names.push(name);
  }
  return { shots, names, heights: [] };
})()
