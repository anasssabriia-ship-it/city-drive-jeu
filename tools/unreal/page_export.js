// Injecté dans la page du jeu par export_ville.mjs (export vers Unreal, 2026-11-12).
// Écrit des glb sans textures (géométrie, UV, couleurs de sommets, noms de matériaux) ; les matériaux vont dans
// une table (materiaux.json) qui pointe vers les images d'origine (assets/...) ou vers des PNG extraits
// (textures/<id>.png : images faites dans le jeu ou tirées des glb). Les objets répétés (mobilier, arbres,
// InstancedMesh) deviennent un modèle + une liste de matrices. Coordonnées : celles du jeu (mètres, Y en haut).
const THREE = await import('/vendor/three/three.module.js');
const { GLTFExporter } = await import('/vendor/three/addons/exporters/GLTFExporter.js');

const U = window.__unreal = {
  materiaux: new Map(),   // nom -> description
  textures: new Map(),    // clé -> { fichier | extrait, texture }
  modeles: new Map(),     // clé -> { nom, geometry, material }
  instances: new Map(),   // nom de modèle -> [matrices 16 nombres]
  blobs: new Map(),
  puitsProps: null,
  nextBlob: 1,
};

const court = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };
const arrondi = (v) => (typeof v === 'number' ? Math.round(v * 1e5) / 1e5 : v);

function refTexture(t) {
  if (!t || !t.isTexture) return null;
  if (t.isDataArrayTexture || t.isCompressedTexture || t.isData3DTexture) return { nonExportee: t.constructor.name };
  const cle = t.source?.uuid ?? t.uuid;
  if (!U.textures.has(cle)) {
    const img = t.image;
    const src = typeof img?.currentSrc === 'string' && img.currentSrc ? img.currentSrc : (typeof img?.src === 'string' ? img.src : '');
    const m = src.match(/^app:\/\/game\/(.*)$/);
    U.textures.set(cle, m && !/^data:|^blob:/.test(src) ? { fichier: decodeURIComponent(m[1].split('?')[0]) } : { extrait: `textures/${court(cle)}.png`, texture: t });
  }
  const r = U.textures.get(cle);
  return {
    ...(r.fichier ? { fichier: r.fichier } : { extrait: r.extrait }),
    flipY: t.flipY, repeat: t.repeat.toArray().map(arrondi), offset: t.offset.toArray().map(arrondi), rotation: arrondi(t.rotation),
    wrap: [t.wrapS, t.wrapT].map((w) => (w === THREE.RepeatWrapping ? 'repeat' : w === THREE.MirroredRepeatWrapping ? 'mirror' : 'clamp')),
    canal: t.channel ?? 0, srgb: t.colorSpace === THREE.SRGBColorSpace,
  };
}

const CARTES = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'lightMap', 'bumpMap', 'clearcoatMap', 'transmissionMap'];
const cacheMat = new WeakMap();
function nomMateriau(m) {
  if (cacheMat.has(m)) return cacheMat.get(m);
  const d = { type: m.type, nomJeu: m.name || undefined };
  if (m.color) d.couleur = m.color.toArray().map(arrondi);   // linéaire
  for (const k of ['roughness', 'metalness', 'opacity', 'alphaTest', 'emissiveIntensity', 'envMapIntensity', 'transmission', 'clearcoat', 'aoMapIntensity']) if (m[k] !== undefined) d[k] = arrondi(m[k]);
  if (m.emissive && m.emissive.getHex() !== 0) d.emissive = m.emissive.toArray().map(arrondi);
  if (m.normalScale) d.normalScale = m.normalScale.toArray().map(arrondi);
  d.transparent = !!m.transparent; d.doubleFace = m.side === THREE.DoubleSide; d.couleursSommets = !!m.vertexColors;
  if (m.isShaderMaterial) d.shader = true;
  for (const k of CARTES) { const r = refTexture(m[k]); if (r) d[k] = r; }
  const nom = 'M_' + court(JSON.stringify(d));
  if (!U.materiaux.has(nom)) U.materiaux.set(nom, d);
  const sansTexture = new THREE.MeshStandardMaterial({ name: nom, vertexColors: !!m.vertexColors });
  const r = { nom, sansTexture };
  cacheMat.set(m, r);
  return r;
}

// Visible à l'écran : pas les copies réservées aux ombres (calque SHADOW_LAYER), pas les maillages cachés
// (un THREE.LOD : seulement son niveau le plus détaillé, quelle que soit la distance de la caméra)
const ecran = new THREE.Layers();

function modeleInstance(geometry, material) {
  const mats = [].concat(material).map((m) => nomMateriau(m));
  const cle = geometry.uuid + '|' + mats.map((m) => m.nom).join(',');
  if (!U.modeles.has(cle)) U.modeles.set(cle, { nom: 'I_' + court(cle), geometry, materiaux: mats.map((m) => m.sansTexture) });
  return U.modeles.get(cle).nom;
}
function ajouterInstances(nom, matrices) {
  if (!U.instances.has(nom)) U.instances.set(nom, []);
  const l = U.instances.get(nom);
  for (const m of matrices) l.push(m.elements.map(arrondi));
}

// Scène à exporter depuis un objet du jeu : maillages en coordonnées du monde, matériaux sans textures.
// filtre(o) : false pour sauter un objet et ses enfants.
function sceneExport(racine, filtre = () => true, origine = [0, 0, 0]) {
  const o0 = new THREE.Vector3(...origine);
  const scene = new THREE.Scene();
  let n = 0;
  const parcourir = (o, force = false) => {
    if (!filtre(o)) return;
    if (!force && !o.visible) return;
    if (o.isLOD) { if (o.levels[0]) parcourir(o.levels[0].object, true); return; }
    const vu = o.layers.test(ecran);
    if (o.isInstancedMesh) {
      if (vu && o.count) {
        const nom = modeleInstance(o.geometry, o.material);
        const mats = [];
        for (let i = 0; i < o.count; i++) { const m = new THREE.Matrix4(); o.getMatrixAt(i, m); mats.push(m.premultiply(o.matrixWorld)); }
        ajouterInstances(nom, mats);
      }
    } else if (o.isMesh && !o.isSkinnedMesh && vu) {
      const mats = [].concat(o.material).map((m) => nomMateriau(m).sansTexture);
      const copie = new THREE.Mesh(o.geometry, Array.isArray(o.material) ? mats : mats[0]);
      copie.name = o.name || 'maillage';
      o.matrixWorld.decompose(copie.position, copie.quaternion, copie.scale);
      copie.position.sub(o0);
      scene.add(copie);
      n++;
    }
    for (const c of o.children) parcourir(c);
  };
  racine.updateMatrixWorld(true);
  // (la racine : exportée même masquée ; le jeu cache les repères hors du champ de la caméra, landmarkVisibility.js)
  parcourir(racine, true);
  return { scene, n };
}

async function glb(scene) {
  const data = await new GLTFExporter().parseAsync(scene, { binary: true, onlyVisible: true, includeCustomExtensions: false });
  const id = U.nextBlob++;
  U.blobs.set(id, new Uint8Array(data));
  return { id, octets: data.byteLength };
}

// Morceau d'un blob en base64 (lu par le script node par tranches)
U.morceau = (id, debut, taille) => {
  const b = U.blobs.get(id).subarray(debut, debut + taille);
  let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
  return btoa(s);
};
U.liberer = (id) => U.blobs.delete(id);

// Crochet de props.js (buildStreetProps) : chaque sorte de mobilier / arbre, ses pièces et ses matrices
globalThis.__exportStreetProps = (kind, matrices, parts) => {
  if (!U.puitsProps) return;
  for (const part of parts) {
    if (part.lod && part.lod.level > 0) continue;   // seulement le modèle le plus détaillé
    const nom = modeleInstance(part.geometry, part.material);
    U.puitsProps.sortes[nom] = kind;
    ajouterInstances(nom, matrices.map((m) => (part.matrix ? m.clone().multiply(part.matrix) : m)));
  }
};

const ville = game.city;
// Le jeu ne charge et ne libère plus rien de lui-même pendant l'export
ville.update = () => {};
// (les images gardées après l'envoi à la carte graphique : extraites à la fin)
const envoi = ville.options.upload;
ville.options.upload = async (root) => { const garde = ImageBitmap.prototype.close; ImageBitmap.prototype.close = () => {}; try { await envoi?.(root); } finally { ImageBitmap.prototype.close = garde; } };
ville.memoryEpoch++;

U.exporterTuile = async (file) => {
  const info = ville.index.find((t) => t.file === file);
  if (ville.loaded.has(file)) ville.unloadTile(file);
  ville.memoryEpoch++;
  U.puitsProps = { sortes: {} };
  await ville.loadTile(info);
  const t = ville.loaded.get(file);
  const sol = t.group.children[0];
  const origine = [(info.minX + info.maxX) / 2, 0, (info.minZ + info.maxZ) / 2];
  const { scene, n } = sceneExport(sol, undefined, origine);
  const r = n ? await glb(scene) : null;
  const sortes = U.puitsProps.sortes; U.puitsProps = null;
  return { file, maillages: n, glb: r, sortes, origine };
};

U.dechargerTuile = (file) => { ville.unloadTile(file); ville.memoryCache.clear?.(); };

// Repère tel que le jeu le pose (city.js loadLandmark), matrice 4x4 colonne par colonne
U.matriceRepere = (def) => {
  if (def.matrix !== undefined) return def.matrix ? [...def.matrix] : new THREE.Matrix4().toArray();
  const o = new THREE.Object3D();
  o.scale.setScalar(def.scale);
  o.rotation.y = def.rotationY ?? 0;
  const offset = new THREE.Vector3(...def.anchor.model).multiplyScalar(def.scale).applyAxisAngle(new THREE.Vector3(0, 1, 0), o.rotation.y);
  o.position.fromArray(def.anchor.world).sub(offset);
  o.updateMatrix();
  return o.matrix.toArray().map(arrondi);
};

U.listeReperes = () => ville.landmarks.map((l, i) => ({
  i, url: l.def.url, matrice: U.matriceRepere(l.def),
  traite: !!(l.def.retexture || l.def.hideNodes),
  retexture: !!l.def.retexture, hideNodes: l.def.hideNodes ?? null, far: l.def.far ?? null,
  bornes: l.bounds ? [l.bounds.min.toArray(), l.bounds.max.toArray()].map((v) => v.map(arrondi)) : null,
}));

// Repère modifié par le jeu (textures refaites, noeuds cachés) : exporté tel qu'affiché, en coordonnées du
// monde (sans sa version de loin)
U.exporterRepere = async (i) => {
  const l = ville.landmarks[i];
  const avant = !!l.root;
  if (!avant) await ville.showLandmark(l);
  const filtre = () => true;
  const sources = new Set((l.sources ?? []).map((s) => s.url));
  const b = new THREE.Box3().setFromObject(l.root);
  const c = b.getCenter(new THREE.Vector3());
  const origine = [arrondi(c.x), 0, arrondi(c.z)];
  const { scene, n } = sceneExport(l.root, filtre, origine);
  const r = n ? await glb(scene) : null;
  if (!avant) ville.releaseLandmark(l);
  return { i, maillages: n, glb: r, sources: [...sources], origine };
};

// Systèmes du jeu construits au chargement, hors tuiles et repères (main.js : globalThis.__exportables) :
// bâtiments détaillés (zones), terre-pleins plantés (median), garde-corps, école (KitLayout). Leurs pièces
// répétées vont dans les modèles + instances (sorte = 'batiment', 'median_<pièce>'…), les corps fixes
// (pelouse et bordures des terre-pleins) en glb comme un repère.
U.exporterSystemes = async () => {
  const S = globalThis.__exportables ?? {};
  const I = new THREE.Matrix4();
  U.puitsProps = { sortes: {} };
  const ajout = (sorte, inst, matrices) => {
    if (!inst || !matrices.length) return;
    const nom = modeleInstance(inst.geometry, inst.material);
    U.puitsProps.sortes[nom] = sorte;
    ajouterInstances(nom, matrices);
  };
  const compte = {};
  for (const d of S.detailed ?? []) for (const g of d.groups ?? []) {
    for (const inst of g.lods?.[0] ?? []) ajout('batiment', inst, g.items.map((it) => it.matrix));
    compte.batiments = (compte.batiments ?? 0) + g.items.length;
  }
  for (const [sys, carte, nomListe] of [['median', S.median?.levels, 'list'], ['kit', S.school?.kinds, 'list']]) {
    for (const [kind, e] of carte ?? []) {
      const niveaux = e.levels ?? e, liste = e[nomListe] ?? [];
      const i0 = niveaux[0];
      ajout(sys + '_' + kind, i0, liste.map((it) => it.matrix.clone().multiply(i0?.userData?.local ?? I)));
      compte[sys] = (compte[sys] ?? 0) + liste.length;
    }
  }
  for (const c of S.railings?.chunks ?? []) {
    c.group.updateMatrixWorld(true);
    for (const inst of c.group.children) {
      if (!inst.isInstancedMesh) continue;
      const ms = [];
      for (let i = 0; i < inst.count; i++) { const m = new THREE.Matrix4(); inst.getMatrixAt(i, m); ms.push(m.premultiply(inst.matrixWorld)); }
      ajout('garde_corps', inst, ms); compte.garde_corps = (compte.garde_corps ?? 0) + ms.length;
    }
  }
  const fixes = [];
  const corps = S.median?.lawn?.parent;
  if (corps) {
    const b = new THREE.Box3().setFromObject(corps), c = b.getCenter(new THREE.Vector3());
    const origine = [arrondi(c.x), 0, arrondi(c.z)];
    const { scene, n } = sceneExport(corps, () => true, origine);
    if (n) fixes.push({ nom: 'median_corps', glb: await glb(scene), origine, bornes: [b.min.toArray(), b.max.toArray()].map((v) => v.map(arrondi)) });
  }
  const sortes = U.puitsProps.sortes; U.puitsProps = null;
  return { sortes, fixes, compte };
};

// Modèles des instances (un glb chacun, à l'origine)
U.exporterModeles = async () => {
  const out = [];
  for (const { nom, geometry, materiaux } of U.modeles.values()) {
    const s = new THREE.Scene();
    const g = geometry.clone();
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'uv1', 'color', 'tangent'].includes(k)) g.deleteAttribute(k);
    s.add(Object.assign(new THREE.Mesh(g, materiaux.length > 1 ? materiaux : materiaux[0]), { name: nom }));
    out.push({ nom, glb: await glb(s), instances: U.instances.get(nom)?.length ?? 0 });
  }
  return out;
};

function lireSurCarte(t) {
  const renderer = game.renderer, gl = renderer.getContext();
  const tex = renderer.properties.get(t).__webglTexture;
  const size = t.userData.size;
  if (!tex || !size) return null;
  const { width: w, height: h } = size;
  const fb = gl.createFramebuffer();
  const avant = gl.getParameter(gl.FRAMEBUFFER_BINDING);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  let data = null;
  if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) {
    data = new Uint8ClampedArray(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, data);
    // (ligne 0 lue = ligne 0 envoyée : le haut de l'image, sauf si elle a été retournée à l'envoi, flipY)
    const ligne = w * 4, tmp = new Uint8ClampedArray(ligne);
    for (let y = 0; t.flipY && y < h >> 1; y++) {
      const a = y * ligne, b = (h - 1 - y) * ligne;
      tmp.set(data.subarray(a, a + ligne)); data.copyWithin(a, b, b + ligne); data.set(tmp, b);
    }
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, avant);
  gl.deleteFramebuffer(fb);
  renderer.resetState();
  return data ? { data, w, h } : null;
}

// Étalonnage : trois cubes de 1 m posés à x = 5, y = 7, z = 9 (un glb chacun). L'import Unreal lit où ils arrivent
// et en déduit la conversion d'axes et d'unités de son importeur glTF (import_ville.py)
U.exporterEtalonnage = async () => {
  const out = [];
  for (const [axe, pos] of [['x', [5, 0, 0]], ['y', [0, 7, 0]], ['z', [0, 0, 9]]]) {
    const s = new THREE.Scene();
    const m = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ name: 'M_etalonnage' }));
    m.name = 'etalonnage_' + axe; m.position.fromArray(pos); s.add(m);
    out.push({ axe, glb: await glb(s) });
  }
  return out;
};

// Textures sans fichier d'origine : en PNG
U.texturesAExtraire = () => [...U.textures.entries()].filter(([, r]) => r.extrait && !r.fait).map(([cle]) => cle);
U.extraireTexture = async (cle) => {
  const r = U.textures.get(cle);
  r.fait = true;
  const img = r.texture.image;
  let w = img?.width, h = img?.height;
  let c, ctx;
  if (!w || !h) {
    // image libérée par le jeu une fois sur la carte graphique (main.js CITY.upload) : relue sur la carte
    const px = lireSurCarte(r.texture);
    if (!px) return { cle, erreur: 'image libérée, pas sur la carte' };
    ({ w, h } = px);
    c = new OffscreenCanvas(w, h); ctx = c.getContext('2d');
    ctx.putImageData(new ImageData(px.data, w, h), 0, 0);
  } else {
    c = new OffscreenCanvas(w, h); ctx = c.getContext('2d');
  }
  if (!img || !img.width) { /* déjà dessinée */ } else if (img.data) {
    if (!(img.data instanceof Uint8Array || img.data instanceof Uint8ClampedArray) || img.data.length !== w * h * 4) return { cle, erreur: 'données ' + img.data.constructor.name };
    ctx.putImageData(new ImageData(new Uint8ClampedArray(img.data.buffer, img.data.byteOffset, w * h * 4), w, h), 0, 0);
  } else ctx.drawImage(img, 0, 0);
  const blob = await c.convertToBlob({ type: 'image/png' });
  const id = U.nextBlob++;
  U.blobs.set(id, new Uint8Array(await blob.arrayBuffer()));
  return { cle, chemin: r.extrait, glb: { id, octets: blob.size } };
};

// Tables en JSON, rendues comme un blob (les instances : trop grosses pour un seul retour)
U.tables = () => {
  const blob = (o) => { const b = new TextEncoder().encode(JSON.stringify(o)); const id = U.nextBlob++; U.blobs.set(id, b); return { id, octets: b.length }; };
  return { materiaux: blob(Object.fromEntries(U.materiaux)), instances: blob(Object.fromEntries(U.instances)) };
};

return { tuiles: ville.index.length, reperes: ville.landmarks.length };
