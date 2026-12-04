import * as THREE from 'three';

export function crowdFixture(Crowd, count = 70) {
  const crowd = new Crowd(new THREE.Scene(), {}, { count });
  for (let i = 0; i < count; i++) {
    const h = crowd.newPerson({ p: new THREE.Vector3(i * .71, i % 3, -i * .8), yaw: i * .37 }, ['civilian', 'cop', 'gang', 'vip'][i % 4]);
    h.robe = i % 5 === 0; h.scarf = i % 7 === 0;
    h.aiming = i % 3 === 0; h.speed = i % 8 === 0 ? 0 : (i % 9) * .7;
    h.phase = i * .59; h.tilt = i % 6 === 0 ? .8 : 0;
    if (i % 11 === 0) { h.state = 'down'; h.downT = .4; }
    crowd.people.push(h);
  }
  return crowd;
}
