import * as THREE from 'three';

// Hierarchical broad phase. Three still culls the individual meshes; this
// avoids visiting entire static landmark hierarchies outside BOTH camera and
// sunlight shadow frusta. Colliders/streaming/LOD distances are untouched.
export class LandmarkVisibility {
  constructor(landmarks) {
    this.landmarks=landmarks;
    this.original=new WeakMap();
    this.view=new THREE.Frustum();
    this.matrix=new THREE.Matrix4();
    this.bounds=new THREE.Box3();
    this.stats={checked:0,hidden:0};
  }

  update(camera,light,shadows=true) {
    if(!this.landmarks.length)return;
    camera.updateMatrixWorld();
    this.matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    this.view.setFromProjectionMatrix(this.matrix);
    let shadow=null;
    if(shadows&&light?.castShadow) {
      light.updateMatrixWorld();light.target.updateMatrixWorld();
      light.shadow.updateMatrices(light);shadow=light.shadow.getFrustum();
    }
    this.stats.checked=0;this.stats.hidden=0;
    for(const l of this.landmarks) {
      const root=l.root;if(!root)continue;
      if(!this.original.has(root))this.original.set(root,root.visible);
      const visible=this.original.get(root);
      // Moving parts can sweep past the bounds measured at import time.
      if(!visible||!l.bounds||l.spinners?.length||l.visibilityUnbounded) {root.visible=visible;continue;}
      this.stats.checked++;
      // A small conservative margin protects clipping/shadow edges from CPU/GPU
      // floating-point differences. Never modify the collision/streaming bounds.
      this.bounds.copy(l.bounds).expandByScalar(.25);
      root.visible=this.view.intersectsBox(this.bounds)||!!shadow?.intersectsBox(this.bounds);
      if(!root.visible)this.stats.hidden++;
    }
  }

  reset() {
    for(const l of this.landmarks)if(l.root&&this.original.has(l.root))l.root.visible=this.original.get(l.root);
    this.stats.checked=0;this.stats.hidden=0;
  }
}
