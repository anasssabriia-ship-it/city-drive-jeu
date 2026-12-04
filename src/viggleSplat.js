import * as THREE from 'three';
import { Scene as SplatScene, Character, Animation } from '@viggle/splat-engine';

const toRad = (d) => d * Math.PI / 180;

export class ViggleSplatPlayer {
  constructor() {
    this.canvas = null;
    this.scene = null;
    this.character = null;
    this.ready = false;
    this._camPos = new THREE.Vector3();
    this._camQuat = new THREE.Quaternion();
    this._proj = new THREE.Matrix4();
    this._tmp = new THREE.Vector3();
    this._lastClip = '';
  }

  static async create() {
    const v = new ViggleSplatPlayer();
    const canvas = document.createElement('canvas');
    canvas.id = 'viggle-splat-canvas';
    Object.assign(canvas.style, {
      position: 'fixed', left: '0', top: '0', width: '100%', height: '100%',
      pointerEvents: 'none', zIndex: '1', background: 'transparent',
    });
    document.body.appendChild(canvas);
    v.canvas = canvas;

    const scene = await SplatScene.create(canvas, { fov: 50, depth: false });
    // transparent clear so Three.js scene shows through
    if (scene.app?.scene?.layers && scene.app.scene.camera) {
      // best-effort transparency; splat-engine Scene API may vary
    }
    try {
      const pc = await import('playcanvas');
      if (scene.app.setCanvasFillMode && pc.FILLMODE_FILL_WINDOW != null) scene.app.setCanvasFillMode(pc.FILLMODE_FILL_WINDOW);
      if (scene.app.setCanvasResolution && pc.RESOLUTION_AUTO != null) scene.app.setCanvasResolution(pc.RESOLUTION_AUTO);
      const cam = scene.cameraEntity?.camera;
      if (cam) {
        if (cam.clearColor) { cam.clearColor.r = 0; cam.clearColor.g = 0; cam.clearColor.b = 0; cam.clearColor.a = 0; }
        else cam.clearColor = new pc.Color(0, 0, 0, 0);
      }
      if (scene.app.scene?.skybox !== undefined) scene.app.scene.skybox = null;
      if (scene.app.scene) {
        try { scene.app.scene.fog = pc.FOG_NONE; } catch {}
      }
    } catch {}
    try { if (scene.app.graphicsDevice) scene.app.graphicsDevice.maxPixelRatio = window.devicePixelRatio || 1; } catch {}
    scene.start();
    v.scene = scene;

    const character = await Character.load(scene, 'assets/characters/viggle/football_fan.full.vsplat');
    await Promise.all([
      Animation.loadGlb(scene, 'assets/characters/viggle/motions/idle.glb', 'idle'),
      Animation.loadGlb(scene, 'assets/characters/viggle/motions/walk.glb', 'walk'),
      Animation.loadGlb(scene, 'assets/characters/viggle/motions/run.glb', 'run'),
      Animation.loadGlb(scene, 'assets/characters/viggle/motions/jump.glb', 'jump'),
    ]);
    character.playAnimation('idle', { loop: true });
    v.character = character;
    v._lastClip = 'idle';
    v.ready = true;

    const resize = () => {
      const dpr = window.devicePixelRatio || 1;
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      try { scene.app.resizeCanvas(canvas.width, canvas.height); } catch {}
    };
    window.addEventListener('resize', resize);
    resize();

    return v;
  }

  setVisible(v) {
    if (this.canvas) this.canvas.style.display = v ? 'block' : 'none';
  }

  setTransform(x, y, z, yaw) {
    if (!this.character) return;
    // Try common APIs exposed by splat-engine Character/entity wrappers
    try {
      if (this.character.entity) {
        this.character.entity.setPosition(x, y, z);
        this.character.entity.setEulerAngles(0, THREE.MathUtils.radToDeg(yaw), 0);
        return;
      }
    } catch {}
    try { this.character.setPosition?.(x, y, z); this.character.setEulerAngles?.(0, THREE.MathUtils.radToDeg(yaw), 0); } catch {}
    try { this.character.root?.setPosition?.(x, y, z); this.character.root?.setEulerAngles?.(0, THREE.MathUtils.radToDeg(yaw), 0); } catch {}
  }

  setClip(name) {
    if (!this.ready || !this.character || name === this._lastClip) return;
    this._lastClip = name;
    try { this.character.crossfadeTo(name, { duration: 0.18, loop: true }); }
    catch { try { this.character.playAnimation(name, { loop: true }); } catch {} }
  }

  syncCamera(threeCamera) {
    if (!this.scene?.cameraEntity) return;
    threeCamera.updateMatrixWorld(true);
    threeCamera.getWorldPosition(this._camPos);
    threeCamera.getWorldQuaternion(this._camQuat);
    const e = new THREE.Euler().setFromQuaternion(this._camQuat, 'YXZ');
    const px = THREE.MathUtils.radToDeg(e.x);
    const py = THREE.MathUtils.radToDeg(e.y);
    const pz = THREE.MathUtils.radToDeg(e.z);
    try {
      this.scene.cameraEntity.setPosition(this._camPos.x, this._camPos.y, this._camPos.z);
      this.scene.cameraEntity.setEulerAngles(px, py, pz);
    } catch {}
    try {
      const cam = this.scene.cameraEntity.camera;
      if (cam) {
        if ('fov' in cam && threeCamera.isPerspectiveCamera) cam.fov = threeCamera.fov;
        if ('horizontalFov' in cam) cam.horizontalFov = false;
        if ('nearClip' in cam) cam.nearClip = threeCamera.near;
        if ('farClip' in cam) cam.farClip = threeCamera.far;
        if (threeCamera.isOrthographicCamera) {
          // debug ortho view: best-effort
          if ('projection' in cam) cam.projection = 1;
          if ('orthoHeight' in cam) cam.orthoHeight = (threeCamera.top - threeCamera.bottom) / 2;
        } else {
          if ('projection' in cam) cam.projection = 0;
        }
      }
    } catch {}
  }
}

export function createViggleDummyRig(height = 1.8) {
  const part = () => ({ rotation: { x: 0, z: 0 }, position: { y: 0 } });
  return {
    body: part(),
    leftLeg: part(), rightLeg: part(), leftKnee: part(), rightKnee: part(),
    leftArm: part(), rightArm: part(), leftForeArm: part(), rightForeArm: part(),
    armRest: 0, jumpArm: -0.6, stride: 0.8, legLength: height * 0.47,
    apply() {},
  };
}
